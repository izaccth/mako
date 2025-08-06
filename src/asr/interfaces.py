"""Base interfaces for ASR backend implementations."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional
import numpy as np


@dataclass
class ASRResult:
    """Standardized result container for ASR processing."""
    text: str
    confidence: float
    language: str
    processing_time_ms: int
    model_used: str
    alternatives: List[str] = field(default_factory=list)


@dataclass
class ModelInfo:
    """Information about a loaded model."""
    name: str
    version: str
    size_mb: float
    supported_languages: List[str]
    device: str


class IASRBackend(ABC):
    """Interface for ASR backend implementations."""
    
    @abstractmethod
    def load_model(self, model_path: str, device: str) -> bool:
        """
        Load ASR model from specified path.
        
        Args:
            model_path: Path to model files
            device: Target device ('cuda', 'cpu', 'auto')
            
        Returns:
            True if model loaded successfully, False otherwise
        """
        pass
    
    @abstractmethod
    def transcribe(self, audio: np.ndarray) -> ASRResult:
        """
        Transcribe audio to text.
        
        Args:
            audio: Audio data as numpy array
            
        Returns:
            ASRResult with transcription and metadata
        """
        pass
    
    @abstractmethod
    def get_supported_languages(self) -> List[str]:
        """
        Get list of supported language codes.
        
        Returns:
            List of ISO language codes
        """
        pass
    
    @abstractmethod
    def get_model_info(self) -> ModelInfo:
        """
        Get information about the loaded model.
        
        Returns:
            ModelInfo with model details
        """
        pass
    
    @abstractmethod
    def is_model_loaded(self) -> bool:
        """
        Check if model is currently loaded.
        
        Returns:
            True if model is loaded and ready
        """
        pass
    
    @abstractmethod
    def unload_model(self) -> None:
        """Unload the current model to free resources."""
        pass