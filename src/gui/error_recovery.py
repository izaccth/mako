"""
GUI error recovery mechanisms for platform compatibility issues.

This module provides the GuiErrorRecovery class that handles specific error
scenarios related to Qt platform plugins, XCB, Wayland, and dependency issues.
It implements recovery strategies and fallback mechanisms to ensure robust
GUI initialization across different Linux environments.
"""

import asyncio
import logging
import os
import sys
from typing import Dict, List, Optional, Any, Callable, Union
from enum import Enum
from dataclasses import dataclass

from .platform_models import (
    GuiInitResult,
    PlatformInfo,
    DependencyStatus,
    DiagnosticReport,
    DisplayServer
)
from ..config.error_handling import (
    GuiInitializationError,
    PlatformCompatibilityError,
    DependencyValidationError,
    ErrorRecoveryManager,
    ErrorContext,
    ErrorCategory,
    ErrorSeverity
)
from ..config.schemas import GuiConfig


logger = logging.getLogger(__name__)


class GuiErrorType(Enum):
    """Types of GUI-specific errors that can be recovered from."""
    XCB_CONNECTION_FAILED = "xcb_connection_failed"
    XCB_CURSOR_MISSING = "xcb_cursor_missing"
    WAYLAND_CONNECTION_FAILED = "wayland_connection_failed"
    WAYLAND_COMPOSITOR_MISSING = "wayland_compositor_missing"
    PLATFORM_PLUGIN_MISSING = "platform_plugin_missing"
    PLATFORM_PLUGIN_LOAD_FAILED = "platform_plugin_load_failed"
    DISPLAY_SERVER_UNAVAILABLE = "display_server_unavailable"
    DEPENDENCY_MISSING = "dependency_missing"
    PERMISSION_DENIED = "permission_denied"
    HEADLESS_REQUIRED = "headless_required"


@dataclass
class RecoveryAction:
    """Represents a recovery action that can be taken for an error."""
    action_type: str
    description: str
    success: bool = False
    error_message: Optional[str] = None
    fallback_available: bool = False
    requires_user_action: bool = False
    user_instructions: List[str] = None
    
    def __post_init__(self):
        if self.user_instructions is None:
            self.user_instructions = []


@dataclass
class RecoveryResult:
    """Result of an error recovery attempt."""
    success: bool
    actions_taken: List[RecoveryAction]
    fallback_mode: Optional[str] = None
    error_message: Optional[str] = None
    requires_restart: bool = False
    user_guidance: List[str] = None
    
    def __post_init__(self):
        if self.user_guidance is None:
            self.user_guidance = []


class GuiErrorRecovery:
    """
    GUI error recovery system for handling platform compatibility issues.
    
    This class provides specific error handlers for XCB, Wayland, and dependency
    errors, implements headless mode fallback functionality, and integrates with
    the existing error handling framework.
    """
    
    def __init__(self, gui_config: Optional[GuiConfig] = None):
        """
        Initialize GUI error recovery system.
        
        Args:
            gui_config: GUI configuration options
        """
        self.gui_config = gui_config or GuiConfig()
        self.logger = logging.getLogger(__name__)
        
        # Recovery strategy registry
        self.recovery_strategies: Dict[GuiErrorType, Callable] = {
            GuiErrorType.XCB_CONNECTION_FAILED: self._handle_xcb_connection_error,
            GuiErrorType.XCB_CURSOR_MISSING: self._handle_xcb_cursor_error,
            GuiErrorType.WAYLAND_CONNECTION_FAILED: self._handle_wayland_connection_error,
            GuiErrorType.WAYLAND_COMPOSITOR_MISSING: self._handle_wayland_compositor_error,
            GuiErrorType.PLATFORM_PLUGIN_MISSING: self._handle_plugin_missing_error,
            GuiErrorType.PLATFORM_PLUGIN_LOAD_FAILED: self._handle_plugin_load_error,
            GuiErrorType.DISPLAY_SERVER_UNAVAILABLE: self._handle_display_server_error,
            GuiErrorType.DEPENDENCY_MISSING: self.handle_dependency_error,  # Use public method
            GuiErrorType.PERMISSION_DENIED: self._handle_permission_error,
            GuiErrorType.HEADLESS_REQUIRED: self._handle_headless_required,
        }
        
        # Error pattern matching
        self.error_patterns = {
            GuiErrorType.XCB_CONNECTION_FAILED: [
                "could not connect to display",
                "xcb connection failed",
                "cannot connect to x server",
                "display not found"
            ],
            GuiErrorType.XCB_CURSOR_MISSING: [
                "xcb-cursor",
                "libxcb-cursor",
                "cursor theme",
                "xcb cursor"
            ],
            GuiErrorType.WAYLAND_CONNECTION_FAILED: [
                "wayland connection failed",
                "could not connect to wayland",
                "wayland display not found"
            ],
            GuiErrorType.WAYLAND_COMPOSITOR_MISSING: [
                "wayland compositor",
                "no wayland compositor",
                "compositor not running"
            ],
            GuiErrorType.PLATFORM_PLUGIN_MISSING: [
                "platform plugin",
                "could not load platform plugin",
                "platform plugin not found"
            ],
            GuiErrorType.PLATFORM_PLUGIN_LOAD_FAILED: [
                "failed to load platform plugin",
                "platform plugin initialization failed",
                "plugin load error"
            ],
            GuiErrorType.DISPLAY_SERVER_UNAVAILABLE: [
                "no display server",
                "display server not available",
                "headless environment"
            ],
            GuiErrorType.DEPENDENCY_MISSING: [
                "library not found",
                "shared library",
                "missing dependency",
                "cannot load library"
            ],
            GuiErrorType.PERMISSION_DENIED: [
                "permission denied",
                "access denied",
                "insufficient permissions"
            ]
        }
        
        # Fallback plugin order
        self.fallback_plugins = ["xcb", "wayland", "offscreen", "minimal"]
        
        # Headless mode support
        self.headless_mode_enabled = False
        
    async def handle_gui_error(
        self, 
        error: Exception, 
        context: Dict[str, Any]
    ) -> RecoveryResult:
        """
        Handle a GUI-related error with appropriate recovery strategy.
        
        Args:
            error: The exception that occurred
            context: Additional context information
            
        Returns:
            RecoveryResult: Result of recovery attempt
        """
        self.logger.info(f"Handling GUI error: {error}")
        
        # Classify the error
        error_type = self._classify_gui_error(error)
        
        # Get recovery strategy
        recovery_strategy = self.recovery_strategies.get(error_type)
        
        if recovery_strategy is None:
            self.logger.warning(f"No recovery strategy for error type: {error_type}")
            return RecoveryResult(
                success=False,
                actions_taken=[],
                error_message=f"No recovery strategy available for {error_type}",
                user_guidance=["Please check system configuration and try again"]
            )
        
        try:
            # Execute recovery strategy
            result = await recovery_strategy(error, context)
            
            # Log recovery result
            if result.success:
                self.logger.info(f"GUI error recovery successful: {result.fallback_mode}")
            else:
                self.logger.warning(f"GUI error recovery failed: {result.error_message}")
            
            return result
            
        except Exception as recovery_error:
            self.logger.error(f"Recovery strategy failed: {recovery_error}")
            return RecoveryResult(
                success=False,
                actions_taken=[],
                error_message=f"Recovery strategy error: {recovery_error}",
                user_guidance=["Manual intervention required"]
            )
    
    async def handle_xcb_error(self, error: Exception, context: Dict[str, Any]) -> RecoveryResult:
        """
        Handle XCB platform plugin errors.
        
        Args:
            error: XCB-related exception
            context: Error context information
            
        Returns:
            RecoveryResult: Recovery attempt result
        """
        self.logger.debug("Handling XCB error with specific recovery strategy")
        
        error_message = str(error).lower()
        actions_taken = []
        
        # Check for specific XCB issues
        if "xcb-cursor" in error_message or "cursor" in error_message:
            return await self._handle_xcb_cursor_error(error, context)
        elif "connection" in error_message or "display" in error_message:
            return await self._handle_xcb_connection_error(error, context)
        else:
            # Generic XCB error - try Wayland fallback
            action = RecoveryAction(
                action_type="fallback_wayland",
                description="Attempting Wayland fallback for XCB error"
            )
            
            try:
                # Check if Wayland is available
                if self._is_wayland_available():
                    action.success = True
                    action.fallback_available = True
                    actions_taken.append(action)
                    
                    return RecoveryResult(
                        success=True,
                        actions_taken=actions_taken,
                        fallback_mode="wayland",
                        user_guidance=["Switched to Wayland display server"]
                    )
                else:
                    action.success = False
                    action.error_message = "Wayland not available"
                    actions_taken.append(action)
                    
                    # Try headless fallback
                    return await self._try_headless_fallback(actions_taken)
                    
            except Exception as e:
                action.success = False
                action.error_message = str(e)
                actions_taken.append(action)
                
                return RecoveryResult(
                    success=False,
                    actions_taken=actions_taken,
                    error_message=f"XCB recovery failed: {e}"
                )
    
    async def handle_wayland_error(self, error: Exception, context: Dict[str, Any]) -> RecoveryResult:
        """
        Handle Wayland platform plugin errors.
        
        Args:
            error: Wayland-related exception
            context: Error context information
            
        Returns:
            RecoveryResult: Recovery attempt result
        """
        self.logger.debug("Handling Wayland error with specific recovery strategy")
        
        actions_taken = []
        
        # Try XCB fallback first
        action = RecoveryAction(
            action_type="fallback_xcb",
            description="Attempting XCB fallback for Wayland error"
        )
        
        try:
            if self._is_x11_available():
                action.success = True
                action.fallback_available = True
                actions_taken.append(action)
                
                return RecoveryResult(
                    success=True,
                    actions_taken=actions_taken,
                    fallback_mode="xcb",
                    user_guidance=["Switched to X11 display server"]
                )
            else:
                action.success = False
                action.error_message = "X11 not available"
                actions_taken.append(action)
                
                # Try headless fallback
                return await self._try_headless_fallback(actions_taken)
                
        except Exception as e:
            action.success = False
            action.error_message = str(e)
            actions_taken.append(action)
            
            return RecoveryResult(
                success=False,
                actions_taken=actions_taken,
                error_message=f"Wayland recovery failed: {e}"
            )
    
    async def handle_dependency_error(
        self, 
        error: Exception, 
        context: Dict[str, Any]
    ) -> RecoveryResult:
        """
        Handle missing dependency errors.
        
        Args:
            error: Dependency-related exception
            context: Error context information
            
        Returns:
            RecoveryResult: Recovery attempt result
        """
        self.logger.debug("Handling dependency error")
        
        actions_taken = []
        error_message = str(error).lower()
        
        # Identify missing dependency
        missing_dependency = self._identify_missing_dependency(error_message)
        
        action = RecoveryAction(
            action_type="dependency_guidance",
            description=f"Providing installation guidance for {missing_dependency}",
            requires_user_action=True
        )
        
        # Get installation instructions
        instructions = self._get_dependency_installation_instructions(missing_dependency)
        action.user_instructions = instructions
        action.success = len(instructions) > 0
        
        actions_taken.append(action)
        
        # Try alternative plugins that don't require the missing dependency
        fallback_action = RecoveryAction(
            action_type="plugin_fallback",
            description="Attempting fallback to plugins without missing dependency"
        )
        
        try:
            # If xcb-cursor is missing, try wayland or offscreen
            if "xcb" in missing_dependency:
                if self._is_wayland_available():
                    fallback_action.success = True
                    fallback_action.fallback_available = True
                    actions_taken.append(fallback_action)
                    
                    return RecoveryResult(
                        success=True,
                        actions_taken=actions_taken,
                        fallback_mode="wayland",
                        user_guidance=instructions + ["Switched to Wayland as fallback"]
                    )
            
            # Try headless mode as last resort
            return await self._try_headless_fallback(actions_taken, instructions)
            
        except Exception as e:
            fallback_action.success = False
            fallback_action.error_message = str(e)
            actions_taken.append(fallback_action)
            
            return RecoveryResult(
                success=False,
                actions_taken=actions_taken,
                error_message=f"Dependency recovery failed: {e}",
                user_guidance=instructions
            )
    
    async def enable_headless_fallback(self) -> RecoveryResult:
        """
        Enable headless mode as fallback when GUI initialization fails.
        
        Returns:
            RecoveryResult: Result of headless mode activation
        """
        self.logger.info("Enabling headless mode fallback")
        
        actions_taken = []
        
        action = RecoveryAction(
            action_type="enable_headless",
            description="Activating headless mode for CLI-only operation"
        )
        
        try:
            # Set headless mode flag first
            self.headless_mode_enabled = True
            
            # Configure environment for headless operation
            os.environ["QT_QPA_PLATFORM"] = "offscreen"
            os.environ["DISPLAY"] = ""
            
            # Update GUI config
            if self.gui_config:
                self.gui_config.headless_mode = True
                self.gui_config.preferred_platform = "offscreen"
            
            action.success = True
            actions_taken.append(action)
            
            self.logger.info("Headless mode enabled successfully")
            
            return RecoveryResult(
                success=True,
                actions_taken=actions_taken,
                fallback_mode="headless",
                user_guidance=[
                    "Application running in headless mode",
                    "GUI interface is not available",
                    "Use command-line interface for interaction",
                    "Install missing GUI dependencies to enable GUI mode"
                ]
            )
            
        except Exception as e:
            # Even if environment setting fails, we still set the flag
            # so the application knows to run in headless mode
            action.success = False
            action.error_message = str(e)
            actions_taken.append(action)
            
            self.logger.error(f"Failed to enable headless mode: {e}")
            
            return RecoveryResult(
                success=False,
                actions_taken=actions_taken,
                error_message=f"Headless mode activation failed: {e}",
                user_guidance=["Manual system configuration required"]
            )
    
    def is_headless_mode_enabled(self) -> bool:
        """
        Check if headless mode is currently enabled.
        
        Returns:
            bool: True if headless mode is enabled
        """
        return self.headless_mode_enabled
    
    def get_recovery_suggestions(self, error_type: GuiErrorType) -> List[str]:
        """
        Get user-friendly recovery suggestions for a specific error type.
        
        Args:
            error_type: Type of GUI error
            
        Returns:
            List[str]: List of recovery suggestions
        """
        suggestions = {
            GuiErrorType.XCB_CONNECTION_FAILED: [
                "Check if X11 display server is running",
                "Verify DISPLAY environment variable is set correctly",
                "Try running 'xhost +local:' to allow local connections",
                "Consider switching to Wayland if available"
            ],
            GuiErrorType.XCB_CURSOR_MISSING: [
                "Install xcb-cursor library: sudo apt-get install libxcb-cursor0",
                "For RPM systems: sudo yum install libxcb-cursor",
                "Try switching to Wayland display server",
                "Use headless mode if GUI is not required"
            ],
            GuiErrorType.WAYLAND_CONNECTION_FAILED: [
                "Check if Wayland compositor is running",
                "Verify WAYLAND_DISPLAY environment variable",
                "Try switching to X11 display server",
                "Restart display manager service"
            ],
            GuiErrorType.WAYLAND_COMPOSITOR_MISSING: [
                "Install a Wayland compositor (e.g., Weston, Sway)",
                "Switch to X11 display server",
                "Check desktop environment Wayland support",
                "Use headless mode for server environments"
            ],
            GuiErrorType.PLATFORM_PLUGIN_MISSING: [
                "Install Qt platform plugins: sudo apt-get install qt6-qpa-plugins",
                "Check Qt installation completeness",
                "Verify QT_PLUGIN_PATH environment variable",
                "Reinstall Qt6 packages"
            ],
            GuiErrorType.DEPENDENCY_MISSING: [
                "Install missing system libraries",
                "Update package manager cache",
                "Check distribution-specific package names",
                "Consider using package manager to fix dependencies"
            ],
            GuiErrorType.PERMISSION_DENIED: [
                "Check file and directory permissions",
                "Verify user is in required groups (e.g., video, audio)",
                "Run with appropriate privileges if necessary",
                "Check SELinux/AppArmor policies"
            ]
        }
        
        return suggestions.get(error_type, ["Contact system administrator for assistance"])
    
    # Private methods
    
    def _classify_gui_error(self, error: Exception) -> GuiErrorType:
        """
        Classify a GUI error based on error message patterns.
        
        Args:
            error: Exception to classify
            
        Returns:
            GuiErrorType: Classified error type
        """
        error_message = str(error).lower()
        
        # Check each error type pattern with priority order
        # More specific patterns first
        priority_order = [
            GuiErrorType.XCB_CURSOR_MISSING,
            GuiErrorType.XCB_CONNECTION_FAILED,
            GuiErrorType.WAYLAND_COMPOSITOR_MISSING,
            GuiErrorType.WAYLAND_CONNECTION_FAILED,
            GuiErrorType.PLATFORM_PLUGIN_MISSING,
            GuiErrorType.PLATFORM_PLUGIN_LOAD_FAILED,
            GuiErrorType.DEPENDENCY_MISSING,
            GuiErrorType.PERMISSION_DENIED,
            GuiErrorType.DISPLAY_SERVER_UNAVAILABLE
        ]
        
        for error_type in priority_order:
            patterns = self.error_patterns.get(error_type, [])
            for pattern in patterns:
                if pattern.lower() in error_message:
                    return error_type
        
        # Default to generic platform plugin error
        return GuiErrorType.PLATFORM_PLUGIN_LOAD_FAILED
    
    async def _handle_xcb_connection_error(
        self, 
        error: Exception, 
        context: Dict[str, Any]
    ) -> RecoveryResult:
        """Handle XCB connection failures."""
        actions_taken = []
        
        # Check display environment
        display_action = RecoveryAction(
            action_type="check_display",
            description="Checking display environment variables"
        )
        
        display_var = os.environ.get("DISPLAY")
        if not display_var:
            display_action.success = False
            display_action.error_message = "DISPLAY environment variable not set"
            display_action.requires_user_action = True
            display_action.user_instructions = [
                "Set DISPLAY environment variable: export DISPLAY=:0",
                "Or run with: DISPLAY=:0 python -m src.main"
            ]
        else:
            display_action.success = True
        
        actions_taken.append(display_action)
        
        # Try Wayland fallback
        if self._is_wayland_available():
            wayland_action = RecoveryAction(
                action_type="fallback_wayland",
                description="Switching to Wayland display server",
                success=True,
                fallback_available=True
            )
            actions_taken.append(wayland_action)
            
            return RecoveryResult(
                success=True,
                actions_taken=actions_taken,
                fallback_mode="wayland",
                user_guidance=["Switched to Wayland display server"]
            )
        
        # Try headless fallback
        return await self._try_headless_fallback(actions_taken)
    
    async def _handle_xcb_cursor_error(
        self, 
        error: Exception, 
        context: Dict[str, Any]
    ) -> RecoveryResult:
        """Handle XCB cursor library missing errors."""
        actions_taken = []
        
        # Provide installation guidance
        install_action = RecoveryAction(
            action_type="install_xcb_cursor",
            description="Providing xcb-cursor installation instructions",
            requires_user_action=True,
            user_instructions=self._get_xcb_cursor_install_commands()
        )
        install_action.success = True
        actions_taken.append(install_action)
        
        # Try Wayland fallback
        if self._is_wayland_available():
            return RecoveryResult(
                success=True,
                actions_taken=actions_taken,
                fallback_mode="wayland",
                user_guidance=install_action.user_instructions + ["Switched to Wayland as fallback"]
            )
        
        # Try headless fallback
        return await self._try_headless_fallback(actions_taken, install_action.user_instructions)
    
    async def _handle_wayland_connection_error(
        self, 
        error: Exception, 
        context: Dict[str, Any]
    ) -> RecoveryResult:
        """Handle Wayland connection failures."""
        actions_taken = []
        
        # Check Wayland environment
        wayland_action = RecoveryAction(
            action_type="check_wayland",
            description="Checking Wayland environment"
        )
        
        wayland_display = os.environ.get("WAYLAND_DISPLAY")
        if not wayland_display:
            wayland_action.success = False
            wayland_action.error_message = "WAYLAND_DISPLAY not set"
        else:
            wayland_action.success = True
        
        actions_taken.append(wayland_action)
        
        # Try X11 fallback
        if self._is_x11_available():
            return RecoveryResult(
                success=True,
                actions_taken=actions_taken,
                fallback_mode="xcb",
                user_guidance=["Switched to X11 display server"]
            )
        
        # Try headless fallback
        return await self._try_headless_fallback(actions_taken)
    
    async def _handle_wayland_compositor_error(
        self, 
        error: Exception, 
        context: Dict[str, Any]
    ) -> RecoveryResult:
        """Handle missing Wayland compositor errors."""
        actions_taken = []
        
        # Provide compositor installation guidance
        compositor_action = RecoveryAction(
            action_type="install_compositor",
            description="Providing Wayland compositor installation guidance",
            requires_user_action=True,
            user_instructions=[
                "Install a Wayland compositor:",
                "  Ubuntu/Debian: sudo apt-get install weston",
                "  Fedora: sudo dnf install weston",
                "  Arch: sudo pacman -S weston",
                "Or switch to X11 display server"
            ]
        )
        compositor_action.success = True
        actions_taken.append(compositor_action)
        
        # Try X11 fallback
        if self._is_x11_available():
            return RecoveryResult(
                success=True,
                actions_taken=actions_taken,
                fallback_mode="xcb",
                user_guidance=compositor_action.user_instructions + ["Switched to X11 as fallback"]
            )
        
        # Try headless fallback
        return await self._try_headless_fallback(actions_taken, compositor_action.user_instructions)
    
    async def _handle_plugin_missing_error(
        self, 
        error: Exception, 
        context: Dict[str, Any]
    ) -> RecoveryResult:
        """Handle missing platform plugin errors."""
        actions_taken = []
        
        # Provide plugin installation guidance
        plugin_action = RecoveryAction(
            action_type="install_plugins",
            description="Providing Qt plugin installation instructions",
            requires_user_action=True,
            user_instructions=[
                "Install Qt platform plugins:",
                "  Ubuntu/Debian: sudo apt-get install qt6-qpa-plugins",
                "  Fedora: sudo dnf install qt6-qtbase-gui",
                "  Arch: sudo pacman -S qt6-base",
                "Check QT_PLUGIN_PATH environment variable"
            ]
        )
        plugin_action.success = True
        actions_taken.append(plugin_action)
        
        # Try minimal plugin fallback
        return RecoveryResult(
            success=True,
            actions_taken=actions_taken,
            fallback_mode="minimal",
            user_guidance=plugin_action.user_instructions + ["Using minimal Qt plugin as fallback"]
        )
    
    async def _handle_plugin_load_error(
        self, 
        error: Exception, 
        context: Dict[str, Any]
    ) -> RecoveryResult:
        """Handle platform plugin loading failures."""
        actions_taken = []
        
        # Try next available plugin
        for plugin in self.fallback_plugins:
            if plugin != context.get("current_plugin"):
                action = RecoveryAction(
                    action_type=f"try_{plugin}",
                    description=f"Attempting {plugin} plugin fallback"
                )
                
                # This would be handled by the initialization service
                action.success = True
                action.fallback_available = True
                actions_taken.append(action)
                
                return RecoveryResult(
                    success=True,
                    actions_taken=actions_taken,
                    fallback_mode=plugin,
                    user_guidance=[f"Switched to {plugin} plugin"]
                )
        
        # No fallback plugins available
        return await self._try_headless_fallback(actions_taken)
    
    async def _handle_display_server_error(
        self, 
        error: Exception, 
        context: Dict[str, Any]
    ) -> RecoveryResult:
        """Handle display server unavailable errors."""
        return await self._try_headless_fallback([])
    
    async def _handle_dependency_error(
        self, 
        error: Exception, 
        context: Dict[str, Any]
    ) -> RecoveryResult:
        """Handle missing dependency errors."""
        return await self.handle_dependency_error(error, context)
    
    async def _handle_permission_error(
        self, 
        error: Exception, 
        context: Dict[str, Any]
    ) -> RecoveryResult:
        """Handle permission denied errors."""
        actions_taken = []
        
        permission_action = RecoveryAction(
            action_type="fix_permissions",
            description="Providing permission fix guidance",
            requires_user_action=True,
            user_instructions=[
                "Check file and directory permissions",
                "Add user to video group: sudo usermod -a -G video $USER",
                "Add user to audio group: sudo usermod -a -G audio $USER",
                "Logout and login again for group changes to take effect",
                "Check SELinux/AppArmor policies if applicable"
            ]
        )
        permission_action.success = True
        actions_taken.append(permission_action)
        
        return RecoveryResult(
            success=False,
            actions_taken=actions_taken,
            requires_restart=True,
            user_guidance=permission_action.user_instructions
        )
    
    async def _handle_headless_required(
        self, 
        error: Exception, 
        context: Dict[str, Any]
    ) -> RecoveryResult:
        """Handle cases where headless mode is required."""
        return await self.enable_headless_fallback()
    
    async def _try_headless_fallback(
        self, 
        actions_taken: List[RecoveryAction],
        additional_guidance: List[str] = None
    ) -> RecoveryResult:
        """Try headless mode as final fallback."""
        if additional_guidance is None:
            additional_guidance = []
        
        headless_result = await self.enable_headless_fallback()
        
        # Combine actions
        all_actions = actions_taken + headless_result.actions_taken
        
        # Combine guidance
        all_guidance = additional_guidance + headless_result.user_guidance
        
        return RecoveryResult(
            success=headless_result.success,
            actions_taken=all_actions,
            fallback_mode=headless_result.fallback_mode,
            error_message=headless_result.error_message,
            user_guidance=all_guidance
        )
    
    def _is_wayland_available(self) -> bool:
        """Check if Wayland display server is available."""
        return (
            os.environ.get("WAYLAND_DISPLAY") is not None or
            os.environ.get("XDG_SESSION_TYPE") == "wayland"
        )
    
    def _is_x11_available(self) -> bool:
        """Check if X11 display server is available."""
        return (
            os.environ.get("DISPLAY") is not None or
            os.environ.get("XDG_SESSION_TYPE") == "x11"
        )
    
    def _identify_missing_dependency(self, error_message: str) -> str:
        """Identify the missing dependency from error message."""
        if "xcb-cursor" in error_message:
            return "xcb-cursor"
        elif "wayland" in error_message:
            return "wayland"
        elif "qt" in error_message and "plugin" in error_message:
            return "qt-plugins"
        else:
            return "unknown"
    
    def _get_dependency_installation_instructions(self, dependency: str) -> List[str]:
        """Get installation instructions for a specific dependency."""
        instructions = {
            "xcb-cursor": self._get_xcb_cursor_install_commands(),
            "wayland": [
                "Install Wayland support:",
                "  Ubuntu/Debian: sudo apt-get install libwayland-client0",
                "  Fedora: sudo dnf install wayland",
                "  Arch: sudo pacman -S wayland"
            ],
            "qt-plugins": [
                "Install Qt platform plugins:",
                "  Ubuntu/Debian: sudo apt-get install qt6-qpa-plugins",
                "  Fedora: sudo dnf install qt6-qtbase-gui",
                "  Arch: sudo pacman -S qt6-base"
            ]
        }
        
        return instructions.get(dependency, ["Check system documentation for dependency installation"])
    
    def _get_xcb_cursor_install_commands(self) -> List[str]:
        """Get XCB cursor installation commands for different distributions."""
        return [
            "Install xcb-cursor library:",
            "  Ubuntu/Debian: sudo apt-get install libxcb-cursor0",
            "  Fedora: sudo dnf install libxcb-cursor",
            "  Arch: sudo pacman -S libxcb",
            "  openSUSE: sudo zypper install libxcb-cursor0"
        ]