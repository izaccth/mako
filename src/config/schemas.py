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
class GUIConfig:
    """Configuration for GUI application."""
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
class ApplicationConfig:
    """Main application configuration containing all sub-configurations."""
    asr: ASRConfig = field(default_factory=ASRConfig)
    mt: MTConfig = field(default_factory=MTConfig)
    audio: AudioConfig = field(default_factory=AudioConfig)
    gui: GUIConfig = field(default_factory=GUIConfig)
    system: SystemConfig = field(default_factory=SystemConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    model: ModelConfig = field(default_factory=ModelConfig)
    language: LanguageConfig = field(default_factory=LanguageConfig)
    
    # Application metadata
    version: str = "0.1.0"
    config_version: str = "1.0"
    last_updated: Optional[str] = None
    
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
        
        return cls.from_dict(data)
    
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