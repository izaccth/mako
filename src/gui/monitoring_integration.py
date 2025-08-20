"""
GUI platform compatibility monitoring integration.

This module provides centralized monitoring integration for all GUI platform
compatibility components, including health checks, metrics aggregation, and
diagnostic information for the main application monitoring system.
"""

import logging
import time
from typing import Dict, Any, List, Optional
from dataclasses import dataclass

from .platform_compatibility import PlatformCompatibilityManager
from .initialization_service import GuiInitializationService
from .platform_diagnostics import LinuxPlatformDiagnostics
from .platform_models import DependencyStatus
from ..config.monitoring import get_monitoring_manager, MonitoringManager


logger = logging.getLogger(__name__)


@dataclass
class GuiHealthSummary:
    """Summary of GUI platform compatibility health status."""
    overall_status: str  # healthy, degraded, unhealthy
    platform_compatibility_status: str
    initialization_service_status: str
    total_issues: int
    critical_issues: int
    recommendations: List[str]
    last_updated: float


class GuiPlatformMonitoringIntegration:
    """
    Centralized monitoring integration for GUI platform compatibility.
    
    This class aggregates monitoring data from all GUI platform compatibility
    components and provides a unified interface for health checks, metrics
    collection, and diagnostic information.
    """
    
    def __init__(
        self,
        platform_manager: Optional[PlatformCompatibilityManager] = None,
        gui_service: Optional[GuiInitializationService] = None,
        diagnostics: Optional[LinuxPlatformDiagnostics] = None
    ):
        """
        Initialize GUI platform monitoring integration.
        
        Args:
            platform_manager: Platform compatibility manager instance
            gui_service: GUI initialization service instance
            diagnostics: Platform diagnostics instance
        """
        self.logger = logging.getLogger(__name__)
        self.monitoring_manager = get_monitoring_manager()
        
        # Component instances
        self.platform_manager = platform_manager
        self.gui_service = gui_service
        self.diagnostics = diagnostics or LinuxPlatformDiagnostics()
        
        # Register this integration component
        self.monitoring_manager.register_component("gui_platform_monitoring_integration")
        
        # Health check cache
        self._last_health_check: Optional[GuiHealthSummary] = None
        self._health_check_cache_duration = 30.0  # seconds
        
        self.logger.info("GUI platform monitoring integration initialized")
    
    def get_comprehensive_health_check(self) -> Dict[str, Any]:
        """
        Get comprehensive health check for all GUI platform compatibility components.
        
        Returns:
            Dict[str, Any]: Comprehensive health check results
        """
        start_time = time.time()
        
        try:
            self.logger.debug("Performing comprehensive GUI health check")
            
            # Check if we have cached results
            if (self._last_health_check and 
                time.time() - self._last_health_check.last_updated < self._health_check_cache_duration):
                
                self.logger.debug("Using cached health check results")
                return self._format_health_check_response(self._last_health_check)
            
            # Collect health information from all components
            health_data = {}
            all_issues = []
            critical_issues = []
            all_recommendations = []
            
            # Platform compatibility health
            if self.platform_manager:
                platform_health = self.platform_manager.get_platform_health_check()
                health_data['platform_compatibility'] = platform_health
                all_issues.extend(platform_health['issues'])
                all_recommendations.extend(platform_health['recommendations'])
                
                # Count critical issues
                if platform_health['status'] == 'unhealthy':
                    critical_issues.extend(platform_health['issues'])
            
            # GUI initialization service health
            if self.gui_service:
                gui_health = self.gui_service.get_gui_health_check()
                health_data['initialization_service'] = gui_health
                all_issues.extend(gui_health['issues'])
                all_recommendations.extend(gui_health['recommendations'])
                
                # Count critical issues
                if gui_health['status'] == 'unhealthy':
                    critical_issues.extend(gui_health['issues'])
            
            # Determine overall health status
            overall_status = self._determine_overall_health_status(health_data)
            
            # Create health summary
            health_summary = GuiHealthSummary(
                overall_status=overall_status,
                platform_compatibility_status=health_data.get('platform_compatibility', {}).get('status', 'unknown'),
                initialization_service_status=health_data.get('initialization_service', {}).get('status', 'unknown'),
                total_issues=len(all_issues),
                critical_issues=len(critical_issues),
                recommendations=list(set(all_recommendations)),  # Remove duplicates
                last_updated=time.time()
            )
            
            # Cache the results
            self._last_health_check = health_summary
            
            duration_ms = (time.time() - start_time) * 1000
            
            self.logger.info(f"GUI health check completed", extra={
                'overall_status': overall_status,
                'total_issues': len(all_issues),
                'critical_issues': len(critical_issues),
                'duration_ms': duration_ms,
                'component': 'gui_platform_monitoring_integration'
            })
            
            # Record performance metric
            self.monitoring_manager.record_performance(
                "comprehensive_health_check",
                duration_ms,
                "gui_platform_monitoring_integration",
                success=True,
                overall_status=overall_status,
                total_issues=len(all_issues),
                critical_issues=len(critical_issues)
            )
            
            return self._format_health_check_response(health_summary, health_data)
            
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            
            self.logger.error(f"GUI health check failed: {e}", extra={
                'error_type': type(e).__name__,
                'duration_ms': duration_ms,
                'component': 'gui_platform_monitoring_integration'
            })
            
            # Record error metric
            self.monitoring_manager.record_performance(
                "comprehensive_health_check",
                duration_ms,
                "gui_platform_monitoring_integration",
                success=False,
                error=str(e),
                error_type=type(e).__name__
            )
            
            # Return error response
            return {
                'status': 'error',
                'error': str(e),
                'timestamp': time.time()
            }
    
    def get_aggregated_metrics(self) -> Dict[str, Any]:
        """
        Get aggregated metrics from all GUI platform compatibility components.
        
        Returns:
            Dict[str, Any]: Aggregated metrics
        """
        try:
            self.logger.debug("Collecting aggregated GUI metrics")
            
            metrics = {
                'timestamp': time.time(),
                'components': {}
            }
            
            # Platform compatibility metrics
            if self.platform_manager:
                platform_metrics = self.platform_manager.get_platform_compatibility_metrics()
                metrics['components']['platform_compatibility'] = platform_metrics
            
            # GUI initialization service metrics
            if self.gui_service:
                gui_metrics = self.gui_service.get_gui_initialization_metrics()
                metrics['components']['initialization_service'] = gui_metrics
            
            # Calculate aggregate statistics
            metrics['aggregate'] = self._calculate_aggregate_metrics(metrics['components'])
            
            self.logger.debug("GUI metrics collection completed", extra={
                'components_count': len(metrics['components']),
                'component': 'gui_platform_monitoring_integration'
            })
            
            return metrics
            
        except Exception as e:
            self.logger.error(f"Failed to collect aggregated metrics: {e}", extra={
                'error_type': type(e).__name__,
                'component': 'gui_platform_monitoring_integration'
            })
            
            return {
                'error': str(e),
                'timestamp': time.time()
            }
    
    def generate_diagnostic_report(self) -> Dict[str, Any]:
        """
        Generate comprehensive diagnostic report for GUI platform compatibility.
        
        Returns:
            Dict[str, Any]: Comprehensive diagnostic report
        """
        try:
            self.logger.info("Generating comprehensive GUI diagnostic report")
            
            report = {
                'timestamp': time.time(),
                'health_check': self.get_comprehensive_health_check(),
                'metrics': self.get_aggregated_metrics(),
                'diagnostic_details': {}
            }
            
            # Add detailed diagnostic information if components are available
            if self.platform_manager and self.platform_manager.detected_platform:
                platform_diagnostic = self.diagnostics.generate_diagnostic_report(
                    self.platform_manager.detected_platform,
                    self.platform_manager.dependency_status or DependencyStatus(),
                    self.gui_service.initialization_attempts if self.gui_service else []
                )
                
                report['diagnostic_details']['platform_diagnostic'] = {
                    'platform_info': platform_diagnostic.platform_info,
                    'dependency_status': platform_diagnostic.dependency_status,
                    'system_info': platform_diagnostic.system_info,
                    'recommendations': platform_diagnostic.recommendations,
                    'installation_instructions': platform_diagnostic.installation_instructions
                }
            
            self.logger.info("GUI diagnostic report generated successfully")
            
            return report
            
        except Exception as e:
            self.logger.error(f"Failed to generate diagnostic report: {e}", extra={
                'error_type': type(e).__name__,
                'component': 'gui_platform_monitoring_integration'
            })
            
            return {
                'error': str(e),
                'timestamp': time.time()
            }
    
    def register_with_application_health(self, app_monitoring_manager: MonitoringManager) -> None:
        """
        Register GUI platform compatibility health checks with application monitoring.
        
        Args:
            app_monitoring_manager: Application-level monitoring manager
        """
        try:
            self.logger.info("Registering GUI health checks with application monitoring")
            
            # Register component with application monitoring
            app_monitoring_manager.register_component("gui_platform_compatibility_system")
            
            # Set up periodic health reporting
            def gui_health_reporter():
                try:
                    health_check = self.get_comprehensive_health_check()
                    
                    if health_check.get('status') == 'healthy':
                        app_monitoring_manager.health_monitor.record_success("gui_platform_compatibility_system")
                    else:
                        issues = health_check.get('summary', {}).get('total_issues', 0)
                        app_monitoring_manager.health_monitor.record_error(
                            "gui_platform_compatibility_system",
                            f"GUI platform compatibility issues detected: {issues}"
                        )
                        
                except Exception as e:
                    self.logger.error(f"GUI health reporting failed: {e}")
                    app_monitoring_manager.health_monitor.record_error(
                        "gui_platform_compatibility_system",
                        f"Health reporting failed: {e}"
                    )
            
            # Store the reporter function for potential cleanup
            self._health_reporter = gui_health_reporter
            
            self.logger.info("GUI health checks registered with application monitoring")
            
        except Exception as e:
            self.logger.error(f"Failed to register with application health monitoring: {e}")
    
    def _determine_overall_health_status(self, health_data: Dict[str, Any]) -> str:
        """
        Determine overall health status from component health data.
        
        Args:
            health_data: Health data from all components
            
        Returns:
            str: Overall health status
        """
        component_statuses = []
        
        for component_name, component_health in health_data.items():
            status = component_health.get('status', 'unknown')
            component_statuses.append(status)
        
        # Determine overall status based on component statuses
        if 'unhealthy' in component_statuses:
            return 'unhealthy'
        elif 'degraded' in component_statuses:
            return 'degraded'
        elif 'healthy' in component_statuses:
            return 'healthy'
        else:
            return 'unknown'
    
    def _calculate_aggregate_metrics(self, components_metrics: Dict[str, Any]) -> Dict[str, Any]:
        """
        Calculate aggregate metrics from component metrics.
        
        Args:
            components_metrics: Metrics from all components
            
        Returns:
            Dict[str, Any]: Aggregate metrics
        """
        aggregate = {
            'total_operations': 0,
            'total_successes': 0,
            'total_failures': 0,
            'overall_success_rate': 0.0,
            'components_count': len(components_metrics)
        }
        
        for component_name, metrics in components_metrics.items():
            # Platform compatibility metrics
            if 'platform_detection_count' in metrics:
                aggregate['total_operations'] += metrics.get('platform_detection_count', 0)
                aggregate['total_operations'] += metrics.get('plugin_configuration_attempts', 0)
                aggregate['total_successes'] += metrics.get('successful_configurations', 0)
            
            # GUI initialization metrics
            if 'total_initialization_attempts' in metrics:
                aggregate['total_operations'] += metrics.get('total_initialization_attempts', 0)
                aggregate['total_successes'] += metrics.get('successful_initializations', 0)
                aggregate['total_failures'] += metrics.get('failed_initializations', 0)
        
        # Calculate overall success rate
        if aggregate['total_operations'] > 0:
            aggregate['overall_success_rate'] = aggregate['total_successes'] / aggregate['total_operations']
        
        return aggregate
    
    def _format_health_check_response(
        self, 
        health_summary: GuiHealthSummary, 
        detailed_health_data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Format health check response.
        
        Args:
            health_summary: Health summary data
            detailed_health_data: Detailed health data from components
            
        Returns:
            Dict[str, Any]: Formatted health check response
        """
        response = {
            'status': health_summary.overall_status,
            'timestamp': health_summary.last_updated,
            'summary': {
                'overall_status': health_summary.overall_status,
                'platform_compatibility_status': health_summary.platform_compatibility_status,
                'initialization_service_status': health_summary.initialization_service_status,
                'total_issues': health_summary.total_issues,
                'critical_issues': health_summary.critical_issues,
                'recommendations_count': len(health_summary.recommendations)
            },
            'recommendations': health_summary.recommendations
        }
        
        # Add detailed data if provided
        if detailed_health_data:
            response['components'] = detailed_health_data
        
        return response


# Global instance for easy access
_gui_monitoring_integration: Optional[GuiPlatformMonitoringIntegration] = None


def get_gui_monitoring_integration() -> GuiPlatformMonitoringIntegration:
    """
    Get the global GUI platform monitoring integration instance.
    
    Returns:
        GuiPlatformMonitoringIntegration: Global integration instance
    """
    global _gui_monitoring_integration
    if _gui_monitoring_integration is None:
        _gui_monitoring_integration = GuiPlatformMonitoringIntegration()
    return _gui_monitoring_integration


def setup_gui_monitoring_integration(
    platform_manager: Optional[PlatformCompatibilityManager] = None,
    gui_service: Optional[GuiInitializationService] = None,
    diagnostics: Optional[LinuxPlatformDiagnostics] = None
) -> GuiPlatformMonitoringIntegration:
    """
    Setup global GUI platform monitoring integration.
    
    Args:
        platform_manager: Platform compatibility manager instance
        gui_service: GUI initialization service instance
        diagnostics: Platform diagnostics instance
        
    Returns:
        GuiPlatformMonitoringIntegration: Configured integration instance
    """
    global _gui_monitoring_integration
    _gui_monitoring_integration = GuiPlatformMonitoringIntegration(
        platform_manager, gui_service, diagnostics
    )
    return _gui_monitoring_integration