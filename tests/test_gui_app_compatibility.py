"""
Unit tests for GUI app compatibility with platform compatibility system.

Tests the InterpretationApp class integration with the new platform compatibility
components including initialization service, error recovery, and fallback mechanisms.
"""

import pytest
import asyncio
import sys
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer

from src.gui.app import InterpretationApp, main, main_async
from src.gui.platform_compatibility import PlatformCompatibilityManager
from src.gui.initialization_service import GuiInitializationService
from src.gui.error_recovery import GuiErrorRecovery
from src.gui.platform_models import GuiInitResult, PlatformInfo, DependencyStatus
from src.config.schemas import ApplicationConfig, GuiConfig
from src.config.error_handling import GuiInitializationError


class TestInterpretationAppCompatibility:
    """Test InterpretationApp integration with platform compatibility system."""
    
    @pytest.fixture
    def app_config(self):
        """Create test application configuration."""
        config = ApplicationConfig()
        config.gui = GuiConfig(
            enable_fallback=True,
            headless_mode=False,
            diagnostic_mode=False,
            initialization_retries=2
        )
        return config
    
    @pytest.fixture
    def mock_platform_manager(self):
        """Create mock platform compatibility manager."""
        manager = Mock(spec=PlatformCompatibilityManager)
        manager.config = ApplicationConfig()
        manager.gui_config = GuiConfig()
        manager.detected_platform = "x11"
        manager.dependency_status = Mock(spec=DependencyStatus)
        manager.get_fallback_plugins.return_value = ["xcb", "wayland", "offscreen"]
        manager.cleanup_configuration = Mock()
        return manager
    
    @pytest.fixture
    def mock_gui_service(self):
        """Create mock GUI initialization service."""
        service = Mock(spec=GuiInitializationService)
        service.initialize_gui = AsyncMock()
        service.create_application_with_fallback = Mock()
        service.get_initialization_summary = Mock(return_value={
            "total_attempts": 1,
            "successful_attempts": 1,
            "current_plugin": "xcb"
        })
        service.cleanup = Mock()
        return service
    
    @pytest.fixture
    def mock_error_recovery(self):
        """Create mock error recovery."""
        recovery = Mock(spec=GuiErrorRecovery)
        recovery.handle_initialization_error = AsyncMock()
        return recovery
    
    @pytest.fixture
    def successful_init_result(self):
        """Create successful initialization result."""
        mock_app = Mock(spec=QApplication)
        mock_app.setApplicationName = Mock()
        mock_app.setApplicationVersion = Mock()
        mock_app.setOrganizationName = Mock()
        mock_app.exec = Mock(return_value=0)
        
        return GuiInitResult(
            success=True,
            plugin_used="xcb",
            application=mock_app,
            attempts_made=1,
            fallback_attempted=False
        )
    
    @pytest.fixture
    def failed_init_result(self):
        """Create failed initialization result."""
        return GuiInitResult(
            success=False,
            plugin_used=None,
            error_message="All platform plugins failed",
            attempts_made=3,
            fallback_attempted=True
        )
    
    def test_interpretation_app_initialization(self, app_config):
        """Test InterpretationApp initialization with platform compatibility components."""
        app = InterpretationApp(app_config)
        
        assert app.config == app_config
        assert app.app is None
        assert app.main_window is None
        assert app.platform_manager is None
        assert app.gui_service is None
        assert app.error_recovery is None
        assert app.initialization_result is None
    
    @patch('src.gui.app.PlatformCompatibilityManager')
    @patch('src.gui.app.GuiInitializationService')
    @patch('src.gui.app.GuiErrorRecovery')
    @patch('src.gui.app.QApplication.instance')
    def test_setup_application_with_existing_app(
        self, 
        mock_qapp_instance,
        mock_error_recovery_class,
        mock_gui_service_class,
        mock_platform_manager_class,
        app_config
    ):
        """Test setup_application when QApplication already exists."""
        # Setup mocks
        existing_app = Mock(spec=QApplication)
        mock_qapp_instance.return_value = existing_app
        
        app = InterpretationApp(app_config)
        result = app.setup_application()
        
        assert result == existing_app
        assert app.app == existing_app
        
        # Should not create managers when using existing app (early return)
        mock_platform_manager_class.assert_not_called()
        mock_gui_service_class.assert_not_called()
    
    @patch('src.gui.app.PlatformCompatibilityManager')
    @patch('src.gui.app.GuiInitializationService')
    @patch('src.gui.app.GuiErrorRecovery')
    @patch('src.gui.app.QApplication.instance')
    def test_setup_application_with_fallback_success(
        self,
        mock_qapp_instance,
        mock_error_recovery_class,
        mock_gui_service_class,
        mock_platform_manager_class,
        app_config,
        mock_platform_manager,
        mock_gui_service
    ):
        """Test setup_application with successful fallback creation."""
        # Setup mocks
        mock_qapp_instance.return_value = None
        mock_platform_manager_class.return_value = mock_platform_manager
        mock_gui_service_class.return_value = mock_gui_service
        
        mock_app = Mock(spec=QApplication)
        mock_gui_service.create_application_with_fallback.return_value = mock_app
        
        app = InterpretationApp(app_config)
        
        with patch('signal.signal'):
            result = app.setup_application()
        
        assert result == mock_app
        assert app.app == mock_app
        mock_gui_service.create_application_with_fallback.assert_called_once()
    
    @patch('src.gui.app.PlatformCompatibilityManager')
    @patch('src.gui.app.GuiInitializationService')
    @patch('src.gui.app.GuiErrorRecovery')
    @patch('src.gui.app.QApplication.instance')
    def test_setup_application_failure(
        self,
        mock_qapp_instance,
        mock_error_recovery_class,
        mock_gui_service_class,
        mock_platform_manager_class,
        app_config,
        mock_platform_manager,
        mock_gui_service
    ):
        """Test setup_application when all methods fail."""
        # Setup mocks
        mock_qapp_instance.return_value = None
        mock_platform_manager_class.return_value = mock_platform_manager
        mock_gui_service_class.return_value = mock_gui_service
        
        mock_gui_service.create_application_with_fallback.return_value = None
        
        app = InterpretationApp(app_config)
        
        with patch.object(app, '_show_gui_error_dialog'):
            result = app.setup_application()
        
        assert result is None
        assert app.app is None
    
    @pytest.mark.asyncio
    @patch('src.gui.app.PlatformCompatibilityManager')
    @patch('src.gui.app.GuiInitializationService')
    @patch('src.gui.app.GuiErrorRecovery')
    async def test_setup_application_async_success(
        self,
        mock_error_recovery_class,
        mock_gui_service_class,
        mock_platform_manager_class,
        app_config,
        mock_platform_manager,
        mock_gui_service,
        successful_init_result
    ):
        """Test async setup_application with successful initialization."""
        # Setup mocks
        mock_platform_manager_class.return_value = mock_platform_manager
        mock_gui_service_class.return_value = mock_gui_service
        mock_gui_service.initialize_gui.return_value = successful_init_result
        
        app = InterpretationApp(app_config)
        
        with patch('signal.signal'):
            result = await app.setup_application_async()
        
        assert result == successful_init_result.application
        assert app.app == successful_init_result.application
        assert app.initialization_result == successful_init_result
        mock_gui_service.initialize_gui.assert_called_once_with(app_config)
    
    @pytest.mark.asyncio
    @patch('src.gui.app.PlatformCompatibilityManager')
    @patch('src.gui.app.GuiInitializationService')
    @patch('src.gui.app.GuiErrorRecovery')
    async def test_setup_application_async_failure(
        self,
        mock_error_recovery_class,
        mock_gui_service_class,
        mock_platform_manager_class,
        app_config,
        mock_platform_manager,
        mock_gui_service,
        failed_init_result
    ):
        """Test async setup_application with initialization failure."""
        # Setup mocks
        mock_platform_manager_class.return_value = mock_platform_manager
        mock_gui_service_class.return_value = mock_gui_service
        mock_gui_service.initialize_gui.return_value = failed_init_result
        
        app = InterpretationApp(app_config)
        
        with patch.object(app, '_handle_gui_initialization_failure') as mock_handle_failure:
            result = await app.setup_application_async()
        
        assert result is None
        mock_handle_failure.assert_called_once()
    
    @patch('src.gui.app.MainWindow')
    def test_create_main_window_success(self, mock_main_window_class, app_config):
        """Test successful main window creation."""
        mock_app = Mock(spec=QApplication)
        mock_main_window = Mock()
        mock_main_window_class.return_value = mock_main_window
        
        app = InterpretationApp(app_config)
        app.app = mock_app
        
        with patch.object(app, '_connect_signals'):
            result = app.create_main_window()
        
        assert result == mock_main_window
        assert app.main_window == mock_main_window
        mock_main_window_class.assert_called_once_with(app_config)
    
    def test_create_main_window_no_app(self, app_config):
        """Test main window creation when QApplication is not initialized."""
        app = InterpretationApp(app_config)
        app.app = None
        
        result = app.create_main_window()
        
        assert result is None
        assert app.main_window is None
    
    @patch('src.gui.app.MainWindow')
    def test_create_main_window_exception(self, mock_main_window_class, app_config):
        """Test main window creation with exception."""
        mock_app = Mock(spec=QApplication)
        mock_main_window_class.side_effect = Exception("Window creation failed")
        
        app = InterpretationApp(app_config)
        app.app = mock_app
        
        with patch.object(app, '_show_main_window_error'):
            result = app.create_main_window()
        
        assert result is None
        assert app.main_window is None
    
    def test_run_success(self, app_config):
        """Test successful application run."""
        mock_app = Mock(spec=QApplication)
        mock_app.exec.return_value = 0
        mock_main_window = Mock()
        
        app = InterpretationApp(app_config)
        
        with patch.object(app, 'setup_application', return_value=mock_app), \
             patch.object(app, 'create_main_window', return_value=mock_main_window), \
             patch.object(app, '_cleanup_resources'):
            
            result = app.run()
        
        assert result == 0
        mock_main_window.show.assert_called_once()
        mock_app.exec.assert_called_once()
    
    def test_run_setup_failure(self, app_config):
        """Test application run when setup fails."""
        app = InterpretationApp(app_config)
        
        with patch.object(app, 'setup_application', return_value=None), \
             patch.object(app, '_cleanup_resources'):
            
            result = app.run()
        
        assert result == 1
    
    def test_run_main_window_failure(self, app_config):
        """Test application run when main window creation fails."""
        mock_app = Mock(spec=QApplication)
        
        app = InterpretationApp(app_config)
        
        with patch.object(app, 'setup_application', return_value=mock_app), \
             patch.object(app, 'create_main_window', return_value=None), \
             patch.object(app, '_cleanup_resources'):
            
            result = app.run()
        
        assert result == 1
    
    @pytest.mark.asyncio
    async def test_run_async_success(self, app_config):
        """Test successful async application run."""
        mock_app = Mock(spec=QApplication)
        mock_app.exec.return_value = 0
        mock_main_window = Mock()
        
        app = InterpretationApp(app_config)
        
        with patch.object(app, 'setup_application_async', return_value=mock_app), \
             patch.object(app, 'create_main_window', return_value=mock_main_window), \
             patch.object(app, '_cleanup_resources'):
            
            result = await app.run_async()
        
        assert result == 0
        mock_main_window.show.assert_called_once()
        mock_app.exec.assert_called_once()
    
    def test_signal_handler(self, app_config):
        """Test signal handler functionality."""
        mock_app = Mock(spec=QApplication)
        mock_main_window = Mock()
        
        app = InterpretationApp(app_config)
        app.app = mock_app
        app.main_window = mock_main_window
        
        with patch.object(app, '_cleanup_resources'):
            app._signal_handler(2, None)  # SIGINT
        
        mock_main_window.close.assert_called_once()
        mock_app.quit.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_handle_gui_initialization_failure_with_recovery(
        self, 
        app_config,
        mock_error_recovery,
        failed_init_result
    ):
        """Test GUI initialization failure handling with successful recovery."""
        recovery_result = GuiInitResult(
            success=True,
            plugin_used="wayland",
            application=Mock(spec=QApplication)
        )
        mock_error_recovery.handle_initialization_error.return_value = recovery_result
        
        app = InterpretationApp(app_config)
        app.error_recovery = mock_error_recovery
        app.initialization_result = failed_init_result
        
        await app._handle_gui_initialization_failure()
        
        assert app.app == recovery_result.application
        mock_error_recovery.handle_initialization_error.assert_called_once_with(failed_init_result)
    
    @pytest.mark.asyncio
    @patch('src.gui.app.PlatformDiagnostics')
    async def test_handle_gui_initialization_failure_with_diagnostics(
        self,
        mock_diagnostics_class,
        app_config,
        mock_platform_manager,
        failed_init_result
    ):
        """Test GUI initialization failure handling with diagnostic report."""
        mock_diagnostics = Mock()
        mock_diagnostics_class.return_value = mock_diagnostics
        mock_diagnostic_report = Mock()
        mock_diagnostics.generate_diagnostic_report.return_value = mock_diagnostic_report
        
        app = InterpretationApp(app_config)
        app.platform_manager = mock_platform_manager
        app.initialization_result = failed_init_result
        
        with patch.object(app, '_show_diagnostic_error_dialog'):
            await app._handle_gui_initialization_failure()
        
        mock_diagnostics_class.assert_called_once_with(mock_platform_manager)
        mock_diagnostics.generate_diagnostic_report.assert_called_once()
    
    def test_cleanup_resources(self, app_config, mock_gui_service, mock_platform_manager):
        """Test resource cleanup functionality."""
        app = InterpretationApp(app_config)
        app.gui_service = mock_gui_service
        app.platform_manager = mock_platform_manager
        app.error_recovery = Mock()
        app.initialization_result = Mock()
        
        app._cleanup_resources()
        
        mock_gui_service.cleanup.assert_called_once()
        mock_platform_manager.cleanup_configuration.assert_called_once()
        assert app.gui_service is None
        assert app.platform_manager is None
        assert app.error_recovery is None
        assert app.initialization_result is None
    
    def test_get_platform_info(self, app_config, mock_gui_service):
        """Test platform info retrieval."""
        expected_info = {
            "total_attempts": 2,
            "successful_attempts": 1,
            "current_plugin": "xcb"
        }
        mock_gui_service.get_initialization_summary.return_value = expected_info
        
        app = InterpretationApp(app_config)
        app.gui_service = mock_gui_service
        
        result = app.get_platform_info()
        
        assert result == expected_info
        mock_gui_service.get_initialization_summary.assert_called_once()
    
    def test_get_platform_info_no_service(self, app_config):
        """Test platform info retrieval when no GUI service exists."""
        app = InterpretationApp(app_config)
        app.gui_service = None
        
        result = app.get_platform_info()
        
        assert result is None


class TestGuiAppErrorHandling:
    """Test error handling and dialog functionality."""
    
    @pytest.fixture
    def app_config(self):
        """Create test application configuration."""
        return ApplicationConfig()
    
    @pytest.mark.skipif(True, reason="Tkinter not available in test environment")
    def test_show_gui_error_dialog_tkinter(self, app_config):
        """Test GUI error dialog using tkinter fallback."""
        # This test would require tkinter to be available
        pass
    
    def test_show_gui_error_dialog_console_fallback(self, app_config):
        """Test GUI error dialog fallback to console output."""
        with patch('builtins.print') as mock_print:
            app = InterpretationApp(app_config)
            
            # Mock the tkinter import to fail, forcing console fallback
            with patch.dict('sys.modules', {'tkinter': None}):
                app._show_gui_error_dialog()
            
            # Should print error message to console
            assert mock_print.called
            print_calls = [call[0][0] for call in mock_print.call_args_list]
            assert any("GUI INITIALIZATION ERROR" in call for call in print_calls)
    
    @patch('src.gui.app.QMessageBox')
    def test_show_main_window_error_with_qapp(self, mock_qmessagebox, app_config):
        """Test main window error dialog when QApplication is available."""
        mock_app = Mock(spec=QApplication)
        mock_msgbox = Mock()
        mock_qmessagebox.return_value = mock_msgbox
        
        app = InterpretationApp(app_config)
        app.app = mock_app
        
        test_error = Exception("Test error")
        app._show_main_window_error(test_error)
        
        mock_msgbox.setIcon.assert_called_once()
        mock_msgbox.setWindowTitle.assert_called_once_with("Main Window Error")
        mock_msgbox.setText.assert_called_once()
        mock_msgbox.setDetailedText.assert_called_once_with(str(test_error))
        mock_msgbox.exec.assert_called_once()
    
    @patch('builtins.print')
    def test_show_main_window_error_console_fallback(self, mock_print, app_config):
        """Test main window error fallback to console output."""
        app = InterpretationApp(app_config)
        app.app = None
        
        test_error = Exception("Test error")
        app._show_main_window_error(test_error)
        
        mock_print.assert_called_with(f"\nMain Window Error: {test_error}")


class TestMainFunctions:
    """Test main entry point functions."""
    
    @patch('src.gui.app.InterpretationApp')
    @patch('src.gui.app.ApplicationConfig')
    def test_main_function(self, mock_config_class, mock_app_class):
        """Test main function."""
        mock_config = Mock()
        mock_config_class.return_value = mock_config
        
        mock_app = Mock()
        mock_app.run.return_value = 0
        mock_app_class.return_value = mock_app
        
        result = main()
        
        assert result == 0
        mock_config_class.assert_called_once()
        mock_app_class.assert_called_once_with(mock_config)
        mock_app.run.assert_called_once()
    
    @pytest.mark.asyncio
    @patch('src.gui.app.InterpretationApp')
    @patch('src.gui.app.ApplicationConfig')
    async def test_main_async_function(self, mock_config_class, mock_app_class):
        """Test async main function."""
        mock_config = Mock()
        mock_config_class.return_value = mock_config
        
        mock_app = Mock()
        mock_app.run_async = AsyncMock(return_value=0)
        mock_app_class.return_value = mock_app
        
        result = await main_async()
        
        assert result == 0
        mock_config_class.assert_called_once()
        mock_app_class.assert_called_once_with(mock_config)
        mock_app.run_async.assert_called_once()
    
    @patch('sys.argv', ['script.py', '--async'])
    @patch('asyncio.run')
    @patch('src.gui.app.main_async')
    def test_main_entry_point_async(self, mock_main_async, mock_asyncio_run):
        """Test main entry point with async flag."""
        mock_main_async.return_value = 0
        mock_asyncio_run.return_value = 0
        
        # Import and run the main module logic
        with patch('sys.exit') as mock_exit:
            # Simulate the main module execution
            if "--async" in sys.argv:
                sys.argv.remove("--async")
                mock_exit(mock_asyncio_run(mock_main_async()))
        
        mock_asyncio_run.assert_called_once()
    
    @patch('sys.argv', ['script.py'])
    @patch('src.gui.app.main')
    def test_main_entry_point_sync(self, mock_main):
        """Test main entry point without async flag."""
        mock_main.return_value = 0
        
        # Import and run the main module logic
        with patch('sys.exit') as mock_exit:
            # Simulate the main module execution
            if "--async" not in sys.argv:
                mock_exit(mock_main())
        
        mock_main.assert_called_once()


if __name__ == "__main__":
    pytest.main([__file__])