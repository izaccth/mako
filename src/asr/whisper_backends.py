"""Whisper backend implementations for ASR."""

import logging
import time
from pathlib import Path
from typing import List, Optional, Dict, Any, Union
import numpy as np
import torch

from src.asr.interfaces import IASRBackend
from src.audio.data_models import AudioChunk, ASRResult
from src.models.data_models import ModelMetadata, ModelType, DeviceType


logger = logging.getLogger(__name__)


class ThonburianWhisperBackend(IASRBackend):
    """Thonburian Whisper backend optimized for Thai speech recognition."""
    
    # Default Thonburian Whisper model
    DEFAULT_MODEL_NAME = "biodatlab/whisper-th-medium-combined"
    
    def __init__(self):
        """Initialize Thonburian Whisper backend."""
        self.model = None
        self.processor = None
        self.device: str = "cpu"
        self.model_name: str = ""
        self.model_metadata: Optional[ModelMetadata] = None
        self._health_status: Dict[str, Any] = {
            "is_healthy": False,
            "last_check": None,
            "error_count": 0,
            "last_error": None,
        }
        
    def load_model(self, model_name: str = None, device: str = "auto") -> bool:
        """
        Load Thonburian Whisper model.
        
        Args:
            model_name: Name of the model to load
            device: Target device ('cuda', 'cpu', 'auto')
            
        Returns:
            True if model loaded successfully, False otherwise
        """
        try:
            # Import here to avoid dependency issues if not installed
            from transformers import WhisperForConditionalGeneration, WhisperProcessor
            
            if model_name is None:
                model_name = self.DEFAULT_MODEL_NAME
                
            logger.info(f"Loading Thonburian Whisper model: {model_name}")
            
            # Determine device
            if device == "auto":
                self.device = "cuda" if torch.cuda.is_available() else "cpu"
            else:
                self.device = device
                
            logger.info(f"Using device: {self.device}")
            
            # Load processor
            self.processor = WhisperProcessor.from_pretrained(model_name)
            
            # Load model
            self.model = WhisperForConditionalGeneration.from_pretrained(model_name)
            self.model.to(self.device)
            self.model.eval()
            
            # Enable optimizations if using CUDA
            if self.device == "cuda":
                self.model = self.model.half()  # Use FP16 for memory efficiency
                torch.backends.cudnn.benchmark = True
                
            self.model_name = model_name
            
            # Create model metadata
            self.model_metadata = ModelMetadata(
                name=model_name,
                model_type=ModelType.ASR,
                version="1.0.0",
                size_mb=self._estimate_model_size(),
                supported_languages=["th", "en"],  # Thonburian supports Thai and English
                device_requirements=[DeviceType.CPU, DeviceType.CUDA],
                model_path=Path("~/.cache/huggingface/transformers").expanduser(),
                description="Thonburian Whisper model optimized for Thai speech recognition"
            )
            
            # Update health status
            self._health_status.update({
                "is_healthy": True,
                "last_check": time.time(),
                "error_count": 0,
                "last_error": None,
            })
            
            logger.info(f"Successfully loaded Thonburian Whisper model on {self.device}")
            return True
            
        except Exception as e:
            error_msg = f"Failed to load Thonburian Whisper model: {str(e)}"
            logger.error(error_msg)
            self._health_status.update({
                "is_healthy": False,
                "last_error": error_msg,
                "error_count": self._health_status["error_count"] + 1,
            })
            return False
    
    def transcribe(self, audio_chunk: AudioChunk) -> ASRResult:
        """
        Transcribe audio chunk using Thonburian Whisper.
        
        Args:
            audio_chunk: AudioChunk containing audio data and metadata
            
        Returns:
            ASRResult with transcription and metadata
        """
        if not self.is_model_loaded():
            raise RuntimeError("Model not loaded. Call load_model() first.")
            
        start_time = time.time()
        
        try:
            # Preprocess audio
            audio_data = self._preprocess_audio(audio_chunk.data, audio_chunk.sample_rate)
            
            # Process audio with the processor
            inputs = self.processor(
                audio_data,
                sampling_rate=16000,
                return_tensors="pt"
            )
            
            # Move inputs to device
            input_features = inputs.input_features.to(self.device)
            
            # Generate transcription
            with torch.no_grad():
                predicted_ids = self.model.generate(
                    input_features,
                    language="th",  # Force Thai language
                    task="transcribe"
                )
                
            # Decode the transcription
            transcription = self.processor.batch_decode(
                predicted_ids, 
                skip_special_tokens=True
            )[0]
            
            # Calculate confidence (simplified approach)
            # For Whisper, we use a heuristic based on sequence length and repetition
            confidence = self._calculate_confidence(transcription, predicted_ids)
            
            processing_time = int((time.time() - start_time) * 1000)
            
            # Update health status
            self._health_status.update({
                "is_healthy": True,
                "last_check": time.time(),
            })
            
            return ASRResult(
                text=transcription.strip(),
                confidence=confidence,
                language="th",
                processing_time_ms=processing_time,
                model_used=self.model_name,
                alternatives=[]
            )
            
        except Exception as e:
            error_msg = f"Transcription failed: {str(e)}"
            logger.error(error_msg)
            self._health_status.update({
                "is_healthy": False,
                "last_error": error_msg,
                "error_count": self._health_status["error_count"] + 1,
            })
            
            processing_time = int((time.time() - start_time) * 1000)
            return ASRResult(
                text="",
                confidence=0.0,
                language="th",
                processing_time_ms=processing_time,
                model_used=self.model_name,
                alternatives=[]
            )
    
    def transcribe_batch(self, audio_chunks: List[AudioChunk]) -> List[ASRResult]:
        """
        Transcribe multiple audio chunks in batch with optimized processing.
        
        Args:
            audio_chunks: List of AudioChunk objects
            
        Returns:
            List of ASRResult objects
        """
        if not self.is_model_loaded():
            raise RuntimeError("Model not loaded. Call load_model() first.")
            
        if not audio_chunks:
            return []
            
        start_time = time.time()
        results = []
        
        try:
            # Determine optimal batch size
            optimal_batch_size = self._calculate_optimal_batch_size(len(audio_chunks))
            
            # Process in optimized batches
            for i in range(0, len(audio_chunks), optimal_batch_size):
                batch = audio_chunks[i:i + optimal_batch_size]
                batch_results = self._process_batch_optimized(batch)
                results.extend(batch_results)
                
                # Memory cleanup between batches
                if self.device == "cuda" and torch.cuda.is_available():
                    torch.cuda.empty_cache()
                    
        except Exception as e:
            logger.error(f"Batch transcription failed: {str(e)}")
            for chunk in audio_chunks:
                results.append(ASRResult(
                    text="",
                    confidence=0.0,
                    language="th",
                    processing_time_ms=0,
                    model_used=self.model_name,
                    alternatives=[]
                ))
                
        total_time = time.time() - start_time
        logger.info(f"Thonburian Whisper batch transcription: {len(audio_chunks)} chunks in {total_time:.2f}s")
        
        return results
    
    def _calculate_optimal_batch_size(self, total_chunks: int) -> int:
        """Calculate optimal batch size based on available resources."""
        base_batch_size = 3  # Whisper models are larger, use smaller batches
        
        if self.device == "cuda" and torch.cuda.is_available():
            try:
                gpu_memory_free = torch.cuda.get_device_properties(0).total_memory - torch.cuda.memory_allocated()
                gpu_memory_free_gb = gpu_memory_free / (1024**3)
                
                if gpu_memory_free_gb > 6:
                    base_batch_size = 6
                elif gpu_memory_free_gb > 4:
                    base_batch_size = 4
                else:
                    base_batch_size = 2
            except Exception:
                base_batch_size = 2
        else:
            base_batch_size = 1  # CPU processing - very small batches
        
        return min(base_batch_size, total_chunks)
    
    def _process_batch_optimized(self, batch: List[AudioChunk]) -> List[ASRResult]:
        """Process a batch of audio chunks with optimized inference."""
        if len(batch) == 1:
            return [self.transcribe(batch[0])]
        
        batch_start_time = time.time()
        results = []
        
        try:
            # Preprocess all audio chunks
            processed_audio = []
            for chunk in batch:
                audio_data = self._preprocess_audio(chunk.data, chunk.sample_rate)
                processed_audio.append(audio_data)
            
            # For Whisper, we can process multiple audio files in sequence more efficiently
            # by reusing the model state and optimizing tokenization
            
            for i, (chunk, audio_data) in enumerate(zip(batch, processed_audio)):
                chunk_start_time = time.time()
                
                # Process audio with the processor
                inputs = self.processor(
                    audio_data,
                    sampling_rate=16000,
                    return_tensors="pt"
                )
                
                # Move inputs to device
                input_features = inputs.input_features.to(self.device)
                
                # Generate transcription with optimized settings for batch processing
                with torch.no_grad():
                    predicted_ids = self.model.generate(
                        input_features,
                        language="th",
                        task="transcribe",
                        max_length=256,  # Shorter max length for batch processing
                        num_beams=2,     # Fewer beams for speed
                        early_stopping=True,
                        do_sample=False  # Deterministic for consistency
                    )
                
                # Decode the transcription
                transcription = self.processor.batch_decode(
                    predicted_ids, 
                    skip_special_tokens=True
                )[0]
                
                # Calculate confidence (simplified for batch processing)
                confidence = self._calculate_confidence(transcription, predicted_ids)
                
                processing_time = int((time.time() - chunk_start_time) * 1000)
                
                results.append(ASRResult(
                    text=transcription.strip(),
                    confidence=confidence,
                    language="th",
                    processing_time_ms=processing_time,
                    model_used=self.model_name,
                    alternatives=[]
                ))
                
        except Exception as e:
            logger.error(f"Optimized batch processing failed: {str(e)}")
            # Fallback to individual processing
            for chunk in batch:
                try:
                    result = self.transcribe(chunk)
                    results.append(result)
                except Exception:
                    results.append(ASRResult(
                        text="",
                        confidence=0.0,
                        language="th",
                        processing_time_ms=0,
                        model_used=self.model_name,
                        alternatives=[]
                    ))
        
        return results
    
    def get_supported_languages(self) -> List[str]:
        """Get list of supported language codes."""
        return ["th", "en"]
    
    def get_model_metadata(self) -> Optional[ModelMetadata]:
        """Get metadata about the loaded model."""
        return self.model_metadata
    
    def is_model_loaded(self) -> bool:
        """Check if model is currently loaded."""
        return self.model is not None and self.processor is not None
    
    def unload_model(self) -> None:
        """Unload the current model to free resources."""
        try:
            if self.model is not None:
                del self.model
                self.model = None
                
            if self.processor is not None:
                del self.processor
                self.processor = None
                
            # Clear CUDA cache if using GPU
            if self.device == "cuda" and torch.cuda.is_available():
                torch.cuda.empty_cache()
                
            self.model_name = ""
            self.model_metadata = None
            
            logger.info("Thonburian Whisper model unloaded successfully")
            
        except Exception as e:
            logger.error(f"Error unloading model: {str(e)}")
    
    def get_health_status(self) -> dict:
        """Get health status of the ASR backend."""
        return {
            **self._health_status,
            "model_loaded": self.is_model_loaded(),
            "device": self.device,
            "model_name": self.model_name,
            "gpu_available": torch.cuda.is_available(),
            "gpu_memory_allocated": torch.cuda.memory_allocated() if torch.cuda.is_available() else 0,
            "gpu_memory_reserved": torch.cuda.memory_reserved() if torch.cuda.is_available() else 0,
        }
    
    def _preprocess_audio(self, audio_data: np.ndarray, sample_rate: int) -> np.ndarray:
        """Preprocess audio data for Whisper model."""
        # Convert to float32 and normalize if needed
        if audio_data.dtype == np.int16:
            # Convert int16 to float32 and normalize to [-1, 1]
            audio_data = audio_data.astype(np.float32) / 32768.0
        elif audio_data.dtype != np.float32:
            audio_data = audio_data.astype(np.float32)
            
        # Normalize audio to [-1, 1] range if not already normalized
        max_val = np.max(np.abs(audio_data))
        if max_val > 1.0:
            audio_data = audio_data / max_val
            
        # Resample to 16kHz if needed
        if sample_rate != 16000:
            try:
                import librosa
                audio_data = librosa.resample(
                    audio_data, 
                    orig_sr=sample_rate, 
                    target_sr=16000
                )
            except ImportError:
                logger.warning("librosa not available for resampling. Using original sample rate.")
                
        return audio_data
    
    def _calculate_confidence(self, transcription: str, predicted_ids: torch.Tensor) -> float:
        """Calculate confidence score for transcription."""
        if not transcription.strip():
            return 0.0
            
        # Simple heuristic: longer transcriptions with less repetition = higher confidence
        text_length = len(transcription.strip())
        if text_length == 0:
            return 0.0
            
        # Check for repetitive patterns (lower confidence)
        words = transcription.split()
        if len(words) > 1:
            unique_words = len(set(words))
            repetition_ratio = unique_words / len(words)
        else:
            repetition_ratio = 1.0
            
        # Base confidence on text length and repetition
        base_confidence = min(0.9, 0.5 + (text_length / 100) * 0.3)
        confidence = base_confidence * repetition_ratio
        
        return max(0.1, min(0.95, confidence))
    
    def _estimate_model_size(self) -> float:
        """Estimate model size in MB."""
        if self.model is None:
            return 0.0
            
        try:
            total_params = sum(p.numel() for p in self.model.parameters())
            size_bytes = total_params * 4  # 4 bytes per float32 parameter
            size_mb = size_bytes / (1024 * 1024)
            return size_mb
        except Exception:
            return 1500.0  # Default estimate for Thonburian Whisper


class FasterWhisperBackend(IASRBackend):
    """Faster-Whisper backend using CTranslate2 for optimized inference."""
    
    def __init__(self):
        """Initialize Faster-Whisper backend."""
        self.model = None
        self.device: str = "cpu"
        self.model_name: str = ""
        self.model_metadata: Optional[ModelMetadata] = None
        self._health_status: Dict[str, Any] = {
            "is_healthy": False,
            "last_check": None,
            "error_count": 0,
            "last_error": None,
        }
        
    def load_model(self, model_name: str = "base", device: str = "auto") -> bool:
        """
        Load Faster-Whisper model.
        
        Args:
            model_name: Model size ('tiny', 'base', 'small', 'medium', 'large')
            device: Target device ('cuda', 'cpu', 'auto')
            
        Returns:
            True if model loaded successfully, False otherwise
        """
        try:
            # Import here to avoid dependency issues if not installed
            from faster_whisper import WhisperModel
            
            logger.info(f"Loading Faster-Whisper model: {model_name}")
            
            # Determine device
            if device == "auto":
                self.device = "cuda" if torch.cuda.is_available() else "cpu"
            else:
                self.device = device
                
            logger.info(f"Using device: {self.device}")
            
            # Load model with CTranslate2 optimizations
            compute_type = "float16" if self.device == "cuda" else "int8"
            
            self.model = WhisperModel(
                model_name,
                device=self.device,
                compute_type=compute_type,
                cpu_threads=4 if self.device == "cpu" else 0
            )
            
            self.model_name = f"faster-whisper-{model_name}"
            
            # Create model metadata
            model_sizes = {
                "tiny": 39,
                "base": 74,
                "small": 244,
                "medium": 769,
                "large": 1550,
                "large-v2": 1550,
                "large-v3": 1550
            }
            
            self.model_metadata = ModelMetadata(
                name=self.model_name,
                model_type=ModelType.ASR,
                version="1.0.0",
                size_mb=model_sizes.get(model_name, 244),
                supported_languages=["th", "en", "zh", "ja", "ko", "es", "fr", "de", "it", "pt", "ru", "ar"],
                device_requirements=[DeviceType.CPU, DeviceType.CUDA],
                model_path=Path("~/.cache/huggingface/hub").expanduser(),
                description=f"Faster-Whisper {model_name} model with CTranslate2 optimization"
            )
            
            # Update health status
            self._health_status.update({
                "is_healthy": True,
                "last_check": time.time(),
                "error_count": 0,
                "last_error": None,
            })
            
            logger.info(f"Successfully loaded Faster-Whisper model on {self.device}")
            return True
            
        except Exception as e:
            error_msg = f"Failed to load Faster-Whisper model: {str(e)}"
            logger.error(error_msg)
            self._health_status.update({
                "is_healthy": False,
                "last_error": error_msg,
                "error_count": self._health_status["error_count"] + 1,
            })
            return False
    
    def transcribe(self, audio_chunk: AudioChunk) -> ASRResult:
        """
        Transcribe audio chunk using Faster-Whisper.
        
        Args:
            audio_chunk: AudioChunk containing audio data and metadata
            
        Returns:
            ASRResult with transcription and metadata
        """
        if not self.is_model_loaded():
            raise RuntimeError("Model not loaded. Call load_model() first.")
            
        start_time = time.time()
        
        try:
            # Preprocess audio
            audio_data = self._preprocess_audio(audio_chunk.data, audio_chunk.sample_rate)
            
            # Transcribe with language detection
            segments, info = self.model.transcribe(
                audio_data,
                language="th",  # Prefer Thai but allow auto-detection
                task="transcribe",
                beam_size=5,
                best_of=5,
                temperature=0.0,
                condition_on_previous_text=False,
                vad_filter=True,
                vad_parameters=dict(min_silence_duration_ms=500)
            )
            
            # Combine all segments into full transcription
            transcription_parts = []
            total_confidence = 0.0
            segment_count = 0
            
            for segment in segments:
                transcription_parts.append(segment.text)
                total_confidence += segment.avg_logprob
                segment_count += 1
            
            transcription = " ".join(transcription_parts).strip()
            
            # Calculate confidence from average log probability
            if segment_count > 0:
                avg_logprob = total_confidence / segment_count
                # Convert log probability to confidence (0-1 range)
                confidence = max(0.0, min(1.0, np.exp(avg_logprob)))
            else:
                confidence = 0.0
            
            processing_time = int((time.time() - start_time) * 1000)
            
            # Detect actual language from the result
            detected_language = info.language if hasattr(info, 'language') else "th"
            
            # Update health status
            self._health_status.update({
                "is_healthy": True,
                "last_check": time.time(),
            })
            
            return ASRResult(
                text=transcription,
                confidence=confidence,
                language=detected_language,
                processing_time_ms=processing_time,
                model_used=self.model_name,
                alternatives=[]
            )
            
        except Exception as e:
            error_msg = f"Transcription failed: {str(e)}"
            logger.error(error_msg)
            self._health_status.update({
                "is_healthy": False,
                "last_error": error_msg,
                "error_count": self._health_status["error_count"] + 1,
            })
            
            processing_time = int((time.time() - start_time) * 1000)
            return ASRResult(
                text="",
                confidence=0.0,
                language="th",
                processing_time_ms=processing_time,
                model_used=self.model_name,
                alternatives=[]
            )
    
    def transcribe_batch(self, audio_chunks: List[AudioChunk]) -> List[ASRResult]:
        """
        Transcribe multiple audio chunks in batch with CTranslate2 optimizations.
        
        Args:
            audio_chunks: List of AudioChunk objects
            
        Returns:
            List of ASRResult objects
        """
        if not self.is_model_loaded():
            raise RuntimeError("Model not loaded. Call load_model() first.")
            
        if not audio_chunks:
            return []
            
        start_time = time.time()
        results = []
        
        try:
            # Faster-Whisper with CTranslate2 can handle efficient batch processing
            # Process chunks in parallel where possible
            optimal_batch_size = self._calculate_optimal_batch_size(len(audio_chunks))
            
            for i in range(0, len(audio_chunks), optimal_batch_size):
                batch = audio_chunks[i:i + optimal_batch_size]
                batch_results = self._process_batch_optimized(batch)
                results.extend(batch_results)
                
        except Exception as e:
            logger.error(f"Batch transcription failed: {str(e)}")
            for chunk in audio_chunks:
                results.append(ASRResult(
                    text="",
                    confidence=0.0,
                    language="th",
                    processing_time_ms=0,
                    model_used=self.model_name,
                    alternatives=[]
                ))
                
        total_time = time.time() - start_time
        logger.info(f"Faster-Whisper batch transcription: {len(audio_chunks)} chunks in {total_time:.2f}s")
        
        return results
    
    def _calculate_optimal_batch_size(self, total_chunks: int) -> int:
        """Calculate optimal batch size for Faster-Whisper."""
        # Faster-Whisper with CTranslate2 can handle larger batches efficiently
        base_batch_size = 8
        
        if self.device == "cuda":
            # GPU can handle larger batches
            base_batch_size = 12
        else:
            # CPU processing - moderate batch size
            base_batch_size = 4
        
        return min(base_batch_size, total_chunks)
    
    def _process_batch_optimized(self, batch: List[AudioChunk]) -> List[ASRResult]:
        """Process batch with CTranslate2 optimizations."""
        if len(batch) == 1:
            return [self.transcribe(batch[0])]
        
        batch_start_time = time.time()
        results = []
        
        try:
            # Preprocess all audio chunks
            processed_audio = []
            for chunk in batch:
                audio_data = self._preprocess_audio(chunk.data, chunk.sample_rate)
                processed_audio.append(audio_data)
            
            # Process each audio with optimized settings for batch processing
            for i, (chunk, audio_data) in enumerate(zip(batch, processed_audio)):
                chunk_start_time = time.time()
                
                # Use optimized transcription settings for batch processing
                segments, info = self.model.transcribe(
                    audio_data,
                    language="th",
                    task="transcribe",
                    beam_size=3,        # Reduced beam size for speed
                    best_of=3,          # Reduced best_of for speed
                    temperature=0.0,
                    condition_on_previous_text=False,
                    vad_filter=True,
                    vad_parameters=dict(
                        min_silence_duration_ms=300,  # Shorter silence for batch processing
                        speech_pad_ms=200              # Less padding for speed
                    )
                )
                
                # Combine segments
                transcription_parts = []
                total_confidence = 0.0
                segment_count = 0
                
                for segment in segments:
                    transcription_parts.append(segment.text)
                    total_confidence += segment.avg_logprob
                    segment_count += 1
                
                transcription = " ".join(transcription_parts).strip()
                
                # Calculate confidence
                if segment_count > 0:
                    avg_logprob = total_confidence / segment_count
                    confidence = max(0.0, min(1.0, np.exp(avg_logprob)))
                else:
                    confidence = 0.0
                
                processing_time = int((time.time() - chunk_start_time) * 1000)
                detected_language = info.language if hasattr(info, 'language') else "th"
                
                results.append(ASRResult(
                    text=transcription,
                    confidence=confidence,
                    language=detected_language,
                    processing_time_ms=processing_time,
                    model_used=self.model_name,
                    alternatives=[]
                ))
                
        except Exception as e:
            logger.error(f"Optimized batch processing failed: {str(e)}")
            # Fallback to individual processing
            for chunk in batch:
                try:
                    result = self.transcribe(chunk)
                    results.append(result)
                except Exception:
                    results.append(ASRResult(
                        text="",
                        confidence=0.0,
                        language="th",
                        processing_time_ms=0,
                        model_used=self.model_name,
                        alternatives=[]
                    ))
        
        return results
    
    def get_supported_languages(self) -> List[str]:
        """Get list of supported language codes."""
        return [
            "th", "en", "zh", "ja", "ko", "es", "fr", "de", "it", "pt", 
            "ru", "ar", "hi", "tr", "pl", "nl", "sv", "da", "no", "fi"
        ]
    
    def get_model_metadata(self) -> Optional[ModelMetadata]:
        """Get metadata about the loaded model."""
        return self.model_metadata
    
    def is_model_loaded(self) -> bool:
        """Check if model is currently loaded."""
        return self.model is not None
    
    def unload_model(self) -> None:
        """Unload the current model to free resources."""
        try:
            if self.model is not None:
                del self.model
                self.model = None
                
            # Clear CUDA cache if using GPU
            if self.device == "cuda" and torch.cuda.is_available():
                torch.cuda.empty_cache()
                
            self.model_name = ""
            self.model_metadata = None
            
            logger.info("Faster-Whisper model unloaded successfully")
            
        except Exception as e:
            logger.error(f"Error unloading model: {str(e)}")
    
    def get_health_status(self) -> dict:
        """Get health status of the ASR backend."""
        gpu_info = {}
        if torch.cuda.is_available():
            gpu_info = {
                "gpu_memory_allocated": torch.cuda.memory_allocated(),
                "gpu_memory_reserved": torch.cuda.memory_reserved(),
            }
            
        return {
            **self._health_status,
            "model_loaded": self.is_model_loaded(),
            "device": self.device,
            "model_name": self.model_name,
            "gpu_available": torch.cuda.is_available(),
            **gpu_info
        }
    
    def _preprocess_audio(self, audio_data: np.ndarray, sample_rate: int) -> np.ndarray:
        """Preprocess audio data for Faster-Whisper model."""
        # Convert to float32 and normalize if needed
        if audio_data.dtype == np.int16:
            # Convert int16 to float32 and normalize to [-1, 1]
            audio_data = audio_data.astype(np.float32) / 32768.0
        elif audio_data.dtype != np.float32:
            audio_data = audio_data.astype(np.float32)
            
        # Normalize audio to [-1, 1] range if not already normalized
        max_val = np.max(np.abs(audio_data))
        if max_val > 1.0:
            audio_data = audio_data / max_val
            
        # Resample to 16kHz if needed (Faster-Whisper handles this internally)
        if sample_rate != 16000:
            try:
                import librosa
                audio_data = librosa.resample(
                    audio_data, 
                    orig_sr=sample_rate, 
                    target_sr=16000
                )
            except ImportError:
                logger.warning("librosa not available for resampling. Faster-Whisper will handle it.")
                
        return audio_data