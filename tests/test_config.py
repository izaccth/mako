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