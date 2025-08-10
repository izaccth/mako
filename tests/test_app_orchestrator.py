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
        config.models = Mock()
        config.monitoring = Mock()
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
        # Setup mock components
        orchestrator.audio_processor = Mock()
        orchestrator.audio_processor.add_audio_callback = Mock()
        
        orchestrator.asr_manager = Mock()
        orchestrator.asr_manager.add_transcription_callback = Mock()
        
        orchestrator.mt_manager = Mock()
        orchestrator.mt_manager.add_translation_callback = Mock()
        
        orchestrator.gui_app = Mock()
        orchestrator.gui_app.main_window = Mock()
        orchestrator.gui_app.main_window.start_listening = Mock()
        orchestrator.gui_app.main_window.stop_listening = Mock()
        orchestrator.gui_app.main_window.language_changed = Mock()
        orchestrator.gui_app.main_window.settings_requested = Mock()
        
        orchestrator.monitoring_manager = Mock()
        orchestrator.monitoring_manager.add_alert_callback = Mock()
        
        result = await orchestrator._setup_component_connections()
        
        assert result is True
        
        # Verify connections were established
        orchestrator.audio_processor.add_audio_callback.assert_called_once()
        orchestrator.asr_manager.add_transcription_callback.assert_called_once()
        orchestrator.mt_manager.add_translation_callback.assert_called_once()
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
        orchestrator.audio_processor = AsyncMock()
        orchestrator.audio_processor.start_capture.return_value = True
        
        result = await orchestrator.start_listening()
        
        assert result is True
        assert orchestrator.state.is_listening is True
        assert orchestrator.state.processing_stats["total_sessions"] == 1
        assert orchestrator.state.processing_stats["last_activity"] is not None
        
        orchestrator.audio_processor.start_capture.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_start_listening_already_listening(self, orchestrator):
        """Test start listening when already listening."""
        orchestrator.state.is_listening = True
        
        result = await orchestrator.start_listening()
        
        assert result is True
        # Should not increment session count
        assert orchestrator.state.processing_stats["total_sessions"] == 0
    
    @pytest.mark.asyncio
    async def test_start_listening_no_audio_processor(self, orchestrator):
        """Test start listening without audio processor."""
        orchestrator.audio_processor = None
        
        result = await orchestrator.start_listening()
        
        assert result is False
        assert orchestrator.state.is_listening is False
    
    @pytest.mark.asyncio
    async def test_stop_listening_success(self, orchestrator):
        """Test successful stop listening."""
        orchestrator.state.is_listening = True
        orchestrator.state.is_processing = True
        orchestrator.audio_processor = AsyncMock()
        
        result = await orchestrator.stop_listening()
        
        assert result is True
        assert orchestrator.state.is_listening is False
        assert orchestrator.state.is_processing is False
        
        orchestrator.audio_processor.stop_capture.assert_called_once()
    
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
        # State should not be updated on failure
        assert orchestrator.state.current_language_pair == ("th", "en")
    
    @pytest.mark.asyncio
    async def test_shutdown_success(self, orchestrator):
        """Test successful shutdown."""
        # Setup state
        orchestrator.state.is_running = True
        orchestrator.state.is_listening = True
        
        # Setup mock components
        orchestrator.audio_processor = AsyncMock()
        orchestrator.asr_manager = AsyncMock()
        orchestrator.mt_manager = AsyncMock()
        orchestrator.model_manager = AsyncMock()
        orchestrator.monitoring_manager = AsyncMock()
        orchestrator.config_manager = Mock()
        orchestrator.config_manager.save_config = Mock()
        
        # Add mock background task
        mock_task = AsyncMock()
        mock_task.done.return_value = False
        orchestrator.processing_tasks = [mock_task]
        
        await orchestrator.shutdown()
        
        assert orchestrator.state.shutdown_requested is True
        assert orchestrator.state.is_running is False
        assert orchestrator.state.is_listening is False
        
        # Verify components were shut down
        orchestrator.audio_processor.shutdown.assert_called_once()
        orchestrator.asr_manager.shutdown.assert_called_once()
        orchestrator.mt_manager.shutdown.assert_called_once()
        orchestrator.model_manager.shutdown.assert_called_once()
        orchestrator.monitoring_manager.shutdown.assert_called_once()
        
        # Verify task was cancelled
        mock_task.cancel.assert_called_once()
        
        # Verify config was saved
        orchestrator.config_manager.save_config.assert_called_once()
    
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
            mock_config.models = Mock()
            mock_config.monitoring = Mock()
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
                
                # Setup all mocks as AsyncMock
                for mock_class in [mock_monitoring, mock_model, mock_audio, mock_asr, mock_mt]:
                    mock_instance = AsyncMock()
                    mock_instance.initialize = AsyncMock(return_value=True)
                    mock_instance.health_check = AsyncMock(return_value=True)
                    mock_instance.shutdown = AsyncMock()
                    mock_class.return_value = mock_instance
                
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
            mock_config.models = Mock()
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