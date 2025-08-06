"""Configuration manager for the interpretation system."""

import logging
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
    
    def __init__(self, config_file: Optional[Path] = None):
        """
        Initialize configuration manager.
        
        Args:
            config_file: Path to configuration file (default: ~/.config/interpretation/config.json)
        """
        self.logger = logging.getLogger(__name__)
        
        # Set default config file path
        if config_file is None:
            config_dir = Path.home() / ".config" / "interpretation"
            config_dir.mkdir(parents=True, exist_ok=True)
            config_file = config_dir / "config.json"
        
        self.config_file = config_file
        self._config: Optional[ApplicationConfig] = None
        self._config_watchers: List[callable] = []
    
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
    
    def save_config(self) -> bool:
        """
        Save current configuration to file.
        
        Returns:
            True if saved successfully, False otherwise
        """
        try:
            if self._config is None:
                self.logger.warning("No configuration to save")
                return False
            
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
    
    def update_config(self, updates: Dict[str, Any]) -> bool:
        """
        Update configuration with new values.
        
        Args:
            updates: Dictionary of configuration updates (nested keys supported)
            
        Returns:
            True if updated successfully, False otherwise
        """
        try:
            if self._config is None:
                self.load_config()
            
            # Apply updates
            self._apply_updates(self._config, updates)
            
            # Validate updated configuration
            validation_errors = self._config.validate()
            if validation_errors:
                error_msg = "Configuration update validation failed: " + "; ".join(validation_errors)
                raise ConfigurationError(error_msg, validation_errors=validation_errors)
            
            # Save updated configuration
            return self.save_config()
            
        except Exception as e:
            error_msg = f"Failed to update configuration: {e}"
            self.logger.error(error_msg)
            handle_error(e, "ConfigurationManager.update_config", updates=updates)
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
    
    def add_config_watcher(self, callback: callable) -> None:
        """
        Add a callback to be notified when configuration changes.
        
        Args:
            callback: Function to call when configuration changes
        """
        self._config_watchers.append(callback)
    
    def remove_config_watcher(self, callback: callable) -> None:
        """
        Remove a configuration change callback.
        
        Args:
            callback: Function to remove from watchers
        """
        if callback in self._config_watchers:
            self._config_watchers.remove(callback)
    
    def _notify_watchers(self) -> None:
        """Notify all configuration watchers of changes."""
        for callback in self._config_watchers:
            try:
                callback(self._config)
            except Exception as e:
                self.logger.error(f"Configuration watcher callback failed: {e}")
    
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
            "asr_primary_model": self._config.asr.primary_model,
            "mt_primary_model": self._config.mt.primary_model,
            "device_preference": self._config.asr.device_preference,
            "max_memory_gb": self._config.system.max_memory_usage_gb,
            "supported_language_pairs": self._config.language.supported_pairs,
            "config_file": str(self.config_file)
        }


# Global configuration manager instance
_config_manager: Optional[ConfigurationManager] = None


def get_config_manager(config_file: Optional[Path] = None) -> ConfigurationManager:
    """
    Get the global configuration manager instance.
    
    Args:
        config_file: Path to configuration file (only used on first call)
        
    Returns:
        Configuration manager instance
    """
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigurationManager(config_file)
    return _config_manager


def get_config() -> ApplicationConfig:
    """
    Get the current application configuration.
    
    Returns:
        Application configuration
    """
    return get_config_manager().config