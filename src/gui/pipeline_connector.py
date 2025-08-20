"""GUI-Pipeline connector for integrating GUI with processing pipeline."""

import logging
import asyncio
from typing import Optional, Callable, Any
from PyQt6.QtCore import QObject, pyqtSignal, QTimer, QThread
from PyQt6.QtWidgets import QApplication

from ..audio.data_models import ASRResult, TranslationResult
from ..processing_pipeline import ProcessingPipeline, ProcessingResult
from ..config.schemas import ApplicationConfig
from .main_window import MainWindow


logger = logging.getLogger(__name__)


class PipelineConnector(QObject):
    """
    Connector class that bridges the GUI and processing pipeline.
    
    This class handles:
    - GUI signal connections to pipeline operations
    - Pipeline result callbacks to GUI updates
    - Real-time language switching
    - Settings dialog integration
    - Resource monitoring updates
    """
    
    # Signals for GUI updates
    asr_result_ready = pyqtSignal(object)  # ASRResult
    translation_result_ready = pyqtSignal(object)  # TranslationResult
    processing_error = pyqtSignal(str)  # Error message
    resource_usage_updated = pyqtSignal(float, float, float)  # CPU, Memory, GPU
    pipeline_state_changed = pyqtSignal(str)  # State name
    
    def __init__(self, 
                 main_window: MainWindow,
                 processing_pipeline: Optional[ProcessingPipeline] = None,
                 config: Optional[ApplicationConfig] = None):
        """
        Initialize the pipeline connector.
        
        Args:
            main_window: Main GUI window
            processing_pipeline: Processing pipeline instance
            config: Application configuration
        """
        super().__init__()
        
        self.main_window = main_window
        self.processing_pipeline = processing_pipeline
        self.config = config or ApplicationConfig()
        
        # State tracking
        self.is_connected = False
        self.current_language_pair = ("th", "en")
        self.is_listening = False
        
        # Resource monitoring timer
        self.resource_timer = QTimer()
        self.resource_timer.timeout.connect(self._update_resource_usage)
        self.resource_timer.setInterval(1000)  # Update every second
        
        # Pipeline monitoring timer
        self.pipeline_timer = QTimer()
        self.pipeline_timer.timeout.connect(self._check_pipeline_status)
        self.pipeline_timer.setInterval(500)  # Check every 500ms
        
        logger.info("Pipeline connector initialized")
    
    def connect_pipeline(self, processing_pipeline: ProcessingPipeline) -> bool:
        """
        Connect to a processing pipeline.
        
        Args:
            processing_pipeline: Pipeline to connect to
            
        Returns:
            True if connection successful
        """
        try:
            if self.is_connected:
                self.disconnect_pipeline()
            
            self.processing_pipeline = processing_pipeline
            
            # Connect pipeline callbacks
            self.processing_pipeline.add_result_callback(self._on_processing_result)
            self.processing_pipeline.add_error_callback(self._on_processing_error)
            self.processing_pipeline.add_metrics_callback(self._on_pipeline_metrics)
            
            # Connect GUI signals to pipeline operations
            self._connect_gui_signals()
            
            # Connect internal signals to GUI updates
            self._connect_internal_signals()
            
            # Start monitoring timers
            self.resource_timer.start()
            self.pipeline_timer.start()
            
            self.is_connected = True
            logger.info("Pipeline connector established successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect pipeline: {e}")
            return False
    
    def disconnect_pipeline(self) -> None:
        """Disconnect from the current pipeline."""
        try:
            if not self.is_connected:
                return
            
            # Stop monitoring timers
            self.resource_timer.stop()
            self.pipeline_timer.stop()
            
            # Disconnect GUI signals
            self._disconnect_gui_signals()
            
            # Clear pipeline reference
            self.processing_pipeline = None
            self.is_connected = False
            
            logger.info("Pipeline connector disconnected")
            
        except Exception as e:
            logger.error(f"Error disconnecting pipeline: {e}")
    
    def _connect_gui_signals(self) -> None:
        """Connect GUI signals to pipeline operations."""
        try:
            # Connect start/stop listening signals
            self.main_window.start_listening.connect(self._on_start_listening)
            self.main_window.stop_listening.connect(self._on_stop_listening)
            
            # Connect language change signal
            self.main_window.language_changed.connect(self._on_language_changed)
            
            # Connect settings signal
            self.main_window.settings_requested.connect(self._on_settings_requested)
            
            logger.debug("GUI signals connected to pipeline operations")
            
        except Exception as e:
            logger.error(f"Error connecting GUI signals: {e}")
    
    def _disconnect_gui_signals(self) -> None:
        """Disconnect GUI signals from pipeline operations."""
        try:
            # Disconnect signals
            self.main_window.start_listening.disconnect(self._on_start_listening)
            self.main_window.stop_listening.disconnect(self._on_stop_listening)
            self.main_window.language_changed.disconnect(self._on_language_changed)
            self.main_window.settings_requested.disconnect(self._on_settings_requested)
            
            logger.debug("GUI signals disconnected from pipeline operations")
            
        except Exception as e:
            logger.error(f"Error disconnecting GUI signals: {e}")
    
    def _connect_internal_signals(self) -> None:
        """Connect internal signals to GUI updates."""
        try:
            # Connect result signals
            self.asr_result_ready.connect(self.main_window.display_asr_result)
            self.translation_result_ready.connect(self.main_window.display_translation_result)
            
            # Connect error signal
            self.processing_error.connect(self._handle_processing_error)
            
            # Connect resource usage signal
            self.resource_usage_updated.connect(self.main_window.update_resource_usage)
            
            # Connect pipeline state signal
            self.pipeline_state_changed.connect(self._handle_pipeline_state_change)
            
            logger.debug("Internal signals connected to GUI updates")
            
        except Exception as e:
            logger.error(f"Error connecting internal signals: {e}")
    
    def _on_start_listening(self) -> None:
        """Handle start listening signal from GUI."""
        try:
            if not self.processing_pipeline:
                logger.error("No processing pipeline available")
                return
            
            logger.info("Starting audio capture and processing")
            
            # Start pipeline in a separate thread to avoid blocking GUI
            def start_pipeline():
                try:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    success = loop.run_until_complete(self.processing_pipeline.start())
                    
                    if success:
                        self.is_listening = True
                        self.pipeline_state_changed.emit("listening")
                        logger.info("Processing pipeline started successfully")
                    else:
                        self.processing_error.emit("Failed to start processing pipeline")
                        logger.error("Failed to start processing pipeline")
                        
                except Exception as e:
                    error_msg = f"Error starting pipeline: {str(e)}"
                    self.processing_error.emit(error_msg)
                    logger.error(error_msg)
                finally:
                    loop.close()
            
            # Run in thread to avoid blocking GUI
            import threading
            thread = threading.Thread(target=start_pipeline, daemon=True)
            thread.start()
            
        except Exception as e:
            logger.error(f"Error handling start listening: {e}")
            self.processing_error.emit(f"Failed to start listening: {str(e)}")
    
    def _on_stop_listening(self) -> None:
        """Handle stop listening signal from GUI."""
        try:
            if not self.processing_pipeline:
                logger.error("No processing pipeline available")
                return
            
            logger.info("Stopping audio capture and processing")
            
            # Stop pipeline in a separate thread
            def stop_pipeline():
                try:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    loop.run_until_complete(self.processing_pipeline.stop())
                    
                    self.is_listening = False
                    self.pipeline_state_changed.emit("stopped")
                    logger.info("Processing pipeline stopped successfully")
                    
                except Exception as e:
                    error_msg = f"Error stopping pipeline: {str(e)}"
                    self.processing_error.emit(error_msg)
                    logger.error(error_msg)
                finally:
                    loop.close()
            
            # Run in thread to avoid blocking GUI
            import threading
            thread = threading.Thread(target=stop_pipeline, daemon=True)
            thread.start()
            
        except Exception as e:
            logger.error(f"Error handling stop listening: {e}")
            self.processing_error.emit(f"Failed to stop listening: {str(e)}")
    
    def _on_language_changed(self, source_lang: str, target_lang: str) -> None:
        """Handle language change signal from GUI."""
        try:
            logger.info(f"Language changed to {source_lang} -> {target_lang}")
            
            # Update current language pair
            self.current_language_pair = (source_lang, target_lang)
            
            # If pipeline is running, restart it with new language configuration
            if self.is_listening and self.processing_pipeline:
                logger.info("Restarting pipeline with new language configuration")
                
                def restart_pipeline():
                    try:
                        loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(loop)
                        
                        # Stop current pipeline
                        loop.run_until_complete(self.processing_pipeline.stop())
                        
                        # Update language configuration
                        self._update_pipeline_language_config(source_lang, target_lang)
                        
                        # Restart pipeline
                        success = loop.run_until_complete(self.processing_pipeline.start())
                        
                        if success:
                            self.pipeline_state_changed.emit("listening")
                            logger.info("Pipeline restarted with new language configuration")
                        else:
                            self.processing_error.emit("Failed to restart pipeline with new language")
                            
                    except Exception as e:
                        error_msg = f"Error restarting pipeline: {str(e)}"
                        self.processing_error.emit(error_msg)
                        logger.error(error_msg)
                    finally:
                        loop.close()
                
                # Run in thread
                import threading
                thread = threading.Thread(target=restart_pipeline, daemon=True)
                thread.start()
            
        except Exception as e:
            logger.error(f"Error handling language change: {e}")
            self.processing_error.emit(f"Failed to change language: {str(e)}")
    
    def _update_pipeline_language_config(self, source_lang: str, target_lang: str) -> None:
        """Update pipeline language configuration."""
        try:
            if not self.processing_pipeline:
                return
            
            # Update ASR backend language if needed
            if hasattr(self.processing_pipeline, 'asr_backend'):
                asr_backend = self.processing_pipeline.asr_backend
                if hasattr(asr_backend, 'set_language'):
                    asr_backend.set_language(source_lang)
            
            # Update MT backend language pair
            if hasattr(self.processing_pipeline, 'mt_backend'):
                mt_backend = self.processing_pipeline.mt_backend
                if hasattr(mt_backend, 'set_language_pair'):
                    mt_backend.set_language_pair(source_lang, target_lang)
            
            logger.debug(f"Pipeline language configuration updated to {source_lang}->{target_lang}")
            
        except Exception as e:
            logger.error(f"Error updating pipeline language config: {e}")
    
    def _on_settings_requested(self) -> None:
        """Handle settings request signal from GUI."""
        try:
            logger.info("Settings dialog requested")
            
            # Import settings dialog here to avoid circular imports
            from .settings_dialog import SettingsDialog
            
            # Create and show settings dialog
            settings_dialog = SettingsDialog(self.main_window, self.config)
            
            # Connect settings change signals
            settings_dialog.settings_changed.connect(self._on_settings_changed)
            
            # Show dialog
            settings_dialog.exec()
            
        except Exception as e:
            logger.error(f"Error showing settings dialog: {e}")
            self.processing_error.emit(f"Failed to open settings: {str(e)}")
    
    def _on_settings_changed(self, new_config: ApplicationConfig) -> None:
        """Handle settings change from settings dialog."""
        try:
            logger.info("Settings changed, updating configuration")
            
            # Update configuration
            self.config = new_config
            
            # Apply configuration changes to pipeline if needed
            if self.processing_pipeline:
                self._apply_config_to_pipeline(new_config)
            
            # Update GUI with new configuration
            self._apply_config_to_gui(new_config)
            
            logger.info("Configuration updated successfully")
            
        except Exception as e:
            logger.error(f"Error applying settings changes: {e}")
            self.processing_error.emit(f"Failed to apply settings: {str(e)}")
    
    def _apply_config_to_pipeline(self, config: ApplicationConfig) -> None:
        """Apply configuration changes to the processing pipeline."""
        try:
            # Update pipeline configuration
            if hasattr(self.processing_pipeline, 'config'):
                # Update relevant pipeline settings
                pipeline_config = self.processing_pipeline.config
                pipeline_config.min_confidence_threshold = config.asr.confidence_threshold
                pipeline_config.asr_timeout_ms = config.asr.timeout_ms
                pipeline_config.mt_timeout_ms = config.mt.timeout_ms
                pipeline_config.enable_batch_processing = config.processing.enable_batch_processing
            
            logger.debug("Pipeline configuration updated")
            
        except Exception as e:
            logger.error(f"Error applying config to pipeline: {e}")
    
    def _apply_config_to_gui(self, config: ApplicationConfig) -> None:
        """Apply configuration changes to the GUI."""
        try:
            # Update GUI theme if changed
            if hasattr(self.main_window, '_apply_theme'):
                self.main_window._apply_theme()
            
            # Update other GUI settings
            if hasattr(self.main_window, 'history_panel'):
                self.main_window.history_panel.set_max_items(config.gui.max_history_items)
            
            logger.debug("GUI configuration updated")
            
        except Exception as e:
            logger.error(f"Error applying config to GUI: {e}")
    
    def _on_processing_result(self, result: ProcessingResult) -> None:
        """Handle processing result from pipeline."""
        try:
            if result.success:
                # Emit ASR result if available
                if result.asr_result:
                    self.asr_result_ready.emit(result.asr_result)
                
                # Emit translation result if available
                if result.translation_result:
                    self.translation_result_ready.emit(result.translation_result)
            else:
                # Emit error
                error_msg = result.error_message or "Processing failed"
                self.processing_error.emit(error_msg)
            
        except Exception as e:
            logger.error(f"Error handling processing result: {e}")
    
    def _on_processing_error(self, error_type: str, error: Exception) -> None:
        """Handle processing error from pipeline."""
        try:
            error_msg = f"{error_type}: {str(error)}"
            self.processing_error.emit(error_msg)
            logger.error(f"Processing error: {error_msg}")
            
        except Exception as e:
            logger.error(f"Error handling processing error: {e}")
    
    def _on_pipeline_metrics(self, metrics) -> None:
        """Handle pipeline metrics update."""
        try:
            # Update GUI with performance metrics
            if hasattr(self.main_window, 'metrics_widget'):
                self.main_window.metrics_widget.update_pipeline_metrics(metrics)
            
        except Exception as e:
            logger.error(f"Error handling pipeline metrics: {e}")
    
    def _handle_processing_error(self, error_message: str) -> None:
        """Handle processing error in GUI."""
        try:
            # Update status
            if hasattr(self.main_window, '_update_status'):
                self.main_window._update_status("Error", "#e74c3c")
            
            # Show error in status bar
            if hasattr(self.main_window, 'status_bar'):
                self.main_window.status_bar.showMessage(f"Error: {error_message}", 5000)
            
            # Log error
            logger.error(f"Processing error displayed: {error_message}")
            
        except Exception as e:
            logger.error(f"Error handling processing error in GUI: {e}")
    
    def _handle_pipeline_state_change(self, state: str) -> None:
        """Handle pipeline state change."""
        try:
            # Update GUI based on state
            if state == "listening":
                if hasattr(self.main_window, 'status_panel'):
                    self.main_window.status_panel.set_audio_state("listening")
            elif state == "processing_asr":
                if hasattr(self.main_window, 'status_panel'):
                    self.main_window.status_panel.set_asr_state("processing")
            elif state == "processing_mt":
                if hasattr(self.main_window, 'status_panel'):
                    self.main_window.status_panel.set_mt_state("processing")
            elif state == "completed":
                if hasattr(self.main_window, 'status_panel'):
                    self.main_window.status_panel.set_mt_state("completed")
            elif state == "stopped":
                if hasattr(self.main_window, 'status_panel'):
                    self.main_window.status_panel.reset_all_states()
            
            logger.debug(f"Pipeline state changed to: {state}")
            
        except Exception as e:
            logger.error(f"Error handling pipeline state change: {e}")
    
    def _update_resource_usage(self) -> None:
        """Update resource usage information."""
        try:
            # Get resource usage from system
            import psutil
            
            cpu_percent = psutil.cpu_percent(interval=0.1)
            memory_percent = psutil.virtual_memory().percent
            
            # Get GPU usage if available
            gpu_percent = 0.0
            try:
                import GPUtil
                gpus = GPUtil.getGPUs()
                if gpus:
                    gpu_percent = gpus[0].load * 100
            except ImportError:
                pass
            
            # Emit signal to update GUI
            self.resource_usage_updated.emit(cpu_percent, memory_percent, gpu_percent)
            
        except Exception as e:
            logger.error(f"Error updating resource usage: {e}")
    
    def _check_pipeline_status(self) -> None:
        """Check pipeline status and update GUI accordingly."""
        try:
            if not self.processing_pipeline:
                return
            
            # Check if pipeline is still running
            if hasattr(self.processing_pipeline, 'is_running'):
                is_running = self.processing_pipeline.is_running
                
                # Update GUI state if it doesn't match
                if is_running != self.is_listening:
                    self.is_listening = is_running
                    state = "listening" if is_running else "stopped"
                    self.pipeline_state_changed.emit(state)
            
            # Check for processing state
            if hasattr(self.processing_pipeline, 'is_processing'):
                is_processing = self.processing_pipeline.is_processing
                if is_processing:
                    self.pipeline_state_changed.emit("processing")
            
            # Update audio visualization with real-time data
            if (self.is_listening and 
                hasattr(self.processing_pipeline, 'audio_processor') and
                self.processing_pipeline.audio_processor):
                try:
                    # Get current audio data from processor
                    audio_data = self.processing_pipeline.audio_processor.get_current_audio_data()
                    if audio_data is not None and len(audio_data) > 0:
                        # Update GUI audio visualization
                        if hasattr(self.main_window, 'update_audio_visualization'):
                            self.main_window.update_audio_visualization(audio_data)
                except Exception as audio_error:
                    # Don't log audio errors too frequently to avoid spam
                    pass
            
        except Exception as e:
            logger.error(f"Error checking pipeline status: {e}")
    
    def get_connection_status(self) -> dict:
        """Get connection status information."""
        return {
            "is_connected": self.is_connected,
            "is_listening": self.is_listening,
            "current_language_pair": self.current_language_pair,
            "pipeline_available": self.processing_pipeline is not None,
            "resource_monitoring": self.resource_timer.isActive() if hasattr(self.resource_timer, 'isActive') else False,
            "pipeline_monitoring": self.pipeline_timer.isActive() if hasattr(self.pipeline_timer, 'isActive') else False
        }