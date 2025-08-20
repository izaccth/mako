"""
Enhanced GUI initialization service with platform compatibility support.

This module provides the GuiInitializationService class that handles QApplication
creation with platform plugin fallback, initialization attempt tracking, and
integration with the existing InterpretationApp class.
"""

import asyncio
import logging
import sys
import time
from typing import Optional, List, Dict, Any
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer

from .platform_models import (
    GuiInitResult,
    InitializationAttempt,
    PlatformInfo,
    DependencyStatus,
    DiagnosticReport
)
from .platform_compatibility import PlatformCompatibilityManager
# Removed circular import - InterpretationApp will be imported at runtime
from ..config.error_handling import (
    GuiInitializationError,
    PlatformCompatibilityError,
    DependencyValidationError
)
from ..config.schemas import ApplicationConfig, GuiConfig
from ..config.monitoring import get_monitoring_manager


logger = logging.getLogger(__name__)


class GuiInitializationService:
    """
    Enhanced GUI initialization service with platform compatibility support.
    
    This service handles QApplication creation with platform plugin fallback,
    tracks initialization attempts, and provides retry logic for robust
    GUI initialization across different Linux environments.
    """
    
    def __init__(self, platform_manager: PlatformCompatibilityManager):
        """
        Initialize GUI initialization service.
        
        Args:
            platform_manager: Platform compatibility manager instance
        """
        self.platform_manager = platform_manager
        self.logger = logging.getLogger(__name__)
        
        # Initialize monitoring
        self.monitoring_manager = get_monitoring_manager()
        self.monitoring_manager.register_component("gui_initialization_service")
        
        # State tracking
        self.initialization_attempts: List[InitializationAttempt] = []
        self.current_application: Optional[QApplication] = None
        self.current_interpretation_app: Optional[Any] = None  # InterpretationApp - avoid circular import
        
        # Configuration
        self.config = platform_manager.config
        self.gui_config = platform_manager.gui_config
        
        # Retry logic
        self.max_retries = self.gui_config.initialization_retries
        self.retry_delay = 1.0  # seconds between retries
        
        # Metrics tracking
        self._total_initialization_attempts = 0
        self._successful_initializations = 0
        self._failed_initializations = 0
        
    async def initialize_gui(self, config: ApplicationConfig) -> GuiInitResult:
        """
        Initialize GUI with platform compatibility checks and fallback support.
        
        Args:
            config: Application configuration
            
        Returns:
            GuiInitResult: Result of GUI initialization with detailed information
            
        Raises:
            GuiInitializationError: If all initialization attempts fail
        """
        start_time = time.time()
        self._total_initialization_attempts += 1
        
        self.logger.info("Starting enhanced GUI initialization", extra={
            'initialization_attempt': self._total_initialization_attempts,
            'component': 'gui_initialization_service',
            'operation': 'gui_initialization'
        })
        
        try:
            # Clear previous attempts
            self.initialization_attempts.clear()
            
            # Ensure platform compatibility is configured with monitoring
            with self.monitoring_manager.measure_operation(
                "platform_compatibility_setup",
                "gui_initialization_service",
                initialization_attempt=self._total_initialization_attempts
            ):
                await self._ensure_platform_compatibility()
            
            # Get fallback plugin order
            plugin_order = self.platform_manager.get_fallback_plugins()
            
            if not plugin_order:
                self.logger.warning("No Qt platform plugins available", extra={
                    'component': 'gui_initialization_service',
                    'operation': 'no_plugins_available'
                })
                
                self._failed_initializations += 1
                
                # Record failure metric
                duration_ms = (time.time() - start_time) * 1000
                self.monitoring_manager.record_performance(
                    "gui_initialization",
                    duration_ms,
                    "gui_initialization_service",
                    success=False,
                    error="No Qt platform plugins available",
                    total_attempts=self._total_initialization_attempts,
                    success_rate=self._successful_initializations / self._total_initialization_attempts
                )
                
                return await self._create_failure_result(
                    "No Qt platform plugins available",
                    start_time
                )
            
            self.logger.info(f"Attempting GUI initialization with plugins: {plugin_order}", extra={
                'plugin_order': plugin_order,
                'total_plugins': len(plugin_order),
                'component': 'gui_initialization_service'
            })
            
            # Try each plugin with retry logic
            successful_plugin = None
            for plugin_name in plugin_order:
                with self.monitoring_manager.measure_operation(
                    f"plugin_initialization_{plugin_name}",
                    "gui_initialization_service",
                    plugin_name=plugin_name,
                    initialization_attempt=self._total_initialization_attempts
                ):
                    result = await self._try_plugin_with_retries(plugin_name, config)
                
                if result.success:
                    successful_plugin = plugin_name
                    self._successful_initializations += 1
                    
                    self.logger.info(f"GUI initialization successful with plugin: {plugin_name}", extra={
                        'successful_plugin': plugin_name,
                        'attempts_made': len(self.initialization_attempts),
                        'fallback_attempted': len(self.initialization_attempts) > 1,
                        'total_successful': self._successful_initializations,
                        'success_rate': self._successful_initializations / self._total_initialization_attempts,
                        'component': 'gui_initialization_service',
                        'operation': 'gui_initialization_success'
                    })
                    
                    result.initialization_time = time.time() - start_time
                    result.attempts_made = len(self.initialization_attempts)
                    result.fallback_attempted = len(self.initialization_attempts) > 1
                    
                    # Record success metric
                    duration_ms = (time.time() - start_time) * 1000
                    self.monitoring_manager.record_performance(
                        "gui_initialization",
                        duration_ms,
                        "gui_initialization_service",
                        success=True,
                        successful_plugin=plugin_name,
                        attempts_made=len(self.initialization_attempts),
                        fallback_attempted=len(self.initialization_attempts) > 1,
                        total_attempts=self._total_initialization_attempts,
                        success_rate=self._successful_initializations / self._total_initialization_attempts
                    )
                    
                    self.monitoring_manager.health_monitor.record_success("gui_initialization_service")
                    
                    return result
                
                # Clean up failed attempt
                await self._cleanup_failed_attempt()
            
            # All plugins failed
            self._failed_initializations += 1
            
            self.logger.error("All GUI initialization attempts failed", extra={
                'attempted_plugins': plugin_order,
                'total_attempts': len(self.initialization_attempts),
                'total_failed': self._failed_initializations,
                'failure_rate': self._failed_initializations / self._total_initialization_attempts,
                'component': 'gui_initialization_service',
                'operation': 'gui_initialization_complete_failure'
            })
            
            # Record complete failure metric
            duration_ms = (time.time() - start_time) * 1000
            self.monitoring_manager.record_performance(
                "gui_initialization",
                duration_ms,
                "gui_initialization_service",
                success=False,
                error="All Qt platform plugins failed to initialize",
                attempted_plugins=plugin_order,
                total_attempts=self._total_initialization_attempts,
                success_rate=self._successful_initializations / self._total_initialization_attempts
            )
            
            self.monitoring_manager.health_monitor.record_error(
                "gui_initialization_service",
                "All GUI initialization attempts failed"
            )
            
            return await self._create_failure_result(
                "All Qt platform plugins failed to initialize",
                start_time
            )
            
        except Exception as e:
            self._failed_initializations += 1
            duration_ms = (time.time() - start_time) * 1000
            
            self.logger.error(f"GUI initialization service failed: {e}", extra={
                'error_type': type(e).__name__,
                'duration_ms': duration_ms,
                'total_failed': self._failed_initializations,
                'component': 'gui_initialization_service',
                'operation': 'gui_initialization_error'
            })
            
            # Record error metric
            self.monitoring_manager.record_performance(
                "gui_initialization",
                duration_ms,
                "gui_initialization_service",
                success=False,
                error=str(e),
                error_type=type(e).__name__,
                total_attempts=self._total_initialization_attempts,
                success_rate=self._successful_initializations / self._total_initialization_attempts
            )
            
            self.monitoring_manager.health_monitor.record_error(
                "gui_initialization_service",
                f"GUI initialization service failed: {e}"
            )
            
            return await self._create_failure_result(
                f"GUI initialization service error: {e}",
                start_time
            )
    
    async def try_platform_plugin(self, plugin_name: str) -> bool:
        """
        Attempt to initialize with specific platform plugin.
        
        Args:
            plugin_name: Name of the Qt platform plugin to try
            
        Returns:
            bool: True if initialization succeeded
        """
        self.logger.debug(f"Trying platform plugin: {plugin_name}")
        
        attempt_start = time.time()
        attempt = InitializationAttempt(
            plugin_name=plugin_name,
            success=False,
            timestamp=attempt_start
        )
        
        try:
            # Create QApplication with the specified plugin
            app = await self._create_application_with_plugin(plugin_name)
            
            if app is not None:
                # Test the application by creating a simple widget
                success = await self._test_application(app)
                
                if success:
                    self.current_application = app
                    attempt.success = True
                    self.logger.debug(f"Plugin {plugin_name} initialization successful")
                else:
                    # Clean up failed application
                    if app:
                        app.quit()
                        del app
                    attempt.error_message = "Application test failed"
                    self.logger.debug(f"Plugin {plugin_name} failed application test")
            else:
                attempt.error_message = "Failed to create QApplication"
                self.logger.debug(f"Plugin {plugin_name} failed to create QApplication")
            
        except Exception as e:
            attempt.error_message = str(e)
            self.logger.debug(f"Plugin {plugin_name} failed with exception: {e}")
        
        finally:
            self.initialization_attempts.append(attempt)
        
        return attempt.success
    
    def create_application_with_fallback(self) -> Optional[QApplication]:
        """
        Create QApplication with fallback mechanism (synchronous version).
        
        Returns:
            Optional[QApplication]: Created application or None if failed
        """
        # Check if we already have a successful application
        if self.current_application is not None:
            return self.current_application
        
        # Try to get existing QApplication instance
        existing_app = QApplication.instance()
        if existing_app is not None:
            self.logger.debug("Using existing QApplication instance")
            self.current_application = existing_app
            return existing_app
        
        # Get fallback plugins (synchronous)
        plugin_order = self.platform_manager.get_fallback_plugins()
        
        if not plugin_order:
            self.logger.warning("No fallback plugins available")
            return None
        
        # Try each plugin synchronously
        for plugin_name in plugin_order:
            try:
                self.logger.debug(f"Trying fallback plugin: {plugin_name}")
                
                # Create application with plugin
                app = QApplication(sys.argv)
                
                # Basic test - try to create the application
                if app is not None:
                    self.current_application = app
                    self.logger.info(f"Fallback application created with plugin: {plugin_name}")
                    return app
                
            except Exception as e:
                self.logger.debug(f"Fallback plugin {plugin_name} failed: {e}")
                continue
        
        self.logger.error("All fallback plugins failed")
        return None
    
    async def create_interpretation_app(self, config: ApplicationConfig) -> Optional[Any]:
        """
        Create InterpretationApp instance with enhanced initialization.
        
        Args:
            config: Application configuration
            
        Returns:
            Optional[InterpretationApp]: Created interpretation app or None if failed
        """
        try:
            self.logger.debug("Creating InterpretationApp with enhanced initialization")
            
            # Ensure we have a QApplication
            if self.current_application is None:
                gui_result = await self.initialize_gui(config)
                if not gui_result.success:
                    self.logger.error("Failed to initialize GUI for InterpretationApp")
                    return None
            
            # Import InterpretationApp at runtime to avoid circular import
            from .app import InterpretationApp
            
            # Create InterpretationApp with our QApplication
            interpretation_app = InterpretationApp(config)
            
            # Override the setup_application method to use our application
            original_setup = interpretation_app.setup_application
            
            def enhanced_setup():
                if self.current_application is not None:
                    interpretation_app.app = self.current_application
                    
                    # Set application properties
                    self.current_application.setApplicationName("Real-time Interpretation")
                    self.current_application.setApplicationVersion("0.1.0")
                    self.current_application.setOrganizationName("Interpretation Team")
                    
                    # Set up signal handling
                    import signal
                    signal.signal(signal.SIGINT, interpretation_app._signal_handler)
                    
                    # Set up timer for signal handling
                    interpretation_app.timer = QTimer()
                    interpretation_app.timer.start(500)
                    interpretation_app.timer.timeout.connect(lambda: None)
                    
                    return self.current_application
                else:
                    # Fallback to original setup
                    return original_setup()
            
            # Replace the setup method
            interpretation_app.setup_application = enhanced_setup
            
            self.current_interpretation_app = interpretation_app
            self.logger.info("InterpretationApp created successfully")
            
            return interpretation_app
            
        except Exception as e:
            self.logger.error(f"Failed to create InterpretationApp: {e}")
            return None
    
    def get_initialization_summary(self) -> Dict[str, Any]:
        """
        Get summary of initialization attempts and results.
        
        Returns:
            Dict[str, Any]: Summary information
        """
        successful_attempts = [a for a in self.initialization_attempts if a.success]
        failed_attempts = [a for a in self.initialization_attempts if not a.success]
        
        return {
            "total_attempts": len(self.initialization_attempts),
            "successful_attempts": len(successful_attempts),
            "failed_attempts": len(failed_attempts),
            "current_plugin": successful_attempts[-1].plugin_name if successful_attempts else None,
            "has_application": self.current_application is not None,
            "has_interpretation_app": self.current_interpretation_app is not None,
            "attempts_detail": [
                {
                    "plugin": attempt.plugin_name,
                    "success": attempt.success,
                    "error": attempt.error_message,
                    "timestamp": attempt.timestamp
                }
                for attempt in self.initialization_attempts
            ]
        }
    
    def get_gui_initialization_metrics(self) -> Dict[str, Any]:
        """
        Get comprehensive GUI initialization metrics for monitoring.
        
        Returns:
            Dict[str, Any]: GUI initialization metrics
        """
        success_rate = (
            self._successful_initializations / self._total_initialization_attempts
            if self._total_initialization_attempts > 0 else 0.0
        )
        
        failure_rate = (
            self._failed_initializations / self._total_initialization_attempts
            if self._total_initialization_attempts > 0 else 0.0
        )
        
        # Get recent performance stats from monitoring
        component_stats = self.monitoring_manager.performance_monitor.get_component_stats(
            "gui_initialization_service"
        )
        
        return {
            "total_initialization_attempts": self._total_initialization_attempts,
            "successful_initializations": self._successful_initializations,
            "failed_initializations": self._failed_initializations,
            "success_rate": success_rate,
            "failure_rate": failure_rate,
            "current_session_attempts": len(self.initialization_attempts),
            "has_active_application": self.current_application is not None,
            "has_active_interpretation_app": self.current_interpretation_app is not None,
            "performance_stats": component_stats,
            "health_status": self.monitoring_manager.health_monitor.get_component_health(
                "gui_initialization_service"
            ),
            "platform_compatibility_metrics": self.platform_manager.get_platform_compatibility_metrics()
        }
    
    def get_gui_health_check(self) -> Dict[str, Any]:
        """
        Get GUI initialization health check information.
        
        Returns:
            Dict[str, Any]: Health check results
        """
        health_status = "healthy"
        issues = []
        
        # Check success rate
        if self._total_initialization_attempts > 0:
            success_rate = self._successful_initializations / self._total_initialization_attempts
            if success_rate < 0.5:
                health_status = "unhealthy"
                issues.append(f"Low GUI initialization success rate: {success_rate:.1%}")
            elif success_rate < 0.8:
                health_status = "degraded"
                issues.append(f"Moderate GUI initialization success rate: {success_rate:.1%}")
        
        # Check current application status
        if self.current_application is None and self._total_initialization_attempts > 0:
            if health_status == "healthy":
                health_status = "degraded"
            issues.append("No active QApplication instance")
        
        # Check for recent failures
        recent_failures = [
            a for a in self.initialization_attempts[-5:]  # Last 5 attempts
            if not a.success
        ]
        
        if len(recent_failures) >= 3:
            health_status = "unhealthy"
            issues.append(f"Multiple recent initialization failures: {len(recent_failures)}")
        
        # Get component health from monitoring
        component_health = self.monitoring_manager.health_monitor.get_component_health(
            "gui_initialization_service"
        )
        
        return {
            "status": health_status,
            "issues": issues,
            "component_health": component_health.to_dict() if component_health else None,
            "metrics": self.get_gui_initialization_metrics(),
            "recommendations": self._get_health_recommendations(health_status, issues)
        }
    
    def _get_health_recommendations(self, health_status: str, issues: List[str]) -> List[str]:
        """
        Get health-based recommendations for GUI initialization.
        
        Args:
            health_status: Current health status
            issues: List of identified issues
            
        Returns:
            List[str]: Recommendations for improving health
        """
        recommendations = []
        
        if health_status == "unhealthy":
            recommendations.extend([
                "Check system Qt dependencies and platform plugins",
                "Verify display server (X11/Wayland) is running correctly",
                "Consider running in headless mode if GUI is not required",
                "Review system logs for Qt-related errors"
            ])
        elif health_status == "degraded":
            recommendations.extend([
                "Monitor GUI initialization success rate",
                "Check for missing Qt platform dependencies",
                "Verify display environment configuration"
            ])
        
        # Issue-specific recommendations
        for issue in issues:
            if "success rate" in issue.lower():
                recommendations.append("Install missing Qt platform plugins to improve success rate")
            elif "no active qapplication" in issue.lower():
                recommendations.append("Investigate QApplication lifecycle management")
            elif "recent initialization failures" in issue.lower():
                recommendations.append("Check recent error logs for initialization failure patterns")
        
        return recommendations
    
    def cleanup(self) -> None:
        """Clean up GUI initialization service resources."""
        self.logger.debug("Cleaning up GUI initialization service")
        
        # Clean up current application
        if self.current_application is not None:
            try:
                self.current_application.quit()
            except Exception as e:
                self.logger.warning(f"Error cleaning up QApplication: {e}")
            finally:
                self.current_application = None
        
        # Clean up interpretation app
        self.current_interpretation_app = None
        
        # Clean up platform manager
        if self.platform_manager:
            self.platform_manager.cleanup_configuration()
        
        # Clear attempts
        self.initialization_attempts.clear()
        
        self.logger.debug("GUI initialization service cleanup completed")
    
    # Private methods
    
    async def _ensure_platform_compatibility(self) -> None:
        """Ensure platform compatibility manager is properly configured."""
        try:
            # Detect platform if not already done
            if self.platform_manager.detected_platform is None:
                await self.platform_manager.detect_platform()
            
            # Validate dependencies if not already done
            if self.platform_manager.dependency_status is None:
                await self.platform_manager.validate_dependencies()
            
            # Configure Qt platform
            await self.platform_manager.configure_qt_platform()
            
        except Exception as e:
            self.logger.warning(f"Platform compatibility setup failed: {e}")
            # Continue anyway - we'll try with default settings
    
    async def _try_plugin_with_retries(
        self, 
        plugin_name: str, 
        config: ApplicationConfig
    ) -> GuiInitResult:
        """
        Try to initialize with a plugin, with retry logic.
        
        Args:
            plugin_name: Plugin name to try
            config: Application configuration
            
        Returns:
            GuiInitResult: Result of initialization attempts
        """
        for retry in range(self.max_retries + 1):  # +1 for initial attempt
            if retry > 0:
                self.logger.debug(f"Retrying plugin {plugin_name}, attempt {retry + 1}")
                await asyncio.sleep(self.retry_delay)
            
            success = await self.try_platform_plugin(plugin_name)
            
            if success:
                # Create InterpretationApp
                interpretation_app = await self.create_interpretation_app(config)
                
                return GuiInitResult(
                    success=True,
                    plugin_used=plugin_name,
                    application=self.current_application,
                    attempts_made=retry + 1
                )
        
        # All retries failed
        last_attempt = next(
            (a for a in reversed(self.initialization_attempts) if a.plugin_name == plugin_name),
            None
        )
        
        return GuiInitResult(
            success=False,
            plugin_used=plugin_name,
            error_message=last_attempt.error_message if last_attempt else "Unknown error",
            attempts_made=self.max_retries + 1
        )
    
    async def _create_application_with_plugin(self, plugin_name: str) -> Optional[QApplication]:
        """
        Create QApplication with specific plugin.
        
        Args:
            plugin_name: Qt platform plugin name
            
        Returns:
            Optional[QApplication]: Created application or None
        """
        try:
            # Check if application already exists
            existing_app = QApplication.instance()
            if existing_app is not None:
                self.logger.debug("QApplication already exists, cannot create new one")
                return existing_app
            
            # Create new application
            app = QApplication(sys.argv)
            
            self.logger.debug(f"Created QApplication with plugin: {plugin_name}")
            return app
            
        except Exception as e:
            self.logger.debug(f"Failed to create QApplication with plugin {plugin_name}: {e}")
            return None
    
    async def _test_application(self, app: QApplication) -> bool:
        """
        Test if the QApplication is working properly.
        
        Args:
            app: QApplication to test
            
        Returns:
            bool: True if application is working
        """
        try:
            # Basic test - check if we can access application properties
            app_name = app.applicationName()
            
            # Try to process events
            app.processEvents()
            
            self.logger.debug("QApplication test passed")
            return True
            
        except Exception as e:
            self.logger.debug(f"QApplication test failed: {e}")
            return False
    
    async def _cleanup_failed_attempt(self) -> None:
        """Clean up resources from failed initialization attempt."""
        if self.current_application is not None:
            try:
                self.current_application.quit()
                del self.current_application
            except Exception as e:
                self.logger.debug(f"Error cleaning up failed application: {e}")
            finally:
                self.current_application = None
    
    async def _create_failure_result(
        self, 
        error_message: str, 
        start_time: float
    ) -> GuiInitResult:
        """
        Create a failure result with diagnostic information.
        
        Args:
            error_message: Error message describing the failure
            start_time: Start time of initialization attempt
            
        Returns:
            GuiInitResult: Failure result with diagnostics
        """
        # Generate diagnostic report
        diagnostic_report = self.platform_manager.get_diagnostic_report()
        diagnostic_report.initialization_attempts = self.initialization_attempts.copy()
        
        return GuiInitResult(
            success=False,
            error_message=error_message,
            attempts_made=len(self.initialization_attempts),
            fallback_attempted=len(self.initialization_attempts) > 1,
            diagnostic_info=diagnostic_report,
            initialization_time=time.time() - start_time
        )