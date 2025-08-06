"""Base interfaces for MT backend implementations."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Tuple, Optional
from datetime import datetime


@dataclass
class TranslationResult:
    """Standardized result container for MT processing."""
    source_text: str
    target_text: str
    source_lang: str
    target_lang: str
    confidence: float
    processing_time_ms: int
    model_used: str
    alternatives: List[str] = field(default_factory=list)


@dataclass
class ModelInfo:
    """Information about a loaded translation model."""
    name: str
    version: str
    size_mb: float
    supported_languages: List[Tuple[str, str]]  # Language pairs for MT
    device: str


class IMTBackend(ABC):
    """Interface for MT backend implementations."""
    
    @abstractmethod
    def load_model(self, source_lang: str, target_lang: str, device: str) -> bool:
        """
        Load MT model for specified language pair.
        
        Args:
            source_lang: Source language code (e.g., 'th', 'en')
            target_lang: Target language code (e.g., 'en', 'th')
            device: Target device ('cuda', 'cpu', 'auto')
            
        Returns:
            True if model loaded successfully, False otherwise
        """
        pass
    
    @abstractmethod
    def translate(self, text: str) -> TranslationResult:
        """
        Translate text from source to target language.
        
        Args:
            text: Text to translate
            
        Returns:
            TranslationResult with translation and metadata
        """
        pass
    
    @abstractmethod
    def get_supported_pairs(self) -> List[Tuple[str, str]]:
        """
        Get list of supported language pairs.
        
        Returns:
            List of (source_lang, target_lang) tuples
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