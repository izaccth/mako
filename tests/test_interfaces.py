"""Tests for all system interfaces."""

import pytest
import numpy as np
from abc import ABC
from datetime import datetime

from src.asr.interfaces import IASRBackend
from src.mt.interfaces import IMTBackend
from src.audio.interfaces import IAudioProcessor
from src.models.interfaces import IModelManager
from src.audio.data_models import AudioChunk, ASRResult, TranslationResult
from src.models.data_models import ModelMetadata, ModelType, DeviceType, LoadRequest


class TestASRInterfaces:
    """Test ASR interface definitions."""
    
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
            'transcribe_batch',
            'get_supported_languages',
            'get_model_metadata',
            'is_model_loaded',
            'unload_model',
            'get_health_status'
        ]
        
        for method_name in required_methods:
            assert hasattr(IASRBackend, method_name)
            method = getattr(IASRBackend, method_name)
            assert getattr(method, '__isabstractmethod__', False)


class TestMTInterfaces:
    """Test MT interface definitions."""
    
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
            'translate_from_asr',
            'translate_batch',
            'get_supported_pairs',
            'get_model_metadata',
            'is_model_loaded',
            'unload_model',
            'get_health_status'
        ]
        
        for method_name in required_methods:
            assert hasattr(IMTBackend, method_name)
            method = getattr(IMTBackend, method_name)
            assert getattr(method, '__isabstractmethod__', False)


class TestAudioProcessorInterface:
    """Test audio processor interface definitions."""
    
    def test_audio_processor_interface(self):
        """Test that IAudioProcessor is properly defined as abstract."""
        assert issubclass(IAudioProcessor, ABC)
        
        # Test that we can't instantiate the interface directly
        with pytest.raises(TypeError):
            IAudioProcessor()
    
    def test_audio_processor_methods(self):
        """Test that IAudioProcessor has required abstract methods."""
        required_methods = [
            'start_capture',
            'stop_capture',
            'is_capturing',
            'get_audio_chunk',
            'get_audio_stream',
            'configure_audio',
            'get_available_devices',
            'set_device',
            'get_audio_level',
            'enable_voice_activity_detection',
            'get_health_status'
        ]
        
        for method_name in required_methods:
            assert hasattr(IAudioProcessor, method_name)
            method = getattr(IAudioProcessor, method_name)
            assert getattr(method, '__isabstractmethod__', False)


class TestModelManagerInterface:
    """Test model manager interface definitions."""
    
    def test_model_manager_interface(self):
        """Test that IModelManager is properly defined as abstract."""
        assert issubclass(IModelManager, ABC)
        
        # Test that we can't instantiate the interface directly
        with pytest.raises(TypeError):
            IModelManager()
    
    def test_model_manager_methods(self):
        """Test that IModelManager has required abstract methods."""
        required_methods = [
            'load_model',
            'unload_model',
            'get_model',
            'is_model_loaded',
            'get_loaded_models',
            'get_available_models',
            'get_model_metadata',
            'get_resource_info',
            'get_model_health',
            'cleanup_unused_models',
            'set_cache_size',
            'get_cache_stats'
        ]
        
        for method_name in required_methods:
            assert hasattr(IModelManager, method_name)
            method = getattr(IModelManager, method_name)
            assert getattr(method, '__isabstractmethod__', False)


class TestInterfaceIntegration:
    """Test interface integration and compatibility."""
    
    def test_all_interfaces_are_abstract(self):
        """Test that all interfaces are properly abstract."""
        interfaces = [IASRBackend, IMTBackend, IAudioProcessor, IModelManager]
        
        for interface in interfaces:
            assert issubclass(interface, ABC)
            with pytest.raises(TypeError):
                interface()
    
    def test_data_model_compatibility(self):
        """Test that data models work with interfaces."""
        # Test AudioChunk creation
        audio_chunk = AudioChunk(
            data=np.array([0.1, 0.2, 0.3]),
            sample_rate=16000,
            timestamp=1234567890.0,
            duration_ms=100,
            is_speech=True,
            audio_level=0.5
        )
        assert audio_chunk.data is not None
        
        # Test ASRResult creation
        asr_result = ASRResult(
            text="Hello",
            confidence=0.95,
            language="en",
            processing_time_ms=800,
            model_used="test_model"
        )
        assert asr_result.text == "Hello"
        
        # Test TranslationResult creation
        translation_result = TranslationResult(
            source_text="Hello",
            target_text="สวัสดี",
            source_lang="en",
            target_lang="th",
            confidence=0.92,
            processing_time_ms=300,
            model_used="test_model"
        )
        assert translation_result.source_text == "Hello"
        
        # Test LoadRequest creation
        load_request = LoadRequest(
            model_name="test_model",
            model_type=ModelType.ASR,
            device_preference=DeviceType.AUTO
        )
        assert load_request.model_name == "test_model"