"""Tests for error handling framework."""

import pytest
import logging
from unittest.mock import Mock, patch
from datetime import datetime, timedelta

from src.config.error_handling import (
    ErrorSeverity,
    ErrorCategory,
    ErrorContext,
    InterpretationError,
    ModelLoadingError,
    AudioInputError,
    ProcessingTimeoutError,
    ResourceExhaustionError,
    ErrorRecoveryManager,
    get_error_manager,
    handle_error
)


class TestErrorSeverity:
    """Test ErrorSeverity enum."""
    
    def test_error_severity_values(self):
        """Test that error severity enum has correct values."""
        assert ErrorSeverity.LOW.value == "low"
        assert ErrorSeverity.MEDIUM.value == "medium"
        assert ErrorSeverity.HIGH.value == "high"
        assert ErrorSeverity.CRITICAL.value == "critical"


class TestErrorCategory:
    """Test ErrorCategory enum."""
    
    def test_error_category_values(self):
        """Test that error category enum has correct values."""
        assert ErrorCategory.MODEL_LOADING.value == "model_loading"
        assert ErrorCategory.AUDIO_INPUT.value == "audio_input"
        assert ErrorCategory.PROCESSING_TIMEOUT.value == "processing_timeout"
        assert ErrorCategory.RESOURCE_EXHAUSTION.value == "resource_exhaustion"
        assert ErrorCategory.CONFIGURATION.value == "configuration"
        assert ErrorCategory.NETWORK.value == "network"
        assert ErrorCategory.HARDWARE.value == "hardware"
        assert ErrorCategory.UNKNOWN.value == "unknown"


class TestErrorContext:
    """Test ErrorContext dataclass."""
    
    def test_error_context_creation(self):
        """Test creating error context."""
        timestamp = datetime.now()
        context = ErrorContext(
            error_id="test_001",
            category=ErrorCategory.MODEL_LOADING,
            severity=ErrorSeverity.HIGH,
            message="Test error",
            exception=None,
            timestamp=timestamp,
            component="test_component",
            additional_data={"key": "value"}
        )
        
        assert context.error_id == "test_001"
        assert context.category == ErrorCategory.MODEL_LOADING
        assert context.severity == ErrorSeverity.HIGH
        assert context.message == "Test error"
        assert context.timestamp == timestamp
        assert context.component == "test_component"
        assert context.additional_data == {"key": "value"}
    
    def test_error_context_with_exception(self):
        """Test error context with exception generates stack trace."""
        exception = ValueError("Test exception")
        context = ErrorContext(
            error_id="test_002",
            category=ErrorCategory.UNKNOWN,
            severity=ErrorSeverity.MEDIUM,
            message="Test error with exception",
            exception=exception,
            timestamp=datetime.now(),
            component="test_component",
            additional_data={}
        )
        
        assert context.exception == exception
        assert context.stack_trace is not None
        assert len(context.stack_trace) > 0


class TestInterpretationError:
    """Test InterpretationError and its subclasses."""
    
    def test_interpretation_error_creation(self):
        """Test creating base interpretation error."""
        error = InterpretationError(
            "Test error",
            category=ErrorCategory.CONFIGURATION,
            severity=ErrorSeverity.LOW,
            extra_data="test"
        )
        
        assert str(error) == "Test error"
        assert error.message == "Test error"
        assert error.category == ErrorCategory.CONFIGURATION
        assert error.severity == ErrorSeverity.LOW
        assert error.additional_data["extra_data"] == "test"
    
    def test_model_loading_error(self):
        """Test ModelLoadingError."""
        error = ModelLoadingError("Failed to load model", model_name="test_model")
        
        assert error.category == ErrorCategory.MODEL_LOADING
        assert error.severity == ErrorSeverity.HIGH
        assert error.additional_data["model_name"] == "test_model"
    
    def test_audio_input_error(self):
        """Test AudioInputError."""
        error = AudioInputError("Audio device not found", device_id="device_123")
        
        assert error.category == ErrorCategory.AUDIO_INPUT
        assert error.severity == ErrorSeverity.MEDIUM
        assert error.additional_data["device_id"] == "device_123"
    
    def test_processing_timeout_error(self):
        """Test ProcessingTimeoutError."""
        error = ProcessingTimeoutError(
            "Processing timed out",
            timeout_ms=1000,
            actual_ms=1500
        )
        
        assert error.category == ErrorCategory.PROCESSING_TIMEOUT
        assert error.severity == ErrorSeverity.HIGH
        assert error.additional_data["timeout_ms"] == 1000
        assert error.additional_data["actual_ms"] == 1500
    
    def test_resource_exhaustion_error(self):
        """Test ResourceExhaustionError."""
        error = ResourceExhaustionError("Out of memory", resource_type="GPU")
        
        assert error.category == ErrorCategory.RESOURCE_EXHAUSTION
        assert error.severity == ErrorSeverity.CRITICAL
        assert error.additional_data["resource_type"] == "GPU"


class TestErrorRecoveryManager:
    """Test ErrorRecoveryManager."""
    
    @pytest.fixture
    def error_manager(self):
        """Create error recovery manager for testing."""
        return ErrorRecoveryManager()
    
    def test_error_manager_initialization(self, error_manager):
        """Test error manager initialization."""
        assert error_manager.logger is not None
        assert len(error_manager.recovery_strategies) == 4
        assert error_manager.error_history == []
    
    def test_handle_interpretation_error(self, error_manager):
        """Test handling InterpretationError."""
        error = ModelLoadingError("Failed to load", model_name="test_model")
        
        result = error_manager.handle_error(error, "model_manager")
        
        assert len(error_manager.error_history) == 1
        context = error_manager.error_history[0]
        assert context.category == ErrorCategory.MODEL_LOADING
        assert context.severity == ErrorSeverity.HIGH
        assert context.component == "model_manager"
    
    def test_handle_generic_error(self, error_manager):
        """Test handling generic Python exception."""
        error = ValueError("Generic error")
        
        result = error_manager.handle_error(error, "test_component")
        
        assert len(error_manager.error_history) == 1
        context = error_manager.error_history[0]
        assert context.category == ErrorCategory.UNKNOWN
        assert context.severity == ErrorSeverity.MEDIUM
    
    def test_classify_error(self, error_manager):
        """Test error classification."""
        # Model loading error
        model_error = Exception("Failed to load model")
        assert error_manager._classify_error(model_error) == ErrorCategory.MODEL_LOADING
        
        # Audio error
        audio_error = Exception("Microphone not found")
        assert error_manager._classify_error(audio_error) == ErrorCategory.AUDIO_INPUT
        
        # Timeout error
        timeout_error = Exception("Processing timeout exceeded")
        assert error_manager._classify_error(timeout_error) == ErrorCategory.PROCESSING_TIMEOUT
        
        # Resource error
        memory_error = Exception("Out of memory")
        assert error_manager._classify_error(memory_error) == ErrorCategory.RESOURCE_EXHAUSTION
        
        # Unknown error
        unknown_error = Exception("Something went wrong")
        assert error_manager._classify_error(unknown_error) == ErrorCategory.UNKNOWN
    
    @patch('src.config.error_handling.logging.getLogger')
    def test_log_error_levels(self, mock_logger, error_manager):
        """Test that errors are logged with appropriate levels."""
        mock_logger_instance = Mock()
        mock_logger.return_value = mock_logger_instance
        error_manager.logger = mock_logger_instance
        
        # Test different severity levels
        contexts = [
            ErrorContext("1", ErrorCategory.UNKNOWN, ErrorSeverity.CRITICAL, "Critical", None, datetime.now(), "test", {}),
            ErrorContext("2", ErrorCategory.UNKNOWN, ErrorSeverity.HIGH, "High", None, datetime.now(), "test", {}),
            ErrorContext("3", ErrorCategory.UNKNOWN, ErrorSeverity.MEDIUM, "Medium", None, datetime.now(), "test", {}),
            ErrorContext("4", ErrorCategory.UNKNOWN, ErrorSeverity.LOW, "Low", None, datetime.now(), "test", {})
        ]
        
        for context in contexts:
            error_manager._log_error(context)
        
        mock_logger_instance.critical.assert_called_once()
        mock_logger_instance.error.assert_called_once()
        mock_logger_instance.warning.assert_called_once()
        mock_logger_instance.info.assert_called_once()
    
    def test_suggest_user_actions_model_loading(self, error_manager):
        """Test user action suggestions for model loading errors."""
        context = ErrorContext(
            "test", ErrorCategory.MODEL_LOADING, ErrorSeverity.HIGH,
            "Model failed", None, datetime.now(), "test", {}
        )
        
        suggestions = error_manager.suggest_user_actions(context)
        
        assert len(suggestions) > 0
        assert any("internet connection" in s.lower() for s in suggestions)
        assert any("disk space" in s.lower() for s in suggestions)
        assert any("different model" in s.lower() for s in suggestions)
    
    def test_suggest_user_actions_audio_input(self, error_manager):
        """Test user action suggestions for audio input errors."""
        context = ErrorContext(
            "test", ErrorCategory.AUDIO_INPUT, ErrorSeverity.MEDIUM,
            "Audio failed", None, datetime.now(), "test", {}
        )
        
        suggestions = error_manager.suggest_user_actions(context)
        
        assert len(suggestions) > 0
        assert any("microphone" in s.lower() for s in suggestions)
        assert any("audio device" in s.lower() for s in suggestions)
        assert any("permissions" in s.lower() for s in suggestions)
    
    def test_suggest_user_actions_timeout(self, error_manager):
        """Test user action suggestions for timeout errors."""
        context = ErrorContext(
            "test", ErrorCategory.PROCESSING_TIMEOUT, ErrorSeverity.HIGH,
            "Timeout", None, datetime.now(), "test", {}
        )
        
        suggestions = error_manager.suggest_user_actions(context)
        
        assert len(suggestions) > 0
        assert any("applications" in s.lower() for s in suggestions)
        assert any("faster model" in s.lower() for s in suggestions)
        assert any("temperature" in s.lower() for s in suggestions)
    
    def test_suggest_user_actions_resource_exhaustion(self, error_manager):
        """Test user action suggestions for resource exhaustion errors."""
        context = ErrorContext(
            "test", ErrorCategory.RESOURCE_EXHAUSTION, ErrorSeverity.CRITICAL,
            "Out of memory", None, datetime.now(), "test", {}
        )
        
        suggestions = error_manager.suggest_user_actions(context)
        
        assert len(suggestions) > 0
        assert any("applications" in s.lower() for s in suggestions)
        assert any("cpu-only" in s.lower() for s in suggestions)
        assert any("cache size" in s.lower() for s in suggestions)
    
    def test_get_error_statistics_empty(self, error_manager):
        """Test error statistics with no errors."""
        stats = error_manager.get_error_statistics()
        assert stats == {}
    
    def test_get_error_statistics_with_errors(self, error_manager):
        """Test error statistics with multiple errors."""
        # Add some test errors
        errors = [
            ModelLoadingError("Error 1", model_name="model1"),
            AudioInputError("Error 2", device_id="device1"),
            ProcessingTimeoutError("Error 3", timeout_ms=1000, actual_ms=1500),
            ModelLoadingError("Error 4", model_name="model2")
        ]
        
        for error in errors:
            error_manager.handle_error(error, "test_component")
        
        stats = error_manager.get_error_statistics()
        
        assert stats["total_errors"] == 4
        assert stats["by_category"]["model_loading"] == 2
        assert stats["by_category"]["audio_input"] == 1
        assert stats["by_category"]["processing_timeout"] == 1
        assert stats["by_severity"]["high"] == 3
        assert stats["by_severity"]["medium"] == 1
        assert stats["by_component"]["test_component"] == 4
    
    def test_recovery_strategy_execution(self, error_manager):
        """Test that recovery strategies are called."""
        # Create a mock recovery function
        mock_recovery = Mock(return_value=True)
        
        # Replace the strategy in the dictionary
        error_manager.recovery_strategies[ErrorCategory.MODEL_LOADING] = mock_recovery
        
        error = ModelLoadingError("Test error", model_name="test")
        result = error_manager.handle_error(error, "test_component")
        
        # Check that the strategy was called
        mock_recovery.assert_called_once()
        assert result is True
    
    def test_recovery_strategy_failure(self, error_manager):
        """Test handling of recovery strategy failures."""
        # Create a mock recovery function that raises an exception
        mock_recovery = Mock(side_effect=Exception("Recovery failed"))
        
        # Replace the strategy in the dictionary
        error_manager.recovery_strategies[ErrorCategory.MODEL_LOADING] = mock_recovery
        
        error = ModelLoadingError("Test error", model_name="test")
        result = error_manager.handle_error(error, "test_component")
        
        # Should not raise exception, should return None
        assert result is None
        mock_recovery.assert_called_once()


class TestGlobalErrorManager:
    """Test global error manager functions."""
    
    def test_get_error_manager_singleton(self):
        """Test that get_error_manager returns singleton."""
        manager1 = get_error_manager()
        manager2 = get_error_manager()
        assert manager1 is manager2
    
    def test_handle_error_global_function(self):
        """Test global handle_error function."""
        error = ValueError("Test error")
        result = handle_error(error, "test_component", extra_data="test")
        
        # Should use global manager
        manager = get_error_manager()
        assert len(manager.error_history) > 0


class TestErrorRecoveryStrategies:
    """Test specific error recovery strategies."""
    
    @pytest.fixture
    def error_manager(self):
        """Create error recovery manager for testing."""
        return ErrorRecoveryManager()
    
    def test_handle_model_failure(self, error_manager):
        """Test model failure recovery strategy."""
        context = ErrorContext(
            "test", ErrorCategory.MODEL_LOADING, ErrorSeverity.HIGH,
            "Model failed", None, datetime.now(), "model_manager", {}
        )
        
        result = error_manager._handle_model_failure(context)
        # Currently returns False as placeholder
        assert result is False
    
    def test_handle_audio_failure(self, error_manager):
        """Test audio failure recovery strategy."""
        context = ErrorContext(
            "test", ErrorCategory.AUDIO_INPUT, ErrorSeverity.MEDIUM,
            "Audio failed", None, datetime.now(), "audio_processor", {}
        )
        
        result = error_manager._handle_audio_failure(context)
        # Currently returns False as placeholder
        assert result is False
    
    def test_handle_timeout(self, error_manager):
        """Test timeout recovery strategy."""
        context = ErrorContext(
            "test", ErrorCategory.PROCESSING_TIMEOUT, ErrorSeverity.HIGH,
            "Timeout", None, datetime.now(), "pipeline", {}
        )
        
        result = error_manager._handle_timeout(context)
        # Currently returns None as placeholder
        assert result is None
    
    def test_handle_resource_exhaustion(self, error_manager):
        """Test resource exhaustion recovery strategy."""
        context = ErrorContext(
            "test", ErrorCategory.RESOURCE_EXHAUSTION, ErrorSeverity.CRITICAL,
            "Out of memory", None, datetime.now(), "resource_monitor", {}
        )
        
        result = error_manager._handle_resource_exhaustion(context)
        # Currently returns False as placeholder
        assert result is False


class TestErrorContextIntegration:
    """Test error context integration with real scenarios."""
    
    def test_error_context_with_additional_data(self):
        """Test error context with complex additional data."""
        additional_data = {
            "model_name": "test_model",
            "device": "cuda:0",
            "memory_usage": 1024,
            "timestamp": datetime.now().isoformat()
        }
        
        error = ModelLoadingError("Failed to load", **additional_data)
        manager = ErrorRecoveryManager()
        
        manager.handle_error(error, "model_manager", **additional_data)
        
        context = manager.error_history[0]
        assert context.additional_data["model_name"] == "test_model"
        assert context.additional_data["device"] == "cuda:0"
        assert context.additional_data["memory_usage"] == 1024
    
    def test_error_history_ordering(self):
        """Test that error history maintains chronological order."""
        manager = ErrorRecoveryManager()
        
        # Add errors with small delays
        import time
        errors = [
            ValueError("Error 1"),
            ValueError("Error 2"),
            ValueError("Error 3")
        ]
        
        for i, error in enumerate(errors):
            manager.handle_error(error, f"component_{i}")
            if i < len(errors) - 1:
                time.sleep(0.01)  # Small delay to ensure different timestamps
        
        # Check chronological order
        timestamps = [ctx.timestamp for ctx in manager.error_history]
        assert timestamps == sorted(timestamps)
    
    def test_error_statistics_recent_errors(self):
        """Test recent errors calculation in statistics."""
        manager = ErrorRecoveryManager()
        
        # Add old error
        old_context = ErrorContext(
            "old", ErrorCategory.UNKNOWN, ErrorSeverity.LOW,
            "Old error", None, datetime.now() - timedelta(hours=2),
            "test", {}
        )
        manager.error_history.append(old_context)
        
        # Add recent error
        manager.handle_error(ValueError("Recent error"), "test")
        
        stats = manager.get_error_statistics()
        assert stats["total_errors"] == 2
        assert stats["recent_errors"] == 1  # Only the recent one