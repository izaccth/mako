"""Parameterized unit tests for comprehensive coverage of all components."""

import pytest
import numpy as np
from unittest.mock import Mock, MagicMock, patch
from datetime import datetime
import tempfile
from pathlib import Path
from typing import List, Dict, Any, Tuple

# Import all components for parameterized testing
from src.audio.data_models import AudioChunk, ASRResult, TranslationResult, SystemMetrics
from src.config.data_models import ASRConfig, MTConfig, AudioConfig, SystemConfig, UIConfig
from src.models.data_models import ModelMetadata, ModelType, DeviceType, LoadRequest


@pytest.mark.unit
class TestParameterizedAudioChunk:
    """Parameterized tests for AudioChunk with various configurations."""
    
    @pytest.mark.parametrize("sample_rate", [8000, 16000, 22050, 44100, 48000])
    @pytest.mark.parametrize("channels", [1, 2])
    def test_audio_chunk_with_different_formats(self, sample_rate, channels):
        """Test AudioChunk with different audio formats."""
        # Generate appropriate data for channels
        if channels == 1:
            data = np.random.rand(1024).astype(np.float32)
        else:
            data = np.random.rand(1024, 2).astype(np.float32)
        
        duration_ms = int(1024 / sample_rate * 1000)
        
        chunk = AudioChunk(
            data=data,
            sample_rate=sample_rate,
            timestamp=1234567890.0,
            duration_ms=duration_ms,
            is_speech=True,
            audio_level=0.5
        )
        
        assert chunk.sample_rate == sample_rate
        assert chunk.duration_ms == duration_ms
        if channels == 1:
            assert len(chunk.data.shape) == 1
        else:
            assert chunk.data.shape[1] == channels
    
    @pytest.mark.parametrize("audio_level", [0.0, 0.25, 0.5, 0.75, 1.0])
    @pytest.mark.parametrize("is_speech", [True, False])
    def test_audio_chunk_speech_detection_levels(self, audio_level, is_speech):
        """Test AudioChunk with different speech detection levels."""
        data = np.random.rand(512).astype(np.float32) * audio_level
        
        chunk = AudioChunk(
            data=data,
            sample_rate=16000,
            timestamp=1234567890.0,
            duration_ms=32,
            is_speech=is_speech,
            audio_level=audio_level
        )
        
        assert chunk.audio_level == audio_level
        assert chunk.is_speech == is_speech
        assert np.max(np.abs(chunk.data)) <= audio_level or audio_level == 0.0
    
    @pytest.mark.parametrize("data_type", [np.float32, np.float64, np.int16, np.int32])
    def test_audio_chunk_with_different_data_types(self, data_type):
        """Test AudioChunk with different numpy data types."""
        if data_type in [np.int16, np.int32]:
            # Integer types need appropriate range
            if data_type == np.int16:
                data = np.random.randint(-32768, 32767, 1024, dtype=data_type)
            else:
                data = np.random.randint(-2147483648, 2147483647, 1024, dtype=data_type)
        else:
            # Float types
            data = np.random.rand(1024).astype(data_type)
        
        chunk = AudioChunk(
            data=data,
            sample_rate=16000,
            timestamp=1234567890.0,
            duration_ms=64,
            is_speech=True,
            audio_level=0.5
        )
        
        assert chunk.data.dtype == data_type
        assert len(chunk.data) == 1024


@pytest.mark.unit
class TestParameterizedASRResult:
    """Parameterized tests for ASRResult with various configurations."""
    
    @pytest.mark.parametrize("language", ["th", "en", "ja", "zh", "ko", "vi"])
    @pytest.mark.parametrize("confidence", [0.0, 0.3, 0.5, 0.7, 0.9, 1.0])
    def test_asr_result_with_different_languages_and_confidence(self, language, confidence):
        """Test ASRResult with different languages and confidence levels."""
        # Language-specific test texts
        test_texts = {
            "th": "สวัสดีครับ",
            "en": "Hello there",
            "ja": "こんにちは",
            "zh": "你好",
            "ko": "안녕하세요",
            "vi": "Xin chào"
        }
        
        result = ASRResult(
            text=test_texts[language],
            confidence=confidence,
            language=language,
            processing_time_ms=800,
            model_used="test_model"
        )
        
        assert result.text == test_texts[language]
        assert result.confidence == confidence
        assert result.language == language
    
    @pytest.mark.parametrize("processing_time", [100, 500, 1000, 1500, 2000, 3000])
    @pytest.mark.parametrize("model_name", ["pythaiASR", "thonburian_whisper", "faster_whisper"])
    def test_asr_result_with_different_processing_times_and_models(self, processing_time, model_name):
        """Test ASRResult with different processing times and models."""
        result = ASRResult(
            text="test text",
            confidence=0.85,
            language="en",
            processing_time_ms=processing_time,
            model_used=model_name
        )
        
        assert result.processing_time_ms == processing_time
        assert result.model_used == model_name
    
    @pytest.mark.parametrize("num_alternatives", [0, 1, 3, 5, 10])
    def test_asr_result_with_different_alternative_counts(self, num_alternatives):
        """Test ASRResult with different numbers of alternatives."""
        alternatives = [f"alternative_{i}" for i in range(num_alternatives)]
        
        result = ASRResult(
            text="primary text",
            confidence=0.9,
            language="en",
            processing_time_ms=800,
            model_used="test_model",
            alternatives=alternatives
        )
        
        assert len(result.alternatives) == num_alternatives
        if num_alternatives > 0:
            assert result.alternatives[0] == "alternative_0"


@pytest.mark.unit
class TestParameterizedTranslationResult:
    """Parameterized tests for TranslationResult with various configurations."""
    
    @pytest.mark.parametrize("source_lang,target_lang", [
        ("th", "en"), ("en", "th"), ("ja", "en"), ("en", "ja"),
        ("zh", "en"), ("en", "zh"), ("ko", "en"), ("en", "ko")
    ])
    def test_translation_result_with_different_language_pairs(self, source_lang, target_lang):
        """Test TranslationResult with different language pairs."""
        # Sample texts for different languages
        sample_texts = {
            "th": "สวัสดีครับ",
            "en": "Hello there",
            "ja": "こんにちは",
            "zh": "你好",
            "ko": "안녕하세요"
        }
        
        result = TranslationResult(
            source_text=sample_texts.get(source_lang, "source"),
            target_text=sample_texts.get(target_lang, "target"),
            source_lang=source_lang,
            target_lang=target_lang,
            confidence=0.85,
            processing_time_ms=300,
            model_used="test_model"
        )
        
        assert result.source_lang == source_lang
        assert result.target_lang == target_lang
    
    @pytest.mark.parametrize("model_name", ["marianmt_opus", "m2m_100", "nllb_200"])
    @pytest.mark.parametrize("confidence", [0.5, 0.7, 0.8, 0.9, 0.95])
    def test_translation_result_with_different_models_and_confidence(self, model_name, confidence):
        """Test TranslationResult with different models and confidence levels."""
        result = TranslationResult(
            source_text="Hello",
            target_text="สวัสดี",
            source_lang="en",
            target_lang="th",
            confidence=confidence,
            processing_time_ms=300,
            model_used=model_name
        )
        
        assert result.model_used == model_name
        assert result.confidence == confidence
    
    @pytest.mark.parametrize("processing_time", [50, 100, 200, 300, 500, 1000])
    def test_translation_result_with_different_processing_times(self, processing_time):
        """Test TranslationResult with different processing times."""
        result = TranslationResult(
            source_text="Test",
            target_text="ทดสอบ",
            source_lang="en",
            target_lang="th",
            confidence=0.9,
            processing_time_ms=processing_time,
            model_used="test_model"
        )
        
        assert result.processing_time_ms == processing_time


@pytest.mark.unit
class TestParameterizedSystemMetrics:
    """Parameterized tests for SystemMetrics with various configurations."""
    
    @pytest.mark.parametrize("cpu_usage", [0.0, 25.0, 50.0, 75.0, 100.0])
    @pytest.mark.parametrize("memory_usage", [0.0, 30.0, 60.0, 80.0, 100.0])
    def test_system_metrics_with_different_resource_usage(self, cpu_usage, memory_usage):
        """Test SystemMetrics with different CPU and memory usage levels."""
        metrics = SystemMetrics(
            cpu_usage=cpu_usage,
            memory_usage=memory_usage,
            gpu_usage=50.0,
            gpu_temperature=65.0,
            total_processing_time_ms=1000,
            timestamp=datetime.now()
        )
        
        assert metrics.cpu_usage == cpu_usage
        assert metrics.memory_usage == memory_usage
    
    @pytest.mark.parametrize("gpu_usage", [0.0, 20.0, 40.0, 60.0, 80.0, 100.0])
    @pytest.mark.parametrize("gpu_temperature", [30.0, 45.0, 60.0, 75.0, 85.0])
    def test_system_metrics_with_different_gpu_metrics(self, gpu_usage, gpu_temperature):
        """Test SystemMetrics with different GPU usage and temperature."""
        metrics = SystemMetrics(
            cpu_usage=50.0,
            memory_usage=60.0,
            gpu_usage=gpu_usage,
            gpu_temperature=gpu_temperature,
            total_processing_time_ms=1000,
            timestamp=datetime.now()
        )
        
        assert metrics.gpu_usage == gpu_usage
        assert metrics.gpu_temperature == gpu_temperature
    
    @pytest.mark.parametrize("num_models", [0, 1, 2, 3, 5, 10])
    def test_system_metrics_with_different_active_model_counts(self, num_models):
        """Test SystemMetrics with different numbers of active models."""
        active_models = [f"model_{i}" for i in range(num_models)]
        
        metrics = SystemMetrics(
            cpu_usage=50.0,
            memory_usage=60.0,
            gpu_usage=70.0,
            gpu_temperature=65.0,
            total_processing_time_ms=1000,
            timestamp=datetime.now(),
            active_models=active_models
        )
        
        assert len(metrics.active_models) == num_models
        if num_models > 0:
            assert "model_0" in metrics.active_models


@pytest.mark.unit
class TestParameterizedConfigurations:
    """Parameterized tests for configuration classes."""
    
    @pytest.mark.parametrize("device_preference", ["cuda", "cpu", "auto"])
    @pytest.mark.parametrize("confidence_threshold", [0.5, 0.7, 0.8, 0.9])
    def test_asr_config_with_different_devices_and_thresholds(self, device_preference, confidence_threshold):
        """Test ASRConfig with different device preferences and confidence thresholds."""
        config = ASRConfig(
            primary_model="pythaiASR",
            fallback_models=["thonburian_whisper", "faster_whisper"],
            device_preference=device_preference,
            confidence_threshold=confidence_threshold,
            max_processing_time_ms=1500
        )
        
        assert config.device_preference == device_preference
        assert config.confidence_threshold == confidence_threshold
    
    @pytest.mark.parametrize("primary_model", ["pythaiASR", "thonburian_whisper", "faster_whisper"])
    @pytest.mark.parametrize("max_processing_time", [500, 1000, 1500, 2000])
    def test_asr_config_with_different_models_and_timeouts(self, primary_model, max_processing_time):
        """Test ASRConfig with different primary models and processing timeouts."""
        config = ASRConfig(
            primary_model=primary_model,
            fallback_models=["fallback1", "fallback2"],
            device_preference="auto",
            confidence_threshold=0.7,
            max_processing_time_ms=max_processing_time
        )
        
        assert config.primary_model == primary_model
        assert config.max_processing_time_ms == max_processing_time
    
    @pytest.mark.parametrize("primary_model", ["marianmt_opus", "m2m_100", "nllb_200"])
    @pytest.mark.parametrize("confidence_threshold", [0.6, 0.7, 0.8, 0.9])
    def test_mt_config_with_different_models_and_thresholds(self, primary_model, confidence_threshold):
        """Test MTConfig with different primary models and confidence thresholds."""
        config = MTConfig(
            primary_model=primary_model,
            fallback_models=["fallback1", "fallback2"],
            device_preference="cuda",
            confidence_threshold=confidence_threshold,
            max_processing_time_ms=500
        )
        
        assert config.primary_model == primary_model
        assert config.confidence_threshold == confidence_threshold
    
    @pytest.mark.parametrize("sample_rate", [8000, 16000, 22050, 44100, 48000])
    @pytest.mark.parametrize("buffer_size", [1024, 2048, 4096, 8192])
    def test_audio_config_with_different_formats(self, sample_rate, buffer_size):
        """Test AudioConfig with different sample rates and buffer sizes."""
        config = AudioConfig(
            sample_rate=sample_rate,
            buffer_size=buffer_size,
            channels=1,
            device_id=None,
            noise_reduction=True,
            auto_gain_control=True
        )
        
        assert config.sample_rate == sample_rate
        assert config.buffer_size == buffer_size
    
    @pytest.mark.parametrize("max_memory_gb", [4, 8, 12, 16, 32])
    @pytest.mark.parametrize("max_gpu_temp", [70, 75, 80, 85])
    def test_system_config_with_different_limits(self, max_memory_gb, max_gpu_temp):
        """Test SystemConfig with different memory and temperature limits."""
        config = SystemConfig(
            max_memory_usage_gb=max_memory_gb,
            max_gpu_temperature=max_gpu_temp,
            processing_timeout_ms=2000,
            enable_logging=True,
            log_level="INFO",
            model_cache_size=3
        )
        
        assert config.max_memory_usage_gb == max_memory_gb
        assert config.max_gpu_temperature == max_gpu_temp
    
    @pytest.mark.parametrize("theme", ["light", "dark", "auto"])
    @pytest.mark.parametrize("font_size", [10, 12, 14, 16, 18])
    def test_ui_config_with_different_themes_and_fonts(self, theme, font_size):
        """Test UIConfig with different themes and font sizes."""
        config = UIConfig(
            theme=theme,
            font_size=font_size,
            show_confidence=True,
            show_processing_time=True,
            auto_scroll_history=True,
            max_history_items=100
        )
        
        assert config.theme == theme
        assert config.font_size == font_size


@pytest.mark.unit
class TestParameterizedModelMetadata:
    """Parameterized tests for ModelMetadata with various configurations."""
    
    @pytest.mark.parametrize("model_type", [ModelType.ASR, ModelType.MT])
    @pytest.mark.parametrize("size_mb", [100, 500, 1000, 2000, 5000])
    def test_model_metadata_with_different_types_and_sizes(self, model_type, size_mb):
        """Test ModelMetadata with different model types and sizes."""
        metadata = ModelMetadata(
            name=f"test_{model_type.value}_model",
            version="1.0.0",
            model_type=model_type,
            size_mb=size_mb,
            supported_languages=["th", "en"],
            device_requirements=[DeviceType.CUDA, DeviceType.CPU],
            model_path=Path(f"/tmp/test_{model_type.value}_model"),
            description=f"Test {model_type.value} model"
        )
        
        assert metadata.model_type == model_type
        assert metadata.size_mb == size_mb
    
    @pytest.mark.parametrize("device_requirements", [
        [DeviceType.CPU],
        [DeviceType.CUDA],
        [DeviceType.CPU, DeviceType.CUDA],
        [DeviceType.AUTO],
        [DeviceType.CPU, DeviceType.CUDA, DeviceType.AUTO]
    ])
    def test_model_metadata_with_different_device_requirements(self, device_requirements):
        """Test ModelMetadata with different device requirements."""
        metadata = ModelMetadata(
            name="test_model",
            version="1.0.0",
            model_type=ModelType.ASR,
            size_mb=1000,
            supported_languages=["th", "en"],
            device_requirements=device_requirements,
            model_path=Path("/tmp/test_model"),
            description="Test model"
        )
        
        assert metadata.device_requirements == device_requirements
        assert len(metadata.device_requirements) == len(device_requirements)
    
    @pytest.mark.parametrize("supported_languages", [
        ["th"],
        ["en"],
        ["th", "en"],
        ["th", "en", "ja"],
        ["th", "en", "ja", "zh", "ko"]
    ])
    def test_model_metadata_with_different_language_support(self, supported_languages):
        """Test ModelMetadata with different supported languages."""
        metadata = ModelMetadata(
            name="multilingual_model",
            version="1.0.0",
            model_type=ModelType.MT,
            size_mb=2000,
            supported_languages=supported_languages,
            device_requirements=[DeviceType.CUDA],
            model_path=Path("/tmp/multilingual_model"),
            description="Multilingual model"
        )
        
        assert metadata.supported_languages == supported_languages
        assert len(metadata.supported_languages) == len(supported_languages)


@pytest.mark.unit
class TestParameterizedLoadRequest:
    """Parameterized tests for LoadRequest with various configurations."""
    
    @pytest.mark.parametrize("model_type", [ModelType.ASR, ModelType.MT])
    @pytest.mark.parametrize("device_preference", [DeviceType.CPU, DeviceType.CUDA, DeviceType.AUTO])
    def test_load_request_with_different_types_and_devices(self, model_type, device_preference):
        """Test LoadRequest with different model types and device preferences."""
        request = LoadRequest(
            model_name=f"test_{model_type.value}_model",
            model_type=model_type,
            device_preference=device_preference
        )
        
        assert request.model_type == model_type
        assert request.device_preference == device_preference
        assert model_type.value in request.model_name
    
    @pytest.mark.parametrize("model_name", [
        "pythaiASR", "thonburian_whisper", "faster_whisper",
        "marianmt_opus", "m2m_100", "nllb_200"
    ])
    def test_load_request_with_different_model_names(self, model_name):
        """Test LoadRequest with different model names."""
        # Determine model type based on name
        if "ASR" in model_name or "whisper" in model_name:
            model_type = ModelType.ASR
        else:
            model_type = ModelType.MT
        
        request = LoadRequest(
            model_name=model_name,
            model_type=model_type,
            device_preference=DeviceType.AUTO
        )
        
        assert request.model_name == model_name
        assert request.model_type == model_type


@pytest.mark.unit
class TestParameterizedEdgeCases:
    """Parameterized tests for edge cases and boundary conditions."""
    
    @pytest.mark.parametrize("confidence", [0.0, 0.001, 0.999, 1.0])
    def test_confidence_boundary_values(self, confidence):
        """Test confidence values at boundaries."""
        asr_result = ASRResult(
            text="test",
            confidence=confidence,
            language="en",
            processing_time_ms=100,
            model_used="test_model"
        )
        
        translation_result = TranslationResult(
            source_text="test",
            target_text="ทดสอบ",
            source_lang="en",
            target_lang="th",
            confidence=confidence,
            processing_time_ms=200,
            model_used="test_model"
        )
        
        assert asr_result.confidence == confidence
        assert translation_result.confidence == confidence
    
    @pytest.mark.parametrize("processing_time", [1, 10, 100, 1000, 10000])
    def test_processing_time_ranges(self, processing_time):
        """Test processing times across different ranges."""
        asr_result = ASRResult(
            text="test",
            confidence=0.8,
            language="en",
            processing_time_ms=processing_time,
            model_used="test_model"
        )
        
        translation_result = TranslationResult(
            source_text="test",
            target_text="ทดสอบ",
            source_lang="en",
            target_lang="th",
            confidence=0.8,
            processing_time_ms=processing_time,
            model_used="test_model"
        )
        
        assert asr_result.processing_time_ms == processing_time
        assert translation_result.processing_time_ms == processing_time
    
    @pytest.mark.parametrize("resource_usage", [0.0, 0.1, 50.0, 99.9, 100.0])
    def test_resource_usage_boundary_values(self, resource_usage):
        """Test resource usage at boundary values."""
        metrics = SystemMetrics(
            cpu_usage=resource_usage,
            memory_usage=resource_usage,
            gpu_usage=resource_usage,
            gpu_temperature=30.0 + resource_usage * 0.5,  # Scale temperature appropriately
            total_processing_time_ms=1000,
            timestamp=datetime.now()
        )
        
        assert metrics.cpu_usage == resource_usage
        assert metrics.memory_usage == resource_usage
        assert metrics.gpu_usage == resource_usage
    
    @pytest.mark.parametrize("text_length", [1, 10, 100, 1000, 10000])
    def test_text_length_variations(self, text_length):
        """Test with different text lengths."""
        # Generate text of specified length
        base_text = "สวัสดี "
        repetitions = max(1, text_length // len(base_text))
        test_text = (base_text * repetitions)[:text_length]
        
        asr_result = ASRResult(
            text=test_text,
            confidence=0.8,
            language="th",
            processing_time_ms=800,
            model_used="test_model"
        )
        
        translation_result = TranslationResult(
            source_text=test_text,
            target_text="Hello " * repetitions,
            source_lang="th",
            target_lang="en",
            confidence=0.8,
            processing_time_ms=300,
            model_used="test_model"
        )
        
        assert len(asr_result.text) <= text_length + len(base_text)  # Allow for rounding
        assert len(translation_result.source_text) <= text_length + len(base_text)