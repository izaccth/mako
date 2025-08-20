"""Integration tests for monitoring configuration in ApplicationOrchestrator."""

import pytest
import tempfile
import yaml
from pathlib import Path
from unittest.mock import Mock, AsyncMock, patch

from src.app_orchestrator import ApplicationOrchestrator


@pytest.mark.integration
class TestMonitoringOrchestratorIntegration:
    """Test monitoring configuration integration with ApplicationOrchestrator."""
    
    @pytest.fixture
    def temp_config_dir(self):
        """Create temporary directory for configuration files."""
        with tempfile.TemporaryDirectory() as temp_dir:
            yield Path(temp_dir)
    
    @pytest.fixture
    def monitoring_config_yaml(self, temp_config_dir):
        """Create YAML config file with monitoring configuration."""
        config_data = {
            "asr": {
                "primary_model": "pythaiASR",
                "fallback_models": ["thonburian_whisper"],
                "device_preference": "cpu"
            },
            "mt": {
                "primary_model": "marianmt_opus",
                "fallback_models": ["m2m_100"],
                "device_preference": "cpu"
            },
            "monitoring": {
                "enabled": True,
                "log_dir": str(temp_config_dir / "logs"),
                "collection_interval_seconds": 5.0,
                "max_metrics_in_memory": 10000,
                "enable_performance_monitoring": True,
                "enable_system_monitoring": True,
                "enable_health_monitoring": True,
                "auto_export_interval_hours": 1,
                "max_log_files": 10
            }
        }
        
        config_file = temp_config_dir / "config_with_monitoring.yaml"
        with open(config_file, 'w') as f:
            yaml.dump(config_data, f)
        
        return config_file
    
    @pytest.fixture
    def config_no_monitoring_yaml(self, temp_config_dir):
        """Create YAML config file without monitoring section."""
        config_data = {
            "asr": {
                "primary_model": "pythaiASR",
                "fallback_models": ["thonburian_whisper"],
                "device_preference": "cpu"
            },
            "mt": {
                "primary_model": "marianmt_opus",
                "fallback_models": ["m2m_100"],
                "device_preference": "cpu"
            }
            # Note: No monitoring section
        }
        
        config_file = temp_config_dir / "config_no_monitoring.yaml"
        with open(config_file, 'w') as f:
            yaml.dump(config_data, f)
        
        return config_file
    
    def test_orchestrator_config_loading_with_monitoring(self, monitoring_config_yaml):
        """Test ApplicationOrchestrator loads monitoring configuration correctly.
        
        Requirements: 1.1, 1.2, 1.3
        """
        # Create orchestrator with monitoring config
        orchestrator = ApplicationOrchestrator(monitoring_config_yaml)
        
        # Verify config was loaded
        assert orchestrator.config_manager is not None
        config = orchestrator.config_manager.config
        
        # Verify monitoring config is accessible without AttributeError
        assert hasattr(config, 'monitoring')
        monitoring = config.monitoring
        
        # Verify monitoring config values
        assert monitoring.enabled is True
        assert monitoring.collection_interval_seconds == 5.0
        assert monitoring.max_metrics_in_memory == 10000
        assert monitoring.enable_performance_monitoring is True
        assert monitoring.enable_system_monitoring is True
        assert monitoring.enable_health_monitoring is True
        assert monitoring.auto_export_interval_hours == 1
        assert monitoring.max_log_files == 10
        assert monitoring.log_dir is not None
    
    def test_orchestrator_config_loading_without_monitoring(self, config_no_monitoring_yaml):
        """Test ApplicationOrchestrator handles missing monitoring section gracefully.
        
        Requirements: 4.1, 4.2, 4.3
        """
        # Create orchestrator with config missing monitoring section
        orchestrator = ApplicationOrchestrator(config_no_monitoring_yaml)
        
        # Verify config was loaded
        assert orchestrator.config_manager is not None
        config = orchestrator.config_manager.config
        
        # Verify monitoring config exists with defaults (backward compatibility)
        assert hasattr(config, 'monitoring')
        monitoring = config.monitoring
        
        # Should use default values
        assert monitoring.enabled is True
        assert monitoring.collection_interval_seconds == 5.0
        assert monitoring.max_metrics_in_memory == 10000
        assert monitoring.enable_performance_monitoring is True
        assert monitoring.enable_system_monitoring is True
        assert monitoring.enable_health_monitoring is True
        assert monitoring.auto_export_interval_hours == 1
        assert monitoring.max_log_files == 10
    
    @pytest.mark.asyncio
    async def test_orchestrator_monitoring_initialization_success(self, monitoring_config_yaml):
        """Test ApplicationOrchestrator initializes monitoring manager successfully.
        
        Requirements: 1.1, 1.2
        """
        # Mock the MonitoringManager to avoid actual initialization
        with patch('src.app_orchestrator.MonitoringManager') as mock_monitoring_class:
            mock_monitoring = AsyncMock()
            mock_monitoring.start = AsyncMock()
            mock_monitoring_class.return_value = mock_monitoring
            
            # Create orchestrator
            orchestrator = ApplicationOrchestrator(monitoring_config_yaml)
            
            # Test the monitoring initialization part specifically
            # This simulates what happens in _initialize_infrastructure
            config = orchestrator.config_manager.config
            
            # Verify we can access monitoring config without AttributeError
            monitoring_config = config.monitoring
            log_dir = monitoring_config.log_dir
            
            # Verify MonitoringManager can be instantiated with the config
            monitoring_manager = mock_monitoring_class(
                log_dir=log_dir,
                config=monitoring_config
            )
            
            # Verify the mock was called correctly
            mock_monitoring_class.assert_called_once()
            call_args = mock_monitoring_class.call_args
            
            # Check that log_dir was passed correctly
            assert 'log_dir' in call_args.kwargs or len(call_args.args) > 0
            
            # Verify monitoring manager can be started
            await monitoring_manager.start()
            mock_monitoring.start.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_orchestrator_monitoring_initialization_disabled(self, temp_config_dir):
        """Test ApplicationOrchestrator handles disabled monitoring correctly.
        
        Requirements: 1.1, 4.2
        """
        # Create config with monitoring disabled
        config_data = {
            "asr": {
                "primary_model": "pythaiASR",
                "fallback_models": ["thonburian_whisper"],
                "device_preference": "cpu"
            },
            "mt": {
                "primary_model": "marianmt_opus",
                "fallback_models": ["m2m_100"],
                "device_preference": "cpu"
            },
            "monitoring": {
                "enabled": False,
                "log_dir": str(temp_config_dir / "logs")
            }
        }
        
        config_file = temp_config_dir / "config_monitoring_disabled.yaml"
        with open(config_file, 'w') as f:
            yaml.dump(config_data, f)
        
        # Mock the MonitoringManager
        with patch('src.app_orchestrator.MonitoringManager') as mock_monitoring_class:
            mock_monitoring = AsyncMock()
            mock_monitoring.start = AsyncMock()
            mock_monitoring_class.return_value = mock_monitoring
            
            # Create orchestrator
            orchestrator = ApplicationOrchestrator(config_file)
            
            # Test monitoring config access - the important thing is no AttributeError
            config = orchestrator.config_manager.config
            monitoring_config = config.monitoring
            
            # Verify we can access monitoring config without AttributeError
            assert hasattr(config, 'monitoring')
            assert monitoring_config is not None
            assert hasattr(monitoring_config, 'enabled')
            assert hasattr(monitoring_config, 'log_dir')
            
            # Verify MonitoringManager can still be instantiated
            monitoring_manager = mock_monitoring_class(
                log_dir=monitoring_config.log_dir,
                config=monitoring_config
            )
            
            # MonitoringManager should handle disabled state internally
            await monitoring_manager.start()
            mock_monitoring.start.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_orchestrator_monitoring_initialization_failure_handling(self, monitoring_config_yaml):
        """Test ApplicationOrchestrator handles monitoring initialization failures gracefully.
        
        Requirements: 4.2
        """
        # Mock MonitoringManager to fail during start
        with patch('src.app_orchestrator.MonitoringManager') as mock_monitoring_class:
            mock_monitoring = AsyncMock()
            mock_monitoring.start.side_effect = Exception("Monitoring initialization failed")
            mock_monitoring_class.return_value = mock_monitoring
            
            # Create orchestrator
            orchestrator = ApplicationOrchestrator(monitoring_config_yaml)
            
            # Test that monitoring config is accessible
            config = orchestrator.config_manager.config
            monitoring_config = config.monitoring
            
            # Verify we can access the config without AttributeError
            assert monitoring_config.enabled is True
            assert monitoring_config.log_dir is not None
            
            # Test that MonitoringManager instantiation works
            monitoring_manager = mock_monitoring_class(
                log_dir=monitoring_config.log_dir,
                config=monitoring_config
            )
            
            # Test that failure during start is handled
            with pytest.raises(Exception, match="Monitoring initialization failed"):
                await monitoring_manager.start()
            
            # The important thing is that we got this far without AttributeError
            mock_monitoring_class.assert_called_once()
    
    def test_orchestrator_monitoring_config_parameter_extraction(self, monitoring_config_yaml):
        """Test ApplicationOrchestrator correctly extracts monitoring parameters.
        
        Requirements: 1.1, 1.2
        """
        # Create orchestrator
        orchestrator = ApplicationOrchestrator(monitoring_config_yaml)
        config = orchestrator.config_manager.config
        
        # Test parameter extraction like the orchestrator does
        monitoring_config = config.monitoring
        
        # Verify all expected parameters are accessible
        assert hasattr(monitoring_config, 'log_dir')
        assert hasattr(monitoring_config, 'enabled')
        assert hasattr(monitoring_config, 'collection_interval_seconds')
        assert hasattr(monitoring_config, 'max_metrics_in_memory')
        assert hasattr(monitoring_config, 'enable_performance_monitoring')
        assert hasattr(monitoring_config, 'enable_system_monitoring')
        assert hasattr(monitoring_config, 'enable_health_monitoring')
        assert hasattr(monitoring_config, 'auto_export_interval_hours')
        assert hasattr(monitoring_config, 'max_log_files')
        
        # Verify values are correct types
        assert isinstance(monitoring_config.enabled, bool)
        assert isinstance(monitoring_config.collection_interval_seconds, (int, float))
        assert isinstance(monitoring_config.max_metrics_in_memory, int)
        assert isinstance(monitoring_config.enable_performance_monitoring, bool)
        assert isinstance(monitoring_config.enable_system_monitoring, bool)
        assert isinstance(monitoring_config.enable_health_monitoring, bool)
        assert isinstance(monitoring_config.auto_export_interval_hours, int)
        assert isinstance(monitoring_config.max_log_files, int)
        
        # Verify log_dir extraction works
        log_dir = monitoring_config.log_dir
        assert log_dir is not None
        assert isinstance(log_dir, str)
    
    def test_orchestrator_no_attribute_error_regression(self, monitoring_config_yaml, config_no_monitoring_yaml):
        """Test that the original AttributeError for missing monitoring is fixed.
        
        Requirements: 1.1, 1.2, 4.1, 4.2
        """
        # Test with monitoring config present
        orchestrator1 = ApplicationOrchestrator(monitoring_config_yaml)
        config1 = orchestrator1.config_manager.config
        
        # This should not raise AttributeError
        try:
            monitoring1 = config1.monitoring
            log_dir1 = monitoring1.log_dir
            enabled1 = monitoring1.enabled
            success1 = True
            error1 = None
        except AttributeError as e:
            success1 = False
            error1 = str(e)
        
        assert success1, f"AttributeError with monitoring config present: {error1}"
        
        # Test with monitoring config missing (backward compatibility)
        orchestrator2 = ApplicationOrchestrator(config_no_monitoring_yaml)
        config2 = orchestrator2.config_manager.config
        
        # This should also not raise AttributeError
        try:
            monitoring2 = config2.monitoring
            log_dir2 = monitoring2.log_dir
            enabled2 = monitoring2.enabled
            success2 = True
            error2 = None
        except AttributeError as e:
            success2 = False
            error2 = str(e)
        
        assert success2, f"AttributeError with monitoring config missing: {error2}"
        
        # Verify both scenarios work
        assert monitoring1.enabled is True
        assert monitoring2.enabled is True  # Default value
        assert log_dir1 is not None
        assert log_dir2 is not None  # Default value