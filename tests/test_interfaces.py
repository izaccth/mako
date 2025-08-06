"""Tests for ASR and MT interfaces."""

import pytest
import numpy as np
from abc import ABC

from src.asr.interfaces import IASRBackend, ASRResult, ModelInfo
from src.mt.interfaces import IMTBackend, TranslationResult


class TestASRInterfaces:
    """Test ASR interface definitions."""
    
    def test_asr_result_creation(self):
        """Test ASRResult dataclass creation."""
        result = ASRResult(
            text="สวัสดี",
            confidence=0.95,
            language="th",
            processing_time_ms=800,
            model_used="pythaiASR",
            alternatives=["สวัสดีครับ", "สวัสดีค่ะ"]
        )
        
        assert result.text == "สวัสดี"
        assert result.confidence == 0.95
        assert result.language == "th"
        assert result.processing_time_ms == 800
        assert result.model_used == "pythaiASR"
        assert len(result.alternatives) == 2
    
    def test_model_info_creation(self):
        """Test ModelInfo dataclass creation."""
        info = ModelInfo(
            name="pythaiASR",
            version="1.0.0",
            size_mb=500.0,
            supported_languages=["th", "en"],
            device="cuda"
        )
        
        assert info.name == "pythaiASR"
        assert info.version == "1.0.0"
        assert info.size_mb == 500.0
        assert "th" in info.supported_languages
        assert info.device == "cuda"
    
    def test_asr_backend_interface(self):
        """Test that IASRBackend is properly defined as abstract."""
        assert issubclass(IASRBackend, ABC)
        
        # Test that we can't instantiate the interface directly
        with pytest.raises(TypeError):
            IASRBackend()
    
    def test_asr_backend_methods(self):
        """Test that IASRBackend has required abstract methods."""
        required_methods = [
            'load_model',
            'transcribe',
            'get_supported_languages',
            'get_model_info',
            'is_model_loaded',
            'unload_model'
        ]
        
        for method_name in required_methods:
            assert hasattr(IASRBackend, method_name)
            method = getattr(IASRBackend, method_name)
            assert getattr(method, '__isabstractmethod__', False)


class TestMTInterfaces:
    """Test MT interface definitions."""
    
    def test_translation_result_creation(self):
        """Test TranslationResult dataclass creation."""
        result = TranslationResult(
            source_text="สวัสดี",
            target_text="Hello",
            source_lang="th",
            target_lang="en",
            confidence=0.92,
            processing_time_ms=300,
            model_used="marianmt_opus",
            alternatives=["Hi", "Greetings"]
        )
        
        assert result.source_text == "สวัสดี"
        assert result.target_text == "Hello"
        assert result.source_lang == "th"
        assert result.target_lang == "en"
        assert result.confidence == 0.92
        assert result.processing_time_ms == 300
        assert result.model_used == "marianmt_opus"
        assert len(result.alternatives) == 2
    
    def test_mt_backend_interface(self):
        """Test that IMTBackend is properly defined as abstract."""
        assert issubclass(IMTBackend, ABC)
        
        # Test that we can't instantiate the interface directly
        with pytest.raises(TypeError):
            IMTBackend()
    
    def test_mt_backend_methods(self):
        """Test that IMTBackend has required abstract methods."""
        required_methods = [
            'load_model',
            'translate',
            'get_supported_pairs',
            'get_model_info',
            'is_model_loaded',
            'unload_model'
        ]
        
        for method_name in required_methods:
            assert hasattr(IMTBackend, method_name)
            method = getattr(IMTBackend, method_name)
            assert getattr(method, '__isabstractmethod__', False)


class MockASRBackend(IASRBackend):
    """Mock ASR backend for testing interface implementation."""
    
    def __init__(self):
        self._model_loaded = False
        self._model_info = None
    
    def load_model(self, model_path: str, device: str) -> bool:
        self._model_loaded = True
        self._model_info = ModelInfo(
            name="mock_asr",
            version="1.0.0",
            size_mb=100.0,
            supported_languages=["th", "en"],
            device=device
        )
        return True
    
    def transcribe(self, audio: np.ndarray) -> ASRResult:
        if not self._model_loaded:
            raise RuntimeError("Model not loaded")
        
        return ASRResult(
            text="mock transcription",
            confidence=0.9,
            language="th",
            processing_time_ms=500,
            model_used="mock_asr"
        )
    
    def get_supported_languages(self) -> list:
        return ["th", "en"]
    
    def get_model_info(self) -> ModelInfo:
        if not self._model_info:
            raise RuntimeError("Model not loaded")
        return self._model_info
    
    def is_model_loaded(self) -> bool:
        return self._model_loaded
    
    def unload_model(self) -> None:
        self._model_loaded = False
        self._model_info = None


class MockMTBackend(IMTBackend):
    """Mock MT backend for testing interface implementation."""
    
    def __init__(self):
        self._model_loaded = False
        self._model_info = None
        self._source_lang = None
        self._target_lang = None
    
    def load_model(self, source_lang: str, target_lang: str, device: str) -> bool:
        self._model_loaded = True
        self._source_lang = source_lang
        self._target_lang = target_lang
        self._model_info = ModelInfo(
            name="mock_mt",
            version="1.0.0",
            size_mb=200.0,
            supported_languages=[("th", "en"), ("en", "th")],
            device=device
        )
        return True
    
    def translate(self, text: str) -> TranslationResult:
        if not self._model_loaded:
            raise RuntimeError("Model not loaded")
        
        return TranslationResult(
            source_text=text,
            target_text="mock translation",
            source_lang=self._source_lang,
            target_lang=self._target_lang,
            confidence=0.85,
            processing_time_ms=200,
            model_used="mock_mt"
        )
    
    def get_supported_pairs(self) -> list:
        return [("th", "en"), ("en", "th")]
    
    def get_model_info(self) -> ModelInfo:
        if not self._model_info:
            raise RuntimeError("Model not loaded")
        return self._model_info
    
    def is_model_loaded(self) -> bool:
        return self._model_loaded
    
    def unload_model(self) -> None:
        self._model_loaded = False
        self._model_info = None
        self._source_lang = None
        self._target_lang = None


class TestMockImplementations:
    """Test mock implementations of interfaces."""
    
    def test_mock_asr_backend(self):
        """Test mock ASR backend implementation."""
        backend = MockASRBackend()
        
        # Test initial state
        assert not backend.is_model_loaded()
        
        # Test model loading
        assert backend.load_model("/mock/path", "cpu")
        assert backend.is_model_loaded()
        
        # Test model info
        info = backend.get_model_info()
        assert info.name == "mock_asr"
        assert info.device == "cpu"
        
        # Test transcription
        audio = np.random.rand(16000)  # 1 second of mock audio
        result = backend.transcribe(audio)
        assert result.text == "mock transcription"
        assert result.confidence == 0.9
        
        # Test supported languages
        languages = backend.get_supported_languages()
        assert "th" in languages
        assert "en" in languages
        
        # Test model unloading
        backend.unload_model()
        assert not backend.is_model_loaded()
    
    def test_mock_mt_backend(self):
        """Test mock MT backend implementation."""
        backend = MockMTBackend()
        
        # Test initial state
        assert not backend.is_model_loaded()
        
        # Test model loading
        assert backend.load_model("th", "en", "cuda")
        assert backend.is_model_loaded()
        
        # Test model info
        info = backend.get_model_info()
        assert info.name == "mock_mt"
        assert info.device == "cuda"
        
        # Test translation
        result = backend.translate("สวัสดี")
        assert result.source_text == "สวัสดี"
        assert result.target_text == "mock translation"
        assert result.source_lang == "th"
        assert result.target_lang == "en"
        
        # Test supported pairs
        pairs = backend.get_supported_pairs()
        assert ("th", "en") in pairs
        assert ("en", "th") in pairs
        
        # Test model unloading
        backend.unload_model()
        assert not backend.is_model_loaded()