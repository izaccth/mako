"""
Unit tests for GUI platform diagnostics functionality.

Tests the platform diagnostics system including diagnostic report generation,
installation instruction providers, and error message formatting.
"""

import os
import platform
import pytest
import time
from pathlib import Path
from unittest.mock import Mock, patch, mock_open
from typing import Dict, List, Any

from src.gui.platform_diagnostics import LinuxPlatformDiagnostics, MockPlatformDiagnostics
from src.gui.platform_models import (
    PlatformInfo,
    DependencyStatus,
    InitializationAttempt,
    DiagnosticReport,
    DisplayServer,
    DependencyCheck
)
from src.config.error_handling import PlatformDetectionError, GuiInitializationError


class TestLinuxPlatformDiagnostics:
    """Test cases for LinuxPlatformDiagnostics class."""
    
    @pytest.fixture
    def diagnostics(self):
        """Create LinuxPlatformDiagnostics instance for testing."""
        return LinuxPlatformDiagnostics()
    
    @pytest.fixture
    def sample_platform_info(self):
        """Create sample platform information for testing."""
        return PlatformInfo(
            display_server=DisplayServer.X11,
            desktop_environment="gnome",
            available_plugins=["xcb", "wayland"],
            missing_dependencies=["libxcb-cursor0-dev"],
            recommended_plugin="xcb",
            fallback_plugins=["wayland", "offscreen"],
            environment_variables={"DISPLAY": ":0", "XDG_SESSION_TYPE": "x11"},
            detection_timestamp=time.time()
        )
    
    @pytest.fixture
    def sample_dependency_status(self):
        """Create sample dependency status for testing."""
        return DependencyStatus(
            xcb_cursor_available=False,
            wayland_available=True,
            x11_available=True,
            qt_plugins_available=["xcb", "wayland"],
            missing_packages=["libxcb-cursor0-dev"],
            installation_commands={
                "debian": "sudo apt-get install libxcb-cursor0-dev",
                "redhat": "sudo dnf install libxcb-cursor-devel"
            },
            dependency_checks=[
                DependencyCheck(
                    name="xcb-cursor",
                    available=False,
                    error_message="Library not found",
                    installation_command="sudo apt-get install libxcb-cursor0-dev"
                )
            ]
        )
    
    @pytest.fixture
    def sample_initialization_attempts(self):
        """Create sample initialization attempts for testing."""
        return [
            InitializationAttempt(
                plugin_name="xcb",
                success=False,
                error_message="xcb-cursor library not found",
                timestamp=time.time(),
                fallback_attempted=True
            ),
            InitializationAttempt(
                plugin_name="wayland",
                success=True,
                timestamp=time.time(),
                fallback_attempted=False
            )
        ]
    
    def test_generate_diagnostic_report(
        self, 
        diagnostics, 
        sample_platform_info, 
        sample_dependency_status, 
        sample_initialization_attempts
    ):
        """Test comprehensive diagnostic report generation."""
        with patch.object(diagnostics, '_collect_system_information') as mock_collect:
            mock_collect.return_value = {'system': 'Linux', 'mock': True}
            
            report = diagnostics.generate_diagnostic_report(
                sample_platform_info,
                sample_dependency_status,
                sample_initialization_attempts
            )
            
            assert isinstance(report, DiagnosticReport)
            assert report.platform_info == sample_platform_info
            assert report.dependency_status == sample_dependency_status
            assert report.initialization_attempts == sample_initialization_attempts
            assert report.system_info['mock'] is True
            assert len(report.recommendations) > 0
            assert len(report.installation_instructions) > 0
            assert report.generated_timestamp is not None
    
    def test_get_installation_instructions_x11(self, diagnostics):
        """Test X11 installation instructions generation."""
        with patch.object(diagnostics, '_detect_distribution') as mock_detect:
            mock_detect.return_value = {'name': 'Ubuntu', 'version': '22.04', 'id': 'ubuntu'}
            
            instructions = diagnostics.get_installation_instructions(DisplayServer.X11)
            
            assert len(instructions) > 0
            assert any('libx11-dev' in instruction.lower() for instruction in instructions)
            assert any('libxcb' in instruction.lower() for instruction in instructions)
            assert any('apt-get' in instruction.lower() for instruction in instructions)
    
    def test_get_installation_instructions_wayland(self, diagnostics):
        """Test Wayland installation instructions generation."""
        with patch.object(diagnostics, '_detect_distribution') as mock_detect:
            mock_detect.return_value = {'name': 'Fedora', 'version': '38', 'id': 'fedora'}
            
            instructions = diagnostics.get_installation_instructions(DisplayServer.WAYLAND)
            
            assert len(instructions) > 0
            assert any('wayland' in instruction.lower() for instruction in instructions)
            assert any('libxkbcommon' in instruction.lower() for instruction in instructions)
            assert any('dnf' in instruction.lower() for instruction in instructions)
    
    def test_get_installation_instructions_headless(self, diagnostics):
        """Test headless installation instructions generation."""
        with patch.object(diagnostics, '_detect_distribution') as mock_detect:
            mock_detect.return_value = {'name': 'Unknown', 'version': '', 'id': 'unknown'}
            
            instructions = diagnostics.get_installation_instructions(DisplayServer.HEADLESS)
            
            assert len(instructions) > 0
            assert any('headless' in instruction.lower() for instruction in instructions)
            assert any('offscreen' in instruction.lower() for instruction in instructions)
    
    def test_format_error_message_xcb_error(self, diagnostics):
        """Test error message formatting for XCB-related errors."""
        error = GuiInitializationError("xcb-cursor library not found")
        context = {
            'plugin': 'xcb',
            'display_server': 'x11',
            'attempted_fallback': True
        }
        
        formatted_message = diagnostics.format_error_message(error, context)
        
        assert "GUI Initialization Error" in formatted_message
        assert "xcb-cursor library not found" in formatted_message
        assert "Context Information" in formatted_message
        assert "plugin: xcb" in formatted_message
        assert "Troubleshooting Steps" in formatted_message
        assert "libxcb-cursor" in formatted_message.lower()
    
    def test_format_error_message_wayland_error(self, diagnostics):
        """Test error message formatting for Wayland-related errors."""
        error = GuiInitializationError("Wayland display server not available")
        context = {'plugin': 'wayland', 'display_server': 'wayland'}
        
        formatted_message = diagnostics.format_error_message(error, context)
        
        assert "Wayland display server not available" in formatted_message
        assert "wayland" in formatted_message.lower()
        assert "libwayland-dev" in formatted_message.lower()
    
    def test_format_error_message_plugin_error(self, diagnostics):
        """Test error message formatting for plugin loading errors."""
        error = GuiInitializationError("Qt platform plugin could not be loaded")
        context = {'plugin': 'unknown'}
        
        formatted_message = diagnostics.format_error_message(error, context)
        
        assert "Qt platform plugin could not be loaded" in formatted_message
        assert "QT_DEBUG_PLUGINS" in formatted_message
        assert "QT_QPA_PLATFORM" in formatted_message
    
    def test_generate_platform_compatibility_summary(
        self, 
        diagnostics, 
        sample_platform_info, 
        sample_dependency_status
    ):
        """Test platform compatibility summary generation."""
        summary = diagnostics.generate_platform_compatibility_summary(
            sample_platform_info,
            sample_dependency_status
        )
        
        assert "Platform Detection Summary" in summary
        assert "Display Server: x11" in summary
        assert "Desktop Environment: gnome" in summary
        assert "Dependency Status" in summary
        assert "XCB Support: ✗" in summary
        assert "Wayland Support: ✓" in summary
        assert "Missing Packages" in summary
        assert "libxcb-cursor0-dev" in summary
        assert "Installation Commands" in summary
    
    def test_validate_qt_environment(self, diagnostics):
        """Test Qt environment validation."""
        with patch.dict(os.environ, {
            'QT_QPA_PLATFORM': 'xcb',
            'QT_PLUGIN_PATH': '/usr/lib/qt6/plugins',
            'QT_DEBUG_PLUGINS': '1'
        }):
            validation_results = diagnostics.validate_qt_environment()
            
            assert 'qt_version' in validation_results
            assert 'qt_platform_plugin' in validation_results
            assert 'environment_variables' in validation_results
            assert validation_results['qt_platform_plugin'] == 'xcb'
            assert 'QT_QPA_PLATFORM' in validation_results['environment_variables']
            assert 'issues' in validation_results
    
    @patch('subprocess.run')
    def test_detect_distribution_os_release(self, mock_run, diagnostics):
        """Test distribution detection using /etc/os-release."""
        os_release_content = '''NAME="Ubuntu"
VERSION="22.04.3 LTS (Jammy Jellyfish)"
ID=ubuntu
ID_LIKE=debian'''
        
        with patch('builtins.open', mock_open(read_data=os_release_content)):
            distro_info = diagnostics._detect_distribution()
            
            assert distro_info['name'] == 'Ubuntu'
            assert distro_info['version'] == '22.04.3 LTS (Jammy Jellyfish)'
            assert distro_info['id'] == 'ubuntu'
    
    @patch('subprocess.run')
    def test_detect_distribution_lsb_release_fallback(self, mock_run, diagnostics):
        """Test distribution detection fallback to lsb_release."""
        mock_run.return_value.returncode = 0
        mock_run.return_value.stdout = "Description:\tUbuntu 22.04.3 LTS"
        
        with patch('builtins.open', side_effect=FileNotFoundError):
            distro_info = diagnostics._detect_distribution()
            
            assert "Ubuntu 22.04.3 LTS" in distro_info['name']
    
    def test_get_relevant_environment_variables(self, diagnostics):
        """Test collection of relevant environment variables."""
        test_env = {
            'DISPLAY': ':0',
            'WAYLAND_DISPLAY': 'wayland-0',
            'XDG_SESSION_TYPE': 'x11',
            'QT_QPA_PLATFORM': 'xcb',
            'IRRELEVANT_VAR': 'should_not_appear'
        }
        
        with patch.dict(os.environ, test_env, clear=True):
            env_vars = diagnostics._get_relevant_environment_variables()
            
            assert 'DISPLAY' in env_vars
            assert 'WAYLAND_DISPLAY' in env_vars
            assert 'XDG_SESSION_TYPE' in env_vars
            assert 'QT_QPA_PLATFORM' in env_vars
            assert 'IRRELEVANT_VAR' not in env_vars
    
    @patch('subprocess.run')
    def test_get_display_information(self, mock_run, diagnostics):
        """Test display information collection."""
        # Mock lspci output
        lspci_output = "00:02.0 VGA compatible controller: Intel Corporation Device"
        mock_run.return_value.returncode = 0
        mock_run.return_value.stdout = lspci_output
        
        with patch.object(diagnostics, '_check_display_processes') as mock_processes:
            mock_processes.return_value = ['Xorg', 'gnome-shell']
            
            display_info = diagnostics._get_display_information()
            
            assert 'display_processes' in display_info
            assert 'graphics_cards' in display_info
            assert 'Xorg' in display_info['display_processes']
            assert len(display_info['graphics_cards']) > 0
    
    @patch('subprocess.run')
    def test_check_display_processes(self, mock_run, diagnostics):
        """Test display process detection."""
        # Mock successful pgrep for Xorg
        mock_run.return_value.returncode = 0
        mock_run.return_value.stdout = "1234\n5678"
        
        processes = diagnostics._check_display_processes()
        
        # Should detect at least one process (all patterns will match due to mock)
        assert len(processes) > 0
    
    def test_generate_recommendations_failed_initialization(
        self, 
        diagnostics, 
        sample_platform_info, 
        sample_dependency_status
    ):
        """Test recommendation generation for failed initialization."""
        failed_attempts = [
            InitializationAttempt(
                plugin_name="xcb",
                success=False,
                error_message="xcb-cursor library missing",
                timestamp=time.time()
            )
        ]
        
        recommendations = diagnostics._generate_recommendations(
            sample_platform_info,
            sample_dependency_status,
            failed_attempts
        )
        
        assert len(recommendations) > 0
        assert any('xcb' in rec.lower() for rec in recommendations)
        assert any('cursor' in rec.lower() for rec in recommendations)
    
    def test_generate_recommendations_headless_environment(self, diagnostics):
        """Test recommendation generation for headless environment."""
        headless_platform = PlatformInfo(
            display_server=DisplayServer.HEADLESS,
            desktop_environment=None,
            recommended_plugin="offscreen",
            fallback_plugins=["minimal"]
        )
        
        dependency_status = DependencyStatus(
            xcb_cursor_available=False,
            wayland_available=False,
            x11_available=False
        )
        
        recommendations = diagnostics._generate_recommendations(
            headless_platform,
            dependency_status,
            []
        )
        
        assert any('headless' in rec.lower() for rec in recommendations)
        assert any('gui dependencies' in rec.lower() for rec in recommendations)
    
    def test_get_x11_installation_instructions_ubuntu(self, diagnostics):
        """Test X11 installation instructions for Ubuntu."""
        instructions = diagnostics._get_x11_installation_instructions('ubuntu')
        
        assert len(instructions) > 0
        assert any('apt-get' in instruction for instruction in instructions)
        assert any('libx11-dev' in instruction for instruction in instructions)
        assert any('libxcb' in instruction for instruction in instructions)
    
    def test_get_x11_installation_instructions_fedora(self, diagnostics):
        """Test X11 installation instructions for Fedora."""
        instructions = diagnostics._get_x11_installation_instructions('fedora')
        
        assert len(instructions) > 0
        assert any('dnf' in instruction for instruction in instructions)
        assert any('libX11-devel' in instruction for instruction in instructions)
    
    def test_get_x11_installation_instructions_arch(self, diagnostics):
        """Test X11 installation instructions for Arch Linux."""
        instructions = diagnostics._get_x11_installation_instructions('arch')
        
        assert len(instructions) > 0
        assert any('pacman' in instruction for instruction in instructions)
        assert any('libx11' in instruction for instruction in instructions)
    
    def test_get_wayland_installation_instructions_ubuntu(self, diagnostics):
        """Test Wayland installation instructions for Ubuntu."""
        instructions = diagnostics._get_wayland_installation_instructions('ubuntu')
        
        assert len(instructions) > 0
        assert any('apt-get' in instruction for instruction in instructions)
        assert any('libwayland-dev' in instruction for instruction in instructions)
        assert any('libxkbcommon' in instruction for instruction in instructions)
    
    def test_get_qt_installation_instructions_ubuntu(self, diagnostics):
        """Test Qt installation instructions for Ubuntu."""
        instructions = diagnostics._get_qt_installation_instructions('ubuntu')
        
        assert len(instructions) > 0
        assert any('qt6' in instruction.lower() for instruction in instructions)
        assert any('pyqt6' in instruction.lower() for instruction in instructions)
        assert any('apt-get' in instruction for instruction in instructions)
    
    def test_get_error_specific_guidance_xcb(self, diagnostics):
        """Test error-specific guidance for XCB errors."""
        error = Exception("xcb cursor library not found")
        context = {}
        
        guidance = diagnostics._get_error_specific_guidance(error, context)
        
        assert len(guidance) > 0
        assert any('xcb' in step.lower() for step in guidance)
        assert any('cursor' in step.lower() for step in guidance)
    
    def test_get_error_specific_guidance_wayland(self, diagnostics):
        """Test error-specific guidance for Wayland errors."""
        error = Exception("wayland display not available")
        context = {}
        
        guidance = diagnostics._get_error_specific_guidance(error, context)
        
        assert len(guidance) > 0
        assert any('wayland' in step.lower() for step in guidance)
        assert any('WAYLAND_DISPLAY' in step for step in guidance)
    
    def test_get_error_specific_guidance_plugin(self, diagnostics):
        """Test error-specific guidance for plugin errors."""
        error = Exception("platform plugin could not be loaded")
        context = {}
        
        guidance = diagnostics._get_error_specific_guidance(error, context)
        
        assert len(guidance) > 0
        assert any('plugin' in step.lower() for step in guidance)
        assert any('QT_DEBUG_PLUGINS' in step for step in guidance)
    
    def test_get_general_troubleshooting_guidance(self, diagnostics):
        """Test general troubleshooting guidance."""
        guidance = diagnostics._get_general_troubleshooting_guidance()
        
        assert len(guidance) > 0
        assert any('diagnostics' in step.lower() for step in guidance)
        assert any('headless' in step.lower() for step in guidance)
        assert any('logs' in step.lower() for step in guidance)
    
    def test_system_info_caching(self, diagnostics):
        """Test that system information is cached properly."""
        with patch.object(diagnostics, '_detect_distribution') as mock_detect:
            mock_detect.return_value = {'name': 'Test', 'version': '1.0', 'id': 'test'}
            
            # First call should populate cache
            info1 = diagnostics._collect_system_information()
            
            # Second call should use cache
            info2 = diagnostics._collect_system_information()
            
            assert info1 is info2  # Same object reference
            assert mock_detect.call_count == 1  # Only called once


class TestMockPlatformDiagnostics:
    """Test cases for MockPlatformDiagnostics class."""
    
    @pytest.fixture
    def mock_diagnostics(self):
        """Create MockPlatformDiagnostics instance for testing."""
        return MockPlatformDiagnostics(
            mock_recommendations=["Test recommendation"],
            mock_instructions=["Test instruction"],
            mock_error_message="Test error message"
        )
    
    @pytest.fixture
    def sample_platform_info(self):
        """Create sample platform information for testing."""
        return PlatformInfo(
            display_server=DisplayServer.X11,
            desktop_environment="test"
        )
    
    @pytest.fixture
    def sample_dependency_status(self):
        """Create sample dependency status for testing."""
        return DependencyStatus()
    
    def test_generate_diagnostic_report(
        self, 
        mock_diagnostics, 
        sample_platform_info, 
        sample_dependency_status
    ):
        """Test mock diagnostic report generation."""
        report = mock_diagnostics.generate_diagnostic_report(
            sample_platform_info,
            sample_dependency_status,
            []
        )
        
        assert isinstance(report, DiagnosticReport)
        assert report.platform_info == sample_platform_info
        assert report.dependency_status == sample_dependency_status
        assert report.recommendations == ["Test recommendation"]
        assert report.installation_instructions == ["Test instruction"]
        assert report.system_info == {'mock': True}
    
    def test_get_installation_instructions(self, mock_diagnostics):
        """Test mock installation instructions."""
        instructions = mock_diagnostics.get_installation_instructions(DisplayServer.X11)
        
        assert instructions == ["Test instruction"]
    
    def test_format_error_message(self, mock_diagnostics):
        """Test mock error message formatting."""
        error = Exception("Test error")
        context = {"test": "context"}
        
        formatted_message = mock_diagnostics.format_error_message(error, context)
        
        assert formatted_message == "Test error message"


@pytest.mark.integration
class TestPlatformDiagnosticsIntegration:
    """Integration tests for platform diagnostics functionality."""
    
    def test_full_diagnostic_workflow(self):
        """Test complete diagnostic workflow."""
        diagnostics = LinuxPlatformDiagnostics()
        
        # Create test data
        platform_info = PlatformInfo(
            display_server=DisplayServer.X11,
            desktop_environment="gnome",
            recommended_plugin="xcb",
            fallback_plugins=["wayland"]
        )
        
        dependency_status = DependencyStatus(
            xcb_cursor_available=False,
            wayland_available=True,
            x11_available=True,
            missing_packages=["libxcb-cursor0-dev"]
        )
        
        initialization_attempts = [
            InitializationAttempt(
                plugin_name="xcb",
                success=False,
                error_message="xcb-cursor not found"
            )
        ]
        
        # Generate diagnostic report
        report = diagnostics.generate_diagnostic_report(
            platform_info,
            dependency_status,
            initialization_attempts
        )
        
        # Verify report completeness
        assert report.platform_info == platform_info
        assert report.dependency_status == dependency_status
        assert report.initialization_attempts == initialization_attempts
        assert len(report.recommendations) > 0
        assert len(report.installation_instructions) > 0
        assert report.system_info is not None
        assert report.generated_timestamp is not None
        
        # Test compatibility summary
        summary = diagnostics.generate_platform_compatibility_summary(
            platform_info,
            dependency_status
        )
        
        assert "Platform Detection Summary" in summary
        assert "Dependency Status" in summary
        assert "Missing Packages" in summary
        
        # Test error formatting
        error = GuiInitializationError("Test GUI error")
        context = {"plugin": "xcb", "display": "x11"}
        
        formatted_error = diagnostics.format_error_message(error, context)
        
        assert "GUI Initialization Error" in formatted_error
        assert "Test GUI error" in formatted_error
        assert "Context Information" in formatted_error
    
    def test_cross_platform_instructions(self):
        """Test installation instructions for different platforms."""
        diagnostics = LinuxPlatformDiagnostics()
        
        # Test different display servers
        for display_server in [DisplayServer.X11, DisplayServer.WAYLAND, DisplayServer.HEADLESS]:
            with patch.object(diagnostics, '_detect_distribution') as mock_detect:
                mock_detect.return_value = {'name': 'Ubuntu', 'version': '22.04', 'id': 'ubuntu'}
                
                instructions = diagnostics.get_installation_instructions(display_server)
                
                assert len(instructions) > 0
                assert isinstance(instructions, list)
                assert all(isinstance(instruction, str) for instruction in instructions)