"""ASR Manager for intelligent model selection and fallback."""

import logging
import time
from typing import List, Optional, Dict, Any
from enum import Enum
import numpy as np

from src.asr.interfaces import IASRBackend
from src.audio.data_models import AudioChunk, ASRResult


logger = logging.getLogger(__name__)


class ASRModelType(Enum):
    """Available ASR model types."""
    PYTHAISR = "pythaiASR"
    THONBURIAN_WHISPER = "thonburian_whisper"
    FASTER_WHISPER = "faster_whisper"


class ASRManager:
    """Manager for ASR backends with intelligent model selection and fallback."""
    
    def __init__(self):
        """Initialize ASR manager."""
        self.backends: Dict[ASRModelType, IASRBackend] = {}
        self._backend_classes = {
            ASRModelType.PYTHAISR: "src.asr.pythaiASR_backend.PyThaiASRBackend",
            ASRModelType.THONBURIAN_WHISPER: "src.asr.whisper_backends.ThonburianWhisperBackend",
            ASRModelType.FASTER_WHISPER: "src.asr.whisper_backends.FasterWhisperBackend",
        }
        
        # Initialize backends lazily - they will be created when first accessed
        for model_type in ASRModelType:
            self.backends[model_type] = None
        
        # Default model names for each backend
        self.default_model_names = {
            ASRModelType.PYTHAISR: "airesearch/wav2vec2-large-xlsr-53-th",
            ASRModelType.THONBURIAN_WHISPER: "biodatlab/whisper-th-medium-combined",
            ASRModelType.FASTER_WHISPER: "base",
        }
        
        # Default fallback order
        self.fallback_order = [
            ASRModelType.PYTHAISR,
            ASRModelType.THONBURIAN_WHISPER,
            ASRModelType.FASTER_WHISPER,
        ]
        
        self.current_backend: Optional[IASRBackend] = None
        self.current_model_type: Optional[ASRModelType] = None
        self.confidence_threshold = 0.7
        self.performance_history: Dict[ASRModelType, List[float]] = {
            model_type: [] for model_type in ASRModelType
        }
        self.model_health_history: Dict[ASRModelType, List[Dict[str, Any]]] = {
            model_type: [] for model_type in ASRModelType
        }
    
    def _get_backend(self, model_type: ASRModelType) -> IASRBackend:
        """Get or create backend instance for the given model type."""
        if self.backends[model_type] is None:
            # Lazy import and instantiate backend
            module_path, class_name = self._backend_classes[model_type].rsplit('.', 1)
            
            try:
                import importlib
                module = importlib.import_module(module_path)
                backend_class = getattr(module, class_name)
                self.backends[model_type] = backend_class()
            except ImportError as e:
                logger.error(f"Failed to import backend {model_type.value}: {e}")
                raise RuntimeError(f"Backend {model_type.value} not available: {e}")
        
        return self.backends[model_type]
        
    def load_model(self, model_type: ASRModelType = None, model_name: str = None, device: str = "auto") -> bool:
        """
        Load ASR model with fallback support.
        
        Args:
            model_type: Specific model type to load, None for auto-selection
            model_name: Specific model name to load, None for default
            device: Target device ('cuda', 'cpu', 'auto')
            
        Returns:
            True if any model loaded successfully, False otherwise
        """
        if model_type:
            # Try to load specific model
            try:
                backend = self._get_backend(model_type)
                model_to_load = model_name or self.default_model_names[model_type]
                
                logger.info(f"Loading {model_type.value} model: {model_to_load}")
                if backend.load_model(model_name=model_to_load, device=device):
                    self.current_backend = backend
                    self.current_model_type = model_type
                    self._record_model_health(model_type, backend.get_health_status())
                    logger.info(f"Successfully loaded {model_type.value} model")
                    return True
                else:
                    logger.warning(f"Failed to load {model_type.value} model")
                    return False
            except RuntimeError as e:
                logger.error(f"Backend {model_type.value} not available: {e}")
                return False
        
        # Try fallback order
        for model_type in self.fallback_order:
            try:
                backend = self._get_backend(model_type)
                model_to_load = model_name or self.default_model_names[model_type]
                
                logger.info(f"Attempting to load {model_type.value} model: {model_to_load}")
                
                if backend.load_model(model_name=model_to_load, device=device):
                    self.current_backend = backend
                    self.current_model_type = model_type
                    self._record_model_health(model_type, backend.get_health_status())
                    logger.info(f"Successfully loaded {model_type.value} model")
                    return True
                else:
                    logger.warning(f"Failed to load {model_type.value} model, trying next...")
            except RuntimeError as e:
                logger.warning(f"Backend {model_type.value} not available: {e}, trying next...")
        
        logger.error("Failed to load any ASR model")
        return False
    
    def transcribe(self, audio_chunk: AudioChunk) -> ASRResult:
        """
        Transcribe audio with intelligent model selection and fallback.
        
        Args:
            audio_chunk: AudioChunk containing audio data and metadata
            
        Returns:
            ASRResult with transcription and metadata
        """
        if not self.current_backend:
            raise RuntimeError("No ASR model loaded. Call load_model() first.")
        
        start_time = time.time()
        
        try:
            # Try current backend
            result = self.current_backend.transcribe(audio_chunk)
            
            # Record performance and health
            processing_time = time.time() - start_time
            self._record_performance(self.current_model_type, processing_time)
            
            # Update health record with response time
            health_status = self.current_backend.get_health_status().copy()
            health_status["last_response_time"] = processing_time * 1000  # Convert to ms
            self._record_model_health(self.current_model_type, health_status)
            
            # Check if result quality is acceptable
            if result.confidence >= self.confidence_threshold:
                return result
            
            # If confidence is low, try fallback
            logger.info(f"Low confidence ({result.confidence:.2f}) from {self.current_model_type.value}, trying fallback")
            fallback_result = self._try_fallback(audio_chunk)
            
            # Return better result
            if fallback_result and fallback_result.confidence > result.confidence:
                return fallback_result
            else:
                return result
                
        except Exception as e:
            logger.error(f"Error in transcription with {self.current_model_type.value}: {str(e)}")
            
            # Try fallback on error
            fallback_result = self._try_fallback(audio_chunk)
            if fallback_result:
                return fallback_result
            
            # Return empty result if all fail
            processing_time = int((time.time() - start_time) * 1000)
            return ASRResult(
                text="",
                confidence=0.0,
                language="th",
                processing_time_ms=processing_time,
                model_used="failed",
                alternatives=[]
            )
    
    def transcribe_batch(self, audio_chunks: List[AudioChunk]) -> List[ASRResult]:
        """
        Transcribe multiple audio chunks in batch with intelligent optimization.
        
        Args:
            audio_chunks: List of AudioChunk objects
            
        Returns:
            List of ASRResult objects
        """
        if not self.current_backend:
            raise RuntimeError("No ASR model loaded. Call load_model() first.")
        
        if not audio_chunks:
            return []
        
        start_time = time.time()
        
        try:
            # Use backend's optimized batch processing
            results = self.current_backend.transcribe_batch(audio_chunks)
            
            # Record batch performance
            total_processing_time = time.time() - start_time
            avg_processing_time = total_processing_time / len(audio_chunks) if audio_chunks else 0
            
            # Update performance tracking for batch processing
            for _ in range(len(audio_chunks)):
                self._record_performance(self.current_model_type, avg_processing_time)
            
            # Update health record
            health_status = self.current_backend.get_health_status().copy()
            health_status["last_batch_size"] = len(audio_chunks)
            health_status["last_batch_time"] = total_processing_time * 1000  # Convert to ms
            self._record_model_health(self.current_model_type, health_status)
            
            # Check if batch results meet quality criteria
            low_confidence_count = sum(1 for r in results if r.confidence < self.confidence_threshold)
            
            if low_confidence_count > len(results) * 0.5:  # More than 50% low confidence
                logger.warning(f"Batch processing had {low_confidence_count}/{len(results)} low confidence results")
                
                # Consider fallback for low confidence results if enabled
                if len(audio_chunks) <= 5:  # Only for small batches to avoid performance issues
                    improved_results = self._improve_batch_results(audio_chunks, results)
                    if improved_results:
                        results = improved_results
            
            return results
            
        except Exception as e:
            logger.error(f"Batch transcription failed with {self.current_model_type.value}: {str(e)}")
            
            # Try fallback batch processing
            fallback_results = self._try_batch_fallback(audio_chunks)
            if fallback_results:
                return fallback_results
            
            # Return empty results if all fail
            processing_time = int((time.time() - start_time) * 1000)
            return [ASRResult(
                text="",
                confidence=0.0,
                language="th",
                processing_time_ms=processing_time // len(audio_chunks) if audio_chunks else processing_time,
                model_used="failed",
                alternatives=[]
            ) for _ in audio_chunks]
    
    def _improve_batch_results(self, audio_chunks: List[AudioChunk], results: List[ASRResult]) -> Optional[List[ASRResult]]:
        """
        Attempt to improve batch results by reprocessing low confidence items.
        
        Args:
            audio_chunks: Original audio chunks
            results: Current results
            
        Returns:
            Improved results or None if no improvement possible
        """
        improved_results = results.copy()
        improvements_made = False
        
        for i, (chunk, result) in enumerate(zip(audio_chunks, results)):
            if result.confidence < self.confidence_threshold:
                try:
                    # Try fallback model for this specific chunk
                    fallback_result = self._try_fallback(chunk)
                    if fallback_result and fallback_result.confidence > result.confidence:
                        improved_results[i] = fallback_result
                        improvements_made = True
                        logger.info(f"Improved chunk {i} confidence from {result.confidence:.3f} to {fallback_result.confidence:.3f}")
                except Exception as e:
                    logger.warning(f"Failed to improve chunk {i}: {e}")
                    continue
        
        return improved_results if improvements_made else None
    
    def _try_batch_fallback(self, audio_chunks: List[AudioChunk]) -> Optional[List[ASRResult]]:
        """Try fallback models for batch processing."""
        for model_type in self.fallback_order:
            if model_type == self.current_model_type:
                continue  # Skip current model
            
            try:
                if self.backends[model_type] is None:
                    continue
                    
                backend = self.backends[model_type]
                if not backend.is_model_loaded():
                    continue
                    
                logger.info(f"Trying batch fallback model: {model_type.value}")
                results = backend.transcribe_batch(audio_chunks)
                
                # Check if fallback results are acceptable
                acceptable_count = sum(1 for r in results if r.confidence >= self.confidence_threshold)
                if acceptable_count >= len(results) * 0.7:  # At least 70% acceptable
                    logger.info(f"Batch fallback model {model_type.value} succeeded with {acceptable_count}/{len(results)} acceptable results")
                    return results
                    
            except Exception as e:
                logger.warning(f"Batch fallback model {model_type.value} failed: {str(e)}")
                continue
        
        return None
    
    def switch_model(self, model_type: ASRModelType, model_name: str = None, device: str = "auto") -> bool:
        """
        Switch to a different ASR model.
        
        Args:
            model_type: Target model type
            model_name: Specific model name to load, None for default
            device: Target device
            
        Returns:
            True if switch successful, False otherwise
        """
        if model_type == self.current_model_type:
            logger.info(f"Already using {model_type.value} model")
            return True
        
        # Store current model info for potential rollback
        previous_backend = self.current_backend
        previous_model_type = self.current_model_type
        
        # Unload current model
        if self.current_backend:
            self.current_backend.unload_model()
        
        # Load new model
        try:
            backend = self._get_backend(model_type)
            model_to_load = model_name or self.default_model_names[model_type]
            
            if backend.load_model(model_name=model_to_load, device=device):
                self.current_backend = backend
                self.current_model_type = model_type
                self._record_model_health(model_type, backend.get_health_status())
                logger.info(f"Successfully switched to {model_type.value} model")
                return True
            else:
                logger.error(f"Failed to switch to {model_type.value} model")
                
                # Try to reload previous model if it existed
                if previous_backend and previous_model_type:
                    logger.info(f"Attempting to restore previous model: {previous_model_type.value}")
                    previous_model_name = self.default_model_names[previous_model_type]
                    if previous_backend.load_model(model_name=previous_model_name, device=device):
                        self.current_backend = previous_backend
                        self.current_model_type = previous_model_type
                        logger.info(f"Successfully restored previous model: {previous_model_type.value}")
                    else:
                        # If restore fails, try loading any available model
                        self.load_model()
                else:
                    # Try to load any available model
                    self.load_model()
                return False
        except RuntimeError as e:
            logger.error(f"Backend {model_type.value} not available: {e}")
            return False
    
    def get_available_models(self) -> List[ASRModelType]:
        """Get list of available model types."""
        return list(ASRModelType)
    
    def get_current_model(self) -> Optional[ASRModelType]:
        """Get currently loaded model type."""
        return self.current_model_type
    
    def get_model_health(self) -> Dict[str, Any]:
        """Get comprehensive health status of all models."""
        health_status = {}
        
        for model_type in ASRModelType:
            try:
                # Only try to get backend if it's already been created
                if self.backends[model_type] is not None:
                    backend = self.backends[model_type]
                    backend_health = backend.get_health_status()
                else:
                    # Try to create backend to check availability
                    backend = self._get_backend(model_type)
                    backend_health = backend.get_health_status()
            except RuntimeError:
                # Backend not available
                backend_health = {
                    "is_healthy": False,
                    "model_loaded": False,
                    "error": "Backend not available"
                }
            
            # Add historical health data
            health_history = self.model_health_history.get(model_type, [])
            if health_history:
                recent_health = health_history[-10:]  # Last 10 health checks
                error_rate = sum(1 for h in recent_health if not h.get("is_healthy", False)) / len(recent_health)
                avg_response_time = sum(h.get("last_response_time", 0) for h in recent_health) / len(recent_health)
                
                backend_health.update({
                    "error_rate": error_rate,
                    "avg_response_time_ms": avg_response_time,
                    "health_checks_count": len(health_history)
                })
            
            health_status[model_type.value] = backend_health
        
        health_status["current_model"] = self.current_model_type.value if self.current_model_type else None
        health_status["performance_history"] = self.performance_history
        health_status["confidence_threshold"] = self.confidence_threshold
        health_status["fallback_order"] = [mt.value for mt in self.fallback_order]
        
        return health_status
    
    def get_supported_languages(self) -> List[str]:
        """Get supported languages from current backend."""
        if self.current_backend:
            return self.current_backend.get_supported_languages()
        return []
    
    def is_model_loaded(self) -> bool:
        """Check if any model is currently loaded."""
        return self.current_backend is not None and self.current_backend.is_model_loaded()
    
    def unload_all_models(self) -> None:
        """Unload all models to free resources."""
        for model_type in list(self.backends.keys()):
            try:
                backend = self.backends[model_type]
                if backend is not None:
                    backend.unload_model()
            except Exception as e:
                logger.warning(f"Error unloading {model_type.value}: {e}")
        
        self.current_backend = None
        self.current_model_type = None
        logger.info("All ASR models unloaded")
    
    def set_confidence_threshold(self, threshold: float) -> None:
        """Set confidence threshold for fallback triggering."""
        if 0.0 <= threshold <= 1.0:
            self.confidence_threshold = threshold
            logger.info(f"Confidence threshold set to {threshold}")
        else:
            raise ValueError("Confidence threshold must be between 0.0 and 1.0")
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get performance statistics for all models."""
        stats = {}
        
        for model_type, times in self.performance_history.items():
            if times:
                stats[model_type.value] = {
                    "average_time": sum(times) / len(times),
                    "min_time": min(times),
                    "max_time": max(times),
                    "total_calls": len(times)
                }
            else:
                stats[model_type.value] = {
                    "average_time": 0.0,
                    "min_time": 0.0,
                    "max_time": 0.0,
                    "total_calls": 0
                }
        
        return stats
    
    def _try_fallback(self, audio_chunk: AudioChunk) -> Optional[ASRResult]:
        """Try fallback models for transcription."""
        for model_type in self.fallback_order:
            if model_type == self.current_model_type:
                continue  # Skip current model
            
            try:
                # Only try backends that have been created and loaded
                if self.backends[model_type] is None:
                    continue  # Skip backends that haven't been created
                    
                backend = self.backends[model_type]
                if not backend.is_model_loaded():
                    continue  # Skip unloaded models
            except RuntimeError:
                continue  # Skip unavailable backends
            
            try:
                logger.info(f"Trying fallback model: {model_type.value}")
                result = backend.transcribe(audio_chunk)
                
                if result.confidence >= self.confidence_threshold:
                    logger.info(f"Fallback model {model_type.value} succeeded with confidence {result.confidence:.2f}")
                    return result
                    
            except Exception as e:
                logger.warning(f"Fallback model {model_type.value} failed: {str(e)}")
                continue
        
        return None
    
    def _record_performance(self, model_type: ASRModelType, processing_time: float) -> None:
        """Record performance metrics for a model."""
        if model_type in self.performance_history:
            self.performance_history[model_type].append(processing_time)
            
            # Keep only last 100 measurements
            if len(self.performance_history[model_type]) > 100:
                self.performance_history[model_type] = self.performance_history[model_type][-100:]
    
    def _record_model_health(self, model_type: ASRModelType, health_status: Dict[str, Any]) -> None:
        """Record health status for a model."""
        if model_type in self.model_health_history:
            # Add timestamp and response time to health status
            health_record = {
                **health_status,
                "timestamp": time.time(),
                "last_response_time": 0  # Will be updated during transcription
            }
            
            self.model_health_history[model_type].append(health_record)
            
            # Keep only last 50 health records
            if len(self.model_health_history[model_type]) > 50:
                self.model_health_history[model_type] = self.model_health_history[model_type][-50:]
    
    def get_model_recommendations(self) -> Dict[str, Any]:
        """Get intelligent model recommendations based on performance and health."""
        recommendations = {
            "recommended_model": None,
            "reasons": [],
            "performance_analysis": {},
            "health_analysis": {}
        }
        
        # Check if we have any performance data
        has_performance_data = any(times for times in self.performance_history.values())
        
        if not has_performance_data:
            recommendations["recommended_model"] = self.fallback_order[0].value
            recommendations["reasons"].append("No performance history available, using default")
            return recommendations
        
        # Analyze performance for each model
        model_scores = {}
        for model_type, times in self.performance_history.items():
            if not times:
                continue
                
            avg_time = sum(times) / len(times)
            consistency = 1.0 - (np.std(times) / avg_time if avg_time > 0 else 1.0)
            
            # Get health status
            try:
                backend = self._get_backend(model_type)
                health = backend.get_health_status()
                health_score = 1.0 if health.get("is_healthy", False) else 0.0
            except RuntimeError:
                health_score = 0.0
            
            # Calculate overall score (lower time is better, higher consistency and health is better)
            time_score = max(0.0, 1.0 - (avg_time / 3.0))  # Normalize to 3 second max
            overall_score = (time_score * 0.4) + (consistency * 0.3) + (health_score * 0.3)
            
            model_scores[model_type] = {
                "overall_score": overall_score,
                "avg_time": avg_time,
                "consistency": consistency,
                "health_score": health_score,
                "sample_count": len(times)
            }
            
            recommendations["performance_analysis"][model_type.value] = {
                "avg_processing_time_ms": int(avg_time * 1000),
                "consistency_score": round(consistency, 3),
                "health_score": round(health_score, 3),
                "overall_score": round(overall_score, 3)
            }
        
        # Find best model
        if model_scores:
            best_model = max(model_scores.keys(), key=lambda k: model_scores[k]["overall_score"])
            recommendations["recommended_model"] = best_model.value
            
            best_score = model_scores[best_model]
            if best_score["overall_score"] > 0.8:
                recommendations["reasons"].append(f"Excellent performance and reliability")
            elif best_score["overall_score"] > 0.6:
                recommendations["reasons"].append(f"Good balance of speed and reliability")
            else:
                recommendations["reasons"].append(f"Best available option, but performance could be improved")
                
            if best_score["avg_time"] < 1.0:
                recommendations["reasons"].append("Fast processing time")
            if best_score["consistency"] > 0.8:
                recommendations["reasons"].append("Consistent performance")
            if best_score["health_score"] > 0.9:
                recommendations["reasons"].append("Excellent health status")
        
        return recommendations
    
    async def health_check(self) -> bool:
        """
        Perform health check on ASR manager and backends.
        
        Returns:
            True if healthy, False otherwise
        """
        try:
            # Check if we have a current backend
            if not self.current_backend:
                self.logger.error("No current ASR backend available")
                return False
            
            # Check if model is loaded
            if not self.current_backend.is_model_loaded():
                self.logger.error("ASR model not loaded")
                return False
            
            # Check backend health
            health_status = self.current_backend.get_health_status()
            if not health_status.get("is_healthy", False):
                self.logger.warning("ASR backend reports unhealthy status")
                return False
            
            # Check performance metrics
            if self.performance_history.get(self.current_model_type):
                recent_times = self.performance_history[self.current_model_type][-10:]
                if recent_times:
                    avg_time = sum(recent_times) / len(recent_times)
                    if avg_time > 5.0:  # More than 5 seconds is concerning
                        self.logger.warning(f"ASR performance degraded: {avg_time:.2f}s average")
            
            self.logger.info("ASR manager health check passed")
            return True
            
        except Exception as e:
            self.logger.error(f"ASR health check failed: {e}")
            return False