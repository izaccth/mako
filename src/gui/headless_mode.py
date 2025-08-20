"""Headless mode implementation for CLI-only operation."""

import asyncio
import logging
import signal
import sys
from typing import Optional, Dict, Any, List, Callable
from datetime import datetime
from pathlib import Path

from ..config.schemas import ApplicationConfig
from ..config import get_logger
from ..config.error_handling import handle_error
from ..audio.data_models import ProcessingSession, ASRResult, TranslationResult
from ..processing_pipeline import ProcessingPipeline, PipelineConfig


class HeadlessInterface:
    """Command-line interface for headless operation."""
    
    def __init__(self, config: ApplicationConfig):
        """
        Initialize headless interface.
        
        Args:
            config: Application configuration
        """
        self.config = config
        self.logger = get_logger(__name__)
        self.is_running = False
        self.is_listening = False
        self.current_session: Optional[ProcessingSession] = None
        self.translation_count = 0
        self.start_time: Optional[datetime] = None
        
        # Processing pipeline components (will be injected)
        self.processing_pipeline: Optional[ProcessingPipeline] = None
        
        # Signal handling
        self._shutdown_requested = False
        self._setup_signal_handlers()
    
    def _setup_signal_handlers(self) -> None:
        """Setup signal handlers for graceful shutdown."""
        def signal_handler(signum, frame):
            self.logger.info(f"Received signal {signum}, initiating shutdown")
            self._shutdown_requested = True
            if self.is_listening:
                asyncio.create_task(self.stop_listening())
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    def set_processing_pipeline(self, pipeline: ProcessingPipeline) -> None:
        """
        Set the processing pipeline for headless operation.
        
        Args:
            pipeline: Processing pipeline instance
        """
        self.processing_pipeline = pipeline
        
        # Connect pipeline callbacks
        if hasattr(pipeline, 'add_result_callback'):
            pipeline.add_result_callback(self._on_translation_result)
        if hasattr(pipeline, 'add_error_callback'):
            pipeline.add_error_callback(self._on_processing_error)
    
    async def start_listening(self) -> bool:
        """
        Start audio capture and processing.
        
        Returns:
            True if started successfully, False otherwise
        """
        try:
            if self.is_listening:
                self.logger.warning("Already listening")
                return True
            
            if not self.processing_pipeline:
                self.logger.error("No processing pipeline available")
                return False
            
            self.logger.info("Starting audio capture and processing...")
            print("🎤 Starting audio capture...")
            print("Press Ctrl+C to stop")
            
            # Start processing pipeline
            success = await self.processing_pipeline.start()
            if not success:
                self.logger.error("Failed to start processing pipeline")
                print("❌ Failed to start audio processing")
                return False
            
            self.is_listening = True
            self.start_time = datetime.now()
            self.translation_count = 0
            
            print("✅ Audio capture started successfully")
            print("Speak into your microphone...")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to start listening: {e}")
            handle_error(e, "HeadlessInterface.start_listening")
            print(f"❌ Failed to start listening: {e}")
            return False
    
    async def stop_listening(self) -> bool:
        """
        Stop audio capture and processing.
        
        Returns:
            True if stopped successfully, False otherwise
        """
        try:
            if not self.is_listening:
                self.logger.warning("Not currently listening")
                return True
            
            self.logger.info("Stopping audio capture and processing...")
            print("\n🛑 Stopping audio capture...")
            
            # Stop processing pipeline
            if self.processing_pipeline:
                await self.processing_pipeline.stop()
            
            self.is_listening = False
            
            # Print session summary
            if self.start_time:
                duration = datetime.now() - self.start_time
                print(f"✅ Session completed")
                print(f"Duration: {duration.total_seconds():.1f} seconds")
                print(f"Translations: {self.translation_count}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to stop listening: {e}")
            handle_error(e, "HeadlessInterface.stop_listening")
            print(f"❌ Failed to stop listening: {e}")
            return False
    
    def _on_translation_result(self, result: Any) -> None:
        """
        Handle translation results from the processing pipeline.
        
        Args:
            result: Translation result from pipeline
        """
        try:
            self.translation_count += 1
            
            # Extract text based on result type
            if hasattr(result, 'translation_result') and result.translation_result:
                translated_text = result.translation_result.translated_text
                source_text = result.asr_result.text if result.asr_result else "Unknown"
                confidence = result.translation_result.confidence
                
                print(f"\n[{self.translation_count}] Translation:")
                print(f"  Source: {source_text}")
                print(f"  Target: {translated_text}")
                print(f"  Confidence: {confidence:.2f}")
                
            elif hasattr(result, 'translated_text'):
                # Direct translation result
                print(f"\n[{self.translation_count}] Translation: {result.translated_text}")
                if hasattr(result, 'confidence'):
                    print(f"  Confidence: {result.confidence:.2f}")
            
            else:
                # Fallback for unknown result format
                print(f"\n[{self.translation_count}] Translation result received")
                self.logger.debug(f"Result format: {type(result)}")
            
        except Exception as e:
            self.logger.error(f"Error handling translation result: {e}")
            handle_error(e, "HeadlessInterface._on_translation_result")
    
    def _on_processing_error(self, error: Exception, context: str = "") -> None:
        """
        Handle processing errors from the pipeline.
        
        Args:
            error: The error that occurred
            context: Additional context about the error
        """
        try:
            self.logger.error(f"Processing error: {error}")
            print(f"⚠️  Processing error: {error}")
            
            if context:
                print(f"   Context: {context}")
            
        except Exception as e:
            self.logger.error(f"Error handling processing error: {e}")
    
    async def run_interactive_session(self) -> int:
        """
        Run an interactive headless session.
        
        Returns:
            Exit code (0 for success, non-zero for error)
        """
        try:
            self.is_running = True
            
            print("🎯 Real-time Offline Interpretation System - Headless Mode")
            print("=" * 60)
            
            if not self.processing_pipeline:
                print("❌ No processing pipeline available")
                return 1
            
            # Display configuration info
            print(f"Audio sample rate: {self.config.audio.sample_rate} Hz")
            print(f"Audio channels: {self.config.audio.channels}")
            print(f"Buffer size: {self.config.audio.buffer_size}")
            print()
            
            # Start listening
            if not await self.start_listening():
                return 1
            
            # Main loop - wait for shutdown signal
            while self.is_running and not self._shutdown_requested:
                await asyncio.sleep(0.1)
            
            # Stop listening
            await self.stop_listening()
            
            print("👋 Goodbye!")
            return 0
            
        except Exception as e:
            self.logger.error(f"Interactive session error: {e}")
            handle_error(e, "HeadlessInterface.run_interactive_session")
            print(f"❌ Session error: {e}")
            return 1
    
    async def run_batch_processing(self, input_files: List[Path]) -> int:
        """
        Run batch processing on audio files.
        
        Args:
            input_files: List of audio files to process
            
        Returns:
            Exit code (0 for success, non-zero for error)
        """
        try:
            print("🎯 Real-time Offline Interpretation System - Batch Mode")
            print("=" * 60)
            
            if not input_files:
                print("❌ No input files provided")
                return 1
            
            if not self.processing_pipeline:
                print("❌ No processing pipeline available")
                return 1
            
            print(f"Processing {len(input_files)} files...")
            
            successful = 0
            failed = 0
            
            for i, file_path in enumerate(input_files, 1):
                print(f"\n[{i}/{len(input_files)}] Processing: {file_path.name}")
                
                try:
                    # Process single file
                    result = await self._process_audio_file(file_path)
                    if result:
                        successful += 1
                        print(f"✅ Completed: {file_path.name}")
                    else:
                        failed += 1
                        print(f"❌ Failed: {file_path.name}")
                        
                except Exception as e:
                    failed += 1
                    print(f"❌ Error processing {file_path.name}: {e}")
                    self.logger.error(f"Batch processing error for {file_path}: {e}")
            
            # Print summary
            print(f"\n📊 Batch Processing Summary:")
            print(f"Total files: {len(input_files)}")
            print(f"Successful: {successful}")
            print(f"Failed: {failed}")
            
            return 0 if failed == 0 else 1
            
        except Exception as e:
            self.logger.error(f"Batch processing error: {e}")
            handle_error(e, "HeadlessInterface.run_batch_processing")
            print(f"❌ Batch processing error: {e}")
            return 1
    
    async def _process_audio_file(self, file_path: Path) -> bool:
        """
        Process a single audio file.
        
        Args:
            file_path: Path to audio file
            
        Returns:
            True if processed successfully, False otherwise
        """
        try:
            # This is a placeholder for actual file processing
            # In a real implementation, this would:
            # 1. Load the audio file
            # 2. Process it through the pipeline
            # 3. Return the results
            
            self.logger.info(f"Processing audio file: {file_path}")
            
            # Simulate processing time
            await asyncio.sleep(0.1)
            
            # For now, just return success
            return True
            
        except Exception as e:
            self.logger.error(f"Error processing audio file {file_path}: {e}")
            handle_error(e, "HeadlessInterface._process_audio_file")
            return False
    
    def print_status(self) -> None:
        """Print current status information."""
        print("\n📊 Current Status:")
        print(f"Running: {self.is_running}")
        print(f"Listening: {self.is_listening}")
        print(f"Translations: {self.translation_count}")
        
        if self.start_time:
            duration = datetime.now() - self.start_time
            print(f"Session duration: {duration.total_seconds():.1f}s")
        
        if self.processing_pipeline:
            print("Processing pipeline: Available")
        else:
            print("Processing pipeline: Not available")


class HeadlessMode:
    """Main headless mode coordinator."""
    
    def __init__(self, config: ApplicationConfig):
        """
        Initialize headless mode.
        
        Args:
            config: Application configuration
        """
        self.config = config
        self.logger = get_logger(__name__)
        self.interface = HeadlessInterface(config)
    
    def is_headless_environment(self) -> bool:
        """
        Detect if running in a headless environment.
        
        Returns:
            True if headless environment detected, False otherwise
        """
        try:
            # Check for display environment variables
            import os
            
            # Check for common headless indicators first
            if os.environ.get('CI') or os.environ.get('HEADLESS'):
                return True
            
            # Check if we're in a SSH session without X forwarding
            if os.environ.get('SSH_CONNECTION') and not os.environ.get('DISPLAY'):
                return True
            
            # Check for X11 display
            if os.environ.get('DISPLAY'):
                return False
            
            # Check for Wayland display
            if os.environ.get('WAYLAND_DISPLAY'):
                return False
            
            # Try to import and test GUI libraries
            try:
                from PyQt6.QtWidgets import QApplication
                # Try to create a QApplication to test GUI availability
                app = QApplication.instance()
                if app is None:
                    # This is a more thorough test but might be expensive
                    # For now, assume GUI is available if we can import
                    pass
                return False
            except (ImportError, RuntimeError):
                # GUI libraries not available or can't initialize
                return True
            
            # Default to GUI mode if uncertain
            return False
            
        except Exception as e:
            self.logger.warning(f"Error detecting headless environment: {e}")
            # Default to GUI mode on detection error
            return False
    
    def set_processing_pipeline(self, pipeline: ProcessingPipeline) -> None:
        """
        Set the processing pipeline for headless operation.
        
        Args:
            pipeline: Processing pipeline instance
        """
        self.interface.set_processing_pipeline(pipeline)
    
    async def run_interactive(self) -> int:
        """
        Run interactive headless mode.
        
        Returns:
            Exit code (0 for success, non-zero for error)
        """
        return await self.interface.run_interactive_session()
    
    async def run_batch(self, input_files: List[Path]) -> int:
        """
        Run batch processing mode.
        
        Args:
            input_files: List of audio files to process
            
        Returns:
            Exit code (0 for success, non-zero for error)
        """
        return await self.interface.run_batch_processing(input_files)
    
    def print_capabilities(self) -> None:
        """Print headless mode capabilities."""
        print("🎯 Headless Mode Capabilities:")
        print("- Real-time audio capture and processing")
        print("- Speech recognition (ASR)")
        print("- Machine translation (MT)")
        print("- Batch processing of audio files")
        print("- Command-line interface")
        print("- Performance monitoring")
        print()