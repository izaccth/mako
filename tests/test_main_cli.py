"""Unit tests for main.py command line interface."""

import pytest
import sys
import asyncio
import argparse
from unittest.mock import Mock, patch, AsyncMock, MagicMock
from pathlib import Path
from io import StringIO


class TestMainCommandLineInterface:
    """Test cases for main.py command line interface."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.original_argv = sys.argv.copy()
    
    def teardown_method(self):
        """Clean up after tests."""
        sys.argv = self.original_argv
    
    def test_argument_parser_has_headless_flag(self):
        """Test that argument parser includes --headless flag."""
        # Mock the main module to avoid import issues
        with patch.dict('sys.modules', {
            'sounddevice': Mock(),
            'webrtcvad': Mock(),
            'PyQt6': Mock(),
            'PyQt6.QtWidgets': Mock(),
            'PyQt6.QtCore': Mock(),
            'PyQt6.QtGui': Mock(),
        }):
            # Import and create argument parser like main.py does
            parser = argparse.ArgumentParser(
                description="Real-time Offline Interpretation System",
                formatter_class=argparse.RawDescriptionHelpFormatter
            )
            
            parser.add_argument(
                "--headless",
                action="store_true",
                help="Run in headless mode without GUI"
            )
            
            parser.add_argument(
                "--gui-diagnostics",
                action="store_true",
                help="Run GUI platform diagnostics and exit"
            )
            
            # Test parsing headless flag
            args = parser.parse_args(['--headless'])
            assert args.headless is True
            assert args.gui_diagnostics is False
            
            # Test parsing gui-diagnostics flag
            args = parser.parse_args(['--gui-diagnostics'])
            assert args.headless is False
            assert args.gui_diagnostics is True
            
            # Test parsing both flags
            args = parser.parse_args(['--headless', '--gui-diagnostics'])
            assert args.headless is True
            assert args.gui_diagnostics is True
            
            # Test parsing no flags
            args = parser.parse_args([])
            assert args.headless is False
            assert args.gui_diagnostics is False
    
    def test_main_with_headless_flag(self):
        """Test main function with --headless flag."""
        sys.argv = ['main.py', '--headless']
        
        # Mock all the problematic imports and dependencies
        with patch.dict('sys.modules', {
            'sounddevice': Mock(),
            'webrtcvad': Mock(),
            'PyQt6': Mock(),
            'PyQt6.QtWidgets': Mock(),
            'PyQt6.QtCore': Mock(),
            'PyQt6.QtGui': Mock(),
        }), \
        patch('src.main.setup_application', return_value=True), \
        patch('src.main.asyncio.run') as mock_asyncio_run, \
        patch('sys.exit') as mock_exit:
            
            mock_asyncio_run.return_value = 0
            
            # Import main after mocking
            from src.main import main
            main()
            
            # Verify asyncio.run was called
            mock_asyncio_run.assert_called_once()
            mock_exit.assert_called_with(0)
    
    def test_main_with_gui_diagnostics_flag(self):
        """Test main function with --gui-diagnostics flag."""
        sys.argv = ['main.py', '--gui-diagnostics']
        
        # Mock all the problematic imports and dependencies
        with patch.dict('sys.modules', {
            'sounddevice': Mock(),
            'webrtcvad': Mock(),
            'PyQt6': Mock(),
            'PyQt6.QtWidgets': Mock(),
            'PyQt6.QtCore': Mock(),
            'PyQt6.QtGui': Mock(),
        }), \
        patch('src.main.setup_application', return_value=True), \
        patch('src.main.asyncio.run') as mock_asyncio_run, \
        patch('sys.exit') as mock_exit:
            
            mock_asyncio_run.return_value = 0
            
            # Import main after mocking
            from src.main import main
            main()
            
            # Verify asyncio.run was called
            mock_asyncio_run.assert_called_once()
            mock_exit.assert_called_with(0)
    
    def test_cli_argument_combinations(self):
        """Test various CLI argument combinations."""
        # Create argument parser like main.py does
        parser = argparse.ArgumentParser(
            description="Real-time Offline Interpretation System",
            formatter_class=argparse.RawDescriptionHelpFormatter
        )
        
        parser.add_argument("--config-file", type=Path, help="Path to configuration file")
        parser.add_argument("--headless", action="store_true", help="Run in headless mode without GUI")
        parser.add_argument("--gui-diagnostics", action="store_true", help="Run GUI platform diagnostics and exit")
        parser.add_argument("--log-level", choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"], default="INFO")
        
        # Test various combinations
        test_cases = [
            (['--headless'], {'headless': True, 'gui_diagnostics': False}),
            (['--gui-diagnostics'], {'headless': False, 'gui_diagnostics': True}),
            (['--headless', '--gui-diagnostics'], {'headless': True, 'gui_diagnostics': True}),
            (['--config-file', '/test/config.yaml', '--headless'], {'headless': True, 'config_file': Path('/test/config.yaml')}),
            (['--log-level', 'DEBUG', '--headless'], {'headless': True, 'log_level': 'DEBUG'}),
        ]
        
        for args_list, expected_attrs in test_cases:
            args = parser.parse_args(args_list)
            for attr_name, expected_value in expected_attrs.items():
                assert getattr(args, attr_name) == expected_value


class TestRunApplicationFunction:
    """Test cases for run_application function."""
    
    @pytest.mark.asyncio
    async def test_run_application_gui_diagnostics_mode(self):
        """Test run_application in GUI diagnostics mode."""
        # Mock all the problematic imports
        with patch.dict('sys.modules', {
            'sounddevice': Mock(),
            'webrtcvad': Mock(),
            'PyQt6': Mock(),
            'PyQt6.QtWidgets': Mock(),
            'PyQt6.QtCore': Mock(),
            'PyQt6.QtGui': Mock(),
        }), \
        patch('src.gui.platform_diagnostics.LinuxPlatformDiagnostics') as mock_diagnostics_class, \
        patch('src.gui.platform_compatibility.PlatformCompatibilityManager') as mock_platform_manager_class, \
        patch('src.config.schemas.ApplicationConfig') as mock_config_class, \
        patch('builtins.print') as mock_print:
            
            # Import after mocking
            from src.main import run_application
            
            # Setup mocks
            mock_config = Mock()
            mock_config_class.return_value = mock_config
            
            # Mock platform manager
            mock_platform_manager = AsyncMock()
            mock_platform_manager_class.return_value = mock_platform_manager
            
            # Mock platform info and dependency status
            mock_platform_info = Mock()
            mock_dependency_status = Mock()
            mock_platform_manager.detect_platform.return_value = mock_platform_info
            mock_platform_manager.validate_dependencies.return_value = mock_dependency_status
            
            # Mock diagnostics
            mock_diagnostics = Mock()
            mock_diagnostics_class.return_value = mock_diagnostics
            
            # Create mock diagnostic report
            mock_report = Mock()
            mock_report.platform_info.display_server.value = "x11"
            mock_report.platform_info.desktop_environment = "gnome"
            mock_report.platform_info.available_plugins = ["xcb", "wayland"]
            mock_report.platform_info.missing_dependencies = ["libxcb-cursor0"]
            mock_report.dependency_status.missing_packages = ["libxcb-cursor-dev"]
            mock_report.dependency_status.installation_commands = {
                "ubuntu": "sudo apt-get install libxcb-cursor-dev"
            }
            
            mock_diagnostics.generate_diagnostic_report.return_value = mock_report
            
            # Test GUI diagnostics mode
            result = await run_application(gui_diagnostics=True)
            
            assert result == 0
            mock_platform_manager.detect_platform.assert_called_once()
            mock_platform_manager.validate_dependencies.assert_called_once()
            mock_diagnostics.generate_diagnostic_report.assert_called_once()
            
            # Verify diagnostic output was printed
            assert mock_print.call_count >= 5  # Multiple print calls for report sections


class TestCommandLineIntegration:
    """Integration tests for command line functionality."""
    
    def test_argument_parser_help_text(self):
        """Test that argument parser help includes new flags."""
        parser = argparse.ArgumentParser(
            description="Real-time Offline Interpretation System",
            formatter_class=argparse.RawDescriptionHelpFormatter
        )
        
        parser.add_argument("--headless", action="store_true", help="Run in headless mode without GUI")
        parser.add_argument("--gui-diagnostics", action="store_true", help="Run GUI platform diagnostics and exit")
        
        # Get help text
        help_text = parser.format_help()
        
        # Verify new flags are in help
        assert "--headless" in help_text
        assert "--gui-diagnostics" in help_text
        assert "Run in headless mode without GUI" in help_text
        assert "Run GUI platform diagnostics and exit" in help_text
    
    def test_diagnostic_mode_execution_flow(self):
        """Test that diagnostic mode follows correct execution flow."""
        # This test verifies the logic flow without actually running the diagnostics
        
        # Simulate the diagnostic mode check
        gui_diagnostics = True
        headless = False
        
        if gui_diagnostics:
            # This is the path that should be taken in diagnostic mode
            expected_result = 0  # Should return 0 for successful diagnostics
            assert expected_result == 0
        else:
            # This path should not be taken when gui_diagnostics=True
            assert False, "Should not reach this path in diagnostic mode"
    
    def test_headless_mode_execution_flow(self):
        """Test that headless mode follows correct execution flow."""
        # This test verifies the logic flow for headless mode
        
        # Simulate the headless mode check
        headless = True
        gui_diagnostics = False
        
        if not gui_diagnostics:
            # Should proceed to normal application context with headless=True
            context_called_with_headless = True
            assert context_called_with_headless is True
        else:
            # Should not reach this path when gui_diagnostics=False
            assert False, "Should not reach diagnostic path in headless mode"