"""
Tests for GUI platform compatibility monitoring and logging integration.

This module tests the integration of platform compatibility components with
the monitoring system, including metrics collection, health checks, and
detailed logging for troubleshooting.
"""

import asyncio
import pytest
import time
from unittest.mock import Mock, patch, MagicMock
from typing import Dict, Any, List

from src.gui.platform_compatibility import PlatformCompatibilityManager
from src.gui.initialization_service import GuiInitializationService
from src.gui.platform_diagnostics import LinuxPlatformDiagnostics
from src.gui.platform_models import (
    PlatformInfo,
    DependencyStatus,
    GuiInitResult,
    InitializationAttempt,
    DisplayServer,
    PlatformPlugin
)
from src.config.schemas import ApplicationConfig, GuiConfig
from src.config.monitoring import MonitoringManager, PerformanceMonitor, ComponentHealthMonitor


class TestPlatformCompatibilityMonitoring:
    """Test monitoring integration for platform compatibility manager."""
    
    @pytest.fixture
    def mock_monitoring_manager(self):
        """Create mock monitoring manager."""
        monitoring_manager = Mock(spec=MonitoringManager)
        monitoring_manager.performance_monitor = Mock(spec=PerformanceMonitor)
        monitoring_manager.health_monitor = Mock(spec=ComponentHealthMonitor)
        monitoring_manager.register_component = Mock()
        monitoring_manager.record_performance = Mock()
        monitoring_manager.measure_operation = Mock()
        
        # Mock context manager for measure_operation
        context_manager = Mock()
        context_manager.__enter__ = Mock(return_value=context_manager)
        context_manager.__exit__ = Mock(return_value=None)
        monitoring_manager.measure_operation.return_value = context_manager
        
        return monitoring_manager
    
    @pytest.fixture
    def config(self):
        """Create test configuration."""
        return ApplicationConfig(
            gui=GuiConfig(
                platform_detection_timeout=5.0,
                initialization_retries=2,
                enable_fallback=True
            )
        )
    
    @pytest.fixture
    def platform_manager(self, config, mock_monitoring_manager):
        """Create platform compatibility manager with mocked monitoring."""
        with patch('src.gui.platform_compatibility.get_monitoring_manager', 
                  return_value=mock_monitoring_manager):
            manager = PlatformCompatibilityManager(config)
            return manager
    
    @pytest.mark.asyncio
    async def test_platform_detection_monitoring(self, platform_manager, mock_monitoring_manager):
        """Test that platform detection is properly monitored."""
        # Mock platform detector
        mock_platform_info = PlatformInfo(
            display_server=DisplayServer.X11,
            desktop_environment="GNOME",
            recommended_plugin="xcb"
        )
        
        with patch.object(platform_manager.platform_detector, 'detect_platform',
                         return_value=mock_platform_info):
            
            result = await platform_manager.detect_platform()
            
            # Verify monitoring integration
            mock_monitoring_manager.register_component.assert_called_with("gui_platform_compatibility")
            mock_monitoring_manager.measure_operation.assert_called()
            mock_monitoring_manager.health_monitor.record_success.assert_called_with("gui_platform_compatibility")
            
            # Verify result
            assert result == mock_platform_info
            assert platform_manager._platform_detection_count == 1
    
    @pytest.mark.asyncio
    async def test_platform_detection_error_monitoring(self, platform_manager, mock_monitoring_manager):
        """Test that platform detection errors are properly monitored."""
        # Mock platform detector to raise exception
        test_error = Exception("Platform detection failed")
        
        with patch.object(platform_manager.platform_detector, 'detect_platform',
                         side_effect=test_error):
            
            with pytest.raises(Exception):
                await platform_manager.detect_platform()
            
            # Verify error monitoring
            mock_monitoring_manager.record_performance.assert_called()
            mock_monitoring_manager.health_monitor.record_error.assert_called_with(
                "gui_platform_compatibility",
                "Platform detection failed: Platform detection failed"
            )
    
    @pytest.mark.asyncio
    async def test_dependency_validation_monitoring(self, platform_manager, mock_monitoring_manager):
        """Test that dependency validation is properly monitored."""
        # Mock dependency validator
        mock_dependency_status = DependencyStatus(
            xcb_cursor_available=True,
            wayland_available=False,
            x11_available=True
        )
        
        with patch.object(platform_manager.dependency_validator, 'validate_all_dependencies',
                         return_value=mock_dependency_status), \
             patch.object(platform_manager.dependency_validator, 'get_qt_platform_plugins',
                         return_value=['xcb', 'offscreen']):
            
            result = await platform_manager.validate_dependencies()
            
            # Verify monitoring integration
            mock_monitoring_manager.measure_operation.assert_called()
            mock_monitoring_manager.health_monitor.record_success.assert_called_with("gui_platform_compatibility")
            
            # Verify result
            assert result == mock_dependency_status
            assert platform_manager._dependency_validation_count == 1
    
    @pytest.mark.asyncio
    async def test_cached_results_monitoring(self, platform_manager, mock_monitoring_manager):
        """Test that cached results are properly monitored."""
        # Set up cached platform info
        mock_platform_info = PlatformInfo(
            display_server=DisplayServer.X11,
            desktop_environment="GNOME",
            recommended_plugin="xcb"
        )
        platform_manager.detected_platform = mock_platform_info
        
        result = await platform_manager.detect_platform()
        
        # Verify cache hit monitoring
        mock_monitoring_manager.record_performance.assert_called()
        call_args = mock_monitoring_manager.record_performance.call_args
        assert call_args[0][0] == "platform_detection_cached"  # operation name
        assert call_args[1]['cache_hit'] is True
        
        assert result == mock_platform_info
    
    @pytest.mark.asyncio
    async def test_qt_platform_configuration_monitoring(self, platform_manager, mock_monitoring_manager):
        """Test that Qt platform configuration is properly monitored."""
        # Set up mocks
        mock_platform_info = PlatformInfo(
            display_server=DisplayServer.X11,
            desktop_environment="GNOME",
            recommended_plugin="xcb"
        )
        mock_dependency_status = DependencyStatus(xcb_cursor_available=True)
        
        platform_manager.detected_platform = mock_platform_info
        platform_manager.dependency_status = mock_dependency_status
        platform_manager.available_plugins = ['xcb', 'wayland']
        
        with patch.object(platform_manager, '_try_configure_plugin') as mock_configure:
            from src.gui.platform_compatibility import PluginAttemptResult
            mock_configure.return_value = PluginAttemptResult(
                plugin_name="xcb",
                success=True,
                configuration_applied=True
            )
            
            result = await platform_manager.configure_qt_platform()
            
            # Verify monitoring
            assert mock_monitoring_manager.record_performance.called
            mock_monitoring_manager.health_monitor.record_success.assert_called_with("gui_platform_compatibility")
            
            assert result is True
            assert platform_manager._plugin_configuration_attempts > 0
            assert platform_manager._successful_configurations > 0
    
    def test_get_platform_compatibility_metrics(self, platform_manager, mock_monitoring_manager):
        """Test platform compatibility metrics collection."""
        # Set up some state
        platform_manager._platform_detection_count = 3
        platform_manager._dependency_validation_count = 2
        platform_manager._plugin_configuration_attempts = 5
        platform_manager._successful_configurations = 4
        platform_manager.available_plugins = ['xcb', 'wayland', 'offscreen']
        
        # Mock performance stats
        mock_stats = {
            'total_operations': 10,
            'success_count': 8,
            'error_count': 2,
            'avg_duration_ms': 150.5
        }
        mock_monitoring_manager.performance_monitor.get_component_stats.return_value = mock_stats
        
        # Mock health status
        from src.config.monitoring import ComponentHealth
        mock_health = ComponentHealth(
            component="gui_platform_compatibility",
            status="healthy",
            last_error=None,
            error_count=0,
            last_success=None,
            uptime_seconds=3600
        )
        mock_monitoring_manager.health_monitor.get_component_health.return_value = mock_health
        
        metrics = platform_manager.get_platform_compatibility_metrics()
        
        # Verify metrics structure
        assert metrics['platform_detection_count'] == 3
        assert metrics['dependency_validation_count'] == 2
        assert metrics['plugin_configuration_attempts'] == 5
        assert metrics['successful_configurations'] == 4
        assert metrics['plugin_success_rate'] == 0.8
        assert metrics['available_plugins'] == ['xcb', 'wayland', 'offscreen']
        assert metrics['performance_stats'] == mock_stats
        assert metrics['health_status'] == mock_health


class TestGuiInitializationServiceMonitoring:
    """Test monitoring integration for GUI initialization service."""
    
    @pytest.fixture
    def mock_monitoring_manager(self):
        """Create mock monitoring manager."""
        monitoring_manager = Mock(spec=MonitoringManager)
        monitoring_manager.performance_monitor = Mock(spec=PerformanceMonitor)
        monitoring_manager.health_monitor = Mock(spec=ComponentHealthMonitor)
        monitoring_manager.register_component = Mock()
        monitoring_manager.record_performance = Mock()
        monitoring_manager.measure_operation = Mock()
        
        # Mock context manager for measure_operation
        context_manager = Mock()
        context_manager.__enter__ = Mock(return_value=context_manager)
        context_manager.__exit__ = Mock(return_value=None)
        monitoring_manager.measure_operation.return_value = context_manager
        
        return monitoring_manager
    
    @pytest.fixture
    def mock_platform_manager(self, mock_monitoring_manager):
        """Create mock platform compatibility manager."""
        platform_manager = Mock()
        platform_manager.config = ApplicationConfig()
        platform_manager.gui_config = GuiConfig()
        platform_manager.get_fallback_plugins.return_value = ['xcb', 'wayland']
        platform_manager.get_platform_compatibility_metrics.return_value = {}
        return platform_manager
    
    @pytest.fixture
    def gui_service(self, mock_platform_manager, mock_monitoring_manager):
        """Create GUI initialization service with mocked monitoring."""
        with patch('src.gui.initialization_service.get_monitoring_manager', 
                  return_value=mock_monitoring_manager):
            service = GuiInitializationService(mock_platform_manager)
            return service
    
    @pytest.mark.asyncio
    async def test_gui_initialization_success_monitoring(self, gui_service, mock_monitoring_manager):
        """Test successful GUI initialization monitoring."""
        config = ApplicationConfig()
        
        # Mock successful initialization
        with patch.object(gui_service, '_ensure_platform_compatibility'), \
             patch.object(gui_service, '_try_plugin_with_retries') as mock_try_plugin:
            
            mock_result = GuiInitResult(
                success=True,
                plugin_used="xcb",
                application=Mock()
            )
            mock_try_plugin.return_value = mock_result
            
            result = await gui_service.initialize_gui(config)
            
            # Verify monitoring integration
            mock_monitoring_manager.register_component.assert_called_with("gui_initialization_service")
            mock_monitoring_manager.measure_operation.assert_called()
            mock_monitoring_manager.record_performance.assert_called()
            mock_monitoring_manager.health_monitor.record_success.assert_called_with("gui_initialization_service")
            
            # Verify metrics tracking
            assert gui_service._total_initialization_attempts == 1
            assert gui_service._successful_initializations == 1
            assert gui_service._failed_initializations == 0
            assert result.success is True
    
    @pytest.mark.asyncio
    async def test_gui_initialization_failure_monitoring(self, gui_service, mock_monitoring_manager):
        """Test failed GUI initialization monitoring."""
        config = ApplicationConfig()
        
        # Mock failed initialization (no plugins available)
        gui_service.platform_manager.get_fallback_plugins.return_value = []
        
        with patch.object(gui_service, '_ensure_platform_compatibility'):
            result = await gui_service.initialize_gui(config)
            
            # Verify error monitoring
            mock_monitoring_manager.record_performance.assert_called()
            call_args = mock_monitoring_manager.record_performance.call_args
            assert call_args[1]['success'] is False
            assert "No Qt platform plugins available" in call_args[1]['error']
            
            # Verify metrics tracking
            assert gui_service._total_initialization_attempts == 1
            assert gui_service._successful_initializations == 0
            assert gui_service._failed_initializations == 1
            assert result.success is False
    
    def test_get_gui_initialization_metrics(self, gui_service, mock_monitoring_manager):
        """Test GUI initialization metrics collection."""
        # Set up some state
        gui_service._total_initialization_attempts = 10
        gui_service._successful_initializations = 8
        gui_service._failed_initializations = 2
        
        # Mock performance stats
        mock_stats = {
            'total_operations': 15,
            'success_count': 12,
            'error_count': 3,
            'avg_duration_ms': 250.0
        }
        mock_monitoring_manager.performance_monitor.get_component_stats.return_value = mock_stats
        
        # Mock health status
        from src.config.monitoring import ComponentHealth
        mock_health = ComponentHealth(
            component="gui_initialization_service",
            status="healthy",
            last_error=None,
            error_count=0,
            last_success=None,
            uptime_seconds=1800
        )
        mock_monitoring_manager.health_monitor.get_component_health.return_value = mock_health
        
        metrics = gui_service.get_gui_initialization_metrics()
        
        # Verify metrics structure
        assert metrics['total_initialization_attempts'] == 10
        assert metrics['successful_initializations'] == 8
        assert metrics['failed_initializations'] == 2
        assert metrics['success_rate'] == 0.8
        assert metrics['failure_rate'] == 0.2
        assert metrics['performance_stats'] == mock_stats
        assert metrics['health_status'] == mock_health
    
    def test_get_gui_health_check_healthy(self, gui_service, mock_monitoring_manager):
        """Test GUI health check for healthy status."""
        # Set up healthy state
        gui_service._total_initialization_attempts = 10
        gui_service._successful_initializations = 9
        gui_service._failed_initializations = 1
        gui_service.current_application = Mock()  # Active application
        
        # Mock component health
        from src.config.monitoring import ComponentHealth
        mock_health = ComponentHealth(
            component="gui_initialization_service",
            status="healthy",
            last_error=None,
            error_count=0,
            last_success=None,
            uptime_seconds=3600
        )
        mock_monitoring_manager.health_monitor.get_component_health.return_value = mock_health
        
        health_check = gui_service.get_gui_health_check()
        
        assert health_check['status'] == 'healthy'
        assert len(health_check['issues']) == 0
        assert health_check['component_health'] is not None
        assert 'recommendations' in health_check
    
    def test_get_gui_health_check_unhealthy(self, gui_service, mock_monitoring_manager):
        """Test GUI health check for unhealthy status."""
        # Set up unhealthy state
        gui_service._total_initialization_attempts = 10
        gui_service._successful_initializations = 3  # Low success rate
        gui_service._failed_initializations = 7
        gui_service.current_application = None  # No active application
        
        # Add recent failures
        for i in range(5):
            attempt = InitializationAttempt(
                plugin_name=f"plugin_{i}",
                success=False,
                timestamp=time.time(),
                error_message="Test failure"
            )
            gui_service.initialization_attempts.append(attempt)
        
        # Mock component health
        from src.config.monitoring import ComponentHealth
        mock_health = ComponentHealth(
            component="gui_initialization_service",
            status="unhealthy",
            last_error="Multiple failures",
            error_count=7,
            last_success=None,
            uptime_seconds=1800
        )
        mock_monitoring_manager.health_monitor.get_component_health.return_value = mock_health
        
        health_check = gui_service.get_gui_health_check()
        
        assert health_check['status'] == 'unhealthy'
        assert len(health_check['issues']) > 0
        assert any('success rate' in issue for issue in health_check['issues'])
        assert any('No active QApplication' in issue for issue in health_check['issues'])
        assert len(health_check['recommendations']) > 0


class TestPlatformDiagnosticsMonitoring:
    """Test monitoring integration for platform diagnostics."""
    
    @pytest.fixture
    def mock_monitoring_manager(self):
        """Create mock monitoring manager."""
        monitoring_manager = Mock(spec=MonitoringManager)
        monitoring_manager.performance_monitor = Mock(spec=PerformanceMonitor)
        monitoring_manager.health_monitor = Mock(spec=ComponentHealthMonitor)
        monitoring_manager.register_component = Mock()
        monitoring_manager.record_performance = Mock()
        monitoring_manager.measure_operation = Mock()
        
        # Mock context manager for measure_operation
        context_manager = Mock()
        context_manager.__enter__ = Mock(return_value=context_manager)
        context_manager.__exit__ = Mock(return_value=None)
        monitoring_manager.measure_operation.return_value = context_manager
        
        return monitoring_manager
    
    @pytest.fixture
    def diagnostics(self, mock_monitoring_manager):
        """Create platform diagnostics with mocked monitoring."""
        with patch('src.gui.platform_diagnostics.get_monitoring_manager', 
                  return_value=mock_monitoring_manager):
            return LinuxPlatformDiagnostics()
    
    def test_diagnostic_report_generation_monitoring(self, diagnostics, mock_monitoring_manager):
        """Test diagnostic report generation monitoring."""
        # Create test data
        platform_info = PlatformInfo(
            display_server=DisplayServer.X11,
            desktop_environment="GNOME",
            recommended_plugin="xcb"
        )
        dependency_status = DependencyStatus(xcb_cursor_available=True)
        initialization_attempts = [
            InitializationAttempt(
                plugin_name="xcb",
                success=True,
                timestamp=time.time()
            )
        ]
        
        # Mock system information collection
        with patch.object(diagnostics, '_collect_system_information', return_value={}), \
             patch.object(diagnostics, '_generate_recommendations', return_value=[]), \
             patch.object(diagnostics, 'get_installation_instructions', return_value=[]):
            
            report = diagnostics.generate_diagnostic_report(
                platform_info, dependency_status, initialization_attempts
            )
            
            # Verify monitoring integration
            mock_monitoring_manager.register_component.assert_called_with("gui_platform_diagnostics")
            mock_monitoring_manager.measure_operation.assert_called()
            mock_monitoring_manager.record_performance.assert_called()
            mock_monitoring_manager.health_monitor.record_success.assert_called_with("gui_platform_diagnostics")
            
            # Verify report structure
            assert report.platform_info == platform_info
            assert report.dependency_status == dependency_status
            assert report.initialization_attempts == initialization_attempts
    
    def test_diagnostic_report_generation_error_monitoring(self, diagnostics, mock_monitoring_manager):
        """Test diagnostic report generation error monitoring."""
        # Create test data
        platform_info = PlatformInfo(
            display_server=DisplayServer.X11,
            desktop_environment="GNOME",
            recommended_plugin="xcb"
        )
        dependency_status = DependencyStatus(xcb_cursor_available=True)
        initialization_attempts = []
        
        # Mock system information collection to raise exception
        test_error = Exception("System info collection failed")
        
        with patch.object(diagnostics, '_collect_system_information', side_effect=test_error):
            
            with pytest.raises(Exception):
                diagnostics.generate_diagnostic_report(
                    platform_info, dependency_status, initialization_attempts
                )
            
            # Verify error monitoring
            mock_monitoring_manager.record_performance.assert_called()
            call_args = mock_monitoring_manager.record_performance.call_args
            assert call_args[1]['success'] is False
            assert "System info collection failed" in call_args[1]['error']
            
            mock_monitoring_manager.health_monitor.record_error.assert_called_with(
                "gui_platform_diagnostics",
                "Failed to generate diagnostic report: System info collection failed"
            )


class TestIntegratedMonitoringWorkflow:
    """Test integrated monitoring workflow across all components."""
    
    @pytest.fixture
    def mock_monitoring_manager(self):
        """Create comprehensive mock monitoring manager."""
        monitoring_manager = Mock(spec=MonitoringManager)
        monitoring_manager.performance_monitor = Mock(spec=PerformanceMonitor)
        monitoring_manager.health_monitor = Mock(spec=ComponentHealthMonitor)
        monitoring_manager.register_component = Mock()
        monitoring_manager.record_performance = Mock()
        monitoring_manager.measure_operation = Mock()
        
        # Mock context manager for measure_operation
        context_manager = Mock()
        context_manager.__enter__ = Mock(return_value=context_manager)
        context_manager.__exit__ = Mock(return_value=None)
        monitoring_manager.measure_operation.return_value = context_manager
        
        # Mock component stats
        monitoring_manager.performance_monitor.get_component_stats.return_value = {
            'total_operations': 5,
            'success_count': 4,
            'error_count': 1,
            'avg_duration_ms': 200.0
        }
        
        # Mock health status
        from src.config.monitoring import ComponentHealth
        mock_health = ComponentHealth(
            component="test_component",
            status="healthy",
            last_error=None,
            error_count=0,
            last_success=None,
            uptime_seconds=3600
        )
        monitoring_manager.health_monitor.get_component_health.return_value = mock_health
        
        return monitoring_manager
    
    @pytest.mark.asyncio
    async def test_end_to_end_monitoring_workflow(self, mock_monitoring_manager):
        """Test complete monitoring workflow from platform detection to GUI initialization."""
        config = ApplicationConfig(
            gui=GuiConfig(
                platform_detection_timeout=5.0,
                initialization_retries=1,
                enable_fallback=True
            )
        )
        
        with patch('src.gui.platform_compatibility.get_monitoring_manager', 
                  return_value=mock_monitoring_manager), \
             patch('src.gui.initialization_service.get_monitoring_manager', 
                  return_value=mock_monitoring_manager), \
             patch('src.gui.platform_diagnostics.get_monitoring_manager', 
                  return_value=mock_monitoring_manager):
            
            # Create components
            platform_manager = PlatformCompatibilityManager(config)
            gui_service = GuiInitializationService(platform_manager)
            diagnostics = LinuxPlatformDiagnostics()
            
            # Mock platform detection
            mock_platform_info = PlatformInfo(
                display_server=DisplayServer.X11,
                desktop_environment="GNOME",
                recommended_plugin="xcb"
            )
            
            with patch.object(platform_manager.platform_detector, 'detect_platform',
                             return_value=mock_platform_info), \
                 patch.object(platform_manager.dependency_validator, 'validate_all_dependencies',
                             return_value=DependencyStatus(xcb_cursor_available=True)), \
                 patch.object(platform_manager.dependency_validator, 'get_qt_platform_plugins',
                             return_value=['xcb']), \
                 patch.object(platform_manager, '_try_configure_plugin') as mock_configure:
                
                from src.gui.platform_compatibility import PluginAttemptResult
                mock_configure.return_value = PluginAttemptResult(
                    plugin_name="xcb",
                    success=True,
                    configuration_applied=True
                )
                
                # Run platform detection and configuration
                await platform_manager.detect_platform()
                await platform_manager.validate_dependencies()
                await platform_manager.configure_qt_platform()
                
                # Generate diagnostic report
                diagnostics.generate_diagnostic_report(
                    platform_manager.detected_platform,
                    platform_manager.dependency_status,
                    []
                )
                
                # Verify all components registered with monitoring
                expected_components = [
                    "gui_platform_compatibility",
                    "gui_initialization_service", 
                    "gui_platform_diagnostics"
                ]
                
                register_calls = mock_monitoring_manager.register_component.call_args_list
                registered_components = [call[0][0] for call in register_calls]
                
                for component in expected_components:
                    assert component in registered_components
                
                # Verify performance metrics were recorded
                assert mock_monitoring_manager.record_performance.call_count > 0
                
                # Verify health monitoring
                assert mock_monitoring_manager.health_monitor.record_success.call_count > 0
                
                # Verify metrics collection works
                platform_metrics = platform_manager.get_platform_compatibility_metrics()
                assert 'platform_detection_count' in platform_metrics
                assert 'plugin_success_rate' in platform_metrics
                assert 'performance_stats' in platform_metrics
    
    def test_monitoring_metrics_aggregation(self, mock_monitoring_manager):
        """Test aggregation of monitoring metrics across components."""
        config = ApplicationConfig()
        
        with patch('src.gui.platform_compatibility.get_monitoring_manager', 
                  return_value=mock_monitoring_manager), \
             patch('src.gui.initialization_service.get_monitoring_manager', 
                  return_value=mock_monitoring_manager):
            
            # Create components
            platform_manager = PlatformCompatibilityManager(config)
            gui_service = GuiInitializationService(platform_manager)
            
            # Set up some metrics state
            platform_manager._platform_detection_count = 5
            platform_manager._successful_configurations = 4
            gui_service._total_initialization_attempts = 3
            gui_service._successful_initializations = 2
            
            # Get aggregated metrics
            platform_metrics = platform_manager.get_platform_compatibility_metrics()
            gui_metrics = gui_service.get_gui_initialization_metrics()
            
            # Verify metrics structure and content
            assert platform_metrics['platform_detection_count'] == 5
            assert platform_metrics['successful_configurations'] == 4
            assert gui_metrics['total_initialization_attempts'] == 3
            assert gui_metrics['successful_initializations'] == 2
            
            # Verify both components have performance stats
            assert 'performance_stats' in platform_metrics
            assert 'performance_stats' in gui_metrics
            
            # Verify both components have health status
            assert 'health_status' in platform_metrics
            assert 'health_status' in gui_metrics


if __name__ == '__main__':
    pytest.main([__file__])