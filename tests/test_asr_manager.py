"""Unit tests for ASR Manager."""

import pytest
import numpy as np
import time
from unittest.mock import Mock, patch
from datetime import datetime

from src.asr.manager import ASRManager, ASRModelType
from src.audio.data_models import AudioChunk, ASRResult


class TestASRManager:
    """Test cases for ASRManager."""
    
    @pytest.fixture
    def manager(self):
        """Create an ASRManager instance."""
        return ASRManager()
    
    @pytest.fixture
    def sample_audio_chunk(self):
        """Create a sample audio chunk for testing."""
        sample_rate = 16000
        duration = 1.0
        samples = int(sample_rate * duration)
        audio_data = np.random.randn(samples).astype(np.float32) * 0.1
        
        return AudioChunk(
            data=audio_data,
            sample_rate=sample_rate,
            timestamp=time.time(),
            duration_ms=int(duration * 1000),
            is_speech=True,
            audio_level=0.5
        )
    
    def test_init(self, manager):
        """Test manager initialization."""
        assert len(manager.backends) == 3
        assert ASRModelType.PYTHAISR in manager.backends
        assert ASRModelType.THONBURIAN_WHISPER in manager.backends
        assert ASRModelType.FASTER_WHISPER in manager.backends
        
        # Backends are initialized as None (lazy loading)
        for backend in manager.backends.values():
            assert backend is None
        
        assert manager.current_backend is None
        assert manager.current_model_type is None
        assert manager.confidence_threshold == 0.7
        assert not manager.is_model_loaded()
    
    def test_get_available_models(self, manager):
        """Test getting available models."""
        models = manager.get_available_models()
        assert len(models) == 3
        assert ASRModelType.PYTHAISR in models
        assert ASRModelType.THONBURIAN_WHISPER in models
        assert ASRModelType.FASTER_WHISPER in models
    
    def test_get_current_model_none(self, manager):
        """Test getting current model when none loaded."""
        assert manager.get_current_model() is None
    
    def test_transcribe_without_model(self, manager, sample_audio_chunk):
        """Test transcription without loaded model."""
        with pytest.raises(RuntimeError, match="No ASR model loaded"):
            manager.transcribe(sample_audio_chunk)
    
    def test_transcribe_batch_without_model(self, manager, sample_audio_chunk):
        """Test batch transcription without loaded model."""
        with pytest.raises(RuntimeError, match="No ASR model loaded"):
            manager.transcribe_batch([sample_audio_chunk])
    
    def test_set_confidence_threshold(self, manager):
        """Test setting confidence threshold."""
        manager.set_confidence_threshold(0.8)
        assert manager.confidence_threshold == 0.8
        
        manager.set_confidence_threshold(0.0)
        assert manager.confidence_threshold == 0.0
        
        manager.set_confidence_threshold(1.0)
        assert manager.confidence_threshold == 1.0
        
        with pytest.raises(ValueError, match="Confidence threshold must be between 0.0 and 1.0"):
            manager.set_confidence_threshold(-0.1)
        
        with pytest.raises(ValueError, match="Confidence threshold must be between 0.0 and 1.0"):
            manager.set_confidence_threshold(1.1)
    
    def test_get_supported_languages_no_model(self, manager):
        """Test getting supported languages without loaded model."""
        languages = manager.get_supported_languages()
        assert languages == []
    
    def test_unload_all_models(self, manager):
        """Test unloading all models."""
        # Mock backends - replace None with Mock objects
        mock_backends = {}
        for model_type in ASRModelType:
            mock_backend = Mock()
            mock_backend.unload_model = Mock()
            mock_backends[model_type] = mock_backend
            manager.backends[model_type] = mock_backend
        
        manager.current_backend = Mock()
        manager.current_model_type = ASRModelType.PYTHAISR
        
        manager.unload_all_models()
        
        # Verify all backends were unloaded
        for mock_backend in mock_backends.values():
            mock_backend.unload_model.assert_called_once()
        
        assert manager.current_backend is None
        assert manager.current_model_type is None
    
    def test_get_performance_stats_empty(self, manager):
        """Test getting performance stats when no data."""
        stats = manager.get_performance_stats()
        
        assert len(stats) == 3
        for model_type in ASRModelType:
            assert model_type.value in stats
            assert stats[model_type.value]["average_time"] == 0.0
            assert stats[model_type.value]["total_calls"] == 0
    
    def test_record_performance(self, manager):
        """Test recording performance metrics."""
        model_type = ASRModelType.PYTHAISR
        
        # Record some performance data
        manager._record_performance(model_type, 1.5)
        manager._record_performance(model_type, 2.0)
        manager._record_performance(model_type, 1.0)
        
        stats = manager.get_performance_stats()
        assert stats[model_type.value]["total_calls"] == 3
        assert stats[model_type.value]["average_time"] == 1.5
        assert stats[model_type.value]["min_time"] == 1.0
        assert stats[model_type.value]["max_time"] == 2.0
    
    def test_record_performance_limit(self, manager):
        """Test performance recording limit."""
        model_type = ASRModelType.PYTHAISR
        
        # Record more than 100 measurements
        for i in range(150):
            manager._record_performance(model_type, float(i))
        
        # Should keep only last 100
        assert len(manager.performance_history[model_type]) == 100
        assert manager.performance_history[model_type][0] == 50.0  # First of last 100
        assert manager.performance_history[model_type][-1] == 149.0  # Last recorded
    
    @patch.object(ASRManager, '_try_fallback')
    def test_transcribe_with_mock_backend(self, mock_fallback, manager, sample_audio_chunk):
        """Test transcription with mocked backend."""
        # Mock backend
        mock_backend = Mock()
        mock_result = ASRResult(
            text="สวัสดี",
            confidence=0.9,
            language="th",
            processing_time_ms=800,
            model_used="mock_model",
            alternatives=[]
        )
        mock_backend.transcribe.return_value = mock_result
        mock_backend.is_model_loaded.return_value = True
        # Mock get_health_status to return a proper dictionary
        mock_backend.get_health_status.return_value = {
            "is_healthy": True,
            "model_loaded": True,
            "device": "cpu"
        }
        
        # Set up manager
        manager.current_backend = mock_backend
        manager.current_model_type = ASRModelType.PYTHAISR
        
        # Transcribe
        result = manager.transcribe(sample_audio_chunk)
        
        # Verify
        assert result.text == "สวัสดี"
        assert result.confidence == 0.9
        mock_backend.transcribe.assert_called_once_with(sample_audio_chunk)
        mock_fallback.assert_not_called()  # High confidence, no fallback needed
    
    @patch.object(ASRManager, '_try_fallback')
    def test_transcribe_low_confidence_fallback(self, mock_fallback, manager, sample_audio_chunk):
        """Test transcription with low confidence triggering fallback."""
        # Mock backend with low confidence result
        mock_backend = Mock()
        low_confidence_result = ASRResult(
            text="unclear",
            confidence=0.5,  # Below threshold
            language="th",
            processing_time_ms=800,
            model_used="mock_model",
            alternatives=[]
        )
        mock_backend.transcribe.return_value = low_confidence_result
        mock_backend.is_model_loaded.return_value = True
        # Mock get_health_status to return a proper dictionary
        mock_backend.get_health_status.return_value = {
            "is_healthy": True,
            "model_loaded": True,
            "device": "cpu"
        }
        
        # Mock fallback with better result
        better_result = ASRResult(
            text="สวัสดี",
            confidence=0.9,
            language="th",
            processing_time_ms=1000,
            model_used="fallback_model",
            alternatives=[]
        )
        mock_fallback.return_value = better_result
        
        # Set up manager
        manager.current_backend = mock_backend
        manager.current_model_type = ASRModelType.PYTHAISR
        
        # Transcribe
        result = manager.transcribe(sample_audio_chunk)
        
        # Verify fallback was used
        assert result.text == "สวัสดี"
        assert result.confidence == 0.9
        assert result.model_used == "fallback_model"
        mock_fallback.assert_called_once_with(sample_audio_chunk)
    
    def test_transcribe_batch_with_mock_backend(self, manager, sample_audio_chunk):
        """Test batch transcription with mocked backend."""
        # Mock backend
        mock_backend = Mock()
        mock_result = ASRResult(
            text="สวัสดี",
            confidence=0.9,
            language="th",
            processing_time_ms=800,
            model_used="mock_model",
            alternatives=[]
        )
        
        # Mock backend methods properly
        mock_backend.transcribe_batch.return_value = [mock_result, mock_result]
        mock_backend.is_model_loaded.return_value = True
        # Mock get_health_status to return a proper dictionary
        mock_backend.get_health_status.return_value = {
            "is_healthy": True,
            "model_loaded": True,
            "device": "cpu"
        }
        
        manager.current_backend = mock_backend
        manager.current_model_type = ASRModelType.PYTHAISR
        
        # Create multiple chunks
        chunks = [sample_audio_chunk, sample_audio_chunk]
        
        # Transcribe batch
        results = manager.transcribe_batch(chunks)
        
        # Verify
        assert len(results) == 2
        assert all(r.text == "สวัสดี" for r in results)
        mock_backend.transcribe_batch.assert_called_once_with(chunks)
    
    def test_get_model_health(self, manager):
        """Test getting model health status."""
        # Mock backends - replace None with Mock objects
        for model_type in ASRModelType:
            mock_backend = Mock()
            mock_backend.get_health_status = Mock(return_value={
                "is_healthy": True,
                "model_loaded": False,
                "device": "cpu"
            })
            manager.backends[model_type] = mock_backend
        
        manager.current_model_type = ASRModelType.PYTHAISR
        
        health = manager.get_model_health()
        
        # Verify structure
        assert "current_model" in health
        assert "performance_history" in health
        assert health["current_model"] == ASRModelType.PYTHAISR.value
        
        # Verify all model types are included
        for model_type in ASRModelType:
            assert model_type.value in health
            assert health[model_type.value]["is_healthy"] is True
    
    def test_try_fallback_no_loaded_models(self, manager, sample_audio_chunk):
        """Test fallback when no other models are loaded."""
        # Mock all backends as not loaded - replace None with Mock objects
        for model_type in ASRModelType:
            mock_backend = Mock()
            mock_backend.is_model_loaded = Mock(return_value=False)
            manager.backends[model_type] = mock_backend
        
        manager.current_model_type = ASRModelType.PYTHAISR
        
        result = manager._try_fallback(sample_audio_chunk)
        assert result is None
    
    def test_try_fallback_success(self, manager, sample_audio_chunk):
        """Test successful fallback."""
        # Mock current model type
        manager.current_model_type = ASRModelType.PYTHAISR
        
        # Mock fallback backend - replace None with Mock object
        fallback_backend = Mock()
        fallback_backend.is_model_loaded = Mock(return_value=True)
        fallback_result = ASRResult(
            text="สวัสดี",
            confidence=0.9,
            language="th",
            processing_time_ms=1000,
            model_used="fallback_model",
            alternatives=[]
        )
        fallback_backend.transcribe = Mock(return_value=fallback_result)
        # Mock get_health_status to return a proper dictionary
        fallback_backend.get_health_status.return_value = {
            "is_healthy": True,
            "model_loaded": True,
            "device": "cpu"
        }
        manager.backends[ASRModelType.THONBURIAN_WHISPER] = fallback_backend
        
        # Mock other backends as not loaded - replace None with Mock objects
        for model_type in ASRModelType:
            if model_type != ASRModelType.THONBURIAN_WHISPER:
                mock_backend = Mock()
                mock_backend.is_model_loaded = Mock(return_value=False)
                manager.backends[model_type] = mock_backend
        
        result = manager._try_fallback(sample_audio_chunk)
        
        assert result is not None
        assert result.text == "สวัสดี"
        assert result.confidence == 0.9
        fallback_backend.transcribe.assert_called_once_with(sample_audio_chunk)


class TestASRManagerIntegration:
    """Integration tests for ASR Manager."""
    
    @pytest.fixture
    def manager(self):
        """Create an ASRManager instance."""
        return ASRManager()
    
    def test_model_type_enum(self):
        """Test ASRModelType enum values."""
        assert ASRModelType.PYTHAISR.value == "pythaiASR"
        assert ASRModelType.THONBURIAN_WHISPER.value == "thonburian_whisper"
        assert ASRModelType.FASTER_WHISPER.value == "faster_whisper"
    
    def test_fallback_order(self):
        """Test default fallback order."""
        manager = ASRManager()
        
        expected_order = [
            ASRModelType.PYTHAISR,
            ASRModelType.THONBURIAN_WHISPER,
            ASRModelType.FASTER_WHISPER,
        ]
        
        assert manager.fallback_order == expected_order
    
    def test_manager_backend_consistency(self):
        """Test that manager has backends for all model types."""
        manager = ASRManager()
        
        for model_type in ASRModelType:
            assert model_type in manager.backends
            # Backends are initialized as None and created lazily
            assert manager.backends[model_type] is None
    
    def test_default_model_names(self):
        """Test that default model names are configured for all backends."""
        manager = ASRManager()
        
        expected_models = {
            ASRModelType.PYTHAISR: "airesearch/wav2vec2-large-xlsr-53-th",
            ASRModelType.THONBURIAN_WHISPER: "biodatlab/whisper-th-medium-combined",
            ASRModelType.FASTER_WHISPER: "base",
        }
        
        assert manager.default_model_names == expected_models
    
    @patch.object(ASRManager, '_record_model_health')
    def test_load_model_with_specific_type(self, mock_record_health, manager):
        """Test loading a specific model type."""
        # Mock backend
        mock_backend = Mock()
        mock_backend.load_model.return_value = True
        mock_backend.get_health_status.return_value = {"is_healthy": True}
        
        manager.backends[ASRModelType.PYTHAISR] = mock_backend
        
        # Load specific model
        result = manager.load_model(model_type=ASRModelType.PYTHAISR, device="cpu")
        
        assert result is True
        assert manager.current_model_type == ASRModelType.PYTHAISR
        assert manager.current_backend == mock_backend
        
        # Verify correct model name was passed
        mock_backend.load_model.assert_called_once_with(
            model_name="airesearch/wav2vec2-large-xlsr-53-th",
            device="cpu"
        )
        mock_record_health.assert_called_once()
    
    @patch.object(ASRManager, '_record_model_health')
    def test_load_model_with_custom_name(self, mock_record_health, manager):
        """Test loading a model with custom name."""
        # Mock backend
        mock_backend = Mock()
        mock_backend.load_model.return_value = True
        mock_backend.get_health_status.return_value = {"is_healthy": True}
        
        manager.backends[ASRModelType.FASTER_WHISPER] = mock_backend
        
        # Load with custom model name
        custom_model = "large-v2"
        result = manager.load_model(
            model_type=ASRModelType.FASTER_WHISPER,
            model_name=custom_model,
            device="cuda"
        )
        
        assert result is True
        mock_backend.load_model.assert_called_once_with(
            model_name=custom_model,
            device="cuda"
        )
    
    def test_load_model_fallback_sequence(self, manager):
        """Test model loading fallback sequence."""
        # Mock backends - first two fail, third succeeds
        for i, model_type in enumerate(ASRModelType):
            mock_backend = Mock()
            mock_backend.load_model.return_value = (i == 2)  # Only third succeeds
            if i == 2:
                mock_backend.get_health_status.return_value = {"is_healthy": True}
            manager.backends[model_type] = mock_backend
        
        # Load without specifying type (should use fallback)
        result = manager.load_model(device="auto")
        
        assert result is True
        assert manager.current_model_type == ASRModelType.FASTER_WHISPER
        
        # Verify all backends were tried in order
        for model_type in ASRModelType:
            manager.backends[model_type].load_model.assert_called_once()
    
    def test_switch_model_success(self, manager):
        """Test successful model switching."""
        # Setup initial model
        initial_backend = Mock()
        initial_backend.unload_model = Mock()
        manager.current_backend = initial_backend
        manager.current_model_type = ASRModelType.PYTHAISR
        
        # Setup target model
        target_backend = Mock()
        target_backend.load_model.return_value = True
        target_backend.get_health_status.return_value = {"is_healthy": True}
        manager.backends[ASRModelType.THONBURIAN_WHISPER] = target_backend
        
        # Switch model
        result = manager.switch_model(ASRModelType.THONBURIAN_WHISPER, device="cpu")
        
        assert result is True
        assert manager.current_model_type == ASRModelType.THONBURIAN_WHISPER
        assert manager.current_backend == target_backend
        
        # Verify old model was unloaded
        initial_backend.unload_model.assert_called_once()
        
        # Verify new model was loaded
        target_backend.load_model.assert_called_once_with(
            model_name="biodatlab/whisper-th-medium-combined",
            device="cpu"
        )
    
    def test_switch_model_with_rollback(self, manager):
        """Test model switching with rollback on failure."""
        # Setup initial model
        initial_backend = Mock()
        initial_backend.unload_model = Mock()
        initial_backend.load_model.return_value = True  # For rollback
        manager.current_backend = initial_backend
        manager.current_model_type = ASRModelType.PYTHAISR
        
        # Setup failing target model
        target_backend = Mock()
        target_backend.load_model.return_value = False  # Fails to load
        manager.backends[ASRModelType.THONBURIAN_WHISPER] = target_backend
        
        # Switch model (should fail and rollback)
        result = manager.switch_model(ASRModelType.THONBURIAN_WHISPER, device="cpu")
        
        assert result is False
        # Should have rolled back to original model
        assert manager.current_model_type == ASRModelType.PYTHAISR
        assert manager.current_backend == initial_backend
        
        # Verify rollback attempt
        assert initial_backend.load_model.call_count == 1  # Rollback call
    
    def test_model_health_monitoring(self, manager):
        """Test model health monitoring functionality."""
        # Mock backend with health status
        mock_backend = Mock()
        health_status = {
            "is_healthy": True,
            "model_loaded": True,
            "device": "cuda",
            "error_count": 0
        }
        mock_backend.get_health_status.return_value = health_status
        
        manager.backends[ASRModelType.PYTHAISR] = mock_backend
        
        # Record health multiple times
        for i in range(5):
            manager._record_model_health(ASRModelType.PYTHAISR, health_status.copy())
        
        # Get comprehensive health status
        full_health = manager.get_model_health()
        
        assert "pythaiASR" in full_health
        assert full_health["current_model"] is None  # No model loaded yet
        assert "performance_history" in full_health
        assert "confidence_threshold" in full_health
        assert "fallback_order" in full_health
        
        # Check that health history was recorded
        assert len(manager.model_health_history[ASRModelType.PYTHAISR]) == 5
    
    def test_performance_analysis_and_recommendations(self, manager):
        """Test performance analysis and model recommendations."""
        # Record performance data for different models
        manager._record_performance(ASRModelType.PYTHAISR, 0.8)
        manager._record_performance(ASRModelType.PYTHAISR, 0.9)
        manager._record_performance(ASRModelType.PYTHAISR, 0.7)
        
        manager._record_performance(ASRModelType.THONBURIAN_WHISPER, 1.2)
        manager._record_performance(ASRModelType.THONBURIAN_WHISPER, 1.3)
        
        manager._record_performance(ASRModelType.FASTER_WHISPER, 1.0)
        manager._record_performance(ASRModelType.FASTER_WHISPER, 1.1)
        
        # Mock backend health status
        for model_type in ASRModelType:
            mock_backend = Mock()
            mock_backend.get_health_status.return_value = {"is_healthy": True}
            manager.backends[model_type] = mock_backend
        
        # Get recommendations
        recommendations = manager.get_model_recommendations()
        
        assert "recommended_model" in recommendations
        assert "reasons" in recommendations
        assert "performance_analysis" in recommendations
        
        # PyThaiASR should be recommended (fastest average time)
        assert recommendations["recommended_model"] == "pythaiASR"
        assert len(recommendations["reasons"]) > 0
        
        # Check performance analysis structure
        for model_type in ASRModelType:
            model_key = model_type.value
            if model_key in recommendations["performance_analysis"]:
                analysis = recommendations["performance_analysis"][model_key]
                assert "avg_processing_time_ms" in analysis
                assert "consistency_score" in analysis
                assert "health_score" in analysis
                assert "overall_score" in analysis
    
    def test_end_to_end_asr_pipeline(self, manager, sample_audio_chunk):
        """Test complete end-to-end ASR pipeline with model switching."""
        # Setup mock backends with different behaviors
        pythaisr_backend = Mock()
        pythaisr_result = ASRResult(
            text="สวัสดี",
            confidence=0.9,
            language="th",
            processing_time_ms=800,
            model_used="pythaiASR",
            alternatives=[]
        )
        pythaisr_backend.load_model.return_value = True
        pythaisr_backend.transcribe.return_value = pythaisr_result
        pythaisr_backend.get_health_status.return_value = {"is_healthy": True}
        pythaisr_backend.is_model_loaded.return_value = True
        
        whisper_backend = Mock()
        whisper_result = ASRResult(
            text="สวัสดีครับ",
            confidence=0.85,
            language="th",
            processing_time_ms=1200,
            model_used="thonburian_whisper",
            alternatives=[]
        )
        whisper_backend.load_model.return_value = True
        whisper_backend.transcribe.return_value = whisper_result
        whisper_backend.get_health_status.return_value = {"is_healthy": True}
        whisper_backend.is_model_loaded.return_value = True
        
        manager.backends[ASRModelType.PYTHAISR] = pythaisr_backend
        manager.backends[ASRModelType.THONBURIAN_WHISPER] = whisper_backend
        
        # Load initial model
        assert manager.load_model(model_type=ASRModelType.PYTHAISR) is True
        
        # Transcribe with initial model
        result1 = manager.transcribe(sample_audio_chunk)
        assert result1.text == "สวัสดี"
        assert result1.confidence == 0.9
        
        # Switch to different model
        assert manager.switch_model(ASRModelType.THONBURIAN_WHISPER) is True
        
        # Transcribe with new model
        result2 = manager.transcribe(sample_audio_chunk)
        assert result2.text == "สวัสดีครับ"
        assert result2.confidence == 0.85
        
        # Verify performance was recorded
        assert len(manager.performance_history[ASRModelType.PYTHAISR]) == 1
        assert len(manager.performance_history[ASRModelType.THONBURIAN_WHISPER]) == 1
        
        # Verify health was recorded
        assert len(manager.model_health_history[ASRModelType.PYTHAISR]) == 2  # Load + transcribe
        assert len(manager.model_health_history[ASRModelType.THONBURIAN_WHISPER]) == 2
    
    def test_confidence_based_fallback_integration(self, manager, sample_audio_chunk):
        """Test confidence-based fallback in realistic scenario."""
        # Setup primary backend with low confidence
        primary_backend = Mock()
        low_confidence_result = ASRResult(
            text="unclear",
            confidence=0.5,  # Below threshold
            language="th",
            processing_time_ms=800,
            model_used="pythaiASR",
            alternatives=[]
        )
        primary_backend.transcribe.return_value = low_confidence_result
        primary_backend.is_model_loaded.return_value = True
        primary_backend.get_health_status.return_value = {"is_healthy": True}
        
        # Setup fallback backend with higher confidence
        fallback_backend = Mock()
        high_confidence_result = ASRResult(
            text="สวัสดี",
            confidence=0.9,  # Above threshold
            language="th",
            processing_time_ms=1200,
            model_used="thonburian_whisper",
            alternatives=[]
        )
        fallback_backend.transcribe.return_value = high_confidence_result
        fallback_backend.is_model_loaded.return_value = True
        fallback_backend.get_health_status.return_value = {"is_healthy": True}
        
        manager.backends[ASRModelType.PYTHAISR] = primary_backend
        manager.backends[ASRModelType.THONBURIAN_WHISPER] = fallback_backend
        manager.current_backend = primary_backend
        manager.current_model_type = ASRModelType.PYTHAISR
        
        # Transcribe - should trigger fallback due to low confidence
        result = manager.transcribe(sample_audio_chunk)
        
        # Should return the better result from fallback
        assert result.text == "สวัสดี"
        assert result.confidence == 0.9
        assert result.model_used == "thonburian_whisper"
        
        # Verify both backends were called
        primary_backend.transcribe.assert_called_once()
        fallback_backend.transcribe.assert_called_once()