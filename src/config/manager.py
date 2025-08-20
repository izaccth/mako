"""Configuration manager for the interpretation system."""

import logging
import os
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime

from .schemas import ApplicationConfig
from .error_handling import handle_error, InterpretationError


class ConfigurationError(InterpretationError):
    """Error in configuration management."""
    
    def __init__(self, message: str, validation_errors: list = None, **kwargs):
        from .error_handling import ErrorCategory, ErrorSeverity
        super().__init__(message, ErrorCategory.CONFIGURATION, ErrorSeverity.HIGH, 
                         validation_errors=validation_errors, **kwargs)


class ConfigurationManager:
    """Manages application configuration with validation and persistence."""
    
    def __init__(self, config_file: Optional[Path] = None, environment: Optional[str] = None):
        """
        Initialize configuration manager.
        
        Args:
            config_file: Path to configuration file (default: ~/.config/interpretation/config.json)
            environment: Environment name for configuration overrides (e.g., 'development', 'production')
        """
        self.logger = logging.getLogger(__name__)
        
        # Set default config file path
        if config_file is None:
            config_dir = Path.home() / ".config" / "interpretation"
            config_dir.mkdir(parents=True, exist_ok=True)
            config_file = config_dir / "config.json"
        
        self.config_file = config_file
        self.environment = environment or os.getenv('INTERPRETATION_ENV', 'development')
        self._config: Optional[ApplicationConfig] = None
        self._config_watchers: List[callable] = []
        self._env_overrides: Dict[str, Any] = {}
    
    @property
    def config(self) -> ApplicationConfig:
        """Get current configuration, loading if necessary."""
        if self._config is None:
            self.load_config()
        return self._config
    
    def load_config(self) -> ApplicationConfig:
        """
        Load configuration from file or create default.
        
        Returns:
            Loaded configuration
            
        Raises:
            ConfigurationError: If configuration is invalid
        """
        try:
            if self.config_file.exists():
                self.logger.info(f"Loading configuration from {self.config_file}")
                self._config = ApplicationConfig.load_from_file(self.config_file)
            else:
                self.logger.info("Creating default configuration")
                self._config = ApplicationConfig()
                self.save_config()  # Save default config
            
            # Load environment-specific overrides
            self._load_environment_overrides()
            
            # Apply environment overrides
            if self._env_overrides:
                self.logger.info(f"Applying environment overrides for '{self.environment}'")
                self._apply_updates(self._config, self._env_overrides)
            
            # Load environment variables overrides
            self._load_env_var_overrides()
            
            # Validate configuration
            validation_errors = self._config.validate()
            if validation_errors:
                error_msg = "Configuration validation failed: " + "; ".join(validation_errors)
                raise ConfigurationError(error_msg, validation_errors=validation_errors)
            
            # Update last_updated timestamp
            self._config.last_updated = datetime.now().isoformat()
            
            self.logger.info("Configuration loaded successfully")
            return self._config
            
        except Exception as e:
            error_msg = f"Failed to load configuration: {e}"
            self.logger.error(error_msg)
            handle_error(e, "ConfigurationManager.load_config")
            
            # Fall back to default configuration
            self._config = ApplicationConfig()
            return self._config
    
    def save_config(self, create_backup: bool = True) -> bool:
        """
        Save current configuration to file.
        
        Args:
            create_backup: Whether to create a backup before saving
        
        Returns:
            True if saved successfully, False otherwise
        """
        try:
            if self._config is None:
                self.logger.warning("No configuration to save")
                return False
            
            # Create backup if requested and file exists
            if create_backup and self.config_file.exists():
                self._create_backup()
            
            # Update timestamp
            self._config.last_updated = datetime.now().isoformat()
            
            # Validate before saving
            validation_errors = self._config.validate()
            if validation_errors:
                error_msg = "Cannot save invalid configuration: " + "; ".join(validation_errors)
                raise ConfigurationError(error_msg, validation_errors=validation_errors)
            
            # Save to file
            self._config.save_to_file(self.config_file)
            self.logger.info(f"Configuration saved to {self.config_file}")
            
            # Notify watchers
            self._notify_watchers()
            
            return True
            
        except Exception as e:
            error_msg = f"Failed to save configuration: {e}"
            self.logger.error(error_msg)
            handle_error(e, "ConfigurationManager.save_config")
            return False
    
    def update_config(self, updates: Dict[str, Any], persist: bool = True, notify: bool = True) -> bool:
        """
        Update configuration with new values.
        
        Args:
            updates: Dictionary of configuration updates (nested keys supported)
            persist: Whether to save changes to disk
            notify: Whether to notify watchers of changes
            
        Returns:
            True if updated successfully, False otherwise
        """
        try:
            if self._config is None:
                self.load_config()
            
            # Store original config for rollback
            original_config_dict = self._config.to_dict()
            
            # Apply updates
            self._apply_updates(self._config, updates)
            
            # Validate updated configuration
            validation_errors = self._config.validate()
            if validation_errors:
                # Rollback to original configuration
                self._config = ApplicationConfig.from_dict(original_config_dict)
                error_msg = "Configuration update validation failed: " + "; ".join(validation_errors)
                raise ConfigurationError(error_msg, validation_errors=validation_errors)
            
            # Save updated configuration if requested
            if persist and not self.save_config():
                # Rollback to original configuration
                self._config = ApplicationConfig.from_dict(original_config_dict)
                return False
            
            # Notify watchers if requested
            if notify:
                self._notify_watchers()
            
            self.logger.info(f"Configuration updated successfully: {list(updates.keys())}")
            return True
            
        except Exception as e:
            error_msg = f"Failed to update configuration: {e}"
            self.logger.error(error_msg)
            handle_error(e, "ConfigurationManager.update_config", updates=updates)
            return False
    
    def update_config_runtime(self, updates: Dict[str, Any]) -> bool:
        """
        Update configuration at runtime without persisting to disk.
        
        Args:
            updates: Dictionary of configuration updates
            
        Returns:
            True if updated successfully, False otherwise
        """
        return self.update_config(updates, persist=False, notify=True)
    
    def reload_config(self) -> bool:
        """
        Reload configuration from file, discarding any runtime changes.
        
        Returns:
            True if reloaded successfully, False otherwise
        """
        try:
            self.logger.info("Reloading configuration from file")
            self._config = None  # Force reload
            self.load_config()
            self._notify_watchers()
            return True
            
        except Exception as e:
            error_msg = f"Failed to reload configuration: {e}"
            self.logger.error(error_msg)
            handle_error(e, "ConfigurationManager.reload_config")
            return False
    
    def _apply_updates(self, config_obj: Any, updates: Dict[str, Any]) -> None:
        """Recursively apply configuration updates."""
        for key, value in updates.items():
            if hasattr(config_obj, key):
                current_value = getattr(config_obj, key)
                
                if isinstance(value, dict) and hasattr(current_value, '__dataclass_fields__'):
                    # Recursively update nested dataclass
                    self._apply_updates(current_value, value)
                else:
                    # Direct value assignment
                    setattr(config_obj, key, value)
            else:
                self.logger.warning(f"Unknown configuration key: {key}")
    
    def get_config_value(self, key_path: str, default: Any = None) -> Any:
        """
        Get configuration value using dot notation.
        
        Args:
            key_path: Dot-separated path to configuration value (e.g., 'asr.confidence_threshold')
            default: Default value if key not found
            
        Returns:
            Configuration value or default
        """
        try:
            if self._config is None:
                self.load_config()
            
            obj = self._config
            for key in key_path.split('.'):
                obj = getattr(obj, key)
            
            return obj
            
        except (AttributeError, KeyError):
            self.logger.warning(f"Configuration key not found: {key_path}")
            return default
    
    def set_config_value(self, key_path: str, value: Any) -> bool:
        """
        Set configuration value using dot notation.
        
        Args:
            key_path: Dot-separated path to configuration value
            value: New value to set
            
        Returns:
            True if set successfully, False otherwise
        """
        try:
            keys = key_path.split('.')
            updates = {}
            
            # Build nested update dictionary
            current = updates
            for key in keys[:-1]:
                current[key] = {}
                current = current[key]
            current[keys[-1]] = value
            
            return self.update_config(updates)
            
        except Exception as e:
            error_msg = f"Failed to set configuration value {key_path}: {e}"
            self.logger.error(error_msg)
            handle_error(e, "ConfigurationManager.set_config_value", 
                        key_path=key_path, value=value)
            return False
    
    def reset_to_defaults(self) -> bool:
        """
        Reset configuration to default values.
        
        Returns:
            True if reset successfully, False otherwise
        """
        try:
            self.logger.info("Resetting configuration to defaults")
            self._config = ApplicationConfig()
            return self.save_config()
            
        except Exception as e:
            error_msg = f"Failed to reset configuration: {e}"
            self.logger.error(error_msg)
            handle_error(e, "ConfigurationManager.reset_to_defaults")
            return False
    
    def add_config_watcher(self, callback: callable, watch_keys: Optional[List[str]] = None) -> str:
        """
        Add a callback to be notified when configuration changes.
        
        Args:
            callback: Function to call when configuration changes
            watch_keys: Specific configuration keys to watch (e.g., ['asr.primary_model'])
            
        Returns:
            Watcher ID for later removal
        """
        import uuid
        watcher_id = str(uuid.uuid4())
        watcher_info = {
            'id': watcher_id,
            'callback': callback,
            'watch_keys': watch_keys or [],
            'last_notified': None
        }
        self._config_watchers.append(watcher_info)
        return watcher_id
    
    def remove_config_watcher(self, watcher_id: str) -> bool:
        """
        Remove a configuration change callback by ID.
        
        Args:
            watcher_id: ID returned by add_config_watcher
            
        Returns:
            True if watcher was removed, False if not found
        """
        for i, watcher in enumerate(self._config_watchers):
            if isinstance(watcher, dict) and watcher.get('id') == watcher_id:
                self._config_watchers.pop(i)
                return True
        return False
    
    def _notify_watchers(self, changed_keys: Optional[List[str]] = None) -> None:
        """
        Notify all configuration watchers of changes.
        
        Args:
            changed_keys: List of configuration keys that changed
        """
        current_time = datetime.now()
        
        for watcher in self._config_watchers:
            try:
                # Handle legacy callback format
                if callable(watcher):
                    watcher(self._config)
                    continue
                
                # Handle new watcher format
                if not isinstance(watcher, dict):
                    continue
                
                callback = watcher.get('callback')
                watch_keys = watcher.get('watch_keys', [])
                
                if not callable(callback):
                    continue
                
                # Check if this watcher should be notified
                should_notify = True
                if watch_keys and changed_keys:
                    # Only notify if watched keys changed
                    should_notify = any(
                        any(changed_key.startswith(watch_key) for watch_key in watch_keys)
                        for changed_key in changed_keys
                    )
                
                if should_notify:
                    callback(self._config)
                    watcher['last_notified'] = current_time.isoformat()
                    
            except Exception as e:
                self.logger.error(f"Configuration watcher callback failed: {e}")
    
    def get_watcher_info(self) -> List[Dict[str, Any]]:
        """
        Get information about registered configuration watchers.
        
        Returns:
            List of watcher information dictionaries
        """
        watchers = []
        for watcher in self._config_watchers:
            if isinstance(watcher, dict):
                watchers.append({
                    'id': watcher.get('id'),
                    'watch_keys': watcher.get('watch_keys', []),
                    'last_notified': watcher.get('last_notified')
                })
            else:
                watchers.append({
                    'id': 'legacy',
                    'watch_keys': [],
                    'last_notified': None
                })
        return watchers
    
    def export_config(self, export_path: Path) -> bool:
        """
        Export current configuration to a file.
        
        Args:
            export_path: Path to export configuration
            
        Returns:
            True if exported successfully, False otherwise
        """
        try:
            if self._config is None:
                self.load_config()
            
            self._config.save_to_file(export_path)
            self.logger.info(f"Configuration exported to {export_path}")
            return True
            
        except Exception as e:
            error_msg = f"Failed to export configuration: {e}"
            self.logger.error(error_msg)
            handle_error(e, "ConfigurationManager.export_config", export_path=str(export_path))
            return False
    
    def import_config(self, import_path: Path) -> bool:
        """
        Import configuration from a file.
        
        Args:
            import_path: Path to import configuration from
            
        Returns:
            True if imported successfully, False otherwise
        """
        try:
            if not import_path.exists():
                raise FileNotFoundError(f"Configuration file not found: {import_path}")
            
            imported_config = ApplicationConfig.load_from_file(import_path)
            
            # Validate imported configuration
            validation_errors = imported_config.validate()
            if validation_errors:
                error_msg = "Imported configuration validation failed: " + "; ".join(validation_errors)
                raise ConfigurationError(error_msg, validation_errors=validation_errors)
            
            self._config = imported_config
            self.logger.info(f"Configuration imported from {import_path}")
            
            return self.save_config()
            
        except Exception as e:
            error_msg = f"Failed to import configuration: {e}"
            self.logger.error(error_msg)
            handle_error(e, "ConfigurationManager.import_config", import_path=str(import_path))
            return False
    
    def _load_environment_overrides(self) -> None:
        """Load environment-specific configuration overrides."""
        env_config_file = self.config_file.parent / f"config.{self.environment}.json"
        
        if env_config_file.exists():
            try:
                with open(env_config_file, 'r', encoding='utf-8') as f:
                    import json
                    self._env_overrides = json.load(f)
                self.logger.info(f"Loaded environment overrides from {env_config_file}")
            except Exception as e:
                self.logger.warning(f"Failed to load environment overrides: {e}")
                self._env_overrides = {}
        else:
            self._env_overrides = {}
    
    def _load_env_var_overrides(self) -> None:
        """Load configuration overrides from environment variables."""
        env_var_mapping = {
            'INTERPRETATION_ASR_MODEL': 'asr.primary_model',
            'INTERPRETATION_MT_MODEL': 'mt.primary_model',
            'INTERPRETATION_DEVICE': 'asr.device_preference',
            'INTERPRETATION_MAX_MEMORY': 'system.max_memory_usage_gb',
            'INTERPRETATION_LOG_LEVEL': 'logging.log_level',
            'INTERPRETATION_ENABLE_GPU': 'system.enable_gpu_acceleration',
            'INTERPRETATION_SAMPLE_RATE': 'audio.sample_rate',
            'INTERPRETATION_CONFIDENCE_THRESHOLD': 'asr.confidence_threshold',
        }
        
        for env_var, config_path in env_var_mapping.items():
            env_value = os.getenv(env_var)
            if env_value is not None:
                try:
                    # Try to convert to appropriate type
                    if config_path.endswith('_gb') or config_path.endswith('sample_rate'):
                        env_value = int(env_value)
                    elif config_path.endswith('threshold'):
                        env_value = float(env_value)
                    elif config_path.endswith('enable_gpu_acceleration'):
                        env_value = env_value.lower() in ('true', '1', 'yes', 'on')
                    
                    # Apply the override
                    keys = config_path.split('.')
                    updates = {}
                    current = updates
                    for key in keys[:-1]:
                        current[key] = {}
                        current = current[key]
                    current[keys[-1]] = env_value
                    
                    self._apply_updates(self._config, updates)
                    self.logger.info(f"Applied environment variable override: {env_var}={env_value}")
                    
                except (ValueError, TypeError) as e:
                    self.logger.warning(f"Invalid environment variable value {env_var}={env_value}: {e}")
    
    def create_environment_config(self, environment: str, overrides: Dict[str, Any]) -> bool:
        """
        Create environment-specific configuration file.
        
        Args:
            environment: Environment name
            overrides: Configuration overrides for this environment
            
        Returns:
            True if created successfully, False otherwise
        """
        try:
            env_config_file = self.config_file.parent / f"config.{environment}.json"
            
            with open(env_config_file, 'w', encoding='utf-8') as f:
                import json
                json.dump(overrides, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"Created environment configuration: {env_config_file}")
            return True
            
        except Exception as e:
            error_msg = f"Failed to create environment configuration: {e}"
            self.logger.error(error_msg)
            handle_error(e, "ConfigurationManager.create_environment_config", 
                        environment=environment, overrides=overrides)
            return False
    
    def get_environment_overrides(self) -> Dict[str, Any]:
        """
        Get current environment overrides.
        
        Returns:
            Dictionary of environment-specific overrides
        """
        return self._env_overrides.copy()
    
    def _create_backup(self) -> bool:
        """
        Create a backup of the current configuration file.
        
        Returns:
            True if backup created successfully, False otherwise
        """
        try:
            if not self.config_file.exists():
                return True  # Nothing to backup
            
            # Create backup directory
            backup_dir = self.config_file.parent / "backups"
            backup_dir.mkdir(exist_ok=True)
            
            # Generate backup filename with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_file = backup_dir / f"{self.config_file.stem}_{timestamp}{self.config_file.suffix}"
            
            # Copy current config to backup
            import shutil
            shutil.copy2(self.config_file, backup_file)
            
            self.logger.info(f"Configuration backup created: {backup_file}")
            
            # Clean up old backups (keep last 10)
            self._cleanup_old_backups(backup_dir)
            
            return True
            
        except Exception as e:
            self.logger.warning(f"Failed to create configuration backup: {e}")
            return False
    
    def _cleanup_old_backups(self, backup_dir: Path, max_backups: int = 10) -> None:
        """
        Clean up old backup files, keeping only the most recent ones.
        
        Args:
            backup_dir: Directory containing backup files
            max_backups: Maximum number of backups to keep
        """
        try:
            backup_files = list(backup_dir.glob(f"{self.config_file.stem}_*{self.config_file.suffix}"))
            backup_files.sort(key=lambda f: f.stat().st_mtime, reverse=True)
            
            # Remove old backups
            for old_backup in backup_files[max_backups:]:
                old_backup.unlink()
                self.logger.debug(f"Removed old backup: {old_backup}")
                
        except Exception as e:
            self.logger.warning(f"Failed to cleanup old backups: {e}")
    
    def restore_from_backup(self, backup_file: Optional[Path] = None) -> bool:
        """
        Restore configuration from a backup file.
        
        Args:
            backup_file: Specific backup file to restore from. If None, uses most recent backup.
            
        Returns:
            True if restored successfully, False otherwise
        """
        try:
            backup_dir = self.config_file.parent / "backups"
            
            if backup_file is None:
                # Find most recent backup
                backup_files = list(backup_dir.glob(f"{self.config_file.stem}_*{self.config_file.suffix}"))
                if not backup_files:
                    self.logger.error("No backup files found")
                    return False
                
                backup_file = max(backup_files, key=lambda f: f.stat().st_mtime)
            
            if not backup_file.exists():
                self.logger.error(f"Backup file not found: {backup_file}")
                return False
            
            # Load configuration from backup
            restored_config = ApplicationConfig.load_from_file(backup_file)
            
            # Validate restored configuration
            validation_errors = restored_config.validate()
            if validation_errors:
                error_msg = "Restored configuration validation failed: " + "; ".join(validation_errors)
                raise ConfigurationError(error_msg, validation_errors=validation_errors)
            
            # Apply restored configuration
            self._config = restored_config
            self.logger.info(f"Configuration restored from backup: {backup_file}")
            
            # Save restored configuration
            return self.save_config(create_backup=False)
            
        except Exception as e:
            error_msg = f"Failed to restore configuration from backup: {e}"
            self.logger.error(error_msg)
            handle_error(e, "ConfigurationManager.restore_from_backup", backup_file=str(backup_file))
            return False
    
    def list_backups(self) -> List[Dict[str, Any]]:
        """
        List available configuration backups.
        
        Returns:
            List of backup information dictionaries
        """
        try:
            backup_dir = self.config_file.parent / "backups"
            if not backup_dir.exists():
                return []
            
            backup_files = list(backup_dir.glob(f"{self.config_file.stem}_*{self.config_file.suffix}"))
            backup_files.sort(key=lambda f: f.stat().st_mtime, reverse=True)
            
            backups = []
            for backup_file in backup_files:
                stat = backup_file.stat()
                backups.append({
                    "file": str(backup_file),
                    "created": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                    "size": stat.st_size
                })
            
            return backups
            
        except Exception as e:
            self.logger.error(f"Failed to list backups: {e}")
            return []
    
    def migrate_config(self, target_version: str = None) -> bool:
        """
        Migrate configuration to a newer version format.
        
        Args:
            target_version: Target configuration version (defaults to current)
            
        Returns:
            True if migration successful, False otherwise
        """
        try:
            if self._config is None:
                self.load_config()
            
            current_version = self._config.config_version
            target_version = target_version or "1.0"  # Current version
            
            if current_version == target_version:
                self.logger.info("Configuration is already at target version")
                return True
            
            self.logger.info(f"Migrating configuration from {current_version} to {target_version}")
            
            # Create backup before migration
            self._create_backup()
            
            # Apply version-specific migrations
            if self._apply_migration(current_version, target_version):
                self._config.config_version = target_version
                self._config.last_updated = datetime.now().isoformat()
                
                # Save migrated configuration
                if self.save_config(create_backup=False):
                    self.logger.info(f"Configuration successfully migrated to version {target_version}")
                    return True
            
            return False
            
        except Exception as e:
            error_msg = f"Failed to migrate configuration: {e}"
            self.logger.error(error_msg)
            handle_error(e, "ConfigurationManager.migrate_config", 
                        current_version=current_version, target_version=target_version)
            return False
    
    def _apply_migration(self, from_version: str, to_version: str) -> bool:
        """
        Apply version-specific configuration migrations.
        
        Args:
            from_version: Source configuration version
            to_version: Target configuration version
            
        Returns:
            True if migration applied successfully, False otherwise
        """
        try:
            # Define migration rules
            migrations = {
                ("0.1", "1.0"): self._migrate_0_1_to_1_0,
                # Add more migrations as needed
            }
            
            migration_key = (from_version, to_version)
            if migration_key in migrations:
                return migrations[migration_key]()
            else:
                # No specific migration needed, just update version
                self.logger.info(f"No specific migration needed from {from_version} to {to_version}")
                return True
                
        except Exception as e:
            self.logger.error(f"Migration failed: {e}")
            return False
    
    def _migrate_0_1_to_1_0(self) -> bool:
        """
        Migrate configuration from version 0.1 to 1.0.
        
        Returns:
            True if migration successful, False otherwise
        """
        try:
            # Example migration: Add new fields with defaults
            if not hasattr(self._config.system, 'garbage_collection_interval'):
                self._config.system.garbage_collection_interval = 300
            
            if not hasattr(self._config.audio, 'echo_cancellation'):
                self._config.audio.echo_cancellation = False
            
            # Example: Rename old fields
            # if hasattr(self._config.asr, 'old_field_name'):
            #     self._config.asr.new_field_name = self._config.asr.old_field_name
            #     delattr(self._config.asr, 'old_field_name')
            
            self.logger.info("Applied migration from 0.1 to 1.0")
            return True
            
        except Exception as e:
            self.logger.error(f"Migration 0.1 to 1.0 failed: {e}")
            return False
    
    def get_config_summary(self) -> Dict[str, Any]:
        """
        Get a summary of current configuration.
        
        Returns:
            Dictionary with configuration summary
        """
        if self._config is None:
            self.load_config()
        
        return {
            "version": self._config.version,
            "config_version": self._config.config_version,
            "last_updated": self._config.last_updated,
            "environment": self.environment,
            "asr_primary_model": self._config.asr.primary_model,
            "mt_primary_model": self._config.mt.primary_model,
            "device_preference": self._config.asr.device_preference,
            "max_memory_gb": self._config.system.max_memory_usage_gb,
            "supported_language_pairs": self._config.language.supported_pairs,
            "config_file": str(self.config_file),
            "has_env_overrides": bool(self._env_overrides)
        }


# Global configuration manager instance
_config_manager: Optional[ConfigurationManager] = None


def get_config_manager(config_file: Optional[Path] = None, environment: Optional[str] = None) -> ConfigurationManager:
    """
    Get the global configuration manager instance.
    
    Args:
        config_file: Path to configuration file (only used on first call)
        environment: Environment name (only used on first call)
        
    Returns:
        Configuration manager instance
    """
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigurationManager(config_file, environment)
    return _config_manager


def get_config() -> ApplicationConfig:
    """
    Get the current application configuration.
    
    Returns:
        Application configuration
    """
    return get_config_manager().config


def reset_config_manager() -> None:
    """
    Reset the global configuration manager instance.
    
    This is primarily used for testing to ensure clean state between tests.
    """
    global _config_manager
    _config_manager = None