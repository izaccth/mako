"""Unit tests for MT Manager implementation."""

import pytest
import time
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from src.mt.manager import MTManager, MTBackendType
from src.audio.data_models import ASRResult, TranslationResult
from src.models.data_models import ModelMetadata, ModelType





class TestMTManager:
    """Test cases for MT Manager."""
    
    @pytest.fixture
    def manager(self):
        """Create MT Manager instance."""
        return MTManager(
            confidence_threshold=0.7,
            max_processing_time_ms=2000,
            enable_fallback=True
        )
    
    @pytest.fixture
    def mock_marianmt_backend(self):
        """Create mock MarianMT backend."""
        backend = Mock()
        backend.load_model.return_value = True
        backend.is_model_loaded.return_value = True
        backend.translate.return_value = TranslationResult(
            source_text="Hello",
            target_text="สวัสดี",
            source_lang="en",
            target_lang="th",
            confidence=0.9,
            processing_time_ms=300,
            model_used="marianmt"
        )
        backend.get_supported_pairs.return_value = [("th", "en"), ("en", "th")]
        from src.models.data_models import DeviceType
        from pathlib import Path
        backend.get_model_metadata.return_value = ModelMetadata(
            name="marianmt",
            model_type=ModelType.MT,
            version="1.0",
            size_mb=300.0,
            supported_languages=["th", "en"],
            device_requirements=[DeviceType.CPU, DeviceType.CUDA],
            model_path=Path("/mock/path")
        )
        backend.get_health_status.return_value = {"is_healthy": True, "model_loaded": True}
        backend.unload_model.return_value = None
        return backend
    
    @pytest.fixture
    def mock_m2m_backend(self):
        """Create mock M2M backend."""
        backend = Mock()
        backend.load_model.return_value = True
        backend.is_model_loaded.return_value = True
        backend.translate.return_value = TranslationResult(
            source_text="Hello",
            target_text="สวัสดี",
            source_lang="en",
            target_lang="th",
            confidence=0.85,
            processing_time_ms=400,
            model_used="m2m100"
        )
        backend.get_supported_pairs.return_value = [("th", "en"), ("en", "th"), ("zh", "en")]
        from src.models.data_models import DeviceType
        from pathlib import Path
        backend.get_model_metadata.return_value = ModelMetadata(
            name="m2m100",
            model_type=ModelType.MT,
            version="1.0",
            size_mb=1600.0,
            supported_languages=["th", "en", "zh"],
            device_requirements=[DeviceType.CPU, DeviceType.CUDA],
            model_path=Path("/mock/path")
        )
        backend.get_health_status.return_value = {"is_healthy": True, "model_loaded": True}
        backend.unload_model.return_value = None
        return backend
    
    @pytest.fixture
    def mock_nllb_backend(self):
        """Create mock NLLB backend."""
        backend = Mock()
        backend.load_model.return_value = True
        backend.is_model_loaded.return_value = True
        backend.translate.return_value = TranslationResult(
            source_text="Hello",
            target_text="สวัสดี",
            source_lang="en",
            target_lang="th",
            confidence=0.8,
            processing_time_ms=600,
            model_used="nllb200"
        )
        backend.get_supported_pairs.return_value = [("th", "en"), ("en", "th"), ("ar", "en")]
        from src.models.data_models import DeviceType
        from pathlib import Path
        backend.get_model_metadata.return_value = ModelMetadata(
            name="nllb200",
            model_type=ModelType.MT,
            version="1.0",
            size_mb=2400.0,
            supported_languages=["th", "en", "ar"],
            device_requirements=[DeviceType.CPU, DeviceType.CUDA],
            model_path=Path("/mock/path")
        )
        backend.get_health_status.return_value = {"is_healthy": True, "model_loaded": True}
        backend.unload_model.return_value = None
        return backend
    
    @pytest.fixture
    def sample_asr_result(self):
        """Create sample ASR result."""
        return ASRResult(
            text="Hello",
            confidence=0.95,
            language="en",
            processing_time_ms=800,
            model_used="test_asr"
        )
    
    def test_init_default_priority(self):
        """Test initialization with default backend priority."""
        manager = MTManager()
        
        expected_priority = [MTBackendType.MARIANMT, MTBackendType.M2M100, MTBackendType.NLLB200]
        assert manager._backend_priority == expected_priority
        assert manager._confidence_threshold == 0.7
        assert manager._max_processing_time_ms == 2000
        assert manager._enable_fallback is True
        assert manager._active_backend is None
        assert manager._translation_count == 0
    
    def test_init_custom_priority(self):
        """Test initialization with custom backend priority."""
        custom_priority = [MTBackendType.NLLB200, MTBackendType.MARIANMT]
        manager = MTManager(
            backend_priority=custom_priority,
            confidence_threshold=0.8,
            max_processing_time_ms=1500,
            enable_fallback=False
        )
        
        assert manager._backend_priority == custom_priority
        assert manager._confidence_threshold == 0.8
        assert manager._max_processing_time_ms == 1500
        assert manager._enable_fallback is False
    
    @patch('src.mt.manager.MarianMTBackend')
    @patch('src.mt.manager.M2MBackend')
    @patch('src.mt.manager.NLLBBackend')
    def test_load_models_success(self, mock_nllb_class, mock_m2m_class, mock_marianmt_class, 
                                manager, mock_marianmt_backend, mock_m2m_backend, mock_nllb_backend):
        """Test successful model loading."""
        # Setup mocks
        mock_marianmt_class.return_value = mock_marianmt_backend
        mock_m2m_class.return_value = mock_m2m_backend
        mock_nllb_class.return_value = mock_nllb_backend
        
        # Test loading
        result = manager.load_models("en", "th", "cuda")
        
        assert result is True
        assert manager._active_backend == MTBackendType.MARIANMT
        assert manager._current_language_pair == ("en", "th")
        
        # Verify all backends were created and loaded
        mock_marianmt_backend.load_model.assert_called_once_with(
            model_name="marianmt", source_lang="en", target_lang="th", device="cuda"
        )
        mock_m2m_backend.load_model.assert_called_once_with(
            model_name="m2m100", source_lang="en", target_lang="th", device="cuda"
        )
        mock_nllb_backend.load_model.assert_called_once_with(
            model_name="nllb200", source_lang="en", target_lang="th", device="cuda"
        )
    
    @patch('src.mt.manager.MarianMTBackend')
    def test_load_models_partial_failure(self, mock_marianmt_class, manager, mock_marianmt_backend):
        """Test model loading with some backends failing."""
        # Setup mocks - only MarianMT succeeds
        mock_marianmt_class.return_value = mock_marianmt_backend
        
        with patch('src.mt.manager.M2MBackend') as mock_m2m_class:
            mock_m2m_class.side_effect = Exception("M2M loading failed")
            
            with patch('src.mt.manager.NLLBBackend') as mock_nllb_class:
                mock_nllb_class.side_effect = Exception("NLLB loading failed")
                
                result = manager.load_models("en", "th", "cpu")
                
                assert result is True
                assert manager._active_backend == MTBackendType.MARIANMT
                assert len(manager._backends) == 1
    
    @patch('src.mt.manager.MarianMTBackend')
    @patch('src.mt.manager.M2MBackend')
    @patch('src.mt.manager.NLLBBackend')
    def test_load_models_all_fail(self, mock_nllb_class, mock_m2m_class, mock_marianmt_class, manager):
        """Test model loading when all backends fail."""
        # Setup all mocks to fail
        mock_marianmt_class.side_effect = Exception("MarianMT failed")
        mock_m2m_class.side_effect = Exception("M2M failed")
        mock_nllb_class.side_effect = Exception("NLLB failed")
        
        result = manager.load_models("en", "th", "cpu")
        
        assert result is False
        assert manager._active_backend is None
        assert len(manager._backends) == 0
    
    def test_translate_no_models(self, manager):
        """Test translation without loaded models."""
        with pytest.raises(RuntimeError, match="No models loaded"):
            manager.translate("Hello")
    
    @patch('src.mt.manager.MarianMTBackend')
    def test_translate_success(self, mock_marianmt_class, manager, mock_marianmt_backend):
        """Test successful translation."""
        # Setup
        mock_marianmt_class.return_value = mock_marianmt_backend
        manager.load_models("en", "th", "cpu")
        
        # Test translation
        result = manager.translate("Hello")
        
        assert isinstance(result, TranslationResult)
        assert result.source_text == "Hello"
        assert result.target_text == "สวัสดี"
        assert result.confidence == 0.9
        assert result.model_used == "marianmt"
        
        # Check statistics updated
        assert manager._translation_count == 1
        assert manager._total_processing_time == 300
        
        # Verify backend was called
        mock_marianmt_backend.translate.assert_called_once_with("Hello")
    
    @patch('src.mt.manager.MarianMTBackend')
    @patch('src.mt.manager.M2MBackend')
    def test_translate_fallback(self, mock_m2m_class, mock_marianmt_class, manager, 
                               mock_marianmt_backend, mock_m2m_backend):
        """Test translation with fallback when primary backend fails."""
        # Setup - MarianMT fails, M2M succeeds
        mock_marianmt_class.return_value = mock_marianmt_backend
        mock_m2m_class.return_value = mock_m2m_backend
        
        mock_marianmt_backend.translate.side_effect = Exception("MarianMT failed")
        
        manager.load_models("en", "th", "cpu")
        
        # Test translation
        result = manager.translate("Hello")
        
        assert isinstance(result, TranslationResult)
        assert result.target_text == "สวัสดี"
        assert result.model_used == "m2m100"
        
        # Verify fallback occurred
        assert manager._fallback_count == 0  # Not counted as fallback since M2M succeeded
        assert manager._active_backend == MTBackendType.M2M100  # Switched to M2M
    
    @patch('src.mt.manager.MarianMTBackend')
    def test_translate_low_confidence_fallback(self, mock_marianmt_class, manager, mock_marianmt_backend):
        """Test translation fallback due to low confidence."""
        # Setup - MarianMT returns low confidence result
        mock_marianmt_class.return_value = mock_marianmt_backend
        
        low_confidence_result = TranslationResult(
            source_text="Hello",
            target_text="สวัสดี",
            source_lang="en",
            target_lang="th",
            confidence=0.5,  # Below threshold
            processing_time_ms=300,
            model_used="marianmt"
        )
        mock_marianmt_backend.translate.return_value = low_confidence_result
        
        manager.load_models("en", "th", "cpu")
        
        # Test translation - should fallback but no other backends available
        result = manager.translate("Hello")
        
        assert result.target_text == "[ERROR]"
        assert manager._fallback_count == 1
    
    @patch('src.mt.manager.MarianMTBackend')
    def test_translate_timeout_fallback(self, mock_marianmt_class, manager, mock_marianmt_backend):
        """Test translation fallback due to timeout."""
        # Setup - MarianMT returns slow result
        mock_marianmt_class.return_value = mock_marianmt_backend
        
        slow_result = TranslationResult(
            source_text="Hello",
            target_text="สวัสดี",
            source_lang="en",
            target_lang="th",
            confidence=0.9,
            processing_time_ms=3000,  # Above threshold
            model_used="marianmt"
        )
        mock_marianmt_backend.translate.return_value = slow_result
        
        manager.load_models("en", "th", "cpu")
        
        # Test translation - should fallback
        result = manager.translate("Hello")
        
        assert result.target_text == "[ERROR]"
        assert manager._fallback_count == 1
    
    @patch('src.mt.manager.MarianMTBackend')
    def test_translate_fallback_disabled(self, mock_marianmt_class, manager, mock_marianmt_backend):
        """Test translation with fallback disabled."""
        # Setup
        manager._enable_fallback = False
        mock_marianmt_class.return_value = mock_marianmt_backend
        
        low_confidence_result = TranslationResult(
            source_text="Hello",
            target_text="สวัสดี",
            source_lang="en",
            target_lang="th",
            confidence=0.5,  # Below threshold
            processing_time_ms=300,
            model_used="marianmt"
        )
        mock_marianmt_backend.translate.return_value = low_confidence_result
        
        manager.load_models("en", "th", "cpu")
        
        # Test translation - should return low confidence result
        result = manager.translate("Hello")
        
        assert result.confidence == 0.5
        assert result.target_text == "สวัสดี"
        assert manager._fallback_count == 0
    
    def test_translate_from_asr(self, manager, sample_asr_result):
        """Test translation from ASR result."""
        with patch.object(manager, 'translate') as mock_translate:
            mock_translate.return_value = TranslationResult(
                source_text="Hello",
                target_text="สวัสดี",
                source_lang="en",
                target_lang="th",
                confidence=0.9,
                processing_time_ms=300,
                model_used="marianmt"
            )
            
            result = manager.translate_from_asr(sample_asr_result)
            
            mock_translate.assert_called_once_with("Hello")
            assert result.source_text == "Hello"
            assert result.target_text == "สวัสดี"
    
    @patch('src.mt.manager.MarianMTBackend')
    def test_translate_batch(self, mock_marianmt_class, manager, mock_marianmt_backend):
        """Test batch translation."""
        # Setup
        mock_marianmt_class.return_value = mock_marianmt_backend
        manager.load_models("en", "th", "cpu")
        
        texts = ["Hello", "Goodbye"]
        
        # Test batch translation
        results = manager.translate_batch(texts)
        
        assert len(results) == 2
        assert all(isinstance(r, TranslationResult) for r in results)
        assert mock_marianmt_backend.translate.call_count == 2
    
    @patch('src.mt.manager.MarianMTBackend')
    @patch('src.mt.manager.M2MBackend')
    def test_get_supported_pairs(self, mock_m2m_class, mock_marianmt_class, manager, 
                                mock_marianmt_backend, mock_m2m_backend):
        """Test getting supported language pairs."""
        # Setup
        mock_marianmt_class.return_value = mock_marianmt_backend
        mock_m2m_class.return_value = mock_m2m_backend
        manager.load_models("en", "th", "cpu")
        
        pairs = manager.get_supported_pairs()
        
        # Should include pairs from both backends
        assert ("th", "en") in pairs
        assert ("en", "th") in pairs
        assert ("zh", "en") in pairs  # From M2M backend
    
    @patch('src.mt.manager.MarianMTBackend')
    def test_get_active_backend_metadata(self, mock_marianmt_class, manager, mock_marianmt_backend):
        """Test getting active backend metadata."""
        # Setup
        mock_marianmt_class.return_value = mock_marianmt_backend
        manager.load_models("en", "th", "cpu")
        
        metadata = manager.get_active_backend_metadata()
        
        assert metadata is not None
        assert metadata.name == "marianmt"
        assert metadata.model_type == ModelType.MT
        mock_marianmt_backend.get_model_metadata.assert_called_once()
    
    def test_get_active_backend_metadata_no_backend(self, manager):
        """Test getting metadata when no backend is active."""
        metadata = manager.get_active_backend_metadata()
        assert metadata is None
    
    @patch('src.mt.manager.MarianMTBackend')
    @patch('src.mt.manager.M2MBackend')
    def test_get_backend_health_status(self, mock_m2m_class, mock_marianmt_class, manager, 
                                      mock_marianmt_backend, mock_m2m_backend):
        """Test getting backend health status."""
        # Setup
        mock_marianmt_class.return_value = mock_marianmt_backend
        mock_m2m_class.return_value = mock_m2m_backend
        manager.load_models("en", "th", "cpu")
        
        status = manager.get_backend_health_status()
        
        assert "marianmt" in status
        assert "m2m100" in status
        assert "nllb200" in status
        assert status["marianmt"]["is_healthy"] is True
        assert status["m2m100"]["is_healthy"] is True
        assert status["nllb200"]["error"] == "Backend not initialized"
    
    @patch('src.mt.manager.MarianMTBackend')
    def test_get_performance_stats(self, mock_marianmt_class, manager, mock_marianmt_backend):
        """Test getting performance statistics."""
        # Setup
        mock_marianmt_class.return_value = mock_marianmt_backend
        manager.load_models("en", "th", "cpu")
        
        # Perform some translations
        manager.translate("Hello")
        manager.translate("World")
        
        stats = manager.get_performance_stats()
        
        assert stats["active_backend"] == "marianmt"
        assert stats["current_language_pair"] == ("en", "th")
        assert stats["translation_count"] == 2
        assert stats["average_processing_time_ms"] == 300.0
        assert "backend_performance" in stats
        assert "marianmt" in stats["backend_performance"]
    
    @patch('src.mt.manager.MarianMTBackend')
    @patch('src.mt.manager.M2MBackend')
    def test_switch_backend(self, mock_m2m_class, mock_marianmt_class, manager, 
                           mock_marianmt_backend, mock_m2m_backend):
        """Test manual backend switching."""
        # Setup
        mock_marianmt_class.return_value = mock_marianmt_backend
        mock_m2m_class.return_value = mock_m2m_backend
        manager.load_models("en", "th", "cpu")
        
        # Initially active backend should be MarianMT
        assert manager._active_backend == MTBackendType.MARIANMT
        
        # Switch to M2M
        result = manager.switch_backend(MTBackendType.M2M100)
        
        assert result is True
        assert manager._active_backend == MTBackendType.M2M100
    
    def test_switch_backend_not_available(self, manager):
        """Test switching to unavailable backend."""
        result = manager.switch_backend(MTBackendType.MARIANMT)
        
        assert result is False
        assert manager._active_backend is None
    
    @patch('src.mt.manager.MarianMTBackend')
    def test_switch_backend_not_loaded(self, mock_marianmt_class, manager, mock_marianmt_backend):
        """Test switching to backend with unloaded model."""
        # Setup
        mock_marianmt_class.return_value = mock_marianmt_backend
        mock_marianmt_backend.is_model_loaded.return_value = False
        manager.load_models("en", "th", "cpu")
        
        result = manager.switch_backend(MTBackendType.MARIANMT)
        
        assert result is False
    
    @patch('src.mt.manager.MarianMTBackend')
    @patch('src.mt.manager.M2MBackend')
    def test_unload_models(self, mock_m2m_class, mock_marianmt_class, manager, 
                          mock_marianmt_backend, mock_m2m_backend):
        """Test unloading all models."""
        # Setup
        mock_marianmt_class.return_value = mock_marianmt_backend
        mock_m2m_class.return_value = mock_m2m_backend
        manager.load_models("en", "th", "cpu")
        
        # Unload models
        manager.unload_models()
        
        assert len(manager._backends) == 0
        assert manager._active_backend is None
        assert manager._current_language_pair is None
        
        # Verify unload was called on backends
        mock_marianmt_backend.unload_model.assert_called_once()
        mock_m2m_backend.unload_model.assert_called_once()
    
    def test_set_confidence_threshold(self, manager):
        """Test setting confidence threshold."""
        manager.set_confidence_threshold(0.8)
        assert manager._confidence_threshold == 0.8
        
        # Test invalid threshold
        with pytest.raises(ValueError, match="Confidence threshold must be between 0.0 and 1.0"):
            manager.set_confidence_threshold(1.5)
    
    def test_set_max_processing_time(self, manager):
        """Test setting max processing time."""
        manager.set_max_processing_time(1500)
        assert manager._max_processing_time_ms == 1500
        
        # Test invalid time
        with pytest.raises(ValueError, match="Max processing time must be positive"):
            manager.set_max_processing_time(-100)
    
    def test_enable_fallback(self, manager):
        """Test enabling/disabling fallback."""
        manager.enable_fallback(False)
        assert manager._enable_fallback is False
        
        manager.enable_fallback(True)
        assert manager._enable_fallback is True
    
    @patch('src.mt.manager.MarianMTBackend')
    @patch('src.mt.manager.M2MBackend')
    def test_get_backend_recommendations(self, mock_m2m_class, mock_marianmt_class, manager, 
                                        mock_marianmt_backend, mock_m2m_backend):
        """Test getting backend recommendations."""
        # Setup
        mock_marianmt_class.return_value = mock_marianmt_backend
        mock_m2m_class.return_value = mock_m2m_backend
        manager.load_models("en", "th", "cpu")
        
        # Perform some translations to build performance history
        manager.translate("Hello")
        manager.translate("World")
        
        recommendations = manager.get_backend_recommendations()
        
        assert len(recommendations) == 3  # All three backend types
        assert all(isinstance(rec, tuple) and len(rec) == 2 for rec in recommendations)
        assert all(isinstance(rec[0], MTBackendType) and isinstance(rec[1], float) for rec in recommendations)
        
        # Should be sorted by score (highest first)
        scores = [rec[1] for rec in recommendations]
        assert scores == sorted(scores, reverse=True)
    
    def test_is_result_acceptable_good_result(self, manager):
        """Test result acceptability check with good result."""
        result = TranslationResult(
            source_text="Hello",
            target_text="สวัสดี",
            source_lang="en",
            target_lang="th",
            confidence=0.9,
            processing_time_ms=500,
            model_used="test"
        )
        
        acceptable = manager._is_result_acceptable(result, MTBackendType.MARIANMT)
        assert acceptable is True
    
    def test_is_result_acceptable_low_confidence(self, manager):
        """Test result acceptability check with low confidence."""
        result = TranslationResult(
            source_text="Hello",
            target_text="สวัสดี",
            source_lang="en",
            target_lang="th",
            confidence=0.5,  # Below threshold
            processing_time_ms=500,
            model_used="test"
        )
        
        acceptable = manager._is_result_acceptable(result, MTBackendType.MARIANMT)
        assert acceptable is False
    
    def test_is_result_acceptable_slow_processing(self, manager):
        """Test result acceptability check with slow processing."""
        result = TranslationResult(
            source_text="Hello",
            target_text="สวัสดี",
            source_lang="en",
            target_lang="th",
            confidence=0.9,
            processing_time_ms=3000,  # Above threshold
            model_used="test"
        )
        
        acceptable = manager._is_result_acceptable(result, MTBackendType.MARIANMT)
        assert acceptable is False
    
    def test_is_result_acceptable_error_text(self, manager):
        """Test result acceptability check with error text."""
        result = TranslationResult(
            source_text="Hello",
            target_text="[ERROR]",
            source_lang="en",
            target_lang="th",
            confidence=0.9,
            processing_time_ms=500,
            model_used="test"
        )
        
        acceptable = manager._is_result_acceptable(result, MTBackendType.MARIANMT)
        assert acceptable is False


class TestMTManagerIntegration:
    """Integration tests for MT Manager."""
    
    @pytest.fixture
    def manager_with_mocks(self):
        """Create manager with all backends mocked."""
        # Setup mock backends
        marianmt_backend = Mock()
        marianmt_backend.load_model.return_value = True
        marianmt_backend.is_model_loaded.return_value = True
        marianmt_backend.translate.return_value = TranslationResult(
            source_text="Hello",
            target_text="สวัสดี",
            source_lang="en",
            target_lang="th",
            confidence=0.95,
            processing_time_ms=200,
            model_used="marianmt"
        )
        
        m2m_backend = Mock()
        m2m_backend.load_model.return_value = True
        m2m_backend.is_model_loaded.return_value = True
        m2m_backend.translate.return_value = TranslationResult(
            source_text="Hello",
            target_text="สวัสดี",
            source_lang="en",
            target_lang="th",
            confidence=0.85,
            processing_time_ms=400,
            model_used="m2m100"
        )
        
        nllb_backend = Mock()
        nllb_backend.load_model.return_value = True
        nllb_backend.is_model_loaded.return_value = True
        nllb_backend.translate.return_value = TranslationResult(
            source_text="Hello",
            target_text="สวัสดี",
            source_lang="en",
            target_lang="th",
            confidence=0.8,
            processing_time_ms=600,
            model_used="nllb200"
        )
        
        # Mock all backend classes
        with patch('src.mt.manager.MarianMTBackend') as mock_marianmt:
            with patch('src.mt.manager.M2MBackend') as mock_m2m:
                with patch('src.mt.manager.NLLBBackend') as mock_nllb:
                    mock_marianmt.return_value = marianmt_backend
                    mock_m2m.return_value = m2m_backend
                    mock_nllb.return_value = nllb_backend
                    
                    manager = MTManager()
                    manager.load_models("en", "th", "cpu")
                    
                    return manager, marianmt_backend, m2m_backend, nllb_backend
    
    def test_end_to_end_translation_workflow(self, manager_with_mocks):
        """Test complete translation workflow."""
        manager, marianmt_backend, m2m_backend, nllb_backend = manager_with_mocks
        
        # Test multiple translations
        texts = ["Hello", "Goodbye", "Thank you"]
        results = []
        
        for text in texts:
            result = manager.translate(text)
            results.append(result)
        
        # Verify all translations succeeded
        assert len(results) == 3
        assert all(r.confidence >= 0.7 for r in results)
        assert all(r.model_used == "marianmt" for r in results)  # Should use primary backend
        
        # Check performance stats
        stats = manager.get_performance_stats()
        assert stats["translation_count"] == 3
        assert stats["active_backend"] == "marianmt"
        assert stats["fallback_count"] == 0
    
    def test_fallback_cascade(self, manager_with_mocks):
        """Test fallback cascade when backends fail in sequence."""
        manager, marianmt_backend, m2m_backend, nllb_backend = manager_with_mocks
        
        # Make MarianMT fail
        marianmt_backend.translate.side_effect = Exception("MarianMT failed")
        
        # Make M2M return low confidence
        m2m_backend.translate.return_value = TranslationResult(
            source_text="Hello",
            target_text="สวัสดี",
            source_lang="en",
            target_lang="th",
            confidence=0.5,  # Below threshold
            processing_time_ms=400,
            model_used="m2m100"
        )
        
        # NLLB should succeed
        result = manager.translate("Hello")
        
        assert result.model_used == "nllb200"
        assert result.confidence == 0.8
        assert manager._active_backend == MTBackendType.NLLB200