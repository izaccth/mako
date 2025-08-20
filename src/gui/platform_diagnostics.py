"""
Platform diagnostics and error reporting for GUI initialization.

This module provides comprehensive diagnostic utilities for troubleshooting
Qt platform plugin compatibility issues, generating detailed reports, and
providing platform-specific installation guidance.
"""

import os
import platform
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import logging

from .platform_models import (
    PlatformDiagnostics,
    PlatformInfo,
    DependencyStatus,
    InitializationAttempt,
    DiagnosticReport,
    DisplayServer,
    DependencyCheck
)
from ..config.error_handling import PlatformDetectionError, GuiInitializationError
from ..config.monitoring import get_monitoring_manager


logger = logging.getLogger(__name__)


class LinuxPlatformDiagnostics(PlatformDiagnostics):
    """
    Platform diagnostics implementation for Linux environments.
    
    Provides comprehensive diagnostic reporting, error analysis, and
    platform-specific troubleshooting guidance for Qt GUI initialization issues.
    """
    
    def __init__(self):
        """Initialize platform diagnostics."""
        self.logger = logging.getLogger(__name__)
        self._system_info_cache: Optional[Dict[str, Any]] = None
        
        # Initialize monitoring
        self.monitoring_manager = get_monitoring_manager()
        self.monitoring_manager.register_component("gui_platform_diagnostics")
        
    def generate_diagnostic_report(
        self,
        platform_info: PlatformInfo,
        dependency_status: DependencyStatus,
        initialization_attempts: List[InitializationAttempt]
    ) -> DiagnosticReport:
        """
        Generate comprehensive diagnostic report.
        
        Args:
            platform_info: Detected platform information
            dependency_status: Dependency validation results
            initialization_attempts: List of initialization attempts
            
        Returns:
            DiagnosticReport: Comprehensive diagnostic information
        """
        start_time = time.time()
        
        self.logger.info("Generating comprehensive diagnostic report", extra={
            'platform': platform_info.display_server.value,
            'has_gui_support': dependency_status.has_gui_support,
            'initialization_attempts': len(initialization_attempts),
            'component': 'gui_platform_diagnostics',
            'operation': 'diagnostic_report_generation'
        })
        
        try:
            with self.monitoring_manager.measure_operation(
                "diagnostic_report_generation",
                "gui_platform_diagnostics",
                platform=platform_info.display_server.value,
                has_gui_support=dependency_status.has_gui_support
            ):
                # Collect system information
                system_info = self._collect_system_information()
                
                # Generate recommendations based on findings
                recommendations = self._generate_recommendations(
                    platform_info, dependency_status, initialization_attempts
                )
                
                # Generate installation instructions
                installation_instructions = self.get_installation_instructions(
                    platform_info.display_server
                )
            
            # Create diagnostic report
            report = DiagnosticReport(
                platform_info=platform_info,
                dependency_status=dependency_status,
                initialization_attempts=initialization_attempts,
                system_info=system_info,
                recommendations=recommendations,
                installation_instructions=installation_instructions,
                generated_timestamp=time.time()
            )
            
            duration_ms = (time.time() - start_time) * 1000
            
            self.logger.info("Diagnostic report generated successfully", extra={
                'generation_duration_ms': duration_ms,
                'recommendations_count': len(recommendations),
                'installation_instructions_count': len(installation_instructions),
                'component': 'gui_platform_diagnostics',
                'operation': 'diagnostic_report_success'
            })
            
            # Record successful diagnostic generation
            self.monitoring_manager.record_performance(
                "diagnostic_report_generation",
                duration_ms,
                "gui_platform_diagnostics",
                success=True,
                platform=platform_info.display_server.value,
                recommendations_count=len(recommendations),
                instructions_count=len(installation_instructions)
            )
            
            self.monitoring_manager.health_monitor.record_success("gui_platform_diagnostics")
            
            return report
            
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            
            self.logger.error(f"Failed to generate diagnostic report: {e}", extra={
                'error_type': type(e).__name__,
                'duration_ms': duration_ms,
                'component': 'gui_platform_diagnostics',
                'operation': 'diagnostic_report_failure'
            })
            
            # Record error
            self.monitoring_manager.record_performance(
                "diagnostic_report_generation",
                duration_ms,
                "gui_platform_diagnostics",
                success=False,
                error=str(e),
                error_type=type(e).__name__
            )
            
            self.monitoring_manager.health_monitor.record_error(
                "gui_platform_diagnostics",
                f"Failed to generate diagnostic report: {e}"
            )
            
            raise
    
    def get_installation_instructions(self, platform: DisplayServer) -> List[str]:
        """
        Get platform-specific installation instructions.
        
        Args:
            platform: Target platform/display server
            
        Returns:
            List[str]: Step-by-step installation instructions
        """
        instructions = []
        
        # Detect distribution
        distro_info = self._detect_distribution()
        distro_name = distro_info.get('name', 'unknown').lower()
        
        self.logger.debug(f"Generating installation instructions for {platform.value} on {distro_name}")
        
        if platform == DisplayServer.X11:
            instructions.extend(self._get_x11_installation_instructions(distro_name))
        elif platform == DisplayServer.WAYLAND:
            instructions.extend(self._get_wayland_installation_instructions(distro_name))
        elif platform == DisplayServer.HEADLESS:
            instructions.extend(self._get_headless_installation_instructions(distro_name))
        else:
            instructions.extend(self._get_generic_installation_instructions(distro_name))
        
        # Add common Qt installation steps
        instructions.extend(self._get_qt_installation_instructions(distro_name))
        
        return instructions
    
    def format_error_message(self, error: Exception, context: Dict[str, Any]) -> str:
        """
        Format error message with troubleshooting guidance.
        
        Args:
            error: The exception that occurred
            context: Additional context information
            
        Returns:
            str: Formatted error message with guidance
        """
        error_type = type(error).__name__
        error_message = str(error)
        
        self.logger.debug(f"Formatting error message for {error_type}: {error_message}")
        
        # Build formatted message
        formatted_message = f"GUI Initialization Error: {error_type}\n"
        formatted_message += f"Details: {error_message}\n\n"
        
        # Add context information
        if context:
            formatted_message += "Context Information:\n"
            for key, value in context.items():
                formatted_message += f"  {key}: {value}\n"
            formatted_message += "\n"
        
        # Add specific troubleshooting guidance based on error type
        troubleshooting = self._get_error_specific_guidance(error, context)
        if troubleshooting:
            formatted_message += "Troubleshooting Steps:\n"
            for i, step in enumerate(troubleshooting, 1):
                formatted_message += f"  {i}. {step}\n"
            formatted_message += "\n"
        
        # Add general guidance
        general_guidance = self._get_general_troubleshooting_guidance()
        if general_guidance:
            formatted_message += "General Guidance:\n"
            for step in general_guidance:
                formatted_message += f"  • {step}\n"
        
        return formatted_message
    
    def generate_platform_compatibility_summary(
        self,
        platform_info: PlatformInfo,
        dependency_status: DependencyStatus
    ) -> str:
        """
        Generate a summary of platform compatibility status.
        
        Args:
            platform_info: Detected platform information
            dependency_status: Dependency validation results
            
        Returns:
            str: Human-readable compatibility summary
        """
        summary = []
        
        # Platform detection summary
        summary.append(f"Platform Detection Summary:")
        summary.append(f"  Display Server: {platform_info.display_server.value}")
        summary.append(f"  Desktop Environment: {platform_info.desktop_environment or 'Unknown'}")
        summary.append(f"  Recommended Plugin: {platform_info.recommended_plugin or 'None'}")
        summary.append("")
        
        # Dependency status summary
        summary.append("Dependency Status:")
        summary.append(f"  XCB Support: {'✓' if dependency_status.xcb_cursor_available else '✗'}")
        summary.append(f"  Wayland Support: {'✓' if dependency_status.wayland_available else '✗'}")
        summary.append(f"  X11 Support: {'✓' if dependency_status.x11_available else '✗'}")
        summary.append(f"  GUI Support Available: {'✓' if dependency_status.has_gui_support else '✗'}")
        summary.append("")
        
        # Missing packages
        if dependency_status.missing_packages:
            summary.append("Missing Packages:")
            for package in dependency_status.missing_packages:
                summary.append(f"  • {package}")
            summary.append("")
        
        # Installation commands
        if dependency_status.installation_commands:
            summary.append("Installation Commands:")
            for distro, command in dependency_status.installation_commands.items():
                summary.append(f"  {distro.title()}: {command}")
            summary.append("")
        
        return "\n".join(summary)
    
    def validate_qt_environment(self) -> Dict[str, Any]:
        """
        Validate Qt environment configuration.
        
        Returns:
            Dict[str, Any]: Qt environment validation results
        """
        validation_results = {
            'qt_version': None,
            'qt_platform_plugin': None,
            'qt_plugin_path': None,
            'qt_library_path': None,
            'environment_variables': {},
            'issues': []
        }
        
        # Check Qt version
        try:
            import PyQt6.QtCore
            validation_results['qt_version'] = PyQt6.QtCore.QT_VERSION_STR
        except ImportError:
            try:
                import PyQt5.QtCore
                validation_results['qt_version'] = PyQt5.QtCore.QT_VERSION_STR
            except ImportError:
                validation_results['issues'].append("No PyQt installation found")
        
        # Check Qt environment variables
        qt_env_vars = [
            'QT_QPA_PLATFORM',
            'QT_QPA_PLATFORMTHEME',
            'QT_PLUGIN_PATH',
            'QT_LIBRARY_PATH',
            'QT_DEBUG_PLUGINS'
        ]
        
        for var in qt_env_vars:
            value = os.environ.get(var)
            if value:
                validation_results['environment_variables'][var] = value
                
                if var == 'QT_QPA_PLATFORM':
                    validation_results['qt_platform_plugin'] = value
                elif var == 'QT_PLUGIN_PATH':
                    validation_results['qt_plugin_path'] = value
                elif var == 'QT_LIBRARY_PATH':
                    validation_results['qt_library_path'] = value
        
        # Validate plugin paths
        if validation_results['qt_plugin_path']:
            plugin_paths = validation_results['qt_plugin_path'].split(':')
            for path in plugin_paths:
                if not Path(path).exists():
                    validation_results['issues'].append(f"Qt plugin path does not exist: {path}")
        
        return validation_results
    
    def _collect_system_information(self) -> Dict[str, Any]:
        """
        Collect comprehensive system information for diagnostics.
        
        Returns:
            Dict[str, Any]: System information dictionary
        """
        if self._system_info_cache is not None:
            return self._system_info_cache
        
        system_info = {}
        
        # Basic system information
        system_info['platform'] = platform.platform()
        system_info['system'] = platform.system()
        system_info['release'] = platform.release()
        system_info['version'] = platform.version()
        system_info['machine'] = platform.machine()
        system_info['processor'] = platform.processor()
        system_info['python_version'] = sys.version
        
        # Distribution information
        system_info['distribution'] = self._detect_distribution()
        
        # Environment variables
        system_info['environment'] = self._get_relevant_environment_variables()
        
        # Display information
        system_info['display_info'] = self._get_display_information()
        
        # Process information
        system_info['running_processes'] = self._get_relevant_processes()
        
        # Qt environment
        system_info['qt_environment'] = self.validate_qt_environment()
        
        # Cache the results
        self._system_info_cache = system_info
        
        return system_info
    
    def _detect_distribution(self) -> Dict[str, str]:
        """
        Detect Linux distribution information.
        
        Returns:
            Dict[str, str]: Distribution information
        """
        distro_info = {
            'name': 'unknown',
            'version': 'unknown',
            'id': 'unknown'
        }
        
        # Try to read /etc/os-release
        try:
            with open('/etc/os-release', 'r') as f:
                for line in f:
                    if line.startswith('NAME='):
                        distro_info['name'] = line.split('=', 1)[1].strip().strip('"')
                    elif line.startswith('VERSION='):
                        distro_info['version'] = line.split('=', 1)[1].strip().strip('"')
                    elif line.startswith('ID='):
                        distro_info['id'] = line.split('=', 1)[1].strip().strip('"')
        except FileNotFoundError:
            pass
        
        # Fallback to lsb_release
        if distro_info['name'] == 'unknown':
            try:
                result = subprocess.run(
                    ['lsb_release', '-d'],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                if result.returncode == 0:
                    distro_info['name'] = result.stdout.split(':', 1)[1].strip()
            except (subprocess.TimeoutExpired, FileNotFoundError):
                pass
        
        return distro_info
    
    def _get_relevant_environment_variables(self) -> Dict[str, str]:
        """
        Get environment variables relevant to GUI initialization.
        
        Returns:
            Dict[str, str]: Relevant environment variables
        """
        relevant_vars = [
            'DISPLAY', 'WAYLAND_DISPLAY', 'XDG_SESSION_TYPE',
            'XDG_CURRENT_DESKTOP', 'DESKTOP_SESSION', 'GDMSESSION',
            'QT_QPA_PLATFORM', 'QT_QPA_PLATFORMTHEME', 'QT_PLUGIN_PATH',
            'QT_LIBRARY_PATH', 'QT_DEBUG_PLUGINS',
            'SSH_CLIENT', 'SSH_TTY', 'TERM',
            'LD_LIBRARY_PATH', 'PATH'
        ]
        
        env_vars = {}
        for var in relevant_vars:
            value = os.environ.get(var)
            if value is not None:
                env_vars[var] = value
        
        return env_vars
    
    def _get_display_information(self) -> Dict[str, Any]:
        """
        Get display server and graphics information.
        
        Returns:
            Dict[str, Any]: Display information
        """
        display_info = {}
        
        # Check display server processes
        display_processes = self._check_display_processes()
        display_info['display_processes'] = display_processes
        
        # Check graphics drivers
        try:
            result = subprocess.run(
                ['lspci', '-k'],
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                graphics_cards = []
                for line in result.stdout.split('\n'):
                    if 'VGA' in line or 'Display' in line:
                        graphics_cards.append(line.strip())
                display_info['graphics_cards'] = graphics_cards
        except (subprocess.TimeoutExpired, FileNotFoundError):
            display_info['graphics_cards'] = []
        
        # Check X11 server information
        if os.environ.get('DISPLAY'):
            try:
                result = subprocess.run(
                    ['xdpyinfo'],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                if result.returncode == 0:
                    display_info['x11_info'] = result.stdout[:500]  # Truncate for brevity
            except (subprocess.TimeoutExpired, FileNotFoundError):
                pass
        
        return display_info
    
    def _check_display_processes(self) -> List[str]:
        """
        Check for running display server processes.
        
        Returns:
            List[str]: List of detected display processes
        """
        display_processes = []
        
        process_patterns = [
            'Xorg', 'X', 'wayland', 'weston', 'sway', 'mutter',
            'kwin', 'gnome-shell', 'plasma'
        ]
        
        for pattern in process_patterns:
            try:
                result = subprocess.run(
                    ['pgrep', '-f', pattern],
                    capture_output=True,
                    text=True,
                    timeout=2
                )
                if result.returncode == 0 and result.stdout.strip():
                    display_processes.append(pattern)
            except (subprocess.TimeoutExpired, FileNotFoundError):
                continue
        
        return display_processes
    
    def _get_relevant_processes(self) -> List[str]:
        """
        Get list of processes relevant to GUI functionality.
        
        Returns:
            List[str]: List of relevant running processes
        """
        relevant_processes = []
        
        process_patterns = [
            'dbus', 'systemd', 'pulseaudio', 'pipewire',
            'gnome', 'kde', 'xfce', 'lxde'
        ]
        
        for pattern in process_patterns:
            try:
                result = subprocess.run(
                    ['pgrep', '-f', pattern],
                    capture_output=True,
                    text=True,
                    timeout=2
                )
                if result.returncode == 0 and result.stdout.strip():
                    relevant_processes.append(pattern)
            except (subprocess.TimeoutExpired, FileNotFoundError):
                continue
        
        return relevant_processes
    
    def _generate_recommendations(
        self,
        platform_info: PlatformInfo,
        dependency_status: DependencyStatus,
        initialization_attempts: List[InitializationAttempt]
    ) -> List[str]:
        """
        Generate specific recommendations based on diagnostic findings.
        
        Args:
            platform_info: Platform detection results
            dependency_status: Dependency validation results
            initialization_attempts: GUI initialization attempts
            
        Returns:
            List[str]: List of specific recommendations
        """
        recommendations = []
        
        # Analyze initialization failures
        if initialization_attempts:
            failed_attempts = [a for a in initialization_attempts if not a.success]
            if failed_attempts:
                recommendations.append("GUI initialization failed. Consider the following:")
                
                # Check for common error patterns
                for attempt in failed_attempts:
                    if attempt.error_message:
                        if 'xcb' in attempt.error_message.lower():
                            recommendations.append("Install XCB cursor libraries: libxcb-cursor0-dev")
                        elif 'wayland' in attempt.error_message.lower():
                            recommendations.append("Install Wayland development libraries")
                        elif 'plugin' in attempt.error_message.lower():
                            recommendations.append("Check Qt platform plugin availability")
        
        # Platform-specific recommendations
        if platform_info.display_server == DisplayServer.HEADLESS:
            recommendations.append("Running in headless environment - consider using --headless flag")
        elif platform_info.display_server == DisplayServer.UNKNOWN:
            recommendations.append("Could not detect display server - check DISPLAY and WAYLAND_DISPLAY variables")
        
        # Dependency-based recommendations
        if not dependency_status.has_gui_support:
            recommendations.append("No GUI dependencies available - install Qt platform libraries")
        
        if dependency_status.missing_packages:
            recommendations.append(f"Install missing packages: {', '.join(dependency_status.missing_packages[:3])}")
        
        # Environment-based recommendations
        if not platform_info.environment_variables.get('DISPLAY') and not platform_info.environment_variables.get('WAYLAND_DISPLAY'):
            recommendations.append("No display environment detected - ensure X11 or Wayland is running")
        
        return recommendations
    
    def _get_x11_installation_instructions(self, distro: str) -> List[str]:
        """Get X11-specific installation instructions."""
        instructions = []
        
        if 'ubuntu' in distro or 'debian' in distro:
            instructions.extend([
                "Install X11 development libraries:",
                "sudo apt-get update",
                "sudo apt-get install libx11-dev libxext-dev libxrender-dev",
                "sudo apt-get install libxcb1-dev libxcb-cursor-dev libxcb-xinerama-dev",
                "sudo apt-get install libxcb-randr0-dev libxcb-render0-dev libxcb-shape0-dev"
            ])
        elif 'fedora' in distro or 'redhat' in distro or 'centos' in distro:
            instructions.extend([
                "Install X11 development libraries:",
                "sudo dnf install libX11-devel libXext-devel libXrender-devel",
                "sudo dnf install libxcb-devel xcb-util-cursor-devel xcb-util-devel"
            ])
        elif 'arch' in distro:
            instructions.extend([
                "Install X11 development libraries:",
                "sudo pacman -S libx11 libxext libxrender",
                "sudo pacman -S libxcb xcb-util-cursor xcb-util"
            ])
        else:
            instructions.extend([
                "Install X11 development libraries for your distribution",
                "Required packages: libx11-dev, libxcb-dev, libxcb-cursor-dev"
            ])
        
        return instructions
    
    def _get_wayland_installation_instructions(self, distro: str) -> List[str]:
        """Get Wayland-specific installation instructions."""
        instructions = []
        
        if 'ubuntu' in distro or 'debian' in distro:
            instructions.extend([
                "Install Wayland development libraries:",
                "sudo apt-get update",
                "sudo apt-get install libwayland-dev libwayland-client0",
                "sudo apt-get install libxkbcommon-dev libwayland-cursor0"
            ])
        elif 'fedora' in distro or 'redhat' in distro or 'centos' in distro:
            instructions.extend([
                "Install Wayland development libraries:",
                "sudo dnf install wayland-devel libxkbcommon-devel"
            ])
        elif 'arch' in distro:
            instructions.extend([
                "Install Wayland development libraries:",
                "sudo pacman -S wayland libxkbcommon"
            ])
        else:
            instructions.extend([
                "Install Wayland development libraries for your distribution",
                "Required packages: libwayland-dev, libxkbcommon-dev"
            ])
        
        return instructions
    
    def _get_headless_installation_instructions(self, distro: str) -> List[str]:
        """Get headless mode installation instructions."""
        return [
            "For headless operation:",
            "1. Use the --headless flag to run without GUI",
            "2. Ensure offscreen Qt platform plugin is available",
            "3. Set QT_QPA_PLATFORM=offscreen environment variable"
        ]
    
    def _get_generic_installation_instructions(self, distro: str) -> List[str]:
        """Get generic installation instructions."""
        return [
            "Install basic GUI dependencies:",
            "1. Install Qt development libraries",
            "2. Install X11 or Wayland libraries",
            "3. Verify display server is running"
        ]
    
    def _get_qt_installation_instructions(self, distro: str) -> List[str]:
        """Get Qt-specific installation instructions."""
        instructions = []
        
        if 'ubuntu' in distro or 'debian' in distro:
            instructions.extend([
                "",
                "Install Qt6 libraries:",
                "sudo apt-get install qt6-base-dev qt6-tools-dev",
                "sudo apt-get install python3-pyqt6 python3-pyqt6-dev"
            ])
        elif 'fedora' in distro or 'redhat' in distro or 'centos' in distro:
            instructions.extend([
                "",
                "Install Qt6 libraries:",
                "sudo dnf install qt6-qtbase-devel qt6-qttools-devel",
                "sudo dnf install python3-pyqt6 python3-pyqt6-devel"
            ])
        elif 'arch' in distro:
            instructions.extend([
                "",
                "Install Qt6 libraries:",
                "sudo pacman -S qt6-base qt6-tools",
                "sudo pacman -S python-pyqt6"
            ])
        else:
            instructions.extend([
                "",
                "Install Qt6 libraries for your distribution",
                "Required: qt6-base-dev, python3-pyqt6"
            ])
        
        return instructions
    
    def _get_error_specific_guidance(
        self, 
        error: Exception, 
        context: Dict[str, Any]
    ) -> List[str]:
        """
        Get error-specific troubleshooting guidance.
        
        Args:
            error: The exception that occurred
            context: Additional context information
            
        Returns:
            List[str]: Error-specific troubleshooting steps
        """
        guidance = []
        error_message = str(error).lower()
        
        # XCB-related errors
        if 'xcb' in error_message:
            guidance.extend([
                "Install XCB cursor libraries: sudo apt-get install libxcb-cursor0-dev",
                "Check if X11 server is running: echo $DISPLAY",
                "Try setting QT_QPA_PLATFORM=wayland if Wayland is available"
            ])
        
        # Wayland-related errors
        elif 'wayland' in error_message:
            guidance.extend([
                "Install Wayland libraries: sudo apt-get install libwayland-dev",
                "Check if Wayland is running: echo $WAYLAND_DISPLAY",
                "Try setting QT_QPA_PLATFORM=xcb as fallback"
            ])
        
        # Plugin loading errors
        elif 'plugin' in error_message or 'platform' in error_message:
            guidance.extend([
                "Check available Qt plugins: find /usr -name '*platform*' 2>/dev/null",
                "Set QT_DEBUG_PLUGINS=1 for detailed plugin loading information",
                "Try different platform plugins: QT_QPA_PLATFORM=offscreen"
            ])
        
        # Display connection errors
        elif 'display' in error_message or 'connection' in error_message:
            guidance.extend([
                "Check display server connection: xset q (for X11)",
                "Verify display environment variables are set correctly",
                "If using SSH, enable X11 forwarding: ssh -X"
            ])
        
        # Permission errors
        elif 'permission' in error_message:
            guidance.extend([
                "Check file permissions for Qt libraries and plugins",
                "Ensure user has access to display server",
                "Try running with different user permissions"
            ])
        
        return guidance
    
    def _get_general_troubleshooting_guidance(self) -> List[str]:
        """
        Get general troubleshooting guidance.
        
        Returns:
            List[str]: General troubleshooting steps
        """
        return [
            "Run with --gui-diagnostics flag for detailed analysis",
            "Check system logs for additional error information",
            "Try running in headless mode with --headless flag",
            "Verify all required system packages are installed",
            "Update Qt and PyQt to the latest versions",
            "Check for conflicting Qt installations"
        ]


class MockPlatformDiagnostics(PlatformDiagnostics):
    """
    Mock platform diagnostics for testing purposes.
    
    Provides predetermined diagnostic responses for unit tests.
    """
    
    def __init__(
        self,
        mock_recommendations: Optional[List[str]] = None,
        mock_instructions: Optional[List[str]] = None,
        mock_error_message: Optional[str] = None
    ):
        """
        Initialize mock platform diagnostics.
        
        Args:
            mock_recommendations: Predetermined recommendations
            mock_instructions: Predetermined installation instructions
            mock_error_message: Predetermined error message format
        """
        self.mock_recommendations = mock_recommendations or ["Mock recommendation"]
        self.mock_instructions = mock_instructions or ["Mock installation instruction"]
        self.mock_error_message = mock_error_message or "Mock error message with guidance"
    
    def generate_diagnostic_report(
        self,
        platform_info: PlatformInfo,
        dependency_status: DependencyStatus,
        initialization_attempts: List[InitializationAttempt]
    ) -> DiagnosticReport:
        """Return mock diagnostic report."""
        return DiagnosticReport(
            platform_info=platform_info,
            dependency_status=dependency_status,
            initialization_attempts=initialization_attempts,
            system_info={'mock': True},
            recommendations=self.mock_recommendations,
            installation_instructions=self.mock_instructions,
            generated_timestamp=time.time()
        )
    
    def get_installation_instructions(self, platform: DisplayServer) -> List[str]:
        """Return mock installation instructions."""
        return self.mock_instructions
    
    def format_error_message(self, error: Exception, context: Dict[str, Any]) -> str:
        """Return mock formatted error message."""
        return self.mock_error_message