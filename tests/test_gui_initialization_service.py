"""
Unit tests for GUI initialization service.

Tests the GuiInitializationService class functionality including QApplication
creation with platform plugin fallback, initialization attempt tracking,
and integration with InterpretationApp.
"""

import asyncio
import pytest
import sys
import time
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from typing import Optional, List

# Import the classes we're testing
from src.gui.initialization_service import GuiInitializationService
from src.gui.platform_compatibility import PlatformCompatibilityManager
from src.gui.platform_models import (
    GuiInitResult,
    InitializationAttempt,
    PlatformInfo,
    DependencyStatus,
    DiagnosticReport,
    DisplayServer,
    PlatformPlugin
)
from src.gui.app import InterpretationApp
from src.config.schemas import ApplicationConfig, GuiConfig
from src.config.error_handling import GuiInitializationError


class TestGuiInitializationService:
    """Test cases for GuiInitializationService class."""
    
    @pytest.fixture
    def mock_platform_manager(self):
        """Create a mock platform compatibility manager."""
        manager = Mock(spec=PlatformCompatibilityManager)
        manager.config = ApplicationConfig()
        manager.gui_config = GuiConfig()
        manager.detected_platform = PlatformInfo(DisplayServer.X11)
        manager.dependency_status = DependencyStatus(xcb_cursor_available=True)
        
        # Mock async methods
        manager.detect_platform = AsyncMock(return_value=manager.detected_platform)
        manager.validate_dependencies = AsyncMock(return_value=manager.dependency_status)
        manager.configure_qt_platform = AsyncMock(return_value=True)
        manager.get_fallback_plugins = Mock(return_value=['xcb', 'wayland', 'offscreen'])
        manager.get_diagnostic_report = Mock(return_value=DiagnosticReport(
            platform_info=manager.detected_platform,
            dependency_status=manager.dependency_status
        ))
        manager.cleanup_configuration = Mock()
        
        return manager
    
    @pytest.fixture
    def gui_service(self, mock_platform_manager):
        """Create GUI initialization service with mocked dependencies."""
        return GuiInitializationService(mock_platform_manager)
    
    @pytest.fixture
    def app_config(self):
        """Create application configuration for testing."""
        config = ApplicationConfig()
        config.gui = GuiConfig(
            enable_fallback=True,
            initialization_retries=2,
            platform_detection_timeout=1.0
        )
        return config
    
    def test_initialization(self, mock_platform_manager):
        """Test GUI initialization service creation."""
        service = GuiInitializationService(mock_platform_manager)
        
        assert service.platform_manager == mock_platform_manager
        assert service.config == mock_platform_manager.config
        assert service.gui_config == mock_platform_manager.gui_config
        assert service.initialization_attempts == []
        assert service.current_application is None
        assert service.current_interpretation_app is None
        assert service.max_retries == mock_platform_manager.gui_config.initialization_retries
    
    @pytest.mark.asyncio
    async def test_initialize_gui_success(self, gui_service, app_config):
        """Test successful GUI initialization."""
        # Mock QApplication creation
        with patch('src.gui.initialization_service.QApplication') as mock_qapp_class:
            mock_app = Mock()
            mock_qapp_class.instance.return_value = None  # No existing instance
            mock_qapp_class.return_value = mock_app
            mock_app.applicationName.return_value = "Test App"
            mock_app.processEvents.return_value = None
            
            # Mock InterpretationApp creation
            with patch('src.gui.initialization_service.InterpretationApp') as mock_interp_class:
                mock_interp_app = Mock()
                mock_interp_class.return_value = mock_interp_app
                mock_interp_app.setup_application = Mock()
                
                result = await gui_service.initialize_gui(app_config)
                
                assert result.success is True
                assert result.plugin_used == 'xcb'  # First plugin in fallback order
                assert result.application == mock_app
                assert result.attempts_made >= 1
                assert result.initialization_time is not None
                assert len(gui_service.initialization_attempts) >= 1
    
    @pytest.mark.asyncio
    async def test_initialize_gui_no_plugins(self, gui_service, app_config):
        """Test GUI initialization when no plugins are available."""
        # Mock no plugins available
        gui_service.platform_manager.get_fallback_plugins.return_value = []
        
        result = await gui_service.initialize_gui(app_config)
        
        assert result.success is False
        assert "No Qt platform plugins available" in result.error_message
        assert result.diagnostic_info is not None
        assert result.initialization_time is not None
    
    @pytest.mark.asyncio
    async def test_initialize_gui_all_plugins_fail(self, gui_service, app_config):
        """Test GUI initialization when all plugins fail."""
        # Mock QApplication creation to always fail
        with patch('src.gui.initialization_service.QApplication') as mock_qapp_class:
            mock_qapp_class.instance.return_value = None
            mock_qapp_class.side_effect = Exception("Qt initialization failed")
            
            result = await gui_service.initialize_gui(app_config)
            
            assert result.success is False
            assert "All Qt platform plugins failed" in result.error_message
            assert result.attempts_made > 0
            assert len(gui_service.initialization_attempts) > 0
    
    @pytest.mark.asyncio
    async def test_try_platform_plugin_success(self, gui_service):
        """Test successful platform plugin initialization."""
        with patch('src.gui.initialization_service.QApplication') as mock_qapp_class:
            mock_app = Mock()
            mock_qapp_class.instance.return_value = None
            mock_qapp_class.return_value = mock_app
            mock_app.applicationName.return_value = "Test App"
            mock_app.processEvents.return_value = None
            
            success = await gui_service.try_platform_plugin('xcb')
            
            assert success is True
            assert gui_service.current_application == mock_app
            assert len(gui_service.initialization_attempts) == 1
            assert gui_service.initialization_attempts[0].success is True
            assert gui_service.initialization_attempts[0].plugin_name == 'xcb'
    
    @pytest.mark.asyncio
    async def test_try_platform_plugin_failure(self, gui_service):
        """Test failed platform plugin initialization."""
        with patch('src.gui.initialization_service.QApplication') as mock_qapp_class:
            mock_qapp_class.instance.return_value = None
            mock_qapp_class.side_effect = Exception("Plugin failed")
            
            success = await gui_service.try_platform_plugin('xcb')
            
            assert success is False
            assert gui_service.current_application is None
            assert len(gui_service.initialization_attempts) == 1
            assert gui_service.initialization_attempts[0].success is False
            assert gui_service.initialization_attempts[0].error_message == "Failed to create QApplication"
    
    def test_create_application_with_fallback_existing_app(self, gui_service):
        """Test fallback application creation when QApplication already exists."""
        with patch('src.gui.initialization_service.QApplication') as mock_qapp_class:
            mock_existing_app = Mock()
            mock_qapp_class.instance.return_value = mock_existing_app
            
            result = gui_service.create_application_with_fallback()
            
            assert result == mock_existing_app
            assert gui_service.current_application == mock_existing_app
    
    def test_create_application_with_fallback_success(self, gui_service):
        """Test successful fallback application creation."""
        with patch('src.gui.initialization_service.QApplication') as mock_qapp_class:
            mock_app = Mock()
            mock_qapp_class.instance.return_value = None
            mock_qapp_class.return_value = mock_app
            
            result = gui_service.create_application_with_fallback()
            
            assert result == mock_app
            assert gui_service.current_application == mock_app
    
    def test_create_application_with_fallback_no_plugins(self, gui_service):
        """Test fallback application creation when no plugins available."""
        gui_service.platform_manager.get_fallback_plugins.return_value = []
        
        result = gui_service.create_application_with_fallback()
        
        assert result is None
        assert gui_service.current_application is None
    
    def test_create_application_with_fallback_all_fail(self, gui_service):
        """Test fallback application creation when all plugins fail."""
        with patch('src.gui.initialization_service.QApplication') as mock_qapp_class:
            mock_qapp_class.instance.return_value = None
            mock_qapp_class.side_effect = Exception("All plugins failed")
            
            result = gui_service.create_application_with_fallback()
            
            assert result is None
            assert gui_service.current_application is None
    
    @pytest.mark.asyncio
    async def test_create_interpretation_app_success(self, gui_service, app_config):
        """Test successful InterpretationApp creation."""
        # Set up current application
        mock_app = Mock()
        gui_service.current_application = mock_app
        
        with patch('src.gui.initialization_service.InterpretationApp') as mock_interp_class:
            mock_interp_app = Mock()
            mock_interp_class.return_value = mock_interp_app
            mock_interp_app.setup_application = Mock()
            
            with patch('src.gui.initialization_service.QTimer') as mock_timer_class:
                mock_timer = Mock()
                mock_timer_class.return_value = mock_timer
                
                with patch('signal.signal') as mock_signal:
                    result = await gui_service.create_interpretation_app(app_config)
                    
                    assert result == mock_interp_app
                    assert gui_service.current_interpretation_app == mock_interp_app
                    
                    # Test that the enhanced setup method works
                    enhanced_setup = mock_interp_app.setup_application
                    app_result = enhanced_setup()
                    assert app_result == mock_app
    
    @pytest.mark.asyncio
    async def test_create_interpretation_app_no_gui(self, gui_service, app_config):
        """Test InterpretationApp creation when GUI initialization fails."""
        gui_service.current_application = None
        
        # Mock failed GUI initialization
        with patch.object(gui_service, 'initialize_gui') as mock_init:
            mock_init.return_value = GuiInitResult(success=False, error_message="GUI failed")
            
            result = await gui_service.create_interpretation_app(app_config)
            
            assert result is None
            assert gui_service.current_interpretation_app is None
    
    def test_get_initialization_summary(self, gui_service):
        """Test initialization summary generation."""
        # Add some test attempts
        gui_service.initialization_attempts = [
            InitializationAttempt(plugin_name='xcb', success=True, timestamp=time.time()),
            InitializationAttempt(plugin_name='wayland', success=False, 
                                error_message='Failed', timestamp=time.time())
        ]
        
        # Set current application
        gui_service.current_application = Mock()
        gui_service.current_interpretation_app = Mock()
        
        summary = gui_service.get_initialization_summary()
        
        assert summary['total_attempts'] == 2
        assert summary['successful_attempts'] == 1
        assert summary['failed_attempts'] == 1
        assert summary['current_plugin'] == 'xcb'
        assert summary['has_application'] is True
        assert summary['has_interpretation_app'] is True
        assert len(summary['attempts_detail']) == 2
    
    def test_cleanup(self, gui_service):
        """Test cleanup of GUI initialization service."""
        # Set up some state to clean up
        mock_app = Mock()
        mock_interp_app = Mock()
        gui_service.current_application = mock_app
        gui_service.current_interpretation_app = mock_interp_app
        gui_service.initialization_attempts = [
            InitializationAttempt(plugin_name='xcb', success=True)
        ]
        
        gui_service.cleanup()
        
        # Verify cleanup
        mock_app.quit.assert_called_once()
        gui_service.platform_manager.cleanup_configuration.assert_called_once()
        assert gui_service.current_application is None
        assert gui_service.current_interpretation_app is None
        assert gui_service.initialization_attempts == []
    
    def test_cleanup_with_app_error(self, gui_service):
        """Test cleanup when QApplication.quit() raises an exception."""
        mock_app = Mock()
        mock_app.quit.side_effect = Exception("Quit failed")
        gui_service.current_application = mock_app
        
        # Should not raise exception
        gui_service.cleanup()
        
        assert gui_service.current_application is None
    
    @pytest.mark.asyncio
    async def test_ensure_platform_compatibility(self, gui_service):
        """Test platform compatibility setup."""
        # Reset platform manager state
        gui_service.platform_manager.detected_platform = None
        gui_service.platform_manager.dependency_status = None
        
        await gui_service._ensure_platform_compatibility()
        
        # Verify all setup methods were called
        gui_service.platform_manager.detect_platform.assert_called_once()
        gui_service.platform_manager.validate_dependencies.assert_called_once()
        gui_service.platform_manager.configure_qt_platform.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_ensure_platform_compatibility_with_error(self, gui_service):
        """Test platform compatibility setup with errors."""
        # Reset platform manager state to trigger detection
        gui_service.platform_manager.detected_platform = None
        gui_service.platform_manager.dependency_status = None
        gui_service.platform_manager.detect_platform.side_effect = Exception("Detection failed")
        
        # Should not raise exception, just log warning
        await gui_service._ensure_platform_compatibility()
        
        # Should still try other methods
        gui_service.platform_manager.detect_platform.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_try_plugin_with_retries_success_first_attempt(self, gui_service, app_config):
        """Test plugin retry logic with success on first attempt."""
        with patch.object(gui_service, 'try_platform_plugin') as mock_try:
            mock_try.return_value = True
            
            with patch.object(gui_service, 'create_interpretation_app') as mock_create:
                mock_create.return_value = Mock()
                
                result = await gui_service._try_plugin_with_retries('xcb', app_config)
                
                assert result.success is True
                assert result.plugin_used == 'xcb'
                assert result.attempts_made == 1
                mock_try.assert_called_once_with('xcb')
    
    @pytest.mark.asyncio
    async def test_try_plugin_with_retries_success_after_retry(self, gui_service, app_config):
        """Test plugin retry logic with success after retry."""
        with patch.object(gui_service, 'try_platform_plugin') as mock_try:
            # Fail first, succeed second
            mock_try.side_effect = [False, True]
            
            with patch.object(gui_service, 'create_interpretation_app') as mock_create:
                mock_create.return_value = Mock()
                
                # Speed up test by reducing retry delay
                gui_service.retry_delay = 0.01
                
                result = await gui_service._try_plugin_with_retries('xcb', app_config)
                
                assert result.success is True
                assert result.plugin_used == 'xcb'
                assert result.attempts_made == 2
                assert mock_try.call_count == 2
    
    @pytest.mark.asyncio
    async def test_try_plugin_with_retries_all_fail(self, gui_service, app_config):
        """Test plugin retry logic when all attempts fail."""
        with patch.object(gui_service, 'try_platform_plugin') as mock_try:
            mock_try.return_value = False
            
            # Add a mock attempt for error message
            gui_service.initialization_attempts.append(
                InitializationAttempt(plugin_name='xcb', success=False, 
                                    error_message='Test error')
            )
            
            # Speed up test
            gui_service.retry_delay = 0.01
            
            result = await gui_service._try_plugin_with_retries('xcb', app_config)
            
            assert result.success is False
            assert result.plugin_used == 'xcb'
            assert result.attempts_made == gui_service.max_retries + 1
            assert result.error_message == 'Test error'
    
    @pytest.mark.asyncio
    async def test_create_application_with_plugin_existing_app(self, gui_service):
        """Test creating application when one already exists."""
        with patch('src.gui.initialization_service.QApplication') as mock_qapp_class:
            mock_existing_app = Mock()
            mock_qapp_class.instance.return_value = mock_existing_app
            
            result = await gui_service._create_application_with_plugin('xcb')
            
            assert result == mock_existing_app
            # Should not create new application
            mock_qapp_class.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_create_application_with_plugin_new_app(self, gui_service):
        """Test creating new application."""
        with patch('src.gui.initialization_service.QApplication') as mock_qapp_class:
            mock_app = Mock()
            mock_qapp_class.instance.return_value = None
            mock_qapp_class.return_value = mock_app
            
            result = await gui_service._create_application_with_plugin('xcb')
            
            assert result == mock_app
            mock_qapp_class.assert_called_once_with(sys.argv)
    
    @pytest.mark.asyncio
    async def test_create_application_with_plugin_exception(self, gui_service):
        """Test creating application with exception."""
        with patch('src.gui.initialization_service.QApplication') as mock_qapp_class:
            mock_qapp_class.instance.return_value = None
            mock_qapp_class.side_effect = Exception("Creation failed")
            
            result = await gui_service._create_application_with_plugin('xcb')
            
            assert result is None
    
    @pytest.mark.asyncio
    async def test_test_application_success(self, gui_service):
        """Test application testing with successful app."""
        mock_app = Mock()
        mock_app.applicationName.return_value = "Test App"
        mock_app.processEvents.return_value = None
        
        result = await gui_service._test_application(mock_app)
        
        assert result is True
        mock_app.applicationName.assert_called_once()
        mock_app.processEvents.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_test_application_failure(self, gui_service):
        """Test application testing with failing app."""
        mock_app = Mock()
        mock_app.applicationName.side_effect = Exception("App test failed")
        
        result = await gui_service._test_application(mock_app)
        
        assert result is False
    
    @pytest.mark.asyncio
    async def test_cleanup_failed_attempt(self, gui_service):
        """Test cleanup of failed initialization attempt."""
        mock_app = Mock()
        gui_service.current_application = mock_app
        
        await gui_service._cleanup_failed_attempt()
        
        mock_app.quit.assert_called_once()
        assert gui_service.current_application is None
    
    @pytest.mark.asyncio
    async def test_cleanup_failed_attempt_with_error(self, gui_service):
        """Test cleanup of failed attempt when quit() raises exception."""
        mock_app = Mock()
        mock_app.quit.side_effect = Exception("Quit failed")
        gui_service.current_application = mock_app
        
        # Should not raise exception
        await gui_service._cleanup_failed_attempt()
        
        assert gui_service.current_application is None
    
    @pytest.mark.asyncio
    async def test_create_failure_result(self, gui_service):
        """Test creation of failure result with diagnostics."""
        start_time = time.time()
        
        # Add some test attempts
        gui_service.initialization_attempts = [
            InitializationAttempt(plugin_name='xcb', success=False)
        ]
        
        result = await gui_service._create_failure_result("Test error", start_time)
        
        assert result.success is False
        assert result.error_message == "Test error"
        assert result.attempts_made == 1
        assert result.fallback_attempted is False  # Only one attempt
        assert result.diagnostic_info is not None
        assert result.initialization_time is not None
        assert result.initialization_time >= 0
        
        # Verify diagnostic report includes attempts
        assert len(result.diagnostic_info.initialization_attempts) == 1


class TestGuiInitializationServiceIntegration:
    """Integration tests for GUI initialization service."""
    
    @pytest.fixture
    def real_platform_manager(self):
        """Create a real platform manager for integration testing."""
        config = ApplicationConfig()
        config.gui = GuiConfig(
            enable_fallback=True,
            initialization_retries=1,
            platform_detection_timeout=1.0
        )
        
        # Create real manager but mock its dependencies
        with patch('src.gui.platform_compatibility.LinuxPlatformDetector'):
            with patch('src.gui.platform_compatibility.QtDependencyValidator'):
                manager = PlatformCompatibilityManager(config)
                
                # Set up mock results
                manager.detected_platform = PlatformInfo(DisplayServer.X11)
                manager.dependency_status = DependencyStatus(xcb_cursor_available=True)
                
                return manager
    
    @pytest.mark.asyncio
    async def test_full_initialization_flow(self, real_platform_manager):
        """Test complete initialization flow with real components."""
        service = GuiInitializationService(real_platform_manager)
        config = ApplicationConfig()
        
        # Mock Qt components since we can't create real GUI in tests
        with patch('src.gui.initialization_service.QApplication') as mock_qapp_class:
            mock_app = Mock()
            mock_qapp_class.instance.return_value = None
            mock_qapp_class.return_value = mock_app
            mock_app.applicationName.return_value = "Test App"
            mock_app.processEvents.return_value = None
            
            with patch('src.gui.initialization_service.InterpretationApp') as mock_interp_class:
                mock_interp_app = Mock()
                mock_interp_class.return_value = mock_interp_app
                
                # Mock platform manager methods
                real_platform_manager.detect_platform = AsyncMock(
                    return_value=real_platform_manager.detected_platform
                )
                real_platform_manager.validate_dependencies = AsyncMock(
                    return_value=real_platform_manager.dependency_status
                )
                real_platform_manager.configure_qt_platform = AsyncMock(return_value=True)
                real_platform_manager.get_fallback_plugins = Mock(return_value=['xcb'])
                
                result = await service.initialize_gui(config)
                
                assert result.success is True
                assert result.plugin_used == 'xcb'
                assert result.application == mock_app
                assert service.current_application == mock_app
                
                # Test summary
                summary = service.get_initialization_summary()
                assert summary['total_attempts'] >= 1
                assert summary['successful_attempts'] >= 1
                assert summary['has_application'] is True
                
                # Test cleanup
                service.cleanup()
                assert service.current_application is None


if __name__ == '__main__':
    pytest.main([__file__])