"""Configuration module for the interpretation system."""

from .data_models import ASRConfig, MTConfig, AudioConfig, SystemConfig, UIConfig

# Import other modules conditionally to avoid dependency issues during testing
try:
    from .manager import ConfigurationManager, get_config_manager
    from .schemas import ApplicationConfig
    from .error_handling import InterpretationError
    from .logging_config import setup_logging, get_logger
    
    __all__ = [
        'ASRConfig',
        'MTConfig',
        'AudioConfig',
        'SystemConfig',
        'UIConfig',
        'ConfigurationManager',
        'get_config_manager',
        'ApplicationConfig',
        'InterpretationError',
        'setup_logging',
        'get_logger'
    ]
except ImportError:
    # If dependencies are missing, only export data models
    __all__ = [
        'ASRConfig',
        'MTConfig',
        'AudioConfig',
        'SystemConfig',
        'UIConfig'
    ]