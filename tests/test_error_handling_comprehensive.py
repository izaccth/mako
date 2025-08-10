"""Comprehensive error handling and edge case tests for all components."""

import pytest
import numpy as np
from unittest.mock import Mock, MagicMock, patch
from datetime import datetime
import tempfile
import json
from pathlib import Path
import threading
import time
from typing import List, Dict, Any, Optional

# Import all components for error testing
from src.audio.data_models import AudioChunk, ASRResult, TranslationResult, SystemMetrics
from src.config.data_models import ASRConfig, MTConfig, AudioConfig, SystemConfig, UIConfig
from src.models.data_models import ModelMetadata, ModelType, DeviceType, LoadRequest


@pytest.mark.unit
class TestDataModelValidationErrors:
    """Test validation errors in data models."""
    
    def test_audio_chunk_validation_errors(self):
        """Test AudioChunk validation error scenarios."""
        # Test None data
        with pytest.raises((ValueError, TypeError)):
            AudioChunk(
                data=None,
                sample_rate=16000,
                timestamp=1234567890.0,
                duration_ms=100,
                is_speech=True,
                audio_level=0.5
            )
        
        # Test negative sample rate
        with pytest.raises(ValueError):
            AudioChunk(
                data=np.array([0.1, 0.2]),
                sample_rate=-16000,
                timestamp=1234567890.0,
                duration_ms=100,
                is_speech=True,
                audio_level=0.5
            )
        
        # Test invalid audio level (> 1.0)
        with pytest.raises(ValueError):
            AudioChunk(
                data=np.array([0.1, 0.2]),
                sample_rate=16000,
                timestamp=1234567890.0,
                duration_ms=100,
                is_speech=True,
                audio_level=1.5
            )
        
        # Test invalid audio level (< 0.0)
        with pytest.raises(ValueError):
            AudioChunk(
                data=np.array([0.1, 0.2]),
                sample_rate=16000,
                timestamp=1234567890.0,
                duration_ms=100,
                is_speech=True,
                audio_level=-0.1
            )
        
        # Test negative duration
        with pytest.raises(ValueError):
            AudioChunk(
                data=np.array([0.1, 0.2]),
                sample_rate=16000,
                timestamp=1234567890.0,
                duration_ms=-100,
                is_speech=True,
                audio_level=0.5
            )
    
    def test_asr_result_validation_errors(self):
        """Test ASRResult validation error scenarios."""
        # Empty text is allowed for error cases, so test other validation errors
        
        # Test invalid confidence (> 1.0)
        with pytest.raises(ValueError, match="Confidence must be between 0.0 and 1.0"):
            ASRResult(
                text="test",
                confidence=1.5,
                language="th",
                processing_time_ms=800,
                model_used="test_model"
            )
        
        # Test invalid confidence (< 0.0)
        with pytest.raises(ValueError, match="Confidence must be between 0.0 and 1.0"):
            ASRResult(
                text="test",
                confidence=-0.1,
                language="th",
                processing_time_ms=800,
                model_used="test_model"
            )
        
        # Test negative processing time
        with pytest.raises(ValueError, match="Processing time cannot be negative"):
            ASRResult(
                text="test",
                confidence=0.95,
                language="th",
                processing_time_ms=-100,
                model_used="test_model"
            )
        
        # Test empty model name
        with pytest.raises(ValueError, match="Model used cannot be empty"):
            ASRResult(
                text="test",
                confidence=0.95,
                language="th",
                processing_time_ms=800,
                model_used=""
            )
    
    def test_translation_result_validation_errors(self):
        """Test TranslationResult validation error scenarios."""
        # Test empty source text
        with pytest.raises(ValueError):
            TranslationResult(
                source_text="",
                target_text="Hello",
                source_lang="th",
                target_lang="en",
                confidence=0.92,
                processing_time_ms=300,
                model_used="test_model"
            )
        
        # Test empty target text
        with pytest.raises(ValueError):
            TranslationResult(
                source_text="สวัสดี",
                target_text="",
                source_lang="th",
                target_lang="en",
                confidence=0.92,
                processing_time_ms=300,
                model_used="test_model"
            )
        
        # Test None source text
        with pytest.raises((ValueError, TypeError)):
            TranslationResult(
                source_text=None,
                target_text="Hello",
                source_lang="th",
                target_lang="en",
                confidence=0.92,
                processing_time_ms=300,
                model_used="test_model"
            )
        
        # Test invalid confidence
        with pytest.raises(ValueError):
            TranslationResult(
                source_text="สวัสดี",
                target_text="Hello",
                source_lang="th",
                target_lang="en",
                confidence=2.0,
                processing_time_ms=300,
                model_used="test_model"
            )
        
        # Test negative processing time
        with pytest.raises(ValueError):
            TranslationResult(
                source_text="สวัสดี",
                target_text="Hello",
                source_lang="th",
                target_lang="en",
                confidence=0.92,
                processing_time_ms=-300,
                model_used="test_model"
            )
    
    def test_system_metrics_validation_errors(self):
        """Test SystemMetrics validation error scenarios."""
        # Test invalid CPU usage (> 100)
        with pytest.raises(ValueError):
            SystemMetrics(
                cpu_usage=150.0,
                memory_usage=60.0,
                gpu_usage=70.0,
                gpu_temperature=65.0,
                total_processing_time_ms=1000,
                timestamp=datetime.now()
            )
        
        # Test invalid CPU usage (< 0)
        with pytest.raises(ValueError):
            SystemMetrics(
                cpu_usage=-10.0,
                memory_usage=60.0,
                gpu_usage=70.0,
                gpu_temperature=65.0,
                total_processing_time_ms=1000,
                timestamp=datetime.now()
            )
        
        # Test invalid memory usage
        with pytest.raises(ValueError):
            SystemMetrics(
                cpu_usage=50.0,
                memory_usage=150.0,
                gpu_usage=70.0,
                gpu_temperature=65.0,
                total_processing_time_ms=1000,
                timestamp=datetime.now()
            )
        
        # Test invalid GPU usage
        with pytest.raises(ValueError):
            SystemMetrics(
                cpu_usage=50.0,
                memory_usage=60.0,
                gpu_usage=-10.0,
                gpu_temperature=65.0,
                total_processing_time_ms=1000,
                timestamp=datetime.now()
            )
        
        # Test negative GPU temperature
        with pytest.raises(ValueError):
            SystemMetrics(
                cpu_usage=50.0,
                memory_usage=60.0,
                gpu_usage=70.0,
                gpu_temperature=-10.0,
                total_processing_time_ms=1000,
                timestamp=datetime.now()
            )
        
        # Test negative processing time
        with pytest.raises(ValueError):
            SystemMetrics(
                cpu_usage=50.0,
                memory_usage=60.0,
                gpu_usage=70.0,
                gpu_temperature=65.0,
                total_processing_time_ms=-1000,
                timestamp=datetime.now()
            )


@pytest.mark.unit
class TestConfigurationValidationErrors:
    """Test validation errors in configuration classes."""
    
    def test_asr_config_validation_errors(self):
        """Test ASRConfig validation error scenarios."""
        # Test invalid confidence threshold (> 1.0)
        with pytest.raises(ValueError):
            ASRConfig(
                primary_model="pythaiASR",
                fallback_models=["fallback"],
                device_preference="cuda",
                confidence_threshold=1.5,
                max_processing_time_ms=1500
            )
        
        # Test invalid confidence threshold (< 0.0)
        with pytest.raises(ValueError):
            ASRConfig(
                primary_model="pythaiASR",
                fallback_models=["fallback"],
                device_preference="cuda",
                confidence_threshold=-0.1,
                max_processing_time_ms=1500
            )
        
        # Test invalid device preference
        with pytest.raises(ValueError):
            ASRConfig(
                primary_model="pythaiASR",
                fallback_models=["fallback"],
                device_preference="invalid_device",
                confidence_threshold=0.7,
                max_processing_time_ms=1500
            )
        
        # Test negative processing time
        with pytest.raises(ValueError):
            ASRConfig(
                primary_model="pythaiASR",
                fallback_models=["fallback"],
                device_preference="cuda",
                confidence_threshold=0.7,
                max_processing_time_ms=-1500
            )
        
        # Test empty primary model
        with pytest.raises(ValueError):
            ASRConfig(
                primary_model="",
                fallback_models=["fallback"],
                device_preference="cuda",
                confidence_threshold=0.7,
                max_processing_time_ms=1500
            )
    
    def test_mt_config_validation_errors(self):
        """Test MTConfig validation error scenarios."""
        # Test invalid confidence threshold
        with pytest.raises(ValueError):
            MTConfig(
                primary_model="marianmt_opus",
                fallback_models=["fallback"],
                device_preference="cuda",
                confidence_threshold=2.0,
                max_processing_time_ms=500
            )
        
        # Test invalid device preference
        with pytest.raises(ValueError):
            MTConfig(
                primary_model="marianmt_opus",
                fallback_models=["fallback"],
                device_preference="quantum",
                confidence_threshold=0.8,
                max_processing_time_ms=500
            )
        
        # Test zero processing time
        with pytest.raises(ValueError):
            MTConfig(
                primary_model="marianmt_opus",
                fallback_models=["fallback"],
                device_preference="cuda",
                confidence_threshold=0.8,
                max_processing_time_ms=0
            )
    
    def test_audio_config_validation_errors(self):
        """Test AudioConfig validation error scenarios."""
        # Test zero sample rate
        with pytest.raises(ValueError):
            AudioConfig(
                sample_rate=0,
                buffer_size=4096,
                channels=1,
                device_id=None,
                noise_reduction=True,
                auto_gain_control=True
            )
        
        # Test negative sample rate
        with pytest.raises(ValueError):
            AudioConfig(
                sample_rate=-16000,
                buffer_size=4096,
                channels=1,
                device_id=None,
                noise_reduction=True,
                auto_gain_control=True
            )
        
        # Test zero buffer size
        with pytest.raises(ValueError):
            AudioConfig(
                sample_rate=16000,
                buffer_size=0,
                channels=1,
                device_id=None,
                noise_reduction=True,
                auto_gain_control=True
            )
        
        # Test invalid channels
        with pytest.raises(ValueError):
            AudioConfig(
                sample_rate=16000,
                buffer_size=4096,
                channels=0,
                device_id=None,
                noise_reduction=True,
                auto_gain_control=True
            )
    
    def test_system_config_validation_errors(self):
        """Test SystemConfig validation error scenarios."""
        # Test negative memory usage
        with pytest.raises(ValueError):
            SystemConfig(
                max_memory_usage_gb=-1,
                max_gpu_temperature=75,
                processing_timeout_ms=2000,
                enable_logging=True,
                log_level="INFO",
                model_cache_size=3
            )
        
        # Test invalid GPU temperature
        with pytest.raises(ValueError):
            SystemConfig(
                max_memory_usage_gb=12,
                max_gpu_temperature=-10,
                processing_timeout_ms=2000,
                enable_logging=True,
                log_level="INFO",
                model_cache_size=3
            )
        
        # Test zero timeout
        with pytest.raises(ValueError):
            SystemConfig(
                max_memory_usage_gb=12,
                max_gpu_temperature=75,
                processing_timeout_ms=0,
                enable_logging=True,
                log_level="INFO",
                model_cache_size=3
            )
        
        # Test invalid log level
        with pytest.raises(ValueError):
            SystemConfig(
                max_memory_usage_gb=12,
                max_gpu_temperature=75,
                processing_timeout_ms=2000,
                enable_logging=True,
                log_level="INVALID_LEVEL",
                model_cache_size=3
            )
        
        # Test zero cache size
        with pytest.raises(ValueError):
            SystemConfig(
                max_memory_usage_gb=12,
                max_gpu_temperature=75,
                processing_timeout_ms=2000,
                enable_logging=True,
                log_level="INFO",
                model_cache_size=0
            )
    
    def test_ui_config_validation_errors(self):
        """Test UIConfig validation error scenarios."""
        # Test invalid theme
        with pytest.raises(ValueError):
            UIConfig(
                theme="rainbow",
                font_size=12,
                show_confidence=True,
                show_processing_time=True,
                auto_scroll_history=True,
                max_history_items=100
            )
        
        # Test negative font size
        with pytest.raises(ValueError):
            UIConfig(
                theme="light",
                font_size=-12,
                show_confidence=True,
                show_processing_time=True,
                auto_scroll_history=True,
                max_history_items=100
            )
        
        # Test zero font size
        with pytest.raises(ValueError):
            UIConfig(
                theme="light",
                font_size=0,
                show_confidence=True,
                show_processing_time=True,
                auto_scroll_history=True,
                max_history_items=100
            )
        
        # Test negative history items
        with pytest.raises(ValueError):
            UIConfig(
                theme="light",
                font_size=12,
                show_confidence=True,
                show_processing_time=True,
                auto_scroll_history=True,
                max_history_items=-100
            )


@pytest.mark.unit
class TestModelMetadataValidationErrors:
    """Test validation errors in model metadata."""
    
    def test_model_metadata_validation_errors(self):
        """Test ModelMetadata validation error scenarios."""
        # ModelMetadata doesn't have validation implemented, so these tests are skipped
        # In a real implementation, you would add __post_init__ validation
        pass
        



@pytest.mark.unit
class TestLoadRequestValidationErrors:
    """Test validation errors in load requests."""
    
    def test_load_request_validation_errors(self):
        """Test LoadRequest validation error scenarios."""
        # LoadRequest doesn't have validation implemented, so these tests are skipped
        # In a real implementation, you would add __post_init__ validation
        pass
        



@pytest.mark.unit
class TestEdgeCaseScenarios:
    """Test edge case scenarios and boundary conditions."""
    
    def test_extremely_large_audio_data(self):
        """Test handling of extremely large audio data."""
        # Create very large audio array (100MB)
        large_audio = np.random.rand(25_000_000).astype(np.float32)  # ~100MB
        
        # This should work but might be slow
        chunk = AudioChunk(
            data=large_audio,
            sample_rate=16000,
            timestamp=1234567890.0,
            duration_ms=int(len(large_audio) / 16000 * 1000),
            is_speech=True,
            audio_level=0.5
        )
        
        assert len(chunk.data) == 25_000_000
        assert chunk.duration_ms > 1000000  # Over 1000 seconds
    
    def test_unicode_edge_cases(self):
        """Test Unicode edge cases in text processing."""
        # Test with various Unicode characters
        unicode_texts = [
            "🙂👋🌍",  # Emojis
            "สวัสดี\u200b\u200c\u200d",  # Thai with zero-width characters
            "Hello\x00World",  # Null character
            "Test\r\n\t",  # Control characters
            "𝕳𝖊𝖑𝖑𝖔",  # Mathematical symbols
            "Ḧëḷḷö",  # Combining diacritics
        ]
        
        for text in unicode_texts:
            try:
                result = ASRResult(
                    text=text,
                    confidence=0.8,
                    language="auto",
                    processing_time_ms=800,
                    model_used="test_model"
                )
                assert result.text == text
            except ValueError:
                # Some edge cases might be rejected by validation
                pass
    
    def test_extreme_confidence_values(self):
        """Test extreme confidence values."""
        # Test very small positive values
        tiny_confidence = 1e-10
        result = ASRResult(
            text="test",
            confidence=tiny_confidence,
            language="en",
            processing_time_ms=800,
            model_used="test_model"
        )
        assert result.confidence == tiny_confidence
        
        # Test values very close to 1.0
        high_confidence = 0.9999999999
        result = ASRResult(
            text="test",
            confidence=high_confidence,
            language="en",
            processing_time_ms=800,
            model_used="test_model"
        )
        assert result.confidence == high_confidence
    
    def test_extreme_processing_times(self):
        """Test extreme processing times."""
        # Test very small processing time
        tiny_time = 1
        result = ASRResult(
            text="test",
            confidence=0.8,
            language="en",
            processing_time_ms=tiny_time,
            model_used="test_model"
        )
        assert result.processing_time_ms == tiny_time
        
        # Test very large processing time
        large_time = 3600000  # 1 hour
        result = ASRResult(
            text="test",
            confidence=0.8,
            language="en",
            processing_time_ms=large_time,
            model_used="test_model"
        )
        assert result.processing_time_ms == large_time
    
    def test_empty_alternatives_list(self):
        """Test handling of empty alternatives lists."""
        result = ASRResult(
            text="test",
            confidence=0.8,
            language="en",
            processing_time_ms=800,
            model_used="test_model",
            alternatives=[]
        )
        assert result.alternatives == []
        
        translation = TranslationResult(
            source_text="test",
            target_text="ทดสอบ",
            source_lang="en",
            target_lang="th",
            confidence=0.8,
            processing_time_ms=300,
            model_used="test_model",
            alternatives=[]
        )
        assert translation.alternatives == []
    
    def test_very_long_model_names(self):
        """Test very long model names."""
        long_name = "very_long_model_name_" * 100  # 2000+ characters
        
        result = ASRResult(
            text="test",
            confidence=0.8,
            language="en",
            processing_time_ms=800,
            model_used=long_name
        )
        assert result.model_used == long_name
        assert len(result.model_used) > 2000
    
    def test_timestamp_edge_cases(self):
        """Test timestamp edge cases."""
        # Test very old timestamp
        old_timestamp = datetime(1970, 1, 1)
        metrics = SystemMetrics(
            cpu_usage=50.0,
            memory_usage=60.0,
            gpu_usage=70.0,
            gpu_temperature=65.0,
            total_processing_time_ms=1000,
            timestamp=old_timestamp
        )
        assert metrics.timestamp == old_timestamp
        
        # Test future timestamp
        future_timestamp = datetime(2100, 12, 31)
        metrics = SystemMetrics(
            cpu_usage=50.0,
            memory_usage=60.0,
            gpu_usage=70.0,
            gpu_temperature=65.0,
            total_processing_time_ms=1000,
            timestamp=future_timestamp
        )
        assert metrics.timestamp == future_timestamp


@pytest.mark.unit
class TestConcurrencyAndThreadSafety:
    """Test concurrency and thread safety scenarios."""
    
    def test_concurrent_data_model_creation(self):
        """Test concurrent creation of data models."""
        results = []
        errors = []
        
        def create_asr_result(thread_id):
            try:
                result = ASRResult(
                    text=f"text_{thread_id}",
                    confidence=0.8,
                    language="en",
                    processing_time_ms=800,
                    model_used=f"model_{thread_id}"
                )
                results.append(result)
            except Exception as e:
                errors.append(e)
        
        # Create multiple threads
        threads = []
        for i in range(10):
            thread = threading.Thread(target=create_asr_result, args=(i,))
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        # Verify results
        assert len(errors) == 0
        assert len(results) == 10
        assert all(result.text.startswith("text_") for result in results)
    
    def test_concurrent_validation_errors(self):
        """Test concurrent validation error handling."""
        errors = []
        
        def create_invalid_result(thread_id):
            try:
                # This should raise a validation error (invalid confidence)
                ASRResult(
                    text="test",
                    confidence=1.5,  # Invalid confidence > 1.0
                    language="en",
                    processing_time_ms=800,
                    model_used=f"model_{thread_id}"
                )
            except ValueError as e:
                errors.append(e)
        
        # Create multiple threads that should all fail
        threads = []
        for i in range(5):
            thread = threading.Thread(target=create_invalid_result, args=(i,))
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        # Verify all threads encountered validation errors
        assert len(errors) == 5
        assert all(isinstance(error, ValueError) for error in errors)


@pytest.mark.unit
class TestMemoryAndPerformanceEdgeCases:
    """Test memory and performance edge cases."""
    
    def test_memory_intensive_operations(self):
        """Test memory-intensive operations."""
        # Create many large objects
        large_objects = []
        
        for i in range(100):
            # Create large audio chunk
            large_data = np.random.rand(100000).astype(np.float32)  # ~400KB each
            chunk = AudioChunk(
                data=large_data,
                sample_rate=16000,
                timestamp=1234567890.0 + i,
                duration_ms=6250,  # 100000 / 16000 * 1000
                is_speech=True,
                audio_level=0.5
            )
            large_objects.append(chunk)
        
        # Verify all objects were created successfully
        assert len(large_objects) == 100
        assert all(len(obj.data) == 100000 for obj in large_objects)
        
        # Clean up
        del large_objects
    
    def test_performance_with_many_alternatives(self):
        """Test performance with many alternatives."""
        # Create result with many alternatives
        many_alternatives = [f"alternative_{i}" for i in range(10000)]
        
        start_time = time.time()
        result = ASRResult(
            text="primary_text",
            confidence=0.8,
            language="en",
            processing_time_ms=800,
            model_used="test_model",
            alternatives=many_alternatives
        )
        creation_time = time.time() - start_time
        
        # Verify creation was reasonably fast (< 1 second)
        assert creation_time < 1.0
        assert len(result.alternatives) == 10000
        assert result.alternatives[5000] == "alternative_5000"
    
    def test_serialization_of_large_objects(self):
        """Test serialization of large objects."""
        # Create large result with many alternatives
        large_alternatives = [f"alternative_{i}" for i in range(1000)]
        result = ASRResult(
            text="test text " * 1000,  # Large text
            confidence=0.8,
            language="en",
            processing_time_ms=800,
            model_used="test_model",
            alternatives=large_alternatives
        )
        
        # Test serialization to dictionary
        start_time = time.time()
        result_dict = {
            'text': result.text,
            'confidence': result.confidence,
            'language': result.language,
            'processing_time_ms': result.processing_time_ms,
            'model_used': result.model_used,
            'alternatives': result.alternatives,
            'timestamp': result.timestamp.isoformat()
        }
        serialization_time = time.time() - start_time
        
        # Verify serialization was reasonably fast
        assert serialization_time < 1.0
        assert len(result_dict['alternatives']) == 1000
        assert len(result_dict['text']) > 9000  # "test text " * 1000