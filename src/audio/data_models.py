"""Data models for audio processing components."""

import numpy as np
from dataclasses import dataclass
from typing import Optional
from datetime import datetime


@dataclass
class AudioChunk:
    """Audio data chunk with metadata."""
    data: np.ndarray
    sample_rate: int
    timestamp: float
    duration_ms: int
    is_speech: bool
    
    def __post_init__(self):
        """Validate audio chunk data."""
        if self.data is None or len(self.data) == 0:
            raise ValueError("Audio data cannot be empty")
        if self.sample_rate <= 0:
            raise ValueError("Sample rate must be positive")
        if self.duration_ms <= 0:
            raise ValueError("Duration must be positive")


@dataclass
class SystemMetrics:
    """System performance and resource metrics."""
    cpu_usage: float
    memory_usage: float
    gpu_usage: float
    gpu_temperature: float
    total_processing_time_ms: int
    timestamp: datetime
    
    def __post_init__(self):
        """Validate metrics data."""
        if not (0 <= self.cpu_usage <= 100):
            raise ValueError("CPU usage must be between 0 and 100")
        if not (0 <= self.memory_usage <= 100):
            raise ValueError("Memory usage must be between 0 and 100")
        if not (0 <= self.gpu_usage <= 100):
            raise ValueError("GPU usage must be between 0 and 100")
        if self.gpu_temperature < 0:
            raise ValueError("GPU temperature cannot be negative")