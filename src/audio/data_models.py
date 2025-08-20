"""Data models for audio processing components."""

import numpy as np
from dataclasses import dataclass, field
from typing import Optional, List
from datetime import datetime


@dataclass
class AudioChunk:
    """Audio data chunk with metadata."""
    data: np.ndarray
    sample_rate: int
    timestamp: float
    duration_ms: int
    is_speech: bool
    audio_level: float
    
    def __post_init__(self):
        """Validate audio chunk data."""
        if self.data is None:
            raise ValueError("Audio data cannot be None")
        if self.sample_rate <= 0:
            raise ValueError("Sample rate must be positive")
        if self.duration_ms < 0:
            raise ValueError("Duration cannot be negative")
        if not (0.0 <= self.audio_level <= 1.0):
            raise ValueError("Audio level must be between 0.0 and 1.0")


@dataclass
class ASRResult:
    """Result from Automatic Speech Recognition processing."""
    text: str
    confidence: float
    language: str
    processing_time_ms: int
    model_used: str
    alternatives: List[str] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.now)
    
    def __post_init__(self):
        """Validate ASR result data."""
        if not self.text:
            raise ValueError("Text cannot be empty")
        if not (0.0 <= self.confidence <= 1.0):
            raise ValueError("Confidence must be between 0.0 and 1.0")
        if self.processing_time_ms < 0:
            raise ValueError("Processing time cannot be negative")
        if not self.model_used:
            raise ValueError("Model used cannot be empty")


@dataclass
class TranslationResult:
    """Result from Machine Translation processing."""
    source_text: str
    target_text: str
    source_lang: str
    target_lang: str
    confidence: float
    processing_time_ms: int
    model_used: str
    alternatives: List[str] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.now)
    
    def __post_init__(self):
        """Validate translation result data."""
        if not self.source_text:
            raise ValueError("Source text cannot be empty")
        if not self.target_text:
            raise ValueError("Target text cannot be empty")
        if not self.source_lang:
            raise ValueError("Source language cannot be empty")
        if not self.target_lang:
            raise ValueError("Target language cannot be empty")
        if not (0.0 <= self.confidence <= 1.0):
            raise ValueError("Confidence must be between 0.0 and 1.0")
        if self.processing_time_ms < 0:
            raise ValueError("Processing time cannot be negative")
        if not self.model_used:
            raise ValueError("Model used cannot be empty")


@dataclass
class SystemMetrics:
    """System performance and resource metrics."""
    cpu_usage: float
    memory_usage: float
    gpu_usage: float
    gpu_temperature: float
    total_processing_time_ms: int
    timestamp: datetime
    active_models: List[str] = field(default_factory=list)
    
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
        if self.total_processing_time_ms < 0:
            raise ValueError("Total processing time cannot be negative")


@dataclass
class ProcessingSession:
    """Session tracking for processing workflow."""
    session_id: str
    start_time: datetime
    language_pair: str
    translations: List[TranslationResult] = field(default_factory=list)
    total_processing_time: int = 0
    average_confidence: float = 0.0
    
    def __post_init__(self):
        """Validate processing session data."""
        if not self.session_id:
            raise ValueError("Session ID cannot be empty")
        if not self.language_pair:
            raise ValueError("Language pair cannot be empty")
        if self.total_processing_time < 0:
            raise ValueError("Total processing time cannot be negative")
        if not (0.0 <= self.average_confidence <= 1.0):
            raise ValueError("Average confidence must be between 0.0 and 1.0")
    
    def add_translation(self, translation: TranslationResult) -> None:
        """Add a translation result to the session."""
        self.translations.append(translation)
        self.total_processing_time += translation.processing_time_ms
        
        # Recalculate average confidence
        if self.translations:
            total_confidence = sum(t.confidence for t in self.translations)
            self.average_confidence = total_confidence / len(self.translations)