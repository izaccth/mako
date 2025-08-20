"""Simple end-to-end tests for monitoring configuration during application startup."""

import pytest
import tempfile
import yaml
from pathlib import Path
from unittest.mock import Mock, patch

from src.config.schemas import ApplicationConfig, MonitoringConfig
from src.config.manager import ConfigurationManager


@pytest.mark.integration
class TestMonitoringStartupSimple:
    """Simple tests for monitoring configuration during startup."""
    
    @pytest.fixture
    def temp_config_dir(self):
        """Create temporary directory for configuration files."""
        with tempfile.TemporaryDirectory() as temp_dir:
            yield Path(temp_dir)
    
    def test_application_config_with_default_monitoring(self, temp_config_dir):
        """Test ApplicationConfig loads with default monitoring configuration.
        
        Requirements: 1.1, 1.2, 1.3
        """
        # Create minimal config without monitoring section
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
        }
        
        config_file = temp_config_dir / "config_minimal.yaml"
        with open(config_file, 'w') as f:
            yaml.dump(config_data, f)
        
        # Load configuration
        config_manager = ConfigurationManager(config_file)
        config = config_manager.config
        
        # Verify monitoring config exists with defaults
        assert hasattr(config, 'monitoring')
        monitoring = config.monitoring
        assert isinstance(monitoring, MonitoringConfig)
        assert monitoring.enabled is True
        assert monitoring.collection_interval_seconds == 5.0
        assert monitoring.max_metrics_in_memory == 10000
        assert monitoring.enable_performance_monitoring is True
        assert monitoring.enable_system_monitoring is True
        assert monitoring.enable_health_monitoring is True
        assert monitoring.auto_export_interval_hours == 1
        assert monitoring.max_log_files == 10
        
        # Verify no AttributeError is raised when accessing monitoring
        try:
            _ = config.monitoring
            _ = config.monitoring.log_dir
            _ = config.monitoring.enabled
            success = True
        except AttributeError:
            success = False
        
        assert success, "Should not raise AttributeError when accessing monitoring config"
    
    def test_application_config_with_custom_monitoring(self, temp_config_dir):
        """Test ApplicationConfig loads with custom monitoring configuration.
        
        Requirements: 2.1, 2.2
        """
        # Create config with custom monitoring section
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
                "log_dir": str(temp_config_dir / "custom_logs"),
                "collection_interval_seconds": 10.0,
                "max_metrics_in_memory": 5000,
                "enable_performance_monitoring": False,
                "enable_system_monitoring": True,
                "enable_health_monitoring": True,
                "auto_export_interval_hours": 2,
                "max_log_files": 5
            }
        }
        
        config_file = temp_config_dir / "config_custom.yaml"
        with open(config_file, 'w') as f:
            yaml.dump(config_data, f)
        
        # Load configuration
        config_manager = ConfigurationManager(config_file)
        config = config_manager.config
        
        # Verify custom monitoring config was loaded
        assert hasattr(config, 'monitoring')
        monitoring = config.monitoring
        assert monitoring.enabled is True
        assert monitoring.collection_interval_seconds == 10.0
        assert monitoring.max_metrics_in_memory == 5000
        assert monitoring.enable_performance_monitoring is False
        assert monitoring.enable_system_monitoring is True
        assert monitoring.enable_health_monitoring is True
        assert monitoring.auto_export_interval_hours == 2
        assert monitoring.max_log_files == 5
        assert 'custom_logs' in monitoring.log_dir
    
    def test_application_config_with_disabled_monitoring(self, temp_config_dir):
        """Test ApplicationConfig loads with disabled monitoring.
        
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
        
        config_file = temp_config_dir / "config_disabled.yaml"
        with open(config_file, 'w') as f:
            yaml.dump(config_data, f)
        
        # Load configuration
        config_manager = ConfigurationManager(config_file)
        config = config_manager.config
        
        # Verify monitoring config exists but is disabled
        assert hasattr(config, 'monitoring')
        monitoring = config.monitoring
        assert monitoring.enabled is False
        assert monitoring.log_dir is not None
    
    def test_monitoring_config_validation_errors(self, temp_config_dir):
        """Test monitoring configuration validation catches invalid values.
        
        Requirements: 3.1, 3.2, 3.3
        """
        # Test invalid monitoring configuration
        invalid_config_data = {
            "monitoring": {
                "enabled": True,
                "collection_interval_seconds": -5.0,  # Invalid: negative
                "max_metrics_in_memory": -1000,  # Invalid: negative
                "auto_export_interval_hours": 0,  # Invalid: zero
                "max_log_files": -5  # Invalid: negative
            }
        }
        
        # Test that validation fails during MonitoringConfig creation
        with pytest.raises(ValueError) as exc_info:
            MonitoringConfig(**invalid_config_data["monitoring"])
        
        error_message = str(exc_info.value).lower()
        assert "monitoringconfig validation failed" in error_message
        assert "collection interval must be positive" in error_message
        assert "max metrics in memory must be positive" in error_message
        assert "auto export interval must be positive" in error_message
        assert "max log files must be positive" in error_message
    
    def test_monitoring_config_serialization_roundtrip(self, temp_config_dir):
        """Test monitoring configuration serialization and deserialization.
        
        Requirements: 4.1, 4.3
        """
        # Create config with monitoring section
        original_config_data = {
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
                "collection_interval_seconds": 7.5,
                "max_metrics_in_memory": 8000,
                "enable_performance_monitoring": False,
                "enable_system_monitoring": True,
                "enable_health_monitoring": False,
                "auto_export_interval_hours": 3,
                "max_log_files": 15
            }
        }
        
        config_file = temp_config_dir / "config_serialization.yaml"
        with open(config_file, 'w') as f:
            yaml.dump(original_config_data, f)
        
        # Load configuration
        config_manager = ConfigurationManager(config_file)
        config = config_manager.config
        
        # Verify monitoring config was loaded correctly
        monitoring = config.monitoring
        assert monitoring.enabled is True
        assert monitoring.collection_interval_seconds == 7.5
        assert monitoring.max_metrics_in_memory == 8000
        assert monitoring.enable_performance_monitoring is False
        assert monitoring.enable_system_monitoring is True
        assert monitoring.enable_health_monitoring is False
        assert monitoring.auto_export_interval_hours == 3
        assert monitoring.max_log_files == 15
        
        # Test serialization (to_dict)
        config_dict = config.to_dict()
        assert 'monitoring' in config_dict
        monitoring_dict = config_dict['monitoring']
        assert monitoring_dict['enabled'] is True
        assert monitoring_dict['collection_interval_seconds'] == 7.5
        assert monitoring_dict['max_metrics_in_memory'] == 8000
        assert monitoring_dict['enable_performance_monitoring'] is False
        
        # Test deserialization (from_dict)
        new_config = ApplicationConfig.from_dict(config_dict)
        new_monitoring = new_config.monitoring
        assert new_monitoring.enabled is True
        assert new_monitoring.collection_interval_seconds == 7.5
        assert new_monitoring.max_metrics_in_memory == 8000
        assert new_monitoring.enable_performance_monitoring is False
        assert new_monitoring.enable_system_monitoring is True
        assert new_monitoring.enable_health_monitoring is False
    
    def test_orchestrator_monitoring_initialization_mock(self, temp_config_dir):
        """Test that ApplicationOrchestrator can access monitoring config without AttributeError.
        
        Requirements: 1.1, 1.2
        """
        # Create config with monitoring section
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
                "max_metrics_in_memory": 10000
            }
        }
        
        config_file = temp_config_dir / "config_orchestrator.yaml"
        with open(config_file, 'w') as f:
            yaml.dump(config_data, f)
        
        # Test that we can access monitoring config like the orchestrator does
        from src.config import get_config_manager
        
        config_manager = get_config_manager(config_file)
        config = config_manager.config
        
        # This should not raise AttributeError
        try:
            monitoring_config = config.monitoring
            log_dir = monitoring_config.log_dir
            enabled = monitoring_config.enabled
            success = True
        except AttributeError as e:
            success = False
            error_msg = str(e)
        
        assert success, f"Should not raise AttributeError when accessing monitoring config: {error_msg if not success else ''}"
        
        # Verify the values are correct
        assert monitoring_config.enabled is True
        assert monitoring_config.collection_interval_seconds == 5.0
        assert monitoring_config.max_metrics_in_memory == 10000
        assert str(temp_config_dir / "logs") in log_dir
    
    def test_backward_compatibility_no_monitoring_section(self, temp_config_dir):
        """Test backward compatibility when monitoring section is missing.
        
        Requirements: 4.1, 4.2, 4.3
        """
        # Create config without monitoring section (old format)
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
        
        config_file = temp_config_dir / "config_old_format.yaml"
        with open(config_file, 'w') as f:
            yaml.dump(config_data, f)
        
        # Load configuration
        config_manager = ConfigurationManager(config_file)
        config = config_manager.config
        
        # Verify monitoring config exists with defaults (backward compatibility)
        assert hasattr(config, 'monitoring')
        monitoring = config.monitoring
        assert isinstance(monitoring, MonitoringConfig)
        
        # Should use default values
        assert monitoring.enabled is True
        assert monitoring.collection_interval_seconds == 5.0
        assert monitoring.max_metrics_in_memory == 10000
        assert monitoring.enable_performance_monitoring is True
        assert monitoring.enable_system_monitoring is True
        assert monitoring.enable_health_monitoring is True
        assert monitoring.auto_export_interval_hours == 1
        assert monitoring.max_log_files == 10
        
        # Should not raise AttributeError
        try:
            _ = config.monitoring
            _ = config.monitoring.log_dir
            _ = config.monitoring.enabled
            success = True
        except AttributeError:
            success = False
        
        assert success, "Backward compatibility failed - should not raise AttributeError"