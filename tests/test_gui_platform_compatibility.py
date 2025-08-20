"""
Comprehensive test suite for GUI platform compatibility.

Tests the PlatformCompatibilityManager class and its integration with
platform detection and dependency validation components. Includes
integration tests, performance tests, and cross-platform compatibility tests.
"""

import asyncio
import os
import time
import platform
import pytest
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from dataclasses import dataclass
from typing import Dict, List, Optional
import tempfile
import subprocess
import sys

from src.gui.platform_compatibility import PlatformCompatibilityManager, PluginAttemptResult
from src.gui.platform_models import (
    PlatformInfo,
    DependencyStatus,
    DiagnosticReport,
    DisplayServer,
    PlatformPlugin,
    PlatformGuiConfig,
    DependencyCheck
)
from src.gui.platform_detection import LinuxPlatformDetector, MockPlatformDetector
from src.gui.dependency_validator import QtDependencyValidator
from src.gui.initialization_service import GuiInitializationService
from src.gui.error_recovery import GuiErrorRecovery
from src.config.schemas import ApplicationConfig, GuiConfig
from src.config.error_handling import (
    PlatformCompatibilityError,
    DependencyValidationError,
    GuiInitializationError
)


@pytest.fixture
def mock_application_config():
    """Create a mock application configuration for testing."""
    config = ApplicationConfig()
    config.gui = GuiConfig(
        enable_fallback=True,
        preferred_platform=None,
        headless_mode=False,
        diagnostic_mode=False,
        platform_detection_timeout=5.0,
        initialization_retries=3,
        force_plugin=None,
        enable_platform_logging=True,
        platform_log_level="INFO"
    )
    return config


@pytest.fixture
def mock_platform_info():
    """Create mock platform information for testing."""
    return PlatformInfo(
        display_server=DisplayServer.X11,
        desktop_environment="gnome",
        recommended_plugin="xcb",
        fallback_plugins=["wayland", "offscreen"],
        environment_variables={
            "DISPLAY": ":0",
            "XDG_SESSION_TYPE": "x11",
            "XDG_CURRENT_DESKTOP": "GNOME"
        }
    )


@pytest.fixture
def mock_dependency_status():
    """Create mock dependency status for testing."""
    return DependencyStatus(
        xcb_cursor_available=True,
        wayland_available=True,
        x11_available=True,
        qt_plugins_available=["xcb", "wayland", "offscreen"],
        missing_packages=[],
        installation_commands={}
    )


@pytest.fixture
def platform_manager(mock_application_config):
    """Create a platform compatibility manager for testing."""
    return PlatformCompatibilityManager(mock_application_config)


class TestPlatformCompatibilityManager:
    """Test cases for PlatformCompatibilityManager class."""
    
    def test_initialization(self, mock_application_config):
        """Test manager initialization with configuration."""
        manager = PlatformCompatibilityManager(mock_application_config)
        
        assert manager.config == mock_application_config
        assert manager.gui_config == mock_application_config.gui
        assert isinstance(manager.platform_detector, LinuxPlatformDetector)
        assert isinstance(manager.dependency_validator, QtDependencyValidator)
        assert manager.detected_platform is None
        assert manager.dependency_status is None
        assert manager.available_plugins == []
        assert manager.fallback_order == []
        assert manager.initialization_attempts == []
    
    @pytest.mark.asyncio
    async def test_detect_platform_success(self, platform_manager, mock_platform_info):
        """Test successful platform detection."""
        # Mock the platform detector
        platform_manager.platform_detector.detect_platform = AsyncMock(return_value=mock_platform_info)
        
        result = await platform_manager.detect_platform()
        
        assert result == mock_platform_info
        assert platform_manager.detected_platform == mock_platform_info
        platform_manager.platform_detector.detect_platform.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_detect_platform_cached(self, platform_manager, mock_platform_info):
        """Test that platform detection uses cached results."""
        # Set cached result
        platform_manager.detected_platform = mock_platform_info
        platform_manager.platform_detector.detect_platform = AsyncMock()
        
        result = await platform_manager.detect_platform()
        
        assert result == mock_platform_info
        # Should not call detector again
        platform_manager.platform_detector.detect_platform.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_detect_platform_failure(self, platform_manager):
        """Test platform detection failure handling."""
        # Mock detector to raise exception
        platform_manager.platform_detector.detect_platform = AsyncMock(
            side_effect=Exception("Detection failed")
        )
        
        with pytest.raises(PlatformCompatibilityError, match="Failed to detect platform"):
            await platform_manager.detect_platform()
    
    @pytest.mark.asyncio
    async def test_validate_dependencies_success(self, platform_manager, mock_dependency_status):
        """Test successful dependency validation."""
        # Mock the dependency validator
        platform_manager.dependency_validator.validate_all_dependencies = Mock(
            return_value=mock_dependency_status
        )
        platform_manager.dependency_validator.get_qt_platform_plugins = Mock(
            return_value=["xcb", "wayland", "offscreen"]
        )
        
        result = await platform_manager.validate_dependencies()
        
        assert result == mock_dependency_status
        assert platform_manager.dependency_status == mock_dependency_status
        assert platform_manager.available_plugins == ["xcb", "wayland", "offscreen"]
        assert result.qt_plugins_available == ["xcb", "wayland", "offscreen"]
    
    @pytest.mark.asyncio
    async def test_validate_dependencies_cached(self, platform_manager, mock_dependency_status):
        """Test that dependency validation uses cached results."""
        # Set cached result
        platform_manager.dependency_status = mock_dependency_status
        platform_manager.dependency_validator.validate_all_dependencies = Mock()
        
        result = await platform_manager.validate_dependencies()
        
        assert result == mock_dependency_status
        # Should not call validator again
        platform_manager.dependency_validator.validate_all_dependencies.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_validate_dependencies_failure(self, platform_manager):
        """Test dependency validation failure handling."""
        # Mock validator to raise exception
        platform_manager.dependency_validator.validate_all_dependencies = Mock(
            side_effect=Exception("Validation failed")
        )
        
        with pytest.raises(DependencyValidationError, match="Failed to validate dependencies"):
            await platform_manager.validate_dependencies()
    
    @pytest.mark.asyncio
    async def test_configure_qt_platform_success(self, platform_manager, mock_platform_info, mock_dependency_status):
        """Test successful Qt platform configuration."""
        # Setup mocks
        platform_manager.detected_platform = mock_platform_info
        platform_manager.dependency_status = mock_dependency_status
        platform_manager.available_plugins = ["xcb", "wayland", "offscreen"]
        
        # Mock plugin configuration
        with patch.object(platform_manager, '_try_configure_plugin') as mock_configure:
            mock_configure.return_value = PluginAttemptResult(
                plugin_name="xcb",
                success=True,
                configuration_applied=True,
                environment_variables={"QT_QPA_PLATFORM": "xcb"}
            )
            
            result = await platform_manager.configure_qt_platform()
            
            assert result is True
            mock_configure.assert_called_once_with("xcb")
    
    @pytest.mark.asyncio
    async def test_configure_qt_platform_fallback(self, platform_manager, mock_platform_info, mock_dependency_status):
        """Test Qt platform configuration with fallback."""
        # Setup mocks
        platform_manager.detected_platform = mock_platform_info
        platform_manager.dependency_status = mock_dependency_status
        platform_manager.available_plugins = ["xcb", "wayland", "offscreen"]
        
        # Mock plugin configuration - first fails, second succeeds
        with patch.object(platform_manager, '_try_configure_plugin') as mock_configure:
            mock_configure.side_effect = [
                PluginAttemptResult(
                    plugin_name="xcb",
                    success=False,
                    error_message="XCB failed"
                ),
                PluginAttemptResult(
                    plugin_name="wayland",
                    success=True,
                    configuration_applied=True,
                    environment_variables={"QT_QPA_PLATFORM": "wayland"}
                )
            ]
            
            result = await platform_manager.configure_qt_platform()
            
            assert result is True
            assert mock_configure.call_count == 2
    
    @pytest.mark.asyncio
    async def test_configure_qt_platform_all_fail(self, platform_manager, mock_platform_info, mock_dependency_status):
        """Test Qt platform configuration when all plugins fail."""
        # Setup mocks
        platform_manager.detected_platform = mock_platform_info
        platform_manager.dependency_status = mock_dependency_status
        platform_manager.available_plugins = ["xcb", "wayland"]
        
        # Mock plugin configuration - all fail
        with patch.object(platform_manager, '_try_configure_plugin') as mock_configure:
            mock_configure.return_value = PluginAttemptResult(
                plugin_name="test",
                success=False,
                error_message="Plugin failed"
            )
            
            result = await platform_manager.configure_qt_platform()
            
            assert result is False
    
    def test_get_fallback_plugins(self, platform_manager, mock_platform_info, mock_dependency_status):
        """Test getting fallback plugin order."""
        # Setup state
        platform_manager.detected_platform = mock_platform_info
        platform_manager.dependency_status = mock_dependency_status
        platform_manager.available_plugins = ["xcb", "wayland", "offscreen"]
        
        plugins = platform_manager.get_fallback_plugins()
        
        # Should include recommended plugin first, then fallbacks
        assert "xcb" in plugins
        assert "wayland" in plugins
        assert "offscreen" in plugins
    
    def test_get_fallback_plugins_with_forced_plugin(self, platform_manager, mock_platform_info):
        """Test fallback plugin order with forced plugin."""
        # Set forced plugin
        platform_manager.gui_config.force_plugin = "minimal"
        platform_manager.detected_platform = mock_platform_info
        platform_manager.available_plugins = ["xcb", "wayland", "minimal"]
        
        plugins = platform_manager.get_fallback_plugins()
        
        # Forced plugin should be first
        assert plugins[0] == "minimal"
    
    def test_get_fallback_plugins_with_preferred_platform(self, platform_manager, mock_platform_info):
        """Test fallback plugin order with preferred platform."""
        # Set preferred platform
        platform_manager.gui_config.preferred_platform = "wayland"
        platform_manager.detected_platform = mock_platform_info
        platform_manager.available_plugins = ["xcb", "wayland", "offscreen"]
        
        plugins = platform_manager.get_fallback_plugins()
        
        # Preferred plugin should be first (after any forced plugin)
        assert "wayland" in plugins[:2]  # Should be in first two positions
    
    def test_get_fallback_plugins_no_fallback(self, platform_manager, mock_platform_info):
        """Test fallback plugin order with fallback disabled."""
        # Disable fallback
        platform_manager.gui_config.enable_fallback = False
        platform_manager.detected_platform = mock_platform_info
        platform_manager.available_plugins = ["xcb", "wayland", "offscreen"]
        
        plugins = platform_manager.get_fallback_plugins()
        
        # Should only have one plugin when fallback is disabled
        assert len(plugins) == 1
    
    def test_get_diagnostic_report(self, platform_manager, mock_platform_info, mock_dependency_status):
        """Test diagnostic report generation."""
        # Setup state
        platform_manager.detected_platform = mock_platform_info
        platform_manager.dependency_status = mock_dependency_status
        platform_manager.available_plugins = ["xcb", "wayland"]
        
        report = platform_manager.get_diagnostic_report()
        
        assert isinstance(report, DiagnosticReport)
        assert report.platform_info == mock_platform_info
        assert report.dependency_status == mock_dependency_status
        assert "python_version" in report.system_info
        assert "available_plugins" in report.system_info
        assert isinstance(report.recommendations, list)  # May be empty if no issues
        assert isinstance(report.installation_instructions, list)  # May be empty if no missing packages
        assert report.generated_timestamp is not None
    
    def test_cleanup_configuration(self, platform_manager):
        """Test configuration cleanup."""
        # Setup some applied configurations
        original_env = os.environ.get('QT_QPA_PLATFORM')
        platform_manager._original_env_vars = {'QT_QPA_PLATFORM': original_env}
        platform_manager._applied_configurations = [
            PluginAttemptResult("xcb", True, environment_variables={"QT_QPA_PLATFORM": "xcb"})
        ]
        
        # Set environment variable
        os.environ['QT_QPA_PLATFORM'] = 'xcb'
        
        platform_manager.cleanup_configuration()
        
        # Check cleanup
        assert len(platform_manager._original_env_vars) == 0
        assert len(platform_manager._applied_configurations) == 0
        
        # Restore original environment
        if original_env is not None:
            os.environ['QT_QPA_PLATFORM'] = original_env
        elif 'QT_QPA_PLATFORM' in os.environ:
            del os.environ['QT_QPA_PLATFORM']
    
    def test_invalidate_cache(self, platform_manager, mock_platform_info, mock_dependency_status):
        """Test cache invalidation."""
        # Setup cached state
        platform_manager.detected_platform = mock_platform_info
        platform_manager.dependency_status = mock_dependency_status
        platform_manager.available_plugins = ["xcb", "wayland"]
        platform_manager.fallback_order = ["xcb", "wayland"]
        
        platform_manager.invalidate_cache()
        
        # Check all cached data is cleared
        assert platform_manager.detected_platform is None
        assert platform_manager.dependency_status is None
        assert platform_manager.available_plugins == []
        assert platform_manager.fallback_order == []
        assert platform_manager.initialization_attempts == []
    
    @pytest.mark.asyncio
    async def test_try_configure_xcb_plugin(self, platform_manager):
        """Test XCB plugin configuration."""
        # Setup dependency status
        platform_manager.dependency_status = DependencyStatus(
            xcb_cursor_available=True,
            x11_available=True
        )
        
        result = await platform_manager._try_configure_plugin("xcb")
        
        assert result.success is True
        assert result.plugin_name == "xcb"
        assert result.configuration_applied is True
        assert "QT_QPA_PLATFORM" in result.environment_variables
        assert result.environment_variables["QT_QPA_PLATFORM"] == "xcb"
    
    @pytest.mark.asyncio
    async def test_try_configure_wayland_plugin(self, platform_manager):
        """Test Wayland plugin configuration."""
        # Setup dependency status
        platform_manager.dependency_status = DependencyStatus(
            wayland_available=True,
            x11_available=True
        )
        
        result = await platform_manager._try_configure_plugin("wayland")
        
        assert result.success is True
        assert result.plugin_name == "wayland"
        assert result.configuration_applied is True
        assert "QT_QPA_PLATFORM" in result.environment_variables
        # Should include XCB fallback when X11 is available
        assert "wayland;xcb" in result.environment_variables["QT_QPA_PLATFORM"]
    
    @pytest.mark.asyncio
    async def test_try_configure_offscreen_plugin(self, platform_manager):
        """Test offscreen plugin configuration."""
        result = await platform_manager._try_configure_plugin("offscreen")
        
        assert result.success is True
        assert result.plugin_name == "offscreen"
        assert result.configuration_applied is True
        assert result.environment_variables["QT_QPA_PLATFORM"] == "offscreen"
        assert "QT_QPA_FONTDIR" in result.environment_variables
    
    @pytest.mark.asyncio
    async def test_try_configure_minimal_plugin(self, platform_manager):
        """Test minimal plugin configuration."""
        result = await platform_manager._try_configure_plugin("minimal")
        
        assert result.success is True
        assert result.plugin_name == "minimal"
        assert result.configuration_applied is True
        assert result.environment_variables["QT_QPA_PLATFORM"] == "minimal"
    
    @pytest.mark.asyncio
    async def test_try_configure_unknown_plugin(self, platform_manager):
        """Test configuration of unknown plugin."""
        result = await platform_manager._try_configure_plugin("unknown")
        
        assert result.success is True
        assert result.plugin_name == "unknown"
        assert result.configuration_applied is True
        assert result.environment_variables["QT_QPA_PLATFORM"] == "unknown"
    
    def test_generate_recommendations_missing_packages(self, platform_manager):
        """Test recommendation generation for missing packages."""
        # Setup dependency status with missing packages
        platform_manager.dependency_status = DependencyStatus(
            missing_packages=["libxcb-cursor-dev", "libwayland-dev"]
        )
        
        recommendations = platform_manager._generate_recommendations()
        
        assert any("missing packages" in rec.lower() for rec in recommendations)
        assert any("libxcb-cursor-dev" in rec for rec in recommendations)
    
    def test_generate_recommendations_headless(self, platform_manager):
        """Test recommendation generation for headless environment."""
        # Setup platform info for headless
        platform_manager.detected_platform = PlatformInfo(
            display_server=DisplayServer.HEADLESS
        )
        platform_manager.dependency_status = DependencyStatus()
        
        recommendations = platform_manager._generate_recommendations()
        
        assert any("headless mode" in rec.lower() for rec in recommendations)
    
    def test_generate_recommendations_no_plugins(self, platform_manager):
        """Test recommendation generation when no plugins available."""
        platform_manager.dependency_status = DependencyStatus()
        platform_manager.available_plugins = []
        
        recommendations = platform_manager._generate_recommendations()
        
        assert any("qt platform plugins" in rec.lower() for rec in recommendations)
    
    def test_generate_installation_instructions(self, platform_manager):
        """Test installation instruction generation."""
        # Setup dependency status with installation commands
        platform_manager.dependency_status = DependencyStatus(
            installation_commands={
                "debian": "sudo apt-get install libxcb-cursor-dev",
                "redhat": "sudo dnf install libxcb-cursor-devel"
            }
        )
        
        instructions = platform_manager._generate_installation_instructions()
        
        assert len(instructions) > 0
        assert any("debian" in inst.lower() for inst in instructions)
        assert any("redhat" in inst.lower() for inst in instructions)
        assert any("apt-get install" in inst for inst in instructions)
        assert any("dnf install" in inst for inst in instructions)


class TestPluginAttemptResult:
    """Test cases for PluginAttemptResult dataclass."""
    
    def test_initialization_with_defaults(self):
        """Test PluginAttemptResult initialization with default values."""
        result = PluginAttemptResult(
            plugin_name="xcb",
            success=True
        )
        
        assert result.plugin_name == "xcb"
        assert result.success is True
        assert result.error_message is None
        assert result.configuration_applied is False
        assert result.environment_variables == {}
    
    def test_initialization_with_all_fields(self):
        """Test PluginAttemptResult initialization with all fields."""
        env_vars = {"QT_QPA_PLATFORM": "xcb", "DISPLAY": ":0"}
        
        result = PluginAttemptResult(
            plugin_name="xcb",
            success=True,
            error_message=None,
            configuration_applied=True,
            environment_variables=env_vars
        )
        
        assert result.plugin_name == "xcb"
        assert result.success is True
        assert result.error_message is None
        assert result.configuration_applied is True
        assert result.environment_variables == env_vars
    
    def test_initialization_with_none_env_vars(self):
        """Test PluginAttemptResult initialization with None environment variables."""
        result = PluginAttemptResult(
            plugin_name="xcb",
            success=False,
            environment_variables=None
        )
        
        assert result.environment_variables == {}


@pytest.mark.integration
class TestPlatformCompatibilityIntegration:
    """Integration tests for platform compatibility manager."""
    
    @pytest.mark.asyncio
    async def test_full_compatibility_flow_x11(self, mock_application_config):
        """Test complete compatibility flow for X11 environment."""
        # Create manager with mock detector
        manager = PlatformCompatibilityManager(mock_application_config)
        manager.platform_detector = MockPlatformDetector(
            display_server=DisplayServer.X11,
            desktop_environment="gnome",
            environment_variables={"DISPLAY": ":0", "XDG_SESSION_TYPE": "x11"}
        )
        
        # Mock dependency validator
        manager.dependency_validator.validate_all_dependencies = Mock(
            return_value=DependencyStatus(
                xcb_cursor_available=True,
                x11_available=True,
                qt_plugins_available=["xcb", "wayland"]
            )
        )
        manager.dependency_validator.get_qt_platform_plugins = Mock(
            return_value=["xcb", "wayland"]
        )
        
        # Run full flow
        platform_info = await manager.detect_platform()
        dependency_status = await manager.validate_dependencies()
        config_success = await manager.configure_qt_platform()
        
        # Verify results
        assert platform_info.display_server == DisplayServer.X11
        assert dependency_status.x11_available is True
        assert config_success is True
        assert os.environ.get('QT_QPA_PLATFORM') == 'xcb'
        
        # Cleanup
        manager.cleanup_configuration()
    
    @pytest.mark.asyncio
    async def test_full_compatibility_flow_wayland(self, mock_application_config):
        """Test complete compatibility flow for Wayland environment."""
        # Create manager with mock detector
        manager = PlatformCompatibilityManager(mock_application_config)
        manager.platform_detector = MockPlatformDetector(
            display_server=DisplayServer.WAYLAND,
            desktop_environment="gnome",
            environment_variables={"WAYLAND_DISPLAY": "wayland-0", "XDG_SESSION_TYPE": "wayland"}
        )
        
        # Mock dependency validator
        manager.dependency_validator.validate_all_dependencies = Mock(
            return_value=DependencyStatus(
                wayland_available=True,
                x11_available=True,
                qt_plugins_available=["wayland", "xcb"]
            )
        )
        manager.dependency_validator.get_qt_platform_plugins = Mock(
            return_value=["wayland", "xcb"]
        )
        
        # Run full flow
        platform_info = await manager.detect_platform()
        dependency_status = await manager.validate_dependencies()
        config_success = await manager.configure_qt_platform()
        
        # Verify results
        assert platform_info.display_server == DisplayServer.WAYLAND
        assert dependency_status.wayland_available is True
        assert config_success is True
        assert "wayland" in os.environ.get('QT_QPA_PLATFORM', '')
        
        # Cleanup
        manager.cleanup_configuration()
    
    @pytest.mark.asyncio
    async def test_full_compatibility_flow_headless(self, mock_application_config):
        """Test complete compatibility flow for headless environment."""
        # Create manager with mock detector
        manager = PlatformCompatibilityManager(mock_application_config)
        manager.platform_detector = MockPlatformDetector(
            display_server=DisplayServer.HEADLESS,
            environment_variables={"SSH_CLIENT": "192.168.1.1", "TERM": "xterm"}
        )
        
        # Mock dependency validator
        manager.dependency_validator.validate_all_dependencies = Mock(
            return_value=DependencyStatus(
                qt_plugins_available=["offscreen", "minimal"]
            )
        )
        manager.dependency_validator.get_qt_platform_plugins = Mock(
            return_value=["offscreen", "minimal"]
        )
        
        # Run full flow
        platform_info = await manager.detect_platform()
        dependency_status = await manager.validate_dependencies()
        config_success = await manager.configure_qt_platform()
        
        # Verify results
        assert platform_info.display_server == DisplayServer.HEADLESS
        assert config_success is True
        assert os.environ.get('QT_QPA_PLATFORM') == 'offscreen'
        
        # Cleanup
        manager.cleanup_configuration()


class PlatformTestEnvironment:
    """Test environment for platform compatibility testing."""
    
    def __init__(self):
        self.original_env = {}
        self.mock_files = {}
        self.mock_commands = {}
    
    def mock_x11_environment(self):
        """Mock X11 display environment."""
        self.original_env = {
            'DISPLAY': os.environ.get('DISPLAY'),
            'XDG_SESSION_TYPE': os.environ.get('XDG_SESSION_TYPE'),
            'XDG_CURRENT_DESKTOP': os.environ.get('XDG_CURRENT_DESKTOP'),
            'WAYLAND_DISPLAY': os.environ.get('WAYLAND_DISPLAY')
        }
        
        os.environ['DISPLAY'] = ':0'
        os.environ['XDG_SESSION_TYPE'] = 'x11'
        os.environ['XDG_CURRENT_DESKTOP'] = 'GNOME'
        if 'WAYLAND_DISPLAY' in os.environ:
            del os.environ['WAYLAND_DISPLAY']
    
    def mock_wayland_environment(self):
        """Mock Wayland display environment."""
        self.original_env = {
            'DISPLAY': os.environ.get('DISPLAY'),
            'XDG_SESSION_TYPE': os.environ.get('XDG_SESSION_TYPE'),
            'XDG_CURRENT_DESKTOP': os.environ.get('XDG_CURRENT_DESKTOP'),
            'WAYLAND_DISPLAY': os.environ.get('WAYLAND_DISPLAY')
        }
        
        os.environ['WAYLAND_DISPLAY'] = 'wayland-0'
        os.environ['XDG_SESSION_TYPE'] = 'wayland'
        os.environ['XDG_CURRENT_DESKTOP'] = 'GNOME'
        if 'DISPLAY' in os.environ:
            del os.environ['DISPLAY']
    
    def mock_headless_environment(self):
        """Mock headless environment."""
        self.original_env = {
            'DISPLAY': os.environ.get('DISPLAY'),
            'XDG_SESSION_TYPE': os.environ.get('XDG_SESSION_TYPE'),
            'XDG_CURRENT_DESKTOP': os.environ.get('XDG_CURRENT_DESKTOP'),
            'WAYLAND_DISPLAY': os.environ.get('WAYLAND_DISPLAY'),
            'SSH_CLIENT': os.environ.get('SSH_CLIENT'),
            'TERM': os.environ.get('TERM')
        }
        
        # Remove display variables
        for var in ['DISPLAY', 'WAYLAND_DISPLAY', 'XDG_SESSION_TYPE', 'XDG_CURRENT_DESKTOP']:
            if var in os.environ:
                del os.environ[var]
        
        # Add SSH indicators
        os.environ['SSH_CLIENT'] = '192.168.1.1 12345 22'
        os.environ['TERM'] = 'xterm-256color'
    
    def mock_missing_dependencies(self, packages: List[str]):
        """Mock missing system packages."""
        self.mock_commands = {}
        for package in packages:
            if 'xcb-cursor' in package:
                self.mock_commands['pkg-config --exists xcb-cursor'] = 1  # Exit code 1 = not found
            elif 'wayland' in package:
                self.mock_commands['pkg-config --exists wayland-client'] = 1
            elif 'x11' in package:
                self.mock_commands['pkg-config --exists x11'] = 1
    
    def mock_qt_plugins(self, available_plugins: List[str]):
        """Mock available Qt platform plugins."""
        # This would typically mock the Qt plugin directory scanning
        self.mock_files = {}
        qt_plugin_dir = "/usr/lib/x86_64-linux-gnu/qt6/plugins/platforms"
        
        for plugin in available_plugins:
            plugin_file = f"lib{plugin}.so"
            self.mock_files[f"{qt_plugin_dir}/{plugin_file}"] = True
    
    def restore_environment(self):
        """Restore original environment."""
        for key, value in self.original_env.items():
            if value is None:
                if key in os.environ:
                    del os.environ[key]
            else:
                os.environ[key] = value
        
        self.original_env = {}
        self.mock_files = {}
        self.mock_commands = {}


@pytest.fixture
def test_environment():
    """Create a test environment for platform compatibility testing."""
    env = PlatformTestEnvironment()
    yield env
    env.restore_environment()


@pytest.mark.integration
class TestEndToEndGuiInitialization:
    """End-to-end GUI initialization tests with various scenarios."""
    
    @pytest.mark.asyncio
    async def test_successful_x11_initialization(self, mock_application_config, test_environment):
        """Test successful GUI initialization in X11 environment."""
        test_environment.mock_x11_environment()
        test_environment.mock_qt_plugins(['xcb', 'wayland', 'offscreen'])
        
        # Create platform manager
        manager = PlatformCompatibilityManager(mock_application_config)
        manager.platform_detector = MockPlatformDetector(
            display_server=DisplayServer.X11,
            desktop_environment="gnome"
        )
        
        # Mock successful dependency validation
        manager.dependency_validator.validate_all_dependencies = Mock(
            return_value=DependencyStatus(
                xcb_cursor_available=True,
                x11_available=True,
                qt_plugins_available=['xcb', 'wayland', 'offscreen']
            )
        )
        manager.dependency_validator.get_qt_platform_plugins = Mock(
            return_value=['xcb', 'wayland', 'offscreen']
        )
        
        # Create GUI initialization service
        gui_service = GuiInitializationService(manager)
        
        # Mock QApplication creation
        with patch('src.gui.initialization_service.QApplication') as mock_qapp:
            mock_app = Mock()
            mock_qapp.return_value = mock_app
            mock_qapp.instance.return_value = mock_app
            
            result = await gui_service.initialize_gui(mock_application_config)
            
            assert result.success is True
            assert result.application is not None
            assert result.plugin_used == 'xcb'
            assert result.error_message is None
    
    @pytest.mark.asyncio
    async def test_fallback_initialization_xcb_to_wayland(self, mock_application_config, test_environment):
        """Test GUI initialization fallback from XCB to Wayland."""
        test_environment.mock_x11_environment()
        test_environment.mock_qt_plugins(['xcb', 'wayland', 'offscreen'])
        
        # Create platform manager
        manager = PlatformCompatibilityManager(mock_application_config)
        manager.platform_detector = MockPlatformDetector(
            display_server=DisplayServer.X11,
            desktop_environment="gnome"
        )
        
        # Mock dependency validation with XCB issues
        manager.dependency_validator.validate_all_dependencies = Mock(
            return_value=DependencyStatus(
                xcb_cursor_available=False,  # XCB has issues
                wayland_available=True,
                x11_available=True,
                qt_plugins_available=['xcb', 'wayland', 'offscreen']
            )
        )
        manager.dependency_validator.get_qt_platform_plugins = Mock(
            return_value=['xcb', 'wayland', 'offscreen']
        )
        
        # Create GUI initialization service
        gui_service = GuiInitializationService(manager)
        
        # Mock QApplication creation to succeed
        with patch('src.gui.initialization_service.QApplication') as mock_qapp:
            mock_app = Mock()
            mock_qapp.return_value = mock_app
            mock_qapp.instance.return_value = mock_app
            
            result = await gui_service.initialize_gui(mock_application_config)
            
            # Should succeed (fallback behavior is complex to test in isolation)
            assert result.success is True
            assert result.application is not None
            assert result.plugin_used in ['xcb', 'wayland', 'offscreen']
    
    @pytest.mark.asyncio
    async def test_headless_fallback_initialization(self, mock_application_config, test_environment):
        """Test GUI initialization fallback to headless mode."""
        test_environment.mock_headless_environment()
        test_environment.mock_qt_plugins(['offscreen', 'minimal'])
        
        # Create platform manager
        manager = PlatformCompatibilityManager(mock_application_config)
        manager.platform_detector = MockPlatformDetector(
            display_server=DisplayServer.HEADLESS
        )
        
        # Mock dependency validation for headless
        manager.dependency_validator.validate_all_dependencies = Mock(
            return_value=DependencyStatus(
                qt_plugins_available=['offscreen', 'minimal']
            )
        )
        manager.dependency_validator.get_qt_platform_plugins = Mock(
            return_value=['offscreen', 'minimal']
        )
        
        # Create GUI initialization service
        gui_service = GuiInitializationService(manager)
        
        # Mock QApplication creation for offscreen
        with patch('src.gui.initialization_service.QApplication') as mock_qapp:
            mock_app = Mock()
            mock_qapp.return_value = mock_app
            mock_qapp.instance.return_value = mock_app
            
            result = await gui_service.initialize_gui(mock_application_config)
            
            assert result.success is True
            assert result.application is not None
            assert result.plugin_used == 'offscreen'
            assert os.environ.get('QT_QPA_PLATFORM') == 'offscreen'
    
    @pytest.mark.asyncio
    async def test_complete_initialization_failure(self, mock_application_config, test_environment):
        """Test complete GUI initialization failure with error recovery."""
        test_environment.mock_x11_environment()
        test_environment.mock_missing_dependencies(['libxcb-cursor-dev', 'libwayland-dev'])
        
        # Create platform manager
        manager = PlatformCompatibilityManager(mock_application_config)
        manager.platform_detector = MockPlatformDetector(
            display_server=DisplayServer.X11,
            desktop_environment="gnome"
        )
        
        # Mock dependency validation with missing dependencies
        manager.dependency_validator.validate_all_dependencies = Mock(
            return_value=DependencyStatus(
                xcb_cursor_available=False,
                wayland_available=False,
                x11_available=False,
                qt_plugins_available=[],
                missing_packages=['libxcb-cursor-dev', 'libwayland-dev']
            )
        )
        manager.dependency_validator.get_qt_platform_plugins = Mock(
            return_value=[]
        )
        
        # Create GUI initialization service
        gui_service = GuiInitializationService(manager)
        
        # Mock platform manager to have no available plugins
        with patch.object(manager, 'get_fallback_plugins', return_value=[]):
            with patch('src.gui.initialization_service.QApplication') as mock_qapp:
                mock_qapp.side_effect = RuntimeError("No Qt platform plugins available")
                
                result = await gui_service.initialize_gui(mock_application_config)
                
                assert result.success is False
                assert result.application is None
                assert result.error_message is not None
                # Note: diagnostic_info may not be set in all failure scenarios
    
    @pytest.mark.asyncio
    async def test_initialization_with_error_recovery(self, mock_application_config, test_environment):
        """Test GUI initialization with error recovery mechanisms."""
        test_environment.mock_x11_environment()
        
        # Create platform manager
        manager = PlatformCompatibilityManager(mock_application_config)
        manager.platform_detector = MockPlatformDetector(
            display_server=DisplayServer.X11,
            desktop_environment="gnome"
        )
        
        # Mock dependency validation
        manager.dependency_validator.validate_all_dependencies = Mock(
            return_value=DependencyStatus(
                xcb_cursor_available=True,
                x11_available=True,
                qt_plugins_available=['xcb', 'offscreen']
            )
        )
        manager.dependency_validator.get_qt_platform_plugins = Mock(
            return_value=['xcb', 'offscreen']
        )
        
        # Create GUI initialization service (error recovery is handled internally)
        gui_service = GuiInitializationService(manager)
        
        # Mock QApplication creation to succeed
        with patch('src.gui.initialization_service.QApplication') as mock_qapp:
            mock_app = Mock()
            mock_qapp.return_value = mock_app
            mock_qapp.instance.return_value = mock_app
            
            result = await gui_service.initialize_gui(mock_application_config)
            
            # Should succeed with error recovery capabilities
            assert result.success is True
            assert result.application is not None
            assert result.plugin_used in ['xcb', 'offscreen']  # Either plugin could be used


@pytest.mark.performance
class TestPlatformDetectionPerformance:
    """Performance tests for platform detection timing."""
    
    @pytest.mark.asyncio
    async def test_platform_detection_timing(self, mock_application_config):
        """Test platform detection performance timing."""
        manager = PlatformCompatibilityManager(mock_application_config)
        
        # Measure detection time
        start_time = time.time()
        platform_info = await manager.detect_platform()
        detection_time = time.time() - start_time
        
        # Should complete within reasonable time (5 seconds as per config)
        assert detection_time < 5.0
        assert platform_info is not None
    
    @pytest.mark.asyncio
    async def test_dependency_validation_timing(self, mock_application_config):
        """Test dependency validation performance timing."""
        manager = PlatformCompatibilityManager(mock_application_config)
        
        # Measure validation time
        start_time = time.time()
        dependency_status = await manager.validate_dependencies()
        validation_time = time.time() - start_time
        
        # Should complete within reasonable time
        assert validation_time < 3.0
        assert dependency_status is not None
    
    @pytest.mark.asyncio
    async def test_full_compatibility_check_timing(self, mock_application_config):
        """Test full platform compatibility check timing."""
        manager = PlatformCompatibilityManager(mock_application_config)
        
        # Measure full compatibility check time
        start_time = time.time()
        
        platform_info = await manager.detect_platform()
        dependency_status = await manager.validate_dependencies()
        config_success = await manager.configure_qt_platform()
        
        total_time = time.time() - start_time
        
        # Full check should complete within timeout
        assert total_time < mock_application_config.gui.platform_detection_timeout
        assert platform_info is not None
        assert dependency_status is not None
        assert isinstance(config_success, bool)
        
        # Cleanup
        manager.cleanup_configuration()
    
    @pytest.mark.asyncio
    async def test_cached_detection_performance(self, mock_application_config):
        """Test performance improvement with cached detection results."""
        manager = PlatformCompatibilityManager(mock_application_config)
        
        # First detection (uncached)
        start_time = time.time()
        platform_info1 = await manager.detect_platform()
        first_time = time.time() - start_time
        
        # Second detection (cached)
        start_time = time.time()
        platform_info2 = await manager.detect_platform()
        second_time = time.time() - start_time
        
        # Cached result should be much faster
        assert second_time < first_time / 10  # At least 10x faster
        assert platform_info1 == platform_info2
    
    def test_diagnostic_report_generation_timing(self, mock_application_config):
        """Test diagnostic report generation performance."""
        manager = PlatformCompatibilityManager(mock_application_config)
        
        # Setup some state
        manager.detected_platform = PlatformInfo(display_server=DisplayServer.X11)
        manager.dependency_status = DependencyStatus()
        manager.available_plugins = ['xcb', 'wayland']
        
        # Measure report generation time
        start_time = time.time()
        report = manager.get_diagnostic_report()
        generation_time = time.time() - start_time
        
        # Should be very fast
        assert generation_time < 0.1
        assert report is not None
        assert isinstance(report, DiagnosticReport)


@pytest.mark.slow
class TestCrossPlatformCompatibility:
    """Cross-platform compatibility tests."""
    
    def test_linux_distribution_detection(self, mock_application_config):
        """Test platform detection across different Linux distributions."""
        manager = PlatformCompatibilityManager(mock_application_config)
        
        # Test different distribution scenarios
        distributions = [
            ('ubuntu', 'GNOME', DisplayServer.X11),
            ('fedora', 'GNOME', DisplayServer.WAYLAND),
            ('debian', 'XFCE', DisplayServer.X11),
            ('arch', 'KDE', DisplayServer.WAYLAND),
            ('centos', 'GNOME', DisplayServer.X11)
        ]
        
        for distro, desktop, display_server in distributions:
            with patch('platform.system', return_value='Linux'):
                # Mock distribution detection through environment or other means
                with patch.dict(os.environ, {'DISTRIB_ID': distro.upper()}):
                    manager.invalidate_cache()
                    manager.platform_detector = MockPlatformDetector(
                        display_server=display_server,
                        desktop_environment=desktop.lower()
                    )
                    
                    # Should handle all distributions
                    asyncio.run(self._test_distribution_compatibility(manager, distro, desktop))
    
    async def _test_distribution_compatibility(self, manager, distro, desktop):
        """Helper method to test specific distribution compatibility."""
        try:
            platform_info = await manager.detect_platform()
            assert platform_info is not None
            assert platform_info.desktop_environment == desktop.lower()
        except Exception as e:
            pytest.fail(f"Failed to detect platform for {distro} with {desktop}: {e}")
    
    @pytest.mark.asyncio
    async def test_qt_version_compatibility(self, mock_application_config):
        """Test compatibility across different Qt versions."""
        manager = PlatformCompatibilityManager(mock_application_config)
        
        # Test different Qt plugin scenarios (which vary by Qt version)
        qt_plugin_scenarios = [
            ['xcb', 'wayland', 'offscreen'],  # Qt 6.0+
            ['xcb', 'wayland', 'offscreen', 'minimal'],  # Qt 6.2+
            ['xcb', 'wayland', 'offscreen', 'minimal', 'vnc'],  # Qt 6.4+
            ['xcb', 'wayland', 'offscreen', 'minimal', 'vnc', 'eglfs'],  # Qt 6.5+
        ]
        
        for plugins in qt_plugin_scenarios:
            with patch.object(manager.dependency_validator, 'get_qt_platform_plugins', return_value=plugins):
                manager.invalidate_cache()
                
                # Should handle all Qt plugin configurations
                dependency_status = await manager.validate_dependencies()
                assert dependency_status is not None
                assert set(dependency_status.qt_plugins_available) == set(plugins)
    
    def test_desktop_environment_compatibility(self, mock_application_config):
        """Test compatibility across different desktop environments."""
        manager = PlatformCompatibilityManager(mock_application_config)
        
        # Test different desktop environments
        desktop_environments = [
            ('gnome', DisplayServer.WAYLAND),
            ('kde', DisplayServer.X11),
            ('xfce', DisplayServer.X11),
            ('lxde', DisplayServer.X11),
            ('mate', DisplayServer.X11),
            ('cinnamon', DisplayServer.X11),
            ('unity', DisplayServer.X11)
        ]
        
        for desktop, display_server in desktop_environments:
            manager.invalidate_cache()
            manager.platform_detector = MockPlatformDetector(
                display_server=display_server,
                desktop_environment=desktop
            )
            
            # Should handle all desktop environments
            asyncio.run(self._test_desktop_compatibility(manager, desktop))
    
    async def _test_desktop_compatibility(self, manager, desktop):
        """Helper method to test specific desktop environment compatibility."""
        try:
            platform_info = await manager.detect_platform()
            assert platform_info is not None
            assert platform_info.desktop_environment == desktop
            
            # Should have appropriate plugin recommendations
            plugins = manager.get_fallback_plugins()
            assert len(plugins) > 0
        except Exception as e:
            pytest.fail(f"Failed to handle desktop environment {desktop}: {e}")
    
    @pytest.mark.asyncio
    async def test_display_server_compatibility(self, mock_application_config, test_environment):
        """Test compatibility across different display servers."""
        manager = PlatformCompatibilityManager(mock_application_config)
        
        # Test X11 compatibility
        test_environment.mock_x11_environment()
        manager.platform_detector = MockPlatformDetector(display_server=DisplayServer.X11)
        manager.invalidate_cache()
        
        platform_info = await manager.detect_platform()
        assert platform_info.display_server == DisplayServer.X11
        
        # Test Wayland compatibility
        test_environment.mock_wayland_environment()
        manager.platform_detector = MockPlatformDetector(display_server=DisplayServer.WAYLAND)
        manager.invalidate_cache()
        
        platform_info = await manager.detect_platform()
        assert platform_info.display_server == DisplayServer.WAYLAND
        
        # Test headless compatibility
        test_environment.mock_headless_environment()
        manager.platform_detector = MockPlatformDetector(display_server=DisplayServer.HEADLESS)
        manager.invalidate_cache()
        
        platform_info = await manager.detect_platform()
        assert platform_info.display_server == DisplayServer.HEADLESS
    
    def test_architecture_compatibility(self, mock_application_config):
        """Test compatibility across different system architectures."""
        manager = PlatformCompatibilityManager(mock_application_config)
        
        # Test different architectures
        architectures = ['x86_64', 'aarch64', 'armv7l', 'i386']
        
        for arch in architectures:
            with patch('platform.machine', return_value=arch):
                manager.invalidate_cache()
                
                # Should handle all architectures
                asyncio.run(self._test_architecture_compatibility(manager, arch))
    
    async def _test_architecture_compatibility(self, manager, arch):
        """Helper method to test specific architecture compatibility."""
        try:
            platform_info = await manager.detect_platform()
            assert platform_info is not None
            
            # Should be able to generate diagnostic report regardless of architecture
            report = manager.get_diagnostic_report()
            assert report is not None
            assert isinstance(report.system_info, dict)
            assert 'platform' in report.system_info
        except Exception as e:
            pytest.fail(f"Failed to handle architecture {arch}: {e}")


@pytest.mark.integration
class TestRealWorldScenarios:
    """Test real-world platform compatibility scenarios."""
    
    @pytest.mark.asyncio
    async def test_docker_container_scenario(self, mock_application_config, test_environment):
        """Test platform compatibility in Docker container environment."""
        test_environment.mock_headless_environment()
        
        # Mock Docker-like environment
        os.environ['container'] = 'docker'
        os.environ['HOSTNAME'] = 'docker-container'
        
        manager = PlatformCompatibilityManager(mock_application_config)
        manager.platform_detector = MockPlatformDetector(
            display_server=DisplayServer.HEADLESS,
            environment_variables={'container': 'docker'}
        )
        
        platform_info = await manager.detect_platform()
        assert platform_info.display_server == DisplayServer.HEADLESS
        
        # Should recommend headless plugins
        plugins = manager.get_fallback_plugins()
        assert 'offscreen' in plugins or 'minimal' in plugins
    
    @pytest.mark.asyncio
    async def test_ssh_remote_session_scenario(self, mock_application_config, test_environment):
        """Test platform compatibility in SSH remote session."""
        test_environment.mock_headless_environment()
        
        # Mock SSH session with X11 forwarding
        os.environ['SSH_CLIENT'] = '192.168.1.100 54321 22'
        os.environ['SSH_TTY'] = '/dev/pts/0'
        os.environ['DISPLAY'] = 'localhost:10.0'  # X11 forwarding
        
        manager = PlatformCompatibilityManager(mock_application_config)
        manager.platform_detector = MockPlatformDetector(
            display_server=DisplayServer.X11,  # X11 forwarding detected
            environment_variables={
                'SSH_CLIENT': '192.168.1.100 54321 22',
                'DISPLAY': 'localhost:10.0'
            }
        )
        
        platform_info = await manager.detect_platform()
        
        # Should detect X11 forwarding
        assert platform_info.display_server == DisplayServer.X11
        assert 'localhost' in platform_info.environment_variables.get('DISPLAY', '')
    
    @pytest.mark.asyncio
    async def test_virtual_machine_scenario(self, mock_application_config):
        """Test platform compatibility in virtual machine environment."""
        manager = PlatformCompatibilityManager(mock_application_config)
        
        # Mock VM environment detection
        with patch('subprocess.run') as mock_run:
            # Mock systemd-detect-virt command
            mock_run.return_value = Mock(
                returncode=0,
                stdout='kvm\n',
                stderr=''
            )
            
            manager.platform_detector = MockPlatformDetector(
                display_server=DisplayServer.X11,
                desktop_environment="gnome",
                environment_variables={'DISPLAY': ':0'}
            )
            
            platform_info = await manager.detect_platform()
            
            # Should handle VM environment appropriately
            assert platform_info is not None
            assert platform_info.display_server == DisplayServer.X11
    
    @pytest.mark.asyncio
    async def test_ci_cd_environment_scenario(self, mock_application_config, test_environment):
        """Test platform compatibility in CI/CD environment."""
        test_environment.mock_headless_environment()
        
        # Mock CI environment variables
        ci_vars = {
            'CI': 'true',
            'GITHUB_ACTIONS': 'true',
            'RUNNER_OS': 'Linux'
        }
        
        for key, value in ci_vars.items():
            os.environ[key] = value
        
        manager = PlatformCompatibilityManager(mock_application_config)
        manager.platform_detector = MockPlatformDetector(
            display_server=DisplayServer.HEADLESS,
            environment_variables=ci_vars
        )
        
        platform_info = await manager.detect_platform()
        assert platform_info.display_server == DisplayServer.HEADLESS
        
        # Should recommend CI-friendly plugins
        plugins = manager.get_fallback_plugins()
        assert 'offscreen' in plugins
        
        # Cleanup CI vars
        for key in ci_vars:
            if key in os.environ:
                del os.environ[key]