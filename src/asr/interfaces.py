"""Base interfaces for ASR backend implementations."""

from abc import ABC, abstractmethod
from typing import List, Optional
import numpy as np
from src.audio.data_models import AudioChunk, ASRResult
from src.models.data_models import ModelMetadata


class IASRBackend(ABC):
    """Interface for ASR backend implementations."""
    
    @abstractmethod
    def load_model(self, model_name: str, device: str = "auto") -> bool:
        """
        Load ASR model by name.
        
        Args:
            model_name: Name of the model to load
            device: Target device ('cuda', 'cpu', 'auto')
            
        Returns:
            True if model loaded successfully, False otherwise
        """
        pass
    
    @abstractmethod
    def transcribe(self, audio_chunk: AudioChunk) -> ASRResult:
        """
        Transcribe audio chunk to text.
        
        Args:
            audio_chunk: AudioChunk containing audio data and metadata
            
        Returns:
            ASRResult with transcription and metadata
        """
        pass
    
    @abstractmethod
    def transcribe_batch(self, audio_chunks: List[AudioChunk]) -> List[ASRResult]:
        """
        Transcribe multiple audio chunks in batch.
        
        Args:
            audio_chunks: List of AudioChunk objects
            
        Returns:
            List of ASRResult objects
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
    def get_model_metadata(self) -> Optional[ModelMetadata]:
        """
        Get metadata about the loaded model.
        
        Returns:
            ModelMetadata with model details, None if no model loaded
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
    
    @abstractmethod
    def get_health_status(self) -> dict:
        """
        Get health status of the ASR backend.
        
        Returns:
            Dictionary with health information
        """
        pass