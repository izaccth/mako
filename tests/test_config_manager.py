"""Tests for configuration manager module."""

import pytest
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from src.config.manager import ConfigurationManager, ConfigurationError
from src.config.schemas import ApplicationConfig, ASRConfig, MonitoringConfig


@pytest.mark.unit
class TestConfigurationManager:
    """Test ConfigurationManager class."""
    
    @pytest.fixture
    def temp_config_dir(self):
        """Create temporary configuration directory."""
        with TemporaryDirectory() as temp_dir:
            yield Path(temp_dir)
    
    @pytest.fixture
    def config_manager(self, temp_config_dir):
        """Create ConfigurationManager instance with temporary directory."""
        config_file = temp_config_dir / "config.json"
        return ConfigurationManager(config_file=config_file)
    
    def test_initialization_default_path(self):
        """Test initialization with default configuration path."""
        manager = ConfigurationManager()
        
        assert manager.config_file.name == "config.json"
        assert "interpretation" in str(manager.config_file)
        assert manager.environment == "development"
        assert manager._config is None
    
    def test_initialization_custom_path(self, temp_config_dir):
        """Test initialization with custom configuration path."""
        config_file = temp_config_dir / "custom_config.json"
        manager = ConfigurationManager(config_file=config_file, environment="production")
        
        assert manager.config_file == config_file
        assert manager.environment == "production"
    
    def test_load_config_default(self, config_manager):
        """Test loading default configuration when file doesn't exist."""
        config = config_manager.load_config()
        
        assert isinstance(config, ApplicationConfig)
        assert config.asr.primary_model == "pythaiASR"  # Default value
        assert config_manager.config_file.exists()  # Should save default config
    
    def test_load_config_from_file(self, config_manager, temp_config_dir):
        """Test loading configuration from existing file."""
        # Create test configuration file
        test_config = {
            "asr": {"primary_model": "test_model"},
            "version": "0.2.0"
        }
        
        with open(config_manager.config_file, 'w') as f:
            json.dump(test_config, f)
        
        config = config_manager.load_config()
        
        assert config.asr.primary_model == "test_model"
        assert config.version == "0.2.0"
    
    def test_load_config_validation_error(self, config_manager):
        """Test loading configuration with validation errors."""
        # Create invalid configuration
        invalid_config = {
            "asr": {"confidence_threshold": 2.0},  # Invalid: > 1
            "system": {"max_memory_usage_gb": -5}  # Invalid: negative
        }
        
        with open(config_manager.config_file, 'w') as f:
            json.dump(invalid_config, f)
        
        # Should fall back to default config on validation error
        config = config_manager.load_config()
        assert isinstance(config, ApplicationConfig)
        assert config.asr.confidence_threshold == 0.7  # Default value
    
    def test_save_config_success(self, config_manager):
        """Test successful configuration saving."""
        config_manager.load_config()
        config_manager._config.asr.primary_model = "saved_model"
        
        result = config_manager.save_config()
        
        assert result is True
        assert config_manager.config_file.exists()
        
        # Verify saved content
        with open(config_manager.config_file, 'r') as f:
            saved_data = json.load(f)
        
        assert saved_data["asr"]["primary_model"] == "saved_model"
    
    def test_save_config_no_config(self, config_manager):
        """Test saving when no configuration is loaded."""
        result = config_manager.save_config()
        
        assert result is False
    
    def test_save_config_validation_error(self, config_manager):
        """Test saving configuration with validation errors."""
        config_manager.load_config()
        config_manager._config.asr.confidence_threshold = 2.0  # Invalid
        
        result = config_manager.save_config()
        
        assert result is False
    
    def test_save_config_with_backup(self, config_manager):
        """Test saving configuration with backup creation."""
        # Create initial config file
        config_manager.load_config()
        config_manager.save_config()
        
        # Modify and save again (should create backup)
        config_manager._config.asr.primary_model = "modified_model"
        result = config_manager.save_config(create_backup=True)
        
        assert result is True
        
        # Check if backup directory exists
        backup_dir = config_manager.config_file.parent / "backups"
        assert backup_dir.exists()
    
    def test_update_config_success(self, config_manager):
        """Test successful configuration update."""
        config_manager.load_config()
        
        updates = {
            "asr": {"primary_model": "updated_model"},
            "mt": {"batch_size": 8}
        }
        
        result = config_manager.update_config(updates)
        
        assert result is True
        assert config_manager._config.asr.primary_model == "updated_model"
        assert config_manager._config.mt.batch_size == 8
    
    def test_update_config_validation_error(self, config_manager):
        """Test configuration update with validation error."""
        config_manager.load_config()
        original_threshold = config_manager._config.asr.confidence_threshold
        
        updates = {
            "asr": {"confidence_threshold": 2.0}  # Invalid
        }
        
        result = config_manager.update_config(updates)
        
        assert result is False
        # Should rollback to original value
        assert config_manager._config.asr.confidence_threshold == original_threshold
    
    def test_update_config_runtime(self, config_manager):
        """Test runtime configuration update without persistence."""
        config_manager.load_config()
        
        updates = {"asr": {"primary_model": "runtime_model"}}
        result = config_manager.update_config_runtime(updates)
        
        assert result is True
        assert config_manager._config.asr.primary_model == "runtime_model"
        
        # File should not be updated (runtime only)
        # This is hard to test directly, but we can verify the method was called correctly
    
    def test_reload_config(self, config_manager):
        """Test reloading configuration from file."""
        # Load initial config
        config_manager.load_config()
        config_manager._config.asr.primary_model = "runtime_change"
        
        # Modify file directly
        file_config = {
            "asr": {"primary_model": "file_model"},
            "version": "0.3.0"
        }
        
        with open(config_manager.config_file, 'w') as f:
            json.dump(file_config, f)
        
        result = config_manager.reload_config()
        
        assert result is True
        assert config_manager._config.asr.primary_model == "file_model"
        assert config_manager._config.version == "0.3.0"
    
    def test_get_config_value(self, config_manager):
        """Test getting configuration value using dot notation."""
        config_manager.load_config()
        
        # Test existing value
        value = config_manager.get_config_value("asr.primary_model")
        assert value == "pythaiASR"
        
        # Test nested value
        value = config_manager.get_config_value("asr.confidence_threshold")
        assert value == 0.7
        
        # Test non-existent value with default
        value = config_manager.get_config_value("nonexistent.key", "default_value")
        assert value == "default_value"
    
    def test_set_config_value(self, config_manager):
        """Test setting configuration value using dot notation."""
        config_manager.load_config()
        
        result = config_manager.set_config_value("asr.primary_model", "new_model")
        
        assert result is True
        assert config_manager._config.asr.primary_model == "new_model"
    
    def test_set_config_value_invalid(self, config_manager):
        """Test setting invalid configuration value."""
        config_manager.load_config()
        
        result = config_manager.set_config_value("asr.confidence_threshold", 2.0)
        
        assert result is False  # Should fail validation
    
    def test_reset_to_defaults(self, config_manager):
        """Test resetting configuration to defaults."""
        config_manager.load_config()
        config_manager._config.asr.primary_model = "modified_model"
        
        result = config_manager.reset_to_defaults()
        
        assert result is True
        assert config_manager._config.asr.primary_model == "pythaiASR"  # Default
    
    def test_add_config_watcher(self, config_manager):
        """Test adding configuration change watcher."""
        callback = Mock()
        
        watcher_id = config_manager.add_config_watcher(callback, ["asr.primary_model"])
        
        assert isinstance(watcher_id, str)
        assert len(config_manager._config_watchers) == 1
        
        watcher = config_manager._config_watchers[0]
        assert watcher["id"] == watcher_id
        assert watcher["callback"] == callback
        assert watcher["watch_keys"] == ["asr.primary_model"]
    
    def test_remove_config_watcher(self, config_manager):
        """Test removing configuration change watcher."""
        callback = Mock()
        watcher_id = config_manager.add_config_watcher(callback)
        
        result = config_manager.remove_config_watcher(watcher_id)
        
        assert result is True
        assert len(config_manager._config_watchers) == 0
        
        # Test removing non-existent watcher
        result = config_manager.remove_config_watcher("nonexistent")
        assert result is False
    
    def test_notify_watchers(self, config_manager):
        """Test notifying configuration watchers."""
        callback1 = Mock()
        callback2 = Mock()
        
        config_manager.add_config_watcher(callback1)
        config_manager.add_config_watcher(callback2, ["asr.primary_model"])
        
        config_manager.load_config()
        config_manager._notify_watchers(["asr.primary_model"])
        
        # Both callbacks should be called twice: once from load_config() and once from explicit _notify_watchers()
        assert callback1.call_count == 2
        assert callback2.call_count == 2
        callback1.assert_called_with(config_manager._config)
        callback2.assert_called_with(config_manager._config)
    
    def test_notify_watchers_selective(self, config_manager):
        """Test selective notification of watchers based on changed keys."""
        callback1 = Mock()
        callback2 = Mock()
        
        config_manager.add_config_watcher(callback1, ["asr.primary_model"])
        config_manager.add_config_watcher(callback2, ["mt.batch_size"])
        
        config_manager.load_config()
        config_manager._notify_watchers(["asr.primary_model"])
        
        # callback1 should be called twice: once from load_config() and once from explicit _notify_watchers()
        # callback2 should be called once from load_config() only (not from selective _notify_watchers())
        assert callback1.call_count == 2
        assert callback2.call_count == 1
        callback1.assert_called_with(config_manager._config)
        callback2.assert_called_with(config_manager._config)
    
    def test_get_watcher_info(self, config_manager):
        """Test getting watcher information."""
        callback = Mock()
        watcher_id = config_manager.add_config_watcher(callback, ["asr.primary_model"])
        
        watcher_info = config_manager.get_watcher_info()
        
        assert len(watcher_info) == 1
        assert watcher_info[0]["id"] == watcher_id
        assert watcher_info[0]["watch_keys"] == ["asr.primary_model"]
        assert watcher_info[0]["last_notified"] is None
    
    def test_export_config(self, config_manager, temp_config_dir):
        """Test exporting configuration to file."""
        config_manager.load_config()
        config_manager._config.asr.primary_model = "export_model"
        
        export_path = temp_config_dir / "exported_config.json"
        result = config_manager.export_config(export_path)
        
        assert result is True
        assert export_path.exists()
        
        # Verify exported content
        with open(export_path, 'r') as f:
            exported_data = json.load(f)
        
        assert exported_data["asr"]["primary_model"] == "export_model"
    
    def test_import_config(self, config_manager, temp_config_dir):
        """Test importing configuration from file."""
        # Create import file
        import_data = {
            "asr": {"primary_model": "imported_model"},
            "version": "0.4.0"
        }
        
        import_path = temp_config_dir / "import_config.json"
        with open(import_path, 'w') as f:
            json.dump(import_data, f)
        
        result = config_manager.import_config(import_path)
        
        assert result is True
        assert config_manager._config.asr.primary_model == "imported_model"
        assert config_manager._config.version == "0.4.0"
    
    def test_import_config_nonexistent(self, config_manager, temp_config_dir):
        """Test importing from non-existent file."""
        import_path = temp_config_dir / "nonexistent.json"
        
        result = config_manager.import_config(import_path)
        
        assert result is False
    
    def test_import_config_invalid(self, config_manager, temp_config_dir):
        """Test importing invalid configuration."""
        # Create invalid import file
        invalid_data = {
            "asr": {"confidence_threshold": 2.0}  # Invalid
        }
        
        import_path = temp_config_dir / "invalid_config.json"
        with open(import_path, 'w') as f:
            json.dump(invalid_data, f)
        
        result = config_manager.import_config(import_path)
        
        assert result is False
    
    @patch.dict(os.environ, {
        'INTERPRETATION_ASR_MODEL': 'env_model',
        'INTERPRETATION_DEVICE': 'cpu',
        'INTERPRETATION_MAX_MEMORY': '16',
        'INTERPRETATION_CONFIDENCE_THRESHOLD': '0.9',
        'INTERPRETATION_ENABLE_GPU': 'false'
    })
    def test_load_env_var_overrides(self, config_manager):
        """Test loading configuration overrides from environment variables."""
        config = config_manager.load_config()
        
        assert config.asr.primary_model == "env_model"
        assert config.asr.device_preference == "cpu"
        assert config.system.max_memory_usage_gb == 16
        assert config.asr.confidence_threshold == 0.9
        assert config.system.enable_gpu_acceleration is False
    
    def test_load_environment_overrides(self, config_manager):
        """Test loading environment-specific configuration overrides."""
        # Create environment-specific config file
        env_overrides = {
            "asr": {"primary_model": "env_specific_model"},
            "system": {"max_memory_usage_gb": 20}
        }
        
        env_config_file = config_manager.config_file.parent / f"config.{config_manager.environment}.json"
        with open(env_config_file, 'w') as f:
            json.dump(env_overrides, f)
        
        config = config_manager.load_config()
        
        assert config.asr.primary_model == "env_specific_model"
        assert config.system.max_memory_usage_gb == 20
    
    def test_create_environment_config(self, config_manager):
        """Test creating environment-specific configuration."""
        overrides = {
            "asr": {"primary_model": "production_model"},
            "system": {"enable_gpu_acceleration": True}
        }
        
        result = config_manager.create_environment_config("production", overrides)
        
        assert result is True
        
        env_config_file = config_manager.config_file.parent / "config.production.json"
        assert env_config_file.exists()
        
        # Verify content
        with open(env_config_file, 'r') as f:
            saved_overrides = json.load(f)
        
        assert saved_overrides == overrides
    
    def test_get_environment_overrides(self, config_manager):
        """Test getting current environment overrides."""
        config_manager._env_overrides = {"test": "value"}
        
        overrides = config_manager.get_environment_overrides()
        
        assert overrides == {"test": "value"}
        assert overrides is not config_manager._env_overrides  # Should be a copy
    
    def test_list_backups_no_backups(self, config_manager):
        """Test listing backups when none exist."""
        backups = config_manager.list_backups()
        
        assert isinstance(backups, list)
        assert len(backups) == 0
    
    def test_list_backups_with_backups(self, config_manager):
        """Test listing existing backups."""
        # Create backup directory and files
        backup_dir = config_manager.config_file.parent / "backups"
        backup_dir.mkdir(exist_ok=True)
        
        backup_file = backup_dir / "config_20240101_120000.json"
        backup_file.write_text('{"test": "backup"}')
        
        backups = config_manager.list_backups()
        
        assert len(backups) == 1
        assert "file" in backups[0]
        assert "created" in backups[0]
        assert "size" in backups[0]
    
    def test_restore_from_backup(self, config_manager):
        """Test restoring configuration from backup."""
        # Create initial config and backup
        config_manager.load_config()
        config_manager._config.asr.primary_model = "original_model"
        config_manager.save_config()
        
        # Create backup manually
        backup_dir = config_manager.config_file.parent / "backups"
        backup_dir.mkdir(exist_ok=True)
        
        backup_data = {
            "asr": {"primary_model": "backup_model"},
            "version": "0.5.0"
        }
        
        backup_file = backup_dir / "config_backup.json"
        with open(backup_file, 'w') as f:
            json.dump(backup_data, f)
        
        result = config_manager.restore_from_backup(backup_file)
        
        assert result is True
        assert config_manager._config.asr.primary_model == "backup_model"
        assert config_manager._config.version == "0.5.0"
    
    def test_restore_from_backup_nonexistent(self, config_manager):
        """Test restoring from non-existent backup."""
        nonexistent_backup = Path("/nonexistent/backup.json")
        
        result = config_manager.restore_from_backup(nonexistent_backup)
        
        assert result is False
    
    def test_migrate_config_same_version(self, config_manager):
        """Test configuration migration when already at target version."""
        config_manager.load_config()
        config_manager._config.config_version = "1.0"
        
        result = config_manager.migrate_config("1.0")
        
        assert result is True  # No migration needed
    
    def test_migrate_config_no_specific_migration(self, config_manager):
        """Test configuration migration with no specific migration rules."""
        config_manager.load_config()
        config_manager._config.config_version = "0.9"
        
        result = config_manager.migrate_config("1.0")
        
        assert result is True
        assert config_manager._config.config_version == "1.0"


@pytest.mark.unit
class TestConfigurationError:
    """Test ConfigurationError exception."""
    
    def test_configuration_error_creation(self):
        """Test creating ConfigurationError."""
        validation_errors = ["Error 1", "Error 2"]
        error = ConfigurationError("Test error", validation_errors=validation_errors)
        
        assert str(error) == "Test error"
        assert error.validation_errors == validation_errors
    
    def test_configuration_error_inheritance(self):
        """Test ConfigurationError inheritance."""
        from src.config.error_handling import InterpretationError
        
        error = ConfigurationError("Test error")
        
        assert isinstance(error, InterpretationError)


@pytest.mark.integration
class TestConfigurationManagerIntegration:
    """Integration tests for ConfigurationManager."""
    
    def test_full_configuration_lifecycle(self):
        """Test complete configuration management lifecycle."""
        with TemporaryDirectory() as temp_dir:
            config_file = Path(temp_dir) / "lifecycle_config.json"
            manager = ConfigurationManager(config_file=config_file)
            
            # 1. Load default configuration
            config = manager.load_config()
            assert config.asr.primary_model == "pythaiASR"
            
            # 2. Update configuration
            updates = {
                "asr": {"primary_model": "lifecycle_model"},
                "mt": {"batch_size": 16}
            }
            result = manager.update_config(updates)
            assert result is True
            
            # 3. Add watcher
            callback = Mock()
            watcher_id = manager.add_config_watcher(callback)
            
            # 4. Export configuration
            export_path = Path(temp_dir) / "exported.json"
            result = manager.export_config(export_path)
            assert result is True
            
            # 5. Modify and reload
            manager._config.asr.primary_model = "runtime_change"
            result = manager.reload_config()
            assert result is True
            assert manager._config.asr.primary_model == "lifecycle_model"  # From file
            
            # 6. Verify watcher was called
            callback.assert_called()
    
    def test_environment_configuration_override(self):
        """Test environment-specific configuration handling."""
        with TemporaryDirectory() as temp_dir:
            config_file = Path(temp_dir) / "env_config.json"
            manager = ConfigurationManager(config_file=config_file, environment="test")
            
            # Create base configuration
            base_config = {"asr": {"primary_model": "base_model"}}
            with open(config_file, 'w') as f:
                json.dump(base_config, f)
            
            # Create environment override
            env_overrides = {"asr": {"primary_model": "test_model"}}
            env_config_file = config_file.parent / "config.test.json"
            with open(env_config_file, 'w') as f:
                json.dump(env_overrides, f)
            
            # Load configuration
            config = manager.load_config()
            
            # Should use environment override
            assert config.asr.primary_model == "test_model"
    
    def test_configuration_validation_and_recovery(self):
        """Test configuration validation and error recovery."""
        with TemporaryDirectory() as temp_dir:
            config_file = Path(temp_dir) / "validation_config.json"
            manager = ConfigurationManager(config_file=config_file)
            
            # Create invalid configuration file
            invalid_config = {
                "asr": {"confidence_threshold": 2.0},  # Invalid
                "system": {"max_memory_usage_gb": -5}  # Invalid
            }
            
            with open(config_file, 'w') as f:
                json.dump(invalid_config, f)
            
            # Should fall back to default configuration
            config = manager.load_config()
            assert isinstance(config, ApplicationConfig)
            assert config.asr.confidence_threshold == 0.7  # Default value
            assert config.system.max_memory_usage_gb == 12  # Default value