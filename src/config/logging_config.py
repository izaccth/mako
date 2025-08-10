"""Logging configuration for the interpretation system."""

import logging
import logging.handlers
import sys
import json
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime


class StructuredFormatter(logging.Formatter):
    """Structured JSON formatter for logs."""
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as structured JSON."""
        log_data = {
            'timestamp': datetime.fromtimestamp(record.created).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno
        }
        
        # Add exception info if present
        if record.exc_info:
            log_data['exception'] = self.formatException(record.exc_info)
        
        # Add extra fields from record
        for key, value in record.__dict__.items():
            if key not in ['name', 'msg', 'args', 'levelname', 'levelno', 'pathname',
                          'filename', 'module', 'lineno', 'funcName', 'created',
                          'msecs', 'relativeCreated', 'thread', 'threadName',
                          'processName', 'process', 'getMessage', 'exc_info',
                          'exc_text', 'stack_info']:
                log_data[key] = value
        
        return json.dumps(log_data)


class InterpretationLogger:
    """Centralized logging configuration for the interpretation system."""
    
    def __init__(self, log_dir: Optional[Path] = None, log_level: str = "INFO", 
                 structured_logging: bool = False):
        """
        Initialize logging configuration.
        
        Args:
            log_dir: Directory for log files (default: ~/.cache/interpretation_logs)
            log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            structured_logging: Whether to use structured JSON logging
        """
        self.log_dir = log_dir or Path.home() / ".cache" / "interpretation_logs"
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.log_level = getattr(logging, log_level.upper())
        self.structured_logging = structured_logging
        
        self._setup_logging()
    
    def _setup_logging(self) -> None:
        """Configure logging handlers and formatters."""
        # Create root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(self.log_level)
        
        # Clear existing handlers
        root_logger.handlers.clear()
        
        # Create formatters
        if self.structured_logging:
            structured_formatter = StructuredFormatter()
            detailed_formatter = structured_formatter
            simple_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        else:
            detailed_formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s'
            )
            simple_formatter = logging.Formatter(
                '%(asctime)s - %(levelname)s - %(message)s'
            )
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(simple_formatter)
        root_logger.addHandler(console_handler)
        
        # File handler for general logs
        general_log_file = self.log_dir / "interpretation.log"
        file_handler = logging.handlers.RotatingFileHandler(
            general_log_file,
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5
        )
        file_handler.setLevel(self.log_level)
        file_handler.setFormatter(detailed_formatter)
        root_logger.addHandler(file_handler)
        
        # Structured logs file (if enabled)
        if self.structured_logging:
            structured_log_file = self.log_dir / "structured.jsonl"
            structured_handler = logging.handlers.RotatingFileHandler(
                structured_log_file,
                maxBytes=10 * 1024 * 1024,  # 10MB
                backupCount=5
            )
            structured_handler.setLevel(self.log_level)
            structured_handler.setFormatter(structured_formatter)
            root_logger.addHandler(structured_handler)
        
        # Error log file
        error_log_file = self.log_dir / "errors.log"
        error_handler = logging.handlers.RotatingFileHandler(
            error_log_file,
            maxBytes=5 * 1024 * 1024,  # 5MB
            backupCount=3
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(detailed_formatter)
        root_logger.addHandler(error_handler)
        
        # Performance log file
        perf_log_file = self.log_dir / "performance.log"
        perf_handler = logging.handlers.RotatingFileHandler(
            perf_log_file,
            maxBytes=5 * 1024 * 1024,  # 5MB
            backupCount=3
        )
        perf_handler.setLevel(logging.DEBUG)
        perf_handler.setFormatter(detailed_formatter)
        
        # Create performance logger
        perf_logger = logging.getLogger("performance")
        perf_logger.addHandler(perf_handler)
        perf_logger.setLevel(logging.DEBUG)
        perf_logger.propagate = False
        
        # Debug log file for troubleshooting
        debug_log_file = self.log_dir / "debug.log"
        debug_handler = logging.handlers.RotatingFileHandler(
            debug_log_file,
            maxBytes=5 * 1024 * 1024,  # 5MB
            backupCount=3
        )
        debug_handler.setLevel(logging.DEBUG)
        debug_handler.setFormatter(detailed_formatter)
        
        # Create debug logger
        debug_logger = logging.getLogger("debug")
        debug_logger.addHandler(debug_handler)
        debug_logger.setLevel(logging.DEBUG)
        debug_logger.propagate = False
    
    def get_logger(self, name: str) -> logging.Logger:
        """
        Get a logger instance for a specific module.
        
        Args:
            name: Logger name (typically __name__)
            
        Returns:
            Configured logger instance
        """
        return logging.getLogger(name)
    
    def log_performance(self, operation: str, duration_ms: float, **kwargs) -> None:
        """
        Log performance metrics.
        
        Args:
            operation: Name of the operation
            duration_ms: Duration in milliseconds
            **kwargs: Additional context data
        """
        perf_logger = logging.getLogger("performance")
        if self.structured_logging:
            perf_logger.info("Performance metric", extra={
                'operation': operation,
                'duration_ms': duration_ms,
                'metric_type': 'performance',
                **kwargs
            })
        else:
            context = " | ".join([f"{k}={v}" for k, v in kwargs.items()])
            perf_logger.info(f"{operation} | {duration_ms:.2f}ms | {context}")
    
    def log_debug(self, message: str, **kwargs) -> None:
        """
        Log debug information.
        
        Args:
            message: Debug message
            **kwargs: Additional context data
        """
        debug_logger = logging.getLogger("debug")
        if self.structured_logging:
            debug_logger.debug(message, extra={
                'debug_type': 'troubleshooting',
                **kwargs
            })
        else:
            context = " | ".join([f"{k}={v}" for k, v in kwargs.items()])
            debug_logger.debug(f"{message} | {context}")
    
    def log_structured(self, level: str, message: str, **kwargs) -> None:
        """
        Log structured data.
        
        Args:
            level: Log level (debug, info, warning, error, critical)
            message: Log message
            **kwargs: Structured data fields
        """
        logger = logging.getLogger("structured")
        log_method = getattr(logger, level.lower())
        
        if self.structured_logging:
            log_method(message, extra=kwargs)
        else:
            context = " | ".join([f"{k}={v}" for k, v in kwargs.items()])
            log_method(f"{message} | {context}")


# Global logger instance
_logger_instance: Optional[InterpretationLogger] = None


def setup_logging(log_dir: Optional[Path] = None, log_level: str = "INFO", 
                 structured_logging: bool = False) -> InterpretationLogger:
    """
    Setup global logging configuration.
    
    Args:
        log_dir: Directory for log files
        log_level: Logging level
        structured_logging: Whether to use structured JSON logging
        
    Returns:
        Configured logger instance
    """
    global _logger_instance
    _logger_instance = InterpretationLogger(log_dir, log_level, structured_logging)
    return _logger_instance


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance.
    
    Args:
        name: Logger name
        
    Returns:
        Logger instance
    """
    if _logger_instance is None:
        setup_logging()
    return _logger_instance.get_logger(name)


def log_performance(operation: str, duration_ms: float, **kwargs) -> None:
    """
    Log performance metrics.
    
    Args:
        operation: Operation name
        duration_ms: Duration in milliseconds
        **kwargs: Additional context
    """
    if _logger_instance is None:
        setup_logging()
    _logger_instance.log_performance(operation, duration_ms, **kwargs)


def log_debug(message: str, **kwargs) -> None:
    """
    Log debug information.
    
    Args:
        message: Debug message
        **kwargs: Additional context
    """
    if _logger_instance is None:
        setup_logging()
    _logger_instance.log_debug(message, **kwargs)


def log_structured(level: str, message: str, **kwargs) -> None:
    """
    Log structured data.
    
    Args:
        level: Log level
        message: Log message
        **kwargs: Structured data
    """
    if _logger_instance is None:
        setup_logging()
    _logger_instance.log_structured(level, message, **kwargs)