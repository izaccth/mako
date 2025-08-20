"""
Unit tests for GUI platform detection functionality.

Tests platform detection logic with mocked environments to ensure
proper identification of display servers and desktop environments.
"""

import asyncio
import os
import pytest
import time
from unittest.mock import Mock, patch, AsyncMock, MagicMock
from typing import Dict, Optional

from src.gui.platform_detection import LinuxPlatformDetector, MockPlatformDetector
from src.gui.platform_models import DisplayServer, PlatformInfo
from src.config.error_handling import PlatformDetectionError


class TestLinuxPlatformDetector:
    """Test cases for LinuxPlatformDetector."""
    
    @pytest.fixture
    def detector(self):
        """Create a platform detector instance."""
        return LinuxPlatformDetector(timeout=1.0)
    
    @pytest.fixture
    def mock_env_vars(self):
        """Mock environment variables for testing."""
        return {
            'DISPLAY': ':0',
            'XDG_SESSION_TYPE': 'x11',
            'XDG_CURRENT_DESKTOP': 'GNOME',
            'DESKTOP_SESSION': 'gnome',
            'TERM': 'xterm-256color'
        }
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_detect_x11_session(self, detector):
        """Test X11 session detection."""
        with patch.dict(os.environ, {'DISPLAY': ':0', 'XDG_SESSION_TYPE': 'x11'}):
            with patch('asyncio.create_subprocess_exec') as mock_subprocess:
                # Mock successful xset command
                mock_process = AsyncMock()
                mock_process.communicate.return_value = (b'', b'')
                mock_process.returncode = 0
                mock_subprocess.return_value = mock_process
                
                result = await detector.detect_display_server()
                assert result == DisplayServer.X11
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_detect_wayland_session(self, detector):
        """Test Wayland session detection."""
        with patch.dict(os.environ, {'WAYLAND_DISPLAY': 'wayland-0', 'XDG_SESSION_TYPE': 'wayland'}):
            result = await detector.detect_display_server()
            assert result == DisplayServer.WAYLAND
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_detect_headless_environment(self, detector):
        """Test headless environment detection."""
        # Clear display environment variables
        env_vars = {k: v for k, v in os.environ.items() 
                   if k not in ['DISPLAY', 'WAYLAND_DISPLAY']}
        env_vars['SSH_CLIENT'] = '192.168.1.100 12345 22'
        
        with patch.dict(os.environ, env_vars, clear=True):
            result = await detector.detect_display_server()
            assert result == DisplayServer.HEADLESS
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_detect_wayland_via_compositor_process(self, detector):
        """Test Wayland detection via compositor process."""
        # Set DISPLAY to indicate we're not in a completely headless environment
        with patch.dict(os.environ, {'DISPLAY': ':0'}, clear=True):
            with patch('asyncio.create_subprocess_exec') as mock_subprocess:
                # Mock pgrep finding wayland compositor
                mock_process = AsyncMock()
                mock_process.communicate.return_value = (b'1234\n', b'')
                mock_process.returncode = 0
                mock_subprocess.return_value = mock_process
                
                result = await detector._is_wayland_session()
                assert result is True
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_detect_desktop_environment_gnome(self, detector):
        """Test GNOME desktop environment detection."""
        with patch.dict(os.environ, {'XDG_CURRENT_DESKTOP': 'GNOME'}):
            result = await detector._detect_desktop_environment()
            assert result == 'gnome'
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_detect_desktop_environment_kde(self, detector):
        """Test KDE desktop environment detection."""
        with patch.dict(os.environ, {'KDE_FULL_SESSION': 'true', 'XDG_CURRENT_DESKTOP': 'KDE'}):
            result = await detector._detect_desktop_environment()
            assert result == 'kde'
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_detect_desktop_environment_via_process(self, detector):
        """Test desktop environment detection via running processes."""
        with patch.dict(os.environ, {}, clear=True):
            with patch('asyncio.create_subprocess_exec') as mock_subprocess:
                # Mock pgrep finding gnome-shell
                mock_process = AsyncMock()
                mock_process.communicate.return_value = (b'1234\n', b'')
                mock_process.returncode = 0
                mock_subprocess.return_value = mock_process
                
                result = await detector._detect_desktop_environment()
                assert result == 'gnome'
    
    @pytest.mark.unit
    def test_get_environment_info(self, detector, mock_env_vars):
        """Test environment variable collection."""
        with patch.dict(os.environ, mock_env_vars):
            env_info = detector.get_environment_info()
            
            assert 'DISPLAY' in env_info
            assert 'XDG_SESSION_TYPE' in env_info
            assert 'XDG_CURRENT_DESKTOP' in env_info
            assert env_info['DISPLAY'] == ':0'
            assert env_info['XDG_SESSION_TYPE'] == 'x11'
    
    @pytest.mark.unit
    def test_plugin_recommendations_x11(self, detector):
        """Test plugin recommendations for X11."""
        recommended, fallbacks = detector._get_plugin_recommendations(
            DisplayServer.X11, 'gnome'
        )
        
        assert recommended == 'xcb'
        assert 'wayland' in fallbacks
        assert 'offscreen' in fallbacks
    
    @pytest.mark.unit
    def test_plugin_recommendations_wayland(self, detector):
        """Test plugin recommendations for Wayland."""
        recommended, fallbacks = detector._get_plugin_recommendations(
            DisplayServer.WAYLAND, 'gnome'
        )
        
        assert recommended == 'wayland'
        assert 'xcb' in fallbacks
        assert 'offscreen' in fallbacks
    
    @pytest.mark.unit
    def test_plugin_recommendations_headless(self, detector):
        """Test plugin recommendations for headless environment."""
        recommended, fallbacks = detector._get_plugin_recommendations(
            DisplayServer.HEADLESS, None
        )
        
        assert recommended == 'offscreen'
        assert 'minimal' in fallbacks
    
    @pytest.mark.unit
    def test_plugin_recommendations_wayland_compositor(self, detector):
        """Test plugin recommendations for Wayland compositor desktop."""
        recommended, fallbacks = detector._get_plugin_recommendations(
            DisplayServer.X11, 'sway'  # Sway is a Wayland compositor
        )
        
        assert recommended == 'wayland'
        assert 'xcb' in fallbacks
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_detect_platform_full_flow(self, detector, mock_env_vars):
        """Test complete platform detection flow."""
        with patch.dict(os.environ, mock_env_vars):
            with patch('asyncio.create_subprocess_exec') as mock_subprocess:
                # Mock successful xset command for X11 detection
                mock_process = AsyncMock()
                mock_process.communicate.return_value = (b'', b'')
                mock_process.returncode = 0
                mock_subprocess.return_value = mock_process
                
                platform_info = await detector.detect_platform()
                
                assert isinstance(platform_info, PlatformInfo)
                assert platform_info.display_server == DisplayServer.X11
                assert platform_info.desktop_environment == 'gnome'
                assert platform_info.recommended_plugin == 'xcb'
                assert 'wayland' in platform_info.fallback_plugins
                assert platform_info.detection_timestamp is not None
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_platform_detection_caching(self, detector):
        """Test platform detection result caching."""
        with patch.dict(os.environ, {'DISPLAY': ':0', 'XDG_SESSION_TYPE': 'x11', 'XDG_CURRENT_DESKTOP': 'GNOME'}):
            with patch('asyncio.create_subprocess_exec') as mock_subprocess:
                mock_process = AsyncMock()
                mock_process.communicate.return_value = (b'', b'')
                mock_process.returncode = 0
                mock_subprocess.return_value = mock_process
                
                # First call should perform detection
                result1 = await detector.detect_platform()
                first_call_count = mock_subprocess.call_count
                
                # Second call should use cache
                result2 = await detector.detect_platform()
                second_call_count = mock_subprocess.call_count
                
                assert result1 == result2
                # Should not make additional subprocess calls due to caching
                assert second_call_count == first_call_count
    
    @pytest.mark.unit
    def test_cache_invalidation(self, detector):
        """Test cache invalidation functionality."""
        # Set up cache
        detector._cached_platform_info = Mock()
        detector._cache_timestamp = time.time()
        
        assert detector._is_cache_valid() is True
        
        # Invalidate cache
        detector.invalidate_cache()
        
        assert detector._cached_platform_info is None
        assert detector._cache_timestamp is None
        assert detector._is_cache_valid() is False
    
    @pytest.mark.unit
    def test_cache_expiry(self, detector):
        """Test cache expiry based on TTL."""
        # Set up expired cache
        detector._cached_platform_info = Mock()
        detector._cache_timestamp = time.time() - 100  # 100 seconds ago
        detector._cache_ttl = 30  # 30 second TTL
        
        assert detector._is_cache_valid() is False
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_timeout_handling(self, detector):
        """Test timeout handling in subprocess calls."""
        with patch.dict(os.environ, {'DISPLAY': ':0'}):
            with patch('asyncio.create_subprocess_exec') as mock_subprocess:
                # Mock subprocess that times out
                mock_subprocess.side_effect = asyncio.TimeoutError()
                
                # Should not raise exception, should handle gracefully
                result = await detector._is_x11_session()
                assert result is False
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_subprocess_error_handling(self, detector):
        """Test handling of subprocess errors."""
        with patch.dict(os.environ, {'DISPLAY': ':0'}):
            with patch('asyncio.create_subprocess_exec') as mock_subprocess:
                # Mock subprocess that raises OSError
                mock_subprocess.side_effect = OSError("Command not found")
                
                # Should not raise exception, should handle gracefully
                result = await detector._is_x11_session()
                assert result is False
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_platform_detection_error_handling(self, detector):
        """Test error handling in platform detection."""
        with patch.object(detector, 'detect_display_server', side_effect=Exception("Test error")):
            with pytest.raises(PlatformDetectionError):
                await detector.detect_platform()


class TestMockPlatformDetector:
    """Test cases for MockPlatformDetector."""
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_mock_x11_detection(self):
        """Test mock X11 platform detection."""
        detector = MockPlatformDetector(
            display_server=DisplayServer.X11,
            desktop_environment='gnome',
            environment_variables={'DISPLAY': ':0'}
        )
        
        platform_info = await detector.detect_platform()
        
        assert platform_info.display_server == DisplayServer.X11
        assert platform_info.desktop_environment == 'gnome'
        assert platform_info.recommended_plugin == 'xcb'
        assert 'wayland' in platform_info.fallback_plugins
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_mock_wayland_detection(self):
        """Test mock Wayland platform detection."""
        detector = MockPlatformDetector(
            display_server=DisplayServer.WAYLAND,
            desktop_environment='gnome',
            environment_variables={'WAYLAND_DISPLAY': 'wayland-0'}
        )
        
        platform_info = await detector.detect_platform()
        
        assert platform_info.display_server == DisplayServer.WAYLAND
        assert platform_info.desktop_environment == 'gnome'
        assert platform_info.recommended_plugin == 'wayland'
        assert 'xcb' in platform_info.fallback_plugins
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_mock_headless_detection(self):
        """Test mock headless platform detection."""
        detector = MockPlatformDetector(
            display_server=DisplayServer.HEADLESS,
            environment_variables={'SSH_CLIENT': '192.168.1.100'}
        )
        
        platform_info = await detector.detect_platform()
        
        assert platform_info.display_server == DisplayServer.HEADLESS
        assert platform_info.recommended_plugin == 'offscreen'
        assert 'minimal' in platform_info.fallback_plugins
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_mock_display_server_detection(self):
        """Test mock display server detection."""
        detector = MockPlatformDetector(display_server=DisplayServer.WAYLAND)
        
        result = await detector.detect_display_server()
        assert result == DisplayServer.WAYLAND
    
    @pytest.mark.unit
    def test_mock_environment_info(self):
        """Test mock environment variable retrieval."""
        env_vars = {'DISPLAY': ':0', 'XDG_SESSION_TYPE': 'x11'}
        detector = MockPlatformDetector(environment_variables=env_vars)
        
        result = detector.get_environment_info()
        assert result == env_vars
        
        # Ensure it returns a copy, not the original
        result['NEW_VAR'] = 'test'
        assert 'NEW_VAR' not in detector.mock_environment_variables


class TestPlatformDetectionIntegration:
    """Integration tests for platform detection."""
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_real_environment_detection(self):
        """Test detection in real environment (if available)."""
        detector = LinuxPlatformDetector(timeout=2.0)
        
        try:
            platform_info = await detector.detect_platform()
            
            # Basic validation - should not crash and return valid data
            assert isinstance(platform_info, PlatformInfo)
            assert isinstance(platform_info.display_server, DisplayServer)
            assert platform_info.detection_timestamp is not None
            assert isinstance(platform_info.environment_variables, dict)
            
        except PlatformDetectionError:
            # This is acceptable in test environments
            pytest.skip("Platform detection not available in test environment")
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_multiple_detectors_consistency(self):
        """Test that multiple detector instances give consistent results."""
        detector1 = LinuxPlatformDetector(timeout=1.0)
        detector2 = LinuxPlatformDetector(timeout=1.0)
        
        try:
            result1 = await detector1.detect_platform()
            result2 = await detector2.detect_platform()
            
            # Results should be consistent (ignoring timestamps)
            assert result1.display_server == result2.display_server
            assert result1.desktop_environment == result2.desktop_environment
            assert result1.recommended_plugin == result2.recommended_plugin
            
        except PlatformDetectionError:
            pytest.skip("Platform detection not available in test environment")


class TestPlatformDetectionEdgeCases:
    """Test edge cases and error conditions."""
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_empty_environment(self):
        """Test detection with empty environment."""
        detector = LinuxPlatformDetector(timeout=1.0)
        
        with patch.dict(os.environ, {}, clear=True):
            result = await detector.detect_display_server()
            # Should default to headless when no environment variables
            assert result == DisplayServer.HEADLESS
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_conflicting_environment_variables(self):
        """Test detection with conflicting environment variables."""
        detector = LinuxPlatformDetector(timeout=1.0)
        
        # Set both X11 and Wayland indicators
        conflicting_env = {
            'DISPLAY': ':0',
            'WAYLAND_DISPLAY': 'wayland-0',
            'XDG_SESSION_TYPE': 'x11'  # Conflicts with Wayland display
        }
        
        with patch.dict(os.environ, conflicting_env):
            # Should prefer Wayland when WAYLAND_DISPLAY is set
            result = await detector.detect_display_server()
            assert result == DisplayServer.WAYLAND
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_unknown_desktop_environment(self):
        """Test handling of unknown desktop environment."""
        detector = LinuxPlatformDetector(timeout=1.0)
        
        with patch.dict(os.environ, {'XDG_CURRENT_DESKTOP': 'UNKNOWN_DE'}):
            result = await detector._detect_desktop_environment()
            assert result == 'unknown_de'
    
    @pytest.mark.unit
    def test_plugin_recommendations_unknown_display_server(self):
        """Test plugin recommendations for unknown display server."""
        detector = LinuxPlatformDetector()
        
        recommended, fallbacks = detector._get_plugin_recommendations(
            DisplayServer.UNKNOWN, None
        )
        
        # Should default to xcb with common fallbacks
        assert recommended == 'xcb'
        assert 'wayland' in fallbacks
        assert 'offscreen' in fallbacks