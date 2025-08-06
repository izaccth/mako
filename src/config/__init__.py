"""Configuration management module with dataclass schemas."""

from .schemas import (
    ApplicationConfig,
    ASRConfig,
    MTConfig,
    AudioConfig,
    GUIConfig,
    SystemConfig,
    LoggingConfig,
    ModelConfig,
    LanguageConfig
)
from .manager import ConfigurationManager, get_config_manager, get_config
from .logging_config import setup_logging, get_logger, log_performance
from .error_handling import (
    ErrorRecoveryManager,
    InterpretationError,
    ModelLoadingError,
    AudioInputError,
    ProcessingTimeoutError,
    ResourceExhaustionError,
    get_error_manager,
    handle_error
)

__all__ = [
    # Configuration schemas
    'ApplicationConfig',
    'ASRConfig',
    'MTConfig',
    'AudioConfig',
    'GUIConfig',
    'SystemConfig',
    'LoggingConfig',
    'ModelConfig',
    'LanguageConfig',
    
    # Configuration management
    'ConfigurationManager',
    'get_config_manager',
    'get_config',
    
    # Logging
    'setup_logging',
    'get_logger',
    'log_performance',
    
    # Error handling
    'ErrorRecoveryManager',
    'InterpretationError',
    'ModelLoadingError',
    'AudioInputError',
    'ProcessingTimeoutError',
    'ResourceExhaustionError',
    'get_error_manager',
    'handle_error'
]