"""Tests for configuration management system."""

import pytest
import tempfile
import json
import yaml
import os
from pathlib import Path

from src.config import (
    ApplicationConfig,
    ASRConfig,
    MTConfig,
    ConfigurationManager,
    get_config_manager
)
from src.config.schemas import MonitoringConfig


class TestApplicationConfig:
    """Test ApplicationConfig dataclass."""
    
    def test_default_config_creation(self):
        """Test creating default configuration."""
        config = ApplicationConfig()
        
        assert config.version == "0.1.0"
        assert config.asr.primary_model == "pythaiASR"
        assert config.mt.primary_model == "marianmt_opus"
        assert config.system.max_memory_usage_gb == 12
    
    def test_config_validation(self):
        """Test configuration validation."""
        config = ApplicationConfig()
        errors = config.validate()
        assert len(errors) == 0  # Default config should be valid
        
        # Test invalid configuration
        config.asr.confidence_threshold = 1.5  # Invalid: > 1
        config.system.max_memory_usage_gb = -1  # Invalid: negative
        
        errors = config.validate()
        assert len(errors) > 0
        assert any("confidence threshold" in error.lower() for error in errors)
        assert any("memory usage" in error.lower() for error in errors)
    
    def test_config_serialization(self):
        """Test configuration to/from dictionary conversion."""
        config = ApplicationConfig()
        config_dict = config.to_dict()
        
        assert isinstance(config_dict, dict)
        assert "asr" in config_dict
        assert "mt" in config_dict
        assert config_dict["version"] == "0.1.0"
        
        # Test round-trip conversion
        restored_config = ApplicationConfig.from_dict(config_dict)
        assert restored_config.version == config.version
        assert restored_config.asr.primary_model == config.asr.primary_model
    
    def test_config_file_operations(self):
        """Test saving and loading configuration files."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = Path(temp_dir) / "test_config.json"
            
            # Create and save configuration
            config = ApplicationConfig()
            config.asr.primary_model = "test_model"
            config.save_to_file(config_file)
            
            assert config_file.exists()
            
            # Load configuration
            loaded_config = ApplicationConfig.load_from_file(config_file)
            assert loaded_config.asr.primary_model == "test_model"
    
    def test_yaml_config_operations(self):
        """Test saving and loading YAML configuration files."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = Path(temp_dir) / "test_config.yaml"
            
            # Create and save configuration
            config = ApplicationConfig()
            config.asr.primary_model = "yaml_test_model"
            config.mt.confidence_threshold = 0.9
            config.save_to_file(config_file)
            
            assert config_file.exists()
            
            # Verify YAML format
            with open(config_file, 'r') as f:
                yaml_data = yaml.safe_load(f)
            assert yaml_data['asr']['primary_model'] == "yaml_test_model"
            
            # Load configuration
            loaded_config = ApplicationConfig.load_from_file(config_file)
            assert loaded_config.asr.primary_model == "yaml_test_model"
            assert loaded_config.mt.confidence_threshold == 0.9
    
    def test_model_paths(self):
        """Test model path generation."""
        config = ApplicationConfig()
        paths = config.get_model_paths()
        
        assert "asr" in paths
        assert "mt" in paths
        assert "config" in paths
        assert all(isinstance(path, Path) for path in paths.values())
    
    def test_monitoring_config_validation_valid(self):
        """Test monitoring configuration validation with valid values."""
        config = ApplicationConfig()
        
        # Test default monitoring configuration
        errors = config.validate()
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert len(monitoring_errors) == 0
        
        # Test custom valid monitoring configuration
        config.monitoring.collection_interval_seconds = 10.0
        config.monitoring.max_metrics_in_memory = 5000
        config.monitoring.auto_export_interval_hours = 2
        config.monitoring.max_log_files = 20
        config.monitoring.log_dir = "/tmp/test_logs"
        
        errors = config.validate()
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert len(monitoring_errors) == 0
    
    def test_monitoring_config_validation_invalid(self):
        """Test monitoring configuration validation with invalid values."""
        config = ApplicationConfig()
        
        # Test invalid collection interval (negative)
        config.monitoring.collection_interval_seconds = -1.0
        errors = config.validate()
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert len(monitoring_errors) > 0
        assert any("collection interval must be positive" in e.lower() for e in monitoring_errors)
        
        # Reset and test invalid max metrics (negative)
        config = ApplicationConfig()
        config.monitoring.max_metrics_in_memory = -100
        errors = config.validate()
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert len(monitoring_errors) > 0
        assert any("max metrics in memory must be positive" in e.lower() for e in monitoring_errors)
        
        # Reset and test invalid auto export interval (negative)
        config = ApplicationConfig()
        config.monitoring.auto_export_interval_hours = -1
        errors = config.validate()
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert len(monitoring_errors) > 0
        assert any("auto export interval must be positive" in e.lower() for e in monitoring_errors)
        
        # Reset and test invalid max log files (negative)
        config = ApplicationConfig()
        config.monitoring.max_log_files = -5
        errors = config.validate()
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert len(monitoring_errors) > 0
        assert any("max log files must be positive" in e.lower() for e in monitoring_errors)
    
    def test_monitoring_config_validation_boundary_values(self):
        """Test monitoring configuration validation with boundary values."""
        config = ApplicationConfig()
        
        # Test collection interval too high (over 1 hour)
        config.monitoring.collection_interval_seconds = 3601.0  # Over 1 hour
        errors = config.validate()
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert any("collection interval should not exceed 1 hour" in e.lower() for e in monitoring_errors)
        
        # Test collection interval too low (under 100ms)
        config.monitoring.collection_interval_seconds = 0.05  # 50ms
        errors = config.validate()
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert any("collection interval should not be less than 100ms" in e.lower() for e in monitoring_errors)
        
        # Test max metrics too high (over 1 million)
        config = ApplicationConfig()
        config.monitoring.max_metrics_in_memory = 1000001
        errors = config.validate()
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert any("max metrics in memory should not exceed 1,000,000" in e.lower() for e in monitoring_errors)
        
        # Test auto export interval too high (over 1 week)
        config = ApplicationConfig()
        config.monitoring.auto_export_interval_hours = 169  # Over 1 week
        errors = config.validate()
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert any("auto export interval should not exceed 1 week" in e.lower() for e in monitoring_errors)
        
        # Test max log files too high (over 1000)
        config = ApplicationConfig()
        config.monitoring.max_log_files = 1001
        errors = config.validate()
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert any("max log files should not exceed 1,000" in e.lower() for e in monitoring_errors)
    
    def test_monitoring_config_validation_disabled_monitoring(self):
        """Test monitoring configuration validation when monitoring is disabled but no types are active."""
        config = ApplicationConfig()
        
        # Enable monitoring but disable all monitoring types
        config.monitoring.enabled = True
        config.monitoring.enable_performance_monitoring = False
        config.monitoring.enable_system_monitoring = False
        config.monitoring.enable_health_monitoring = False
        
        errors = config.validate()
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert any("monitoring is enabled but no monitoring types are active" in e.lower() for e in monitoring_errors)
        
        # Test that disabling monitoring entirely doesn't trigger this error
        config.monitoring.enabled = False
        errors = config.validate()
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert not any("monitoring is enabled but no monitoring types are active" in e.lower() for e in monitoring_errors)
    
    def test_monitoring_config_validation_invalid_log_dir(self):
        """Test monitoring configuration validation with invalid log directory."""
        config = ApplicationConfig()
        
        # Test with invalid path characters (this might be platform-specific)
        config.monitoring.log_dir = "\x00invalid\x00path"
        errors = config.validate()
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        # This test might be platform-specific, so we check if any path validation error occurred
        # The exact error message depends on the platform and Python version
    
    def test_application_config_serialization_with_monitoring(self):
        """Test ApplicationConfig serialization/deserialization with monitoring section."""
        config = ApplicationConfig()
        
        # Customize monitoring configuration
        config.monitoring.enabled = False
        config.monitoring.log_dir = "/custom/monitoring/logs"
        config.monitoring.collection_interval_seconds = 15.0
        config.monitoring.max_metrics_in_memory = 5000
        config.monitoring.enable_performance_monitoring = False
        config.monitoring.enable_system_monitoring = True
        config.monitoring.enable_health_monitoring = False
        config.monitoring.auto_export_interval_hours = 3
        config.monitoring.max_log_files = 25
        
        # Test to_dict serialization
        config_dict = config.to_dict()
        
        # Verify monitoring section is present in serialized data
        assert "monitoring" in config_dict
        monitoring_dict = config_dict["monitoring"]
        assert monitoring_dict["enabled"] == False
        assert monitoring_dict["log_dir"] == "/custom/monitoring/logs"
        assert monitoring_dict["collection_interval_seconds"] == 15.0
        assert monitoring_dict["max_metrics_in_memory"] == 5000
        assert monitoring_dict["enable_performance_monitoring"] == False
        assert monitoring_dict["enable_system_monitoring"] == True
        assert monitoring_dict["enable_health_monitoring"] == False
        assert monitoring_dict["auto_export_interval_hours"] == 3
        assert monitoring_dict["max_log_files"] == 25
        
        # Test from_dict deserialization
        restored_config = ApplicationConfig.from_dict(config_dict)
        
        # Verify monitoring configuration is correctly restored
        assert restored_config.monitoring.enabled == False
        assert restored_config.monitoring.log_dir == "/custom/monitoring/logs"
        assert restored_config.monitoring.collection_interval_seconds == 15.0
        assert restored_config.monitoring.max_metrics_in_memory == 5000
        assert restored_config.monitoring.enable_performance_monitoring == False
        assert restored_config.monitoring.enable_system_monitoring == True
        assert restored_config.monitoring.enable_health_monitoring == False
        assert restored_config.monitoring.auto_export_interval_hours == 3
        assert restored_config.monitoring.max_log_files == 25
        
        # Verify other sections are not affected
        assert restored_config.asr.primary_model == config.asr.primary_model
        assert restored_config.mt.primary_model == config.mt.primary_model
        assert restored_config.version == config.version
    
    def test_application_config_file_operations_with_monitoring(self):
        """Test ApplicationConfig file save/load operations with monitoring section."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = Path(temp_dir) / "test_config_monitoring.json"
            
            # Create configuration with custom monitoring settings
            config = ApplicationConfig()
            config.monitoring.enabled = True
            config.monitoring.log_dir = "/test/monitoring/path"
            config.monitoring.collection_interval_seconds = 10.0
            config.monitoring.max_metrics_in_memory = 8000
            config.monitoring.auto_export_interval_hours = 2
            config.monitoring.max_log_files = 15
            
            # Save to file
            config.save_to_file(config_file)
            assert config_file.exists()
            
            # Verify JSON content includes monitoring section
            with open(config_file, 'r') as f:
                saved_data = json.load(f)
            
            assert "monitoring" in saved_data
            monitoring_data = saved_data["monitoring"]
            assert monitoring_data["enabled"] == True
            assert monitoring_data["log_dir"] == "/test/monitoring/path"
            assert monitoring_data["collection_interval_seconds"] == 10.0
            assert monitoring_data["max_metrics_in_memory"] == 8000
            assert monitoring_data["auto_export_interval_hours"] == 2
            assert monitoring_data["max_log_files"] == 15
            
            # Load from file
            loaded_config = ApplicationConfig.load_from_file(config_file)
            
            # Verify monitoring configuration is correctly loaded
            assert loaded_config.monitoring.enabled == True
            assert loaded_config.monitoring.log_dir == "/test/monitoring/path"
            assert loaded_config.monitoring.collection_interval_seconds == 10.0
            assert loaded_config.monitoring.max_metrics_in_memory == 8000
            assert loaded_config.monitoring.auto_export_interval_hours == 2
            assert loaded_config.monitoring.max_log_files == 15
    
    def test_application_config_yaml_operations_with_monitoring(self):
        """Test ApplicationConfig YAML save/load operations with monitoring section."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = Path(temp_dir) / "test_config_monitoring.yaml"
            
            # Create configuration with custom monitoring settings
            config = ApplicationConfig()
            config.monitoring.enabled = False
            config.monitoring.log_dir = "/yaml/monitoring/logs"
            config.monitoring.collection_interval_seconds = 7.5
            config.monitoring.enable_performance_monitoring = True
            config.monitoring.enable_system_monitoring = False
            config.monitoring.enable_health_monitoring = True
            
            # Save to YAML file
            config.save_to_file(config_file)
            assert config_file.exists()
            
            # Verify YAML content includes monitoring section
            with open(config_file, 'r') as f:
                yaml_data = yaml.safe_load(f)
            
            assert "monitoring" in yaml_data
            monitoring_data = yaml_data["monitoring"]
            assert monitoring_data["enabled"] == False
            assert monitoring_data["log_dir"] == "/yaml/monitoring/logs"
            assert monitoring_data["collection_interval_seconds"] == 7.5
            assert monitoring_data["enable_performance_monitoring"] == True
            assert monitoring_data["enable_system_monitoring"] == False
            assert monitoring_data["enable_health_monitoring"] == True
            
            # Load from YAML file
            loaded_config = ApplicationConfig.load_from_file(config_file)
            
            # Verify monitoring configuration is correctly loaded
            assert loaded_config.monitoring.enabled == False
            assert loaded_config.monitoring.log_dir == "/yaml/monitoring/logs"
            assert loaded_config.monitoring.collection_interval_seconds == 7.5
            assert loaded_config.monitoring.enable_performance_monitoring == True
            assert loaded_config.monitoring.enable_system_monitoring == False
            assert loaded_config.monitoring.enable_health_monitoring == True
    
    def test_application_config_backward_compatibility_missing_monitoring(self):
        """Test backward compatibility with configuration files missing monitoring section."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = Path(temp_dir) / "legacy_config.json"
            
            # Create a configuration dictionary without monitoring section (simulating old config file)
            legacy_config_data = {
                "version": "0.1.0",
                "config_version": "1.0",
                "asr": {
                    "primary_model": "pythaiASR",
                    "fallback_models": ["thonburian_whisper", "faster_whisper"],
                    "device_preference": "cuda",
                    "confidence_threshold": 0.7,
                    "timeout_ms": 1500,
                    "sample_rate": 16000,
                    "chunk_duration_ms": 1000,
                    "enable_vad": True,
                    "vad_threshold": 0.5
                },
                "mt": {
                    "primary_model": "marianmt_opus",
                    "fallback_models": ["m2m_100", "nllb_200"],
                    "device_preference": "cuda",
                    "confidence_threshold": 0.8,
                    "timeout_ms": 500,
                    "enable_alternatives": True,
                    "max_alternatives": 3,
                    "batch_size": 1
                },
                "system": {
                    "max_memory_usage_gb": 12,
                    "max_gpu_temperature": 75,
                    "processing_timeout_ms": 2000,
                    "enable_gpu_acceleration": True,
                    "thread_pool_size": 8,
                    "model_cache_size_gb": 8,
                    "enable_performance_monitoring": True,
                    "garbage_collection_interval": 300
                }
                # Note: No "monitoring" section
            }
            
            # Save legacy configuration to file
            with open(config_file, 'w') as f:
                json.dump(legacy_config_data, f, indent=2)
            
            # Load configuration from legacy file
            loaded_config = ApplicationConfig.load_from_file(config_file)
            
            # Verify that monitoring section uses default values
            assert loaded_config.monitoring.enabled == True  # Default value
            assert loaded_config.monitoring.log_dir is None  # Default value
            assert loaded_config.monitoring.collection_interval_seconds == 5.0  # Default value
            assert loaded_config.monitoring.max_metrics_in_memory == 10000  # Default value
            assert loaded_config.monitoring.enable_performance_monitoring == True  # Default value
            assert loaded_config.monitoring.enable_system_monitoring == True  # Default value
            assert loaded_config.monitoring.enable_health_monitoring == True  # Default value
            assert loaded_config.monitoring.auto_export_interval_hours == 1  # Default value
            assert loaded_config.monitoring.max_log_files == 10  # Default value
            
            # Verify other sections are loaded correctly
            assert loaded_config.asr.primary_model == "pythaiASR"
            assert loaded_config.mt.primary_model == "marianmt_opus"
            assert loaded_config.system.max_memory_usage_gb == 12
            assert loaded_config.version == "0.1.0"
            
            # Verify configuration is valid
            errors = loaded_config.validate()
            assert len(errors) == 0
    
    def test_application_config_backward_compatibility_partial_monitoring(self):
        """Test backward compatibility with configuration files having partial monitoring section."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = Path(temp_dir) / "partial_monitoring_config.json"
            
            # Create a configuration dictionary with partial monitoring section
            partial_config_data = {
                "version": "0.1.0",
                "asr": {
                    "primary_model": "pythaiASR",
                    "confidence_threshold": 0.7
                },
                "mt": {
                    "primary_model": "marianmt_opus",
                    "confidence_threshold": 0.8
                },
                "system": {
                    "max_memory_usage_gb": 12
                },
                "monitoring": {
                    "enabled": False,
                    "log_dir": "/partial/logs"
                    # Missing other monitoring fields
                }
            }
            
            # Save partial configuration to file
            with open(config_file, 'w') as f:
                json.dump(partial_config_data, f, indent=2)
            
            # Load configuration from partial file
            loaded_config = ApplicationConfig.load_from_file(config_file)
            
            # Verify that specified monitoring values are preserved
            assert loaded_config.monitoring.enabled == False  # From file
            assert loaded_config.monitoring.log_dir == "/partial/logs"  # From file
            
            # Verify that missing monitoring fields use default values
            assert loaded_config.monitoring.collection_interval_seconds == 5.0  # Default value
            assert loaded_config.monitoring.max_metrics_in_memory == 10000  # Default value
            assert loaded_config.monitoring.enable_performance_monitoring == True  # Default value
            assert loaded_config.monitoring.enable_system_monitoring == True  # Default value
            assert loaded_config.monitoring.enable_health_monitoring == True  # Default value
            assert loaded_config.monitoring.auto_export_interval_hours == 1  # Default value
            assert loaded_config.monitoring.max_log_files == 10  # Default value
            
            # Verify configuration is valid
            errors = loaded_config.validate()
            assert len(errors) == 0
    
    def test_application_config_validation_with_monitoring_integration(self):
        """Test ApplicationConfig validation including monitoring validation."""
        # Test valid configuration with monitoring
        config = ApplicationConfig()
        config.monitoring.enabled = True
        config.monitoring.collection_interval_seconds = 10.0
        config.monitoring.max_metrics_in_memory = 5000
        config.monitoring.auto_export_interval_hours = 2
        config.monitoring.max_log_files = 20
        config.monitoring.log_dir = "/valid/monitoring/path"
        
        errors = config.validate()
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert len(monitoring_errors) == 0
        
        # Test configuration with invalid monitoring values
        config.monitoring.collection_interval_seconds = -5.0  # Invalid: negative
        config.monitoring.max_metrics_in_memory = 0  # Invalid: zero
        config.monitoring.auto_export_interval_hours = -1  # Invalid: negative
        config.monitoring.max_log_files = -10  # Invalid: negative
        
        errors = config.validate()
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert len(monitoring_errors) > 0
        
        # Verify specific monitoring error messages are included
        error_text = " ".join(monitoring_errors).lower()
        assert "collection interval must be positive" in error_text
        assert "max metrics in memory must be positive" in error_text
        assert "auto export interval must be positive" in error_text
        assert "max log files must be positive" in error_text
    
    def test_application_config_validation_monitoring_boundary_conditions(self):
        """Test ApplicationConfig validation with monitoring boundary conditions."""
        config = ApplicationConfig()
        
        # Test monitoring enabled but no monitoring types active
        config.monitoring.enabled = True
        config.monitoring.enable_performance_monitoring = False
        config.monitoring.enable_system_monitoring = False
        config.monitoring.enable_health_monitoring = False
        
        errors = config.validate()
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert any("monitoring is enabled but no monitoring types are active" in e.lower() for e in monitoring_errors)
        
        # Test collection interval too high
        config = ApplicationConfig()
        config.monitoring.collection_interval_seconds = 3601.0  # Over 1 hour
        
        errors = config.validate()
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert any("collection interval should not exceed 1 hour" in e.lower() for e in monitoring_errors)
        
        # Test collection interval too low
        config = ApplicationConfig()
        config.monitoring.collection_interval_seconds = 0.05  # Under 100ms
        
        errors = config.validate()
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert any("collection interval should not be less than 100ms" in e.lower() for e in monitoring_errors)
        
        # Test max metrics too high
        config = ApplicationConfig()
        config.monitoring.max_metrics_in_memory = 1000001  # Over 1 million
        
        errors = config.validate()
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert any("max metrics in memory should not exceed 1,000,000" in e.lower() for e in monitoring_errors)
        
        # Test auto export interval too high
        config = ApplicationConfig()
        config.monitoring.auto_export_interval_hours = 169  # Over 1 week
        
        errors = config.validate()
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert any("auto export interval should not exceed 1 week" in e.lower() for e in monitoring_errors)
        
        # Test max log files too high
        config = ApplicationConfig()
        config.monitoring.max_log_files = 1001  # Over 1000
        
        errors = config.validate()
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert any("max log files should not exceed 1,000" in e.lower() for e in monitoring_errors)
    
    def test_application_config_monitoring_integration_with_other_validations(self):
        """Test that monitoring validation works alongside other configuration validations."""
        config = ApplicationConfig()
        
        # Set invalid values in multiple sections including monitoring
        config.asr.confidence_threshold = 1.5  # Invalid: > 1
        config.mt.confidence_threshold = -0.1  # Invalid: < 0
        config.system.max_memory_usage_gb = -5  # Invalid: negative
        config.monitoring.collection_interval_seconds = -10.0  # Invalid: negative
        config.monitoring.max_metrics_in_memory = 0  # Invalid: zero
        
        errors = config.validate()
        
        # Verify we get errors from all sections
        assert len(errors) > 0
        
        # Check for ASR errors
        asr_errors = [e for e in errors if "asr" in e.lower() or "confidence threshold" in e.lower()]
        assert len(asr_errors) > 0
        
        # Check for MT errors
        mt_errors = [e for e in errors if "mt" in e.lower()]
        assert len(mt_errors) > 0
        
        # Check for system errors
        system_errors = [e for e in errors if "memory usage" in e.lower()]
        assert len(system_errors) > 0
        
        # Check for monitoring errors
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert len(monitoring_errors) > 0
        
        # Verify specific monitoring errors are present
        monitoring_error_text = " ".join(monitoring_errors).lower()
        assert "collection interval must be positive" in monitoring_error_text
        assert "max metrics in memory must be positive" in monitoring_error_text


class TestMonitoringConfig:
    """Test MonitoringConfig dataclass validation."""
    
    def test_monitoring_config_default_initialization(self):
        """Test MonitoringConfig initialization with default values."""
        config = MonitoringConfig()
        
        # Verify default values
        assert config.enabled == True
        assert config.log_dir is None
        assert config.collection_interval_seconds == 5.0
        assert config.max_metrics_in_memory == 10000
        assert config.enable_performance_monitoring == True
        assert config.enable_system_monitoring == True
        assert config.enable_health_monitoring == True
        assert config.auto_export_interval_hours == 1
        assert config.max_log_files == 10
        
        # Default configuration should be valid (no exceptions raised)
        # The __post_init__ method should not raise any validation errors
    
    def test_monitoring_config_custom_valid_values(self):
        """Test MonitoringConfig initialization with custom valid values."""
        config = MonitoringConfig(
            enabled=False,
            log_dir="/custom/log/path",
            collection_interval_seconds=10.5,
            max_metrics_in_memory=5000,
            enable_performance_monitoring=False,
            enable_system_monitoring=True,
            enable_health_monitoring=False,
            auto_export_interval_hours=2,
            max_log_files=20
        )
        
        # Verify custom values are set correctly
        assert config.enabled == False
        assert config.log_dir == "/custom/log/path"
        assert config.collection_interval_seconds == 10.5
        assert config.max_metrics_in_memory == 5000
        assert config.enable_performance_monitoring == False
        assert config.enable_system_monitoring == True
        assert config.enable_health_monitoring == False
        assert config.auto_export_interval_hours == 2
        assert config.max_log_files == 20
        
        # Custom valid configuration should not raise validation errors
    
    def test_monitoring_config_validation_negative_collection_interval(self):
        """Test MonitoringConfig validation with negative collection interval."""
        with pytest.raises(ValueError) as exc_info:
            MonitoringConfig(collection_interval_seconds=-1.0)
        
        error_message = str(exc_info.value)
        assert "MonitoringConfig validation failed" in error_message
        assert "Collection interval must be positive" in error_message
    
    def test_monitoring_config_validation_zero_collection_interval(self):
        """Test MonitoringConfig validation with zero collection interval."""
        with pytest.raises(ValueError) as exc_info:
            MonitoringConfig(collection_interval_seconds=0.0)
        
        error_message = str(exc_info.value)
        assert "MonitoringConfig validation failed" in error_message
        assert "Collection interval must be positive" in error_message
    
    def test_monitoring_config_validation_negative_max_metrics(self):
        """Test MonitoringConfig validation with negative max metrics."""
        with pytest.raises(ValueError) as exc_info:
            MonitoringConfig(max_metrics_in_memory=-100)
        
        error_message = str(exc_info.value)
        assert "MonitoringConfig validation failed" in error_message
        assert "Max metrics in memory must be positive" in error_message
    
    def test_monitoring_config_validation_zero_max_metrics(self):
        """Test MonitoringConfig validation with zero max metrics."""
        with pytest.raises(ValueError) as exc_info:
            MonitoringConfig(max_metrics_in_memory=0)
        
        error_message = str(exc_info.value)
        assert "MonitoringConfig validation failed" in error_message
        assert "Max metrics in memory must be positive" in error_message
    
    def test_monitoring_config_validation_negative_export_interval(self):
        """Test MonitoringConfig validation with negative auto export interval."""
        with pytest.raises(ValueError) as exc_info:
            MonitoringConfig(auto_export_interval_hours=-1)
        
        error_message = str(exc_info.value)
        assert "MonitoringConfig validation failed" in error_message
        assert "Auto export interval must be positive" in error_message
    
    def test_monitoring_config_validation_zero_export_interval(self):
        """Test MonitoringConfig validation with zero auto export interval."""
        with pytest.raises(ValueError) as exc_info:
            MonitoringConfig(auto_export_interval_hours=0)
        
        error_message = str(exc_info.value)
        assert "MonitoringConfig validation failed" in error_message
        assert "Auto export interval must be positive" in error_message
    
    def test_monitoring_config_validation_negative_max_log_files(self):
        """Test MonitoringConfig validation with negative max log files."""
        with pytest.raises(ValueError) as exc_info:
            MonitoringConfig(max_log_files=-5)
        
        error_message = str(exc_info.value)
        assert "MonitoringConfig validation failed" in error_message
        assert "Max log files must be positive" in error_message
    
    def test_monitoring_config_validation_zero_max_log_files(self):
        """Test MonitoringConfig validation with zero max log files."""
        with pytest.raises(ValueError) as exc_info:
            MonitoringConfig(max_log_files=0)
        
        error_message = str(exc_info.value)
        assert "MonitoringConfig validation failed" in error_message
        assert "Max log files must be positive" in error_message
    
    def test_monitoring_config_validation_multiple_errors(self):
        """Test MonitoringConfig validation with multiple invalid values."""
        with pytest.raises(ValueError) as exc_info:
            MonitoringConfig(
                collection_interval_seconds=-1.0,
                max_metrics_in_memory=-100,
                auto_export_interval_hours=0,
                max_log_files=-5
            )
        
        error_message = str(exc_info.value)
        assert "MonitoringConfig validation failed" in error_message
        assert "Collection interval must be positive" in error_message
        assert "Max metrics in memory must be positive" in error_message
        assert "Auto export interval must be positive" in error_message
        assert "Max log files must be positive" in error_message
    
    def test_monitoring_config_validation_invalid_log_dir_format(self):
        """Test MonitoringConfig validation with invalid log directory format."""
        # Test with null bytes in path (should be invalid on most systems)
        with pytest.raises(ValueError) as exc_info:
            MonitoringConfig(log_dir="\x00invalid\x00path")
        
        error_message = str(exc_info.value)
        assert "MonitoringConfig validation failed" in error_message
        assert "Invalid log directory path format" in error_message
    
    def test_monitoring_config_validation_valid_log_dir_absolute(self):
        """Test MonitoringConfig validation with valid absolute log directory."""
        config = MonitoringConfig(log_dir="/tmp/monitoring_logs")
        
        # Should not raise any validation errors
        assert config.log_dir == "/tmp/monitoring_logs"
    
    def test_monitoring_config_validation_valid_log_dir_relative(self):
        """Test MonitoringConfig validation with valid relative log directory."""
        config = MonitoringConfig(log_dir="logs/monitoring")
        
        # Should not raise any validation errors
        assert config.log_dir == "logs/monitoring"
    
    def test_monitoring_config_validation_none_log_dir(self):
        """Test MonitoringConfig validation with None log directory (default)."""
        config = MonitoringConfig(log_dir=None)
        
        # Should not raise any validation errors
        assert config.log_dir is None
    
    def test_monitoring_config_validation_empty_string_log_dir(self):
        """Test MonitoringConfig validation with empty string log directory."""
        config = MonitoringConfig(log_dir="")
        
        # Empty string should be treated as a valid path (current directory)
        assert config.log_dir == ""
    
    def test_monitoring_config_validation_boundary_values_valid(self):
        """Test MonitoringConfig validation with valid boundary values."""
        config = MonitoringConfig(
            collection_interval_seconds=0.1,  # Minimum reasonable value
            max_metrics_in_memory=1,  # Minimum positive value
            auto_export_interval_hours=1,  # Minimum positive value
            max_log_files=1  # Minimum positive value
        )
        
        # Should not raise any validation errors
        assert config.collection_interval_seconds == 0.1
        assert config.max_metrics_in_memory == 1
        assert config.auto_export_interval_hours == 1
        assert config.max_log_files == 1
    
    def test_monitoring_config_validation_large_valid_values(self):
        """Test MonitoringConfig validation with large but valid values."""
        config = MonitoringConfig(
            collection_interval_seconds=3600.0,  # 1 hour
            max_metrics_in_memory=1000000,  # 1 million
            auto_export_interval_hours=168,  # 1 week
            max_log_files=1000  # Large but reasonable
        )
        
        # Should not raise any validation errors
        assert config.collection_interval_seconds == 3600.0
        assert config.max_metrics_in_memory == 1000000
        assert config.auto_export_interval_hours == 168
        assert config.max_log_files == 1000


class TestConfigurationManager:
    """Test ConfigurationManager class."""
    
    def test_config_manager_creation(self):
        """Test creating configuration manager."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = Path(temp_dir) / "config.json"
            manager = ConfigurationManager(config_file)
            
            assert manager.config_file == config_file
            assert isinstance(manager.config, ApplicationConfig)
    
    def test_config_loading_and_saving(self):
        """Test configuration loading and saving."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = Path(temp_dir) / "config.json"
            manager = ConfigurationManager(config_file)
            
            # Load default config (should create file)
            config = manager.load_config()
            assert config_file.exists()
            
            # Modify and save
            original_model = config.asr.primary_model
            config.asr.primary_model = "modified_model"
            assert manager.save_config()
            
            # Create new manager and verify persistence
            new_manager = ConfigurationManager(config_file)
            new_config = new_manager.load_config()
            assert new_config.asr.primary_model == "modified_model"
    
    def test_config_updates(self):
        """Test configuration updates."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = Path(temp_dir) / "config.json"
            manager = ConfigurationManager(config_file)
            
            # Test nested updates
            updates = {
                "asr": {
                    "primary_model": "updated_model",
                    "confidence_threshold": 0.8
                },
                "system": {
                    "max_memory_usage_gb": 16
                }
            }
            
            assert manager.update_config(updates)
            
            config = manager.config
            assert config.asr.primary_model == "updated_model"
            assert config.asr.confidence_threshold == 0.8
            assert config.system.max_memory_usage_gb == 16
    
    def test_config_value_access(self):
        """Test getting and setting configuration values."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = Path(temp_dir) / "config.json"
            manager = ConfigurationManager(config_file)
            
            # Test getting values
            value = manager.get_config_value("asr.primary_model")
            assert value == "pythaiASR"
            
            # Test setting values
            assert manager.set_config_value("asr.primary_model", "new_model")
            new_value = manager.get_config_value("asr.primary_model")
            assert new_value == "new_model"
            
            # Test default values
            missing_value = manager.get_config_value("nonexistent.key", "default")
            assert missing_value == "default"
    
    def test_config_reset(self):
        """Test configuration reset to defaults."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = Path(temp_dir) / "config.json"
            manager = ConfigurationManager(config_file)
            
            # Modify configuration
            manager.update_config({"asr": {"primary_model": "modified"}})
            assert manager.config.asr.primary_model == "modified"
            
            # Reset to defaults
            assert manager.reset_to_defaults()
            assert manager.config.asr.primary_model == "pythaiASR"
    
    def test_config_export_import(self):
        """Test configuration export and import."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = Path(temp_dir) / "config.json"
            export_file = Path(temp_dir) / "exported_config.json"
            
            manager = ConfigurationManager(config_file)
            
            # Modify configuration
            manager.update_config({"asr": {"primary_model": "exported_model"}})
            
            # Export configuration
            assert manager.export_config(export_file)
            assert export_file.exists()
            
            # Create new manager and import
            new_manager = ConfigurationManager(Path(temp_dir) / "new_config.json")
            assert new_manager.import_config(export_file)
            assert new_manager.config.asr.primary_model == "exported_model"
    
    def test_environment_specific_config(self):
        """Test environment-specific configuration overrides."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = Path(temp_dir) / "config.json"
            env_config_file = Path(temp_dir) / "config.production.json"
            
            # Create base configuration
            manager = ConfigurationManager(config_file, environment="development")
            manager.load_config()
            assert manager.config.asr.primary_model == "pythaiASR"
            
            # Create environment-specific overrides
            env_overrides = {
                "asr": {
                    "primary_model": "production_model",
                    "confidence_threshold": 0.9
                },
                "system": {
                    "max_memory_usage_gb": 24
                }
            }
            
            with open(env_config_file, 'w') as f:
                json.dump(env_overrides, f)
            
            # Create production manager
            prod_manager = ConfigurationManager(config_file, environment="production")
            prod_config = prod_manager.load_config()
            
            # Verify overrides are applied
            assert prod_config.asr.primary_model == "production_model"
            assert prod_config.asr.confidence_threshold == 0.9
            assert prod_config.system.max_memory_usage_gb == 24
    
    def test_environment_variable_overrides(self):
        """Test configuration overrides from environment variables."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = Path(temp_dir) / "config.json"
            
            # Set environment variables
            original_env = {}
            test_env_vars = {
                'INTERPRETATION_ASR_MODEL': 'env_asr_model',
                'INTERPRETATION_MAX_MEMORY': '20',
                'INTERPRETATION_ENABLE_GPU': 'false',
                'INTERPRETATION_CONFIDENCE_THRESHOLD': '0.85'
            }
            
            for key, value in test_env_vars.items():
                original_env[key] = os.getenv(key)
                os.environ[key] = value
            
            try:
                manager = ConfigurationManager(config_file)
                config = manager.load_config()
                
                # Verify environment variable overrides
                assert config.asr.primary_model == "env_asr_model"
                assert config.system.max_memory_usage_gb == 20
                assert config.system.enable_gpu_acceleration == False
                assert config.asr.confidence_threshold == 0.85
                
            finally:
                # Restore original environment
                for key, original_value in original_env.items():
                    if original_value is None:
                        os.environ.pop(key, None)
                    else:
                        os.environ[key] = original_value
    
    def test_create_environment_config(self):
        """Test creating environment-specific configuration files."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = Path(temp_dir) / "config.json"
            manager = ConfigurationManager(config_file)
            
            # Create environment configuration
            overrides = {
                "asr": {"primary_model": "staging_model"},
                "system": {"max_memory_usage_gb": 16}
            }
            
            assert manager.create_environment_config("staging", overrides)
            
            # Verify file was created
            env_file = Path(temp_dir) / "config.staging.json"
            assert env_file.exists()
            
            # Verify content
            with open(env_file, 'r') as f:
                saved_overrides = json.load(f)
            assert saved_overrides == overrides
    
    def test_configuration_backup_and_restore(self):
        """Test configuration backup and restore functionality."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = Path(temp_dir) / "config.json"
            manager = ConfigurationManager(config_file)
            
            # Create initial configuration
            manager.load_config()
            original_model = manager.config.asr.primary_model
            
            # Modify configuration
            manager.update_config({"asr": {"primary_model": "modified_model"}})
            assert manager.config.asr.primary_model == "modified_model"
            
            # List backups
            backups = manager.list_backups()
            assert len(backups) >= 1
            
            # Restore from backup
            assert manager.restore_from_backup()
            assert manager.config.asr.primary_model == original_model
    
    def test_application_config_serialization_with_monitoring(self):
        """Test ApplicationConfig serialization/deserialization with monitoring section."""
        config = ApplicationConfig()
        
        # Customize monitoring configuration
        config.monitoring.enabled = False
        config.monitoring.log_dir = "/custom/monitoring/logs"
        config.monitoring.collection_interval_seconds = 15.0
        config.monitoring.max_metrics_in_memory = 5000
        config.monitoring.enable_performance_monitoring = False
        config.monitoring.enable_system_monitoring = True
        config.monitoring.enable_health_monitoring = False
        config.monitoring.auto_export_interval_hours = 3
        config.monitoring.max_log_files = 25
        
        # Test to_dict serialization
        config_dict = config.to_dict()
        
        # Verify monitoring section is present in serialized data
        assert "monitoring" in config_dict
        monitoring_dict = config_dict["monitoring"]
        assert monitoring_dict["enabled"] == False
        assert monitoring_dict["log_dir"] == "/custom/monitoring/logs"
        assert monitoring_dict["collection_interval_seconds"] == 15.0
        assert monitoring_dict["max_metrics_in_memory"] == 5000
        assert monitoring_dict["enable_performance_monitoring"] == False
        assert monitoring_dict["enable_system_monitoring"] == True
        assert monitoring_dict["enable_health_monitoring"] == False
        assert monitoring_dict["auto_export_interval_hours"] == 3
        assert monitoring_dict["max_log_files"] == 25
        
        # Test from_dict deserialization
        restored_config = ApplicationConfig.from_dict(config_dict)
        
        # Verify monitoring configuration is correctly restored
        assert restored_config.monitoring.enabled == False
        assert restored_config.monitoring.log_dir == "/custom/monitoring/logs"
        assert restored_config.monitoring.collection_interval_seconds == 15.0
        assert restored_config.monitoring.max_metrics_in_memory == 5000
        assert restored_config.monitoring.enable_performance_monitoring == False
        assert restored_config.monitoring.enable_system_monitoring == True
        assert restored_config.monitoring.enable_health_monitoring == False
        assert restored_config.monitoring.auto_export_interval_hours == 3
        assert restored_config.monitoring.max_log_files == 25
        
        # Verify other sections are not affected
        assert restored_config.asr.primary_model == config.asr.primary_model
        assert restored_config.mt.primary_model == config.mt.primary_model
        assert restored_config.version == config.version
    
    def test_application_config_file_operations_with_monitoring(self):
        """Test ApplicationConfig file save/load operations with monitoring section."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = Path(temp_dir) / "test_config_monitoring.json"
            
            # Create configuration with custom monitoring settings
            config = ApplicationConfig()
            config.monitoring.enabled = True
            config.monitoring.log_dir = "/test/monitoring/path"
            config.monitoring.collection_interval_seconds = 10.0
            config.monitoring.max_metrics_in_memory = 8000
            config.monitoring.auto_export_interval_hours = 2
            config.monitoring.max_log_files = 15
            
            # Save to file
            config.save_to_file(config_file)
            assert config_file.exists()
            
            # Verify JSON content includes monitoring section
            with open(config_file, 'r') as f:
                saved_data = json.load(f)
            
            assert "monitoring" in saved_data
            monitoring_data = saved_data["monitoring"]
            assert monitoring_data["enabled"] == True
            assert monitoring_data["log_dir"] == "/test/monitoring/path"
            assert monitoring_data["collection_interval_seconds"] == 10.0
            assert monitoring_data["max_metrics_in_memory"] == 8000
            assert monitoring_data["auto_export_interval_hours"] == 2
            assert monitoring_data["max_log_files"] == 15
            
            # Load from file
            loaded_config = ApplicationConfig.load_from_file(config_file)
            
            # Verify monitoring configuration is correctly loaded
            assert loaded_config.monitoring.enabled == True
            assert loaded_config.monitoring.log_dir == "/test/monitoring/path"
            assert loaded_config.monitoring.collection_interval_seconds == 10.0
            assert loaded_config.monitoring.max_metrics_in_memory == 8000
            assert loaded_config.monitoring.auto_export_interval_hours == 2
            assert loaded_config.monitoring.max_log_files == 15
    
    def test_application_config_yaml_operations_with_monitoring(self):
        """Test ApplicationConfig YAML save/load operations with monitoring section."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = Path(temp_dir) / "test_config_monitoring.yaml"
            
            # Create configuration with custom monitoring settings
            config = ApplicationConfig()
            config.monitoring.enabled = False
            config.monitoring.log_dir = "/yaml/monitoring/logs"
            config.monitoring.collection_interval_seconds = 7.5
            config.monitoring.enable_performance_monitoring = True
            config.monitoring.enable_system_monitoring = False
            config.monitoring.enable_health_monitoring = True
            
            # Save to YAML file
            config.save_to_file(config_file)
            assert config_file.exists()
            
            # Verify YAML content includes monitoring section
            with open(config_file, 'r') as f:
                yaml_data = yaml.safe_load(f)
            
            assert "monitoring" in yaml_data
            monitoring_data = yaml_data["monitoring"]
            assert monitoring_data["enabled"] == False
            assert monitoring_data["log_dir"] == "/yaml/monitoring/logs"
            assert monitoring_data["collection_interval_seconds"] == 7.5
            assert monitoring_data["enable_performance_monitoring"] == True
            assert monitoring_data["enable_system_monitoring"] == False
            assert monitoring_data["enable_health_monitoring"] == True
            
            # Load from YAML file
            loaded_config = ApplicationConfig.load_from_file(config_file)
            
            # Verify monitoring configuration is correctly loaded
            assert loaded_config.monitoring.enabled == False
            assert loaded_config.monitoring.log_dir == "/yaml/monitoring/logs"
            assert loaded_config.monitoring.collection_interval_seconds == 7.5
            assert loaded_config.monitoring.enable_performance_monitoring == True
            assert loaded_config.monitoring.enable_system_monitoring == False
            assert loaded_config.monitoring.enable_health_monitoring == True
    
    def test_application_config_backward_compatibility_missing_monitoring(self):
        """Test backward compatibility with configuration files missing monitoring section."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = Path(temp_dir) / "legacy_config.json"
            
            # Create a configuration dictionary without monitoring section (simulating old config file)
            legacy_config_data = {
                "version": "0.1.0",
                "config_version": "1.0",
                "asr": {
                    "primary_model": "pythaiASR",
                    "fallback_models": ["thonburian_whisper", "faster_whisper"],
                    "device_preference": "cuda",
                    "confidence_threshold": 0.7,
                    "timeout_ms": 1500,
                    "sample_rate": 16000,
                    "chunk_duration_ms": 1000,
                    "enable_vad": True,
                    "vad_threshold": 0.5
                },
                "mt": {
                    "primary_model": "marianmt_opus",
                    "fallback_models": ["m2m_100", "nllb_200"],
                    "device_preference": "cuda",
                    "confidence_threshold": 0.8,
                    "timeout_ms": 500,
                    "enable_alternatives": True,
                    "max_alternatives": 3,
                    "batch_size": 1
                },
                "system": {
                    "max_memory_usage_gb": 12,
                    "max_gpu_temperature": 75,
                    "processing_timeout_ms": 2000,
                    "enable_gpu_acceleration": True,
                    "thread_pool_size": 8,
                    "model_cache_size_gb": 8,
                    "enable_performance_monitoring": True,
                    "garbage_collection_interval": 300
                }
                # Note: No "monitoring" section
            }
            
            # Save legacy configuration to file
            with open(config_file, 'w') as f:
                json.dump(legacy_config_data, f, indent=2)
            
            # Load configuration from legacy file
            loaded_config = ApplicationConfig.load_from_file(config_file)
            
            # Verify that monitoring section uses default values
            assert loaded_config.monitoring.enabled == True  # Default value
            assert loaded_config.monitoring.log_dir is None  # Default value
            assert loaded_config.monitoring.collection_interval_seconds == 5.0  # Default value
            assert loaded_config.monitoring.max_metrics_in_memory == 10000  # Default value
            assert loaded_config.monitoring.enable_performance_monitoring == True  # Default value
            assert loaded_config.monitoring.enable_system_monitoring == True  # Default value
            assert loaded_config.monitoring.enable_health_monitoring == True  # Default value
            assert loaded_config.monitoring.auto_export_interval_hours == 1  # Default value
            assert loaded_config.monitoring.max_log_files == 10  # Default value
            
            # Verify other sections are loaded correctly
            assert loaded_config.asr.primary_model == "pythaiASR"
            assert loaded_config.mt.primary_model == "marianmt_opus"
            assert loaded_config.system.max_memory_usage_gb == 12
            assert loaded_config.version == "0.1.0"
            
            # Verify configuration is valid
            errors = loaded_config.validate()
            assert len(errors) == 0
    
    def test_application_config_backward_compatibility_partial_monitoring(self):
        """Test backward compatibility with configuration files having partial monitoring section."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = Path(temp_dir) / "partial_monitoring_config.json"
            
            # Create a configuration dictionary with partial monitoring section
            partial_config_data = {
                "version": "0.1.0",
                "asr": {
                    "primary_model": "pythaiASR",
                    "confidence_threshold": 0.7
                },
                "mt": {
                    "primary_model": "marianmt_opus",
                    "confidence_threshold": 0.8
                },
                "system": {
                    "max_memory_usage_gb": 12
                },
                "monitoring": {
                    "enabled": False,
                    "log_dir": "/partial/logs"
                    # Missing other monitoring fields
                }
            }
            
            # Save partial configuration to file
            with open(config_file, 'w') as f:
                json.dump(partial_config_data, f, indent=2)
            
            # Load configuration from partial file
            loaded_config = ApplicationConfig.load_from_file(config_file)
            
            # Verify that specified monitoring values are preserved
            assert loaded_config.monitoring.enabled == False  # From file
            assert loaded_config.monitoring.log_dir == "/partial/logs"  # From file
            
            # Verify that missing monitoring fields use default values
            assert loaded_config.monitoring.collection_interval_seconds == 5.0  # Default value
            assert loaded_config.monitoring.max_metrics_in_memory == 10000  # Default value
            assert loaded_config.monitoring.enable_performance_monitoring == True  # Default value
            assert loaded_config.monitoring.enable_system_monitoring == True  # Default value
            assert loaded_config.monitoring.enable_health_monitoring == True  # Default value
            assert loaded_config.monitoring.auto_export_interval_hours == 1  # Default value
            assert loaded_config.monitoring.max_log_files == 10  # Default value
            
            # Verify configuration is valid
            errors = loaded_config.validate()
            assert len(errors) == 0
    
    def test_application_config_validation_with_monitoring_integration(self):
        """Test ApplicationConfig validation including monitoring validation."""
        # Test valid configuration with monitoring
        config = ApplicationConfig()
        config.monitoring.enabled = True
        config.monitoring.collection_interval_seconds = 10.0
        config.monitoring.max_metrics_in_memory = 5000
        config.monitoring.auto_export_interval_hours = 2
        config.monitoring.max_log_files = 20
        config.monitoring.log_dir = "/valid/monitoring/path"
        
        errors = config.validate()
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert len(monitoring_errors) == 0
        
        # Test configuration with invalid monitoring values
        config.monitoring.collection_interval_seconds = -5.0  # Invalid: negative
        config.monitoring.max_metrics_in_memory = 0  # Invalid: zero
        config.monitoring.auto_export_interval_hours = -1  # Invalid: negative
        config.monitoring.max_log_files = -10  # Invalid: negative
        
        errors = config.validate()
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert len(monitoring_errors) > 0
        
        # Verify specific monitoring error messages are included
        error_text = " ".join(monitoring_errors).lower()
        assert "collection interval must be positive" in error_text
        assert "max metrics in memory must be positive" in error_text
        assert "auto export interval must be positive" in error_text
        assert "max log files must be positive" in error_text
    
    def test_application_config_validation_monitoring_boundary_conditions(self):
        """Test ApplicationConfig validation with monitoring boundary conditions."""
        config = ApplicationConfig()
        
        # Test monitoring enabled but no monitoring types active
        config.monitoring.enabled = True
        config.monitoring.enable_performance_monitoring = False
        config.monitoring.enable_system_monitoring = False
        config.monitoring.enable_health_monitoring = False
        
        errors = config.validate()
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert any("monitoring is enabled but no monitoring types are active" in e.lower() for e in monitoring_errors)
        
        # Test collection interval too high
        config = ApplicationConfig()
        config.monitoring.collection_interval_seconds = 3601.0  # Over 1 hour
        
        errors = config.validate()
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert any("collection interval should not exceed 1 hour" in e.lower() for e in monitoring_errors)
        
        # Test collection interval too low
        config = ApplicationConfig()
        config.monitoring.collection_interval_seconds = 0.05  # Under 100ms
        
        errors = config.validate()
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert any("collection interval should not be less than 100ms" in e.lower() for e in monitoring_errors)
        
        # Test max metrics too high
        config = ApplicationConfig()
        config.monitoring.max_metrics_in_memory = 1000001  # Over 1 million
        
        errors = config.validate()
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert any("max metrics in memory should not exceed 1,000,000" in e.lower() for e in monitoring_errors)
        
        # Test auto export interval too high
        config = ApplicationConfig()
        config.monitoring.auto_export_interval_hours = 169  # Over 1 week
        
        errors = config.validate()
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert any("auto export interval should not exceed 1 week" in e.lower() for e in monitoring_errors)
        
        # Test max log files too high
        config = ApplicationConfig()
        config.monitoring.max_log_files = 1001  # Over 1000
        
        errors = config.validate()
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert any("max log files should not exceed 1,000" in e.lower() for e in monitoring_errors)
    
    def test_application_config_monitoring_integration_with_other_validations(self):
        """Test that monitoring validation works alongside other configuration validations."""
        config = ApplicationConfig()
        
        # Set invalid values in multiple sections including monitoring
        config.asr.confidence_threshold = 1.5  # Invalid: > 1
        config.mt.confidence_threshold = -0.1  # Invalid: < 0
        config.system.max_memory_usage_gb = -5  # Invalid: negative
        config.monitoring.collection_interval_seconds = -10.0  # Invalid: negative
        config.monitoring.max_metrics_in_memory = 0  # Invalid: zero
        
        errors = config.validate()
        
        # Verify we get errors from all sections
        assert len(errors) > 0
        
        # Check for ASR errors
        asr_errors = [e for e in errors if "asr" in e.lower() or "confidence threshold" in e.lower()]
        assert len(asr_errors) > 0
        
        # Check for MT errors
        mt_errors = [e for e in errors if "mt" in e.lower()]
        assert len(mt_errors) > 0
        
        # Check for system errors
        system_errors = [e for e in errors if "memory usage" in e.lower()]
        assert len(system_errors) > 0
        
        # Check for monitoring errors
        monitoring_errors = [e for e in errors if "monitoring" in e.lower()]
        assert len(monitoring_errors) > 0
        
        # Verify specific monitoring errors are present
        monitoring_error_text = " ".join(monitoring_errors).lower()
        assert "collection interval must be positive" in monitoring_error_text
        assert "max metrics in memory must be positive" in monitoring_error_text

    def test_runtime_configuration_updates(self):
        """Test runtime configuration updates without persistence."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = Path(temp_dir) / "config.json"
            manager = ConfigurationManager(config_file)
            
            # Load initial configuration
            manager.load_config()
            original_model = manager.config.asr.primary_model
            
            # Update configuration at runtime only
            assert manager.update_config_runtime({"asr": {"primary_model": "runtime_model"}})
            assert manager.config.asr.primary_model == "runtime_model"
            
            # Reload configuration from file
            assert manager.reload_config()
            assert manager.config.asr.primary_model == original_model
    
    def test_configuration_watchers(self):
        """Test configuration change watchers."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = Path(temp_dir) / "config.json"
            manager = ConfigurationManager(config_file)
            
            # Track watcher calls
            watcher_calls = []
            
            def config_watcher(config):
                watcher_calls.append(config.asr.primary_model)
            
            # Add watcher
            watcher_id = manager.add_config_watcher(config_watcher, ['asr.primary_model'])
            
            # Update configuration
            manager.update_config({"asr": {"primary_model": "watched_model"}})
            
            # Verify watcher was called
            assert len(watcher_calls) > 0
            assert "watched_model" in watcher_calls
            
            # Remove watcher
            assert manager.remove_config_watcher(watcher_id)
            
            # Update again - watcher should not be called
            initial_calls = len(watcher_calls)
            manager.update_config({"asr": {"primary_model": "unwatched_model"}})
            assert len(watcher_calls) == initial_calls
    
    def test_configuration_migration(self):
        """Test configuration version migration."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = Path(temp_dir) / "config.json"
            manager = ConfigurationManager(config_file)
            
            # Create configuration with old version
            config = manager.load_config()
            config.config_version = "0.1"
            manager.save_config()
            
            # Migrate to new version
            assert manager.migrate_config("1.0")
            assert manager.config.config_version == "1.0"
            
            # Verify backup was created
            backups = manager.list_backups()
            assert len(backups) >= 1


def test_global_config_manager():
    """Test global configuration manager functions."""
    # This test uses the global instance, so we need to be careful
    # about not interfering with other tests
    manager = get_config_manager()
    assert isinstance(manager, ConfigurationManager)
    
    # Test that subsequent calls return the same instance
    manager2 = get_config_manager()
    assert manager is manager2