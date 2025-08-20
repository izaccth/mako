"""
Unit tests for GUI configuration schema updates.

Tests the GuiConfig dataclass and its integration with ApplicationConfig,
including validation, migration, and platform compatibility options.
"""

import pytest
import tempfile
import json
import yaml
from pathlib import Path
from dataclasses import asdict

from src.config.schemas import GuiConfig, ApplicationConfig


class TestGuiConfig:
    """Test cases for GuiConfig dataclass."""
    
    def test_default_gui_config(self):
        """Test default GuiConfig initialization."""
        config = GuiConfig()
        
        # Basic GUI settings
        assert config.theme == "light"
        assert config.font_size == 12
        assert config.window_width == 800
        assert config.window_height == 600
        assert config.always_on_top is False
        assert config.minimize_to_tray is True
        assert config.show_confidence_scores is True
        assert config.show_processing_time is False
        assert config.auto_scroll_history is True
        assert config.max_history_items == 100
        
        # Platform compatibility options
        assert config.enable_fallback is True
        assert config.preferred_platform is None
        assert config.headless_mode is False
        assert config.diagnostic_mode is False
        assert config.platform_detection_timeout == 5.0
        assert config.initialization_retries == 3
        assert config.force_plugin is None
        assert config.enable_platform_logging is True
        assert config.platform_log_level == "INFO"
    
    def test_gui_config_validation_success(self):
        """Test successful GuiConfig validation."""
        # Should not raise any exceptions
        config = GuiConfig(
            theme="dark",
            font_size=14,
            window_width=1024,
            window_height=768,
            platform_detection_timeout=10.0,
            initialization_retries=5,
            preferred_platform="xcb",
            force_plugin="wayland",
            platform_log_level="DEBUG"
        )
        
        assert config.theme == "dark"
        assert config.font_size == 14
        assert config.preferred_platform == "xcb"
        assert config.force_plugin == "wayland"
        assert config.platform_log_level == "DEBUG"
    
    def test_gui_config_validation_errors(self):
        """Test GuiConfig validation error cases."""
        
        # Test negative platform detection timeout
        with pytest.raises(ValueError, match="platform_detection_timeout must be positive"):
            GuiConfig(platform_detection_timeout=-1.0)
        
        # Test negative initialization retries
        with pytest.raises(ValueError, match="initialization_retries must be non-negative"):
            GuiConfig(initialization_retries=-1)
        
        # Test invalid platform log level
        with pytest.raises(ValueError, match="Invalid platform_log_level"):
            GuiConfig(platform_log_level="INVALID")
        
        # Test negative font size
        with pytest.raises(ValueError, match="font_size must be positive"):
            GuiConfig(font_size=0)
        
        # Test invalid window dimensions
        with pytest.raises(ValueError, match="window dimensions must be positive"):
            GuiConfig(window_width=0)
        
        with pytest.raises(ValueError, match="window dimensions must be positive"):
            GuiConfig(window_height=-100)
        
        # Test invalid max history items
        with pytest.raises(ValueError, match="max_history_items must be positive"):
            GuiConfig(max_history_items=0)
        
        # Test invalid theme
        with pytest.raises(ValueError, match="Invalid theme"):
            GuiConfig(theme="invalid_theme")
        
        # Test invalid force plugin
        with pytest.raises(ValueError, match="Invalid force_plugin"):
            GuiConfig(force_plugin="invalid_plugin")
        
        # Test invalid preferred platform
        with pytest.raises(ValueError, match="Invalid preferred_platform"):
            GuiConfig(preferred_platform="invalid_platform")
    
    def test_gui_config_valid_plugins(self):
        """Test valid plugin and platform values."""
        valid_plugins = ["xcb", "wayland", "offscreen", "minimal"]
        
        for plugin in valid_plugins:
            # Should not raise exceptions
            config1 = GuiConfig(force_plugin=plugin)
            assert config1.force_plugin == plugin
            
            config2 = GuiConfig(preferred_platform=plugin)
            assert config2.preferred_platform == plugin
    
    def test_gui_config_valid_themes(self):
        """Test valid theme values."""
        valid_themes = ["light", "dark", "auto"]
        
        for theme in valid_themes:
            config = GuiConfig(theme=theme)
            assert config.theme == theme
    
    def test_gui_config_valid_log_levels(self):
        """Test valid log level values."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        
        for level in valid_levels:
            config = GuiConfig(platform_log_level=level)
            assert config.platform_log_level == level


class TestApplicationConfigGuiIntegration:
    """Test cases for GuiConfig integration with ApplicationConfig."""
    
    def test_application_config_default_gui(self):
        """Test ApplicationConfig with default GuiConfig."""
        app_config = ApplicationConfig()
        
        assert isinstance(app_config.gui, GuiConfig)
        assert app_config.gui.theme == "light"
        assert app_config.gui.enable_fallback is True
    
    def test_application_config_custom_gui(self):
        """Test ApplicationConfig with custom GuiConfig."""
        gui_config = GuiConfig(
            theme="dark",
            headless_mode=True,
            diagnostic_mode=True,
            preferred_platform="wayland"
        )
        
        app_config = ApplicationConfig(gui=gui_config)
        
        assert app_config.gui.theme == "dark"
        assert app_config.gui.headless_mode is True
        assert app_config.gui.diagnostic_mode is True
        assert app_config.gui.preferred_platform == "wayland"
    
    def test_application_config_validation_with_gui_errors(self):
        """Test ApplicationConfig validation catches GuiConfig errors."""
        # Create config with invalid GUI settings
        app_config = ApplicationConfig()
        app_config.gui.font_size = -1  # Invalid
        app_config.gui.platform_log_level = "INVALID"  # Invalid
        
        errors = app_config.validate()
        
        # Should contain GUI validation errors
        gui_errors = [error for error in errors if "GUI configuration error" in error]
        assert len(gui_errors) >= 2
        assert any("font_size must be positive" in error for error in gui_errors)
        assert any("Invalid platform_log_level" in error for error in gui_errors)
    
    def test_application_config_to_dict_with_gui(self):
        """Test ApplicationConfig to_dict includes GuiConfig."""
        app_config = ApplicationConfig()
        app_config.gui.theme = "dark"
        app_config.gui.headless_mode = True
        
        config_dict = app_config.to_dict()
        
        assert "gui" in config_dict
        assert config_dict["gui"]["theme"] == "dark"
        assert config_dict["gui"]["headless_mode"] is True
        assert config_dict["gui"]["enable_fallback"] is True
    
    def test_application_config_from_dict_with_gui(self):
        """Test ApplicationConfig from_dict creates GuiConfig."""
        config_data = {
            "gui": {
                "theme": "dark",
                "headless_mode": True,
                "preferred_platform": "xcb",
                "platform_detection_timeout": 10.0
            }
        }
        
        app_config = ApplicationConfig.from_dict(config_data)
        
        assert app_config.gui.theme == "dark"
        assert app_config.gui.headless_mode is True
        assert app_config.gui.preferred_platform == "xcb"
        assert app_config.gui.platform_detection_timeout == 10.0


class TestConfigurationMigration:
    """Test cases for configuration migration."""
    
    def test_migrate_config_adds_missing_platform_fields(self):
        """Test migration adds missing platform compatibility fields."""
        old_config_data = {
            "gui": {
                "theme": "dark",
                "font_size": 14
                # Missing platform compatibility fields
            }
        }
        
        migrated_data = ApplicationConfig._migrate_config(old_config_data)
        
        gui_data = migrated_data["gui"]
        assert gui_data["theme"] == "dark"
        assert gui_data["font_size"] == 14
        
        # Check that platform compatibility fields were added
        assert gui_data["enable_fallback"] is True
        assert gui_data["preferred_platform"] is None
        assert gui_data["headless_mode"] is False
        assert gui_data["diagnostic_mode"] is False
        assert gui_data["platform_detection_timeout"] == 5.0
        assert gui_data["initialization_retries"] == 3
        assert gui_data["force_plugin"] is None
        assert gui_data["enable_platform_logging"] is True
        assert gui_data["platform_log_level"] == "INFO"
    
    def test_migrate_config_preserves_existing_fields(self):
        """Test migration preserves existing platform compatibility fields."""
        config_data = {
            "gui": {
                "theme": "dark",
                "enable_fallback": False,
                "preferred_platform": "wayland",
                "platform_detection_timeout": 15.0
            }
        }
        
        migrated_data = ApplicationConfig._migrate_config(config_data)
        
        gui_data = migrated_data["gui"]
        assert gui_data["enable_fallback"] is False
        assert gui_data["preferred_platform"] == "wayland"
        assert gui_data["platform_detection_timeout"] == 15.0
    
    def test_migrate_config_field_name_migration(self):
        """Test migration of old field names to new ones."""
        old_config_data = {
            "gui": {
                "theme": "light",
                "enable_logging": False,  # Old field name
                "log_level": "DEBUG"      # Old field name
            }
        }
        
        migrated_data = ApplicationConfig._migrate_config(old_config_data)
        
        gui_data = migrated_data["gui"]
        assert "enable_logging" not in gui_data
        assert "log_level" not in gui_data
        assert gui_data["enable_platform_logging"] is False
        assert gui_data["platform_log_level"] == "DEBUG"
    
    def test_migrate_config_sets_version(self):
        """Test migration sets config version."""
        config_data = {"gui": {"theme": "light"}}
        
        migrated_data = ApplicationConfig._migrate_config(config_data)
        
        assert migrated_data["config_version"] == "1.1"
    
    def test_migrate_config_preserves_existing_version(self):
        """Test migration preserves existing config version."""
        config_data = {
            "config_version": "1.0",
            "gui": {"theme": "light"}
        }
        
        migrated_data = ApplicationConfig._migrate_config(config_data)
        
        assert migrated_data["config_version"] == "1.0"
    
    def test_migrate_config_handles_non_dict_data(self):
        """Test migration handles non-dictionary data gracefully."""
        assert ApplicationConfig._migrate_config(None) is None
        assert ApplicationConfig._migrate_config("string") == "string"
        assert ApplicationConfig._migrate_config([1, 2, 3]) == [1, 2, 3]
    
    def test_migrate_config_handles_missing_gui_section(self):
        """Test migration handles missing GUI section."""
        config_data = {"asr": {"primary_model": "pythaiASR"}}
        
        migrated_data = ApplicationConfig._migrate_config(config_data)
        
        assert migrated_data == config_data  # Should be unchanged


class TestConfigurationFileOperations:
    """Test cases for configuration file operations with GUI config."""
    
    def test_save_and_load_json_with_gui_config(self):
        """Test saving and loading JSON configuration with GuiConfig."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "test_config.json"
            
            # Create config with custom GUI settings
            original_config = ApplicationConfig()
            original_config.gui.theme = "dark"
            original_config.gui.headless_mode = True
            original_config.gui.preferred_platform = "xcb"
            original_config.gui.platform_detection_timeout = 15.0
            
            # Save to file
            original_config.save_to_file(config_path)
            
            # Load from file
            loaded_config = ApplicationConfig.load_from_file(config_path)
            
            # Verify GUI settings were preserved
            assert loaded_config.gui.theme == "dark"
            assert loaded_config.gui.headless_mode is True
            assert loaded_config.gui.preferred_platform == "xcb"
            assert loaded_config.gui.platform_detection_timeout == 15.0
    
    def test_save_and_load_yaml_with_gui_config(self):
        """Test saving and loading YAML configuration with GuiConfig."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "test_config.yaml"
            
            # Create config with custom GUI settings
            original_config = ApplicationConfig()
            original_config.gui.theme = "auto"
            original_config.gui.diagnostic_mode = True
            original_config.gui.force_plugin = "wayland"
            original_config.gui.initialization_retries = 5
            
            # Save to file
            original_config.save_to_file(config_path)
            
            # Load from file
            loaded_config = ApplicationConfig.load_from_file(config_path)
            
            # Verify GUI settings were preserved
            assert loaded_config.gui.theme == "auto"
            assert loaded_config.gui.diagnostic_mode is True
            assert loaded_config.gui.force_plugin == "wayland"
            assert loaded_config.gui.initialization_retries == 5
    
    def test_load_from_file_applies_migration(self):
        """Test loading from file applies configuration migration."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "old_config.json"
            
            # Create old format configuration file
            old_config_data = {
                "gui": {
                    "theme": "dark",
                    "font_size": 16,
                    "enable_logging": False,  # Old field name
                    "log_level": "WARNING"    # Old field name
                }
            }
            
            with open(config_path, 'w') as f:
                json.dump(old_config_data, f)
            
            # Load configuration (should apply migration)
            loaded_config = ApplicationConfig.load_from_file(config_path)
            
            # Verify migration was applied
            assert loaded_config.gui.theme == "dark"
            assert loaded_config.gui.font_size == 16
            assert loaded_config.gui.enable_platform_logging is False
            assert loaded_config.gui.platform_log_level == "WARNING"
            assert loaded_config.gui.enable_fallback is True  # Default added
            assert loaded_config.config_version == "1.1"
    
    def test_load_nonexistent_file_returns_default(self):
        """Test loading non-existent file returns default configuration."""
        nonexistent_path = Path("/nonexistent/config.json")
        
        config = ApplicationConfig.load_from_file(nonexistent_path)
        
        # Should be default configuration
        assert isinstance(config, ApplicationConfig)
        assert isinstance(config.gui, GuiConfig)
        assert config.gui.theme == "light"
        assert config.gui.enable_fallback is True


if __name__ == "__main__":
    pytest.main([__file__])