"""Tests for the application orchestrator."""

import pytest
import asyncio
import threading
import time
from pathlib import Path
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from datetime import datetime

from src.app_orchestrator import ApplicationOrchestrator, ApplicationState, application_context
from src.config.schemas import ApplicationConfig


class TestApplicationState:
    """Test application state management."""
    
    def test_initial_state(self):
        """Test initial application state."""
        state = ApplicationState()
        
        assert not state.is_running
        assert not state.is_listening
        assert not state.is_processing
        assert not state.startup_complete
        assert not state.shutdown_requested
        assert state.current_language_pair == ("th", "en")
        assert state.processing_stats["total_sessions"] == 0
        assert state.processing_stats["total_translations"] == 0
        assert state.processing_stats["average_latency_ms"] == 0.0
        assert state.processing_stats["last_activity"] is None


class TestApplicationOrchestrator:
    """Test application orchestrator functionality."""
    
    @pytest.fixture
    def mock_config(self):
        """Create mock configuration."""
        config = Mock(spec=ApplicationConfig)
        config.asr = Mock()
        config.mt = Mock()
        config.audio = Mock()
        config.model = Mock()  # Fixed: should be 'model' not 'models'
        
        # Properly mock monitoring config
        config.monitoring = Mock()
        config.monitoring.enabled = True
        config.monitoring.log_dir = "/tmp/test_logs"
        
        return config
    
    @pytest.fixture
    def mock_config_manager(self, mock_config):
        """Create mock configuration manager."""
        config_manager = Mock()
        config_manager.config = mock_config
        config_manager.add_config_watcher = Mock()
        config_manager.save_config = Mock(return_value=True)
        return config_manager
    
    @pytest.fixture
    def orchestrator(self, mock_config_manager):
        """Create orchestrator instance with mocked dependencies."""
        with patch('src.app_orchestrator.get_config_manager', return_value=mock_config_manager):
            return ApplicationOrchestrator()
    
    def test_initialization(self, orchestrator):
        """Test orchestrator initialization."""
        assert orchestrator.state is not None
        assert isinstance(orchestrator.state, ApplicationState)
        assert orchestrator.config_manager is not None
        assert orchestrator.config is not None
        assert orchestrator.processing_tasks == []
        assert orchestrator.component_load_times == {}
    
    @pytest.mark.asyncio
    async def test_initialize_infrastructure_success(self, orchestrator):
        """Test successful infrastructure initialization."""
        # Mock all infrastructure components
        with patch('src.app_orchestrator.ErrorRecoveryManager') as mock_error_mgr, \
             patch('src.app_orchestrator.MonitoringManager') as mock_monitoring_mgr, \
             patch('src.app_orchestrator.ModelManager') as mock_model_mgr:
            
            # Setup mocks
            mock_monitoring_instance = AsyncMock()
            mock_monitoring_mgr.return_value = mock_monitoring_instance
            
            mock_model_instance = AsyncMock()
            mock_model_mgr.return_value = mock_model_instance
            
            # Test initialization
            result = await orchestrator._initialize_infrastructure()
            
            assert result is True
            assert orchestrator.error_recovery_manager is not None
            assert orchestrator.monitoring_manager is not None
            assert orchestrator.model_manager is not None
            
            # Verify component initialization was called
            mock_monitoring_instance.start.assert_called_once()
            mock_model_instance.initialize.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_initialize_infrastructure_failure(self, orchestrator):
        """Test infrastructure initialization failure."""
        with patch('src.app_orchestrator.ErrorRecoveryManager', side_effect=Exception("Init failed")):
            result = await orchestrator._initialize_infrastructure()
            assert result is False
    
    @pytest.mark.asyncio
    async def test_initialize_processing_components_success(self, orchestrator):
        """Test successful processing components initialization."""
        # Setup mock model manager
        orchestrator.model_manager = Mock()
        orchestrator.monitoring_manager = Mock()
        
        with patch('src.app_orchestrator.AudioProcessor') as mock_audio, \
             patch('src.app_orchestrator.ASRManager') as mock_asr, \
             patch('src.app_orchestrator.MTManager') as mock_mt:
            
            # Setup mocks
            mock_audio_instance = AsyncMock()
            mock_audio.return_value = mock_audio_instance
            
            mock_asr_instance = AsyncMock()
            mock_asr.return_value = mock_asr_instance
            
            mock_mt_instance = AsyncMock()
            mock_mt.return_value = mock_mt_instance
            
            # Test initialization
            result = await orchestrator._initialize_processing_components()
            
            assert result is True
            assert orchestrator.audio_processor is not None
            assert orchestrator.asr_manager is not None
            assert orchestrator.mt_manager is not None
            
            # Verify component initialization was called
            mock_audio_instance.initialize.assert_called_once()
            mock_asr_instance.initialize.assert_called_once()
            mock_mt_instance.initialize.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_initialize_gui_success(self, orchestrator):
        """Test successful GUI initialization."""
        with patch('src.app_orchestrator.InterpretationApp') as mock_gui_app:
            mock_gui_instance = Mock()
            mock_gui_app.return_value = mock_gui_instance
            
            # Mock threading to avoid actual thread creation
            with patch('threading.Thread') as mock_thread:
                mock_thread_instance = Mock()
                mock_thread.return_value = mock_thread_instance
                mock_thread_instance.is_alive.return_value = False
                
                result = await orchestrator._initialize_gui()
                
                assert result is True
                assert orchestrator.gui_app is not None
                
                # Verify thread was created and started
                mock_thread.assert_called_once()
                mock_thread_instance.start.assert_called_once()
                mock_thread_instance.join.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_initialize_gui_timeout(self, orchestrator):
        """Test GUI initialization timeout."""
        with patch('src.app_orchestrator.InterpretationApp') as mock_gui_app:
            mock_gui_instance = Mock()
            mock_gui_app.return_value = mock_gui_instance
            
            # Mock threading with timeout
            with patch('threading.Thread') as mock_thread:
                mock_thread_instance = Mock()
                mock_thread.return_value = mock_thread_instance
                mock_thread_instance.is_alive.return_value = True  # Simulate timeout
                
                result = await orchestrator._initialize_gui()
                
                assert result is False
    
    @pytest.mark.asyncio
    async def test_setup_component_connections(self, orchestrator):
        """Test component connections setup."""
        # Setup mock components for pipeline connector
        orchestrator.processing_pipeline = Mock()
        orchestrator.gui_app = Mock()
        orchestrator.gui_app.main_window = Mock()
        
        # Setup mock config manager
        orchestrator.config_manager.add_config_watcher = Mock()
        
        # Setup mock monitoring manager
        orchestrator.monitoring_manager = Mock()
        orchestrator.monitoring_manager.add_alert_callback = Mock()
        
        # Mock the PipelineConnector (imported inside the method)
        with patch('src.gui.pipeline_connector.PipelineConnector') as mock_pipeline_connector:
            mock_connector_instance = Mock()
            mock_connector_instance.connect_pipeline.return_value = True
            mock_pipeline_connector.return_value = mock_connector_instance
            
            result = await orchestrator._setup_component_connections()
            
            assert result is True
            
            # Verify pipeline connector was created and connected
            mock_pipeline_connector.assert_called_once_with(
                main_window=orchestrator.gui_app.main_window,
                processing_pipeline=orchestrator.processing_pipeline,
                config=orchestrator.config
            )
            mock_connector_instance.connect_pipeline.assert_called_once_with(orchestrator.processing_pipeline)
            
            # Verify config watcher was added
            orchestrator.config_manager.add_config_watcher.assert_called_once()
            
            # Verify monitoring callback was added
            orchestrator.monitoring_manager.add_alert_callback.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_perform_health_check_success(self, orchestrator):
        """Test successful health check."""
        # Setup mock components with successful health checks
        orchestrator.model_manager = AsyncMock()
        orchestrator.model_manager.health_check.return_value = True
        
        orchestrator.asr_manager = AsyncMock()
        orchestrator.asr_manager.health_check.return_value = True
        
        orchestrator.mt_manager = AsyncMock()
        orchestrator.mt_manager.health_check.return_value = True
        
        orchestrator.audio_processor = AsyncMock()
        orchestrator.audio_processor.health_check.return_value = True
        
        orchestrator.monitoring_manager = Mock()
        orchestrator.monitoring_manager.get_system_health.return_value = True
        
        result = await orchestrator._perform_health_check()
        
        assert result is True
        
        # Verify health checks were called
        orchestrator.model_manager.health_check.assert_called_once()
        orchestrator.asr_manager.health_check.assert_called_once()
        orchestrator.mt_manager.health_check.assert_called_once()
        orchestrator.audio_processor.health_check.assert_called_once()
        orchestrator.monitoring_manager.get_system_health.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_perform_health_check_with_failures(self, orchestrator):
        """Test health check with some component failures."""
        # Setup mock components with mixed health check results
        orchestrator.model_manager = AsyncMock()
        orchestrator.model_manager.health_check.return_value = False  # Failed
        
        orchestrator.asr_manager = AsyncMock()
        orchestrator.asr_manager.health_check.return_value = True
        
        orchestrator.mt_manager = AsyncMock()
        orchestrator.mt_manager.health_check.return_value = True
        
        orchestrator.audio_processor = AsyncMock()
        orchestrator.audio_processor.health_check.return_value = True
        
        orchestrator.monitoring_manager = Mock()
        orchestrator.monitoring_manager.get_system_health.return_value = True
        
        result = await orchestrator._perform_health_check()
        
        # Should still return True but log warnings
        assert result is True
    
    @pytest.mark.asyncio
    async def test_start_listening_success(self, orchestrator):
        """Test successful start listening."""
        orchestrator.processing_pipeline = AsyncMock()
        orchestrator.processing_pipeline.start.return_value = True
        
        result = await orchestrator.start_listening()
        
        assert result is True
        assert orchestrator.state.is_listening is True
        assert orchestrator.state.processing_stats["total_sessions"] == 1
        assert orchestrator.state.processing_stats["last_activity"] is not None
        
        orchestrator.processing_pipeline.start.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_start_listening_already_listening(self, orchestrator):
        """Test start listening when already listening."""
        orchestrator.state.is_listening = True
        
        result = await orchestrator.start_listening()
        
        assert result is True
        # Should not increment session count
        assert orchestrator.state.processing_stats["total_sessions"] == 0
    
    @pytest.mark.asyncio
    async def test_start_listening_no_processing_pipeline(self, orchestrator):
        """Test start listening without processing pipeline."""
        orchestrator.processing_pipeline = None
        
        result = await orchestrator.start_listening()
        
        assert result is False
        assert orchestrator.state.is_listening is False
    
    @pytest.mark.asyncio
    async def test_stop_listening_success(self, orchestrator):
        """Test successful stop listening."""
        orchestrator.state.is_listening = True
        orchestrator.processing_pipeline = AsyncMock()
        
        result = await orchestrator.stop_listening()
        
        assert result is True
        assert orchestrator.state.is_listening is False
        
        orchestrator.processing_pipeline.stop.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_stop_listening_not_listening(self, orchestrator):
        """Test stop listening when not listening."""
        orchestrator.state.is_listening = False
        
        result = await orchestrator.stop_listening()
        
        assert result is True
    
    @pytest.mark.asyncio
    async def test_change_language_pair_success(self, orchestrator):
        """Test successful language pair change."""
        orchestrator.asr_manager = AsyncMock()
        orchestrator.mt_manager = AsyncMock()
        
        result = await orchestrator.change_language_pair("en", "th")
        
        assert result is True
        assert orchestrator.state.current_language_pair == ("en", "th")
        
        orchestrator.asr_manager.set_source_language.assert_called_once_with("en")
        orchestrator.mt_manager.set_language_pair.assert_called_once_with("en", "th")
    
    @pytest.mark.asyncio
    async def test_change_language_pair_failure(self, orchestrator):
        """Test language pair change failure."""
        orchestrator.asr_manager = AsyncMock()
        orchestrator.asr_manager.set_source_language.side_effect = Exception("Failed")
        orchestrator.mt_manager = AsyncMock()
        
        result = await orchestrator.change_language_pair("en", "th")
        
        assert result is False
        # State should be updated even on failure since it's set before the operations
        assert orchestrator.state.current_language_pair == ("en", "th")
    
    @pytest.mark.asyncio
    async def test_shutdown_success(self, orchestrator):
        """Test successful shutdown."""
        # Setup state
        orchestrator.state.is_running = True
        orchestrator.state.is_listening = True
        
        # Setup processing pipeline for stop_listening to work
        orchestrator.processing_pipeline = AsyncMock()
        
        # Setup mock components
        orchestrator.audio_processor = AsyncMock()
        orchestrator.asr_manager = AsyncMock()
        orchestrator.mt_manager = AsyncMock()
        orchestrator.model_manager = AsyncMock()
        orchestrator.monitoring_manager = AsyncMock()
        orchestrator.config_manager = Mock()
        orchestrator.config_manager.save_config = Mock()
        
        # Add mock background task
        mock_task = Mock()
        mock_task.done.return_value = False
        mock_task.cancel = Mock()
        orchestrator.processing_tasks = [mock_task]
        
        await orchestrator.shutdown()
        
        assert orchestrator.state.shutdown_requested is True
        assert orchestrator.state.is_running is False
        assert orchestrator.state.is_listening is False
        
        # Verify processing pipeline was stopped
        orchestrator.processing_pipeline.stop.assert_called_once()
        
        # Verify task was cancelled
        mock_task.cancel.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_optimize_performance(self, orchestrator):
        """Test performance optimization."""
        # Setup mock components
        orchestrator.model_manager = AsyncMock()
        orchestrator.audio_processor = AsyncMock()
        orchestrator.monitoring_manager = Mock()
        orchestrator.monitoring_manager.get_memory_usage.return_value = 0.9  # High memory usage
        
        await orchestrator._optimize_performance()
        
        # Verify optimization methods were called
        orchestrator.model_manager.optimize_cache.assert_called_once()
        orchestrator.audio_processor.optimize_buffers.assert_called_once()
        
        # Verify memory cleanup was triggered due to high usage
        orchestrator.model_manager.cleanup_unused_models.assert_called_once()
        orchestrator.audio_processor.cleanup_buffers.assert_called_once()
    
    def test_get_application_status(self, orchestrator):
        """Test application status retrieval."""
        # Set some state
        orchestrator.state.is_running = True
        orchestrator.state.is_listening = True
        orchestrator.state.processing_stats["total_sessions"] = 5
        orchestrator.component_load_times["test_component"] = 1.5
        
        status = orchestrator.get_application_status()
        
        assert status["is_running"] is True
        assert status["is_listening"] is True
        assert status["processing_stats"]["total_sessions"] == 5
        assert status["component_load_times"]["test_component"] == 1.5
        assert "current_language_pair" in status
        assert "startup_complete" in status


class TestGuiPlatformCompatibilityIntegration:
    """Test GUI platform compatibility integration with orchestrator."""
    
    @pytest.fixture
    def mock_config_with_gui(self, mock_config):
        """Create mock configuration with GUI settings."""
        mock_config.gui = Mock()
        mock_config.gui.enable_fallback = True
        mock_config.gui.preferred_platform = None
        mock_config.gui.headless_mode = False
        mock_config.gui.diagnostic_mode = False
        mock_config.gui.platform_detection_timeout = 5.0
        mock_config.gui.initialization_retries = 3
        mock_config.gui.force_plugin = None
        return mock_config
    
    @pytest.fixture
    def orchestrator_with_gui(self, mock_config_manager, mock_config_with_gui):
        """Create orchestrator instance with GUI configuration."""
        mock_config_manager.config = mock_config_with_gui
        with patch('src.app_orchestrator.get_config_manager', return_value=mock_config_manager):
            return ApplicationOrchestrator()
    
    @pytest.mark.asyncio
    async def test_initialize_gui_with_platform_compatibility_success(self, orchestrator_with_gui):
        """Test successful GUI initialization with platform compatibility."""
        # Mock platform compatibility components
        with patch('src.app_orchestrator.PlatformCompatibilityManager') as mock_platform_mgr, \
             patch('src.app_orchestrator.GuiInitializationService') as mock_gui_service, \
             patch('src.app_orchestrator.GuiErrorRecovery') as mock_error_recovery, \
             patch('src.app_orchestrator.HeadlessMode') as mock_headless:
            
            # Setup successful platform compatibility
            mock_platform_instance = Mock()
            mock_platform_mgr.return_value = mock_platform_instance
            
            # Setup successful GUI service
            mock_gui_service_instance = AsyncMock()
            mock_gui_service.return_value = mock_gui_service_instance
            
            # Mock successful GUI initialization result
            mock_gui_result = Mock()
            mock_gui_result.success = True
            mock_gui_result.plugin_used = "xcb"
            mock_gui_result.error_message = None
            mock_gui_service_instance.initialize_gui.return_value = mock_gui_result
            
            # Mock successful InterpretationApp creation
            mock_interpretation_app = Mock()
            mock_gui_service_instance.create_interpretation_app.return_value = mock_interpretation_app
            
            # Mock headless detector
            mock_headless_instance = Mock()
            mock_headless_instance.is_headless_environment.return_value = False
            mock_headless.return_value = mock_headless_instance
            
            # Mock threading
            with patch('threading.Thread') as mock_thread:
                mock_thread_instance = Mock()
                mock_thread.return_value = mock_thread_instance
                mock_thread_instance.is_alive.return_value = False
                
                result = await orchestrator_with_gui._initialize_gui()
                
                assert result is True
                assert orchestrator_with_gui.gui_app is not None
                
                # Verify platform compatibility manager was created
                mock_platform_mgr.assert_called_once_with(orchestrator_with_gui.config)
                
                # Verify GUI service was created and used
                mock_gui_service.assert_called_once_with(mock_platform_instance)
                mock_gui_service_instance.initialize_gui.assert_called_once_with(orchestrator_with_gui.config)
                mock_gui_service_instance.create_interpretation_app.assert_called_once_with(orchestrator_with_gui.config)
    
    @pytest.mark.asyncio
    async def test_initialize_gui_with_platform_compatibility_failure_and_recovery(self, orchestrator_with_gui):
        """Test GUI initialization failure with error recovery to headless mode."""
        # Mock platform compatibility components
        with patch('src.app_orchestrator.PlatformCompatibilityManager') as mock_platform_mgr, \
             patch('src.app_orchestrator.GuiInitializationService') as mock_gui_service, \
             patch('src.app_orchestrator.GuiErrorRecovery') as mock_error_recovery, \
             patch('src.app_orchestrator.LinuxPlatformDiagnostics') as mock_diagnostics, \
             patch('src.app_orchestrator.HeadlessMode') as mock_headless:
            
            # Setup platform compatibility
            mock_platform_instance = Mock()
            mock_platform_mgr.return_value = mock_platform_instance
            
            # Setup GUI service with failure
            mock_gui_service_instance = AsyncMock()
            mock_gui_service.return_value = mock_gui_service_instance
            
            # Mock failed GUI initialization result
            mock_gui_result = Mock()
            mock_gui_result.success = False
            mock_gui_result.plugin_used = None
            mock_gui_result.error_message = "XCB connection failed"
            mock_gui_result.attempts_made = 2
            mock_gui_result.fallback_attempted = True
            
            # Mock diagnostic info
            mock_diagnostic_info = Mock()
            mock_diagnostic_info.platform_info = Mock()
            mock_diagnostic_info.dependency_status = Mock()
            mock_gui_result.diagnostic_info = mock_diagnostic_info
            
            mock_gui_service_instance.initialize_gui.return_value = mock_gui_result
            
            # Setup error recovery with headless fallback
            mock_error_recovery_instance = AsyncMock()
            mock_error_recovery.return_value = mock_error_recovery_instance
            
            mock_recovery_result = Mock()
            mock_recovery_result.success = True
            mock_recovery_result.fallback_mode = "headless"
            mock_recovery_result.user_guidance = ["Application running in headless mode"]
            mock_error_recovery_instance.handle_gui_error.return_value = mock_recovery_result
            mock_error_recovery_instance.enable_headless_fallback.return_value = mock_recovery_result
            
            # Setup diagnostics
            mock_diagnostics_instance = Mock()
            mock_diagnostics_instance.generate_platform_compatibility_summary.return_value = "Platform summary"
            mock_diagnostics.return_value = mock_diagnostics_instance
            
            # Mock headless detector
            mock_headless_instance = Mock()
            mock_headless_instance.is_headless_environment.return_value = False
            mock_headless.return_value = mock_headless_instance
            
            result = await orchestrator_with_gui._initialize_gui()
            
            assert result is True
            assert orchestrator_with_gui.gui_app is None
            assert orchestrator_with_gui.headless_mode is not None
            
            # Verify error recovery was attempted
            mock_error_recovery_instance.handle_gui_error.assert_called_once()
            mock_error_recovery_instance.enable_headless_fallback.assert_called_once()
            
            # Verify diagnostics were generated
            mock_diagnostics_instance.generate_platform_compatibility_summary.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_initialize_gui_with_headless_requested(self, orchestrator_with_gui):
        """Test GUI initialization when headless mode is requested."""
        # Set headless mode in config
        orchestrator_with_gui.config.headless_mode = True
        
        with patch('src.app_orchestrator.HeadlessMode') as mock_headless:
            mock_headless_instance = Mock()
            mock_headless_instance.is_headless_environment.return_value = False
            mock_headless.return_value = mock_headless_instance
            
            result = await orchestrator_with_gui._initialize_gui()
            
            assert result is True
            assert orchestrator_with_gui.gui_app is None
            assert orchestrator_with_gui.headless_mode is not None
            
            # Verify headless mode was initialized directly
            mock_headless.assert_called_once_with(orchestrator_with_gui.config)
    
    @pytest.mark.asyncio
    async def test_initialize_gui_with_headless_environment(self, orchestrator_with_gui):
        """Test GUI initialization in headless environment."""
        with patch('src.app_orchestrator.HeadlessMode') as mock_headless:
            mock_headless_instance = Mock()
            mock_headless_instance.is_headless_environment.return_value = True
            mock_headless.return_value = mock_headless_instance
            
            result = await orchestrator_with_gui._initialize_gui()
            
            assert result is True
            assert orchestrator_with_gui.gui_app is None
            assert orchestrator_with_gui.headless_mode is not None
            
            # Verify headless mode was initialized directly
            mock_headless.assert_called_once_with(orchestrator_with_gui.config)
    
    @pytest.mark.asyncio
    async def test_initialize_gui_with_complete_failure(self, orchestrator_with_gui):
        """Test GUI initialization with complete failure and basic fallback."""
        # Mock platform compatibility components to fail
        with patch('src.app_orchestrator.PlatformCompatibilityManager', side_effect=Exception("Platform detection failed")), \
             patch('src.app_orchestrator.HeadlessMode') as mock_headless:
            
            mock_headless_instance = Mock()
            mock_headless_instance.is_headless_environment.return_value = False
            mock_headless.return_value = mock_headless_instance
            
            result = await orchestrator_with_gui._initialize_gui()
            
            assert result is True
            assert orchestrator_with_gui.gui_app is None
            assert orchestrator_with_gui.headless_mode is not None
            
            # Verify basic headless fallback was used
            mock_headless.assert_called_with(orchestrator_with_gui.config)
    
    @pytest.mark.asyncio
    async def test_initialize_gui_with_interpretation_app_creation_failure(self, orchestrator_with_gui):
        """Test GUI initialization when InterpretationApp creation fails."""
        with patch('src.app_orchestrator.PlatformCompatibilityManager') as mock_platform_mgr, \
             patch('src.app_orchestrator.GuiInitializationService') as mock_gui_service, \
             patch('src.app_orchestrator.GuiErrorRecovery') as mock_error_recovery, \
             patch('src.app_orchestrator.HeadlessMode') as mock_headless:
            
            # Setup successful platform compatibility
            mock_platform_instance = Mock()
            mock_platform_mgr.return_value = mock_platform_instance
            
            # Setup GUI service with successful init but failed app creation
            mock_gui_service_instance = AsyncMock()
            mock_gui_service.return_value = mock_gui_service_instance
            
            mock_gui_result = Mock()
            mock_gui_result.success = True
            mock_gui_result.plugin_used = "xcb"
            mock_gui_service_instance.initialize_gui.return_value = mock_gui_result
            
            # Mock failed InterpretationApp creation
            mock_gui_service_instance.create_interpretation_app.return_value = None
            
            # Mock headless detector
            mock_headless_instance = Mock()
            mock_headless_instance.is_headless_environment.return_value = False
            mock_headless.return_value = mock_headless_instance
            
            result = await orchestrator_with_gui._initialize_gui()
            
            assert result is True
            assert orchestrator_with_gui.gui_app is None
            assert orchestrator_with_gui.headless_mode is not None
            
            # Verify fallback to headless mode occurred
            mock_headless.assert_called_with(orchestrator_with_gui.config)


class TestApplicationContext:
    """Test application context manager."""
    
    @pytest.mark.asyncio
    async def test_application_context_success(self):
        """Test successful application context usage."""
        with patch('src.app_orchestrator.ApplicationOrchestrator') as mock_orchestrator_class:
            mock_orchestrator = AsyncMock()
            mock_orchestrator.initialize.return_value = True
            mock_orchestrator.shutdown = AsyncMock()
            mock_orchestrator._cleanup_complete = AsyncMock()
            mock_orchestrator._cleanup_complete.wait = AsyncMock()
            mock_orchestrator_class.return_value = mock_orchestrator
            
            async with application_context() as orchestrator:
                assert orchestrator is not None
                mock_orchestrator.initialize.assert_called_once()
            
            # Verify cleanup was called
            mock_orchestrator.shutdown.assert_called_once()
            mock_orchestrator._cleanup_complete.wait.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_application_context_initialization_failure(self):
        """Test application context with initialization failure."""
        with patch('src.app_orchestrator.ApplicationOrchestrator') as mock_orchestrator_class:
            mock_orchestrator = AsyncMock()
            mock_orchestrator.initialize.return_value = False
            mock_orchestrator.shutdown = AsyncMock()
            mock_orchestrator._cleanup_complete = AsyncMock()
            mock_orchestrator._cleanup_complete.wait = AsyncMock()
            mock_orchestrator_class.return_value = mock_orchestrator
            
            with pytest.raises(RuntimeError, match="Application initialization failed"):
                async with application_context() as orchestrator:
                    pass
            
            # Verify cleanup was still called
            mock_orchestrator.shutdown.assert_called_once()
            mock_orchestrator._cleanup_complete.wait.assert_called_once()


class TestIntegrationScenarios:
    """Integration test scenarios."""
    
    @pytest.mark.asyncio
    async def test_complete_application_lifecycle(self):
        """Test complete application lifecycle from start to shutdown."""
        # This is a more comprehensive integration test
        with patch('src.app_orchestrator.get_config_manager') as mock_get_config:
            # Setup mock configuration
            mock_config_manager = Mock()
            mock_config = Mock()
            mock_config.asr = Mock()
            mock_config.mt = Mock()
            mock_config.audio = Mock()
            mock_config.model = Mock()  # Fixed: should be 'model' not 'models'
            mock_config.monitoring = Mock()
            mock_config.monitoring.enabled = True
            mock_config.monitoring.log_dir = "/tmp/test_logs"
            mock_config_manager.config = mock_config
            mock_config_manager.add_config_watcher = Mock()
            mock_config_manager.save_config = Mock()
            mock_get_config.return_value = mock_config_manager
            
            # Mock all component classes
            with patch('src.app_orchestrator.ErrorRecoveryManager'), \
                 patch('src.app_orchestrator.MonitoringManager') as mock_monitoring, \
                 patch('src.app_orchestrator.ModelManager') as mock_model, \
                 patch('src.app_orchestrator.AudioProcessor') as mock_audio, \
                 patch('src.app_orchestrator.ASRManager') as mock_asr, \
                 patch('src.app_orchestrator.MTManager') as mock_mt, \
                 patch('src.app_orchestrator.InterpretationApp') as mock_gui:
                
                # Setup monitoring mock
                mock_monitoring_instance = AsyncMock()
                mock_monitoring_instance.start = AsyncMock()
                mock_monitoring_instance.get_system_health = Mock(return_value=True)
                mock_monitoring_instance.add_alert_callback = Mock()  # Make this synchronous
                mock_monitoring.return_value = mock_monitoring_instance
                
                # Setup model manager mock
                mock_model_instance = AsyncMock()
                mock_model_instance.initialize = AsyncMock(return_value=True)
                mock_model_instance.health_check = AsyncMock(return_value=True)
                mock_model_instance.shutdown = AsyncMock()
                mock_model.return_value = mock_model_instance
                
                # Setup audio processor mock
                mock_audio_instance = AsyncMock()
                mock_audio_instance.initialize = AsyncMock(return_value=True)
                mock_audio_instance.health_check = AsyncMock(return_value=True)
                mock_audio_instance.shutdown = AsyncMock()
                mock_audio_instance.start_capture = Mock(return_value=True)
                mock_audio_instance.stop_capture = Mock()
                mock_audio.return_value = mock_audio_instance
                
                # Setup ASR manager mock with proper backend methods
                mock_asr_instance = AsyncMock()
                mock_asr_instance.initialize = AsyncMock(return_value=True)
                mock_asr_instance.health_check = AsyncMock(return_value=True)
                mock_asr_instance.shutdown = AsyncMock()
                mock_asr_instance.set_source_language = AsyncMock()
                
                # Create a separate mock backend for ASR
                mock_asr_backend = Mock()
                mock_asr_backend.get_supported_languages = Mock(return_value=["th", "en"])
                mock_asr_backend.is_model_loaded = Mock(return_value=True)
                
                # Make the manager return the backend
                mock_asr_instance.get_primary_backend = AsyncMock(return_value=mock_asr_backend)
                mock_asr_instance.current_backend = mock_asr_backend
                mock_asr.return_value = mock_asr_instance
                
                # Setup MT manager mock with proper backend methods
                mock_mt_instance = AsyncMock()
                mock_mt_instance.initialize = AsyncMock(return_value=True)
                mock_mt_instance.health_check = AsyncMock(return_value=True)
                mock_mt_instance.shutdown = AsyncMock()
                mock_mt_instance.set_language_pair = AsyncMock()
                
                # Create a separate mock backend for MT
                mock_mt_backend = Mock()
                mock_mt_backend.get_supported_pairs = Mock(return_value=[("th", "en"), ("en", "th")])
                mock_mt_backend.is_model_loaded = Mock(return_value=True)
                
                # Make the manager return the backend
                mock_mt_instance.get_primary_backend = AsyncMock(return_value=mock_mt_backend)
                mock_mt_instance.current_backend = mock_mt_backend
                mock_mt.return_value = mock_mt_instance
                
                # Setup GUI mock
                mock_gui_instance = Mock()
                mock_gui_instance.main_window = Mock()
                mock_gui_instance.main_window.start_listening = Mock()
                mock_gui_instance.main_window.stop_listening = Mock()
                mock_gui_instance.main_window.language_changed = Mock()
                mock_gui_instance.main_window.settings_requested = Mock()
                mock_gui.return_value = mock_gui_instance
                
                # Mock threading for GUI
                with patch('threading.Thread') as mock_thread:
                    mock_thread_instance = Mock()
                    mock_thread.return_value = mock_thread_instance
                    mock_thread_instance.is_alive.return_value = False
                    
                    # Test the complete lifecycle
                    orchestrator = ApplicationOrchestrator()
                    
                    # Initialize
                    init_result = await orchestrator.initialize()
                    assert init_result is True
                    assert orchestrator.state.startup_complete is True
                    
                    # Test operations
                    listen_result = await orchestrator.start_listening()
                    assert listen_result is True
                    assert orchestrator.state.is_listening is True
                    
                    lang_result = await orchestrator.change_language_pair("en", "th")
                    assert lang_result is True
                    
                    stop_result = await orchestrator.stop_listening()
                    assert stop_result is True
                    assert orchestrator.state.is_listening is False
                    
                    # Shutdown
                    await orchestrator.shutdown()
                    assert orchestrator.state.shutdown_requested is True
                    assert orchestrator.state.is_running is False
    
    @pytest.mark.asyncio
    async def test_error_recovery_during_initialization(self):
        """Test error recovery during component initialization."""
        with patch('src.app_orchestrator.get_config_manager') as mock_get_config:
            # Setup mock configuration
            mock_config_manager = Mock()
            mock_config = Mock()
            mock_config.asr = Mock()
            mock_config.mt = Mock()
            mock_config.audio = Mock()
            mock_config.model = Mock()
            mock_config.monitoring = Mock()
            mock_config_manager.config = mock_config
            mock_config_manager.add_config_watcher = Mock()
            mock_get_config.return_value = mock_config_manager
            
            # Mock components with one failing
            with patch('src.app_orchestrator.ErrorRecoveryManager'), \
                 patch('src.app_orchestrator.MonitoringManager') as mock_monitoring, \
                 patch('src.app_orchestrator.ModelManager', side_effect=Exception("Model init failed")):
                
                # Setup monitoring mock
                mock_monitoring_instance = AsyncMock()
                mock_monitoring_instance.start = AsyncMock()
                mock_monitoring.return_value = mock_monitoring_instance
                
                orchestrator = ApplicationOrchestrator()
                
                # Initialization should fail due to model manager failure
                init_result = await orchestrator._initialize_infrastructure()
                assert init_result is False
                assert orchestrator.state.startup_complete is False