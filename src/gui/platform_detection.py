"""
Core platform detection functionality for GUI initialization.

This module implements platform detection logic to identify display servers,
desktop environments, and system capabilities for Qt platform plugin selection.
"""

import asyncio
import os
import subprocess
import time
from typing import Dict, List, Optional, Set
import logging

from .platform_models import (
    PlatformDetector,
    PlatformInfo,
    DisplayServer,
    PlatformPlugin
)
from ..config.error_handling import PlatformDetectionError


logger = logging.getLogger(__name__)


class LinuxPlatformDetector(PlatformDetector):
    """
    Platform detector implementation for Linux environments.
    
    Detects display servers (X11, Wayland, headless), desktop environments,
    and provides platform-specific configuration recommendations.
    """
    
    def __init__(self, timeout: float = 5.0):
        """
        Initialize platform detector.
        
        Args:
            timeout: Maximum time to spend on detection operations
        """
        self.timeout = timeout
        self._cached_platform_info: Optional[PlatformInfo] = None
        self._cache_timestamp: Optional[float] = None
        self._cache_ttl = 30.0  # Cache for 30 seconds
        
    async def detect_platform(self) -> PlatformInfo:
        """
        Detect current platform and display environment.
        
        Returns:
            PlatformInfo: Comprehensive platform information
            
        Raises:
            PlatformDetectionError: If platform detection fails
        """
        try:
            # Check cache first
            if self._is_cache_valid():
                logger.debug("Using cached platform information")
                return self._cached_platform_info
            
            logger.info("Starting platform detection")
            start_time = time.time()
            
            # Detect display server
            display_server = await self.detect_display_server()
            logger.debug(f"Detected display server: {display_server.value}")
            
            # Detect desktop environment
            desktop_env = await self._detect_desktop_environment()
            logger.debug(f"Detected desktop environment: {desktop_env}")
            
            # Get environment variables
            env_vars = self.get_environment_info()
            
            # Determine recommended plugin and fallbacks
            recommended_plugin, fallback_plugins = self._get_plugin_recommendations(
                display_server, desktop_env
            )
            
            # Create platform info
            platform_info = PlatformInfo(
                display_server=display_server,
                desktop_environment=desktop_env,
                recommended_plugin=recommended_plugin,
                fallback_plugins=fallback_plugins,
                environment_variables=env_vars,
                detection_timestamp=time.time()
            )
            
            # Cache the result
            self._cached_platform_info = platform_info
            self._cache_timestamp = time.time()
            
            detection_time = time.time() - start_time
            logger.info(f"Platform detection completed in {detection_time:.2f}s")
            
            return platform_info
            
        except Exception as e:
            logger.error(f"Platform detection failed: {e}")
            raise PlatformDetectionError(f"Failed to detect platform: {e}") from e
    
    async def detect_display_server(self) -> DisplayServer:
        """
        Detect the current display server.
        
        Returns:
            DisplayServer: The detected display server type
        """
        try:
            # Check if we're in a headless environment first
            if await self._is_headless_environment():
                return DisplayServer.HEADLESS
            
            # Check for Wayland
            if await self._is_wayland_session():
                return DisplayServer.WAYLAND
            
            # Check for X11
            if await self._is_x11_session():
                return DisplayServer.X11
            
            # If we can't determine, default to unknown
            logger.warning("Could not determine display server type")
            return DisplayServer.UNKNOWN
            
        except Exception as e:
            logger.error(f"Display server detection failed: {e}")
            return DisplayServer.UNKNOWN
    
    def get_environment_info(self) -> Dict[str, str]:
        """
        Get relevant environment variables for platform detection.
        
        Returns:
            Dict[str, str]: Environment variables and their values
        """
        relevant_vars = [
            'DISPLAY', 'WAYLAND_DISPLAY', 'XDG_SESSION_TYPE',
            'XDG_CURRENT_DESKTOP', 'DESKTOP_SESSION', 'GDMSESSION',
            'KDE_FULL_SESSION', 'GNOME_DESKTOP_SESSION_ID',
            'QT_QPA_PLATFORM', 'QT_QPA_PLATFORMTHEME',
            'SSH_CLIENT', 'SSH_TTY', 'TERM'
        ]
        
        env_info = {}
        for var in relevant_vars:
            value = os.environ.get(var)
            if value is not None:
                env_info[var] = value
        
        return env_info
    
    async def _is_wayland_session(self) -> bool:
        """Check if running in a Wayland session."""
        # Check environment variables first
        wayland_display = os.environ.get('WAYLAND_DISPLAY')
        session_type = os.environ.get('XDG_SESSION_TYPE')
        
        if wayland_display:
            logger.debug(f"WAYLAND_DISPLAY found: {wayland_display}")
            return True
        
        if session_type == 'wayland':
            logger.debug("XDG_SESSION_TYPE indicates Wayland")
            return True
        
        # Only check for Wayland compositor processes if we have some display indication
        # Don't check processes in completely headless environments
        if not os.environ.get('DISPLAY') and not wayland_display:
            return False
        
        # Check for Wayland compositor processes
        try:
            result = await asyncio.wait_for(
                asyncio.create_subprocess_exec(
                    'pgrep', '-f', 'wayland|weston|sway|mutter',
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE
                ),
                timeout=self.timeout
            )
            stdout, _ = await result.communicate()
            
            if result.returncode == 0 and stdout.strip():
                logger.debug("Wayland compositor process detected")
                return True
                
        except (asyncio.TimeoutError, FileNotFoundError, OSError) as e:
            logger.debug(f"Could not check for Wayland processes: {e}")
        
        return False
    
    async def _is_x11_session(self) -> bool:
        """Check if running in an X11 session."""
        # Check DISPLAY environment variable
        display = os.environ.get('DISPLAY')
        if display:
            logger.debug(f"DISPLAY found: {display}")
            
            # Try to connect to X server
            try:
                result = await asyncio.wait_for(
                    asyncio.create_subprocess_exec(
                        'xset', 'q',
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE
                    ),
                    timeout=self.timeout
                )
                await result.communicate()
                
                if result.returncode == 0:
                    logger.debug("X11 server connection successful")
                    return True
                    
            except (asyncio.TimeoutError, FileNotFoundError, OSError) as e:
                logger.debug(f"Could not connect to X11 server: {e}")
                # If we can't connect to X server, DISPLAY alone is not enough
                return False
        
        # Check session type
        session_type = os.environ.get('XDG_SESSION_TYPE')
        if session_type == 'x11':
            logger.debug("XDG_SESSION_TYPE indicates X11")
            return True
        
        return False
    
    async def _is_headless_environment(self) -> bool:
        """Check if running in a headless environment."""
        # Check for SSH connection
        if os.environ.get('SSH_CLIENT') or os.environ.get('SSH_TTY'):
            logger.debug("SSH connection detected")
            return True
        
        # Check if DISPLAY and WAYLAND_DISPLAY are both unset
        if not os.environ.get('DISPLAY') and not os.environ.get('WAYLAND_DISPLAY'):
            logger.debug("No display environment variables found")
            return True
        
        # Check terminal type
        term = os.environ.get('TERM', '')
        if term in ['dumb', 'unknown'] or not term:
            logger.debug(f"Headless terminal detected: {term}")
            return True
        
        return False
    
    async def _detect_desktop_environment(self) -> Optional[str]:
        """
        Detect the current desktop environment.
        
        Returns:
            Optional[str]: Desktop environment name or None if unknown
        """
        # Check XDG_CURRENT_DESKTOP first (most reliable)
        current_desktop = os.environ.get('XDG_CURRENT_DESKTOP')
        if current_desktop:
            # Handle multiple values separated by colons
            desktop = current_desktop.split(':')[-1].lower()
            logger.debug(f"XDG_CURRENT_DESKTOP: {desktop}")
            return desktop
        
        # Check other environment variables
        desktop_session = os.environ.get('DESKTOP_SESSION')
        if desktop_session:
            logger.debug(f"DESKTOP_SESSION: {desktop_session}")
            return desktop_session.lower()
        
        gdm_session = os.environ.get('GDMSESSION')
        if gdm_session:
            logger.debug(f"GDMSESSION: {gdm_session}")
            return gdm_session.lower()
        
        # Check for specific desktop environment indicators
        if os.environ.get('KDE_FULL_SESSION'):
            logger.debug("KDE detected via KDE_FULL_SESSION")
            return 'kde'
        
        if os.environ.get('GNOME_DESKTOP_SESSION_ID'):
            logger.debug("GNOME detected via GNOME_DESKTOP_SESSION_ID")
            return 'gnome'
        
        # Try to detect from running processes
        try:
            desktop_processes = {
                'gnome': ['gnome-shell', 'gnome-session'],
                'kde': ['kwin', 'plasma-desktop', 'plasmashell'],
                'xfce': ['xfce4-session', 'xfwm4'],
                'lxde': ['lxsession', 'lxpanel'],
                'mate': ['mate-session', 'mate-panel'],
                'cinnamon': ['cinnamon-session', 'cinnamon'],
                'i3': ['i3'],
                'sway': ['sway']
            }
            
            for desktop, processes in desktop_processes.items():
                for process in processes:
                    try:
                        result = await asyncio.wait_for(
                            asyncio.create_subprocess_exec(
                                'pgrep', '-x', process,
                                stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE
                            ),
                            timeout=1.0
                        )
                        await result.communicate()
                        
                        if result.returncode == 0:
                            logger.debug(f"Desktop environment detected via process: {desktop}")
                            return desktop
                            
                    except (asyncio.TimeoutError, FileNotFoundError, OSError):
                        continue
                        
        except Exception as e:
            logger.debug(f"Could not detect desktop environment from processes: {e}")
        
        logger.debug("Could not determine desktop environment")
        return None
    
    def _get_plugin_recommendations(
        self, 
        display_server: DisplayServer, 
        desktop_env: Optional[str]
    ) -> tuple[Optional[str], List[str]]:
        """
        Get recommended Qt platform plugin and fallbacks.
        
        Args:
            display_server: Detected display server
            desktop_env: Detected desktop environment
            
        Returns:
            Tuple of (recommended_plugin, fallback_plugins)
        """
        if display_server == DisplayServer.WAYLAND:
            # Prefer Wayland plugin for Wayland sessions
            recommended = PlatformPlugin.WAYLAND.value
            fallbacks = [
                PlatformPlugin.XCB.value,  # Fallback to XCB via XWayland
                PlatformPlugin.OFFSCREEN.value,
                PlatformPlugin.MINIMAL.value
            ]
            
        elif display_server == DisplayServer.X11:
            # Prefer XCB plugin for X11 sessions
            recommended = PlatformPlugin.XCB.value
            fallbacks = [
                PlatformPlugin.WAYLAND.value,  # Some X11 systems support Wayland
                PlatformPlugin.OFFSCREEN.value,
                PlatformPlugin.MINIMAL.value
            ]
            
        elif display_server == DisplayServer.HEADLESS:
            # Use offscreen plugin for headless environments
            recommended = PlatformPlugin.OFFSCREEN.value
            fallbacks = [
                PlatformPlugin.MINIMAL.value
            ]
            
        else:
            # Unknown display server - try common plugins
            recommended = PlatformPlugin.XCB.value
            fallbacks = [
                PlatformPlugin.WAYLAND.value,
                PlatformPlugin.OFFSCREEN.value,
                PlatformPlugin.MINIMAL.value
            ]
        
        # Adjust recommendations based on desktop environment
        if desktop_env in ['sway', 'weston'] and display_server != DisplayServer.WAYLAND:
            # These are Wayland compositors, prefer Wayland plugin
            recommended = PlatformPlugin.WAYLAND.value
            fallbacks = [PlatformPlugin.XCB.value, PlatformPlugin.OFFSCREEN.value]
        
        logger.debug(f"Plugin recommendations - Primary: {recommended}, Fallbacks: {fallbacks}")
        return recommended, fallbacks
    
    def _is_cache_valid(self) -> bool:
        """Check if cached platform information is still valid."""
        if self._cached_platform_info is None or self._cache_timestamp is None:
            return False
        
        return (time.time() - self._cache_timestamp) < self._cache_ttl
    
    def invalidate_cache(self) -> None:
        """Invalidate cached platform information."""
        self._cached_platform_info = None
        self._cache_timestamp = None
        logger.debug("Platform detection cache invalidated")


class MockPlatformDetector(PlatformDetector):
    """
    Mock platform detector for testing purposes.
    
    Allows setting predetermined platform information for unit tests.
    """
    
    def __init__(
        self,
        display_server: DisplayServer = DisplayServer.X11,
        desktop_environment: Optional[str] = None,
        environment_variables: Optional[Dict[str, str]] = None
    ):
        """
        Initialize mock platform detector.
        
        Args:
            display_server: Mock display server type
            desktop_environment: Mock desktop environment
            environment_variables: Mock environment variables
        """
        self.mock_display_server = display_server
        self.mock_desktop_environment = desktop_environment
        self.mock_environment_variables = environment_variables or {}
        
    async def detect_platform(self) -> PlatformInfo:
        """Return mock platform information."""
        recommended_plugin, fallback_plugins = self._get_mock_recommendations()
        
        return PlatformInfo(
            display_server=self.mock_display_server,
            desktop_environment=self.mock_desktop_environment,
            recommended_plugin=recommended_plugin,
            fallback_plugins=fallback_plugins,
            environment_variables=self.mock_environment_variables,
            detection_timestamp=time.time()
        )
    
    async def detect_display_server(self) -> DisplayServer:
        """Return mock display server."""
        return self.mock_display_server
    
    def get_environment_info(self) -> Dict[str, str]:
        """Return mock environment variables."""
        return self.mock_environment_variables.copy()
    
    def _get_mock_recommendations(self) -> tuple[Optional[str], List[str]]:
        """Get mock plugin recommendations."""
        if self.mock_display_server == DisplayServer.WAYLAND:
            return PlatformPlugin.WAYLAND.value, [PlatformPlugin.XCB.value]
        elif self.mock_display_server == DisplayServer.X11:
            return PlatformPlugin.XCB.value, [PlatformPlugin.WAYLAND.value]
        elif self.mock_display_server == DisplayServer.HEADLESS:
            return PlatformPlugin.OFFSCREEN.value, [PlatformPlugin.MINIMAL.value]
        else:
            return PlatformPlugin.XCB.value, [PlatformPlugin.WAYLAND.value]