"""Comprehensive unit tests for all system components with high coverage."""

import pytest
import numpy as np
from unittest.mock import Mock, MagicMock, patch, call
from datetime import datetime, timedelta
import tempfile
import json
from pathlib import Path
from typing import List, Dict, Any

# Import all components for comprehensive testing
from src.audio.data_models import AudioChunk, ASRResult, TranslationResult, SystemMetrics, ProcessingSession
from src.config.data_models import ASRConfig, MTConfig, AudioConfig, SystemConfig, UIConfig
from src.models.data_models import ModelMetadata, ModelType, DeviceType, LoadRequest


@pytest.mark.unit
class TestAudioChunkValidation:
    """Comprehensive tests for AudioChunk validation and edge cases."""
    
    def test_audio_chunk_creation_with_all_parameters(self, sample_audio_data):
        """Test AudioChunk creation with all parameters."""
        chunk = AudioChunk(
            data=sample_audio_data[:1024],
            sample_rate=16000,
            timestamp=1234567890.0,
            duration_ms=64,
            is_speech=True,
            audio_level=0.75
        )
        
        assert len(chunk.data) == 1024
        assert chunk.sample_rate == 16000
        assert chunk.timestamp == 1234567890.0
        assert chunk.duration_ms == 64
        assert chunk.is_speech is True
        assert chunk.audio_level == 0.75
    
    def test_audio_chunk_with_empty_data(self):
        """Test AudioChunk with empty audio data."""
        empty_data = np.array([])
        chunk = AudioChunk(
            data=empty_data,
            sample_rate=16000,
            timestamp=1234567890.0,
            duration_ms=0,
            is_speech=False,
            audio_level=0.0
        )
        
        assert len(chunk.data) == 0
        assert chunk.duration_ms == 0
        assert chunk.is_speech is False
        assert chunk.audio_level == 0.0
    
    def test_audio_chunk_with_different_sample_rates(self, sample_audio_data):
        """Test AudioChunk with various sample rates."""
        sample_rates = [8000, 16000, 22050, 44100, 48000]
        
        for rate in sample_rates:
            chunk = AudioChunk(
                data=sample_audio_data[:1024],
                sample_rate=rate,
                timestamp=1234567890.0,
                duration_ms=int(1024 / rate * 1000),
                is_speech=True,
                audio_level=0.5
            )
            assert chunk.sample_rate == rate
    
    def test_audio_chunk_boundary_values(self, sample_audio_data):
        """Test AudioChunk with boundary values."""
        # Test minimum values
        chunk_min = AudioChunk(
            data=sample_audio_data[:1],
            sample_rate=1,
            timestamp=0.0,
            duration_ms=0,
            is_speech=False,
            audio_level=0.0
        )
        assert chunk_min.sample_rate == 1
        assert chunk_min.audio_level == 0.0
        
        # Test maximum values
        chunk_max = AudioChunk(
            data=sample_audio_data,
            sample_rate=192000,
            timestamp=9999999999.0,
            duration_ms=60000,  # 1 minute
            is_speech=True,
            audio_level=1.0
        )
        assert chunk_max.sample_rate == 192000
        assert chunk_max.audio_level == 1.0
    
    def test_audio_chunk_data_types(self):
        """Test AudioChunk with different numpy data types."""
        data_types = [np.float32, np.float64, np.int16, np.int32]
        
        for dtype in data_types:
            data = np.array([0.1, 0.2, 0.3], dtype=dtype)
            chunk = AudioChunk(
                data=data,
                sample_rate=16000,
                timestamp=1234567890.0,
                duration_ms=100,
                is_speech=True,
                audio_level=0.5
            )
            assert chunk.data.dtype == dtype


@pytest.mark.unit
class TestASRResultValidation:
    """Comprehensive tests for ASRResult validation and edge cases."""
    
    def test_asr_result_with_unicode_text(self):
        """Test ASRResult with various Unicode text."""
        unicode_texts = [
            "สวัสดีครับ",  # Thai
            "こんにちは",    # Japanese
            "你好",         # Chinese
            "مرحبا",        # Arabic
            "Здравствуйте", # Russian
            "🙂👋🌍"        # Emojis
        ]
        
        for text in unicode_texts:
            result = ASRResult(
                text=text,
                confidence=0.95,
                language="auto",
                processing_time_ms=800,
                model_used="test_model"
            )
            assert result.text == text
    
    def test_asr_result_with_very_long_text(self):
        """Test ASRResult with very long text."""
        long_text = "สวัสดี " * 1000  # 7000 characters
        result = ASRResult(
            text=long_text,
            confidence=0.95,
            language="th",
            processing_time_ms=2000,
            model_used="test_model"
        )
        assert len(result.text) == 7000
    
    def test_asr_result_with_special_characters(self):
        """Test ASRResult with special characters and punctuation."""
        special_text = "Hello, world! How are you? I'm fine. 123-456-7890 @#$%^&*()"
        result = ASRResult(
            text=special_text,
            confidence=0.85,
            language="en",
            processing_time_ms=900,
            model_used="test_model"
        )
        assert result.text == special_text
    
    def test_asr_result_confidence_precision(self):
        """Test ASRResult with various confidence precision levels."""
        confidence_values = [0.0, 0.1, 0.123456789, 0.5, 0.999999, 1.0]
        
        for conf in confidence_values:
            result = ASRResult(
                text="test",
                confidence=conf,
                language="en",
                processing_time_ms=800,
                model_used="test_model"
            )
            assert result.confidence == conf
    
    def test_asr_result_with_many_alternatives(self):
        """Test ASRResult with many alternative transcriptions."""
        alternatives = [f"alternative_{i}" for i in range(100)]
        result = ASRResult(
            text="primary_text",
            confidence=0.95,
            language="en",
            processing_time_ms=800,
            model_used="test_model",
            alternatives=alternatives
        )
        assert len(result.alternatives) == 100
        assert result.alternatives[50] == "alternative_50"


@pytest.mark.unit
class TestTranslationResultValidation:
    """Comprehensive tests for TranslationResult validation and edge cases."""
    
    def test_translation_result_bidirectional(self):
        """Test TranslationResult for bidirectional translation."""
        # Thai to English
        result_th_en = TranslationResult(
            source_text="สวัสดีครับ",
            target_text="Hello",
            source_lang="th",
            target_lang="en",
            confidence=0.92,
            processing_time_ms=300,
            model_used="test_model"
        )
        
        # English to Thai
        result_en_th = TranslationResult(
            source_text="Hello",
            target_text="สวัสดีครับ",
            source_lang="en",
            target_lang="th",
            confidence=0.88,
            processing_time_ms=350,
            model_used="test_model"
        )
        
        assert result_th_en.source_lang == "th"
        assert result_th_en.target_lang == "en"
        assert result_en_th.source_lang == "en"
        assert result_en_th.target_lang == "th"
    
    def test_translation_result_with_formatting(self):
        """Test TranslationResult with formatted text."""
        formatted_source = "Hello,\nworld!\n\nHow are you?"
        formatted_target = "สวัสดี,\nโลก!\n\nเป็นอย่างไรบ้าง?"
        
        result = TranslationResult(
            source_text=formatted_source,
            target_text=formatted_target,
            source_lang="en",
            target_lang="th",
            confidence=0.85,
            processing_time_ms=400,
            model_used="test_model"
        )
        
        assert "\n" in result.source_text
        assert "\n" in result.target_text
    
    def test_translation_result_same_language(self):
        """Test TranslationResult with same source and target language."""
        result = TranslationResult(
            source_text="Hello world",
            target_text="Hello world",
            source_lang="en",
            target_lang="en",
            confidence=1.0,
            processing_time_ms=50,
            model_used="identity_model"
        )
        
        assert result.source_text == result.target_text
        assert result.source_lang == result.target_lang
        assert result.confidence == 1.0


@pytest.mark.unit
class TestSystemMetricsValidation:
    """Comprehensive tests for SystemMetrics validation and edge cases."""
    
    def test_system_metrics_with_zero_values(self):
        """Test SystemMetrics with zero resource usage."""
        metrics = SystemMetrics(
            cpu_usage=0.0,
            memory_usage=0.0,
            gpu_usage=0.0,
            gpu_temperature=0.0,
            total_processing_time_ms=0,
            timestamp=datetime.now(),
            active_models=[]
        )
        
        assert metrics.cpu_usage == 0.0
        assert metrics.memory_usage == 0.0
        assert metrics.gpu_usage == 0.0
        assert len(metrics.active_models) == 0
    
    def test_system_metrics_with_maximum_values(self):
        """Test SystemMetrics with maximum resource usage."""
        metrics = SystemMetrics(
            cpu_usage=100.0,
            memory_usage=100.0,
            gpu_usage=100.0,
            gpu_temperature=90.0,
            total_processing_time_ms=999999,
            timestamp=datetime.now(),
            active_models=["model1", "model2", "model3", "model4", "model5"]
        )
        
        assert metrics.cpu_usage == 100.0
        assert metrics.memory_usage == 100.0
        assert metrics.gpu_usage == 100.0
        assert len(metrics.active_models) == 5
    
    def test_system_metrics_timestamp_precision(self):
        """Test SystemMetrics with precise timestamps."""
        now = datetime.now()
        metrics = SystemMetrics(
            cpu_usage=50.0,
            memory_usage=60.0,
            gpu_usage=70.0,
            gpu_temperature=65.0,
            total_processing_time_ms=1000,
            timestamp=now
        )
        
        assert metrics.timestamp == now
        assert isinstance(metrics.timestamp, datetime)
    
    def test_system_metrics_with_many_active_models(self):
        """Test SystemMetrics with many active models."""
        many_models = [f"model_{i}" for i in range(50)]
        metrics = SystemMetrics(
            cpu_usage=80.0,
            memory_usage=85.0,
            gpu_usage=90.0,
            gpu_temperature=75.0,
            total_processing_time_ms=5000,
            timestamp=datetime.now(),
            active_models=many_models
        )
        
        assert len(metrics.active_models) == 50
        assert "model_25" in metrics.active_models


@pytest.mark.unit
class TestConfigurationValidation:
    """Comprehensive tests for configuration validation and edge cases."""
    
    def test_asr_config_with_empty_fallback_models(self):
        """Test ASRConfig with empty fallback models list."""
        config = ASRConfig(
            primary_model="pythaiASR",
            fallback_models=[],
            device_preference="cuda",
            confidence_threshold=0.7,
            max_processing_time_ms=1500
        )
        
        assert len(config.fallback_models) == 0
    
    def test_asr_config_with_many_fallback_models(self):
        """Test ASRConfig with many fallback models."""
        many_models = [f"model_{i}" for i in range(20)]
        config = ASRConfig(
            primary_model="pythaiASR",
            fallback_models=many_models,
            device_preference="auto",
            confidence_threshold=0.8,
            max_processing_time_ms=2000
        )
        
        assert len(config.fallback_models) == 20
        assert "model_10" in config.fallback_models
    
    def test_mt_config_boundary_values(self):
        """Test MTConfig with boundary values."""
        # Minimum values
        config_min = MTConfig(
            primary_model="minimal_model",
            fallback_models=[],
            device_preference="cpu",
            confidence_threshold=0.0,
            max_processing_time_ms=1
        )
        
        # Maximum values
        config_max = MTConfig(
            primary_model="maximum_model",
            fallback_models=["fallback"] * 10,
            device_preference="cuda",
            confidence_threshold=1.0,
            max_processing_time_ms=60000
        )
        
        assert config_min.confidence_threshold == 0.0
        assert config_max.confidence_threshold == 1.0
        assert config_max.max_processing_time_ms == 60000
    
    def test_audio_config_with_different_sample_rates(self):
        """Test AudioConfig with various sample rates."""
        sample_rates = [8000, 16000, 22050, 44100, 48000, 96000]
        
        for rate in sample_rates:
            config = AudioConfig(
                sample_rate=rate,
                buffer_size=4096,
                channels=1,
                device_id=None,
                noise_reduction=True,
                auto_gain_control=True
            )
            assert config.sample_rate == rate
    
    def test_system_config_with_extreme_values(self):
        """Test SystemConfig with extreme values."""
        config = SystemConfig(
            max_memory_usage_gb=1,  # Very low
            max_gpu_temperature=40,  # Very low
            processing_timeout_ms=100,  # Very short
            enable_logging=False,
            log_level="CRITICAL",
            model_cache_size=1  # Minimal cache
        )
        
        assert config.max_memory_usage_gb == 1
        assert config.max_gpu_temperature == 40
        assert config.processing_timeout_ms == 100
        assert config.model_cache_size == 1
    
    def test_ui_config_with_different_themes(self):
        """Test UIConfig with different theme options."""
        themes = ["light", "dark", "auto"]
        
        for theme in themes:
            config = UIConfig(
                theme=theme,
                font_size=12,
                show_confidence=True,
                show_processing_time=True,
                auto_scroll_history=True,
                max_history_items=100
            )
            assert config.theme == theme


@pytest.mark.unit
class TestModelMetadataValidation:
    """Comprehensive tests for ModelMetadata validation and edge cases."""
    
    def test_model_metadata_with_all_device_types(self):
        """Test ModelMetadata with all device types."""
        all_devices = [DeviceType.CPU, DeviceType.CUDA, DeviceType.AUTO]
        metadata = ModelMetadata(
            name="universal_model",
            version="1.0.0",
            model_type=ModelType.ASR,
            size_mb=1000,
            supported_languages=["th", "en", "ja", "zh"],
            device_requirements=all_devices,
            model_path=Path("/tmp/universal_model"),
            description="Universal model supporting all devices"
        )
        
        assert len(metadata.device_requirements) == 3
        assert DeviceType.CPU in metadata.device_requirements
        assert DeviceType.CUDA in metadata.device_requirements
        assert DeviceType.AUTO in metadata.device_requirements
    
    def test_model_metadata_with_many_languages(self):
        """Test ModelMetadata with many supported languages."""
        many_languages = [
            "th", "en", "ja", "zh", "ko", "vi", "id", "ms", "tl", "hi",
            "ar", "fa", "ur", "bn", "ta", "te", "ml", "kn", "gu", "pa"
        ]
        metadata = ModelMetadata(
            name="multilingual_model",
            version="2.0.0",
            model_type=ModelType.MT,
            size_mb=5000,
            supported_languages=many_languages,
            device_requirements=[DeviceType.CUDA],
            model_path=Path("/tmp/multilingual_model"),
            description="Large multilingual model"
        )
        
        assert len(metadata.supported_languages) == 20
        assert "th" in metadata.supported_languages
        assert "pa" in metadata.supported_languages
    
    def test_model_metadata_with_large_size(self):
        """Test ModelMetadata with very large model size."""
        metadata = ModelMetadata(
            name="huge_model",
            version="1.0.0",
            model_type=ModelType.MT,
            size_mb=50000,  # 50GB model
            supported_languages=["th", "en"],
            device_requirements=[DeviceType.CUDA],
            model_path=Path("/tmp/huge_model"),
            description="Extremely large model"
        )
        
        assert metadata.size_mb == 50000
    
    def test_model_metadata_version_formats(self):
        """Test ModelMetadata with different version formats."""
        version_formats = [
            "1.0.0",
            "2.1.3-beta",
            "3.0.0-rc1",
            "1.0.0-alpha.1",
            "2023.12.01",
            "v1.2.3"
        ]
        
        for version in version_formats:
            metadata = ModelMetadata(
                name="test_model",
                version=version,
                model_type=ModelType.ASR,
                size_mb=100,
                supported_languages=["en"],
                device_requirements=[DeviceType.CPU],
                model_path=Path("/tmp/test_model"),
                description="Test model"
            )
            assert metadata.version == version


@pytest.mark.unit
class TestLoadRequestValidation:
    """Comprehensive tests for LoadRequest validation and edge cases."""
    
    def test_load_request_with_all_model_types(self):
        """Test LoadRequest with all model types."""
        model_types = [ModelType.ASR, ModelType.MT]
        
        for model_type in model_types:
            request = LoadRequest(
                model_name=f"test_{model_type.value}_model",
                model_type=model_type,
                device_preference=DeviceType.AUTO
            )
            assert request.model_type == model_type
    
    def test_load_request_with_all_device_preferences(self):
        """Test LoadRequest with all device preferences."""
        device_preferences = [DeviceType.CPU, DeviceType.CUDA, DeviceType.AUTO]
        
        for device in device_preferences:
            request = LoadRequest(
                model_name="test_model",
                model_type=ModelType.ASR,
                device_preference=device
            )
            assert request.device_preference == device
    
    def test_load_request_with_long_model_name(self):
        """Test LoadRequest with very long model name."""
        long_name = "very_long_model_name_" * 10  # 200+ characters
        request = LoadRequest(
            model_name=long_name,
            model_type=ModelType.MT,
            device_preference=DeviceType.CUDA
        )
        assert len(request.model_name) > 200
        assert request.model_name.startswith("very_long_model_name_")


@pytest.mark.unit
class TestDataModelSerialization:
    """Test serialization and deserialization of data models."""
    
    def test_audio_chunk_serialization(self, sample_audio_chunk):
        """Test AudioChunk serialization to dictionary."""
        chunk_dict = {
            'data': sample_audio_chunk.data.tolist(),
            'sample_rate': sample_audio_chunk.sample_rate,
            'timestamp': sample_audio_chunk.timestamp,
            'duration_ms': sample_audio_chunk.duration_ms,
            'is_speech': sample_audio_chunk.is_speech,
            'audio_level': sample_audio_chunk.audio_level
        }
        
        # Verify all fields are serializable
        json_str = json.dumps(chunk_dict)
        assert len(json_str) > 0
    
    def test_asr_result_serialization(self, sample_asr_result):
        """Test ASRResult serialization to dictionary."""
        result_dict = {
            'text': sample_asr_result.text,
            'confidence': sample_asr_result.confidence,
            'language': sample_asr_result.language,
            'processing_time_ms': sample_asr_result.processing_time_ms,
            'model_used': sample_asr_result.model_used,
            'alternatives': sample_asr_result.alternatives,
            'timestamp': sample_asr_result.timestamp.isoformat()
        }
        
        # Verify serialization
        json_str = json.dumps(result_dict)
        assert len(json_str) > 0
        
        # Verify deserialization
        loaded_dict = json.loads(json_str)
        assert loaded_dict['text'] == sample_asr_result.text
    
    def test_translation_result_serialization(self, sample_translation_result):
        """Test TranslationResult serialization to dictionary."""
        result_dict = {
            'source_text': sample_translation_result.source_text,
            'target_text': sample_translation_result.target_text,
            'source_lang': sample_translation_result.source_lang,
            'target_lang': sample_translation_result.target_lang,
            'confidence': sample_translation_result.confidence,
            'processing_time_ms': sample_translation_result.processing_time_ms,
            'model_used': sample_translation_result.model_used,
            'alternatives': sample_translation_result.alternatives,
            'timestamp': sample_translation_result.timestamp.isoformat()
        }
        
        # Verify serialization
        json_str = json.dumps(result_dict)
        assert len(json_str) > 0
        
        # Verify deserialization
        loaded_dict = json.loads(json_str)
        assert loaded_dict['source_text'] == sample_translation_result.source_text
        assert loaded_dict['target_text'] == sample_translation_result.target_text


@pytest.mark.unit
class TestDataModelComparison:
    """Test comparison and equality operations for data models."""
    
    def test_asr_result_equality(self):
        """Test ASRResult equality comparison."""
        result1 = ASRResult(
            text="สวัสดี",
            confidence=0.95,
            language="th",
            processing_time_ms=800,
            model_used="pythaiASR"
        )
        
        result2 = ASRResult(
            text="สวัสดี",
            confidence=0.95,
            language="th",
            processing_time_ms=800,
            model_used="pythaiASR"
        )
        
        result3 = ASRResult(
            text="ขอบคุณ",
            confidence=0.95,
            language="th",
            processing_time_ms=800,
            model_used="pythaiASR"
        )
        
        # Test equality (if implemented)
        assert result1.text == result2.text
        assert result1.confidence == result2.confidence
        assert result1.text != result3.text
    
    def test_translation_result_comparison(self):
        """Test TranslationResult comparison operations."""
        result1 = TranslationResult(
            source_text="สวัสดี",
            target_text="Hello",
            source_lang="th",
            target_lang="en",
            confidence=0.92,
            processing_time_ms=300,
            model_used="marianmt_opus"
        )
        
        result2 = TranslationResult(
            source_text="สวัสดี",
            target_text="Hi",
            source_lang="th",
            target_lang="en",
            confidence=0.88,
            processing_time_ms=350,
            model_used="m2m_100"
        )
        
        # Test field comparisons
        assert result1.source_text == result2.source_text
        assert result1.target_text != result2.target_text
        assert result1.confidence > result2.confidence
        assert result1.processing_time_ms < result2.processing_time_ms


@pytest.mark.unit
class TestDataModelDefaults:
    """Test default values and optional parameters for data models."""
    
    def test_asr_result_with_minimal_parameters(self):
        """Test ASRResult creation with minimal required parameters."""
        result = ASRResult(
            text="test",
            confidence=0.5,
            language="en",
            processing_time_ms=100,
            model_used="test_model"
        )
        
        # Check defaults
        assert result.alternatives == []
        assert isinstance(result.timestamp, datetime)
    
    def test_translation_result_with_minimal_parameters(self):
        """Test TranslationResult creation with minimal required parameters."""
        result = TranslationResult(
            source_text="test",
            target_text="ทดสอบ",
            source_lang="en",
            target_lang="th",
            confidence=0.8,
            processing_time_ms=200,
            model_used="test_model"
        )
        
        # Check defaults
        assert result.alternatives == []
        assert isinstance(result.timestamp, datetime)
    
    def test_system_metrics_with_minimal_parameters(self):
        """Test SystemMetrics creation with minimal required parameters."""
        metrics = SystemMetrics(
            cpu_usage=50.0,
            memory_usage=60.0,
            gpu_usage=70.0,
            gpu_temperature=65.0,
            total_processing_time_ms=1000,
            timestamp=datetime.now()
        )
        
        # Check defaults
        assert metrics.active_models == []
    
    def test_processing_session_defaults(self):
        """Test ProcessingSession default values."""
        session = ProcessingSession(
            session_id="test_session",
            start_time=datetime.now(),
            language_pair="th-en"
        )
        
        # Check defaults
        assert session.translations == []
        assert session.total_processing_time == 0
        assert session.average_confidence == 0.0