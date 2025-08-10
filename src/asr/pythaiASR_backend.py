"""PyThaiASR backend implementation for Thai speech recognition."""

import logging
import time
from pathlib import Path
from typing import List, Optional, Dict, Any
import numpy as np
import torch
from transformers import (
    Wav2Vec2ForCTC,
    Wav2Vec2Processor,
    Wav2Vec2CTCTokenizer,
    Wav2Vec2FeatureExtractor,
)
from huggingface_hub import hf_hub_download

from src.asr.interfaces import IASRBackend
from src.audio.data_models import AudioChunk, ASRResult
from src.models.data_models import ModelMetadata, ModelType, DeviceType


logger = logging.getLogger(__name__)


class PyThaiASRBackend(IASRBackend):
    """PyThaiASR backend using Hugging Face Transformers."""
    
    # Default PyThaiASR model from Hugging Face
    DEFAULT_MODEL_NAME = "airesearch/wav2vec2-large-xlsr-53-th"
    
    def __init__(self):
        """Initialize PyThaiASR backend."""
        self.model: Optional[Wav2Vec2ForCTC] = None
        self.processor: Optional[Wav2Vec2Processor] = None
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
        Load PyThaiASR model.
        
        Args:
            model_name: Name of the model to load (defaults to PyThaiASR)
            device: Target device ('cuda', 'cpu', 'auto')
            
        Returns:
            True if model loaded successfully, False otherwise
        """
        try:
            if model_name is None:
                model_name = self.DEFAULT_MODEL_NAME
                
            logger.info(f"Loading PyThaiASR model: {model_name}")
            
            # Determine device
            if device == "auto":
                self.device = "cuda" if torch.cuda.is_available() else "cpu"
            else:
                self.device = device
                
            logger.info(f"Using device: {self.device}")
            
            # Load processor (tokenizer + feature extractor)
            self.processor = Wav2Vec2Processor.from_pretrained(model_name)
            
            # Load model
            self.model = Wav2Vec2ForCTC.from_pretrained(model_name)
            self.model.to(self.device)
            self.model.eval()
            
            # Enable CUDA optimizations if available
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
                supported_languages=["th"],
                device_requirements=[DeviceType.CPU, DeviceType.CUDA],
                model_path=Path("~/.cache/huggingface/transformers").expanduser(),
                description="PyThaiASR model for Thai speech recognition"
            )
            
            # Update health status
            self._health_status.update({
                "is_healthy": True,
                "last_check": time.time(),
                "error_count": 0,
                "last_error": None,
            })
            
            logger.info(f"Successfully loaded PyThaiASR model on {self.device}")
            return True
            
        except Exception as e:
            error_msg = f"Failed to load PyThaiASR model: {str(e)}"
            logger.error(error_msg)
            self._health_status.update({
                "is_healthy": False,
                "last_error": error_msg,
                "error_count": self._health_status["error_count"] + 1,
            })
            return False
    
    def transcribe(self, audio_chunk: AudioChunk) -> ASRResult:
        """
        Transcribe audio chunk to Thai text.
        
        Args:
            audio_chunk: AudioChunk containing audio data and metadata
            
        Returns:
            ASRResult with transcription and metadata
        """
        if not self.is_model_loaded():
            raise RuntimeError("Model not loaded. Call load_model() first.")
            
        start_time = time.time()
        
        try:
            # Ensure audio is in the correct format
            audio_data = self._preprocess_audio(audio_chunk.data, audio_chunk.sample_rate)
            
            # Process audio with the processor
            inputs = self.processor(
                audio_data,
                sampling_rate=16000,  # PyThaiASR expects 16kHz
                return_tensors="pt",
                padding=True
            )
            
            # Move inputs to device
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
            
            # Perform inference
            with torch.no_grad():
                logits = self.model(**inputs).logits
                
            # Decode predictions
            predicted_ids = torch.argmax(logits, dim=-1)
            transcription = self.processor.batch_decode(predicted_ids)[0]
            
            # Calculate confidence (simplified approach using max probability)
            probabilities = torch.nn.functional.softmax(logits, dim=-1)
            max_probs = torch.max(probabilities, dim=-1)[0]
            confidence = float(torch.mean(max_probs))
            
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
                alternatives=[]  # PyThaiASR doesn't provide alternatives by default
            )
            
        except Exception as e:
            error_msg = f"Transcription failed: {str(e)}"
            logger.error(error_msg)
            self._health_status.update({
                "is_healthy": False,
                "last_error": error_msg,
                "error_count": self._health_status["error_count"] + 1,
            })
            
            # Return empty result with error indication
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
            # Determine optimal batch size based on available memory and chunk count
            optimal_batch_size = self._calculate_optimal_batch_size(len(audio_chunks))
            
            # Process in optimized batches
            for i in range(0, len(audio_chunks), optimal_batch_size):
                batch = audio_chunks[i:i + optimal_batch_size]
                batch_results = self._process_batch_optimized(batch)
                results.extend(batch_results)
                
                # Allow for memory cleanup between batches
                if self.device == "cuda" and torch.cuda.is_available():
                    torch.cuda.empty_cache()
                    
        except Exception as e:
            logger.error(f"Batch transcription failed: {str(e)}")
            # Return empty results for failed batch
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
        logger.info(f"Batch transcription completed: {len(audio_chunks)} chunks in {total_time:.2f}s")
        
        return results
    
    def _calculate_optimal_batch_size(self, total_chunks: int) -> int:
        """
        Calculate optimal batch size based on available resources.
        
        Args:
            total_chunks: Total number of chunks to process
            
        Returns:
            Optimal batch size
        """
        # Base batch size
        base_batch_size = 4
        
        # Adjust based on device
        if self.device == "cuda" and torch.cuda.is_available():
            # Check available GPU memory
            try:
                gpu_memory_free = torch.cuda.get_device_properties(0).total_memory - torch.cuda.memory_allocated()
                gpu_memory_free_gb = gpu_memory_free / (1024**3)
                
                if gpu_memory_free_gb > 4:
                    base_batch_size = 8
                elif gpu_memory_free_gb > 2:
                    base_batch_size = 6
                else:
                    base_batch_size = 4
            except Exception:
                base_batch_size = 4
        else:
            # CPU processing - smaller batches to avoid memory issues
            base_batch_size = 2
        
        # Don't exceed total chunks
        return min(base_batch_size, total_chunks)
    
    def _process_batch_optimized(self, batch: List[AudioChunk]) -> List[ASRResult]:
        """
        Process a batch of audio chunks with optimized inference.
        
        Args:
            batch: List of AudioChunk objects to process
            
        Returns:
            List of ASRResult objects
        """
        if len(batch) == 1:
            # Single chunk - use regular transcribe method
            return [self.transcribe(batch[0])]
        
        batch_start_time = time.time()
        results = []
        
        try:
            # Preprocess all audio chunks
            processed_audio = []
            for chunk in batch:
                audio_data = self._preprocess_audio(chunk.data, chunk.sample_rate)
                processed_audio.append(audio_data)
            
            # Pad audio to same length for batch processing
            max_length = max(len(audio) for audio in processed_audio)
            padded_audio = []
            
            for audio in processed_audio:
                if len(audio) < max_length:
                    # Pad with zeros
                    padded = np.zeros(max_length, dtype=np.float32)
                    padded[:len(audio)] = audio
                    padded_audio.append(padded)
                else:
                    padded_audio.append(audio)
            
            # Stack into batch tensor
            batch_audio = np.stack(padded_audio)
            
            # Process batch with the processor
            inputs = self.processor(
                batch_audio,
                sampling_rate=16000,
                return_tensors="pt",
                padding=True
            )
            
            # Move inputs to device
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
            
            # Perform batch inference
            with torch.no_grad():
                logits = self.model(**inputs).logits
                
            # Decode predictions for each item in batch
            predicted_ids = torch.argmax(logits, dim=-1)
            transcriptions = self.processor.batch_decode(predicted_ids)
            
            # Calculate confidence for each item
            probabilities = torch.nn.functional.softmax(logits, dim=-1)
            max_probs = torch.max(probabilities, dim=-1)[0]
            confidences = torch.mean(max_probs, dim=-1)
            
            # Create results for each chunk
            processing_time_ms = int((time.time() - batch_start_time) * 1000)
            per_chunk_time = processing_time_ms // len(batch)
            
            for i, (chunk, transcription, confidence) in enumerate(zip(batch, transcriptions, confidences)):
                results.append(ASRResult(
                    text=transcription.strip(),
                    confidence=float(confidence),
                    language="th",
                    processing_time_ms=per_chunk_time,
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
        """
        Get list of supported language codes.
        
        Returns:
            List of ISO language codes
        """
        return ["th"]  # PyThaiASR supports Thai only
    
    def get_model_metadata(self) -> Optional[ModelMetadata]:
        """
        Get metadata about the loaded model.
        
        Returns:
            ModelMetadata with model details, None if no model loaded
        """
        return self.model_metadata
    
    def is_model_loaded(self) -> bool:
        """
        Check if model is currently loaded.
        
        Returns:
            True if model is loaded and ready
        """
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
            
            logger.info("PyThaiASR model unloaded successfully")
            
        except Exception as e:
            logger.error(f"Error unloading model: {str(e)}")
    
    def get_health_status(self) -> dict:
        """
        Get health status of the ASR backend.
        
        Returns:
            Dictionary with health information
        """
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
        """
        Preprocess audio data for PyThaiASR model.
        
        Args:
            audio_data: Raw audio data
            sample_rate: Original sample rate
            
        Returns:
            Preprocessed audio data at 16kHz
        """
        # Convert to float32 if needed
        if audio_data.dtype != np.float32:
            audio_data = audio_data.astype(np.float32)
            
        # Normalize audio to [-1, 1] range
        if np.max(np.abs(audio_data)) > 1.0:
            audio_data = audio_data / np.max(np.abs(audio_data))
            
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
    
    def _estimate_model_size(self) -> float:
        """
        Estimate model size in MB.
        
        Returns:
            Estimated model size in MB
        """
        if self.model is None:
            return 0.0
            
        try:
            # Count parameters
            total_params = sum(p.numel() for p in self.model.parameters())
            # Estimate size (4 bytes per float32 parameter)
            size_bytes = total_params * 4
            size_mb = size_bytes / (1024 * 1024)
            return size_mb
        except Exception:
            return 500.0  # Default estimate for PyThaiASR