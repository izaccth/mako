"""Unit tests for NLLB-200 backend implementation."""

import pytest
import time
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from src.mt.nllb_backend import NLLBBackend
from src.audio.data_models import ASRResult, TranslationResult
from src.models.data_models import ModelMetadata, ModelType


class TestNLLBBackend:
    """Test cases for NLLB-200 backend."""
    
    @pytest.fixture
    def backend(self):
        """Create NLLB-200 backend instance."""
        with patch('src.mt.nllb_backend.TRANSFORMERS_AVAILABLE', True):
            with patch('src.mt.nllb_backend.torch') as mock_torch:
                mock_torch.cuda.is_available.return_value = True
                return NLLBBackend()
    
    @pytest.fixture
    def mock_model(self):
        """Create mock NLLB-200 model."""
        model = Mock()
        model.to.return_value = model
        model.cpu.return_value = model
        return model
    
    @pytest.fixture
    def mock_tokenizer(self):
        """Create mock NLLB-200 tokenizer."""
        tokenizer = Mock()
        tokenizer.return_value = {
            'input_ids': Mock(),
            'attention_mask': Mock()
        }
        tokenizer.batch_decode.return_value = ["Hello"]
        tokenizer.lang_code_to_id = {"eng_Latn": 256047, "tha_Thai": 256065}
        return tokenizer
    
    @pytest.fixture
    def mock_outputs(self):
        """Create mock model outputs."""
        outputs = Mock()
        outputs.sequences = [Mock(), Mock()]  # Multiple sequences for alternatives
        outputs.scores = [Mock()]
        return outputs
    
    @pytest.fixture
    def sample_asr_result(self):
        """Create sample ASR result."""
        return ASRResult(
            text="สวัสดี",
            confidence=0.95,
            language="th",
            processing_time_ms=800,
            model_used="test_asr"
        )
    
    def test_init_without_transformers(self):
        """Test initialization without transformers library."""
        with patch('src.mt.nllb_backend.TRANSFORMERS_AVAILABLE', False):
            with pytest.raises(ImportError, match="transformers and torch are required"):
                NLLBBackend()
    
    def test_init_with_transformers(self, backend):
        """Test successful initialization."""
        assert backend._model is None
        assert backend._tokenizer is None
        assert backend._current_model_name is None
        assert backend._source_lang is None
        assert backend._target_lang is None
        assert backend._device == "cpu"
        assert backend._translation_count == 0
        assert backend._error_count == 0
    
    def test_get_supported_pairs(self, backend):
        """Test getting supported language pairs."""
        pairs = backend.get_supported_pairs()
        
        assert ("th", "en") in pairs
        assert ("en", "th") in pairs
        assert ("zh", "ja") in pairs
        assert ("ar", "fr") in pairs
        assert len(pairs) > 20  # Should have many pairs
        
        # Ensure no self-pairs
        for source, target in pairs:
            assert source != target
    
    @patch('src.mt.nllb_backend.torch')
    @patch('src.mt.nllb_backend.NllbTokenizer')
    @patch('src.mt.nllb_backend.M2M100ForConditionalGeneration')
    def test_load_model_success(self, mock_model_class, mock_tokenizer_class, mock_torch, backend, mock_model, mock_tokenizer):
        """Test successful model loading."""
        # Setup mocks
        mock_torch.cuda.is_available.return_value = True
        mock_model_class.from_pretrained.return_value = mock_model
        mock_tokenizer_class.from_pretrained.return_value = mock_tokenizer
        
        # Test loading
        result = backend.load_model("nllb200", "th", "en", "cuda")
        
        assert result is True
        assert backend._current_model_name == "facebook/nllb-200-distilled-600M"
        assert backend._source_lang == "th"
        assert backend._target_lang == "en"
        assert backend._device == "cuda"
        assert backend.is_model_loaded()
        
        # Verify model was moved to device
        mock_model.to.assert_called_with("cuda")
    
    @patch('src.mt.nllb_backend.torch')
    @patch('src.mt.nllb_backend.NllbTokenizer')
    @patch('src.mt.nllb_backend.M2M100ForConditionalGeneration')
    def test_load_model_auto_device(self, mock_model_class, mock_tokenizer_class, mock_torch, backend, mock_model, mock_tokenizer):
        """Test model loading with auto device selection."""
        # Setup mocks
        mock_torch.cuda.is_available.return_value = False
        mock_model_class.from_pretrained.return_value = mock_model
        mock_tokenizer_class.from_pretrained.return_value = mock_tokenizer
        
        # Test loading with auto device
        result = backend.load_model("nllb200", "en", "th", "auto")
        
        assert result is True
        assert backend._device == "cpu"
        mock_model.to.assert_called_with("cpu")
    
    def test_load_model_unsupported_source_lang(self, backend):
        """Test loading model with unsupported source language."""
        result = backend.load_model("nllb200", "xyz", "en", "cpu")
        
        assert result is False
        assert not backend.is_model_loaded()
    
    def test_load_model_unsupported_target_lang(self, backend):
        """Test loading model with unsupported target language."""
        result = backend.load_model("nllb200", "th", "xyz", "cpu")
        
        assert result is False
        assert not backend.is_model_loaded()
    
    @patch('src.mt.nllb_backend.torch')
    @patch('src.mt.nllb_backend.NllbTokenizer')
    @patch('src.mt.nllb_backend.M2M100ForConditionalGeneration')
    def test_load_model_already_loaded(self, mock_model_class, mock_tokenizer_class, mock_torch, backend, mock_model, mock_tokenizer):
        """Test loading same model twice."""
        # Setup mocks
        mock_torch.cuda.is_available.return_value = True
        mock_model_class.from_pretrained.return_value = mock_model
        mock_tokenizer_class.from_pretrained.return_value = mock_tokenizer
        
        # Load model first time
        backend.load_model("nllb200", "th", "en", "cuda")
        
        # Reset mock call counts
        mock_model_class.from_pretrained.reset_mock()
        mock_tokenizer_class.from_pretrained.reset_mock()
        
        # Load same model again
        result = backend.load_model("nllb200", "th", "en", "cuda")
        
        assert result is True
        # Should not load again
        mock_model_class.from_pretrained.assert_not_called()
        mock_tokenizer_class.from_pretrained.assert_not_called()
    
    @patch('src.mt.nllb_backend.NllbTokenizer')
    @patch('src.mt.nllb_backend.M2M100ForConditionalGeneration')
    def test_load_model_exception(self, mock_model_class, mock_tokenizer_class, backend):
        """Test model loading with exception."""
        # Setup mock to raise exception
        mock_model_class.from_pretrained.side_effect = Exception("Model not found")
        
        result = backend.load_model("nllb200", "th", "en", "cpu")
        
        assert result is False
        assert not backend.is_model_loaded()
        assert backend._error_count == 1
        assert "Model not found" in backend._last_error
    
    def test_translate_no_model(self, backend):
        """Test translation without loaded model."""
        with pytest.raises(RuntimeError, match="No model loaded"):
            backend.translate("Hello")
    
    @patch('src.mt.nllb_backend.torch')
    def test_translate_empty_text(self, mock_torch, backend):
        """Test translation with empty text."""
        # Setup backend as if model is loaded
        backend._model = Mock()
        backend._tokenizer = Mock()
        backend._current_model_name = "facebook/nllb-200-distilled-600M"
        backend._source_lang = "en"
        backend._target_lang = "th"
        
        result = backend.translate("")
        
        assert isinstance(result, TranslationResult)
        assert result.source_text == "[EMPTY]"
        assert result.target_text == "[EMPTY]"
        assert result.confidence == 0.0
        assert result.processing_time_ms == 0
    
    @patch('src.mt.nllb_backend.torch')
    @patch('src.mt.nllb_backend.time')
    def test_translate_success(self, mock_time, mock_torch, backend, mock_outputs):
        """Test successful translation."""
        # Setup time mock
        mock_time.time.side_effect = [0.0, 0.6]  # 600ms processing time
        
        # Setup backend
        backend._model = Mock()
        backend._tokenizer = Mock()
        backend._current_model_name = "facebook/nllb-200-distilled-600M"
        backend._source_lang = "en"
        backend._target_lang = "th"
        backend._device = "cpu"
        
        # Setup tokenizer mock
        backend._tokenizer.return_value = {
            'input_ids': Mock(),
            'attention_mask': Mock()
        }
        backend._tokenizer.batch_decode.return_value = ["สวัสดี"]
        backend._tokenizer.lang_code_to_id = {"tha_Thai": 256065}
        
        # Setup model mock
        backend._model.generate.return_value = mock_outputs
        
        # Mock confidence calculation
        with patch.object(backend, '_calculate_confidence', return_value=0.92):
            with patch.object(backend, '_generate_alternatives', return_value=["สวัสดีครับ"]):
                result = backend.translate("Hello")
        
        assert isinstance(result, TranslationResult)
        assert result.source_text == "Hello"
        assert result.target_text == "สวัสดี"
        assert result.source_lang == "en"
        assert result.target_lang == "th"
        assert result.confidence == 0.92
        assert result.processing_time_ms == 600
        assert result.model_used == "facebook/nllb-200-distilled-600M"
        assert "สวัสดีครับ" in result.alternatives
        
        # Check statistics updated
        assert backend._translation_count == 1
        assert backend._total_processing_time == 600
    
    @patch('src.mt.nllb_backend.torch')
    def test_translate_exception(self, mock_torch, backend):
        """Test translation with exception."""
        # Setup backend
        backend._model = Mock()
        backend._tokenizer = Mock()
        backend._current_model_name = "facebook/nllb-200-distilled-600M"
        backend._source_lang = "en"
        backend._target_lang = "th"
        
        # Setup tokenizer to raise exception
        backend._tokenizer.side_effect = Exception("Tokenization failed")
        
        result = backend.translate("Hello")
        
        assert isinstance(result, TranslationResult)
        assert result.source_text == "Hello"
        assert result.target_text == "[ERROR]"
        assert result.confidence == 0.0
        assert result.processing_time_ms == 0
        assert backend._error_count == 1
        assert "Tokenization failed" in backend._last_error
    
    def test_translate_from_asr(self, backend, sample_asr_result):
        """Test translation from ASR result."""
        with patch.object(backend, 'translate') as mock_translate:
            mock_translate.return_value = TranslationResult(
                source_text="สวัสดี",
                target_text="Hello",
                source_lang="th",
                target_lang="en",
                confidence=0.9,
                processing_time_ms=300,
                model_used="facebook/nllb-200-distilled-600M"
            )
            
            result = backend.translate_from_asr(sample_asr_result)
            
            mock_translate.assert_called_once_with("สวัสดี")
            assert result.source_text == "สวัสดี"
            assert result.target_text == "Hello"
    
    def test_translate_batch(self, backend):
        """Test batch translation."""
        # Setup backend as if model is loaded
        backend._model = Mock()
        backend._tokenizer = Mock()
        backend._current_model_name = "facebook/nllb-200-distilled-600M"
        
        texts = ["Hello", "Goodbye"]
        
        with patch.object(backend, 'translate') as mock_translate:
            mock_translate.side_effect = [
                TranslationResult(
                    source_text="Hello",
                    target_text="สวัสดี",
                    source_lang="en",
                    target_lang="th",
                    confidence=0.9,
                    processing_time_ms=300,
                    model_used="facebook/nllb-200-distilled-600M"
                ),
                TranslationResult(
                    source_text="Goodbye",
                    target_text="ลาก่อน",
                    source_lang="en",
                    target_lang="th",
                    confidence=0.85,
                    processing_time_ms=250,
                    model_used="facebook/nllb-200-distilled-600M"
                )
            ]
            
            results = backend.translate_batch(texts)
            
            assert len(results) == 2
            assert results[0].target_text == "สวัสดี"
            assert results[1].target_text == "ลาก่อน"
    
    def test_get_model_metadata_no_model(self, backend):
        """Test getting metadata when no model is loaded."""
        metadata = backend.get_model_metadata()
        assert metadata is None
    
    @patch('src.mt.nllb_backend.torch')
    @patch('src.mt.nllb_backend.NllbTokenizer')
    @patch('src.mt.nllb_backend.M2M100ForConditionalGeneration')
    def test_get_model_metadata_with_model(self, mock_model_class, mock_tokenizer_class, mock_torch, backend, mock_model, mock_tokenizer):
        """Test getting metadata when model is loaded."""
        # Setup mocks
        mock_torch.cuda.is_available.return_value = False
        mock_model_class.from_pretrained.return_value = mock_model
        mock_tokenizer_class.from_pretrained.return_value = mock_tokenizer
        
        # Load model
        backend.load_model("nllb200", "th", "en", "cpu")
        
        metadata = backend.get_model_metadata()
        
        assert metadata is not None
        assert metadata.name == "facebook/nllb-200-distilled-600M"
        assert metadata.model_type == ModelType.MT
        assert "th" in metadata.supported_languages
        assert "en" in metadata.supported_languages
        assert "ar" in metadata.supported_languages  # NLLB supports more languages
    
    def test_is_model_loaded_false(self, backend):
        """Test is_model_loaded when no model is loaded."""
        assert not backend.is_model_loaded()
    
    def test_is_model_loaded_true(self, backend):
        """Test is_model_loaded when model is loaded."""
        # Setup backend as if model is loaded
        backend._model = Mock()
        backend._tokenizer = Mock()
        backend._current_model_name = "facebook/nllb-200-distilled-600M"
        
        assert backend.is_model_loaded()
    
    @patch('src.mt.nllb_backend.torch')
    def test_unload_model(self, mock_torch, backend):
        """Test model unloading."""
        # Setup backend as if model is loaded on CUDA
        backend._model = Mock()
        backend._tokenizer = Mock()
        backend._current_model_name = "facebook/nllb-200-distilled-600M"
        backend._device = "cuda"
        backend._source_lang = "en"
        backend._target_lang = "th"
        
        backend.unload_model()
        
        assert backend._model is None
        assert backend._tokenizer is None
        assert backend._current_model_name is None
        assert backend._source_lang is None
        assert backend._target_lang is None
        assert backend._device == "cpu"
        
        # Verify CUDA cache was cleared
        mock_torch.cuda.empty_cache.assert_called_once()
    
    def test_get_health_status_no_model(self, backend):
        """Test health status when no model is loaded."""
        status = backend.get_health_status()
        
        assert not status["is_healthy"]
        assert not status["model_loaded"]
        assert status["current_model"] is None
        assert status["translation_count"] == 0
        assert status["error_count"] == 0
    
    def test_get_health_status_with_model(self, backend):
        """Test health status when model is loaded."""
        # Setup backend as if model is loaded
        backend._model = Mock()
        backend._tokenizer = Mock()
        backend._current_model_name = "facebook/nllb-200-distilled-600M"
        backend._source_lang = "en"
        backend._target_lang = "th"
        backend._device = "cpu"
        backend._translation_count = 3
        backend._total_processing_time = 1800
        backend._load_time = datetime.now()
        
        status = backend.get_health_status()
        
        assert status["is_healthy"]
        assert status["model_loaded"]
        assert status["current_model"] == "facebook/nllb-200-distilled-600M"
        assert status["source_lang"] == "en"
        assert status["target_lang"] == "th"
        assert status["device"] == "cpu"
        assert status["translation_count"] == 3
        assert status["average_processing_time_ms"] == 600.0
    
    def test_estimate_model_size_no_model(self, backend):
        """Test model size estimation with no model."""
        size = backend._estimate_model_size()
        assert size == 0.0
    
    def test_estimate_model_size_with_model(self, backend):
        """Test model size estimation with model."""
        # Setup mock model with parameters
        param1 = Mock()
        param1.numel.return_value = 1000
        param2 = Mock()
        param2.numel.return_value = 2000
        
        backend._model = Mock()
        backend._model.parameters.return_value = [param1, param2]
        
        size = backend._estimate_model_size()
        
        # 3000 parameters * 4 bytes / (1024 * 1024) = ~0.011 MB
        assert size > 0
        assert size < 1  # Should be small for this test


# Integration test data for NLLB-200
NLLB_TEST_PAIRS = [
    ("th", "en", "สวัสดี", "Hello"),
    ("en", "th", "Hello", "สวัสดี"),
    ("ar", "en", "مرحبا", "Hello"),
    ("en", "ar", "Hello", "مرحبا"),
    ("fr", "en", "Bonjour", "Hello"),
    ("de", "en", "Hallo", "Hello"),
]


class TestNLLBBackendIntegration:
    """Integration tests for NLLB-200 backend with sample data."""
    
    @pytest.fixture
    def backend_with_mock_model(self):
        """Create backend with mocked model for integration testing."""
        backend = NLLBBackend()
        
        # Mock the model loading
        backend._model = Mock()
        backend._tokenizer = Mock()
        backend._current_model_name = "facebook/nllb-200-distilled-600M"
        backend._device = "cpu"
        backend._model_metadata = Mock()
        
        return backend
    
    @pytest.mark.parametrize("source_lang,target_lang,source_text,expected_text", NLLB_TEST_PAIRS)
    def test_multilingual_translation(self, backend_with_mock_model, source_lang, target_lang, source_text, expected_text):
        """Test multilingual translation with sample pairs."""
        # Setup backend for specific language pair
        backend_with_mock_model._source_lang = source_lang
        backend_with_mock_model._target_lang = target_lang
        
        # Setup mock to return expected translation
        backend_with_mock_model._tokenizer.return_value = {'input_ids': Mock(), 'attention_mask': Mock()}
        backend_with_mock_model._tokenizer.batch_decode.return_value = [expected_text]
        # Mock all possible language codes
        backend_with_mock_model._tokenizer.lang_code_to_id = {
            "eng_Latn": 256047, 
            "tha_Thai": 256065,
            "arb_Arab": 256003,
            "fra_Latn": 256057,
            "deu_Latn": 256047
        }
        
        mock_outputs = Mock()
        mock_outputs.sequences = [Mock()]
        mock_outputs.scores = [Mock()]
        backend_with_mock_model._model.generate.return_value = mock_outputs
        
        with patch.object(backend_with_mock_model, '_calculate_confidence', return_value=0.9):
            result = backend_with_mock_model.translate(source_text)
        
        assert result.source_text == source_text
        assert result.target_text == expected_text
        assert result.source_lang == source_lang
        assert result.target_lang == target_lang
        assert result.confidence > 0.0
        assert result.processing_time_ms >= 0