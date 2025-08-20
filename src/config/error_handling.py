"""Error handling framework for the interpretation system."""

import logging
import traceback
from enum import Enum
from dataclasses import dataclass
from typing import Optional, List, Dict, Any, Callable
from datetime import datetime


class ErrorSeverity(Enum):
    """Error severity levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ErrorCategory(Enum):
    """Error categories for classification."""
    MODEL_LOADING = "model_loading"
    AUDIO_INPUT = "audio_input"
    PROCESSING_TIMEOUT = "processing_timeout"
    RESOURCE_EXHAUSTION = "resource_exhaustion"
    CONFIGURATION = "configuration"
    NETWORK = "network"
    HARDWARE = "hardware"
    UNKNOWN = "unknown"


@dataclass
class ErrorContext:
    """Context information for error handling."""
    error_id: str
    category: ErrorCategory
    severity: ErrorSeverity
    message: str
    exception: Optional[Exception]
    timestamp: datetime
    component: str
    additional_data: Dict[str, Any]
    stack_trace: Optional[str] = None
    
    def __post_init__(self):
        """Generate stack trace if exception is provided."""
        if self.exception and not self.stack_trace:
            self.stack_trace = traceback.format_exception(
                type(self.exception), self.exception, self.exception.__traceback__
            )


class InterpretationError(Exception):
    """Base exception class for interpretation system errors."""
    
    def __init__(self, message: str, category: ErrorCategory = ErrorCategory.UNKNOWN, 
                 severity: ErrorSeverity = ErrorSeverity.MEDIUM, **kwargs):
        super().__init__(message)
        self.message = message
        self.category = category
        self.severity = severity
        self.additional_data = kwargs
        
        # Set validation_errors as direct attribute if provided
        if 'validation_errors' in kwargs:
            self.validation_errors = kwargs['validation_errors']


class ModelLoadingError(InterpretationError):
    """Error during model loading operations."""
    
    def __init__(self, message: str, model_name: str, **kwargs):
        super().__init__(message, ErrorCategory.MODEL_LOADING, ErrorSeverity.HIGH, 
                         model_name=model_name, **kwargs)


class AudioInputError(InterpretationError):
    """Error during audio input operations."""
    
    def __init__(self, message: str, device_id: Optional[str] = None, **kwargs):
        super().__init__(message, ErrorCategory.AUDIO_INPUT, ErrorSeverity.MEDIUM,
                         device_id=device_id, **kwargs)


class ProcessingTimeoutError(InterpretationError):
    """Error when processing exceeds timeout limits."""
    
    def __init__(self, message: str, timeout_ms: int, actual_ms: int, **kwargs):
        super().__init__(message, ErrorCategory.PROCESSING_TIMEOUT, ErrorSeverity.HIGH,
                         timeout_ms=timeout_ms, actual_ms=actual_ms, **kwargs)


class ResourceExhaustionError(InterpretationError):
    """Error when system resources are exhausted."""
    
    def __init__(self, message: str, resource_type: str, **kwargs):
        super().__init__(message, ErrorCategory.RESOURCE_EXHAUSTION, ErrorSeverity.CRITICAL,
                         resource_type=resource_type, **kwargs)


class PlatformDetectionError(InterpretationError):
    """Error during platform detection operations."""
    
    def __init__(self, message: str, platform: Optional[str] = None, **kwargs):
        super().__init__(message, ErrorCategory.CONFIGURATION, ErrorSeverity.HIGH,
                         platform=platform, **kwargs)


class PlatformCompatibilityError(InterpretationError):
    """Error during platform compatibility operations."""
    
    def __init__(self, message: str, platform: Optional[str] = None, **kwargs):
        super().__init__(message, ErrorCategory.CONFIGURATION, ErrorSeverity.HIGH,
                         platform=platform, **kwargs)


class DependencyValidationError(InterpretationError):
    """Error during dependency validation operations."""
    
    def __init__(self, message: str, dependency: Optional[str] = None, **kwargs):
        super().__init__(message, ErrorCategory.CONFIGURATION, ErrorSeverity.HIGH,
                         dependency=dependency, **kwargs)


class GuiInitializationError(InterpretationError):
    """Error during GUI initialization operations."""
    
    def __init__(self, message: str, plugin: Optional[str] = None, **kwargs):
        super().__init__(message, ErrorCategory.CONFIGURATION, ErrorSeverity.CRITICAL,
                         plugin=plugin, **kwargs)


class ErrorRecoveryManager:
    """Manages error recovery strategies and user guidance."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.recovery_strategies: Dict[ErrorCategory, Callable] = {
            ErrorCategory.MODEL_LOADING: self._handle_model_failure,
            ErrorCategory.AUDIO_INPUT: self._handle_audio_failure,
            ErrorCategory.PROCESSING_TIMEOUT: self._handle_timeout,
            ErrorCategory.RESOURCE_EXHAUSTION: self._handle_resource_exhaustion,
        }
        self.error_history: List[ErrorContext] = []
    
    def handle_error(self, error: Exception, component: str, **additional_data) -> Optional[Any]:
        """
        Handle an error with appropriate recovery strategy.
        
        Args:
            error: The exception that occurred
            component: Component where error occurred
            **additional_data: Additional context data
            
        Returns:
            Recovery result if successful, None otherwise
        """
        # Determine error category and severity
        if isinstance(error, InterpretationError):
            category = error.category
            severity = error.severity
        else:
            category = self._classify_error(error)
            severity = ErrorSeverity.MEDIUM
        
        # Create error context
        error_context = ErrorContext(
            error_id=f"{component}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            category=category,
            severity=severity,
            message=str(error),
            exception=error,
            timestamp=datetime.now(),
            component=component,
            additional_data=additional_data
        )
        
        # Log error
        self._log_error(error_context)
        
        # Store in history
        self.error_history.append(error_context)
        
        # Attempt recovery
        recovery_strategy = self.recovery_strategies.get(category)
        if recovery_strategy:
            try:
                return recovery_strategy(error_context)
            except Exception as recovery_error:
                self.logger.error(f"Recovery strategy failed: {recovery_error}")
        
        return None
    
    def _classify_error(self, error: Exception) -> ErrorCategory:
        """Classify unknown errors based on error message and type."""
        error_msg = str(error).lower()
        
        if "model" in error_msg or "load" in error_msg:
            return ErrorCategory.MODEL_LOADING
        elif "audio" in error_msg or "microphone" in error_msg:
            return ErrorCategory.AUDIO_INPUT
        elif "timeout" in error_msg or "time" in error_msg:
            return ErrorCategory.PROCESSING_TIMEOUT
        elif "memory" in error_msg or "resource" in error_msg:
            return ErrorCategory.RESOURCE_EXHAUSTION
        else:
            return ErrorCategory.UNKNOWN
    
    def _log_error(self, error_context: ErrorContext) -> None:
        """Log error with appropriate level based on severity."""
        log_msg = f"[{error_context.error_id}] {error_context.message}"
        
        if error_context.severity == ErrorSeverity.CRITICAL:
            self.logger.critical(log_msg, extra={"error_context": error_context})
        elif error_context.severity == ErrorSeverity.HIGH:
            self.logger.error(log_msg, extra={"error_context": error_context})
        elif error_context.severity == ErrorSeverity.MEDIUM:
            self.logger.warning(log_msg, extra={"error_context": error_context})
        else:
            self.logger.info(log_msg, extra={"error_context": error_context})
    
    def _handle_model_failure(self, error_context: ErrorContext) -> bool:
        """Handle model loading failures with fallback strategies."""
        self.logger.info(f"Attempting model failure recovery for {error_context.component}")
        # Recovery logic will be implemented in model manager
        return False
    
    def _handle_audio_failure(self, error_context: ErrorContext) -> bool:
        """Handle audio input failures with device switching."""
        self.logger.info(f"Attempting audio failure recovery for {error_context.component}")
        # Recovery logic will be implemented in audio processor
        return False
    
    def _handle_timeout(self, error_context: ErrorContext) -> Optional[Any]:
        """Handle processing timeouts with partial results."""
        self.logger.info(f"Attempting timeout recovery for {error_context.component}")
        # Recovery logic will be implemented in pipeline managers
        return None
    
    def _handle_resource_exhaustion(self, error_context: ErrorContext) -> bool:
        """Handle resource exhaustion with optimization strategies."""
        self.logger.info(f"Attempting resource exhaustion recovery for {error_context.component}")
        # Recovery logic will be implemented in resource monitor
        return False
    
    def suggest_user_actions(self, error_context: ErrorContext) -> List[str]:
        """
        Suggest user actions based on error context.
        
        Args:
            error_context: Error context information
            
        Returns:
            List of suggested user actions
        """
        suggestions = []
        
        if error_context.category == ErrorCategory.MODEL_LOADING:
            suggestions.extend([
                "Check internet connection for model download",
                "Verify sufficient disk space for model files",
                "Try switching to a different model in settings",
                "Restart the application"
            ])
        elif error_context.category == ErrorCategory.AUDIO_INPUT:
            suggestions.extend([
                "Check microphone connection and permissions",
                "Try selecting a different audio device",
                "Adjust audio input levels",
                "Restart audio services"
            ])
        elif error_context.category == ErrorCategory.PROCESSING_TIMEOUT:
            suggestions.extend([
                "Close other resource-intensive applications",
                "Switch to faster model variants",
                "Reduce audio input quality",
                "Check system temperature"
            ])
        elif error_context.category == ErrorCategory.RESOURCE_EXHAUSTION:
            suggestions.extend([
                "Close unnecessary applications",
                "Switch to CPU-only mode",
                "Reduce model cache size",
                "Restart the application"
            ])
        
        return suggestions
    
    def get_error_statistics(self) -> Dict[str, Any]:
        """Get error statistics for monitoring."""
        if not self.error_history:
            return {}
        
        stats = {
            "total_errors": len(self.error_history),
            "by_category": {},
            "by_severity": {},
            "by_component": {},
            "recent_errors": len([e for e in self.error_history 
                                if (datetime.now() - e.timestamp).seconds < 3600])
        }
        
        for error in self.error_history:
            # Count by category
            category = error.category.value
            stats["by_category"][category] = stats["by_category"].get(category, 0) + 1
            
            # Count by severity
            severity = error.severity.value
            stats["by_severity"][severity] = stats["by_severity"].get(severity, 0) + 1
            
            # Count by component
            component = error.component
            stats["by_component"][component] = stats["by_component"].get(component, 0) + 1
        
        return stats


# Global error recovery manager
_error_manager: Optional[ErrorRecoveryManager] = None


def get_error_manager() -> ErrorRecoveryManager:
    """Get the global error recovery manager."""
    global _error_manager
    if _error_manager is None:
        _error_manager = ErrorRecoveryManager()
    return _error_manager


def handle_error(error: Exception, component: str, **additional_data) -> Optional[Any]:
    """
    Handle an error using the global error manager.
    
    Args:
        error: The exception that occurred
        component: Component where error occurred
        **additional_data: Additional context data
        
    Returns:
        Recovery result if successful, None otherwise
    """
    return get_error_manager().handle_error(error, component, **additional_data)