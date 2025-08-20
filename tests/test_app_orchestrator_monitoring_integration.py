"""Integration tests for ApplicationOrchestrator monitoring initialization."""

import pytest
import asyncio
from pathlib import Path
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from tempfile import TemporaryDirectory

from src.app_orchestrator import ApplicationOrchestrator
from src.config.schemas import ApplicationConfig, MonitoringConfig


class TestApplicationOrchestratorMonitoringIntegration:
    """Integration tests for ApplicationOrchestrator monitoring functionality."""
    
    @pytest.fixture
    def mock_config_with_monitoring_enabled(self):
        """Create mock configuration with monitoring enabled."""
        config = Mock(spec=ApplicationConfig)
        config.asr = Mock()
        config.mt = Mock()
        config.audio = Mock()
        config.model = Mock()  # Fixed: should be 'model' not 'models'
        config.monitoring = Mock(spec=MonitoringConfig)
        config.monitoring.enabled = True
        config.monitoring.log_dir = None  # Use default
        return config
    
    @pytest.fixture
    def mock_config_with_monitoring_disabled(self):
        """Create mock configuration with monitoring disabled."""
        config = Mock(spec=ApplicationConfig)
        config.asr = Mock()
        config.mt = Mock()
        config.audio = Mock()
        config.model = Mock()  # Fixed: should be 'model' not 'models'
        config.monitoring = Mock(spec=MonitoringConfig)
        config.monitoring.enabled = False
        config.monitoring.log_dir = None
        return config
    
    @pytest.fixture
    def mock_config_with_custom_log_dir(self):
        """Create mock configuration with custom log directory."""
        config = Mock(spec=ApplicationConfig)
        config.asr = Mock()
        config.mt = Mock()
        config.audio = Mock()
        config.model = Mock()  # Fixed: should be 'model' not 'models'
        config.monitoring = Mock(spec=MonitoringConfig)
        config.monitoring.enabled = True
        config.monitoring.log_dir = "/custom/log/path"
        return config
    
    @pytest.fixture
    def mock_config_manager(self, mock_config_with_monitoring_enabled):
        """Create mock configuration manager."""
        config_manager = Mock()
        config_manager.config = mock_config_with_monitoring_enabled
        config_manager.add_config_watcher = Mock()
        config_manager.save_config = Mock(return_value=True)
        return config_manager
    
    @pytest.fixture
    def orchestrator_with_enabled_monitoring(self, mock_config_manager):
        """Create orchestrator instance with monitoring enabled."""
        with patch('src.app_orchestrator.get_config_manager', return_value=mock_config_manager):
            return ApplicationOrchestrator()
    
    @pytest.mark.asyncio
    async def test_monitoring_manager_initialization_success_with_enabled_monitoring(self, orchestrator_with_enabled_monitoring):
        """Test successful monitoring manager initialization with enabled monitoring."""
        orchestrator = orchestrator_with_enabled_monitoring
        
        # Mock all infrastructure components
        with patch('src.app_orchestrator.ErrorRecoveryManager') as mock_error_mgr, \
             patch('src.app_orchestrator.MonitoringManager') as mock_monitoring_mgr, \
             patch('src.app_orchestrator.ModelManager') as mock_model_mgr:
            
            # Setup monitoring manager mock
            mock_monitoring_instance = AsyncMock()
            mock_monitoring_instance.start = AsyncMock()
            mock_monitoring_mgr.return_value = mock_monitoring_instance
            
            # Setup model manager mock
            mock_model_instance = AsyncMock()
            mock_model_instance.initialize = AsyncMock()
            mock_model_mgr.return_value = mock_model_instance
            
            # Test infrastructure initialization
            result = await orchestrator._initialize_infrastructure()
            
            assert result is True
            assert orchestrator.monitoring_manager is not None
            assert orchestrator.monitoring_manager == mock_monitoring_instance
            
            # Verify MonitoringManager was created with correct parameters
            mock_monitoring_mgr.assert_called_once_with(log_dir=None)
            
            # Verify monitoring manager was started
            mock_monitoring_instance.start.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_monitoring_manager_initialization_with_custom_log_dir(self):
        """Test monitoring manager initialization with custom log directory."""
        # Create config with custom log directory
        mock_config = Mock(spec=ApplicationConfig)
        mock_config.asr = Mock()
        mock_config.mt = Mock()
        mock_config.audio = Mock()
        mock_config.model = Mock()  # Fixed: should be 'model' not 'models'
        mock_config.monitoring = Mock(spec=MonitoringConfig)
        mock_config.monitoring.enabled = True
        mock_config.monitoring.log_dir = "/custom/log/path"
        
        mock_config_manager = Mock()
        mock_config_manager.config = mock_config
        mock_config_manager.add_config_watcher = Mock()
        
        with patch('src.app_orchestrator.get_config_manager', return_value=mock_config_manager):
            orchestrator = ApplicationOrchestrator()
        
        # Mock all infrastructure components
        with patch('src.app_orchestrator.ErrorRecoveryManager') as mock_error_mgr, \
             patch('src.app_orchestrator.MonitoringManager') as mock_monitoring_mgr, \
             patch('src.app_orchestrator.ModelManager') as mock_model_mgr:
            
            # Setup monitoring manager mock
            mock_monitoring_instance = AsyncMock()
            mock_monitoring_instance.start = AsyncMock()
            mock_monitoring_mgr.return_value = mock_monitoring_instance
            
            # Setup model manager mock
            mock_model_instance = AsyncMock()
            mock_model_instance.initialize = AsyncMock()
            mock_model_mgr.return_value = mock_model_instance
            
            # Test infrastructure initialization
            result = await orchestrator._initialize_infrastructure()
            
            assert result is True
            assert orchestrator.monitoring_manager is not None
            
            # Verify MonitoringManager was created with custom log directory
            expected_log_dir = Path("/custom/log/path")
            mock_monitoring_mgr.assert_called_once_with(log_dir=expected_log_dir)
            
            # Verify monitoring manager was started
            mock_monitoring_instance.start.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_monitoring_manager_initialization_with_disabled_monitoring(self):
        """Test monitoring manager initialization with disabled monitoring."""
        # Create config with monitoring disabled
        mock_config = Mock(spec=ApplicationConfig)
        mock_config.asr = Mock()
        mock_config.mt = Mock()
        mock_config.audio = Mock()
        mock_config.model = Mock()  # Fixed: should be 'model' not 'models'
        mock_config.monitoring = Mock(spec=MonitoringConfig)
        mock_config.monitoring.enabled = False
        mock_config.monitoring.log_dir = None
        
        mock_config_manager = Mock()
        mock_config_manager.config = mock_config
        mock_config_manager.add_config_watcher = Mock()
        
        with patch('src.app_orchestrator.get_config_manager', return_value=mock_config_manager):
            orchestrator = ApplicationOrchestrator()
        
        # Mock all infrastructure components
        with patch('src.app_orchestrator.ErrorRecoveryManager') as mock_error_mgr, \
             patch('src.app_orchestrator.MonitoringManager') as mock_monitoring_mgr, \
             patch('src.app_orchestrator.ModelManager') as mock_model_mgr:
            
            # Setup model manager mock
            mock_model_instance = AsyncMock()
            mock_model_instance.initialize = AsyncMock()
            mock_model_mgr.return_value = mock_model_instance
            
            # Test infrastructure initialization
            result = await orchestrator._initialize_infrastructure()
            
            assert result is True
            assert orchestrator.monitoring_manager is None
            
            # Verify MonitoringManager was not created when disabled
            mock_monitoring_mgr.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_monitoring_manager_initialization_failure_graceful_degradation(self, orchestrator_with_enabled_monitoring):
        """Test graceful degradation when monitoring manager initialization fails."""
        orchestrator = orchestrator_with_enabled_monitoring
        
        # Mock all infrastructure components with monitoring failing
        with patch('src.app_orchestrator.ErrorRecoveryManager') as mock_error_mgr, \
             patch('src.app_orchestrator.MonitoringManager') as mock_monitoring_mgr, \
             patch('src.app_orchestrator.ModelManager') as mock_model_mgr, \
             patch('src.app_orchestrator.handle_error') as mock_handle_error:
            
            # Setup monitoring manager to fail during initialization
            mock_monitoring_instance = AsyncMock()
            mock_monitoring_instance.start = AsyncMock(side_effect=Exception("Monitoring init failed"))
            mock_monitoring_mgr.return_value = mock_monitoring_instance
            
            # Setup model manager mock
            mock_model_instance = AsyncMock()
            mock_model_instance.initialize = AsyncMock()
            mock_model_mgr.return_value = mock_model_instance
            
            # Test infrastructure initialization
            result = await orchestrator._initialize_infrastructure()
            
            # Should still succeed despite monitoring failure
            assert result is True
            assert orchestrator.monitoring_manager is None
            
            # Verify MonitoringManager was created but failed to start
            mock_monitoring_mgr.assert_called_once_with(log_dir=None)
            mock_monitoring_instance.start.assert_called_once()
            
            # Verify error was handled gracefully
            mock_handle_error.assert_called_once()
            call_args = mock_handle_error.call_args
            assert isinstance(call_args[0][0], Exception)
            assert "ApplicationOrchestrator._initialize_infrastructure.monitoring" in call_args[0][1]
            assert call_args[1]['reraise'] is False
    
    @pytest.mark.asyncio
    async def test_monitoring_manager_creation_failure_graceful_degradation(self, orchestrator_with_enabled_monitoring):
        """Test graceful degradation when monitoring manager creation fails."""
        orchestrator = orchestrator_with_enabled_monitoring
        
        # Mock all infrastructure components with monitoring creation failing
        with patch('src.app_orchestrator.ErrorRecoveryManager') as mock_error_mgr, \
             patch('src.app_orchestrator.MonitoringManager', side_effect=Exception("Monitoring creation failed")) as mock_monitoring_mgr, \
             patch('src.app_orchestrator.ModelManager') as mock_model_mgr, \
             patch('src.app_orchestrator.handle_error') as mock_handle_error:
            
            # Setup model manager mock
            mock_model_instance = AsyncMock()
            mock_model_instance.initialize = AsyncMock()
            mock_model_mgr.return_value = mock_model_instance
            
            # Test infrastructure initialization
            result = await orchestrator._initialize_infrastructure()
            
            # Should still succeed despite monitoring failure
            assert result is True
            assert orchestrator.monitoring_manager is None
            
            # Verify MonitoringManager creation was attempted
            mock_monitoring_mgr.assert_called_once_with(log_dir=None)
            
            # Verify error was handled gracefully
            mock_handle_error.assert_called_once()
            call_args = mock_handle_error.call_args
            assert isinstance(call_args[0][0], Exception)
            assert "ApplicationOrchestrator._initialize_infrastructure.monitoring" in call_args[0][1]
            assert call_args[1]['reraise'] is False
    
    @pytest.mark.asyncio
    async def test_monitoring_manager_with_temporary_directory(self):
        """Test monitoring manager initialization with a temporary directory."""
        with TemporaryDirectory() as temp_dir:
            # Create config with temporary log directory
            mock_config = Mock(spec=ApplicationConfig)
            mock_config.asr = Mock()
            mock_config.mt = Mock()
            mock_config.audio = Mock()
            mock_config.model = Mock()  # Fixed: should be 'model' not 'models'
            mock_config.monitoring = Mock(spec=MonitoringConfig)
            mock_config.monitoring.enabled = True
            mock_config.monitoring.log_dir = temp_dir
            
            mock_config_manager = Mock()
            mock_config_manager.config = mock_config
            mock_config_manager.add_config_watcher = Mock()
            
            with patch('src.app_orchestrator.get_config_manager', return_value=mock_config_manager):
                orchestrator = ApplicationOrchestrator()
            
            # Mock all infrastructure components
            with patch('src.app_orchestrator.ErrorRecoveryManager') as mock_error_mgr, \
                 patch('src.app_orchestrator.MonitoringManager') as mock_monitoring_mgr, \
                 patch('src.app_orchestrator.ModelManager') as mock_model_mgr:
                
                # Setup monitoring manager mock
                mock_monitoring_instance = AsyncMock()
                mock_monitoring_instance.start = AsyncMock()
                mock_monitoring_mgr.return_value = mock_monitoring_instance
                
                # Setup model manager mock
                mock_model_instance = AsyncMock()
                mock_model_instance.initialize = AsyncMock()
                mock_model_mgr.return_value = mock_model_instance
                
                # Test infrastructure initialization
                result = await orchestrator._initialize_infrastructure()
                
                assert result is True
                assert orchestrator.monitoring_manager is not None
                
                # Verify MonitoringManager was created with temporary directory
                expected_log_dir = Path(temp_dir)
                mock_monitoring_mgr.assert_called_once_with(log_dir=expected_log_dir)
                
                # Verify monitoring manager was started
                mock_monitoring_instance.start.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_monitoring_manager_integration_with_model_manager(self, orchestrator_with_enabled_monitoring):
        """Test monitoring manager integration with model manager."""
        orchestrator = orchestrator_with_enabled_monitoring
        
        # Mock all infrastructure components
        with patch('src.app_orchestrator.ErrorRecoveryManager') as mock_error_mgr, \
             patch('src.app_orchestrator.MonitoringManager') as mock_monitoring_mgr, \
             patch('src.app_orchestrator.ModelManager') as mock_model_mgr:
            
            # Setup monitoring manager mock
            mock_monitoring_instance = AsyncMock()
            mock_monitoring_instance.start = AsyncMock()
            mock_monitoring_mgr.return_value = mock_monitoring_instance
            
            # Setup model manager mock
            mock_model_instance = AsyncMock()
            mock_model_instance.initialize = AsyncMock()
            mock_model_mgr.return_value = mock_model_instance
            
            # Test infrastructure initialization
            result = await orchestrator._initialize_infrastructure()
            
            assert result is True
            assert orchestrator.monitoring_manager is not None
            assert orchestrator.model_manager is not None
            
            # Verify model manager was created with monitoring manager
            mock_model_mgr.assert_called_once_with(
                config=orchestrator.config.model,  # Fixed: should be 'model' not 'models'
                monitoring_manager=mock_monitoring_instance
            )
            
            # Verify both components were initialized
            mock_monitoring_instance.start.assert_called_once()
            mock_model_instance.initialize.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_monitoring_manager_none_when_disabled_passed_to_model_manager(self):
        """Test that None monitoring manager is passed to model manager when monitoring is disabled."""
        # Create config with monitoring disabled
        mock_config = Mock(spec=ApplicationConfig)
        mock_config.asr = Mock()
        mock_config.mt = Mock()
        mock_config.audio = Mock()
        mock_config.model = Mock()  # Fixed: should be 'model' not 'models'
        mock_config.monitoring = Mock(spec=MonitoringConfig)
        mock_config.monitoring.enabled = False
        
        mock_config_manager = Mock()
        mock_config_manager.config = mock_config
        mock_config_manager.add_config_watcher = Mock()
        
        with patch('src.app_orchestrator.get_config_manager', return_value=mock_config_manager):
            orchestrator = ApplicationOrchestrator()
        
        # Mock all infrastructure components
        with patch('src.app_orchestrator.ErrorRecoveryManager') as mock_error_mgr, \
             patch('src.app_orchestrator.MonitoringManager') as mock_monitoring_mgr, \
             patch('src.app_orchestrator.ModelManager') as mock_model_mgr:
            
            # Setup model manager mock
            mock_model_instance = AsyncMock()
            mock_model_instance.initialize = AsyncMock()
            mock_model_mgr.return_value = mock_model_instance
            
            # Test infrastructure initialization
            result = await orchestrator._initialize_infrastructure()
            
            assert result is True
            assert orchestrator.monitoring_manager is None
            assert orchestrator.model_manager is not None
            
            # Verify model manager was created with None monitoring manager
            mock_model_mgr.assert_called_once_with(
                config=orchestrator.config.model,  # Fixed: should be 'model' not 'models'
                monitoring_manager=None
            )
            
            # Verify monitoring manager was not created
            mock_monitoring_mgr.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_complete_initialization_with_monitoring_enabled(self, orchestrator_with_enabled_monitoring):
        """Test complete application initialization with monitoring enabled."""
        orchestrator = orchestrator_with_enabled_monitoring
        
        # Mock all components for complete initialization
        with patch('src.app_orchestrator.ErrorRecoveryManager') as mock_error_mgr, \
             patch('src.app_orchestrator.MonitoringManager') as mock_monitoring_mgr, \
             patch('src.app_orchestrator.ModelManager') as mock_model_mgr, \
             patch('src.app_orchestrator.AudioProcessor') as mock_audio, \
             patch('src.app_orchestrator.ASRManager') as mock_asr, \
             patch('src.app_orchestrator.MTManager') as mock_mt, \
             patch('src.app_orchestrator.InterpretationApp') as mock_gui, \
             patch('src.app_orchestrator.ProcessingPipeline') as mock_pipeline, \
             patch('threading.Thread') as mock_thread:
            
            # Setup all mocks
            mock_monitoring_instance = AsyncMock()
            mock_monitoring_instance.start = AsyncMock()
            mock_monitoring_instance.get_system_health = Mock(return_value=True)
            mock_monitoring_mgr.return_value = mock_monitoring_instance
            
            # Setup other component mocks
            for mock_class in [mock_model_mgr, mock_audio, mock_asr, mock_mt]:
                mock_instance = AsyncMock()
                mock_instance.initialize = AsyncMock()
                mock_instance.health_check = AsyncMock(return_value=True)
                mock_class.return_value = mock_instance
            
            # Setup GUI mock
            mock_gui_instance = Mock()
            mock_gui_instance.main_window = Mock()
            mock_gui.return_value = mock_gui_instance
            
            # Setup threading mock
            mock_thread_instance = Mock()
            mock_thread.return_value = mock_thread_instance
            mock_thread_instance.is_alive.return_value = False
            
            # Setup pipeline mock
            mock_pipeline_instance = AsyncMock()
            mock_pipeline_instance.health_check = AsyncMock(return_value=True)
            mock_pipeline.return_value = mock_pipeline_instance
            
            # Mock ASR and MT backend methods
            orchestrator.asr_manager = mock_asr.return_value
            orchestrator.mt_manager = mock_mt.return_value
            
            with patch.object(orchestrator, '_get_primary_asr_backend', return_value=AsyncMock()), \
                 patch.object(orchestrator, '_get_primary_mt_backend', return_value=AsyncMock()), \
                 patch('src.gui.pipeline_connector.PipelineConnector') as mock_connector:
                
                mock_connector_instance = Mock()
                mock_connector_instance.connect_pipeline = Mock(return_value=True)
                mock_connector.return_value = mock_connector_instance
                
                # Test complete initialization
                result = await orchestrator.initialize()
                
                assert result is True
                assert orchestrator.state.startup_complete is True
                assert orchestrator.monitoring_manager is not None
                
                # Verify monitoring was started
                mock_monitoring_instance.start.assert_called_once()
                
                # Verify monitoring health check was called
                mock_monitoring_instance.get_system_health.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_complete_initialization_with_monitoring_disabled(self):
        """Test complete application initialization with monitoring disabled."""
        # Create config with monitoring disabled
        mock_config = Mock(spec=ApplicationConfig)
        mock_config.asr = Mock()
        mock_config.mt = Mock()
        mock_config.audio = Mock()
        mock_config.model = Mock()  # Fixed: should be 'model' not 'models'
        mock_config.monitoring = Mock(spec=MonitoringConfig)
        mock_config.monitoring.enabled = False
        
        mock_config_manager = Mock()
        mock_config_manager.config = mock_config
        mock_config_manager.add_config_watcher = Mock()
        
        with patch('src.app_orchestrator.get_config_manager', return_value=mock_config_manager):
            orchestrator = ApplicationOrchestrator()
        
        # Mock all components for complete initialization
        with patch('src.app_orchestrator.ErrorRecoveryManager') as mock_error_mgr, \
             patch('src.app_orchestrator.MonitoringManager') as mock_monitoring_mgr, \
             patch('src.app_orchestrator.ModelManager') as mock_model_mgr, \
             patch('src.app_orchestrator.AudioProcessor') as mock_audio, \
             patch('src.app_orchestrator.ASRManager') as mock_asr, \
             patch('src.app_orchestrator.MTManager') as mock_mt, \
             patch('src.app_orchestrator.InterpretationApp') as mock_gui, \
             patch('src.app_orchestrator.ProcessingPipeline') as mock_pipeline, \
             patch('threading.Thread') as mock_thread:
            
            # Setup component mocks (no monitoring)
            for mock_class in [mock_model_mgr, mock_audio, mock_asr, mock_mt]:
                mock_instance = AsyncMock()
                mock_instance.initialize = AsyncMock()
                mock_instance.health_check = AsyncMock(return_value=True)
                mock_class.return_value = mock_instance
            
            # Setup GUI mock
            mock_gui_instance = Mock()
            mock_gui_instance.main_window = Mock()
            mock_gui.return_value = mock_gui_instance
            
            # Setup threading mock
            mock_thread_instance = Mock()
            mock_thread.return_value = mock_thread_instance
            mock_thread_instance.is_alive.return_value = False
            
            # Setup pipeline mock
            mock_pipeline_instance = AsyncMock()
            mock_pipeline_instance.health_check = AsyncMock(return_value=True)
            mock_pipeline.return_value = mock_pipeline_instance
            
            # Mock ASR and MT backend methods
            orchestrator.asr_manager = mock_asr.return_value
            orchestrator.mt_manager = mock_mt.return_value
            
            with patch.object(orchestrator, '_get_primary_asr_backend', return_value=AsyncMock()), \
                 patch.object(orchestrator, '_get_primary_mt_backend', return_value=AsyncMock()), \
                 patch('src.gui.pipeline_connector.PipelineConnector') as mock_connector:
                
                mock_connector_instance = Mock()
                mock_connector_instance.connect_pipeline = Mock(return_value=True)
                mock_connector.return_value = mock_connector_instance
                
                # Test complete initialization
                result = await orchestrator.initialize()
                
                assert result is True
                assert orchestrator.state.startup_complete is True
                assert orchestrator.monitoring_manager is None
                
                # Verify monitoring manager was not created
                mock_monitoring_mgr.assert_not_called()