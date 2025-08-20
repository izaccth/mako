"""
Platform compatibility data models and interfaces for GUI initialization.

This module provides data structures and abstract interfaces for handling
Qt platform plugin compatibility across different Linux environments.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from enum import Enum


class DisplayServer(Enum):
    """Enumeration of supported display servers."""
    X11 = "x11"
    WAYLAND = "wayland"
    HEADLESS = "headless"
    UNKNOWN = "unknown"


class PlatformPlugin(Enum):
    """Enumeration of Qt platform plugins."""
    XCB = "xcb"
    WAYLAND = "wayland"
    OFFSCREEN = "offscreen"
    MINIMAL = "minimal"


@dataclass
class PlatformInfo:
    """Information about detected platform environment."""
    display_server: DisplayServer
    desktop_environment: Optional[str] = None
    available_plugins: List[str] = field(default_factory=list)
    missing_dependencies: List[str] = field(default_factory=list)
    recommended_plugin: Optional[str] = None
    fallback_plugins: List[str] = field(default_factory=list)
    environment_variables: Dict[str, str] = field(default_factory=dict)
    detection_timestamp: Optional[float] = None


@dataclass
class DependencyCheck:
    """Individual dependency check result."""
    name: str
    available: bool
    version: Optional[str] = None
    error_message: Optional[str] = None
    installation_command: Optional[str] = None


@dataclass
class DependencyStatus:
    """Status of Qt platform dependencies."""
    xcb_cursor_available: bool = False
    wayland_available: bool = False
    x11_available: bool = False
    qt_plugins_available: List[str] = field(default_factory=list)
    missing_packages: List[str] = field(default_factory=list)
    installation_commands: Dict[str, str] = field(default_factory=dict)
    dependency_checks: List[DependencyCheck] = field(default_factory=list)
    
    @property
    def has_gui_support(self) -> bool:
        """Check if any GUI dependencies are available."""
        return self.xcb_cursor_available or self.wayland_available


@dataclass
class InitializationAttempt:
    """Record of a GUI initialization attempt."""
    plugin_name: str
    success: bool
    error_message: Optional[str] = None
    timestamp: Optional[float] = None
    fallback_attempted: bool = False


@dataclass
class DiagnosticReport:
    """Comprehensive diagnostic information for troubleshooting."""
    platform_info: PlatformInfo
    dependency_status: DependencyStatus
    initialization_attempts: List[InitializationAttempt] = field(default_factory=list)
    system_info: Dict[str, Any] = field(default_factory=dict)
    recommendations: List[str] = field(default_factory=list)
    installation_instructions: List[str] = field(default_factory=list)
    generated_timestamp: Optional[float] = None


@dataclass
class GuiInitResult:
    """Result of GUI initialization attempt."""
    success: bool
    plugin_used: Optional[str] = None
    application: Optional[Any] = None  # QApplication instance
    error_message: Optional[str] = None
    fallback_attempted: bool = False
    attempts_made: int = 0
    diagnostic_info: Optional[DiagnosticReport] = None
    initialization_time: Optional[float] = None


@dataclass
class PlatformGuiConfig:
    """Extended GUI configuration with platform compatibility options."""
    enable_fallback: bool = True
    preferred_platform: Optional[str] = None
    headless_mode: bool = False
    diagnostic_mode: bool = False
    platform_detection_timeout: float = 5.0
    initialization_retries: int = 3
    force_plugin: Optional[str] = None
    enable_logging: bool = True
    log_level: str = "INFO"
    
    def __post_init__(self):
        """Validate configuration values."""
        if self.platform_detection_timeout <= 0:
            raise ValueError("platform_detection_timeout must be positive")
        if self.initialization_retries < 0:
            raise ValueError("initialization_retries must be non-negative")
        if self.log_level not in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]:
            raise ValueError(f"Invalid log_level: {self.log_level}")


# Abstract Interfaces

class PlatformDetector(ABC):
    """Abstract interface for platform detection."""
    
    @abstractmethod
    async def detect_platform(self) -> PlatformInfo:
        """
        Detect current platform and display environment.
        
        Returns:
            PlatformInfo: Detected platform information
            
        Raises:
            PlatformDetectionError: If platform detection fails
        """
        pass
    
    @abstractmethod
    async def detect_display_server(self) -> DisplayServer:
        """
        Detect the current display server.
        
        Returns:
            DisplayServer: The detected display server type
        """
        pass
    
    @abstractmethod
    def get_environment_info(self) -> Dict[str, str]:
        """
        Get relevant environment variables for platform detection.
        
        Returns:
            Dict[str, str]: Environment variables and their values
        """
        pass


class DependencyValidator(ABC):
    """Abstract interface for dependency validation."""
    
    @abstractmethod
    async def validate_dependencies(self) -> DependencyStatus:
        """
        Validate all required Qt dependencies and platform libraries.
        
        Returns:
            DependencyStatus: Status of all dependencies
            
        Raises:
            DependencyValidationError: If validation process fails
        """
        pass
    
    @abstractmethod
    async def check_qt_plugins(self) -> List[str]:
        """
        Check available Qt platform plugins.
        
        Returns:
            List[str]: List of available plugin names
        """
        pass
    
    @abstractmethod
    async def check_system_packages(self, packages: List[str]) -> Dict[str, bool]:
        """
        Check availability of system packages.
        
        Args:
            packages: List of package names to check
            
        Returns:
            Dict[str, bool]: Package availability status
        """
        pass


class GuiInitializer(ABC):
    """Abstract interface for GUI initialization."""
    
    @abstractmethod
    async def initialize_gui(self, config: 'ApplicationConfig') -> GuiInitResult:
        """
        Initialize GUI with platform compatibility checks.
        
        Args:
            config: GUI configuration options
            
        Returns:
            GuiInitResult: Result of initialization attempt
            
        Raises:
            GuiInitializationError: If initialization fails completely
        """
        pass
    
    @abstractmethod
    async def try_platform_plugin(self, plugin_name: str) -> bool:
        """
        Attempt to initialize with specific platform plugin.
        
        Args:
            plugin_name: Name of the Qt platform plugin to try
            
        Returns:
            bool: True if initialization succeeded
        """
        pass
    
    @abstractmethod
    def cleanup_failed_attempt(self) -> None:
        """Clean up resources from failed initialization attempt."""
        pass


class PlatformDiagnostics(ABC):
    """Abstract interface for platform diagnostics."""
    
    @abstractmethod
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
        pass
    
    @abstractmethod
    def get_installation_instructions(self, platform: DisplayServer) -> List[str]:
        """
        Get platform-specific installation instructions.
        
        Args:
            platform: Target platform/display server
            
        Returns:
            List[str]: Step-by-step installation instructions
        """
        pass
    
    @abstractmethod
    def format_error_message(self, error: Exception, context: Dict[str, Any]) -> str:
        """
        Format error message with troubleshooting guidance.
        
        Args:
            error: The exception that occurred
            context: Additional context information
            
        Returns:
            str: Formatted error message with guidance
        """
        pass