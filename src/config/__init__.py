"""Configuration module for the interpretation system."""

from .data_models import ASRConfig, MTConfig, AudioConfig, SystemConfig, UIConfig

# Import other modules conditionally to avoid dependency issues during testing
try:
    from .manager import ConfigManager
    from .schemas import ConfigSchema
    from .error_handling import ConfigError
    from .logging_config import setup_logging
    
    __all__ = [
        'ASRConfig',
        'MTConfig',
        'AudioConfig',
        'SystemConfig',
        'UIConfig',
        'ConfigManager',
        'ConfigSchema',
        'ConfigError',
        'setup_logging'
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