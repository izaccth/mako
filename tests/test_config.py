"""Tests for configuration management system."""

import pytest
import tempfile
import json
from pathlib import Path

from src.config import (
    ApplicationConfig,
    ASRConfig,
    MTConfig,
    ConfigurationManager,
    get_config_manager
)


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
    
    def test_model_paths(self):
        """Test model path generation."""
        config = ApplicationConfig()
        paths = config.get_model_paths()
        
        assert "asr" in paths
        assert "mt" in paths
        assert "config" in paths
        assert all(isinstance(path, Path) for path in paths.values())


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


def test_global_config_manager():
    """Test global configuration manager functions."""
    # This test uses the global instance, so we need to be careful
    # about not interfering with other tests
    manager = get_config_manager()
    assert isinstance(manager, ConfigurationManager)
    
    # Test that subsequent calls return the same instance
    manager2 = get_config_manager()
    assert manager is manager2