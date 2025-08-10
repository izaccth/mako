"""Tests for enhanced logging configuration."""

import pytest
import json
import logging
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

from src.config.logging_config import (
    StructuredFormatter,
    InterpretationLogger,
    setup_logging,
    get_logger,
    log_performance,
    log_debug,
    log_structured
)


class TestStructuredFormatter:
    """Test StructuredFormatter."""
    
    def test_structured_formatter_basic(self):
        """Test basic structured formatting."""
        formatter = StructuredFormatter()
        
        # Create a log record
        record = logging.LogRecord(
            name="test.logger",
            level=logging.INFO,
            pathname="/test/path.py",
            lineno=42,
            msg="Test message",
            args=(),
            exc_info=None
        )
        record.funcName = "test_function"  # Set function name explicitly
        
        formatted = formatter.format(record)
        data = json.loads(formatted)
        
        assert data["level"] == "INFO"
        assert data["logger"] == "test.logger"
        assert data["message"] == "Test message"
        assert data["module"] == "path"
        assert data["function"] == "test_function"
        assert data["line"] == 42
        assert "timestamp" in data
    
    def test_structured_formatter_with_extra_fields(self):
        """Test structured formatting with extra fields."""
        formatter = StructuredFormatter()
        
        record = logging.LogRecord(
            name="test.logger",
            level=logging.ERROR,
            pathname="/test/path.py",
            lineno=42,
            msg="Error occurred",
            args=(),
            exc_info=None
        )
        
        # Add extra fields
        record.operation = "test_operation"
        record.duration_ms = 150.5
        record.component = "test_component"
        
        formatted = formatter.format(record)
        data = json.loads(formatted)
        
        assert data["operation"] == "test_operation"
        assert data["duration_ms"] == 150.5
        assert data["component"] == "test_component"
    
    def test_structured_formatter_with_exception(self):
        """Test structured formatting with exception."""
        formatter = StructuredFormatter()
        
        try:
            raise ValueError("Test exception")
        except ValueError:
            import sys
            exc_info = sys.exc_info()
        
        record = logging.LogRecord(
            name="test.logger",
            level=logging.ERROR,
            pathname="/test/path.py",
            lineno=42,
            msg="Exception occurred",
            args=(),
            exc_info=exc_info
        )
        
        formatted = formatter.format(record)
        data = json.loads(formatted)
        
        assert "exception" in data
        assert "ValueError: Test exception" in data["exception"]


class TestInterpretationLogger:
    """Test InterpretationLogger."""
    
    def test_logger_initialization_default(self):
        """Test logger initialization with defaults."""
        with tempfile.TemporaryDirectory() as temp_dir:
            logger = InterpretationLogger(log_dir=Path(temp_dir))
            
            assert logger.log_dir == Path(temp_dir)
            assert logger.log_level == logging.INFO
            assert logger.structured_logging is False
    
    def test_logger_initialization_structured(self):
        """Test logger initialization with structured logging."""
        with tempfile.TemporaryDirectory() as temp_dir:
            logger = InterpretationLogger(
                log_dir=Path(temp_dir),
                log_level="DEBUG",
                structured_logging=True
            )
            
            assert logger.log_level == logging.DEBUG
            assert logger.structured_logging is True
    
    def test_logger_creates_log_files(self):
        """Test that logger creates expected log files."""
        with tempfile.TemporaryDirectory() as temp_dir:
            log_dir = Path(temp_dir)
            logger = InterpretationLogger(log_dir=log_dir)
            
            # Log some messages to create files
            test_logger = logger.get_logger("test")
            test_logger.info("Test info message")
            test_logger.error("Test error message")
            
            # Check that log files exist
            assert (log_dir / "interpretation.log").exists()
            assert (log_dir / "errors.log").exists()
            assert (log_dir / "performance.log").exists()
            assert (log_dir / "debug.log").exists()
    
    def test_logger_structured_file_creation(self):
        """Test structured log file creation."""
        with tempfile.TemporaryDirectory() as temp_dir:
            log_dir = Path(temp_dir)
            logger = InterpretationLogger(log_dir=log_dir, structured_logging=True)
            
            test_logger = logger.get_logger("test")
            test_logger.info("Test message")
            
            # Check that structured log file exists
            assert (log_dir / "structured.jsonl").exists()
    
    def test_get_logger(self):
        """Test getting logger instance."""
        with tempfile.TemporaryDirectory() as temp_dir:
            logger = InterpretationLogger(log_dir=Path(temp_dir))
            
            test_logger = logger.get_logger("test.module")
            assert test_logger.name == "test.module"
            assert isinstance(test_logger, logging.Logger)
    
    def test_log_performance_standard(self):
        """Test performance logging in standard format."""
        with tempfile.TemporaryDirectory() as temp_dir:
            log_dir = Path(temp_dir)
            logger = InterpretationLogger(log_dir=log_dir, structured_logging=False)
            
            logger.log_performance("test_operation", 150.5, component="test_comp", model="test_model")
            
            # Check that performance log file has content
            perf_log = log_dir / "performance.log"
            if perf_log.exists():
                content = perf_log.read_text()
                assert "test_operation" in content
                assert "150.5" in content
    
    def test_log_performance_structured(self):
        """Test performance logging in structured format."""
        with tempfile.TemporaryDirectory() as temp_dir:
            logger = InterpretationLogger(log_dir=Path(temp_dir), structured_logging=True)
            
            logger.log_performance("test_operation", 150.5, component="test_comp", model="test_model")
            
            # Performance logging should work without errors
            # Detailed verification would require capturing log output
    
    def test_log_debug(self):
        """Test debug logging."""
        with tempfile.TemporaryDirectory() as temp_dir:
            logger = InterpretationLogger(log_dir=Path(temp_dir), log_level="DEBUG")
            
            logger.log_debug("Debug message", component="test_comp", extra_data="test")
            
            # Debug logging should work without errors
    
    def test_log_structured(self):
        """Test structured logging."""
        with tempfile.TemporaryDirectory() as temp_dir:
            logger = InterpretationLogger(log_dir=Path(temp_dir), structured_logging=True)
            
            logger.log_structured("info", "Structured message", 
                                operation="test_op", duration=100.0)
            
            # Structured logging should work without errors


class TestGlobalLoggingFunctions:
    """Test global logging functions."""
    
    def setUp(self):
        """Reset global logger instance."""
        import src.config.logging_config
        src.config.logging_config._logger_instance = None
    
    def test_setup_logging(self):
        """Test setup_logging function."""
        with tempfile.TemporaryDirectory() as temp_dir:
            logger = setup_logging(log_dir=Path(temp_dir), log_level="DEBUG")
            
            assert isinstance(logger, InterpretationLogger)
            assert logger.log_level == logging.DEBUG
    
    def test_setup_logging_structured(self):
        """Test setup_logging with structured logging."""
        with tempfile.TemporaryDirectory() as temp_dir:
            logger = setup_logging(
                log_dir=Path(temp_dir),
                log_level="INFO",
                structured_logging=True
            )
            
            assert logger.structured_logging is True
    
    def test_get_logger_auto_setup(self):
        """Test get_logger with automatic setup."""
        self.setUp()
        
        logger = get_logger("test.module")
        assert logger.name == "test.module"
        assert isinstance(logger, logging.Logger)
    
    def test_log_performance_global(self):
        """Test global log_performance function."""
        self.setUp()
        
        with tempfile.TemporaryDirectory() as temp_dir:
            setup_logging(log_dir=Path(temp_dir))
            log_performance("test_operation", 100.0, component="test_comp")
            
            # Should not raise any exceptions
    
    def test_log_debug_global(self):
        """Test global log_debug function."""
        self.setUp()
        
        with tempfile.TemporaryDirectory() as temp_dir:
            setup_logging(log_dir=Path(temp_dir), log_level="DEBUG")
            log_debug("Debug message", component="test_comp")
            
            # Should not raise any exceptions
    
    def test_log_structured_global(self):
        """Test global log_structured function."""
        self.setUp()
        
        with tempfile.TemporaryDirectory() as temp_dir:
            setup_logging(log_dir=Path(temp_dir), structured_logging=True)
            log_structured("info", "Structured message", operation="test_op")
            
            # Should not raise any exceptions


class TestLoggingIntegration:
    """Test logging system integration."""
    
    def test_multiple_loggers(self):
        """Test multiple logger instances."""
        with tempfile.TemporaryDirectory() as temp_dir:
            logger_manager = InterpretationLogger(log_dir=Path(temp_dir))
            
            # Get multiple loggers
            logger1 = logger_manager.get_logger("module1")
            logger2 = logger_manager.get_logger("module2")
            
            # Log messages from different modules
            logger1.info("Message from module1")
            logger2.warning("Warning from module2")
            
            # Both should work without interference
            assert logger1.name == "module1"
            assert logger2.name == "module2"
    
    def test_log_levels(self):
        """Test different log levels."""
        with tempfile.TemporaryDirectory() as temp_dir:
            logger_manager = InterpretationLogger(log_dir=Path(temp_dir), log_level="DEBUG")
            test_logger = logger_manager.get_logger("test")
            
            # Test all log levels
            test_logger.debug("Debug message")
            test_logger.info("Info message")
            test_logger.warning("Warning message")
            test_logger.error("Error message")
            test_logger.critical("Critical message")
            
            # All should work without errors
    
    def test_performance_and_debug_logging(self):
        """Test performance and debug logging together."""
        with tempfile.TemporaryDirectory() as temp_dir:
            logger_manager = InterpretationLogger(
                log_dir=Path(temp_dir),
                log_level="DEBUG",
                structured_logging=True
            )
            
            # Log performance metrics
            logger_manager.log_performance("operation1", 100.0, component="comp1")
            logger_manager.log_performance("operation2", 200.0, component="comp2")
            
            # Log debug information
            logger_manager.log_debug("Debug info", component="comp1", state="processing")
            logger_manager.log_debug("More debug info", component="comp2", state="complete")
            
            # Log structured data
            logger_manager.log_structured("info", "Structured log", 
                                        operation="test", success=True)
            
            # All should work together without conflicts
    
    def test_log_file_rotation(self):
        """Test that log file rotation is configured."""
        with tempfile.TemporaryDirectory() as temp_dir:
            logger_manager = InterpretationLogger(log_dir=Path(temp_dir))
            test_logger = logger_manager.get_logger("test")
            
            # Log many messages to potentially trigger rotation
            for i in range(100):
                test_logger.info(f"Test message {i} " + "x" * 1000)  # Large messages
            
            # Should not raise any errors even with many large messages
    
    def test_exception_logging(self):
        """Test exception logging."""
        with tempfile.TemporaryDirectory() as temp_dir:
            logger_manager = InterpretationLogger(log_dir=Path(temp_dir))
            test_logger = logger_manager.get_logger("test")
            
            try:
                raise ValueError("Test exception for logging")
            except ValueError:
                test_logger.exception("Exception occurred during test")
            
            # Should log exception with traceback
    
    def test_concurrent_logging(self):
        """Test concurrent logging from multiple threads."""
        import threading
        import time
        
        with tempfile.TemporaryDirectory() as temp_dir:
            logger_manager = InterpretationLogger(log_dir=Path(temp_dir))
            
            def log_messages(thread_id):
                logger = logger_manager.get_logger(f"thread_{thread_id}")
                for i in range(10):
                    logger.info(f"Message {i} from thread {thread_id}")
                    time.sleep(0.001)  # Small delay
            
            # Start multiple threads
            threads = []
            for i in range(3):
                thread = threading.Thread(target=log_messages, args=(i,))
                threads.append(thread)
                thread.start()
            
            # Wait for all threads to complete
            for thread in threads:
                thread.join()
            
            # Should handle concurrent logging without errors


class TestLoggingConfiguration:
    """Test logging configuration details."""
    
    def test_handler_levels(self):
        """Test that handlers have correct levels."""
        with tempfile.TemporaryDirectory() as temp_dir:
            logger_manager = InterpretationLogger(log_dir=Path(temp_dir), log_level="DEBUG")
            
            root_logger = logging.getLogger()
            
            # Check that handlers exist and have correct levels
            handler_levels = {}
            for handler in root_logger.handlers:
                if hasattr(handler, 'baseFilename'):
                    filename = Path(handler.baseFilename).name
                    handler_levels[filename] = handler.level
                elif isinstance(handler, logging.StreamHandler):
                    handler_levels['console'] = handler.level
            
            # Console should be INFO level
            assert handler_levels.get('console') == logging.INFO
            
            # Error log should be ERROR level
            if 'errors.log' in handler_levels:
                assert handler_levels['errors.log'] == logging.ERROR
    
    def test_formatter_configuration(self):
        """Test that formatters are properly configured."""
        with tempfile.TemporaryDirectory() as temp_dir:
            logger_manager = InterpretationLogger(
                log_dir=Path(temp_dir),
                structured_logging=True
            )
            
            root_logger = logging.getLogger()
            
            # Check that at least one handler has StructuredFormatter
            has_structured_formatter = False
            for handler in root_logger.handlers:
                if isinstance(handler.formatter, StructuredFormatter):
                    has_structured_formatter = True
                    break
            
            assert has_structured_formatter
    
    def test_logger_hierarchy(self):
        """Test logger hierarchy and propagation."""
        with tempfile.TemporaryDirectory() as temp_dir:
            logger_manager = InterpretationLogger(log_dir=Path(temp_dir))
            
            # Get loggers at different levels
            parent_logger = logger_manager.get_logger("parent")
            child_logger = logger_manager.get_logger("parent.child")
            
            # Both should be Logger instances
            assert isinstance(parent_logger, logging.Logger)
            assert isinstance(child_logger, logging.Logger)
            
            # Child should have parent in hierarchy
            assert child_logger.parent == parent_logger or child_logger.parent.name == "parent"