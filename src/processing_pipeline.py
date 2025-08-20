"""End-to-end processing pipeline for real-time speech-to-translation workflow."""

import asyncio
import logging
import uuid
from typing import Optional, Callable, List, Dict, Any, AsyncIterator
from datetime import datetime
from dataclasses import dataclass, field
from contextlib import asynccontextmanager

from .audio.data_models import AudioChunk, ASRResult, TranslationResult, ProcessingSession
from .audio.interfaces import IAudioProcessor
from .asr.interfaces import IASRBackend
from .mt.interfaces import IMTBackend
from .config.error_handling import handle_error, ErrorRecoveryManager
from .config.monitoring import MonitoringManager
from .config import get_logger


@dataclass
class PipelineConfig:
    """Configuration for the processing pipeline."""
    max_concurrent_processing: int = 3
    audio_chunk_timeout_ms: int = 5000
    asr_timeout_ms: int = 2000
    mt_timeout_ms: int = 1000
    min_confidence_threshold: float = 0.5
    enable_batch_processing: bool = False
    batch_size: int = 5
    batch_timeout_ms: int = 500
    enable_result_caching: bool = True
    cache_size: int = 100
    enable_performance_monitoring: bool = True
    retry_attempts: int = 2
    retry_delay_ms: int = 100


@dataclass
class PipelineMetrics:
    """Metrics for pipeline performance tracking."""
    total_audio_chunks: int = 0
    total_asr_requests: int = 0
    total_mt_requests: int = 0
    total_translations: int = 0
    successful_translations: int = 0
    failed_translations: int = 0
    average_latency_ms: float = 0.0
    average_asr_latency_ms: float = 0.0
    average_mt_latency_ms: float = 0.0
    current_throughput: float = 0.0
    error_rate: float = 0.0
    last_updated: datetime = field(default_factory=datetime.now)


@dataclass
class ProcessingResult:
    """Complete processing result from audio to translation."""
    session_id: str
    audio_chunk: AudioChunk
    asr_result: Optional[ASRResult]
    translation_result: Optional[TranslationResult]
    total_processing_time_ms: int
    success: bool
    error_message: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)


class ProcessingPipeline:
    """
    End-to-end processing pipeline that coordinates audio processing, ASR, and MT.
    
    This class implements the complete speech-to-translation workflow:
    1. Audio capture and preprocessing
    2. Speech recognition (ASR)
    3. Machine translation (MT)
    4. Result streaming to UI components
    
    Features:
    - Asynchronous processing with proper error handling
    - Real-time result streaming
    - Performance monitoring and optimization
    - Configurable timeouts and retry logic
    - Batch processing support
    - Result caching
    """
    
    def __init__(
        self,
        audio_processor: IAudioProcessor,
        asr_backend: IASRBackend,
        mt_backend: IMTBackend,
        config: Optional[PipelineConfig] = None,
        error_recovery_manager: Optional[ErrorRecoveryManager] = None,
        monitoring_manager: Optional[MonitoringManager] = None
    ):
        """
        Initialize the processing pipeline.
        
        Args:
            audio_processor: Audio processing component
            asr_backend: ASR backend for speech recognition
            mt_backend: MT backend for translation
            config: Pipeline configuration
            error_recovery_manager: Error recovery manager
            monitoring_manager: Monitoring manager
        """
        self.logger = get_logger(__name__)
        
        # Core components
        self.audio_processor = audio_processor
        self.asr_backend = asr_backend
        self.mt_backend = mt_backend
        
        # Configuration and management
        self.config = config or PipelineConfig()
        self.error_recovery_manager = error_recovery_manager
        self.monitoring_manager = monitoring_manager
        
        # Pipeline state
        self.is_running = False
        self.is_processing = False
        self.current_session: Optional[ProcessingSession] = None
        self.processing_tasks: List[asyncio.Task] = []
        
        # Performance tracking
        self.metrics = PipelineMetrics()
        self.processing_times: List[float] = []
        self.result_cache: Dict[str, ProcessingResult] = {}
        
        # Event handling
        self.result_callbacks: List[Callable[[ProcessingResult], None]] = []
        self.error_callbacks: List[Callable[[str, Exception], None]] = []
        self.metrics_callbacks: List[Callable[[PipelineMetrics], None]] = []
        
        # Synchronization
        self._processing_semaphore = asyncio.Semaphore(self.config.max_concurrent_processing)
        self._shutdown_event = asyncio.Event()
        self._batch_queue: asyncio.Queue = asyncio.Queue()
        
        self.logger.info("Processing pipeline initialized")
    
    async def start(self) -> bool:
        """
        Start the processing pipeline.
        
        Returns:
            True if started successfully, False otherwise
        """
        try:
            if self.is_running:
                self.logger.warning("Pipeline is already running")
                return True
            
            self.logger.info("Starting processing pipeline")
            
            # Validate components
            if not await self._validate_components():
                return False
            
            # Start audio processing
            if not self.audio_processor.start_capture():
                self.logger.error("Failed to start audio capture")
                return False
            
            # Start background tasks
            await self._start_background_tasks()
            
            # Create new session
            self.current_session = ProcessingSession(
                session_id=str(uuid.uuid4()),
                start_time=datetime.now(),
                language_pair=f"{self.asr_backend.get_supported_languages()[0]}-{self.mt_backend.get_supported_pairs()[0][1]}"
            )
            
            self.is_running = True
            self.logger.info(f"Processing pipeline started with session: {self.current_session.session_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to start processing pipeline: {e}")
            handle_error(e, "ProcessingPipeline.start")
            return False
    
    async def stop(self) -> None:
        """Stop the processing pipeline."""
        try:
            if not self.is_running:
                self.logger.warning("Pipeline is not running")
                return
            
            self.logger.info("Stopping processing pipeline")
            self.is_running = False
            
            # Signal shutdown
            self._shutdown_event.set()
            
            # Stop audio processing
            self.audio_processor.stop_capture()
            
            # Cancel background tasks
            for task in self.processing_tasks:
                if not task.done():
                    task.cancel()
            
            # Wait for tasks to complete
            if self.processing_tasks:
                await asyncio.gather(*self.processing_tasks, return_exceptions=True)
            
            # Finalize current session
            if self.current_session:
                self.logger.info(f"Session {self.current_session.session_id} completed with {len(self.current_session.translations)} translations")
                self.current_session = None
            
            self.is_processing = False
            self.logger.info("Processing pipeline stopped")
            
        except Exception as e:
            self.logger.error(f"Error stopping processing pipeline: {e}")
            handle_error(e, "ProcessingPipeline.stop")
    
    async def _validate_components(self) -> bool:
        """Validate that all components are ready."""
        try:
            # Check audio processor
            if not self.audio_processor:
                self.logger.error("Audio processor not available")
                return False
            
            # Check ASR backend
            if not self.asr_backend or not self.asr_backend.is_model_loaded():
                self.logger.error("ASR backend not ready")
                return False
            
            # Check MT backend
            if not self.mt_backend or not self.mt_backend.is_model_loaded():
                self.logger.error("MT backend not ready")
                return False
            
            self.logger.info("All pipeline components validated successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Component validation failed: {e}")
            handle_error(e, "ProcessingPipeline._validate_components")
            return False
    
    async def _start_background_tasks(self) -> None:
        """Start background processing tasks."""
        try:
            # Main processing task
            task = asyncio.create_task(self._audio_processing_loop())
            self.processing_tasks.append(task)
            
            # Batch processing task (if enabled)
            if self.config.enable_batch_processing:
                task = asyncio.create_task(self._batch_processing_loop())
                self.processing_tasks.append(task)
            
            # Metrics collection task
            if self.config.enable_performance_monitoring:
                task = asyncio.create_task(self._metrics_collection_loop())
                self.processing_tasks.append(task)
            
            # Cache cleanup task
            if self.config.enable_result_caching:
                task = asyncio.create_task(self._cache_cleanup_loop())
                self.processing_tasks.append(task)
            
            self.logger.info(f"Started {len(self.processing_tasks)} background tasks")
            
        except Exception as e:
            self.logger.error(f"Failed to start background tasks: {e}")
            handle_error(e, "ProcessingPipeline._start_background_tasks")
    
    async def _audio_processing_loop(self) -> None:
        """Main audio processing loop."""
        try:
            self.logger.info("Starting audio processing loop")
            
            while self.is_running and not self._shutdown_event.is_set():
                try:
                    # Get audio chunk with timeout
                    audio_chunk = await asyncio.wait_for(
                        self._get_next_audio_chunk(),
                        timeout=self.config.audio_chunk_timeout_ms / 1000.0
                    )
                    
                    if audio_chunk is None:
                        await asyncio.sleep(0.01)  # Small delay to prevent busy waiting
                        continue
                    
                    # Process audio chunk
                    if self.config.enable_batch_processing:
                        await self._batch_queue.put(audio_chunk)
                    else:
                        # Process immediately
                        task = asyncio.create_task(self._process_audio_chunk(audio_chunk))
                        # Don't wait for completion to maintain real-time processing
                    
                    self.metrics.total_audio_chunks += 1
                    
                except asyncio.TimeoutError:
                    # No audio chunk available, continue
                    continue
                except Exception as e:
                    self.logger.error(f"Error in audio processing loop: {e}")
                    handle_error(e, "ProcessingPipeline._audio_processing_loop")
                    await asyncio.sleep(0.1)  # Brief pause before retry
            
            self.logger.info("Audio processing loop stopped")
            
        except asyncio.CancelledError:
            self.logger.info("Audio processing loop cancelled")
        except Exception as e:
            self.logger.error(f"Audio processing loop error: {e}")
            handle_error(e, "ProcessingPipeline._audio_processing_loop")
    
    async def _get_next_audio_chunk(self) -> Optional[AudioChunk]:
        """Get the next audio chunk from the audio processor."""
        try:
            # Get recent audio from the processor
            if hasattr(self.audio_processor, 'get_recent_audio'):
                return self.audio_processor.get_recent_audio(0.1)  # 100ms chunks
            elif hasattr(self.audio_processor, 'get_audio_chunk'):
                return self.audio_processor.get_audio_chunk()
            else:
                self.logger.warning("Audio processor doesn't have expected methods")
                return None
        except Exception as e:
            self.logger.error(f"Failed to get audio chunk: {e}")
            return None
    
    async def _process_audio_chunk(self, audio_chunk: AudioChunk) -> None:
        """
        Process a single audio chunk through the complete pipeline.
        
        Args:
            audio_chunk: Audio chunk to process
        """
        session_id = str(uuid.uuid4())
        start_time = datetime.now()
        
        async with self._processing_semaphore:
            try:
                self.is_processing = True
                
                # Create processing result
                result = ProcessingResult(
                    session_id=session_id,
                    audio_chunk=audio_chunk,
                    asr_result=None,
                    translation_result=None,
                    total_processing_time_ms=0,
                    success=False
                )
                
                # Step 1: ASR Processing
                asr_result = await self._perform_asr(audio_chunk)
                result.asr_result = asr_result
                
                if not asr_result or not asr_result.text.strip():
                    result.error_message = "No speech detected or ASR failed"
                    await self._handle_processing_result(result)
                    return
                
                # Check confidence threshold
                if asr_result.confidence < self.config.min_confidence_threshold:
                    result.error_message = f"ASR confidence too low: {asr_result.confidence}"
                    await self._handle_processing_result(result)
                    return
                
                # Step 2: MT Processing
                translation_result = await self._perform_mt(asr_result)
                result.translation_result = translation_result
                
                if not translation_result:
                    result.error_message = "Translation failed"
                    await self._handle_processing_result(result)
                    return
                
                # Calculate total processing time
                total_time = (datetime.now() - start_time).total_seconds() * 1000
                result.total_processing_time_ms = int(total_time)
                result.success = True
                
                # Update session
                if self.current_session and translation_result:
                    self.current_session.add_translation(translation_result)
                
                # Update metrics
                self.metrics.total_translations += 1
                self.metrics.successful_translations += 1
                self._update_processing_times(total_time)
                
                # Cache result if enabled
                if self.config.enable_result_caching:
                    self.result_cache[session_id] = result
                
                # Handle successful result
                await self._handle_processing_result(result)
                
            except Exception as e:
                self.logger.error(f"Error processing audio chunk: {e}")
                handle_error(e, "ProcessingPipeline._process_audio_chunk")
                
                # Create error result
                total_time = (datetime.now() - start_time).total_seconds() * 1000
                error_result = ProcessingResult(
                    session_id=session_id,
                    audio_chunk=audio_chunk,
                    asr_result=None,
                    translation_result=None,
                    total_processing_time_ms=int(total_time),
                    success=False,
                    error_message=str(e)
                )
                
                self.metrics.failed_translations += 1
                await self._handle_processing_result(error_result)
                
            finally:
                self.is_processing = False
    
    async def _perform_asr(self, audio_chunk: AudioChunk) -> Optional[ASRResult]:
        """
        Perform ASR on audio chunk with retry logic.
        
        Args:
            audio_chunk: Audio chunk to transcribe
            
        Returns:
            ASRResult or None if failed
        """
        for attempt in range(self.config.retry_attempts + 1):
            try:
                # Perform ASR with timeout
                asr_result = await asyncio.wait_for(
                    self._asr_with_timeout(audio_chunk),
                    timeout=self.config.asr_timeout_ms / 1000.0
                )
                
                self.metrics.total_asr_requests += 1
                self._update_asr_latency(asr_result.processing_time_ms)
                
                return asr_result
                
            except asyncio.TimeoutError:
                self.logger.warning(f"ASR timeout on attempt {attempt + 1}")
                if attempt < self.config.retry_attempts:
                    await asyncio.sleep(self.config.retry_delay_ms / 1000.0)
                    continue
                return None
                
            except Exception as e:
                self.logger.error(f"ASR error on attempt {attempt + 1}: {e}")
                if attempt < self.config.retry_attempts:
                    await asyncio.sleep(self.config.retry_delay_ms / 1000.0)
                    continue
                handle_error(e, "ProcessingPipeline._perform_asr")
                return None
        
        return None
    
    async def _asr_with_timeout(self, audio_chunk: AudioChunk) -> ASRResult:
        """Perform ASR with async wrapper."""
        # This would typically be implemented as an async method in the ASR backend
        # For now, we'll run it in a thread pool
        loop = asyncio.get_event_loop()
        
        # Check if the backend has the expected method
        if hasattr(self.asr_backend, 'transcribe'):
            return await loop.run_in_executor(None, self.asr_backend.transcribe, audio_chunk)
        elif hasattr(self.asr_backend, 'transcribe_audio'):
            return await loop.run_in_executor(None, self.asr_backend.transcribe_audio, audio_chunk.data)
        else:
            raise AttributeError("ASR backend doesn't have expected transcribe method")
    
    async def _perform_mt(self, asr_result: ASRResult) -> Optional[TranslationResult]:
        """
        Perform MT on ASR result with retry logic.
        
        Args:
            asr_result: ASR result to translate
            
        Returns:
            TranslationResult or None if failed
        """
        for attempt in range(self.config.retry_attempts + 1):
            try:
                # Perform MT with timeout
                translation_result = await asyncio.wait_for(
                    self._mt_with_timeout(asr_result),
                    timeout=self.config.mt_timeout_ms / 1000.0
                )
                
                self.metrics.total_mt_requests += 1
                self._update_mt_latency(translation_result.processing_time_ms)
                
                return translation_result
                
            except asyncio.TimeoutError:
                self.logger.warning(f"MT timeout on attempt {attempt + 1}")
                if attempt < self.config.retry_attempts:
                    await asyncio.sleep(self.config.retry_delay_ms / 1000.0)
                    continue
                return None
                
            except Exception as e:
                self.logger.error(f"MT error on attempt {attempt + 1}: {e}")
                if attempt < self.config.retry_attempts:
                    await asyncio.sleep(self.config.retry_delay_ms / 1000.0)
                    continue
                handle_error(e, "ProcessingPipeline._perform_mt")
                return None
        
        return None
    
    async def _mt_with_timeout(self, asr_result: ASRResult) -> TranslationResult:
        """Perform MT with async wrapper."""
        # This would typically be implemented as an async method in the MT backend
        # For now, we'll run it in a thread pool
        loop = asyncio.get_event_loop()
        
        # Check if the backend has the expected method
        if hasattr(self.mt_backend, 'translate_from_asr'):
            return await loop.run_in_executor(None, self.mt_backend.translate_from_asr, asr_result)
        elif hasattr(self.mt_backend, 'translate'):
            return await loop.run_in_executor(None, self.mt_backend.translate, asr_result.text)
        else:
            raise AttributeError("MT backend doesn't have expected translate method")
    
    async def _batch_processing_loop(self) -> None:
        """Batch processing loop for improved throughput."""
        try:
            self.logger.info("Starting batch processing loop")
            
            while self.is_running and not self._shutdown_event.is_set():
                try:
                    batch = []
                    
                    # Collect batch
                    try:
                        # Get first item with timeout
                        first_chunk = await asyncio.wait_for(
                            self._batch_queue.get(),
                            timeout=self.config.batch_timeout_ms / 1000.0
                        )
                        batch.append(first_chunk)
                        
                        # Collect additional items up to batch size
                        for _ in range(self.config.batch_size - 1):
                            try:
                                chunk = await asyncio.wait_for(
                                    self._batch_queue.get(),
                                    timeout=0.01  # Very short timeout for additional items
                                )
                                batch.append(chunk)
                            except asyncio.TimeoutError:
                                break
                        
                    except asyncio.TimeoutError:
                        continue  # No items in queue
                    
                    # Process batch
                    if batch:
                        await self._process_audio_batch(batch)
                    
                except Exception as e:
                    self.logger.error(f"Error in batch processing loop: {e}")
                    handle_error(e, "ProcessingPipeline._batch_processing_loop")
                    await asyncio.sleep(0.1)
            
            self.logger.info("Batch processing loop stopped")
            
        except asyncio.CancelledError:
            self.logger.info("Batch processing loop cancelled")
        except Exception as e:
            self.logger.error(f"Batch processing loop error: {e}")
            handle_error(e, "ProcessingPipeline._batch_processing_loop")
    
    async def _process_audio_batch(self, audio_chunks: List[AudioChunk]) -> None:
        """Process a batch of audio chunks."""
        try:
            self.logger.debug(f"Processing batch of {len(audio_chunks)} audio chunks")
            
            # Process ASR in batch
            asr_results = await self._perform_asr_batch(audio_chunks)
            
            # Process MT in batch
            translation_results = await self._perform_mt_batch(asr_results)
            
            # Create and handle results
            for i, audio_chunk in enumerate(audio_chunks):
                asr_result = asr_results[i] if i < len(asr_results) else None
                translation_result = translation_results[i] if i < len(translation_results) else None
                
                result = ProcessingResult(
                    session_id=str(uuid.uuid4()),
                    audio_chunk=audio_chunk,
                    asr_result=asr_result,
                    translation_result=translation_result,
                    total_processing_time_ms=0,  # Would calculate actual time
                    success=translation_result is not None
                )
                
                await self._handle_processing_result(result)
            
        except Exception as e:
            self.logger.error(f"Error processing audio batch: {e}")
            handle_error(e, "ProcessingPipeline._process_audio_batch")
    
    async def _perform_asr_batch(self, audio_chunks: List[AudioChunk]) -> List[Optional[ASRResult]]:
        """Perform ASR on a batch of audio chunks."""
        try:
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(None, self.asr_backend.transcribe_batch, audio_chunks)
        except Exception as e:
            self.logger.error(f"Batch ASR failed: {e}")
            return [None] * len(audio_chunks)
    
    async def _perform_mt_batch(self, asr_results: List[Optional[ASRResult]]) -> List[Optional[TranslationResult]]:
        """Perform MT on a batch of ASR results."""
        try:
            # Filter out None results
            valid_results = [r for r in asr_results if r is not None and r.text.strip()]
            if not valid_results:
                return [None] * len(asr_results)
            
            texts = [r.text for r in valid_results]
            loop = asyncio.get_event_loop()
            translations = await loop.run_in_executor(None, self.mt_backend.translate_batch, texts)
            
            # Map back to original order
            result_map = {r.text: t for r, t in zip(valid_results, translations)}
            return [result_map.get(r.text) if r else None for r in asr_results]
            
        except Exception as e:
            self.logger.error(f"Batch MT failed: {e}")
            return [None] * len(asr_results)
    
    async def _handle_processing_result(self, result: ProcessingResult) -> None:
        """Handle a processing result by notifying callbacks."""
        try:
            # Notify result callbacks
            for callback in self.result_callbacks:
                try:
                    if asyncio.iscoroutinefunction(callback):
                        await callback(result)
                    else:
                        callback(result)
                except Exception as e:
                    self.logger.error(f"Result callback error: {e}")
            
            # Log result
            if result.success:
                self.logger.info(f"Processing successful: {result.translation_result.target_text[:50]}...")
            else:
                self.logger.warning(f"Processing failed: {result.error_message}")
            
        except Exception as e:
            self.logger.error(f"Error handling processing result: {e}")
            handle_error(e, "ProcessingPipeline._handle_processing_result")
    
    async def _metrics_collection_loop(self) -> None:
        """Background task for metrics collection."""
        try:
            while self.is_running and not self._shutdown_event.is_set():
                try:
                    await self._update_metrics()
                    
                    # Notify metrics callbacks
                    for callback in self.metrics_callbacks:
                        try:
                            if asyncio.iscoroutinefunction(callback):
                                await callback(self.metrics)
                            else:
                                callback(self.metrics)
                        except Exception as e:
                            self.logger.error(f"Metrics callback error: {e}")
                    
                    await asyncio.sleep(1.0)  # Update metrics every second
                    
                except Exception as e:
                    self.logger.error(f"Error in metrics collection: {e}")
                    await asyncio.sleep(1.0)
            
        except asyncio.CancelledError:
            self.logger.info("Metrics collection loop cancelled")
    
    async def _update_metrics(self) -> None:
        """Update pipeline metrics."""
        try:
            # Calculate error rate
            total_requests = self.metrics.successful_translations + self.metrics.failed_translations
            if total_requests > 0:
                self.metrics.error_rate = self.metrics.failed_translations / total_requests
            
            # Calculate throughput (translations per second)
            time_diff = (datetime.now() - self.metrics.last_updated).total_seconds()
            if time_diff > 0:
                recent_translations = len([t for t in self.processing_times if t > 0])
                self.metrics.current_throughput = recent_translations / time_diff
            
            self.metrics.last_updated = datetime.now()
            
        except Exception as e:
            self.logger.error(f"Error updating metrics: {e}")
    
    async def _cache_cleanup_loop(self) -> None:
        """Background task for cache cleanup."""
        try:
            while self.is_running and not self._shutdown_event.is_set():
                try:
                    # Clean up old cache entries
                    if len(self.result_cache) > self.config.cache_size:
                        # Remove oldest entries
                        sorted_items = sorted(
                            self.result_cache.items(),
                            key=lambda x: x[1].timestamp
                        )
                        
                        # Keep only the most recent entries
                        keep_count = int(self.config.cache_size * 0.8)  # Keep 80% of cache size
                        items_to_keep = sorted_items[-keep_count:]
                        
                        self.result_cache = dict(items_to_keep)
                        self.logger.debug(f"Cache cleaned up, kept {len(self.result_cache)} entries")
                    
                    await asyncio.sleep(30.0)  # Clean cache every 30 seconds
                    
                except Exception as e:
                    self.logger.error(f"Error in cache cleanup: {e}")
                    await asyncio.sleep(30.0)
            
        except asyncio.CancelledError:
            self.logger.info("Cache cleanup loop cancelled")
    
    def _update_processing_times(self, processing_time_ms: float) -> None:
        """Update processing time history."""
        self.processing_times.append(processing_time_ms)
        
        # Keep only last 100 measurements
        if len(self.processing_times) > 100:
            self.processing_times = self.processing_times[-100:]
        
        # Update average latency
        if self.processing_times:
            self.metrics.average_latency_ms = sum(self.processing_times) / len(self.processing_times)
    
    def _update_asr_latency(self, latency_ms: float) -> None:
        """Update ASR latency metrics."""
        # Simple running average for now
        if self.metrics.average_asr_latency_ms == 0:
            self.metrics.average_asr_latency_ms = latency_ms
        else:
            # Exponential moving average
            alpha = 0.1
            self.metrics.average_asr_latency_ms = (
                alpha * latency_ms + (1 - alpha) * self.metrics.average_asr_latency_ms
            )
    
    def _update_mt_latency(self, latency_ms: float) -> None:
        """Update MT latency metrics."""
        # Simple running average for now
        if self.metrics.average_mt_latency_ms == 0:
            self.metrics.average_mt_latency_ms = latency_ms
        else:
            # Exponential moving average
            alpha = 0.1
            self.metrics.average_mt_latency_ms = (
                alpha * latency_ms + (1 - alpha) * self.metrics.average_mt_latency_ms
            )
    
    def add_result_callback(self, callback: Callable[[ProcessingResult], None]) -> None:
        """Add result callback."""
        self.result_callbacks.append(callback)
    
    def remove_result_callback(self, callback: Callable[[ProcessingResult], None]) -> None:
        """Remove result callback."""
        if callback in self.result_callbacks:
            self.result_callbacks.remove(callback)
    
    def add_error_callback(self, callback: Callable[[str, Exception], None]) -> None:
        """Add error callback."""
        self.error_callbacks.append(callback)
    
    def remove_error_callback(self, callback: Callable[[str, Exception], None]) -> None:
        """Remove error callback."""
        if callback in self.error_callbacks:
            self.error_callbacks.remove(callback)
    
    def add_metrics_callback(self, callback: Callable) -> None:
        """Add metrics callback."""
        self.metrics_callbacks.append(callback)
    
    def remove_metrics_callback(self, callback: Callable) -> None:
        """Remove metrics callback."""
        if callback in self.metrics_callbacks:
            self.metrics_callbacks.remove(callback)
    
    async def health_check(self) -> bool:
        """
        Perform health check on the processing pipeline.
        
        Returns:
            True if pipeline is healthy, False otherwise
        """
        try:
            # Check if components are available
            if not self.audio_processor:
                self.logger.error("Audio processor not available")
                return False
            
            if not self.asr_backend:
                self.logger.error("ASR backend not available")
                return False
            
            if not self.mt_backend:
                self.logger.error("MT backend not available")
                return False
            
            # Check if models are loaded
            if not self.asr_backend.is_model_loaded():
                self.logger.error("ASR model not loaded")
                return False
            
            if not self.mt_backend.is_model_loaded():
                self.logger.error("MT model not loaded")
                return False
            
            # Check component health
            if hasattr(self.asr_backend, 'get_health_status'):
                asr_health = self.asr_backend.get_health_status()
                if not asr_health.get('is_healthy', False):
                    self.logger.warning("ASR backend reports unhealthy status")
            
            if hasattr(self.mt_backend, 'get_health_status'):
                mt_health = self.mt_backend.get_health_status()
                if not mt_health.get('is_healthy', False):
                    self.logger.warning("MT backend reports unhealthy status")
            
            self.logger.info("Pipeline health check passed")
            return True
            
        except Exception as e:
            self.logger.error(f"Pipeline health check failed: {e}")
            handle_error(e, "ProcessingPipeline.health_check")
            return False
    
    def get_metrics(self) -> PipelineMetrics:
        """Get current pipeline metrics."""
        return self.metrics
    
    def get_processing_stats(self) -> Dict[str, Any]:
        """Get processing statistics."""
        return {
            "is_running": self.is_running,
            "is_processing": self.is_processing,
            "metrics": self.metrics,
            "cache_size": len(self.result_cache),
            "active_tasks": len(self.processing_tasks),
            "config": self.config
        }
        
        # Update average latency
        if self.processing_times:
            self.metrics.average_latency_ms = sum(self.processing_times) / len(self.processing_times)
    
    def _update_asr_latency(self, latency_ms: int) -> None:
        """Update ASR latency statistics."""
        # Simple moving average
        if self.metrics.average_asr_latency_ms == 0:
            self.metrics.average_asr_latency_ms = latency_ms
        else:
            self.metrics.average_asr_latency_ms = (
                self.metrics.average_asr_latency_ms * 0.9 + latency_ms * 0.1
            )
    
    def _update_mt_latency(self, latency_ms: int) -> None:
        """Update MT latency statistics."""
        # Simple moving average
        if self.metrics.average_mt_latency_ms == 0:
            self.metrics.average_mt_latency_ms = latency_ms
        else:
            self.metrics.average_mt_latency_ms = (
                self.metrics.average_mt_latency_ms * 0.9 + latency_ms * 0.1
            )
    
    # Public API methods
    
    def add_result_callback(self, callback: Callable[[ProcessingResult], None]) -> None:
        """Add a callback for processing results."""
        self.result_callbacks.append(callback)
    
    def remove_result_callback(self, callback: Callable[[ProcessingResult], None]) -> None:
        """Remove a result callback."""
        if callback in self.result_callbacks:
            self.result_callbacks.remove(callback)
    
    def add_error_callback(self, callback: Callable[[str, Exception], None]) -> None:
        """Add a callback for processing errors."""
        self.error_callbacks.append(callback)
    
    def add_metrics_callback(self, callback: Callable[[PipelineMetrics], None]) -> None:
        """Add a callback for metrics updates."""
        self.metrics_callbacks.append(callback)
    
    def get_metrics(self) -> PipelineMetrics:
        """Get current pipeline metrics."""
        return self.metrics
    
    def get_current_session(self) -> Optional[ProcessingSession]:
        """Get current processing session."""
        return self.current_session
    
    def get_cached_result(self, session_id: str) -> Optional[ProcessingResult]:
        """Get cached processing result by session ID."""
        return self.result_cache.get(session_id)
    
    def clear_cache(self) -> None:
        """Clear the result cache."""
        self.result_cache.clear()
        self.logger.info("Result cache cleared")
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check of the pipeline."""
        try:
            health = {
                "is_running": self.is_running,
                "is_processing": self.is_processing,
                "audio_processor": self.audio_processor.get_health_status() if self.audio_processor else None,
                "asr_backend": self.asr_backend.get_health_status() if self.asr_backend else None,
                "mt_backend": self.mt_backend.get_health_status() if self.mt_backend else None,
                "metrics": {
                    "total_translations": self.metrics.total_translations,
                    "success_rate": (
                        self.metrics.successful_translations / max(1, self.metrics.total_translations)
                    ),
                    "average_latency_ms": self.metrics.average_latency_ms,
                    "current_throughput": self.metrics.current_throughput,
                    "error_rate": self.metrics.error_rate
                },
                "cache_size": len(self.result_cache),
                "active_tasks": len([t for t in self.processing_tasks if not t.done()]),
                "current_session": self.current_session.session_id if self.current_session else None
            }
            
            return health
            
        except Exception as e:
            self.logger.error(f"Health check failed: {e}")
            return {"error": str(e)}


# Context manager for pipeline lifecycle
@asynccontextmanager
async def processing_pipeline_context(
    audio_processor: IAudioProcessor,
    asr_backend: IASRBackend,
    mt_backend: IMTBackend,
    config: Optional[PipelineConfig] = None,
    error_recovery_manager: Optional[ErrorRecoveryManager] = None,
    monitoring_manager: Optional[MonitoringManager] = None
) -> AsyncIterator[ProcessingPipeline]:
    """
    Async context manager for processing pipeline lifecycle.
    
    Args:
        audio_processor: Audio processing component
        asr_backend: ASR backend
        mt_backend: MT backend
        config: Pipeline configuration
        error_recovery_manager: Error recovery manager
        monitoring_manager: Monitoring manager
        
    Yields:
        ProcessingPipeline instance
    """
    pipeline = ProcessingPipeline(
        audio_processor=audio_processor,
        asr_backend=asr_backend,
        mt_backend=mt_backend,
        config=config,
        error_recovery_manager=error_recovery_manager,
        monitoring_manager=monitoring_manager
    )
    
    try:
        if not await pipeline.start():
            raise RuntimeError("Failed to start processing pipeline")
        
        yield pipeline
        
    finally:
        await pipeline.stop()