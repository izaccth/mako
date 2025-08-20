"""End-to-end tests for application startup with monitoring configuration."""

import pytest
import asyncio
import tempfile
import yaml
import json
from pathlib import Path
from unittest.mock import Mock, AsyncMock, patch
from contextlib import asynccontextmanager

from src.app_orchestrator import ApplicationOrchestrator, application_context
from src.config.schemas import ApplicationConfig, MonitoringConfig
from src.config.manager import ConfigurationManager


@pytest.mark.integration
class TestApplicationStartupWithMonitoring:
    """Test application startup scenarios with different monitoring configurations."""
    
    @pytest.fixture(autouse=True)
    def reset_config_manager(self):
        """Reset the global configuration manager for clean test state."""
        from src.config.manager import reset_config_manager
        reset_config_manager()
        yield
        reset_config_manager()  # Also reset after test
    
    @pytest.fixture
    def temp_config_dir(self):
        """Create temporary directory for configuration files."""
        with tempfile.TemporaryDirectory() as temp_dir:
            yield Path(temp_dir)
    
    @pytest.fixture
    def default_monitoring_config_yaml(self, temp_config_dir):
        """Create YAML config file with default monitoring configuration."""
        config_data = {
            "asr": {
                "default_backend": "pythaiASR",
                "backends": {
                    "pythaiASR": {
                        "model_path": "test_model",
                        "device": "cpu"
                    }
                }
            },
            "mt": {
                "default_backend": "marianmt",
                "backends": {
                    "marianmt": {
                        "model_name": "test_model",
                        "device": "cpu"
                    }
                }
            },
            "audio": {
                "sample_rate": 16000,
                "chunk_duration_ms": 100
            },
            "model": {
                "model_cache_dir": str(temp_config_dir / "models"),
                "auto_download_models": True,
                "verify_model_integrity": True,
                "enable_model_updates": True,
                "model_update_check_interval": 86400,
                "compression_enabled": True,
                "cleanup_old_models": True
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
    def custom_monitoring_config_yaml(self, temp_config_dir):
        """Create YAML config file with custom monitoring configuration."""
        config_data = {
            "asr": {
                "default_backend": "pythaiASR",
                "backends": {
                    "pythaiASR": {
                        "model_path": "test_model",
                        "device": "cpu"
                    }
                }
            },
            "mt": {
                "default_backend": "marianmt",
                "backends": {
                    "marianmt": {
                        "model_name": "test_model",
                        "device": "cpu"
                    }
                }
            },
            "audio": {
                "sample_rate": 16000,
                "chunk_duration_ms": 100
            },
            "model": {
                "model_cache_dir": str(temp_config_dir / "models"),
                "auto_download_models": True,
                "verify_model_integrity": True,
                "enable_model_updates": True,
                "model_update_check_interval": 86400,
                "compression_enabled": True,
                "cleanup_old_models": True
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
        
        config_file = temp_config_dir / "config_custom_monitoring.yaml"
        with open(config_file, 'w') as f:
            yaml.dump(config_data, f)
        
        return config_file
    
    @pytest.fixture
    def config_without_monitoring_yaml(self, temp_config_dir):
        """Create YAML config file without monitoring section (backward compatibility)."""
        config_data = {
            "asr": {
                "default_backend": "pythaiASR",
                "backends": {
                    "pythaiASR": {
                        "model_path": "test_model",
                        "device": "cpu"
                    }
                }
            },
            "mt": {
                "default_backend": "marianmt",
                "backends": {
                    "marianmt": {
                        "model_name": "test_model",
                        "device": "cpu"
                    }
                }
            },
            "audio": {
                "sample_rate": 16000,
                "chunk_duration_ms": 100
            },
            "model": {
                "model_cache_dir": str(temp_config_dir / "models"),
                "auto_download_models": True,
                "verify_model_integrity": True,
                "enable_model_updates": True,
                "model_update_check_interval": 86400,
                "compression_enabled": True,
                "cleanup_old_models": True
            }
            # Note: No monitoring section
        }
        
        config_file = temp_config_dir / "config_no_monitoring.yaml"
        with open(config_file, 'w') as f:
            yaml.dump(config_data, f)
        
        return config_file
    
    @pytest.fixture
    def mock_all_components(self):
        """Mock all application components for testing."""
        mocks = {}
        
        # Mock ErrorRecoveryManager
        mocks['error_recovery'] = Mock()
        
        # Mock MonitoringManager
        mocks['monitoring'] = AsyncMock()
        mocks['monitoring'].start = AsyncMock()
        mocks['monitoring'].shutdown = AsyncMock()
        mocks['monitoring'].get_system_health.return_value = True
        mocks['monitoring'].add_alert_callback = Mock()
        mocks['monitoring'].get_memory_usage.return_value = 0.5
        
        # Mock ModelManager
        mocks['model'] = AsyncMock()
        mocks['model'].initialize = AsyncMock(return_value=True)
        mocks['model'].health_check = AsyncMock(return_value=True)
        mocks['model'].shutdown = AsyncMock()
        mocks['model'].get_primary_backend = AsyncMock(return_value=Mock())
        
        # Mock AudioProcessor
        mocks['audio'] = AsyncMock()
        mocks['audio'].initialize = AsyncMock(return_value=True)
        mocks['audio'].health_check = AsyncMock(return_value=True)
        mocks['audio'].shutdown = AsyncMock()
        mocks['audio'].start_capture = Mock(return_value=True)
        mocks['audio'].stop_capture = Mock()
        
        # Mock ASRManager
        mocks['asr'] = AsyncMock()
        mocks['asr'].initialize = AsyncMock(return_value=True)
        mocks['asr'].health_check = AsyncMock(return_value=True)
        mocks['asr'].shutdown = AsyncMock()
        mocks['asr'].get_primary_backend = AsyncMock(return_value=Mock())
        
        # Mock MTManager
        mocks['mt'] = AsyncMock()
        mocks['mt'].initialize = AsyncMock(return_value=True)
        mocks['mt'].health_check = AsyncMock(return_value=True)
        mocks['mt'].shutdown = AsyncMock()
        mocks['mt'].get_primary_backend = AsyncMock(return_value=Mock())
        
        # Mock InterpretationApp (GUI)
        mocks['gui'] = Mock()
        mocks['gui'].setup_application = Mock()
        mocks['gui'].create_main_window = Mock()
        mocks['gui'].main_window = Mock()
        mocks['gui'].main_window.start_listening = Mock()
        mocks['gui'].main_window.stop_listening = Mock()
        mocks['gui'].run = Mock(return_value=0)
        
        return mocks
    
    @asynccontextmanager
    async def mock_application_components(self, mocks):
        """Context manager to mock all application components."""
        with patch('src.app_orchestrator.ErrorRecoveryManager', return_value=mocks['error_recovery']), \
             patch('src.app_orchestrator.MonitoringManager', return_value=mocks['monitoring']), \
             patch('src.app_orchestrator.ModelManager', return_value=mocks['model']), \
             patch('src.app_orchestrator.AudioProcessor', return_value=mocks['audio']), \
             patch('src.app_orchestrator.ASRManager', return_value=mocks['asr']), \
             patch('src.app_orchestrator.MTManager', return_value=mocks['mt']), \
             patch('src.app_orchestrator.InterpretationApp', return_value=mocks['gui']), \
             patch('threading.Thread') as mock_thread:
            
            # Setup thread mock
            mock_thread_instance = Mock()
            mock_thread.return_value = mock_thread_instance
            mock_thread_instance.is_alive.return_value = False
            mock_thread_instance.start = Mock()
            mock_thread_instance.join = Mock()
            
            yield mocks
    
    @pytest.mark.asyncio
    async def test_application_startup_with_default_monitoring(
        self, 
        default_monitoring_config_yaml, 
        mock_all_components
    ):
        """Test application starts successfully with default monitoring configuration.
        
        Requirements: 1.1, 1.2, 1.3
        """
        async with self.mock_application_components(mock_all_components):
            # Test application startup with default monitoring config
            async with application_context(default_monitoring_config_yaml) as orchestrator:
                # Verify orchestrator was created and initialized
                assert orchestrator is not None
                assert orchestrator.state.startup_complete is True
                assert orchestrator.state.is_running is True
                
                # Verify monitoring was initialized with correct parameters
                monitoring_mock = mock_all_components['monitoring']
                monitoring_mock.start.assert_called_once()
                
                # Verify monitoring configuration was loaded correctly
                config = orchestrator.config_manager.config
                assert hasattr(config, 'monitoring')
                assert config.monitoring.enabled is True
                
                # Verify all other components were initialized
                mock_all_components['model'].initialize.assert_called_once()
                mock_all_components['audio'].initialize.assert_called_once()
                mock_all_components['asr'].initialize.assert_called_once()
                mock_all_components['mt'].initialize.assert_called_once()
                
                # Verify no AttributeError was raised for missing monitoring config
                assert True  # If we reach here, no AttributeError was raised
    
    @pytest.mark.asyncio
    async def test_application_startup_with_custom_monitoring(
        self, 
        custom_monitoring_config_yaml, 
        mock_all_components
    ):
        """Test application starts with custom monitoring configuration.
        
        Requirements: 2.1, 2.2
        """
        async with self.mock_application_components(mock_all_components):
            # Test application startup with custom monitoring config
            async with application_context(custom_monitoring_config_yaml) as orchestrator:
                # Verify orchestrator was created and initialized
                assert orchestrator is not None
                assert orchestrator.state.startup_complete is True
                assert orchestrator.state.is_running is True
                
                # Verify monitoring configuration was loaded correctly
                config = orchestrator.config_manager.config
                assert hasattr(config, 'monitoring')
                assert config.monitoring.enabled is True
                assert config.monitoring.collection_interval_seconds == 10.0
                assert config.monitoring.max_metrics_in_memory == 5000
                assert config.monitoring.enable_performance_monitoring is False
                assert config.monitoring.enable_system_monitoring is True
                assert config.monitoring.auto_export_interval_hours == 2
                assert config.monitoring.max_log_files == 5
                assert 'custom_logs' in config.monitoring.log_dir
                
                # Verify monitoring was initialized
                monitoring_mock = mock_all_components['monitoring']
                monitoring_mock.start.assert_called_once()
                
                # Verify all components were initialized successfully
                mock_all_components['model'].initialize.assert_called_once()
                mock_all_components['audio'].initialize.assert_called_once()
                mock_all_components['asr'].initialize.assert_called_once()
                mock_all_components['mt'].initialize.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_application_startup_without_monitoring_section(
        self, 
        config_without_monitoring_yaml, 
        mock_all_components
    ):
        """Test application handles missing monitoring configuration gracefully.
        
        Requirements: 4.1, 4.2, 4.3
        """
        async with self.mock_application_components(mock_all_components):
            # Test application startup with config missing monitoring section
            async with application_context(config_without_monitoring_yaml) as orchestrator:
                # Verify orchestrator was created and initialized
                assert orchestrator is not None
                assert orchestrator.state.startup_complete is True
                assert orchestrator.state.is_running is True
                
                # Verify default monitoring configuration was used
                config = orchestrator.config_manager.config
                assert hasattr(config, 'monitoring')
                
                # Verify default values are used
                monitoring_config = config.monitoring
                assert monitoring_config.enabled is True  # Default
                assert monitoring_config.collection_interval_seconds == 5.0  # Default
                assert monitoring_config.max_metrics_in_memory == 10000  # Default
                assert monitoring_config.enable_performance_monitoring is True  # Default
                assert monitoring_config.enable_system_monitoring is True  # Default
                assert monitoring_config.enable_health_monitoring is True  # Default
                assert monitoring_config.auto_export_interval_hours == 1  # Default
                assert monitoring_config.max_log_files == 10  # Default
                
                # Verify monitoring was initialized with defaults
                monitoring_mock = mock_all_components['monitoring']
                monitoring_mock.start.assert_called_once()
                
                # Verify all other components were initialized (backward compatibility)
                mock_all_components['model'].initialize.assert_called_once()
                mock_all_components['audio'].initialize.assert_called_once()
                mock_all_components['asr'].initialize.assert_called_once()
                mock_all_components['mt'].initialize.assert_called_once()
                
                # Verify no AttributeError was raised
                assert True  # If we reach here, backward compatibility works
    
    @pytest.mark.asyncio
    async def test_application_startup_with_disabled_monitoring(
        self, 
        temp_config_dir, 
        mock_all_components
    ):
        """Test application startup with monitoring disabled.
        
        Requirements: 1.1, 4.2
        """
        # Create config with monitoring disabled
        config_data = {
            "asr": {
                "default_backend": "pythaiASR",
                "backends": {
                    "pythaiASR": {
                        "model_path": "test_model",
                        "device": "cpu"
                    }
                }
            },
            "mt": {
                "default_backend": "marianmt",
                "backends": {
                    "marianmt": {
                        "model_name": "test_model",
                        "device": "cpu"
                    }
                }
            },
            "audio": {
                "sample_rate": 16000,
                "chunk_duration_ms": 100
            },
            "model": {
                "model_cache_dir": str(temp_config_dir / "models"),
                "auto_download_models": True,
                "verify_model_integrity": True,
                "enable_model_updates": True,
                "model_update_check_interval": 86400,
                "compression_enabled": True,
                "cleanup_old_models": True
            },
            "monitoring": {
                "enabled": False,  # Disabled
                "log_dir": str(temp_config_dir / "logs")
            }
        }
        
        config_file = temp_config_dir / "config_monitoring_disabled.yaml"
        with open(config_file, 'w') as f:
            yaml.dump(config_data, f)
        
        async with self.mock_application_components(mock_all_components):
            # Test application startup with monitoring disabled
            async with application_context(config_file) as orchestrator:
                # Verify orchestrator was created and initialized
                assert orchestrator is not None
                assert orchestrator.state.startup_complete is True
                assert orchestrator.state.is_running is True
                
                # Verify monitoring configuration shows disabled
                config = orchestrator.config_manager.config
                assert hasattr(config, 'monitoring')
                assert config.monitoring.enabled is False
                
                # Verify monitoring manager was still created but may handle disabled state
                monitoring_mock = mock_all_components['monitoring']
                # Note: MonitoringManager should handle disabled state internally
                
                # Verify all other components were initialized normally
                mock_all_components['model'].initialize.assert_called_once()
                mock_all_components['audio'].initialize.assert_called_once()
                mock_all_components['asr'].initialize.assert_called_once()
                mock_all_components['mt'].initialize.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_application_startup_with_monitoring_initialization_failure(
        self, 
        default_monitoring_config_yaml, 
        mock_all_components
    ):
        """Test application handles monitoring initialization failures gracefully.
        
        Requirements: 4.2
        """
        # Make monitoring initialization fail
        mock_all_components['monitoring'].start.side_effect = Exception("Monitoring init failed")
        
        async with self.mock_application_components(mock_all_components):
            # Test that application still starts even if monitoring fails
            async with application_context(default_monitoring_config_yaml) as orchestrator:
                # Verify orchestrator was created and initialized
                assert orchestrator is not None
                assert orchestrator.state.startup_complete is True
                assert orchestrator.state.is_running is True
                
                # Verify monitoring initialization was attempted
                monitoring_mock = mock_all_components['monitoring']
                monitoring_mock.start.assert_called_once()
                
                # Verify all other components were still initialized
                mock_all_components['model'].initialize.assert_called_once()
                mock_all_components['audio'].initialize.assert_called_once()
                mock_all_components['asr'].initialize.assert_called_once()
                mock_all_components['mt'].initialize.assert_called_once()
                
                # Application should continue running despite monitoring failure
                assert orchestrator.state.is_running is True
    
    @pytest.mark.asyncio
    async def test_configuration_validation_with_monitoring(
        self, 
        temp_config_dir
    ):
        """Test configuration validation includes monitoring section validation.
        
        Requirements: 3.1, 3.2, 3.3
        """
        # Create config with invalid monitoring values
        config_data = {
            "asr": {
                "default_backend": "pythaiASR",
                "backends": {
                    "pythaiASR": {
                        "model_path": "test_model",
                        "device": "cpu"
                    }
                }
            },
            "mt": {
                "default_backend": "marianmt",
                "backends": {
                    "marianmt": {
                        "model_name": "test_model",
                        "device": "cpu"
                    }
                }
            },
            "audio": {
                "sample_rate": 16000,
                "chunk_duration_ms": 100
            },
            "model": {
                "model_cache_dir": str(temp_config_dir / "models"),
                "auto_download_models": True,
                "verify_model_integrity": True,
                "enable_model_updates": True,
                "model_update_check_interval": 86400,
                "compression_enabled": True,
                "cleanup_old_models": True
            },
            "monitoring": {
                "enabled": True,
                "log_dir": "/invalid/path/that/does/not/exist",
                "collection_interval_seconds": -5.0,  # Invalid: negative
                "max_metrics_in_memory": -1000,  # Invalid: negative
                "auto_export_interval_hours": 0,  # Invalid: zero
                "max_log_files": -5  # Invalid: negative
            }
        }
        
        config_file = temp_config_dir / "config_invalid_monitoring.yaml"
        with open(config_file, 'w') as f:
            yaml.dump(config_data, f)
        
        # Test configuration validation by creating config directly
        with pytest.raises(ValueError) as exc_info:
            config = ApplicationConfig.from_dict(config_data)
        
        # Verify the exception contains monitoring validation errors
        error_message = str(exc_info.value).lower()
        assert "monitoringconfig validation failed" in error_message
        assert "collection interval must be positive" in error_message
        assert "max metrics in memory must be positive" in error_message
        assert "auto export interval must be positive" in error_message
        assert "max log files must be positive" in error_message
    
    @pytest.mark.asyncio
    async def test_monitoring_config_serialization(
        self, 
        temp_config_dir
    ):
        """Test monitoring configuration serialization and deserialization.
        
        Requirements: 4.1, 4.3
        """
        # Create config with monitoring section
        original_config_data = {
            "asr": {
                "default_backend": "pythaiASR",
                "backends": {
                    "pythaiASR": {
                        "model_path": "test_model",
                        "device": "cpu"
                    }
                }
            },
            "mt": {
                "default_backend": "marianmt",
                "backends": {
                    "marianmt": {
                        "model_name": "test_model",
                        "device": "cpu"
                    }
                }
            },
            "audio": {
                "sample_rate": 16000,
                "chunk_duration_ms": 100
            },
            "model": {
                "model_cache_dir": str(temp_config_dir / "models"),
                "auto_download_models": True,
                "verify_model_integrity": True,
                "enable_model_updates": True,
                "model_update_check_interval": 86400,
                "compression_enabled": True,
                "cleanup_old_models": True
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
        
        config_file = temp_config_dir / "config_serialization_test.yaml"
        with open(config_file, 'w') as f:
            yaml.dump(original_config_data, f)
        
        # Load configuration
        config_manager = ConfigurationManager(config_file)
        config = config_manager.config
        
        # Verify monitoring config was loaded correctly
        assert hasattr(config, 'monitoring')
        monitoring = config.monitoring
        assert monitoring.enabled is True
        assert monitoring.collection_interval_seconds == 7.5
        assert monitoring.max_metrics_in_memory == 8000
        assert monitoring.enable_performance_monitoring is False
        assert monitoring.enable_system_monitoring is True
        assert monitoring.enable_health_monitoring is False
        assert monitoring.auto_export_interval_hours == 3
        assert monitoring.max_log_files == 15
        assert str(temp_config_dir / "logs") in monitoring.log_dir
        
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
        assert hasattr(new_config, 'monitoring')
        new_monitoring = new_config.monitoring
        assert new_monitoring.enabled is True
        assert new_monitoring.collection_interval_seconds == 7.5
        assert new_monitoring.max_metrics_in_memory == 8000
        assert new_monitoring.enable_performance_monitoring is False
        assert new_monitoring.enable_system_monitoring is True
        assert new_monitoring.enable_health_monitoring is False
        
        # Save and reload to test persistence
        config_manager.save_config()
        
        # Create new config manager and load
        new_config_manager = ConfigurationManager(config_file)
        reloaded_config = new_config_manager.config
        
        # Verify monitoring config persisted correctly
        assert hasattr(reloaded_config, 'monitoring')
        reloaded_monitoring = reloaded_config.monitoring
        assert reloaded_monitoring.enabled is True
        assert reloaded_monitoring.collection_interval_seconds == 7.5
        assert reloaded_monitoring.max_metrics_in_memory == 8000
        assert reloaded_monitoring.enable_performance_monitoring is False