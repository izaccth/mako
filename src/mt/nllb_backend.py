"""NLLB-200 backend implementation for multilingual machine translation."""

import time
import logging
from typing import List, Tuple, Optional, Dict, Any
from pathlib import Path
from datetime import datetime

try:
    import torch
    from transformers import NllbTokenizer, M2M100ForConditionalGeneration
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False

from src.mt.interfaces import IMTBackend
from src.audio.data_models import ASRResult, TranslationResult
from src.models.data_models import ModelMetadata, ModelType, DeviceType


logger = logging.getLogger(__name__)


class NLLBBackend(IMTBackend):
    """NLLB-200 backend with Meta's NLLB-200 600M model for multilingual translation."""
    
    # Language code mappings for NLLB-200 (using FLORES-200 codes)
    LANGUAGE_MAPPINGS = {
        "th": "tha_Thai",
        "en": "eng_Latn",
        "zh": "zho_Hans",
        "ja": "jpn_Jpan",
        "ko": "kor_Hang",
        "vi": "vie_Latn",
        "id": "ind_Latn",
        "ms": "zsm_Latn",
        "tl": "tgl_Latn",
        "hi": "hin_Deva",
        "ar": "arb_Arab",
        "fr": "fra_Latn",
        "de": "deu_Latn",
        "es": "spa_Latn",
        "pt": "por_Latn",
        "ru": "rus_Cyrl",
    }
    
    # Model name
    MODEL_NAME = "facebook/nllb-200-distilled-600M"
    
    def __init__(self):
        """Initialize NLLB-200 backend."""
        if not TRANSFORMERS_AVAILABLE:
            raise ImportError(
                "transformers and torch are required for NLLB-200 backend. "
                "Install with: uv add torch transformers"
            )
        
        self._model: Optional[M2M100ForConditionalGeneration] = None
        self._tokenizer: Optional[NllbTokenizer] = None
        self._current_model_name: Optional[str] = None
        self._source_lang: Optional[str] = None
        self._target_lang: Optional[str] = None
        self._device: str = "cpu"
        self._model_metadata: Optional[ModelMetadata] = None
        self._load_time: Optional[datetime] = None
        
        # Performance tracking
        self._translation_count = 0
        self._total_processing_time = 0.0
        self._error_count = 0
        self._last_error: Optional[str] = None
    
    def load_model(self, model_name: str, source_lang: str, target_lang: str, device: str = "auto") -> bool:
        """
        Load NLLB-200 model for specified language pair.
        
        Args:
            model_name: Name of the model (will use NLLB-200 600M)
            source_lang: Source language code
            target_lang: Target language code
            device: Target device ('cuda', 'cpu', 'auto')
            
        Returns:
            True if model loaded successfully, False otherwise
        """
        try:
            # Validate language pair
            if source_lang not in self.LANGUAGE_MAPPINGS:
                logger.error(f"Unsupported source language: {source_lang}")
                return False
            
            if target_lang not in self.LANGUAGE_MAPPINGS:
                logger.error(f"Unsupported target language: {target_lang}")
                return False
            
            # Determine device
            if device == "auto":
                device = "cuda" if torch.cuda.is_available() else "cpu"
            elif device == "cuda" and not torch.cuda.is_available():
                logger.warning("CUDA requested but not available, falling back to CPU")
                device = "cpu"
            
            # Check if model is already loaded
            if (self._model is not None and 
                self._current_model_name == self.MODEL_NAME and 
                self._source_lang == source_lang and
                self._target_lang == target_lang and
                self._device == device):
                logger.info(f"Model {self.MODEL_NAME} already loaded for {source_lang}->{target_lang} on {device}")
                return True
            
            # Unload existing model if any
            if self._model is not None:
                self.unload_model()
            
            logger.info(f"Loading NLLB-200 model: {self.MODEL_NAME} for {source_lang}->{target_lang} on {device}")
            start_time = time.time()
            
            # Load tokenizer and model
            self._tokenizer = NllbTokenizer.from_pretrained(self.MODEL_NAME)
            self._model = M2M100ForConditionalGeneration.from_pretrained(self.MODEL_NAME)
            
            # Move to device
            self._model = self._model.to(device)
            self._device = device
            
            # Store model info
            self._current_model_name = self.MODEL_NAME
            self._source_lang = source_lang
            self._target_lang = target_lang
            self._load_time = datetime.now()
            
            # Create metadata
            model_size_mb = self._estimate_model_size()
            self._model_metadata = ModelMetadata(
                name=self.MODEL_NAME,
                model_type=ModelType.MT,
                version="1.0",
                size_mb=model_size_mb,
                supported_languages=list(self.LANGUAGE_MAPPINGS.keys()),
                device_requirements=[DeviceType.CPU, DeviceType.CUDA],
                model_path=Path("~/.cache/huggingface/transformers"),
                description=f"NLLB-200 600M multilingual translation model"
            )
            
            load_time = time.time() - start_time
            logger.info(f"Model loaded successfully in {load_time:.2f}s")
            
            return True
            
        except Exception as e:
            error_msg = f"Failed to load NLLB-200 model: {str(e)}"
            logger.error(error_msg)
            self._last_error = error_msg
            self._error_count += 1
            return False
    
    def translate(self, text: str) -> TranslationResult:
        """
        Translate text from source to target language.
        
        Args:
            text: Text to translate
            
        Returns:
            TranslationResult with translation and metadata
        """
        if not self.is_model_loaded():
            raise RuntimeError("No model loaded. Call load_model() first.")
        
        if not text.strip():
            return TranslationResult(
                source_text="[EMPTY]",
                target_text="[EMPTY]",
                source_lang=self._source_lang,
                target_lang=self._target_lang,
                confidence=0.0,
                processing_time_ms=0,
                model_used=self._current_model_name,
                alternatives=[]
            )
        
        try:
            start_time = time.time()
            
            # Get FLORES-200 language codes
            source_lang_code = self.LANGUAGE_MAPPINGS[self._source_lang]
            target_lang_code = self.LANGUAGE_MAPPINGS[self._target_lang]
            
            # Set source language
            self._tokenizer.src_lang = source_lang_code
            
            # Tokenize input
            inputs = self._tokenizer(text, return_tensors="pt", padding=True, truncation=True)
            inputs = {k: v.to(self._device) for k, v in inputs.items()}
            
            # Generate translation
            with torch.no_grad():
                generated_tokens = self._model.generate(
                    **inputs,
                    forced_bos_token_id=self._tokenizer.lang_code_to_id[target_lang_code],
                    max_length=512,
                    num_beams=4,
                    early_stopping=True,
                    return_dict_in_generate=True,
                    output_scores=True
                )
            
            # Decode translation
            translated_text = self._tokenizer.batch_decode(
                generated_tokens.sequences, 
                skip_special_tokens=True
            )[0]
            
            # Calculate confidence from generation scores
            confidence = self._calculate_confidence(generated_tokens.scores)
            
            processing_time_ms = int((time.time() - start_time) * 1000)
            
            # Update statistics
            self._translation_count += 1
            self._total_processing_time += processing_time_ms
            
            # Generate alternatives (simplified)
            alternatives = self._generate_alternatives(text, generated_tokens)
            
            return TranslationResult(
                source_text=text,
                target_text=translated_text,
                source_lang=self._source_lang,
                target_lang=self._target_lang,
                confidence=confidence,
                processing_time_ms=processing_time_ms,
                model_used=self._current_model_name,
                alternatives=alternatives
            )
            
        except Exception as e:
            error_msg = f"Translation failed: {str(e)}"
            logger.error(error_msg)
            self._last_error = error_msg
            self._error_count += 1
            
            return TranslationResult(
                source_text=text,
                target_text="[ERROR]",
                source_lang=self._source_lang,
                target_lang=self._target_lang,
                confidence=0.0,
                processing_time_ms=0,
                model_used=self._current_model_name,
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
        Translate multiple texts in batch with optimized processing.
        
        Args:
            texts: List of texts to translate
            
        Returns:
            List of TranslationResult objects
        """
        if not self.is_model_loaded():
            raise RuntimeError("No model loaded. Call load_model() first.")
        
        if not texts:
            return []
        
        start_time = time.time()
        results = []
        
        try:
            # Filter out empty texts
            non_empty_texts = []
            text_indices = []
            
            for i, text in enumerate(texts):
                if text.strip():
                    non_empty_texts.append(text)
                    text_indices.append(i)
            
            # Process non-empty texts in optimized batches
            if non_empty_texts:
                optimal_batch_size = self._calculate_optimal_batch_size(len(non_empty_texts))
                non_empty_results = []
                
                for i in range(0, len(non_empty_texts), optimal_batch_size):
                    batch = non_empty_texts[i:i + optimal_batch_size]
                    batch_results = self._process_batch_optimized(batch)
                    non_empty_results.extend(batch_results)
            else:
                non_empty_results = []
            
            # Reconstruct full results list
            result_iter = iter(non_empty_results)
            for i, text in enumerate(texts):
                if text.strip():
                    results.append(next(result_iter))
                else:
                    results.append(TranslationResult(
                        source_text="[EMPTY]",
                        target_text="[EMPTY]",
                        source_lang=self._source_lang,
                        target_lang=self._target_lang,
                        confidence=0.0,
                        processing_time_ms=0,
                        model_used=self._current_model_name,
                        alternatives=[]
                    ))
                    
        except Exception as e:
            logger.error(f"Batch translation failed: {str(e)}")
            # Fallback to individual processing
            for text in texts:
                try:
                    result = self.translate(text)
                    results.append(result)
                except Exception:
                    results.append(TranslationResult(
                        source_text=text,
                        target_text="[ERROR]",
                        source_lang=self._source_lang,
                        target_lang=self._target_lang,
                        confidence=0.0,
                        processing_time_ms=0,
                        model_used=self._current_model_name,
                        alternatives=[]
                    ))
        
        total_time = time.time() - start_time
        logger.info(f"NLLB-200 batch translation: {len(texts)} texts in {total_time:.2f}s")
        
        return results
    
    def _calculate_optimal_batch_size(self, total_texts: int) -> int:
        """Calculate optimal batch size for NLLB-200."""
        base_batch_size = 4  # NLLB-200 is the largest model, use smallest batches
        
        if self._device == "cuda":
            try:
                gpu_memory_free = torch.cuda.get_device_properties(0).total_memory - torch.cuda.memory_allocated()
                gpu_memory_free_gb = gpu_memory_free / (1024**3)
                
                if gpu_memory_free_gb > 8:
                    base_batch_size = 8
                elif gpu_memory_free_gb > 6:
                    base_batch_size = 6
                else:
                    base_batch_size = 3
            except Exception:
                base_batch_size = 3
        else:
            base_batch_size = 1  # CPU processing - single item batches
        
        return min(base_batch_size, total_texts)
    
    def _process_batch_optimized(self, batch: List[str]) -> List[TranslationResult]:
        """Process a batch of texts with optimized inference."""
        if len(batch) == 1:
            return [self.translate(batch[0])]
        
        batch_start_time = time.time()
        results = []
        
        try:
            # Get FLORES-200 language codes
            source_lang_code = self.LANGUAGE_MAPPINGS[self._source_lang]
            target_lang_code = self.LANGUAGE_MAPPINGS[self._target_lang]
            
            # Set source language
            self._tokenizer.src_lang = source_lang_code
            
            # Tokenize all inputs in batch
            inputs = self._tokenizer(
                batch, 
                return_tensors="pt", 
                padding=True, 
                truncation=True,
                max_length=512
            )
            inputs = {k: v.to(self._device) for k, v in inputs.items()}
            
            # Generate translations in batch
            with torch.no_grad():
                generated_tokens = self._model.generate(
                    **inputs,
                    forced_bos_token_id=self._tokenizer.lang_code_to_id[target_lang_code],
                    max_length=512,
                    num_beams=2,  # Very reduced beams for NLLB batch processing
                    early_stopping=True,
                    return_dict_in_generate=True,
                    output_scores=True,
                    pad_token_id=self._tokenizer.pad_token_id
                )
            
            # Decode all translations
            translated_texts = self._tokenizer.batch_decode(
                generated_tokens.sequences, 
                skip_special_tokens=True
            )
            
            # Calculate confidence for each translation
            confidences = []
            if hasattr(generated_tokens, 'scores') and generated_tokens.scores:
                for i in range(len(batch)):
                    confidence = self._calculate_confidence(generated_tokens.scores)
                    confidences.append(confidence)
            else:
                confidences = [0.8] * len(batch)
            
            # Create results
            processing_time_ms = int((time.time() - batch_start_time) * 1000)
            per_text_time = processing_time_ms // len(batch)
            
            for i, (source_text, translated_text, confidence) in enumerate(zip(batch, translated_texts, confidences)):
                alternatives = self._generate_batch_alternatives(source_text, generated_tokens, i)
                
                results.append(TranslationResult(
                    source_text=source_text,
                    target_text=translated_text,
                    source_lang=self._source_lang,
                    target_lang=self._target_lang,
                    confidence=confidence,
                    processing_time_ms=per_text_time,
                    model_used=self._current_model_name,
                    alternatives=alternatives
                ))
                
        except Exception as e:
            logger.error(f"Optimized batch processing failed: {str(e)}")
            # Fallback to individual processing
            for text in batch:
                try:
                    result = self.translate(text)
                    results.append(result)
                except Exception:
                    results.append(TranslationResult(
                        source_text=text,
                        target_text="[ERROR]",
                        source_lang=self._source_lang,
                        target_lang=self._target_lang,
                        confidence=0.0,
                        processing_time_ms=0,
                        model_used=self._current_model_name,
                        alternatives=[]
                    ))
        
        return results
    
    def _generate_batch_alternatives(self, source_text: str, outputs: Any, index: int) -> List[str]:
        """Generate alternatives for batch processing (simplified)."""
        alternatives = []
        
        try:
            if hasattr(outputs, 'sequences') and len(outputs.sequences) > index + 1:
                alt_text = self._tokenizer.batch_decode(
                    [outputs.sequences[min(index + 1, len(outputs.sequences) - 1)]], 
                    skip_special_tokens=True
                )[0]
                if alt_text and alt_text != source_text:
                    alternatives.append(alt_text)
        except Exception as e:
            logger.warning(f"Failed to generate batch alternatives: {e}")
        
        return alternatives
    
    def get_supported_pairs(self) -> List[Tuple[str, str]]:
        """
        Get list of supported language pairs.
        
        Returns:
            List of (source_lang, target_lang) tuples
        """
        languages = list(self.LANGUAGE_MAPPINGS.keys())
        pairs = []
        for source in languages:
            for target in languages:
                if source != target:
                    pairs.append((source, target))
        return pairs
    
    def get_model_metadata(self) -> Optional[ModelMetadata]:
        """
        Get metadata about the loaded model.
        
        Returns:
            ModelMetadata with model details, None if no model loaded
        """
        return self._model_metadata
    
    def is_model_loaded(self) -> bool:
        """
        Check if model is currently loaded.
        
        Returns:
            True if model is loaded and ready
        """
        return (self._model is not None and 
                self._tokenizer is not None and 
                self._current_model_name is not None)
    
    def unload_model(self) -> None:
        """Unload the current model to free resources."""
        if self._model is not None:
            logger.info(f"Unloading model: {self._current_model_name}")
            
            # Move to CPU and delete to free GPU memory
            if self._device == "cuda":
                self._model = self._model.cpu()
                torch.cuda.empty_cache()
            
            del self._model
            del self._tokenizer
            
            self._model = None
            self._tokenizer = None
            self._current_model_name = None
            self._source_lang = None
            self._target_lang = None
            self._device = "cpu"
            self._model_metadata = None
            self._load_time = None
    
    def get_health_status(self) -> dict:
        """
        Get health status of the MT backend.
        
        Returns:
            Dictionary with health information
        """
        is_healthy = self.is_model_loaded() and self._error_count < 10
        
        avg_processing_time = (
            self._total_processing_time / self._translation_count 
            if self._translation_count > 0 else 0.0
        )
        
        return {
            "is_healthy": is_healthy,
            "model_loaded": self.is_model_loaded(),
            "current_model": self._current_model_name,
            "device": self._device,
            "source_lang": self._source_lang,
            "target_lang": self._target_lang,
            "translation_count": self._translation_count,
            "error_count": self._error_count,
            "last_error": self._last_error,
            "average_processing_time_ms": avg_processing_time,
            "load_time": self._load_time.isoformat() if self._load_time else None,
            "memory_usage_mb": self._estimate_memory_usage()
        }
    
    def _calculate_confidence(self, scores: Optional[tuple]) -> float:
        """
        Calculate confidence score from generation scores.
        
        Args:
            scores: Generation scores from model output
            
        Returns:
            Confidence score between 0.0 and 1.0
        """
        if scores is None or len(scores) == 0:
            return 0.8  # Default confidence
        
        try:
            # Use the average of softmax probabilities as confidence
            import torch.nn.functional as F
            
            # Get the first few scores and calculate average probability
            first_scores = scores[0] if len(scores) > 0 else None
            if first_scores is not None:
                probs = F.softmax(first_scores, dim=-1)
                max_probs = torch.max(probs, dim=-1)[0]
                confidence = float(torch.mean(max_probs))
                return min(max(confidence, 0.0), 1.0)
        except Exception as e:
            logger.warning(f"Failed to calculate confidence: {e}")
        
        return 0.8  # Default confidence
    
    def _generate_alternatives(self, text: str, outputs: Any) -> List[str]:
        """
        Generate alternative translations.
        
        Args:
            text: Original text
            outputs: Model outputs with beam search results
            
        Returns:
            List of alternative translations
        """
        alternatives = []
        
        try:
            # If we have multiple beams, decode them as alternatives
            if hasattr(outputs, 'sequences') and len(outputs.sequences) > 1:
                for i in range(1, min(4, len(outputs.sequences))):  # Up to 3 alternatives
                    alt_text = self._tokenizer.batch_decode(
                        [outputs.sequences[i]], 
                        skip_special_tokens=True
                    )[0]
                    if alt_text and alt_text not in alternatives:
                        alternatives.append(alt_text)
        except Exception as e:
            logger.warning(f"Failed to generate alternatives: {e}")
        
        return alternatives
    
    def _estimate_model_size(self) -> float:
        """
        Estimate model size in MB.
        
        Returns:
            Estimated model size in MB
        """
        if self._model is None:
            return 0.0
        
        try:
            param_count = sum(p.numel() for p in self._model.parameters())
            # Estimate 4 bytes per parameter (float32)
            size_bytes = param_count * 4
            size_mb = size_bytes / (1024 * 1024)
            return size_mb
        except Exception:
            # Default size estimate for NLLB-200 600M model
            return 2400.0
    
    def _estimate_memory_usage(self) -> float:
        """
        Estimate current memory usage in MB.
        
        Returns:
            Estimated memory usage in MB
        """
        if not self.is_model_loaded():
            return 0.0
        
        try:
            if self._device == "cuda" and torch.cuda.is_available():
                return torch.cuda.memory_allocated() / (1024 * 1024)
            else:
                # Estimate based on model size
                return self._estimate_model_size()
        except Exception:
            return self._estimate_model_size()