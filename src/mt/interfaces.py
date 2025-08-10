"""Base interfaces for MT backend implementations."""

from abc import ABC, abstractmethod
from typing import List, Tuple, Optional
from src.audio.data_models import ASRResult, TranslationResult
from src.models.data_models import ModelMetadata


class IMTBackend(ABC):
    """Interface for MT backend implementations."""
    
    @abstractmethod
    def load_model(self, model_name: str, source_lang: str, target_lang: str, device: str = "auto") -> bool:
        """
        Load MT model for specified language pair.
        
        Args:
            model_name: Name of the model to load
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
    def translate_from_asr(self, asr_result: ASRResult) -> TranslationResult:
        """
        Translate text from ASR result.
        
        Args:
            asr_result: ASRResult containing text to translate
            
        Returns:
            TranslationResult with translation and metadata
        """
        pass
    
    @abstractmethod
    def translate_batch(self, texts: List[str]) -> List[TranslationResult]:
        """
        Translate multiple texts in batch.
        
        Args:
            texts: List of texts to translate
            
        Returns:
            List of TranslationResult objects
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
        Get health status of the MT backend.
        
        Returns:
            Dictionary with health information
        """
        pass