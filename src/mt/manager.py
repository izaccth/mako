"""MT Manager for orchestrating multiple translation backends with intelligent model selection."""

import time
import logging
from typing import Dict, List, Optional, Tuple, Any, Type
from datetime import datetime
from enum import Enum

from src.mt.interfaces import IMTBackend
from src.mt.marianmt_backend import MarianMTBackend
from src.mt.m2m_backend import M2MBackend
from src.mt.nllb_backend import NLLBBackend
from src.audio.data_models import ASRResult, TranslationResult
from src.models.data_models import ModelMetadata


logger = logging.getLogger(__name__)


class MTBackendType(Enum):
    """Enumeration of available MT backend types."""
    MARIANMT = "marianmt"
    M2M100 = "m2m100"
    NLLB200 = "nllb200"


class MTManager:
    """
    MT Manager that orchestrates multiple translation backends with intelligent model selection,
    confidence-based switching, and performance monitoring.
    """
    
    # Backend priority order (primary -> fallback)
    DEFAULT_BACKEND_PRIORITY = [
        MTBackendType.MARIANMT,  # Primary: Fast and accurate for Thai-English
        MTBackendType.M2M100,    # Fallback: Good multilingual support
        MTBackendType.NLLB200,   # Backup: Comprehensive language coverage
    ]
    
    # Backend class mappings
    BACKEND_CLASSES: Dict[MTBackendType, Type[IMTBackend]] = {
        MTBackendType.MARIANMT: MarianMTBackend,
        MTBackendType.M2M100: M2MBackend,
        MTBackendType.NLLB200: NLLBBackend,
    }
    
    def __init__(self, 
                 backend_priority: Optional[List[MTBackendType]] = None,
                 confidence_threshold: float = 0.7,
                 max_processing_time_ms: int = 2000,
                 enable_fallback: bool = True):
        """
        Initialize MT Manager.
        
        Args:
            backend_priority: List of backends in priority order
            confidence_threshold: Minimum confidence for accepting results
            max_processing_time_ms: Maximum processing time before fallback
            enable_fallback: Whether to enable automatic fallback
        """
        self._backend_priority = backend_priority or self.DEFAULT_BACKEND_PRIORITY
        self._confidence_threshold = confidence_threshold
        self._max_processing_time_ms = max_processing_time_ms
        self._enable_fallback = enable_fallback
        
        # Backend instances
        self._backends: Dict[MTBackendType, IMTBackend] = {}
        self._active_backend: Optional[MTBackendType] = None
        self._current_language_pair: Optional[Tuple[str, str]] = None
        
        # Performance tracking
        self._translation_count = 0
        self._total_processing_time = 0.0
        self._backend_performance: Dict[MTBackendType, Dict[str, Any]] = {}
        self._fallback_count = 0
        self._error_count = 0
        self._last_error: Optional[str] = None
        
        # Initialize performance tracking for each backend
        for backend_type in self._backend_priority:
            self._backend_performance[backend_type] = {
                "success_count": 0,
                "error_count": 0,
                "total_time": 0.0,
                "avg_confidence": 0.0,
                "last_used": None
            }
        
        logger.info(f"MT Manager initialized with backend priority: {[b.value for b in self._backend_priority]}")
    
    def load_models(self, source_lang: str, target_lang: str, device: str = "auto") -> bool:
        """
        Load models for the specified language pair across all backends.
        
        Args:
            source_lang: Source language code
            target_lang: Target language code
            device: Target device ('cuda', 'cpu', 'auto')
            
        Returns:
            True if at least one backend loaded successfully
        """
        try:
            self._current_language_pair = (source_lang, target_lang)
            loaded_backends = []
            
            for backend_type in self._backend_priority:
                try:
                    # Create backend instance if not exists
                    if backend_type not in self._backends:
                        backend_class = self.BACKEND_CLASSES[backend_type]
                        self._backends[backend_type] = backend_class()
                    
                    backend = self._backends[backend_type]
                    
                    # Load model for this backend
                    success = backend.load_model(
                        model_name=backend_type.value,
                        source_lang=source_lang,
                        target_lang=target_lang,
                        device=device
                    )
                    
                    if success:
                        loaded_backends.append(backend_type)
                        logger.info(f"Successfully loaded {backend_type.value} for {source_lang}->{target_lang}")
                    else:
                        logger.warning(f"Failed to load {backend_type.value} for {source_lang}->{target_lang}")
                        
                except Exception as e:
                    logger.error(f"Error loading {backend_type.value}: {str(e)}")
                    continue
            
            if loaded_backends:
                # Set the first successfully loaded backend as active
                self._active_backend = loaded_backends[0]
                logger.info(f"Active backend set to: {self._active_backend.value}")
                return True
            else:
                logger.error("No backends loaded successfully")
                return False
                
        except Exception as e:
            error_msg = f"Failed to load models: {str(e)}"
            logger.error(error_msg)
            self._last_error = error_msg
            self._error_count += 1
            return False
    
    def translate(self, text: str) -> TranslationResult:
        """
        Translate text using the best available backend with intelligent fallback.
        
        Args:
            text: Text to translate
            
        Returns:
            TranslationResult with translation and metadata
        """
        if not self._active_backend or not self._current_language_pair:
            raise RuntimeError("No models loaded. Call load_models() first.")
        
        start_time = time.time()
        
        # Try backends in priority order
        for backend_type in self._backend_priority:
            if backend_type not in self._backends:
                continue
                
            backend = self._backends[backend_type]
            if not backend.is_model_loaded():
                continue
            
            try:
                logger.debug(f"Attempting translation with {backend_type.value}")
                
                # Perform translation
                result = backend.translate(text)
                
                # Check if result meets quality criteria
                if self._is_result_acceptable(result, backend_type):
                    # Update performance tracking
                    self._update_performance_stats(backend_type, result, time.time() - start_time)
                    
                    # Update active backend if this one performed better
                    if backend_type != self._active_backend:
                        self._active_backend = backend_type
                        logger.info(f"Switched active backend to: {backend_type.value}")
                    
                    self._translation_count += 1
                    self._total_processing_time += result.processing_time_ms
                    
                    return result
                else:
                    logger.warning(f"{backend_type.value} result below threshold: confidence={result.confidence:.3f}, time={result.processing_time_ms}ms")
                    
                    if not self._enable_fallback:
                        # Return result even if below threshold when fallback is disabled
                        self._update_performance_stats(backend_type, result, time.time() - start_time)
                        return result
                    
                    # Continue to next backend for fallback
                    continue
                    
            except Exception as e:
                logger.error(f"Translation failed with {backend_type.value}: {str(e)}")
                self._backend_performance[backend_type]["error_count"] += 1
                
                if not self._enable_fallback:
                    # Re-raise exception if fallback is disabled
                    raise
                
                # Continue to next backend
                continue
        
        # If we reach here, all backends failed or produced unacceptable results
        self._fallback_count += 1
        self._error_count += 1
        error_msg = "All MT backends failed or produced unacceptable results"
        self._last_error = error_msg
        
        # Return error result
        source_lang, target_lang = self._current_language_pair
        return TranslationResult(
            source_text=text,
            target_text="[ERROR]",
            source_lang=source_lang,
            target_lang=target_lang,
            confidence=0.0,
            processing_time_ms=int((time.time() - start_time) * 1000),
            model_used="mt_manager_fallback",
            alternatives=[]
        )
    
    def translate_from_asr(self, asr_result: ASRResult) -> TranslationResult:
        """
        Translate text from ASR result.
        
        Args:
            asr_result: ASRResult containing text to translate
            
        Returns:
            TranslationResult with translation and metadata
        """
        return self.translate(asr_result.text)
    
    def translate_batch(self, texts: List[str]) -> List[TranslationResult]:
        """
        Translate multiple texts in batch with intelligent optimization.
        
        Args:
            texts: List of texts to translate
            
        Returns:
            List of TranslationResult objects
        """
        if not self._active_backend or not self._current_language_pair:
            raise RuntimeError("No models loaded. Call load_models() first.")
        
        if not texts:
            return []
        
        start_time = time.time()
        
        # Try backends in priority order for batch processing
        for backend_type in self._backend_priority:
            if backend_type not in self._backends:
                continue
                
            backend = self._backends[backend_type]
            if not backend.is_model_loaded():
                continue
            
            try:
                logger.debug(f"Attempting batch translation with {backend_type.value}")
                
                # Perform batch translation
                results = backend.translate_batch(texts)
                
                # Check if batch results meet quality criteria
                acceptable_results = self._evaluate_batch_results(results, backend_type)
                
                if acceptable_results:
                    # Update performance tracking for batch processing
                    total_time = time.time() - start_time
                    avg_time_per_text = total_time / len(texts) if texts else 0
                    
                    for result in results:
                        self._update_performance_stats(backend_type, result, avg_time_per_text)
                    
                    # Update active backend if this one performed better
                    if backend_type != self._active_backend:
                        self._active_backend = backend_type
                        logger.info(f"Switched active backend to: {backend_type.value} for batch processing")
                    
                    self._translation_count += len(texts)
                    self._total_processing_time += sum(r.processing_time_ms for r in results)
                    
                    return results
                else:
                    logger.warning(f"{backend_type.value} batch results below threshold")
                    
                    if not self._enable_fallback:
                        # Return results even if below threshold when fallback is disabled
                        return results
                    
                    # Continue to next backend for fallback
                    continue
                    
            except Exception as e:
                logger.error(f"Batch translation failed with {backend_type.value}: {str(e)}")
                self._backend_performance[backend_type]["error_count"] += 1
                
                if not self._enable_fallback:
                    # Re-raise exception if fallback is disabled
                    raise
                
                # Continue to next backend
                continue
        
        # If we reach here, all backends failed or produced unacceptable results
        self._fallback_count += 1
        self._error_count += 1
        error_msg = "All MT backends failed for batch processing"
        self._last_error = error_msg
        
        # Return error results for all texts
        source_lang, target_lang = self._current_language_pair
        return [TranslationResult(
            source_text=text,
            target_text="[ERROR]",
            source_lang=source_lang,
            target_lang=target_lang,
            confidence=0.0,
            processing_time_ms=int((time.time() - start_time) * 1000) // len(texts) if texts else 0,
            model_used="mt_manager_batch_fallback",
            alternatives=[]
        ) for text in texts]
    
    def _evaluate_batch_results(self, results: List[TranslationResult], backend_type: MTBackendType) -> bool:
        """
        Evaluate if batch results meet quality criteria.
        
        Args:
            results: List of translation results
            backend_type: Backend that produced the results
            
        Returns:
            True if results are acceptable
        """
        if not results:
            return False
        
        # Calculate batch quality metrics
        acceptable_count = 0
        total_confidence = 0.0
        total_processing_time = 0
        
        for result in results:
            # Check individual result quality
            if self._is_result_acceptable(result, backend_type):
                acceptable_count += 1
            
            total_confidence += result.confidence
            total_processing_time += result.processing_time_ms
        
        # Batch acceptance criteria
        acceptance_rate = acceptable_count / len(results)
        avg_confidence = total_confidence / len(results)
        avg_processing_time = total_processing_time / len(results)
        
        # More lenient criteria for batch processing
        min_acceptance_rate = 0.6  # At least 60% of results should be acceptable
        min_avg_confidence = self._confidence_threshold * 0.8  # 80% of normal threshold
        max_avg_processing_time = self._max_processing_time_ms * 1.2  # 20% more time allowed
        
        batch_acceptable = (
            acceptance_rate >= min_acceptance_rate and
            avg_confidence >= min_avg_confidence and
            avg_processing_time <= max_avg_processing_time
        )
        
        if batch_acceptable:
            logger.info(f"Batch results acceptable: {acceptable_count}/{len(results)} good, "
                       f"avg_confidence={avg_confidence:.3f}, avg_time={avg_processing_time:.0f}ms")
        else:
            logger.warning(f"Batch results below threshold: {acceptable_count}/{len(results)} good, "
                          f"avg_confidence={avg_confidence:.3f}, avg_time={avg_processing_time:.0f}ms")
        
        return batch_acceptable
    
    def get_supported_pairs(self) -> List[Tuple[str, str]]:
        """
        Get list of supported language pairs from all backends.
        
        Returns:
            List of (source_lang, target_lang) tuples
        """
        all_pairs = set()
        
        for backend_type in self._backend_priority:
            if backend_type in self._backends:
                backend = self._backends[backend_type]
                pairs = backend.get_supported_pairs()
                all_pairs.update(pairs)
        
        return list(all_pairs)
    
    def get_active_backend_metadata(self) -> Optional[ModelMetadata]:
        """
        Get metadata about the currently active backend.
        
        Returns:
            ModelMetadata with model details, None if no active backend
        """
        if not self._active_backend or self._active_backend not in self._backends:
            return None
        
        backend = self._backends[self._active_backend]
        return backend.get_model_metadata()
    
    def get_backend_health_status(self) -> Dict[str, Any]:
        """
        Get health status of all backends.
        
        Returns:
            Dictionary with health information for each backend
        """
        status = {}
        
        for backend_type in self._backend_priority:
            if backend_type in self._backends:
                backend = self._backends[backend_type]
                status[backend_type.value] = backend.get_health_status()
            else:
                status[backend_type.value] = {
                    "is_healthy": False,
                    "model_loaded": False,
                    "error": "Backend not initialized"
                }
        
        return status
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """
        Get performance statistics for the MT manager.
        
        Returns:
            Dictionary with performance metrics
        """
        avg_processing_time = (
            self._total_processing_time / self._translation_count 
            if self._translation_count > 0 else 0.0
        )
        
        return {
            "active_backend": self._active_backend.value if self._active_backend else None,
            "current_language_pair": self._current_language_pair,
            "translation_count": self._translation_count,
            "fallback_count": self._fallback_count,
            "error_count": self._error_count,
            "last_error": self._last_error,
            "average_processing_time_ms": avg_processing_time,
            "backend_performance": {
                backend_type.value: stats 
                for backend_type, stats in self._backend_performance.items()
            },
            "confidence_threshold": self._confidence_threshold,
            "max_processing_time_ms": self._max_processing_time_ms,
            "fallback_enabled": self._enable_fallback
        }
    
    def switch_backend(self, backend_type: MTBackendType) -> bool:
        """
        Manually switch to a specific backend.
        
        Args:
            backend_type: Backend type to switch to
            
        Returns:
            True if switch was successful
        """
        if backend_type not in self._backends:
            logger.error(f"Backend {backend_type.value} not available")
            return False
        
        backend = self._backends[backend_type]
        if not backend.is_model_loaded():
            logger.error(f"Backend {backend_type.value} model not loaded")
            return False
        
        self._active_backend = backend_type
        logger.info(f"Manually switched to backend: {backend_type.value}")
        return True
    
    def unload_models(self) -> None:
        """Unload all models to free resources."""
        for backend_type, backend in self._backends.items():
            try:
                backend.unload_model()
                logger.info(f"Unloaded {backend_type.value} model")
            except Exception as e:
                logger.error(f"Error unloading {backend_type.value}: {str(e)}")
        
        self._backends.clear()
        self._active_backend = None
        self._current_language_pair = None
        logger.info("All MT models unloaded")
    
    def _is_result_acceptable(self, result: TranslationResult, backend_type: MTBackendType) -> bool:
        """
        Check if translation result meets quality criteria.
        
        Args:
            result: Translation result to evaluate
            backend_type: Backend that produced the result
            
        Returns:
            True if result is acceptable
        """
        # Check confidence threshold
        if result.confidence < self._confidence_threshold:
            return False
        
        # Check processing time threshold
        if result.processing_time_ms > self._max_processing_time_ms:
            return False
        
        # Check for error indicators
        if result.target_text in ["[ERROR]", "[EMPTY]", ""]:
            return False
        
        return True
    
    def _update_performance_stats(self, backend_type: MTBackendType, result: TranslationResult, total_time: float) -> None:
        """
        Update performance statistics for a backend.
        
        Args:
            backend_type: Backend type
            result: Translation result
            total_time: Total processing time in seconds
        """
        stats = self._backend_performance[backend_type]
        
        stats["success_count"] += 1
        stats["total_time"] += total_time
        stats["last_used"] = datetime.now().isoformat()
        
        # Update average confidence (running average)
        current_avg = stats["avg_confidence"]
        count = stats["success_count"]
        stats["avg_confidence"] = ((current_avg * (count - 1)) + result.confidence) / count
    
    def set_confidence_threshold(self, threshold: float) -> None:
        """
        Set the confidence threshold for accepting results.
        
        Args:
            threshold: New confidence threshold (0.0 to 1.0)
        """
        if not 0.0 <= threshold <= 1.0:
            raise ValueError("Confidence threshold must be between 0.0 and 1.0")
        
        self._confidence_threshold = threshold
        logger.info(f"Confidence threshold set to: {threshold}")
    
    def set_max_processing_time(self, max_time_ms: int) -> None:
        """
        Set the maximum processing time threshold.
        
        Args:
            max_time_ms: Maximum processing time in milliseconds
        """
        if max_time_ms <= 0:
            raise ValueError("Max processing time must be positive")
        
        self._max_processing_time_ms = max_time_ms
        logger.info(f"Max processing time set to: {max_time_ms}ms")
    
    def enable_fallback(self, enable: bool) -> None:
        """
        Enable or disable automatic fallback between backends.
        
        Args:
            enable: Whether to enable fallback
        """
        self._enable_fallback = enable
        logger.info(f"Fallback {'enabled' if enable else 'disabled'}")
    
    def get_backend_recommendations(self) -> List[Tuple[MTBackendType, float]]:
        """
        Get backend recommendations based on performance history.
        
        Returns:
            List of (backend_type, score) tuples sorted by recommendation score
        """
        recommendations = []
        
        for backend_type, stats in self._backend_performance.items():
            if stats["success_count"] == 0:
                score = 0.0
            else:
                # Calculate score based on success rate, confidence, and speed
                success_rate = stats["success_count"] / (stats["success_count"] + stats["error_count"])
                avg_confidence = stats["avg_confidence"]
                avg_time = stats["total_time"] / stats["success_count"] if stats["success_count"] > 0 else float('inf')
                
                # Normalize time score (lower is better)
                time_score = max(0, 1.0 - (avg_time / 5.0))  # 5 seconds as max reference
                
                # Weighted score
                score = (success_rate * 0.4) + (avg_confidence * 0.4) + (time_score * 0.2)
            
            recommendations.append((backend_type, score))
        
        # Sort by score (highest first)
        recommendations.sort(key=lambda x: x[1], reverse=True)
        return recommendations
    
    def is_model_loaded(self) -> bool:
        """Check if any model is currently loaded."""
        return (self._active_backend is not None and 
                self._active_backend in self._backends and
                self._backends[self._active_backend].is_model_loaded())
    
    async def initialize(self) -> bool:
        """Initialize the MT manager and load default models."""
        try:
            # Try to load models for default language pair (Thai-English)
            return self.load_models("th", "en")
        except Exception as e:
            logger.error(f"Failed to initialize MT manager: {e}")
            return False
    
    async def health_check(self) -> bool:
        """
        Perform health check on MT manager and backends.
        
        Returns:
            True if healthy, False otherwise
        """
        try:
            # Check if we have an active backend
            if not self._active_backend:
                logger.error("No active MT backend available")
                return False
            
            # Check if backend exists
            if self._active_backend not in self._backends:
                logger.error("Active MT backend not found in backends")
                return False
            
            backend = self._backends[self._active_backend]
            
            # Check if model is loaded
            if not backend.is_model_loaded():
                logger.error("MT model not loaded")
                return False
            
            # Check backend health
            health_status = backend.get_health_status()
            if not health_status.get("is_healthy", False):
                logger.warning("MT backend reports unhealthy status")
                return False
            
            # Check performance metrics
            backend_stats = self._backend_performance.get(self._active_backend)
            if backend_stats:
                error_rate = backend_stats["error_count"] / max(1, backend_stats["success_count"] + backend_stats["error_count"])
                if error_rate > 0.2:  # More than 20% error rate is concerning
                    logger.warning(f"MT error rate high: {error_rate:.2%}")
                
                if backend_stats["avg_confidence"] < 0.5:  # Low confidence
                    logger.warning(f"MT confidence low: {backend_stats['avg_confidence']:.2f}")
            
            logger.info("MT manager health check passed")
            return True
            
        except Exception as e:
            logger.error(f"MT health check failed: {e}")
            return False