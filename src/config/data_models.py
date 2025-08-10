"""Configuration data models for the interpretation system."""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class ASRConfig:
    """Configuration for Automatic Speech Recognition."""
    primary_model: str = "pythaiASR"
    fallback_models: List[str] = field(default_factory=lambda: ["thonburian_whisper", "faster_whisper"])
    device_preference: str = "cuda"  # cuda, cpu, auto
    confidence_threshold: float = 0.7
    max_processing_time_ms: int = 1500
    
    def __post_init__(self):
        """Validate ASR configuration."""
        if not self.primary_model:
            raise ValueError("Primary model cannot be empty")
        if not (0.0 <= self.confidence_threshold <= 1.0):
            raise ValueError("Confidence threshold must be between 0.0 and 1.0")
        if self.max_processing_time_ms <= 0:
            raise ValueError("Max processing time must be positive")
        if self.device_preference not in ["cuda", "cpu", "auto"]:
            raise ValueError("Device preference must be 'cuda', 'cpu', or 'auto'")


@dataclass
class MTConfig:
    """Configuration for Machine Translation."""
    primary_model: str = "marianmt_opus"
    fallback_models: List[str] = field(default_factory=lambda: ["m2m_100", "nllb_200"])
    device_preference: str = "cuda"  # cuda, cpu, auto
    confidence_threshold: float = 0.8
    max_processing_time_ms: int = 500
    
    def __post_init__(self):
        """Validate MT configuration."""
        if not self.primary_model:
            raise ValueError("Primary model cannot be empty")
        if not (0.0 <= self.confidence_threshold <= 1.0):
            raise ValueError("Confidence threshold must be between 0.0 and 1.0")
        if self.max_processing_time_ms <= 0:
            raise ValueError("Max processing time must be positive")
        if self.device_preference not in ["cuda", "cpu", "auto"]:
            raise ValueError("Device preference must be 'cuda', 'cpu', or 'auto'")


@dataclass
class AudioConfig:
    """Configuration for audio processing."""
    sample_rate: int = 16000
    buffer_size: int = 4096
    channels: int = 1
    device_id: Optional[str] = None
    noise_reduction: bool = True
    auto_gain_control: bool = True
    
    def __post_init__(self):
        """Validate audio configuration."""
        if self.sample_rate <= 0:
            raise ValueError("Sample rate must be positive")
        if self.buffer_size <= 0:
            raise ValueError("Buffer size must be positive")
        if self.channels <= 0:
            raise ValueError("Channels must be positive")


@dataclass
class SystemConfig:
    """Configuration for system-wide settings."""
    max_memory_usage_gb: int = 12
    max_gpu_temperature: int = 75
    processing_timeout_ms: int = 2000
    enable_logging: bool = True
    log_level: str = "INFO"
    model_cache_size: int = 3
    
    def __post_init__(self):
        """Validate system configuration."""
        if self.max_memory_usage_gb <= 0:
            raise ValueError("Max memory usage must be positive")
        if self.max_gpu_temperature <= 0:
            raise ValueError("Max GPU temperature must be positive")
        if self.processing_timeout_ms <= 0:
            raise ValueError("Processing timeout must be positive")
        if self.log_level not in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]:
            raise ValueError("Log level must be a valid logging level")
        if self.model_cache_size <= 0:
            raise ValueError("Model cache size must be positive")


@dataclass
class UIConfig:
    """Configuration for user interface."""
    theme: str = "light"  # light, dark, auto
    font_size: int = 12
    show_confidence: bool = True
    show_processing_time: bool = True
    auto_scroll_history: bool = True
    max_history_items: int = 100
    
    def __post_init__(self):
        """Validate UI configuration."""
        if self.theme not in ["light", "dark", "auto"]:
            raise ValueError("Theme must be 'light', 'dark', or 'auto'")
        if self.font_size <= 0:
            raise ValueError("Font size must be positive")
        if self.max_history_items <= 0:
            raise ValueError("Max history items must be positive")