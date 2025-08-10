"""Comprehensive mock tests for all backend interfaces and components."""

import pytest
import numpy as np
from unittest.mock import Mock, MagicMock, patch, call, AsyncMock
from datetime import datetime
import asyncio
from pathlib import Path
from typing import List, Dict, Any, Optional

# Import all interfaces and data models
from src.asr.interfaces import IASRBackend
from src.mt.interfaces import IMTBackend
from src.audio.interfaces import IAudioProcessor
from src.models.interfaces import IModelManager
from src.audio.data_models import AudioChunk, ASRResult, TranslationResult, SystemMetrics
from src.models.data_models import ModelMetadata, ModelType, DeviceType, LoadRequest


@pytest.mark.unit
class TestMockASRBackend:
    """Comprehensive tests using mock ASR backends."""
    
    def test_mock_asr_backend_basic_operations(self, mock_asr_backend):
        """Test basic ASR backend operations with mocks."""
        # Test model loading
        assert mock_asr_backend.load_model("pythaiASR", "cuda") is True
        mock_asr_backend.load_model.assert_called_once_with("pythaiASR", "cuda")
        
        # Test transcription
        audio_data = np.random.rand(1024).astype(np.float32)
        result = mock_asr_backend.transcribe(audio_data)
        
        assert isinstance(result, ASRResult)
        assert result.text == "สวัสดี"
        assert result.confidence == 0.95
        mock_asr_backend.transcribe.assert_called_once_with(audio_data)
        
        # Test supported languages
        languages = mock_asr_backend.get_supported_languages()
        assert "th" in languages
        assert "en" in languages
    
    def test_mock_asr_backend_batch_processing(self, mock_asr_backend):
        """Test batch processing with mock ASR backend."""
        audio_chunks = [np.random.rand(1024).astype(np.float32) for _ in range(5)]
        
        # Configure mock for batch processing
        mock_asr_backend.transcribe_batch.return_value = [
            ASRResult(
                text=f"text_{i}",
                confidence=0.9 - i * 0.1,
                language="th",
                processing_time_ms=800 + i * 100,
                model_used="mock_asr"
            ) for i in range(5)
        ]
        
        results = mock_asr_backend.transcribe_batch(audio_chunks)
        
        assert len(results) == 5
        assert results[0].text == "text_0"
        assert results[4].confidence == 0.5
        mock_asr_backend.transcribe_batch.assert_called_once_with(audio_chunks)
    
    def test_mock_asr_backend_error_handling(self):
        """Test error handling with mock ASR backend."""
        failing_backend = Mock()
        failing_backend.load_model.side_effect = Exception("Model loading failed")
        failing_backend.transcribe.side_effect = RuntimeError("Transcription failed")
        
        # Test model loading failure
        with pytest.raises(Exception, match="Model loading failed"):
            failing_backend.load_model("invalid_model", "cuda")
        
        # Test transcription failure
        with pytest.raises(RuntimeError, match="Transcription failed"):
            failing_backend.transcribe(np.random.rand(1024))
    
    def test_mock_asr_backend_timeout_simulation(self):
        """Test timeout simulation with mock ASR backend."""
        timeout_backend = Mock()
        timeout_backend.transcribe.side_effect = TimeoutError("Processing timeout")
        
        with pytest.raises(TimeoutError, match="Processing timeout"):
            timeout_backend.transcribe(np.random.rand(1024))
    
    def test_mock_asr_backend_health_monitoring(self, mock_asr_backend):
        """Test health monitoring with mock ASR backend."""
        health_status = mock_asr_backend.get_health_status()
        
        assert health_status["status"] == "healthy"
        assert "load_time" in health_status
        mock_asr_backend.get_health_status.assert_called_once()
    
    def test_mock_asr_backend_model_lifecycle(self, mock_asr_backend):
        """Test complete model lifecycle with mock ASR backend."""
        # Load model
        assert mock_asr_backend.load_model("pythaiASR", "cuda") is True
        
        # Check if loaded
        assert mock_asr_backend.is_model_loaded() is True
        
        # Use model
        result = mock_asr_backend.transcribe(np.random.rand(1024))
        assert isinstance(result, ASRResult)
        
        # Unload model
        assert mock_asr_backend.unload_model() is True
        
        # Verify call sequence
        assert mock_asr_backend.load_model.call_count == 1
        assert mock_asr_backend.is_model_loaded.call_count >= 1
        assert mock_asr_backend.transcribe.call_count == 1
        assert mock_asr_backend.unload_model.call_count == 1


@pytest.mark.unit
class TestMockMTBackend:
    """Comprehensive tests using mock MT backends."""
    
    def test_mock_mt_backend_basic_operations(self, mock_mt_backend):
        """Test basic MT backend operations with mocks."""
        # Test model loading
        assert mock_mt_backend.load_model("th", "en", "cuda") is True
        mock_mt_backend.load_model.assert_called_once_with("th", "en", "cuda")
        
        # Test translation
        result = mock_mt_backend.translate("สวัสดี")
        
        assert isinstance(result, TranslationResult)
        assert result.source_text == "สวัสดี"
        assert result.target_text == "Hello"
        assert result.confidence == 0.92
        mock_mt_backend.translate.assert_called_once_with("สวัสดี")
        
        # Test supported pairs
        pairs = mock_mt_backend.get_supported_pairs()
        assert ("th", "en") in pairs
        assert ("en", "th") in pairs
    
    def test_mock_mt_backend_bidirectional_translation(self, mock_mt_backend):
        """Test bidirectional translation with mock MT backend."""
        # Configure mock for different directions
        def translate_side_effect(text):
            if text == "สวัสดี":
                return TranslationResult(
                    source_text="สวัสดี",
                    target_text="Hello",
                    source_lang="th",
                    target_lang="en",
                    confidence=0.92,
                    processing_time_ms=300,
                    model_used="mock_mt"
                )
            elif text == "Hello":
                return TranslationResult(
                    source_text="Hello",
                    target_text="สวัสดี",
                    source_lang="en",
                    target_lang="th",
                    confidence=0.88,
                    processing_time_ms=350,
                    model_used="mock_mt"
                )
        
        mock_mt_backend.translate.side_effect = translate_side_effect
        
        # Test Thai to English
        result_th_en = mock_mt_backend.translate("สวัสดี")
        assert result_th_en.target_text == "Hello"
        assert result_th_en.source_lang == "th"
        assert result_th_en.target_lang == "en"
        
        # Test English to Thai
        result_en_th = mock_mt_backend.translate("Hello")
        assert result_en_th.target_text == "สวัสดี"
        assert result_en_th.source_lang == "en"
        assert result_en_th.target_lang == "th"
    
    def test_mock_mt_backend_batch_translation(self, mock_mt_backend):
        """Test batch translation with mock MT backend."""
        texts = ["สวัสดี", "ขอบคุณ", "ลาก่อน"]
        
        # Configure mock for batch processing
        mock_mt_backend.translate_batch.return_value = [
            TranslationResult(
                source_text=text,
                target_text=f"translated_{i}",
                source_lang="th",
                target_lang="en",
                confidence=0.9 - i * 0.05,
                processing_time_ms=300 + i * 50,
                model_used="mock_mt"
            ) for i, text in enumerate(texts)
        ]
        
        results = mock_mt_backend.translate_batch(texts)
        
        assert len(results) == 3
        assert results[0].source_text == "สวัสดี"
        assert results[2].target_text == "translated_2"
        mock_mt_backend.translate_batch.assert_called_once_with(texts)
    
    def test_mock_mt_backend_from_asr_integration(self, mock_mt_backend, sample_asr_result):
        """Test translation from ASR result with mock MT backend."""
        # Configure mock for ASR integration
        mock_mt_backend.translate_from_asr.return_value = TranslationResult(
            source_text=sample_asr_result.text,
            target_text="Hello",
            source_lang="th",
            target_lang="en",
            confidence=0.90,
            processing_time_ms=320,
            model_used="mock_mt"
        )
        
        result = mock_mt_backend.translate_from_asr(sample_asr_result)
        
        assert result.source_text == sample_asr_result.text
        assert result.target_text == "Hello"
        mock_mt_backend.translate_from_asr.assert_called_once_with(sample_asr_result)
    
    def test_mock_mt_backend_error_scenarios(self):
        """Test error scenarios with mock MT backend."""
        failing_backend = Mock()
        failing_backend.load_model.side_effect = Exception("Model loading failed")
        failing_backend.translate.side_effect = ValueError("Invalid input text")
        
        # Test model loading failure
        with pytest.raises(Exception, match="Model loading failed"):
            failing_backend.load_model("invalid", "pair", "cuda")
        
        # Test translation failure
        with pytest.raises(ValueError, match="Invalid input text"):
            failing_backend.translate("invalid text")


@pytest.mark.unit
class TestMockAudioProcessor:
    """Comprehensive tests using mock audio processors."""
    
    def test_mock_audio_processor_basic_operations(self, mock_audio_processor):
        """Test basic audio processor operations with mocks."""
        # Test starting capture
        assert mock_audio_processor.start_capture() is True
        mock_audio_processor.start_capture.assert_called_once()
        
        # Test capture status
        assert mock_audio_processor.is_capturing() is True
        
        # Test getting audio chunk
        chunk = mock_audio_processor.get_audio_chunk(1000)
        assert isinstance(chunk, AudioChunk)
        assert len(chunk.data) == 1024
        
        # Test stopping capture
        mock_audio_processor.stop_capture()
        mock_audio_processor.stop_capture.assert_called_once()
    
    def test_mock_audio_processor_device_management(self, mock_audio_processor):
        """Test audio device management with mock processor."""
        # Test getting available devices
        devices = mock_audio_processor.get_available_devices()
        assert len(devices) == 2
        assert devices[0]["id"] == "default"
        assert devices[1]["name"] == "USB Microphone"
        
        # Test setting device
        assert mock_audio_processor.set_device("usb_mic") is True
        mock_audio_processor.set_device.assert_called_once_with("usb_mic")
    
    def test_mock_audio_processor_audio_levels(self, mock_audio_processor):
        """Test audio level monitoring with mock processor."""
        # Configure different audio levels
        levels = [0.1, 0.3, 0.5, 0.7, 0.9]
        mock_audio_processor.get_audio_level.side_effect = levels
        
        for expected_level in levels:
            level = mock_audio_processor.get_audio_level()
            assert level == expected_level
        
        assert mock_audio_processor.get_audio_level.call_count == 5
    
    def test_mock_audio_processor_streaming(self, mock_audio_processor):
        """Test audio streaming with mock processor."""
        # Configure mock for streaming
        def audio_stream_generator():
            for i in range(10):
                yield AudioChunk(
                    data=np.random.rand(1024).astype(np.float32),
                    sample_rate=16000,
                    timestamp=datetime.now().timestamp() + i * 0.064,
                    duration_ms=64,
                    is_speech=i % 2 == 0,
                    audio_level=0.5 + i * 0.05
                )
        
        mock_audio_processor.get_audio_stream.return_value = audio_stream_generator()
        
        stream = mock_audio_processor.get_audio_stream()
        chunks = list(stream)
        
        assert len(chunks) == 10
        assert all(isinstance(chunk, AudioChunk) for chunk in chunks)
        assert chunks[0].is_speech is True
        assert chunks[1].is_speech is False
    
    def test_mock_audio_processor_configuration(self, mock_audio_processor):
        """Test audio configuration with mock processor."""
        config = {
            "sample_rate": 16000,
            "buffer_size": 4096,
            "channels": 1,
            "noise_reduction": True
        }
        
        mock_audio_processor.configure_audio.return_value = True
        
        result = mock_audio_processor.configure_audio(config)
        assert result is True
        mock_audio_processor.configure_audio.assert_called_once_with(config)
    
    def test_mock_audio_processor_vad_integration(self, mock_audio_processor):
        """Test voice activity detection integration with mock processor."""
        mock_audio_processor.enable_voice_activity_detection.return_value = True
        
        # Enable VAD
        result = mock_audio_processor.enable_voice_activity_detection(True)
        assert result is True
        
        # Configure VAD sensitivity
        mock_audio_processor.enable_voice_activity_detection.assert_called_once_with(True)


@pytest.mark.unit
class TestMockModelManager:
    """Comprehensive tests using mock model managers."""
    
    def test_mock_model_manager_basic_operations(self, mock_model_manager):
        """Test basic model manager operations with mocks."""
        # Test loading model
        load_request = LoadRequest(
            model_name="pythaiASR",
            model_type=ModelType.ASR,
            device_preference=DeviceType.CUDA
        )
        
        assert mock_model_manager.load_model(load_request) is True
        mock_model_manager.load_model.assert_called_once_with(load_request)
        
        # Test getting model
        model = mock_model_manager.get_model("pythaiASR")
        assert model is not None
        
        # Test checking if loaded
        assert mock_model_manager.is_model_loaded("pythaiASR") is True
    
    def test_mock_model_manager_model_lifecycle(self, mock_model_manager):
        """Test complete model lifecycle with mock manager."""
        model_name = "test_model"
        
        # Load model
        load_request = LoadRequest(
            model_name=model_name,
            model_type=ModelType.ASR,
            device_preference=DeviceType.AUTO
        )
        assert mock_model_manager.load_model(load_request) is True
        
        # Get loaded models
        loaded_models = mock_model_manager.get_loaded_models()
        assert model_name in loaded_models or "pythaiASR" in loaded_models
        
        # Get model metadata
        mock_model_manager.get_model_metadata.return_value = ModelMetadata(
            name=model_name,
            version="1.0.0",
            model_type=ModelType.ASR,
            size_mb=500,
            supported_languages=["th", "en"],
            device_requirements=[DeviceType.CUDA, DeviceType.CPU],
            model_path=Path(f"/tmp/{model_name}"),
            description="Test model"
        )
        
        metadata = mock_model_manager.get_model_metadata(model_name)
        assert metadata.name == model_name
        assert metadata.model_type == ModelType.ASR
        
        # Unload model
        assert mock_model_manager.unload_model(model_name) is True
    
    def test_mock_model_manager_resource_monitoring(self, mock_model_manager):
        """Test resource monitoring with mock model manager."""
        resource_info = mock_model_manager.get_resource_info()
        
        assert "cpu_usage" in resource_info
        assert "memory_usage" in resource_info
        assert "gpu_usage" in resource_info
        assert resource_info["cpu_usage"] == 45.0
        assert resource_info["memory_usage"] == 60.0
        assert resource_info["gpu_usage"] == 70.0
    
    def test_mock_model_manager_cache_management(self, mock_model_manager):
        """Test cache management with mock model manager."""
        # Test cache statistics
        cache_stats = mock_model_manager.get_cache_stats()
        assert "cache_size" in cache_stats
        assert "cache_usage" in cache_stats
        assert "hit_rate" in cache_stats
        assert cache_stats["hit_rate"] == 0.85
        
        # Test setting cache size
        mock_model_manager.set_cache_size.return_value = True
        result = mock_model_manager.set_cache_size(5)
        assert result is True
        mock_model_manager.set_cache_size.assert_called_once_with(5)
        
        # Test cleanup
        mock_model_manager.cleanup_unused_models.return_value = 2
        cleaned = mock_model_manager.cleanup_unused_models()
        assert cleaned == 2
    
    def test_mock_model_manager_health_monitoring(self, mock_model_manager):
        """Test model health monitoring with mock manager."""
        # Configure health status for different models
        health_statuses = {
            "pythaiASR": {"status": "healthy", "load_time": 2.5, "memory_usage": 1024},
            "marianmt_opus": {"status": "healthy", "load_time": 1.8, "memory_usage": 512},
            "failing_model": {"status": "error", "error": "Out of memory"}
        }
        
        def get_health_side_effect(model_name):
            return health_statuses.get(model_name, {"status": "unknown"})
        
        mock_model_manager.get_model_health.side_effect = get_health_side_effect
        
        # Test healthy models
        health = mock_model_manager.get_model_health("pythaiASR")
        assert health["status"] == "healthy"
        assert health["load_time"] == 2.5
        
        # Test failing model
        health = mock_model_manager.get_model_health("failing_model")
        assert health["status"] == "error"
        assert "error" in health
    
    def test_mock_model_manager_concurrent_operations(self, mock_model_manager):
        """Test concurrent operations with mock model manager."""
        # Simulate concurrent model loading
        load_requests = [
            LoadRequest(f"model_{i}", ModelType.ASR, DeviceType.AUTO)
            for i in range(5)
        ]
        
        # Configure mock to handle concurrent loads
        mock_model_manager.load_model.return_value = True
        
        # Load models concurrently (simulated)
        results = []
        for request in load_requests:
            result = mock_model_manager.load_model(request)
            results.append(result)
        
        assert all(results)
        assert mock_model_manager.load_model.call_count == 5


@pytest.mark.unit
class TestMockIntegrationScenarios:
    """Test integration scenarios using multiple mock components."""
    
    def test_mock_end_to_end_pipeline(self, mock_audio_processor, mock_asr_backend, mock_mt_backend):
        """Test end-to-end pipeline with all mock components."""
        # Start audio capture
        assert mock_audio_processor.start_capture() is True
        
        # Get audio chunk
        audio_chunk = mock_audio_processor.get_audio_chunk(1000)
        assert isinstance(audio_chunk, AudioChunk)
        
        # Transcribe audio
        asr_result = mock_asr_backend.transcribe(audio_chunk.data)
        assert isinstance(asr_result, ASRResult)
        assert asr_result.text == "สวัสดี"
        
        # Translate text
        translation_result = mock_mt_backend.translate(asr_result.text)
        assert isinstance(translation_result, TranslationResult)
        assert translation_result.target_text == "Hello"
        
        # Stop audio capture
        mock_audio_processor.stop_capture()
        
        # Verify call sequence
        mock_audio_processor.start_capture.assert_called_once()
        mock_audio_processor.get_audio_chunk.assert_called_once_with(1000)
        mock_asr_backend.transcribe.assert_called_once()
        mock_mt_backend.translate.assert_called_once_with("สวัสดี")
        mock_audio_processor.stop_capture.assert_called_once()
    
    def test_mock_error_recovery_pipeline(self, mock_asr_backend, mock_mt_backend):
        """Test error recovery with mock components."""
        # Configure primary ASR to fail
        primary_asr = Mock()
        primary_asr.transcribe.side_effect = Exception("Primary ASR failed")
        
        # Configure fallback ASR to succeed
        fallback_asr = Mock()
        fallback_asr.transcribe.return_value = ASRResult(
            text="fallback text",
            confidence=0.8,
            language="th",
            processing_time_ms=1200,
            model_used="fallback_asr"
        )
        
        # Simulate fallback logic
        audio_data = np.random.rand(1024)
        try:
            result = primary_asr.transcribe(audio_data)
        except Exception:
            result = fallback_asr.transcribe(audio_data)
        
        assert result.text == "fallback text"
        assert result.model_used == "fallback_asr"
        
        # Verify fallback was used
        primary_asr.transcribe.assert_called_once()
        fallback_asr.transcribe.assert_called_once()
    
    def test_mock_performance_monitoring(self, mock_model_manager, sample_system_metrics):
        """Test performance monitoring with mock components."""
        # Configure mock to return performance metrics
        mock_model_manager.get_resource_info.return_value = {
            "cpu_usage": sample_system_metrics.cpu_usage,
            "memory_usage": sample_system_metrics.memory_usage,
            "gpu_usage": sample_system_metrics.gpu_usage,
            "gpu_temperature": sample_system_metrics.gpu_temperature
        }
        
        # Get resource information
        resource_info = mock_model_manager.get_resource_info()
        
        # Verify metrics
        assert resource_info["cpu_usage"] == sample_system_metrics.cpu_usage
        assert resource_info["memory_usage"] == sample_system_metrics.memory_usage
        assert resource_info["gpu_usage"] == sample_system_metrics.gpu_usage
        
        # Test performance optimization triggers
        if resource_info["gpu_temperature"] > 75.0:
            # Simulate thermal throttling
            mock_model_manager.cleanup_unused_models()
            mock_model_manager.cleanup_unused_models.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_mock_async_operations(self):
        """Test asynchronous operations with mock components."""
        # Create async mock
        async_asr = AsyncMock()
        async_asr.transcribe_async.return_value = ASRResult(
            text="async result",
            confidence=0.95,
            language="th",
            processing_time_ms=600,
            model_used="async_asr"
        )
        
        # Test async transcription
        audio_data = np.random.rand(1024)
        result = await async_asr.transcribe_async(audio_data)
        
        assert result.text == "async result"
        assert result.processing_time_ms == 600
        async_asr.transcribe_async.assert_called_once_with(audio_data)
    
    def test_mock_batch_processing_pipeline(self, mock_asr_backend, mock_mt_backend):
        """Test batch processing pipeline with mock components."""
        # Prepare batch data
        audio_chunks = [np.random.rand(1024) for _ in range(3)]
        
        # Configure ASR batch processing
        asr_results = [
            ASRResult(
                text=f"text_{i}",
                confidence=0.9,
                language="th",
                processing_time_ms=800,
                model_used="batch_asr"
            ) for i in range(3)
        ]
        mock_asr_backend.transcribe_batch.return_value = asr_results
        
        # Configure MT batch processing
        translation_results = [
            TranslationResult(
                source_text=f"text_{i}",
                target_text=f"translation_{i}",
                source_lang="th",
                target_lang="en",
                confidence=0.85,
                processing_time_ms=300,
                model_used="batch_mt"
            ) for i in range(3)
        ]
        mock_mt_backend.translate_batch.return_value = translation_results
        
        # Process batch
        asr_batch_results = mock_asr_backend.transcribe_batch(audio_chunks)
        texts = [result.text for result in asr_batch_results]
        mt_batch_results = mock_mt_backend.translate_batch(texts)
        
        # Verify results
        assert len(asr_batch_results) == 3
        assert len(mt_batch_results) == 3
        assert mt_batch_results[0].target_text == "translation_0"
        assert mt_batch_results[2].target_text == "translation_2"
        
        # Verify calls
        mock_asr_backend.transcribe_batch.assert_called_once_with(audio_chunks)
        mock_mt_backend.translate_batch.assert_called_once_with(texts)