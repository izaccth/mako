"""Configuration schemas using dataclasses for the interpretation system."""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from pathlib import Path
import json
import yaml


@dataclass
class ASRConfig:
    """Configuration for ASR (Automatic Speech Recognition) pipeline."""
    primary_model: str = "pythaiASR"
    fallback_models: List[str] = field(default_factory=lambda: ["thonburian_whisper", "faster_whisper"])
    device_preference: str = "cuda"  # cuda, cpu, auto
    confidence_threshold: float = 0.7
    timeout_ms: int = 1500
    sample_rate: int = 16000
    chunk_duration_ms: int = 1000
    enable_vad: bool = True  # Voice Activity Detection
    vad_threshold: float = 0.5


@dataclass
class MTConfig:
    """Configuration for MT (Machine Translation) pipeline."""
    primary_model: str = "marianmt_opus"
    fallback_models: List[str] = field(default_factory=lambda: ["m2m_100", "nllb_200"])
    device_preference: str = "cuda"  # cuda, cpu, auto
    confidence_threshold: float = 0.8
    timeout_ms: int = 500
    enable_alternatives: bool = True
    max_alternatives: int = 3
    batch_size: int = 1


@dataclass
class AudioConfig:
    """Configuration for audio processing."""
    sample_rate: int = 16000
    channels: int = 1  # Mono
    bit_depth: int = 16
    buffer_size: int = 4096
    device_id: Optional[str] = None  # Auto-select if None
    input_gain: float = 1.0
    noise_reduction: bool = True
    auto_gain_control: bool = True
    echo_cancellation: bool = False


@dataclass
class GuiConfig:
    """Configuration for GUI application with platform compatibility options."""
    # Basic GUI settings
    theme: str = "light"  # light, dark, auto
    font_size: int = 12
    window_width: int = 800
    window_height: int = 600
    always_on_top: bool = False
    minimize_to_tray: bool = True
    show_confidence_scores: bool = True
    show_processing_time: bool = False
    auto_scroll_history: bool = True
    max_history_items: int = 100
    
    # Platform compatibility options
    enable_fallback: bool = True
    preferred_platform: Optional[str] = None
    headless_mode: bool = False
    diagnostic_mode: bool = False
    platform_detection_timeout: float = 5.0
    initialization_retries: int = 3
    force_plugin: Optional[str] = None
    enable_platform_logging: bool = True
    platform_log_level: str = "INFO"
    
    def __post_init__(self):
        """Validate GUI configuration values."""
        errors = []
        
        # Validate platform compatibility settings
        if self.platform_detection_timeout <= 0:
            errors.append("platform_detection_timeout must be positive")
        if self.initialization_retries < 0:
            errors.append("initialization_retries must be non-negative")
        if self.platform_log_level not in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]:
            errors.append(f"Invalid platform_log_level: {self.platform_log_level}")
        
        # Validate basic GUI settings
        if self.font_size <= 0:
            errors.append("font_size must be positive")
        if self.window_width <= 0 or self.window_height <= 0:
            errors.append("window dimensions must be positive")
        if self.max_history_items <= 0:
            errors.append("max_history_items must be positive")
        if self.theme not in ["light", "dark", "auto"]:
            errors.append(f"Invalid theme: {self.theme}")
        
        # Validate platform plugin if specified
        if self.force_plugin is not None:
            valid_plugins = ["xcb", "wayland", "offscreen", "minimal"]
            if self.force_plugin not in valid_plugins:
                errors.append(f"Invalid force_plugin: {self.force_plugin}. Must be one of {valid_plugins}")
        
        # Validate preferred platform if specified
        if self.preferred_platform is not None:
            valid_platforms = ["xcb", "wayland", "offscreen", "minimal"]
            if self.preferred_platform not in valid_platforms:
                errors.append(f"Invalid preferred_platform: {self.preferred_platform}. Must be one of {valid_platforms}")
        
        if errors:
            raise ValueError(f"GuiConfig validation failed: {'; '.join(errors)}")


@dataclass
class SystemConfig:
    """Configuration for system resources and performance."""
    max_memory_usage_gb: int = 12
    max_gpu_temperature: int = 75
    processing_timeout_ms: int = 2000
    enable_gpu_acceleration: bool = True
    thread_pool_size: int = 8
    model_cache_size_gb: int = 8
    enable_performance_monitoring: bool = True
    garbage_collection_interval: int = 300  # seconds


@dataclass
class LoggingConfig:
    """Configuration for logging system."""
    log_level: str = "INFO"  # DEBUG, INFO, WARNING, ERROR, CRITICAL
    log_dir: Optional[str] = None  # Default: ~/.cache/interpretation_logs
    enable_file_logging: bool = True
    enable_console_logging: bool = True
    enable_performance_logging: bool = True
    max_log_file_size_mb: int = 10
    max_log_files: int = 5
    log_format: str = "detailed"  # simple, detailed


@dataclass
class ModelConfig:
    """Configuration for model management."""
    model_cache_dir: Optional[str] = None  # Default: ~/.cache/interpretation_models
    auto_download_models: bool = True
    verify_model_integrity: bool = True
    enable_model_updates: bool = True
    model_update_check_interval: int = 86400  # seconds (24 hours)
    compression_enabled: bool = True
    cleanup_old_models: bool = True


@dataclass
class LanguageConfig:
    """Configuration for language pairs and processing."""
    default_source_language: str = "th"  # Thai
    default_target_language: str = "en"  # English
    supported_pairs: List[tuple] = field(default_factory=lambda: [("th", "en"), ("en", "th")])
    auto_detect_language: bool = False
    language_detection_threshold: float = 0.8


@dataclass
class MonitoringConfig:
    """Configuration for monitoring and metrics collection."""
    enabled: bool = True
    log_dir: Optional[str] = None  # Default: ~/.cache/interpretation_logs
    collection_interval_seconds: float = 5.0
    max_metrics_in_memory: int = 10000
    enable_performance_monitoring: bool = True
    enable_system_monitoring: bool = True
    enable_health_monitoring: bool = True
    auto_export_interval_hours: int = 1
    max_log_files: int = 10
    
    def __post_init__(self):
        """Validate monitoring configuration values."""
        errors = []
        
        if self.collection_interval_seconds <= 0:
            errors.append("Collection interval must be positive")
        
        if self.max_metrics_in_memory <= 0:
            errors.append("Max metrics in memory must be positive")
        
        if self.auto_export_interval_hours <= 0:
            errors.append("Auto export interval must be positive")
        
        if self.max_log_files <= 0:
            errors.append("Max log files must be positive")
        
        # Validate log directory path if provided
        if self.log_dir is not None:
            try:
                log_path = Path(self.log_dir)
                # Basic path validation - check if it's a valid path format
                if not log_path.is_absolute():
                    log_path = Path.cwd() / log_path
                # Only validate path format, don't try to create directories
                str(log_path.resolve())
            except (OSError, ValueError) as e:
                errors.append(f"Invalid log directory path format: {e}")
        
        if errors:
            raise ValueError(f"MonitoringConfig validation failed: {'; '.join(errors)}")


@dataclass
class ApplicationConfig:
    """Main application configuration containing all sub-configurations."""
    asr: ASRConfig = field(default_factory=ASRConfig)
    mt: MTConfig = field(default_factory=MTConfig)
    audio: AudioConfig = field(default_factory=AudioConfig)
    gui: GuiConfig = field(default_factory=GuiConfig)
    system: SystemConfig = field(default_factory=SystemConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    model: ModelConfig = field(default_factory=ModelConfig)
    language: LanguageConfig = field(default_factory=LanguageConfig)
    monitoring: MonitoringConfig = field(default_factory=MonitoringConfig)
    
    # Application metadata
    version: str = "0.1.0"
    config_version: str = "1.0"
    last_updated: Optional[str] = None
    
    # Runtime options
    headless_mode: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary."""
        def _convert_dataclass(obj):
            if hasattr(obj, '__dataclass_fields__'):
                return {k: _convert_dataclass(v) for k, v in obj.__dict__.items()}
            elif isinstance(obj, list):
                return [_convert_dataclass(item) for item in obj]
            elif isinstance(obj, tuple):
                # Convert tuples to lists for better YAML/JSON compatibility
                return [_convert_dataclass(item) for item in obj]
            else:
                return obj
        
        return _convert_dataclass(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ApplicationConfig':
        """Create configuration from dictionary."""
        def _create_dataclass(cls_type, data_dict):
            if not hasattr(cls_type, '__dataclass_fields__'):
                return data_dict
            
            kwargs = {}
            for field_name, field_info in cls_type.__dataclass_fields__.items():
                if field_name in data_dict:
                    field_type = field_info.type
                    field_value = data_dict[field_name]
                    
                    # Handle nested dataclasses
                    if hasattr(field_type, '__dataclass_fields__'):
                        kwargs[field_name] = _create_dataclass(field_type, field_value)
                    # Convert lists back to tuples for supported_pairs field
                    elif field_name == 'supported_pairs' and isinstance(field_value, list):
                        kwargs[field_name] = [tuple(item) if isinstance(item, list) else item for item in field_value]
                    else:
                        kwargs[field_name] = field_value
            
            return cls_type(**kwargs)
        
        return _create_dataclass(cls, data)
    
    def save_to_file(self, file_path: Path) -> None:
        """Save configuration to JSON or YAML file based on extension."""
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        if file_path.suffix.lower() in ['.yaml', '.yml']:
            with open(file_path, 'w', encoding='utf-8') as f:
                yaml.dump(self.to_dict(), f, default_flow_style=False, 
                         allow_unicode=True, indent=2)
        else:
            # Default to JSON
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)
    
    @classmethod
    def load_from_file(cls, file_path: Path) -> 'ApplicationConfig':
        """Load configuration from JSON or YAML file based on extension."""
        if not file_path.exists():
            return cls()  # Return default configuration
        
        with open(file_path, 'r', encoding='utf-8') as f:
            if file_path.suffix.lower() in ['.yaml', '.yml']:
                data = yaml.safe_load(f)
            else:
                # Default to JSON
                data = json.load(f)
        
        # Apply configuration migration if needed
        data = cls._migrate_config(data)
        
        return cls.from_dict(data)
    
    @classmethod
    def _migrate_config(cls, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Migrate configuration data to current schema version.
        
        Args:
            data: Raw configuration data
            
        Returns:
            Migrated configuration data
        """
        if not isinstance(data, dict):
            return data
        
        # Migration for GUI config changes
        if 'gui' in data and isinstance(data['gui'], dict):
            gui_data = data['gui']
            
            # First, migrate old field names if they exist
            field_migrations = {
                'enable_logging': 'enable_platform_logging',
                'log_level': 'platform_log_level'
            }
            
            for old_field, new_field in field_migrations.items():
                if old_field in gui_data:
                    # Migrate the value to the new field name
                    gui_data[new_field] = gui_data.pop(old_field)
            
            # Then, add any missing platform compatibility fields with defaults
            platform_defaults = {
                'enable_fallback': True,
                'preferred_platform': None,
                'headless_mode': False,
                'diagnostic_mode': False,
                'platform_detection_timeout': 5.0,
                'initialization_retries': 3,
                'force_plugin': None,
                'enable_platform_logging': True,
                'platform_log_level': 'INFO'
            }
            
            for key, default_value in platform_defaults.items():
                if key not in gui_data:
                    gui_data[key] = default_value
        
        # Set config version if not present
        if 'config_version' not in data:
            data['config_version'] = '1.1'  # Updated version for GUI platform compatibility
        
        return data
    
    def validate(self) -> List[str]:
        """
        Validate configuration values.
        
        Returns:
            List of validation error messages
        """
        errors = []
        
        # Validate ASR configuration
        if self.asr.confidence_threshold < 0 or self.asr.confidence_threshold > 1:
            errors.append("ASR confidence threshold must be between 0 and 1")
        
        if self.asr.timeout_ms <= 0:
            errors.append("ASR timeout must be positive")
        
        # Validate MT configuration
        if self.mt.confidence_threshold < 0 or self.mt.confidence_threshold > 1:
            errors.append("MT confidence threshold must be between 0 and 1")
        
        if self.mt.timeout_ms <= 0:
            errors.append("MT timeout must be positive")
        
        # Validate audio configuration
        if self.audio.sample_rate <= 0:
            errors.append("Audio sample rate must be positive")
        
        if self.audio.channels not in [1, 2]:
            errors.append("Audio channels must be 1 (mono) or 2 (stereo)")
        
        # Validate system configuration
        if self.system.max_memory_usage_gb <= 0:
            errors.append("Max memory usage must be positive")
        
        if self.system.max_gpu_temperature <= 0 or self.system.max_gpu_temperature > 100:
            errors.append("Max GPU temperature must be between 1 and 100")
        
        # Validate language configuration
        supported_langs = ["th", "en"]  # Extend as needed
        if self.language.default_source_language not in supported_langs:
            errors.append(f"Default source language must be one of {supported_langs}")
        
        if self.language.default_target_language not in supported_langs:
            errors.append(f"Default target language must be one of {supported_langs}")
        
        # Validate GUI configuration
        try:
            # Trigger GUI config validation by accessing __post_init__
            GuiConfig(
                theme=self.gui.theme,
                font_size=self.gui.font_size,
                window_width=self.gui.window_width,
                window_height=self.gui.window_height,
                always_on_top=self.gui.always_on_top,
                minimize_to_tray=self.gui.minimize_to_tray,
                show_confidence_scores=self.gui.show_confidence_scores,
                show_processing_time=self.gui.show_processing_time,
                auto_scroll_history=self.gui.auto_scroll_history,
                max_history_items=self.gui.max_history_items,
                enable_fallback=self.gui.enable_fallback,
                preferred_platform=self.gui.preferred_platform,
                headless_mode=self.gui.headless_mode,
                diagnostic_mode=self.gui.diagnostic_mode,
                platform_detection_timeout=self.gui.platform_detection_timeout,
                initialization_retries=self.gui.initialization_retries,
                force_plugin=self.gui.force_plugin,
                enable_platform_logging=self.gui.enable_platform_logging,
                platform_log_level=self.gui.platform_log_level
            )
        except ValueError as e:
            error_msg = str(e)
            if "GuiConfig validation failed:" in error_msg:
                gui_errors = error_msg.replace("GuiConfig validation failed: ", "")
                for error in gui_errors.split("; "):
                    errors.append(f"GUI configuration error: {error}")
            else:
                errors.append(f"GUI configuration error: {error_msg}")
        
        # Validate monitoring configuration
        try:
            # Create a new MonitoringConfig with current values to trigger validation
            MonitoringConfig(
                enabled=self.monitoring.enabled,
                log_dir=self.monitoring.log_dir,
                collection_interval_seconds=self.monitoring.collection_interval_seconds,
                max_metrics_in_memory=self.monitoring.max_metrics_in_memory,
                enable_performance_monitoring=self.monitoring.enable_performance_monitoring,
                enable_system_monitoring=self.monitoring.enable_system_monitoring,
                enable_health_monitoring=self.monitoring.enable_health_monitoring,
                auto_export_interval_hours=self.monitoring.auto_export_interval_hours,
                max_log_files=self.monitoring.max_log_files
            )
        except ValueError as e:
            # Extract specific monitoring validation errors
            error_msg = str(e)
            if "MonitoringConfig validation failed:" in error_msg:
                # Remove the prefix and add individual errors
                monitoring_errors = error_msg.replace("MonitoringConfig validation failed: ", "")
                for error in monitoring_errors.split("; "):
                    errors.append(f"Monitoring configuration error: {error}")
            else:
                errors.append(f"Monitoring configuration error: {error_msg}")
        
        # Additional monitoring-specific validation
        if hasattr(self, 'monitoring') and self.monitoring:
            # Validate monitoring is enabled but required fields are missing
            if self.monitoring.enabled:
                if (self.monitoring.enable_performance_monitoring or 
                    self.monitoring.enable_system_monitoring or 
                    self.monitoring.enable_health_monitoring):
                    # At least one monitoring type should be enabled if monitoring is enabled
                    pass
                else:
                    errors.append("Monitoring configuration error: Monitoring is enabled but no monitoring types are active")
            
            # Validate reasonable collection intervals
            if self.monitoring.collection_interval_seconds > 3600:  # 1 hour
                errors.append("Monitoring configuration error: Collection interval should not exceed 1 hour")
            
            if self.monitoring.collection_interval_seconds < 0.1:  # 100ms
                errors.append("Monitoring configuration error: Collection interval should not be less than 100ms")
            
            # Validate memory limits are reasonable
            if self.monitoring.max_metrics_in_memory > 1000000:  # 1 million
                errors.append("Monitoring configuration error: Max metrics in memory should not exceed 1,000,000")
            
            # Validate export interval is reasonable
            if self.monitoring.auto_export_interval_hours > 168:  # 1 week
                errors.append("Monitoring configuration error: Auto export interval should not exceed 1 week")
            
            # Validate log file limits
            if self.monitoring.max_log_files > 1000:
                errors.append("Monitoring configuration error: Max log files should not exceed 1,000")
        
        return errors
    
    def get_model_paths(self) -> Dict[str, Path]:
        """Get model storage paths."""
        base_dir = Path(self.model.model_cache_dir) if self.model.model_cache_dir else \
                   Path.home() / ".cache" / "interpretation_models"
        
        return {
            "asr": base_dir / "asr",
            "mt": base_dir / "mt",
            "config": base_dir / "config"
        }
    
    def get_log_dir(self) -> Path:
        """Get logging directory path."""
        if self.logging.log_dir:
            return Path(self.logging.log_dir)
        return Path.home() / ".cache" / "interpretation_logs"