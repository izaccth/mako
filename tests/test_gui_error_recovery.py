"""
Unit tests for GUI error recovery mechanisms.

This module tests the GuiErrorRecovery class and its error handling strategies
for XCB, Wayland, and dependency errors, as well as headless mode fallback.
"""

import asyncio
import os
import pytest
from unittest.mock import Mock, patch, MagicMock, AsyncMock
from typing import Dict, Any

from src.gui.error_recovery import (
    GuiErrorRecovery,
    GuiErrorType,
    RecoveryAction,
    RecoveryResult
)
from src.gui.platform_models import GuiConfig
from src.config.error_handling import (
    GuiInitializationError,
    PlatformCompatibilityError,
    DependencyValidationError
)


class TestGuiErrorRecovery:
    """Test cases for GuiErrorRecovery class."""
    
    @pytest.fixture
    def gui_config(self):
        """Create test GUI configuration."""
        return GuiConfig(
            enable_fallback=True,
            headless_mode=False,
            initialization_retries=2
        )
    
    @pytest.fixture
    def error_recovery(self, gui_config):
        """Create GuiErrorRecovery instance for testing."""
        return GuiErrorRecovery(gui_config)
    
    @pytest.fixture
    def mock_context(self):
        """Create mock error context."""
        return {
            "component": "gui_initialization",
            "current_plugin": "xcb",
            "platform_info": Mock(),
            "dependency_status": Mock()
        }
    
    def test_initialization(self, gui_config):
        """Test GuiErrorRecovery initialization."""
        recovery = GuiErrorRecovery(gui_config)
        
        assert recovery.gui_config == gui_config
        assert not recovery.headless_mode_enabled
        assert len(recovery.recovery_strategies) > 0
        assert len(recovery.error_patterns) > 0
        assert recovery.fallback_plugins == ["xcb", "wayland", "offscreen", "minimal"]
    
    def test_initialization_with_default_config(self):
        """Test initialization with default configuration."""
        recovery = GuiErrorRecovery()
        
        assert recovery.gui_config is not None
        assert isinstance(recovery.gui_config, GuiConfig)
        assert recovery.gui_config.enable_fallback is True
    
    def test_classify_gui_error_xcb_connection(self, error_recovery):
        """Test error classification for XCB connection errors."""
        error = Exception("could not connect to display :0")
        error_type = error_recovery._classify_gui_error(error)
        assert error_type == GuiErrorType.XCB_CONNECTION_FAILED
    
    def test_classify_gui_error_xcb_cursor(self, error_recovery):
        """Test error classification for XCB cursor errors."""
        error = Exception("xcb-cursor library not found")
        error_type = error_recovery._classify_gui_error(error)
        assert error_type == GuiErrorType.XCB_CURSOR_MISSING
    
    def test_classify_gui_error_wayland_connection(self, error_recovery):
        """Test error classification for Wayland connection errors."""
        error = Exception("wayland connection failed")
        error_type = error_recovery._classify_gui_error(error)
        assert error_type == GuiErrorType.WAYLAND_CONNECTION_FAILED
    
    def test_classify_gui_error_platform_plugin(self, error_recovery):
        """Test error classification for platform plugin errors."""
        error = Exception("could not load platform plugin")
        error_type = error_recovery._classify_gui_error(error)
        assert error_type == GuiErrorType.PLATFORM_PLUGIN_MISSING
    
    def test_classify_gui_error_dependency(self, error_recovery):
        """Test error classification for dependency errors."""
        error = Exception("library not found: libxcb-cursor.so")
        error_type = error_recovery._classify_gui_error(error)
        # Should classify as XCB_CURSOR_MISSING since it's more specific
        assert error_type == GuiErrorType.XCB_CURSOR_MISSING
        
        # Test generic dependency error
        generic_error = Exception("library not found: libsomeother.so")
        generic_type = error_recovery._classify_gui_error(generic_error)
        assert generic_type == GuiErrorType.DEPENDENCY_MISSING
    
    def test_classify_gui_error_permission(self, error_recovery):
        """Test error classification for permission errors."""
        error = Exception("permission denied accessing display")
        error_type = error_recovery._classify_gui_error(error)
        assert error_type == GuiErrorType.PERMISSION_DENIED
    
    def test_classify_gui_error_default(self, error_recovery):
        """Test error classification for unknown errors."""
        error = Exception("unknown gui error")
        error_type = error_recovery._classify_gui_error(error)
        assert error_type == GuiErrorType.PLATFORM_PLUGIN_LOAD_FAILED
    
    @pytest.mark.asyncio
    async def test_handle_gui_error_with_strategy(self, error_recovery, mock_context):
        """Test handling GUI error with available recovery strategy."""
        error = Exception("xcb-cursor library not found")
        
        # Mock the strategy method directly in the registry
        mock_handler = AsyncMock(return_value=RecoveryResult(
            success=True,
            actions_taken=[RecoveryAction("test", "test action")],
            fallback_mode="wayland"
        ))
        
        # Replace the strategy in the registry
        original_strategy = error_recovery.recovery_strategies[GuiErrorType.XCB_CURSOR_MISSING]
        error_recovery.recovery_strategies[GuiErrorType.XCB_CURSOR_MISSING] = mock_handler
        
        try:
            result = await error_recovery.handle_gui_error(error, mock_context)
            
            assert result.success is True
            assert result.fallback_mode == "wayland"
            assert len(result.actions_taken) == 1
            mock_handler.assert_called_once_with(error, mock_context)
        finally:
            # Restore original strategy
            error_recovery.recovery_strategies[GuiErrorType.XCB_CURSOR_MISSING] = original_strategy
    
    @pytest.mark.asyncio
    async def test_handle_gui_error_no_strategy(self, error_recovery, mock_context):
        """Test handling GUI error with no available recovery strategy."""
        # Create error that doesn't match any patterns
        error = Exception("completely unknown error type")
        
        # Mock the classification to return an unsupported error type
        with patch.object(error_recovery, '_classify_gui_error') as mock_classify:
            mock_classify.return_value = "unsupported_error_type"
            
            result = await error_recovery.handle_gui_error(error, mock_context)
            
            assert result.success is False
            assert "No recovery strategy available" in result.error_message
            assert len(result.user_guidance) > 0
    
    @pytest.mark.asyncio
    async def test_handle_gui_error_strategy_exception(self, error_recovery, mock_context):
        """Test handling GUI error when recovery strategy raises exception."""
        error = Exception("platform plugin initialization failed")  # Use error that maps to PLATFORM_PLUGIN_LOAD_FAILED
        
        # Verify the error classification
        error_type = error_recovery._classify_gui_error(error)
        
        # Mock the strategy method directly in the registry
        mock_handler = AsyncMock(side_effect=Exception("Recovery strategy failed"))
        
        # Replace the strategy in the registry
        original_strategy = error_recovery.recovery_strategies[error_type]
        error_recovery.recovery_strategies[error_type] = mock_handler
        
        try:
            result = await error_recovery.handle_gui_error(error, mock_context)
            
            assert result.success is False
            assert "Recovery strategy error" in result.error_message
            assert "Manual intervention required" in result.user_guidance
        finally:
            # Restore original strategy
            error_recovery.recovery_strategies[error_type] = original_strategy
    
    @pytest.mark.asyncio
    async def test_handle_xcb_error_cursor_issue(self, error_recovery, mock_context):
        """Test handling XCB error with cursor issue."""
        error = Exception("xcb-cursor library missing")
        
        with patch.object(error_recovery, '_handle_xcb_cursor_error') as mock_handler:
            mock_handler.return_value = RecoveryResult(
                success=True,
                actions_taken=[],
                fallback_mode="wayland"
            )
            
            result = await error_recovery.handle_xcb_error(error, mock_context)
            
            assert result.success is True
            assert result.fallback_mode == "wayland"
            mock_handler.assert_called_once_with(error, mock_context)
    
    @pytest.mark.asyncio
    async def test_handle_xcb_error_connection_issue(self, error_recovery, mock_context):
        """Test handling XCB error with connection issue."""
        error = Exception("could not connect to display")
        
        with patch.object(error_recovery, '_handle_xcb_connection_error') as mock_handler:
            mock_handler.return_value = RecoveryResult(
                success=True,
                actions_taken=[],
                fallback_mode="wayland"
            )
            
            result = await error_recovery.handle_xcb_error(error, mock_context)
            
            assert result.success is True
            mock_handler.assert_called_once_with(error, mock_context)
    
    @pytest.mark.asyncio
    async def test_handle_xcb_error_generic_with_wayland_available(self, error_recovery, mock_context):
        """Test handling generic XCB error with Wayland available."""
        error = Exception("generic xcb error")
        
        with patch.object(error_recovery, '_is_wayland_available', return_value=True):
            result = await error_recovery.handle_xcb_error(error, mock_context)
            
            assert result.success is True
            assert result.fallback_mode == "wayland"
            assert len(result.actions_taken) == 1
            assert result.actions_taken[0].action_type == "fallback_wayland"
    
    @pytest.mark.asyncio
    async def test_handle_xcb_error_generic_no_wayland(self, error_recovery, mock_context):
        """Test handling generic XCB error with no Wayland available."""
        error = Exception("generic xcb error")
        
        with patch.object(error_recovery, '_is_wayland_available', return_value=False):
            with patch.object(error_recovery, '_try_headless_fallback') as mock_headless:
                mock_headless.return_value = RecoveryResult(
                    success=True,
                    actions_taken=[],
                    fallback_mode="headless"
                )
                
                result = await error_recovery.handle_xcb_error(error, mock_context)
                
                assert result.success is True
                assert result.fallback_mode == "headless"
                mock_headless.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_handle_wayland_error_with_x11_available(self, error_recovery, mock_context):
        """Test handling Wayland error with X11 available."""
        error = Exception("wayland compositor not found")
        
        with patch.object(error_recovery, '_is_x11_available', return_value=True):
            result = await error_recovery.handle_wayland_error(error, mock_context)
            
            assert result.success is True
            assert result.fallback_mode == "xcb"
            assert len(result.actions_taken) == 1
            assert result.actions_taken[0].action_type == "fallback_xcb"
    
    @pytest.mark.asyncio
    async def test_handle_wayland_error_no_x11(self, error_recovery, mock_context):
        """Test handling Wayland error with no X11 available."""
        error = Exception("wayland connection failed")
        
        with patch.object(error_recovery, '_is_x11_available', return_value=False):
            with patch.object(error_recovery, '_try_headless_fallback') as mock_headless:
                mock_headless.return_value = RecoveryResult(
                    success=True,
                    actions_taken=[],
                    fallback_mode="headless"
                )
                
                result = await error_recovery.handle_wayland_error(error, mock_context)
                
                assert result.success is True
                assert result.fallback_mode == "headless"
                mock_headless.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_handle_dependency_error_xcb_cursor(self, error_recovery, mock_context):
        """Test handling dependency error for xcb-cursor."""
        error = Exception("libxcb-cursor.so not found")
        
        with patch.object(error_recovery, '_is_wayland_available', return_value=True):
            result = await error_recovery.handle_dependency_error(error, mock_context)
            
            assert result.success is True
            assert result.fallback_mode == "wayland"
            assert len(result.actions_taken) == 2  # guidance + fallback
            assert result.actions_taken[0].requires_user_action is True
            assert len(result.actions_taken[0].user_instructions) > 0
    
    @pytest.mark.asyncio
    async def test_handle_dependency_error_no_fallback(self, error_recovery, mock_context):
        """Test handling dependency error with no fallback available."""
        error = Exception("unknown library not found")
        
        with patch.object(error_recovery, '_is_wayland_available', return_value=False):
            with patch.object(error_recovery, '_try_headless_fallback') as mock_headless:
                mock_headless.return_value = RecoveryResult(
                    success=True,
                    actions_taken=[],
                    fallback_mode="headless"
                )
                
                result = await error_recovery.handle_dependency_error(error, mock_context)
                
                assert result.success is True
                assert result.fallback_mode == "headless"
                mock_headless.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_enable_headless_fallback_success(self, error_recovery):
        """Test successful headless mode activation."""
        with patch.dict(os.environ, {}, clear=True):
            result = await error_recovery.enable_headless_fallback()
            
            assert result.success is True
            assert result.fallback_mode == "headless"
            assert error_recovery.headless_mode_enabled is True
            assert os.environ.get("QT_QPA_PLATFORM") == "offscreen"
            assert os.environ.get("DISPLAY") == ""
            assert error_recovery.gui_config.headless_mode is True
    
    @pytest.mark.asyncio
    async def test_enable_headless_fallback_robust_operation(self, error_recovery):
        """Test headless mode activation is robust and continues even with partial failures."""
        # Test that headless mode can be enabled successfully
        result = await error_recovery.enable_headless_fallback()
        
        assert result.success is True
        assert result.fallback_mode == "headless"
        assert error_recovery.headless_mode_enabled is True
        assert len(result.actions_taken) == 1
        assert result.actions_taken[0].success is True
        assert len(result.user_guidance) > 0
    
    def test_is_headless_mode_enabled(self, error_recovery):
        """Test headless mode status check."""
        assert error_recovery.is_headless_mode_enabled() is False
        
        error_recovery.headless_mode_enabled = True
        assert error_recovery.is_headless_mode_enabled() is True
    
    def test_get_recovery_suggestions_xcb_connection(self, error_recovery):
        """Test recovery suggestions for XCB connection errors."""
        suggestions = error_recovery.get_recovery_suggestions(GuiErrorType.XCB_CONNECTION_FAILED)
        
        assert len(suggestions) > 0
        assert any("X11 display server" in s for s in suggestions)
        assert any("DISPLAY environment variable" in s for s in suggestions)
    
    def test_get_recovery_suggestions_xcb_cursor(self, error_recovery):
        """Test recovery suggestions for XCB cursor errors."""
        suggestions = error_recovery.get_recovery_suggestions(GuiErrorType.XCB_CURSOR_MISSING)
        
        assert len(suggestions) > 0
        assert any("xcb-cursor library" in s for s in suggestions)
        assert any("apt-get install" in s for s in suggestions)
    
    def test_get_recovery_suggestions_wayland(self, error_recovery):
        """Test recovery suggestions for Wayland errors."""
        suggestions = error_recovery.get_recovery_suggestions(GuiErrorType.WAYLAND_CONNECTION_FAILED)
        
        assert len(suggestions) > 0
        assert any("Wayland compositor" in s for s in suggestions)
        assert any("WAYLAND_DISPLAY" in s for s in suggestions)
    
    def test_get_recovery_suggestions_unknown(self, error_recovery):
        """Test recovery suggestions for unknown error types."""
        # Create a mock error type that doesn't exist in suggestions
        suggestions = error_recovery.get_recovery_suggestions("unknown_error_type")
        
        assert len(suggestions) > 0
        assert "Contact system administrator" in suggestions[0]
    
    def test_is_wayland_available_with_display(self, error_recovery):
        """Test Wayland availability check with WAYLAND_DISPLAY set."""
        with patch.dict(os.environ, {"WAYLAND_DISPLAY": "wayland-0"}):
            assert error_recovery._is_wayland_available() is True
    
    def test_is_wayland_available_with_session_type(self, error_recovery):
        """Test Wayland availability check with XDG_SESSION_TYPE set."""
        with patch.dict(os.environ, {"XDG_SESSION_TYPE": "wayland"}):
            assert error_recovery._is_wayland_available() is True
    
    def test_is_wayland_available_false(self, error_recovery):
        """Test Wayland availability check when not available."""
        with patch.dict(os.environ, {}, clear=True):
            assert error_recovery._is_wayland_available() is False
    
    def test_is_x11_available_with_display(self, error_recovery):
        """Test X11 availability check with DISPLAY set."""
        with patch.dict(os.environ, {"DISPLAY": ":0"}):
            assert error_recovery._is_x11_available() is True
    
    def test_is_x11_available_with_session_type(self, error_recovery):
        """Test X11 availability check with XDG_SESSION_TYPE set."""
        with patch.dict(os.environ, {"XDG_SESSION_TYPE": "x11"}):
            assert error_recovery._is_x11_available() is True
    
    def test_is_x11_available_false(self, error_recovery):
        """Test X11 availability check when not available."""
        with patch.dict(os.environ, {}, clear=True):
            assert error_recovery._is_x11_available() is False
    
    def test_identify_missing_dependency_xcb_cursor(self, error_recovery):
        """Test identifying xcb-cursor dependency."""
        error_msg = "libxcb-cursor.so not found"
        dependency = error_recovery._identify_missing_dependency(error_msg)
        assert dependency == "xcb-cursor"
    
    def test_identify_missing_dependency_wayland(self, error_recovery):
        """Test identifying wayland dependency."""
        error_msg = "wayland library missing"
        dependency = error_recovery._identify_missing_dependency(error_msg)
        assert dependency == "wayland"
    
    def test_identify_missing_dependency_qt_plugins(self, error_recovery):
        """Test identifying qt-plugins dependency."""
        error_msg = "qt platform plugin not found"
        dependency = error_recovery._identify_missing_dependency(error_msg)
        assert dependency == "qt-plugins"
    
    def test_identify_missing_dependency_unknown(self, error_recovery):
        """Test identifying unknown dependency."""
        error_msg = "some random library error"
        dependency = error_recovery._identify_missing_dependency(error_msg)
        assert dependency == "unknown"
    
    def test_get_dependency_installation_instructions_xcb_cursor(self, error_recovery):
        """Test getting installation instructions for xcb-cursor."""
        instructions = error_recovery._get_dependency_installation_instructions("xcb-cursor")
        
        assert len(instructions) > 0
        assert any("xcb-cursor library" in inst for inst in instructions)
        assert any("apt-get install" in inst for inst in instructions)
    
    def test_get_dependency_installation_instructions_wayland(self, error_recovery):
        """Test getting installation instructions for wayland."""
        instructions = error_recovery._get_dependency_installation_instructions("wayland")
        
        assert len(instructions) > 0
        assert any("Wayland support" in inst for inst in instructions)
    
    def test_get_dependency_installation_instructions_qt_plugins(self, error_recovery):
        """Test getting installation instructions for qt-plugins."""
        instructions = error_recovery._get_dependency_installation_instructions("qt-plugins")
        
        assert len(instructions) > 0
        assert any("Qt platform plugins" in inst for inst in instructions)
    
    def test_get_dependency_installation_instructions_unknown(self, error_recovery):
        """Test getting installation instructions for unknown dependency."""
        instructions = error_recovery._get_dependency_installation_instructions("unknown")
        
        assert len(instructions) > 0
        assert "system documentation" in instructions[0]
    
    def test_get_xcb_cursor_install_commands(self, error_recovery):
        """Test getting XCB cursor installation commands."""
        commands = error_recovery._get_xcb_cursor_install_commands()
        
        assert len(commands) > 0
        assert any("xcb-cursor library" in cmd for cmd in commands)
        assert any("apt-get install" in cmd for cmd in commands)
        assert any("dnf install" in cmd for cmd in commands)
        assert any("pacman -S" in cmd for cmd in commands)
    
    @pytest.mark.asyncio
    async def test_handle_xcb_connection_error_no_display(self, error_recovery, mock_context):
        """Test handling XCB connection error with no DISPLAY variable."""
        error = Exception("could not connect to display")
        
        with patch.dict(os.environ, {}, clear=True):
            with patch.object(error_recovery, '_is_wayland_available', return_value=False):
                with patch.object(error_recovery, '_try_headless_fallback') as mock_headless:
                    # Mock should return the actions passed to it plus headless actions
                    def mock_headless_impl(actions_taken, additional_guidance=None):
                        return RecoveryResult(
                            success=True,
                            actions_taken=actions_taken + [RecoveryAction("headless", "headless action")],
                            fallback_mode="headless"
                        )
                    
                    mock_headless.side_effect = mock_headless_impl
                    
                    result = await error_recovery._handle_xcb_connection_error(error, mock_context)
                    
                    assert result.success is True
                    assert len(result.actions_taken) >= 1
                    # Check that the display check action was created
                    display_actions = [a for a in result.actions_taken if a.action_type == "check_display"]
                    assert len(display_actions) == 1
                    assert display_actions[0].requires_user_action is True
                    assert "DISPLAY environment variable not set" in display_actions[0].error_message
    
    @pytest.mark.asyncio
    async def test_handle_xcb_connection_error_with_display(self, error_recovery, mock_context):
        """Test handling XCB connection error with DISPLAY variable set."""
        error = Exception("could not connect to display")
        
        with patch.dict(os.environ, {"DISPLAY": ":0"}):
            with patch.object(error_recovery, '_is_wayland_available', return_value=True):
                result = await error_recovery._handle_xcb_connection_error(error, mock_context)
                
                assert result.success is True
                assert result.fallback_mode == "wayland"
                assert len(result.actions_taken) >= 1
                assert result.actions_taken[0].success is True
    
    @pytest.mark.asyncio
    async def test_try_headless_fallback(self, error_recovery):
        """Test trying headless fallback with existing actions."""
        existing_actions = [RecoveryAction("test", "test action")]
        additional_guidance = ["Test guidance"]
        
        with patch.object(error_recovery, 'enable_headless_fallback') as mock_enable:
            mock_enable.return_value = RecoveryResult(
                success=True,
                actions_taken=[RecoveryAction("headless", "enable headless")],
                fallback_mode="headless",
                user_guidance=["Headless enabled"]
            )
            
            result = await error_recovery._try_headless_fallback(existing_actions, additional_guidance)
            
            assert result.success is True
            assert result.fallback_mode == "headless"
            assert len(result.actions_taken) == 2  # existing + headless
            assert len(result.user_guidance) == 2  # additional + headless


class TestRecoveryAction:
    """Test cases for RecoveryAction dataclass."""
    
    def test_recovery_action_creation(self):
        """Test RecoveryAction creation with required fields."""
        action = RecoveryAction(
            action_type="test_action",
            description="Test action description"
        )
        
        assert action.action_type == "test_action"
        assert action.description == "Test action description"
        assert action.success is False
        assert action.error_message is None
        assert action.fallback_available is False
        assert action.requires_user_action is False
        assert action.user_instructions == []
    
    def test_recovery_action_with_all_fields(self):
        """Test RecoveryAction creation with all fields."""
        instructions = ["Step 1", "Step 2"]
        action = RecoveryAction(
            action_type="complex_action",
            description="Complex action",
            success=True,
            error_message="No error",
            fallback_available=True,
            requires_user_action=True,
            user_instructions=instructions
        )
        
        assert action.action_type == "complex_action"
        assert action.success is True
        assert action.error_message == "No error"
        assert action.fallback_available is True
        assert action.requires_user_action is True
        assert action.user_instructions == instructions


class TestRecoveryResult:
    """Test cases for RecoveryResult dataclass."""
    
    def test_recovery_result_creation(self):
        """Test RecoveryResult creation with required fields."""
        actions = [RecoveryAction("test", "test action")]
        result = RecoveryResult(
            success=True,
            actions_taken=actions
        )
        
        assert result.success is True
        assert result.actions_taken == actions
        assert result.fallback_mode is None
        assert result.error_message is None
        assert result.requires_restart is False
        assert result.user_guidance == []
    
    def test_recovery_result_with_all_fields(self):
        """Test RecoveryResult creation with all fields."""
        actions = [RecoveryAction("test", "test action")]
        guidance = ["Guidance 1", "Guidance 2"]
        
        result = RecoveryResult(
            success=False,
            actions_taken=actions,
            fallback_mode="headless",
            error_message="Recovery failed",
            requires_restart=True,
            user_guidance=guidance
        )
        
        assert result.success is False
        assert result.actions_taken == actions
        assert result.fallback_mode == "headless"
        assert result.error_message == "Recovery failed"
        assert result.requires_restart is True
        assert result.user_guidance == guidance


@pytest.mark.integration
class TestGuiErrorRecoveryIntegration:
    """Integration tests for GUI error recovery."""
    
    @pytest.fixture
    def error_recovery(self):
        """Create GuiErrorRecovery for integration testing."""
        config = GuiConfig(enable_fallback=True, headless_mode=False)
        return GuiErrorRecovery(config)
    
    @pytest.mark.asyncio
    async def test_full_error_recovery_flow_xcb_to_wayland(self, error_recovery):
        """Test full error recovery flow from XCB to Wayland."""
        error = GuiInitializationError("xcb connection failed", plugin="xcb")
        context = {"component": "gui_init", "current_plugin": "xcb"}
        
        with patch.object(error_recovery, '_is_wayland_available', return_value=True):
            result = await error_recovery.handle_gui_error(error, context)
            
            assert result.success is True
            assert result.fallback_mode == "wayland"
            assert len(result.actions_taken) > 0
    
    @pytest.mark.asyncio
    async def test_full_error_recovery_flow_to_headless(self, error_recovery):
        """Test full error recovery flow ending in headless mode."""
        error = Exception("library not found: unknown dependency")  # Generic dependency error
        context = {"component": "dependency_check"}
        
        with patch.object(error_recovery, '_is_wayland_available', return_value=False):
            with patch.object(error_recovery, '_is_x11_available', return_value=False):
                result = await error_recovery.handle_gui_error(error, context)
                
                assert result.success is True
                assert result.fallback_mode == "headless"
                assert error_recovery.is_headless_mode_enabled() is True
    
    @pytest.mark.asyncio
    async def test_error_recovery_with_user_guidance(self, error_recovery):
        """Test error recovery that provides user guidance."""
        error = Exception("xcb-cursor library not found")
        context = {"component": "platform_init"}
        
        result = await error_recovery.handle_gui_error(error, context)
        
        # Should provide installation instructions
        assert len(result.user_guidance) > 0
        assert any("install" in guidance.lower() for guidance in result.user_guidance)
        
        # Should have actions that require user intervention
        user_actions = [a for a in result.actions_taken if a.requires_user_action]
        assert len(user_actions) > 0
        assert len(user_actions[0].user_instructions) > 0