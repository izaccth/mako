"""Main application orchestrator for the real-time offline interpretation system."""

import asyncio
import logging
import signal
import sys
import threading
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime
from contextlib import asynccontextmanager

from .config import get_config_manager, get_logger, ApplicationConfig
from .config.error_handling import ErrorRecoveryManager, handle_error, GuiInitializationError
from .config.monitoring import MonitoringManager
from .models.manager import ModelManager
from .asr.manager import ASRManager
from .mt.manager import MTManager
from .audio.processor import AudioProcessor
from .gui.app import InterpretationApp
from .gui.headless_mode import HeadlessMode
from .processing_pipeline import ProcessingPipeline, PipelineConfig, processing_pipeline_context


class ApplicationState:
    """Application state management."""
    
    def __init__(self):
        self.is_running = False
        self.is_listening = False
        self.is_processing = False
        self.startup_complete = False
        self.shutdown_requested = False
        self.current_language_pair = ("th", "en")
        self.processing_stats = {
            "total_sessions": 0,
            "total_translations": 0,
            "average_latency_ms": 0.0,
            "last_activity": None
        }


class ApplicationOrchestrator:
    """
    Main application orchestrator that coordinates all system components.
    
    This class manages the complete application lifecycle including:
    - Component initialization and coordination
    - Startup sequence with model loading
    - Graceful shutdown with resource cleanup
    - Error handling and recovery
    - Performance monitoring
    """
    
    def __init__(self, config_file: Optional[Path] = None):
        """
        Initialize the application orchestrator.
        
        Args:
            config_file: Optional path to configuration file
        """
        self.logger = get_logger(__name__)
        self.config_manager = get_config_manager(config_file)
        self.config = self.config_manager.config
        
        # Application state
        self.state = ApplicationState()
        
        # Core components
        self.error_recovery_manager: Optional[ErrorRecoveryManager] = None
        self.monitoring_manager: Optional[MonitoringManager] = None
        self.model_manager: Optional[ModelManager] = None
        self.asr_manager: Optional[ASRManager] = None
        self.mt_manager: Optional[MTManager] = None
        self.audio_processor: Optional[AudioProcessor] = None
        self.gui_app: Optional[InterpretationApp] = None
        self.headless_mode: Optional[HeadlessMode] = None
        
        # Processing pipeline
        self.processing_pipeline: Optional[ProcessingPipeline] = None
        
        # Event loop and threading
        self.main_loop: Optional[asyncio.AbstractEventLoop] = None
        self.gui_thread: Optional[threading.Thread] = None
        self.processing_tasks: List[asyncio.Task] = []
        
        # Shutdown handling
        self._shutdown_event = asyncio.Event()
        self._cleanup_complete = asyncio.Event()
        
        # Performance tracking
        self.startup_time: Optional[datetime] = None
        self.component_load_times: Dict[str, float] = {}
        
        self.logger.info("Application orchestrator initialized")
    
    async def initialize(self) -> bool:
        """
        Initialize all application components in the correct order.
        
        Returns:
            True if initialization successful, False otherwise
        """
        try:
            self.startup_time = datetime.now()
            self.logger.info("Starting application initialization sequence")
            
            # Initialize core infrastructure components first
            if not await self._initialize_infrastructure():
                return False
            
            # Initialize processing components
            if not await self._initialize_processing_components():
                return False
            
            # Initialize GUI components
            if not await self._initialize_gui():
                return False
            
            # Initialize processing pipeline
            if not await self._initialize_processing_pipeline():
                return False
            
            # Setup component connections
            if not await self._setup_component_connections():
                return False
            
            # Perform initial system health check
            if not await self._perform_health_check():
                return False
            
            self.state.startup_complete = True
            startup_duration = (datetime.now() - self.startup_time).total_seconds()
            self.logger.info(f"Application initialization completed in {startup_duration:.2f}s")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Application initialization failed: {e}")
            handle_error(e, "ApplicationOrchestrator.initialize")
            return False
    
    async def _initialize_infrastructure(self) -> bool:
        """Initialize core infrastructure components."""
        try:
            self.logger.info("Initializing infrastructure components...")
            
            # Error recovery manager
            start_time = datetime.now()
            self.error_recovery_manager = ErrorRecoveryManager()
            self.component_load_times["error_recovery"] = (datetime.now() - start_time).total_seconds()
            
            # Monitoring manager
            start_time = datetime.now()
            if self.config.monitoring.enabled:
                try:
                    # Extract log_dir from monitoring config, use default if None
                    log_dir = None
                    if self.config.monitoring.log_dir:
                        log_dir = Path(self.config.monitoring.log_dir)
                    
                    self.monitoring_manager = MonitoringManager(log_dir=log_dir)
                    self.monitoring_manager.start()
                    self.logger.info("Monitoring manager initialized and started")
                except Exception as e:
                    # Log the error but continue with application startup
                    self.logger.warning(f"Failed to initialize monitoring manager: {e}")
                    self.logger.warning("Application will continue without monitoring capabilities")
                    self.monitoring_manager = None
                    # Log the error for debugging but don't re-raise
                    handle_error(e, "ApplicationOrchestrator._initialize_infrastructure.monitoring", 
                               reraise=False)
            else:
                self.monitoring_manager = None
                self.logger.info("Monitoring is disabled in configuration")
            self.component_load_times["monitoring"] = (datetime.now() - start_time).total_seconds()
            
            # Model manager
            start_time = datetime.now()
            try:
                self.model_manager = ModelManager(
                    system_config=self.config.system,
                    model_config=self.config.model
                )
                await self.model_manager.initialize()
                self.component_load_times["model_manager"] = (datetime.now() - start_time).total_seconds()
            except Exception as e:
                self.logger.error(f"Model manager initialization failed: {e}")
                # Re-raise this error as model manager is critical
                raise
            
            self.logger.info("Infrastructure components initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Infrastructure initialization failed: {e}")
            handle_error(e, "ApplicationOrchestrator._initialize_infrastructure")
            return False
    
    async def _initialize_processing_components(self) -> bool:
        """Initialize audio processing, ASR, and MT components."""
        try:
            self.logger.info("Initializing processing components...")
            
            # Audio processor
            start_time = datetime.now()
            self.audio_processor = AudioProcessor(
                sample_rate=self.config.audio.sample_rate,
                channels=self.config.audio.channels,
                chunk_size=self.config.audio.buffer_size,
                buffer_duration=10.0,  # Default buffer duration
                vad_aggressiveness=2,  # Default VAD aggressiveness
                device_id=int(self.config.audio.device_id) if self.config.audio.device_id and self.config.audio.device_id.isdigit() else None
            )
            await self.audio_processor.initialize()
            self.component_load_times["audio_processor"] = (datetime.now() - start_time).total_seconds()
            
            # ASR manager
            start_time = datetime.now()
            self.asr_manager = ASRManager()
            await self.asr_manager.initialize()
            self.component_load_times["asr_manager"] = (datetime.now() - start_time).total_seconds()
            
            # MT manager
            start_time = datetime.now()
            self.mt_manager = MTManager()
            await self.mt_manager.initialize()
            self.component_load_times["mt_manager"] = (datetime.now() - start_time).total_seconds()
            
            self.logger.info("Processing components initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Processing components initialization failed: {e}")
            handle_error(e, "ApplicationOrchestrator._initialize_processing_components")
            return False
    
    async def _initialize_processing_pipeline(self) -> bool:
        """Initialize the end-to-end processing pipeline."""
        try:
            self.logger.info("Initializing processing pipeline...")
            
            # Validate required components
            if not all([self.audio_processor, self.asr_manager, self.mt_manager]):
                self.logger.error("Required components not available for pipeline")
                return False
            
            start_time = datetime.now()
            
            # Create pipeline configuration
            pipeline_config = PipelineConfig(
                max_concurrent_processing=3,
                audio_chunk_timeout_ms=5000,
                asr_timeout_ms=2000,
                mt_timeout_ms=1000,
                min_confidence_threshold=0.5,
                enable_batch_processing=False,  # Start with single processing
                enable_result_caching=True,
                enable_performance_monitoring=True,
                retry_attempts=2
            )
            
            # Get ASR and MT backends from managers
            asr_backend = await self._get_primary_asr_backend()
            mt_backend = await self._get_primary_mt_backend()
            
            if not asr_backend or not mt_backend:
                self.logger.error("Failed to get ASR or MT backends for pipeline")
                return False
            
            # Create processing pipeline
            self.processing_pipeline = ProcessingPipeline(
                audio_processor=self.audio_processor,
                asr_backend=asr_backend,
                mt_backend=mt_backend,
                config=pipeline_config,
                error_recovery_manager=self.error_recovery_manager,
                monitoring_manager=self.monitoring_manager
            )
            
            self.component_load_times["processing_pipeline"] = (datetime.now() - start_time).total_seconds()
            self.logger.info("Processing pipeline initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Processing pipeline initialization failed: {e}")
            handle_error(e, "ApplicationOrchestrator._initialize_processing_pipeline")
            return False
    
    async def _get_primary_asr_backend(self):
        """Get the primary ASR backend from the ASR manager."""
        try:
            if hasattr(self.asr_manager, 'get_primary_backend'):
                return await self.asr_manager.get_primary_backend()
            elif hasattr(self.asr_manager, 'current_backend'):
                return self.asr_manager.current_backend
            else:
                # Fallback: assume the manager itself implements the interface
                return self.asr_manager
        except Exception as e:
            self.logger.error(f"Failed to get primary ASR backend: {e}")
            return None
    
    async def _get_primary_mt_backend(self):
        """Get the primary MT backend from the MT manager."""
        try:
            if hasattr(self.mt_manager, 'get_primary_backend'):
                return await self.mt_manager.get_primary_backend()
            elif hasattr(self.mt_manager, 'current_backend'):
                return self.mt_manager.current_backend
            else:
                # Fallback: assume the manager itself implements the interface
                return self.mt_manager
        except Exception as e:
            self.logger.error(f"Failed to get primary MT backend: {e}")
            return None
    
    async def _initialize_gui(self) -> bool:
        """Initialize GUI components with platform compatibility or headless mode."""
        try:
            start_time = datetime.now()
            
            # Check if headless mode is requested or required
            headless_requested = getattr(self.config, 'headless_mode', False)
            
            # Initialize headless mode detector for environment check
            headless_detector = HeadlessMode(self.config)
            headless_environment = headless_detector.is_headless_environment()
            
            if headless_requested or headless_environment:
                self.logger.info("Initializing headless mode...")
                self.headless_mode = headless_detector
                self.component_load_times["headless"] = (datetime.now() - start_time).total_seconds()
                self.logger.info("Headless mode initialized successfully")
                return True
            
            # Try to initialize GUI with platform compatibility
            self.logger.info("Initializing GUI components with platform compatibility...")
            
            try:
                # Import platform compatibility components
                from .gui.platform_compatibility import PlatformCompatibilityManager
                from .gui.initialization_service import GuiInitializationService
                from .gui.error_recovery import GuiErrorRecovery
                from .gui.platform_diagnostics import LinuxPlatformDiagnostics
                
                # Initialize platform compatibility manager
                platform_manager = PlatformCompatibilityManager(self.config)
                
                # Initialize GUI initialization service
                gui_service = GuiInitializationService(platform_manager)
                
                # Initialize error recovery system
                error_recovery = GuiErrorRecovery(self.config.gui)
                
                # Attempt GUI initialization with platform compatibility
                gui_result = await gui_service.initialize_gui(self.config)
                
                if gui_result.success:
                    self.logger.info(f"GUI initialized successfully with plugin: {gui_result.plugin_used}")
                    
                    # Create InterpretationApp with the initialized QApplication
                    interpretation_app = await gui_service.create_interpretation_app(self.config)
                    
                    if interpretation_app:
                        self.gui_app = interpretation_app
                        
                        # Setup GUI in separate thread to avoid blocking
                        def setup_gui():
                            try:
                                # The QApplication is already created by the service
                                self.gui_app.create_main_window()
                                self.logger.info("GUI setup completed")
                            except Exception as e:
                                self.logger.error(f"GUI setup failed: {e}")
                                raise
                        
                        # Run GUI setup in thread
                        self.gui_thread = threading.Thread(target=setup_gui, daemon=True)
                        self.gui_thread.start()
                        self.gui_thread.join(timeout=10.0)  # Wait up to 10 seconds
                        
                        if self.gui_thread.is_alive():
                            self.logger.error("GUI setup timed out")
                            raise RuntimeError("GUI setup timeout")
                        
                        self.component_load_times["gui"] = (datetime.now() - start_time).total_seconds()
                        self.logger.info("GUI components initialized successfully")
                        return True
                    else:
                        self.logger.error("Failed to create InterpretationApp")
                        raise RuntimeError("InterpretationApp creation failed")
                else:
                    # GUI initialization failed, handle with error recovery
                    self.logger.warning(f"GUI initialization failed: {gui_result.error_message}")
                    
                    # Generate diagnostic report
                    if gui_result.diagnostic_info:
                        diagnostics = LinuxPlatformDiagnostics()
                        diagnostic_summary = diagnostics.generate_platform_compatibility_summary(
                            gui_result.diagnostic_info.platform_info,
                            gui_result.diagnostic_info.dependency_status
                        )
                        self.logger.info(f"Platform compatibility summary:\n{diagnostic_summary}")
                    
                    # Attempt error recovery
                    recovery_context = {
                        "gui_result": gui_result,
                        "initialization_attempts": gui_result.attempts_made,
                        "fallback_attempted": gui_result.fallback_attempted
                    }
                    
                    # Create a generic error for recovery
                    gui_error = GuiInitializationError(gui_result.error_message or "GUI initialization failed")
                    recovery_result = await error_recovery.handle_gui_error(gui_error, recovery_context)
                    
                    if recovery_result.success and recovery_result.fallback_mode == "headless":
                        # Graceful degradation to headless mode
                        self.logger.info("Gracefully degrading to headless mode after GUI failure")
                        self.gui_app = None
                        self.headless_mode = headless_detector
                        
                        # Enable headless mode in error recovery
                        await error_recovery.enable_headless_fallback()
                        
                        self.component_load_times["headless_fallback"] = (datetime.now() - start_time).total_seconds()
                        self.logger.info("Headless mode fallback initialized successfully")
                        
                        # Log user guidance
                        if recovery_result.user_guidance:
                            for guidance in recovery_result.user_guidance:
                                self.logger.info(f"User guidance: {guidance}")
                        
                        return True
                    else:
                        # Recovery failed
                        self.logger.error(f"GUI error recovery failed: {recovery_result.error_message}")
                        raise RuntimeError(f"GUI initialization and recovery failed: {recovery_result.error_message}")
                
            except Exception as gui_error:
                self.logger.warning(f"GUI initialization with platform compatibility failed: {gui_error}")
                self.logger.info("Attempting basic fallback to headless mode...")
                
                # Basic fallback to headless mode without platform compatibility
                self.gui_app = None
                self.headless_mode = HeadlessMode(self.config)
                self.component_load_times["headless_fallback"] = (datetime.now() - start_time).total_seconds()
                self.logger.info("Basic headless mode fallback initialized successfully")
                return True
            
        except Exception as e:
            self.logger.error(f"GUI/Headless initialization failed: {e}")
            handle_error(e, "ApplicationOrchestrator._initialize_gui")
            return False
    
    async def _setup_component_connections(self) -> bool:
        """Setup connections and communication between components."""
        try:
            self.logger.info("Setting up component connections...")
            
            # Setup GUI pipeline connector if GUI is available
            if self.processing_pipeline and self.gui_app and self.gui_app.main_window:
                from .gui.pipeline_connector import PipelineConnector
                
                self.pipeline_connector = PipelineConnector(
                    main_window=self.gui_app.main_window,
                    processing_pipeline=self.processing_pipeline,
                    config=self.config
                )
                
                # Connect the pipeline to GUI
                if not self.pipeline_connector.connect_pipeline(self.processing_pipeline):
                    self.logger.error("Failed to connect pipeline to GUI")
                    return False
                
                self.logger.info("Pipeline connector established successfully")
            
            # Setup headless mode pipeline connection if in headless mode
            elif self.processing_pipeline and self.headless_mode:
                self.headless_mode.set_processing_pipeline(self.processing_pipeline)
                self.logger.info("Headless mode pipeline connection established")
            
            # Setup configuration change notifications
            if hasattr(self.config_manager, 'add_config_watcher'):
                self.config_manager.add_config_watcher(self._on_config_changed)
            
            # Setup monitoring callbacks
            if self.monitoring_manager and hasattr(self.monitoring_manager, 'add_alert_callback'):
                try:
                    self.monitoring_manager.add_alert_callback(self._on_system_alert)
                except Exception as e:
                    # Log monitoring callback setup error but continue
                    self.logger.warning(f"Failed to setup monitoring alert callback: {e}")
                    # Continue without alert callbacks
            
            self.logger.info("Component connections established successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Component connection setup failed: {e}")
            handle_error(e, "ApplicationOrchestrator._setup_component_connections")
            return False
    
    async def _perform_health_check(self) -> bool:
        """Perform initial system health check."""
        try:
            self.logger.info("Performing initial system health check...")
            
            health_status = {}
            
            # Check model manager
            if self.model_manager:
                health_status["model_manager"] = await self.model_manager.health_check()
            
            # Check ASR manager
            if self.asr_manager:
                health_status["asr_manager"] = await self.asr_manager.health_check()
            
            # Check MT manager
            if self.mt_manager:
                health_status["mt_manager"] = await self.mt_manager.health_check()
            
            # Check audio processor
            if self.audio_processor:
                health_status["audio_processor"] = await self.audio_processor.health_check()
            
            # Check processing pipeline
            if self.processing_pipeline:
                health_status["processing_pipeline"] = await self.processing_pipeline.health_check()
            
            # Check monitoring
            if self.monitoring_manager:
                try:
                    health_status["monitoring"] = self.monitoring_manager.get_system_health()
                except Exception as e:
                    # Log monitoring health check error but continue
                    self.logger.warning(f"Failed to get monitoring system health: {e}")
                    health_status["monitoring"] = False
            
            # Evaluate overall health
            failed_components = [comp for comp, status in health_status.items() if not status]
            
            if failed_components:
                self.logger.warning(f"Health check failed for components: {failed_components}")
                # Continue with warnings but don't fail startup
            
            self.logger.info("System health check completed")
            return True
            
        except Exception as e:
            self.logger.error(f"Health check failed: {e}")
            handle_error(e, "ApplicationOrchestrator._perform_health_check")
            return False
    
    async def run(self) -> int:
        """
        Run the main application event loop.
        
        Returns:
            Exit code (0 for success, non-zero for error)
        """
        try:
            self.logger.info("Starting main application event loop")
            self.state.is_running = True
            
            # Setup signal handlers for graceful shutdown
            self._setup_signal_handlers()
            
            # Start GUI or headless mode
            gui_thread = None
            if self.gui_app:
                gui_thread = threading.Thread(
                    target=self._run_gui,
                    daemon=False
                )
                gui_thread.start()
            elif self.headless_mode:
                # Run headless mode in the main event loop
                self.logger.info("Running in headless mode")
                return await self._run_headless()
            
            # Start background processing tasks
            await self._start_background_tasks()
            
            # Wait for shutdown signal
            await self._shutdown_event.wait()
            
            # Perform graceful shutdown
            await self.shutdown()
            
            # Wait for GUI thread to complete
            if gui_thread and gui_thread.is_alive():
                gui_thread.join(timeout=5.0)
            
            self.logger.info("Application event loop completed")
            return 0
            
        except Exception as e:
            self.logger.error(f"Application event loop failed: {e}")
            handle_error(e, "ApplicationOrchestrator.run")
            return 1
    
    def _run_gui(self) -> None:
        """Run GUI application in separate thread."""
        try:
            if self.gui_app:
                exit_code = self.gui_app.run()
                self.logger.info(f"GUI application exited with code: {exit_code}")
                # Signal main loop to shutdown when GUI closes
                asyncio.run_coroutine_threadsafe(
                    self._shutdown_event.set(),
                    self.main_loop
                )
        except Exception as e:
            self.logger.error(f"GUI thread error: {e}")
            handle_error(e, "ApplicationOrchestrator._run_gui")
    
    async def _run_headless(self) -> int:
        """Run headless mode."""
        try:
            if not self.headless_mode:
                self.logger.error("Headless mode not initialized")
                return 1
            
            # Start background processing tasks
            await self._start_background_tasks()
            
            # Run headless interactive session
            exit_code = await self.headless_mode.run_interactive()
            
            # Perform graceful shutdown
            await self.shutdown()
            
            return exit_code
            
        except Exception as e:
            self.logger.error(f"Headless mode error: {e}")
            handle_error(e, "ApplicationOrchestrator._run_headless")
            return 1
    
    async def _start_background_tasks(self) -> None:
        """Start background processing tasks."""
        try:
            # System monitoring task
            if self.monitoring_manager:
                task = asyncio.create_task(self._monitoring_task())
                self.processing_tasks.append(task)
            
            # Model health monitoring task
            if self.model_manager:
                task = asyncio.create_task(self._model_health_task())
                self.processing_tasks.append(task)
            
            # Performance optimization task
            task = asyncio.create_task(self._performance_optimization_task())
            self.processing_tasks.append(task)
            
            self.logger.info(f"Started {len(self.processing_tasks)} background tasks")
            
        except Exception as e:
            self.logger.error(f"Failed to start background tasks: {e}")
            handle_error(e, "ApplicationOrchestrator._start_background_tasks")
    
    async def _monitoring_task(self) -> None:
        """Background task for system monitoring."""
        try:
            while self.state.is_running and not self._shutdown_event.is_set():
                if self.monitoring_manager:
                    try:
                        await self.monitoring_manager.collect_metrics()
                    except Exception as e:
                        # Log monitoring errors but don't stop the task
                        self.logger.warning(f"Failed to collect monitoring metrics: {e}")
                        # Continue monitoring despite individual failures
                await asyncio.sleep(5.0)  # Monitor every 5 seconds
        except asyncio.CancelledError:
            self.logger.info("Monitoring task cancelled")
        except Exception as e:
            self.logger.error(f"Monitoring task error: {e}")
            handle_error(e, "ApplicationOrchestrator._monitoring_task")
    
    async def _model_health_task(self) -> None:
        """Background task for model health monitoring."""
        try:
            while self.state.is_running and not self._shutdown_event.is_set():
                if self.model_manager:
                    await self.model_manager.check_model_health()
                await asyncio.sleep(30.0)  # Check every 30 seconds
        except asyncio.CancelledError:
            self.logger.info("Model health task cancelled")
        except Exception as e:
            self.logger.error(f"Model health task error: {e}")
            handle_error(e, "ApplicationOrchestrator._model_health_task")
    
    async def _performance_optimization_task(self) -> None:
        """Background task for performance optimization."""
        try:
            while self.state.is_running and not self._shutdown_event.is_set():
                # Perform periodic optimization
                await self._optimize_performance()
                await asyncio.sleep(60.0)  # Optimize every minute
        except asyncio.CancelledError:
            self.logger.info("Performance optimization task cancelled")
        except Exception as e:
            self.logger.error(f"Performance optimization task error: {e}")
            handle_error(e, "ApplicationOrchestrator._performance_optimization_task")
    
    async def _optimize_performance(self) -> None:
        """Perform performance optimization."""
        try:
            # Optimize model cache
            if self.model_manager:
                await self.model_manager.optimize_cache()
            
            # Optimize audio buffer
            if self.audio_processor:
                await self.audio_processor.optimize_buffers()
            
            # Check memory usage and trigger cleanup if needed
            if self.monitoring_manager:
                try:
                    memory_usage = self.monitoring_manager.get_memory_usage()
                    if memory_usage > 0.8:  # 80% memory usage
                        self.logger.info("High memory usage detected, triggering cleanup")
                        await self._trigger_memory_cleanup()
                except Exception as e:
                    # Log monitoring error but continue with optimization
                    self.logger.warning(f"Failed to get memory usage from monitoring: {e}")
                    # Continue without memory-based cleanup
            
        except Exception as e:
            self.logger.error(f"Performance optimization failed: {e}")
            handle_error(e, "ApplicationOrchestrator._optimize_performance")
    
    async def _trigger_memory_cleanup(self) -> None:
        """Trigger memory cleanup across all components."""
        try:
            # Cleanup model cache
            if self.model_manager:
                await self.model_manager.cleanup_unused_models()
            
            # Cleanup audio buffers
            if self.audio_processor:
                await self.audio_processor.cleanup_buffers()
            
            # Force garbage collection
            import gc
            gc.collect()
            
            self.logger.info("Memory cleanup completed")
            
        except Exception as e:
            self.logger.error(f"Memory cleanup failed: {e}")
            handle_error(e, "ApplicationOrchestrator._trigger_memory_cleanup")
    
    def _setup_signal_handlers(self) -> None:
        """Setup signal handlers for graceful shutdown."""
        def signal_handler(signum, frame):
            self.logger.info(f"Received signal {signum}, initiating graceful shutdown")
            if self.main_loop and self.main_loop.is_running():
                asyncio.run_coroutine_threadsafe(
                    self._shutdown_event.set(),
                    self.main_loop
                )
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    async def shutdown(self) -> None:
        """
        Perform graceful shutdown of all components.
        """
        try:
            self.logger.info("Starting graceful shutdown sequence")
            self.state.shutdown_requested = True
            self.state.is_running = False
            
            # Stop listening if active
            if self.state.is_listening:
                await self.stop_listening()
            
            # Cancel background tasks
            for task in self.processing_tasks:
                if not task.done():
                    task.cancel()
            
            # Wait for tasks to complete
            if self.processing_tasks:
                await asyncio.gather(*self.processing_tasks, return_exceptions=True)
            
            # Shutdown components in reverse order
            await self._shutdown_components()
            
            # Final cleanup
            await self._final_cleanup()
            
            self._cleanup_complete.set()
            self.logger.info("Graceful shutdown completed")
            
        except Exception as e:
            self.logger.error(f"Shutdown error: {e}")
            handle_error(e, "ApplicationOrchestrator.shutdown")
    
    async def _shutdown_components(self) -> None:
        """Shutdown all components in the correct order."""
        try:
            # Shutdown pipeline connector first
            if hasattr(self, 'pipeline_connector') and self.pipeline_connector:
                self.logger.info("Shutting down pipeline connector...")
                self.pipeline_connector.disconnect_pipeline()
            
            # Shutdown GUI first
            if self.gui_app:
                self.logger.info("Shutting down GUI...")
                # GUI shutdown is handled by the GUI thread
            
            # Shutdown processing pipeline first
            if self.processing_pipeline:
                self.logger.info("Shutting down processing pipeline...")
                await self.processing_pipeline.stop()
            
            # Shutdown processing components
            if self.audio_processor:
                self.logger.info("Shutting down audio processor...")
                if hasattr(self.audio_processor, 'shutdown'):
                    await self.audio_processor.shutdown()
                else:
                    self.audio_processor.stop_capture()
            
            if self.asr_manager:
                self.logger.info("Shutting down ASR manager...")
                if hasattr(self.asr_manager, 'shutdown'):
                    await self.asr_manager.shutdown()
                else:
                    self.asr_manager.unload_all_models()
            
            if self.mt_manager:
                self.logger.info("Shutting down MT manager...")
                if hasattr(self.mt_manager, 'shutdown'):
                    await self.mt_manager.shutdown()
                else:
                    self.mt_manager.unload_models()
            
            # Shutdown infrastructure components
            if self.model_manager:
                self.logger.info("Shutting down model manager...")
                if hasattr(self.model_manager, 'shutdown'):
                    await self.model_manager.shutdown()
            
            if self.monitoring_manager:
                self.logger.info("Shutting down monitoring manager...")
                try:
                    if hasattr(self.monitoring_manager, 'shutdown'):
                        await self.monitoring_manager.shutdown()
                except Exception as e:
                    # Log monitoring shutdown error but continue with other shutdowns
                    self.logger.warning(f"Failed to shutdown monitoring manager: {e}")
                    # Continue with shutdown process
            
            self.logger.info("All components shut down successfully")
            
        except Exception as e:
            self.logger.error(f"Component shutdown error: {e}")
            handle_error(e, "ApplicationOrchestrator._shutdown_components")
    
    async def _final_cleanup(self) -> None:
        """Perform final cleanup operations."""
        try:
            # Save final configuration
            if self.config_manager:
                self.config_manager.save_config()
            
            # Log final statistics
            if self.startup_time:
                total_runtime = (datetime.now() - self.startup_time).total_seconds()
                self.logger.info(f"Total application runtime: {total_runtime:.2f}s")
            
            # Log component load times
            for component, load_time in self.component_load_times.items():
                self.logger.info(f"{component} load time: {load_time:.2f}s")
            
            # Log processing statistics
            stats = self.state.processing_stats
            self.logger.info(f"Processing statistics: {stats}")
            
        except Exception as e:
            self.logger.error(f"Final cleanup error: {e}")
            handle_error(e, "ApplicationOrchestrator._final_cleanup")
    
    # Callback methods for component integration
    
    def _on_config_changed(self, new_config: ApplicationConfig) -> None:
        """Handle configuration changes."""
        try:
            self.logger.info("Configuration changed, updating components")
            self.config = new_config
            
            # Update pipeline connector if it exists
            if hasattr(self, 'pipeline_connector') and self.pipeline_connector:
                self.pipeline_connector._on_settings_changed(new_config)
            
        except Exception as e:
            self.logger.error(f"Error handling config change: {e}")
            handle_error(e, "ApplicationOrchestrator._on_config_changed")
    
    # Public API methods for GUI and external control
    
    async def start_listening(self) -> bool:
        """Start audio capture and processing."""
        try:
            if self.state.is_listening:
                self.logger.warning("Already listening")
                return True
            
            self.logger.info("Starting audio capture and processing")
            
            if not self.processing_pipeline:
                self.logger.error("Processing pipeline not initialized")
                return False
            
            # Start processing pipeline
            if not await self.processing_pipeline.start():
                self.logger.error("Failed to start processing pipeline")
                return False
            
            self.state.is_listening = True
            self.state.processing_stats["total_sessions"] += 1
            self.state.processing_stats["last_activity"] = datetime.now().isoformat()
            
            self.logger.info("Processing pipeline started successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to start listening: {e}")
            handle_error(e, "ApplicationOrchestrator.start_listening")
            return False
    
    async def stop_listening(self) -> bool:
        """Stop audio capture and processing."""
        try:
            if not self.state.is_listening:
                self.logger.warning("Not currently listening")
                return True
            
            self.logger.info("Stopping audio capture and processing")
            
            if not self.processing_pipeline:
                self.logger.error("Processing pipeline not available")
                return False
            
            # Stop processing pipeline
            await self.processing_pipeline.stop()
            
            self.state.is_listening = False
            self.state.processing_stats["last_activity"] = datetime.now().isoformat()
            
            self.logger.info("Processing pipeline stopped successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to stop listening: {e}")
            handle_error(e, "ApplicationOrchestrator.stop_listening")
            return False
    
    async def change_language_pair(self, source_lang: str, target_lang: str) -> bool:
        """Change the language pair for processing."""
        try:
            self.logger.info(f"Changing language pair to {source_lang} -> {target_lang}")
            
            # Update state
            self.state.current_language_pair = (source_lang, target_lang)
            
            # Update processing components if needed
            if self.asr_manager and hasattr(self.asr_manager, 'set_language'):
                self.asr_manager.set_language(source_lang)
            
            if self.mt_manager and hasattr(self.mt_manager, 'set_language_pair'):
                self.mt_manager.set_language_pair(source_lang, target_lang)
            
            self.logger.info("Language pair changed successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to change language pair: {e}")
            handle_error(e, "ApplicationOrchestrator.change_language_pair")
            return False
    
    async def show_settings(self) -> None:
        """Show settings dialog."""
        try:
            self.logger.info("Settings dialog requested")
            
            # This will be handled by the pipeline connector
            # which will show the settings dialog
            
        except Exception as e:
            self.logger.error(f"Error showing settings: {e}")
            handle_error(e, "ApplicationOrchestrator.show_settings")
            
            self.logger.info("Stopping audio capture and processing")
            
            if self.processing_pipeline:
                await self.processing_pipeline.stop()
            
            self.state.is_listening = False
            self.state.is_processing = False
            
            self.logger.info("Processing pipeline stopped successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to stop listening: {e}")
            handle_error(e, "ApplicationOrchestrator.stop_listening")
            return False
    
    async def change_language_pair(self, source_lang: str, target_lang: str) -> bool:
        """Change the active language pair."""
        try:
            self.logger.info(f"Changing language pair to {source_lang} -> {target_lang}")
            
            # Update state
            self.state.current_language_pair = (source_lang, target_lang)
            
            # Update ASR manager
            if self.asr_manager:
                await self.asr_manager.set_source_language(source_lang)
            
            # Update MT manager
            if self.mt_manager:
                await self.mt_manager.set_language_pair(source_lang, target_lang)
            
            self.logger.info("Language pair changed successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to change language pair: {e}")
            handle_error(e, "ApplicationOrchestrator.change_language_pair", 
                        source_lang=source_lang, target_lang=target_lang)
            return False
    
    async def show_settings(self) -> None:
        """Show application settings dialog."""
        try:
            self.logger.info("Showing settings dialog")
            
            if self.gui_app and self.gui_app.main_window:
                # This will be handled by the GUI
                pass
            
        except Exception as e:
            self.logger.error(f"Failed to show settings: {e}")
            handle_error(e, "ApplicationOrchestrator.show_settings")
    
    def _on_config_changed(self, config: ApplicationConfig) -> None:
        """Handle configuration changes."""
        try:
            self.logger.info("Configuration changed, updating components")
            
            # Update component configurations
            # This would trigger component reconfiguration
            
        except Exception as e:
            self.logger.error(f"Failed to handle config change: {e}")
            handle_error(e, "ApplicationOrchestrator._on_config_changed")
    
    def _on_system_alert(self, alert_type: str, message: str, severity: str) -> None:
        """Handle system alerts from monitoring."""
        try:
            self.logger.warning(f"System alert [{severity}] {alert_type}: {message}")
            
            # Handle critical alerts
            if severity == "critical":
                if "memory" in alert_type.lower():
                    asyncio.create_task(self._trigger_memory_cleanup())
                elif "temperature" in alert_type.lower():
                    # Trigger thermal management
                    pass
            
        except Exception as e:
            self.logger.error(f"Failed to handle system alert: {e}")
            handle_error(e, "ApplicationOrchestrator._on_system_alert")
    
    def _on_processing_result(self, result) -> None:
        """Handle processing results from the pipeline."""
        try:
            # Update application statistics
            if result.success:
                self.state.processing_stats["total_translations"] += 1
                
                # Update average latency
                current_avg = self.state.processing_stats["average_latency_ms"]
                total_translations = self.state.processing_stats["total_translations"]
                
                if current_avg == 0:
                    self.state.processing_stats["average_latency_ms"] = result.total_processing_time_ms
                else:
                    # Moving average
                    self.state.processing_stats["average_latency_ms"] = (
                        (current_avg * (total_translations - 1) + result.total_processing_time_ms) / total_translations
                    )
            
            self.state.processing_stats["last_activity"] = datetime.now().isoformat()
            
            # Forward result to GUI if available
            if self.gui_app and self.gui_app.main_window and hasattr(self.gui_app.main_window, 'display_translation_result'):
                try:
                    self.gui_app.main_window.display_translation_result(result)
                except Exception as e:
                    self.logger.error(f"Failed to display result in GUI: {e}")
            
            # Log successful translations
            if result.success and result.translation_result:
                self.logger.info(
                    f"Translation completed: '{result.asr_result.text[:30]}...' -> "
                    f"'{result.translation_result.target_text[:30]}...' "
                    f"({result.total_processing_time_ms}ms)"
                )
            elif not result.success:
                self.logger.warning(f"Translation failed: {result.error_message}")
            
        except Exception as e:
            self.logger.error(f"Failed to handle processing result: {e}")
            handle_error(e, "ApplicationOrchestrator._on_processing_result")
    
    def _on_pipeline_metrics(self, metrics) -> None:
        """Handle pipeline metrics updates."""
        try:
            # Log metrics periodically
            if metrics.total_translations > 0 and metrics.total_translations % 10 == 0:
                self.logger.info(
                    f"Pipeline metrics: {metrics.total_translations} translations, "
                    f"{metrics.average_latency_ms:.1f}ms avg latency, "
                    f"{metrics.current_throughput:.2f} translations/sec, "
                    f"{metrics.error_rate:.2%} error rate"
                )
            
            # Forward metrics to monitoring if available
            if self.monitoring_manager and hasattr(self.monitoring_manager, 'update_pipeline_metrics'):
                try:
                    self.monitoring_manager.update_pipeline_metrics(metrics)
                except Exception as e:
                    self.logger.error(f"Failed to update monitoring metrics: {e}")
            
        except Exception as e:
            self.logger.error(f"Failed to handle pipeline metrics: {e}")
            handle_error(e, "ApplicationOrchestrator._on_pipeline_metrics")
    
    def get_application_status(self) -> Dict[str, Any]:
        """Get current application status."""
        return {
            "is_running": self.state.is_running,
            "is_listening": self.state.is_listening,
            "is_processing": self.state.is_processing,
            "startup_complete": self.state.startup_complete,
            "current_language_pair": self.state.current_language_pair,
            "processing_stats": self.state.processing_stats.copy(),
            "component_load_times": self.component_load_times.copy()
        }


# Context manager for application lifecycle
@asynccontextmanager
async def application_context(config_file: Optional[Path] = None, headless: bool = False):
    """
    Async context manager for application lifecycle.
    
    Args:
        config_file: Optional path to configuration file
        headless: Run in headless mode
        
    Yields:
        ApplicationOrchestrator instance
    """
    orchestrator = ApplicationOrchestrator(config_file)
    
    # Set headless mode in config if requested
    if headless:
        orchestrator.config.headless_mode = True
    
    try:
        # Initialize application
        if not await orchestrator.initialize():
            raise RuntimeError("Application initialization failed")
        
        # Set main loop reference
        orchestrator.main_loop = asyncio.get_running_loop()
        
        # Set running state for testing scenarios
        # This allows tests to verify the application is properly initialized and ready to run
        orchestrator.state.is_running = True
        
        yield orchestrator
        
    finally:
        # Reset running state before shutdown
        orchestrator.state.is_running = False
        
        # Ensure cleanup
        await orchestrator.shutdown()
        await orchestrator._cleanup_complete.wait()