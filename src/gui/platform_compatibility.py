"""
Platform compatibility manager for Qt GUI initialization.

This module provides the central PlatformCompatibilityManager class that coordinates
platform detection, dependency validation, and Qt platform plugin configuration
to ensure robust GUI initialization across different Linux environments.
"""

import asyncio
import logging
import os
import time
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass

from .platform_models import (
    PlatformInfo,
    DependencyStatus,
    GuiInitResult,
    InitializationAttempt,
    DiagnosticReport,
    DisplayServer,
    PlatformPlugin
)
from .platform_detection import LinuxPlatformDetector
from .dependency_validator import QtDependencyValidator
from ..config.error_handling import (
    PlatformCompatibilityError,
    DependencyValidationError,
    GuiInitializationError
)
from ..config.schemas import ApplicationConfig, GuiConfig
from ..config.monitoring import get_monitoring_manager, MonitoringManager


logger = logging.getLogger(__name__)


@dataclass
class PluginAttemptResult:
    """Result of attempting to configure a specific Qt platform plugin."""
    plugin_name: str
    success: bool
    error_message: Optional[str] = None
    configuration_applied: bool = False
    environment_variables: Dict[str, str] = None
    
    def __post_init__(self):
        if self.environment_variables is None:
            self.environment_variables = {}


class PlatformCompatibilityManager:
    """
    Central manager for Qt platform plugin compatibility and configuration.
    
    This class coordinates platform detection, dependency validation, and
    Qt platform plugin configuration to ensure robust GUI initialization
    across different Linux environments and display configurations.
    """
    
    def __init__(self, config: ApplicationConfig):
        """
        Initialize platform compatibility manager.
        
        Args:
            config: Application configuration containing GUI settings
        """
        self.config = config
        self.gui_config = config.gui
        self.logger = logging.getLogger(__name__)
        
        # Initialize monitoring
        self.monitoring_manager = get_monitoring_manager()
        self.monitoring_manager.register_component("gui_platform_compatibility")
        
        # Initialize components
        self.platform_detector = LinuxPlatformDetector(
            timeout=self.gui_config.platform_detection_timeout
        )
        self.dependency_validator = QtDependencyValidator()
        
        # State tracking
        self.detected_platform: Optional[PlatformInfo] = None
        self.dependency_status: Optional[DependencyStatus] = None
        self.available_plugins: List[str] = []
        self.fallback_order: List[str] = []
        self.initialization_attempts: List[InitializationAttempt] = []
        
        # Configuration state
        self._original_env_vars: Dict[str, Optional[str]] = {}
        self._applied_configurations: List[PluginAttemptResult] = []
        
        # Metrics tracking
        self._platform_detection_count = 0
        self._dependency_validation_count = 0
        self._plugin_configuration_attempts = 0
        self._successful_configurations = 0
        
    async def detect_platform(self) -> PlatformInfo:
        """
        Detect current platform and display environment.
        
        Returns:
            PlatformInfo: Comprehensive platform information
            
        Raises:
            PlatformCompatibilityError: If platform detection fails
        """
        start_time = time.time()
        self._platform_detection_count += 1
        
        try:
            self.logger.info("Starting platform compatibility detection", extra={
                'detection_attempt': self._platform_detection_count,
                'component': 'gui_platform_compatibility',
                'operation': 'platform_detection'
            })
            
            # Use cached result if available and valid
            if self.detected_platform is not None:
                self.logger.debug("Using cached platform detection result", extra={
                    'cached_platform': self.detected_platform.display_server.value,
                    'component': 'gui_platform_compatibility'
                })
                
                # Record cache hit metric
                duration_ms = (time.time() - start_time) * 1000
                self.monitoring_manager.record_performance(
                    "platform_detection_cached",
                    duration_ms,
                    "gui_platform_compatibility",
                    success=True,
                    cache_hit=True,
                    platform=self.detected_platform.display_server.value
                )
                
                return self.detected_platform
            
            # Perform platform detection with monitoring
            with self.monitoring_manager.measure_operation(
                "platform_detection",
                "gui_platform_compatibility",
                detection_attempt=self._platform_detection_count
            ):
                self.detected_platform = await self.platform_detector.detect_platform()
            
            self.logger.info(
                f"Platform detected: {self.detected_platform.display_server.value}, "
                f"Desktop: {self.detected_platform.desktop_environment}, "
                f"Recommended plugin: {self.detected_platform.recommended_plugin}",
                extra={
                    'platform': self.detected_platform.display_server.value,
                    'desktop_environment': self.detected_platform.desktop_environment,
                    'recommended_plugin': self.detected_platform.recommended_plugin,
                    'available_plugins': len(self.detected_platform.fallback_plugins),
                    'component': 'gui_platform_compatibility',
                    'operation': 'platform_detection_success'
                }
            )
            
            # Record successful detection
            self.monitoring_manager.health_monitor.record_success("gui_platform_compatibility")
            
            return self.detected_platform
            
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            
            self.logger.error(f"Platform detection failed: {e}", extra={
                'error_type': type(e).__name__,
                'detection_attempt': self._platform_detection_count,
                'duration_ms': duration_ms,
                'component': 'gui_platform_compatibility',
                'operation': 'platform_detection_failure'
            })
            
            # Record error in monitoring
            self.monitoring_manager.record_performance(
                "platform_detection",
                duration_ms,
                "gui_platform_compatibility",
                success=False,
                error=str(e),
                error_type=type(e).__name__
            )
            
            self.monitoring_manager.health_monitor.record_error(
                "gui_platform_compatibility",
                f"Platform detection failed: {e}"
            )
            
            raise PlatformCompatibilityError(f"Failed to detect platform: {e}") from e
    
    async def validate_dependencies(self) -> DependencyStatus:
        """
        Validate all required Qt dependencies and platform libraries.
        
        Returns:
            DependencyStatus: Comprehensive dependency validation results
            
        Raises:
            DependencyValidationError: If dependency validation fails
        """
        start_time = time.time()
        self._dependency_validation_count += 1
        
        try:
            self.logger.info("Starting Qt dependency validation", extra={
                'validation_attempt': self._dependency_validation_count,
                'component': 'gui_platform_compatibility',
                'operation': 'dependency_validation'
            })
            
            # Use cached result if available
            if self.dependency_status is not None:
                self.logger.debug("Using cached dependency validation result", extra={
                    'has_gui_support': self.dependency_status.has_gui_support,
                    'available_plugins': len(self.available_plugins),
                    'component': 'gui_platform_compatibility'
                })
                
                # Record cache hit metric
                duration_ms = (time.time() - start_time) * 1000
                self.monitoring_manager.record_performance(
                    "dependency_validation_cached",
                    duration_ms,
                    "gui_platform_compatibility",
                    success=True,
                    cache_hit=True,
                    has_gui_support=self.dependency_status.has_gui_support
                )
                
                return self.dependency_status
            
            # Perform dependency validation with monitoring
            with self.monitoring_manager.measure_operation(
                "dependency_validation",
                "gui_platform_compatibility",
                validation_attempt=self._dependency_validation_count
            ):
                self.dependency_status = self.dependency_validator.validate_all_dependencies()
                
                # Get available Qt plugins
                self.available_plugins = self.dependency_validator.get_qt_platform_plugins()
                self.dependency_status.qt_plugins_available = self.available_plugins
            
            self.logger.info(
                f"Dependencies validated - GUI support: {self.dependency_status.has_gui_support}, "
                f"Available plugins: {self.available_plugins}, "
                f"Missing packages: {len(self.dependency_status.missing_packages)}",
                extra={
                    'has_gui_support': self.dependency_status.has_gui_support,
                    'xcb_available': self.dependency_status.xcb_cursor_available,
                    'wayland_available': self.dependency_status.wayland_available,
                    'x11_available': self.dependency_status.x11_available,
                    'available_plugins': self.available_plugins,
                    'missing_packages_count': len(self.dependency_status.missing_packages),
                    'missing_packages': self.dependency_status.missing_packages[:5],  # Limit for logging
                    'component': 'gui_platform_compatibility',
                    'operation': 'dependency_validation_success'
                }
            )
            
            # Record successful validation
            self.monitoring_manager.health_monitor.record_success("gui_platform_compatibility")
            
            return self.dependency_status
            
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            
            self.logger.error(f"Dependency validation failed: {e}", extra={
                'error_type': type(e).__name__,
                'validation_attempt': self._dependency_validation_count,
                'duration_ms': duration_ms,
                'component': 'gui_platform_compatibility',
                'operation': 'dependency_validation_failure'
            })
            
            # Record error in monitoring
            self.monitoring_manager.record_performance(
                "dependency_validation",
                duration_ms,
                "gui_platform_compatibility",
                success=False,
                error=str(e),
                error_type=type(e).__name__
            )
            
            self.monitoring_manager.health_monitor.record_error(
                "gui_platform_compatibility",
                f"Dependency validation failed: {e}"
            )
            
            raise DependencyValidationError(f"Failed to validate dependencies: {e}") from e
    
    async def configure_qt_platform(self) -> bool:
        """
        Configure Qt platform plugin based on detection and validation results.
        
        Returns:
            bool: True if configuration was successful
            
        Raises:
            PlatformCompatibilityError: If configuration fails completely
        """
        start_time = time.time()
        
        try:
            self.logger.info("Starting Qt platform configuration", extra={
                'component': 'gui_platform_compatibility',
                'operation': 'qt_platform_configuration'
            })
            
            # Ensure we have platform and dependency information
            if self.detected_platform is None:
                await self.detect_platform()
            
            if self.dependency_status is None:
                await self.validate_dependencies()
            
            # Determine plugin order
            self.fallback_order = self._determine_plugin_order()
            
            self.logger.info(f"Plugin attempt order: {self.fallback_order}", extra={
                'plugin_order': self.fallback_order,
                'total_plugins': len(self.fallback_order),
                'component': 'gui_platform_compatibility'
            })
            
            # Try to configure plugins in order
            successful_plugin = None
            for plugin_name in self.fallback_order:
                self._plugin_configuration_attempts += 1
                
                self.logger.debug(f"Attempting to configure plugin: {plugin_name}", extra={
                    'plugin_name': plugin_name,
                    'attempt_number': self._plugin_configuration_attempts,
                    'component': 'gui_platform_compatibility'
                })
                
                plugin_start_time = time.time()
                result = await self._try_configure_plugin(plugin_name)
                plugin_duration_ms = (time.time() - plugin_start_time) * 1000
                
                self._applied_configurations.append(result)
                
                # Record plugin configuration attempt
                self.monitoring_manager.record_performance(
                    f"plugin_configuration_{plugin_name}",
                    plugin_duration_ms,
                    "gui_platform_compatibility",
                    success=result.success,
                    plugin_name=plugin_name,
                    configuration_applied=result.configuration_applied,
                    error=result.error_message if not result.success else None
                )
                
                if result.success:
                    successful_plugin = plugin_name
                    self._successful_configurations += 1
                    
                    self.logger.info(f"Successfully configured Qt platform plugin: {plugin_name}", extra={
                        'plugin_name': plugin_name,
                        'configuration_duration_ms': plugin_duration_ms,
                        'total_attempts': self._plugin_configuration_attempts,
                        'successful_configurations': self._successful_configurations,
                        'component': 'gui_platform_compatibility',
                        'operation': 'plugin_configuration_success'
                    })
                    
                    break
                else:
                    self.logger.warning(f"Failed to configure plugin {plugin_name}: {result.error_message}", extra={
                        'plugin_name': plugin_name,
                        'error_message': result.error_message,
                        'configuration_duration_ms': plugin_duration_ms,
                        'component': 'gui_platform_compatibility'
                    })
            
            total_duration_ms = (time.time() - start_time) * 1000
            
            if successful_plugin:
                # Record overall success
                self.monitoring_manager.record_performance(
                    "qt_platform_configuration",
                    total_duration_ms,
                    "gui_platform_compatibility",
                    success=True,
                    successful_plugin=successful_plugin,
                    total_attempts=len(self.fallback_order),
                    successful_configurations=self._successful_configurations
                )
                
                self.monitoring_manager.health_monitor.record_success("gui_platform_compatibility")
                return True
            else:
                # Record overall failure
                self.monitoring_manager.record_performance(
                    "qt_platform_configuration",
                    total_duration_ms,
                    "gui_platform_compatibility",
                    success=False,
                    total_attempts=len(self.fallback_order),
                    failed_plugins=self.fallback_order
                )
                
                self.monitoring_manager.health_monitor.record_error(
                    "gui_platform_compatibility",
                    "Failed to configure any Qt platform plugin"
                )
                
                self.logger.error("Failed to configure any Qt platform plugin", extra={
                    'attempted_plugins': self.fallback_order,
                    'total_attempts': self._plugin_configuration_attempts,
                    'total_duration_ms': total_duration_ms,
                    'component': 'gui_platform_compatibility',
                    'operation': 'qt_platform_configuration_failure'
                })
                
                return False
            
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            
            self.logger.error(f"Qt platform configuration failed: {e}", extra={
                'error_type': type(e).__name__,
                'duration_ms': duration_ms,
                'component': 'gui_platform_compatibility',
                'operation': 'qt_platform_configuration_error'
            })
            
            # Record error in monitoring
            self.monitoring_manager.record_performance(
                "qt_platform_configuration",
                duration_ms,
                "gui_platform_compatibility",
                success=False,
                error=str(e),
                error_type=type(e).__name__
            )
            
            self.monitoring_manager.health_monitor.record_error(
                "gui_platform_compatibility",
                f"Qt platform configuration failed: {e}"
            )
            
            raise PlatformCompatibilityError(f"Failed to configure Qt platform: {e}") from e
    
    def get_fallback_plugins(self) -> List[str]:
        """
        Get ordered list of fallback platform plugins.
        
        Returns:
            List[str]: Plugin names in fallback order
        """
        if not self.fallback_order:
            self.fallback_order = self._determine_plugin_order()
        
        return self.fallback_order.copy()
    
    def get_diagnostic_report(self) -> DiagnosticReport:
        """
        Generate comprehensive diagnostic report for troubleshooting.
        
        Returns:
            DiagnosticReport: Comprehensive diagnostic information
        """
        # Collect system information
        system_info = {
            "python_version": f"{os.sys.version_info.major}.{os.sys.version_info.minor}.{os.sys.version_info.micro}",
            "platform": os.sys.platform,
            "qt_plugin_path": os.environ.get('QT_PLUGIN_PATH', 'Not set'),
            "qt_qpa_platform": os.environ.get('QT_QPA_PLATFORM', 'Not set'),
            "display": os.environ.get('DISPLAY', 'Not set'),
            "wayland_display": os.environ.get('WAYLAND_DISPLAY', 'Not set'),
            "xdg_session_type": os.environ.get('XDG_SESSION_TYPE', 'Not set'),
            "available_plugins": self.available_plugins,
            "applied_configurations": [
                {
                    "plugin": config.plugin_name,
                    "success": config.success,
                    "error": config.error_message,
                    "env_vars": config.environment_variables
                }
                for config in self._applied_configurations
            ]
        }
        
        # Generate recommendations
        recommendations = self._generate_recommendations()
        
        # Generate installation instructions
        installation_instructions = self._generate_installation_instructions()
        
        return DiagnosticReport(
            platform_info=self.detected_platform or PlatformInfo(DisplayServer.UNKNOWN),
            dependency_status=self.dependency_status or DependencyStatus(),
            initialization_attempts=self.initialization_attempts,
            system_info=system_info,
            recommendations=recommendations,
            installation_instructions=installation_instructions,
            generated_timestamp=time.time()
        )
    
    def cleanup_configuration(self) -> None:
        """Clean up any applied Qt platform configurations."""
        self.logger.debug("Cleaning up Qt platform configurations")
        
        # Restore original environment variables
        for var_name, original_value in self._original_env_vars.items():
            if original_value is None:
                # Variable didn't exist originally, remove it
                if var_name in os.environ:
                    del os.environ[var_name]
            else:
                # Restore original value
                os.environ[var_name] = original_value
        
        # Clear state
        self._original_env_vars.clear()
        self._applied_configurations.clear()
        
        self.logger.debug("Qt platform configuration cleanup completed")
    
    def invalidate_cache(self) -> None:
        """Invalidate cached detection and validation results."""
        self.detected_platform = None
        self.dependency_status = None
        self.available_plugins = []
        self.fallback_order = []
        self.initialization_attempts = []
        
        # Also invalidate platform detector cache
        if hasattr(self.platform_detector, 'invalidate_cache'):
            self.platform_detector.invalidate_cache()
        
        self.logger.debug("Platform compatibility cache invalidated")
    
    def get_platform_compatibility_metrics(self) -> Dict[str, Any]:
        """
        Get comprehensive platform compatibility metrics for monitoring.
        
        Returns:
            Dict[str, Any]: Platform compatibility metrics
        """
        # Calculate success rates
        plugin_success_rate = (
            self._successful_configurations / self._plugin_configuration_attempts
            if self._plugin_configuration_attempts > 0 else 0.0
        )
        
        # Get performance stats from monitoring
        component_stats = self.monitoring_manager.performance_monitor.get_component_stats(
            "gui_platform_compatibility"
        )
        
        # Analyze applied configurations
        successful_configs = [c for c in self._applied_configurations if c.success]
        failed_configs = [c for c in self._applied_configurations if not c.success]
        
        return {
            "platform_detection_count": self._platform_detection_count,
            "dependency_validation_count": self._dependency_validation_count,
            "plugin_configuration_attempts": self._plugin_configuration_attempts,
            "successful_configurations": self._successful_configurations,
            "plugin_success_rate": plugin_success_rate,
            "detected_platform": self.detected_platform.display_server.value if self.detected_platform else None,
            "recommended_plugin": self.detected_platform.recommended_plugin if self.detected_platform else None,
            "available_plugins": self.available_plugins,
            "fallback_order": self.fallback_order,
            "has_gui_support": self.dependency_status.has_gui_support if self.dependency_status else None,
            "missing_packages_count": len(self.dependency_status.missing_packages) if self.dependency_status else 0,
            "successful_plugin_configs": [c.plugin_name for c in successful_configs],
            "failed_plugin_configs": [c.plugin_name for c in failed_configs],
            "performance_stats": component_stats,
            "health_status": self.monitoring_manager.health_monitor.get_component_health(
                "gui_platform_compatibility"
            )
        }
    
    def get_platform_health_check(self) -> Dict[str, Any]:
        """
        Get platform compatibility health check for application health monitoring.
        
        Returns:
            Dict[str, Any]: Health check results for platform compatibility
        """
        health_status = "healthy"
        issues = []
        
        # Check platform detection success
        if self._platform_detection_count > 0:
            if self.detected_platform is None:
                health_status = "unhealthy"
                issues.append("Platform detection failed")
            elif self.detected_platform.display_server == DisplayServer.UNKNOWN:
                health_status = "degraded"
                issues.append("Unknown display server detected")
        
        # Check dependency validation
        if self.dependency_status is not None:
            if not self.dependency_status.has_gui_support:
                health_status = "unhealthy"
                issues.append("No GUI support available")
            elif self.dependency_status.missing_packages:
                if health_status == "healthy":
                    health_status = "degraded"
                issues.append(f"Missing {len(self.dependency_status.missing_packages)} packages")
        
        # Check plugin configuration success rate
        if self._plugin_configuration_attempts > 0:
            success_rate = self._successful_configurations / self._plugin_configuration_attempts
            if success_rate < 0.5:
                health_status = "unhealthy"
                issues.append(f"Low plugin configuration success rate: {success_rate:.1%}")
            elif success_rate < 0.8:
                if health_status == "healthy":
                    health_status = "degraded"
                issues.append(f"Moderate plugin configuration success rate: {success_rate:.1%}")
        
        # Get component health from monitoring
        component_health = self.monitoring_manager.health_monitor.get_component_health(
            "gui_platform_compatibility"
        )
        
        return {
            "component": "gui_platform_compatibility",
            "status": health_status,
            "issues": issues,
            "metrics": self.get_platform_compatibility_metrics(),
            "component_health": component_health.to_dict() if component_health else None,
            "recommendations": self._get_platform_health_recommendations(health_status, issues)
        }
    
    def _get_platform_health_recommendations(self, health_status: str, issues: List[str]) -> List[str]:
        """
        Get health-based recommendations for platform compatibility.
        
        Args:
            health_status: Current health status
            issues: List of identified issues
            
        Returns:
            List[str]: Recommendations for improving platform compatibility health
        """
        recommendations = []
        
        if health_status == "unhealthy":
            recommendations.extend([
                "Check system display server configuration (X11/Wayland)",
                "Install missing Qt platform dependencies",
                "Verify display environment variables are set correctly",
                "Consider running platform diagnostics for detailed analysis"
            ])
        elif health_status == "degraded":
            recommendations.extend([
                "Install recommended Qt platform packages",
                "Check for display server compatibility issues",
                "Monitor platform detection success rate"
            ])
        
        # Issue-specific recommendations
        for issue in issues:
            if "platform detection failed" in issue.lower():
                recommendations.append("Check display server status and environment variables")
            elif "unknown display server" in issue.lower():
                recommendations.append("Verify DISPLAY and WAYLAND_DISPLAY environment variables")
            elif "no gui support" in issue.lower():
                recommendations.append("Install Qt GUI libraries and platform plugins")
            elif "missing" in issue.lower() and "packages" in issue.lower():
                recommendations.append("Install missing system packages using package manager")
            elif "success rate" in issue.lower():
                recommendations.append("Check Qt platform plugin availability and compatibility")
        
        return recommendations
    
    def _determine_plugin_order(self) -> List[str]:
        """
        Determine the order in which to try Qt platform plugins.
        
        Returns:
            List[str]: Plugin names in priority order
        """
        plugin_order = []
        
        # Check if user forced a specific plugin
        if self.gui_config.force_plugin:
            plugin_order.append(self.gui_config.force_plugin)
            self.logger.info(f"User forced plugin: {self.gui_config.force_plugin}")
        
        # Check if user has a preferred platform
        if self.gui_config.preferred_platform and self.gui_config.preferred_platform not in plugin_order:
            plugin_order.append(self.gui_config.preferred_platform)
            self.logger.debug(f"User preferred plugin: {self.gui_config.preferred_platform}")
        
        # Add platform-recommended plugin
        if (self.detected_platform and 
            self.detected_platform.recommended_plugin and 
            self.detected_platform.recommended_plugin not in plugin_order):
            plugin_order.append(self.detected_platform.recommended_plugin)
        
        # Add platform-recommended fallbacks
        if self.detected_platform and self.detected_platform.fallback_plugins:
            for plugin in self.detected_platform.fallback_plugins:
                if plugin not in plugin_order:
                    plugin_order.append(plugin)
        
        # Add any available plugins not yet included
        for plugin in self.available_plugins:
            if plugin not in plugin_order:
                plugin_order.append(plugin)
        
        # Ensure we have at least the basic plugins
        basic_plugins = [PlatformPlugin.XCB.value, PlatformPlugin.WAYLAND.value, 
                        PlatformPlugin.OFFSCREEN.value, PlatformPlugin.MINIMAL.value]
        
        for plugin in basic_plugins:
            if plugin not in plugin_order:
                plugin_order.append(plugin)
        
        # Filter out plugins if fallback is disabled
        if not self.gui_config.enable_fallback and plugin_order:
            # Only keep the first plugin
            plugin_order = plugin_order[:1]
            self.logger.info("Fallback disabled, using only primary plugin")
        
        return plugin_order
    
    async def _try_configure_plugin(self, plugin_name: str) -> PluginAttemptResult:
        """
        Try to configure a specific Qt platform plugin.
        
        Args:
            plugin_name: Name of the plugin to configure
            
        Returns:
            PluginAttemptResult: Result of the configuration attempt
        """
        try:
            self.logger.debug(f"Configuring Qt platform plugin: {plugin_name}")
            
            # Store original environment variables
            qt_qpa_platform = os.environ.get('QT_QPA_PLATFORM')
            if 'QT_QPA_PLATFORM' not in self._original_env_vars:
                self._original_env_vars['QT_QPA_PLATFORM'] = qt_qpa_platform
            
            # Apply plugin-specific configuration
            env_vars = {}
            
            if plugin_name == PlatformPlugin.XCB.value:
                env_vars = await self._configure_xcb_plugin()
            elif plugin_name == PlatformPlugin.WAYLAND.value:
                env_vars = await self._configure_wayland_plugin()
            elif plugin_name == PlatformPlugin.OFFSCREEN.value:
                env_vars = await self._configure_offscreen_plugin()
            elif plugin_name == PlatformPlugin.MINIMAL.value:
                env_vars = await self._configure_minimal_plugin()
            else:
                # Generic plugin configuration
                env_vars = {'QT_QPA_PLATFORM': plugin_name}
            
            # Apply environment variables
            for var_name, var_value in env_vars.items():
                if var_name not in self._original_env_vars:
                    self._original_env_vars[var_name] = os.environ.get(var_name)
                os.environ[var_name] = var_value
            
            self.logger.debug(f"Applied environment variables for {plugin_name}: {env_vars}")
            
            return PluginAttemptResult(
                plugin_name=plugin_name,
                success=True,
                configuration_applied=True,
                environment_variables=env_vars
            )
            
        except Exception as e:
            self.logger.warning(f"Failed to configure plugin {plugin_name}: {e}")
            return PluginAttemptResult(
                plugin_name=plugin_name,
                success=False,
                error_message=str(e),
                configuration_applied=False
            )
    
    async def _configure_xcb_plugin(self) -> Dict[str, str]:
        """Configure XCB platform plugin with appropriate settings."""
        env_vars = {'QT_QPA_PLATFORM': 'xcb'}
        
        # Check if we need to handle missing xcb-cursor
        if (self.dependency_status and 
            not self.dependency_status.xcb_cursor_available):
            self.logger.warning("xcb-cursor not available, may cause cursor issues")
            # Could add workarounds here if needed
        
        # Set display if not already set
        if not os.environ.get('DISPLAY'):
            # Try to detect display
            if self.detected_platform and self.detected_platform.environment_variables.get('DISPLAY'):
                env_vars['DISPLAY'] = self.detected_platform.environment_variables['DISPLAY']
            else:
                env_vars['DISPLAY'] = ':0'  # Default display
        
        return env_vars
    
    async def _configure_wayland_plugin(self) -> Dict[str, str]:
        """Configure Wayland platform plugin with appropriate settings."""
        env_vars = {'QT_QPA_PLATFORM': 'wayland'}
        
        # Set Wayland display if not already set
        if not os.environ.get('WAYLAND_DISPLAY'):
            if (self.detected_platform and 
                self.detected_platform.environment_variables.get('WAYLAND_DISPLAY')):
                env_vars['WAYLAND_DISPLAY'] = self.detected_platform.environment_variables['WAYLAND_DISPLAY']
            else:
                env_vars['WAYLAND_DISPLAY'] = 'wayland-0'  # Default Wayland display
        
        # Enable XWayland fallback if available
        if (self.dependency_status and 
            self.dependency_status.x11_available):
            env_vars['QT_QPA_PLATFORM'] = 'wayland;xcb'
        
        return env_vars
    
    async def _configure_offscreen_plugin(self) -> Dict[str, str]:
        """Configure offscreen platform plugin for headless operation."""
        return {
            'QT_QPA_PLATFORM': 'offscreen',
            'QT_QPA_FONTDIR': '/usr/share/fonts',  # Ensure fonts are available
        }
    
    async def _configure_minimal_plugin(self) -> Dict[str, str]:
        """Configure minimal platform plugin as last resort."""
        return {
            'QT_QPA_PLATFORM': 'minimal',
        }
    
    def _generate_recommendations(self) -> List[str]:
        """Generate troubleshooting recommendations based on current state."""
        recommendations = []
        
        if not self.dependency_status:
            recommendations.append("Run dependency validation to identify missing packages")
            return recommendations
        
        # Check for missing dependencies
        if self.dependency_status.missing_packages:
            recommendations.append(
                f"Install missing packages: {', '.join(self.dependency_status.missing_packages)}"
            )
        
        # Platform-specific recommendations
        if self.detected_platform:
            if self.detected_platform.display_server == DisplayServer.HEADLESS:
                recommendations.append("Consider running in headless mode with --headless flag")
            elif self.detected_platform.display_server == DisplayServer.UNKNOWN:
                recommendations.append("Check display server configuration (X11/Wayland)")
        
        # Plugin-specific recommendations
        if not self.available_plugins:
            recommendations.append("Install Qt platform plugins package for your distribution")
        
        # Configuration recommendations
        if self.gui_config.force_plugin:
            recommendations.append(f"Forced plugin '{self.gui_config.force_plugin}' may not be compatible")
        
        if not self.gui_config.enable_fallback:
            recommendations.append("Enable fallback plugins to improve compatibility")
        
        return recommendations
    
    def _generate_installation_instructions(self) -> List[str]:
        """Generate platform-specific installation instructions."""
        instructions = []
        
        if not self.dependency_status or not self.dependency_status.installation_commands:
            return instructions
        
        instructions.append("Install missing Qt dependencies:")
        instructions.append("")
        
        for distro, command in self.dependency_status.installation_commands.items():
            instructions.append(f"For {distro.title()}:")
            instructions.append(f"  {command}")
            instructions.append("")
        
        instructions.append("After installation, restart the application.")
        
        return instructions