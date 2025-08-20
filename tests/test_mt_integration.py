"""Integration tests for MT pipeline."""

import pytest
from unittest.mock import Mock, patch

from src.mt.manager import MTManager, MTBackendType
from src.audio.data_models import TranslationResult


@pytest.mark.integration
class TestMTIntegration:
    """Integration tests for MT pipeline."""
    
    def test_mt_manager_basic_functionality(self):
        """Test basic MT manager functionality with mocked backends."""
        # Create manager
        manager = MTManager(
            confidence_threshold=0.7,
            max_processing_time_ms=2000,
            enable_fallback=True
        )
        
        # Test initialization
        assert manager._confidence_threshold == 0.7
        assert manager._max_processing_time_ms == 2000
        assert manager._enable_fallback is True
        assert manager._active_backend is None
        
        # Test configuration methods
        manager.set_confidence_threshold(0.8)
        assert manager._confidence_threshold == 0.8
        
        manager.set_max_processing_time(1500)
        assert manager._max_processing_time_ms == 1500
        
        manager.enable_fallback(False)
        assert manager._enable_fallback is False
        
        # Test performance stats
        stats = manager.get_performance_stats()
        assert stats["translation_count"] == 0
        assert stats["fallback_count"] == 0
        assert stats["error_count"] == 0
    
    def test_mt_manager_backend_types(self):
        """Test MT manager backend type enumeration."""
        # Test backend types exist
        assert MTBackendType.MARIANMT.value == "marianmt"
        assert MTBackendType.M2M100.value == "m2m100"
        assert MTBackendType.NLLB200.value == "nllb200"
        
        # Test default priority
        manager = MTManager()
        expected_priority = [MTBackendType.MARIANMT, MTBackendType.M2M100, MTBackendType.NLLB200]
        assert manager._backend_priority == expected_priority
    
    def test_translation_result_validation(self):
        """Test translation result validation logic."""
        manager = MTManager()
        
        # Test good result
        good_result = TranslationResult(
            source_text="Hello",
            target_text="สวัสดี",
            source_lang="en",
            target_lang="th",
            confidence=0.9,
            processing_time_ms=500,
            model_used="test"
        )
        assert manager._is_result_acceptable(good_result, MTBackendType.MARIANMT) is True
        
        # Test low confidence
        low_conf_result = TranslationResult(
            source_text="Hello",
            target_text="สวัสดี",
            source_lang="en",
            target_lang="th",
            confidence=0.5,  # Below threshold
            processing_time_ms=500,
            model_used="test"
        )
        assert manager._is_result_acceptable(low_conf_result, MTBackendType.MARIANMT) is False
        
        # Test slow processing
        slow_result = TranslationResult(
            source_text="Hello",
            target_text="สวัสดี",
            source_lang="en",
            target_lang="th",
            confidence=0.9,
            processing_time_ms=3000,  # Above threshold
            model_used="test"
        )
        assert manager._is_result_acceptable(slow_result, MTBackendType.MARIANMT) is False
        
        # Test error text
        error_result = TranslationResult(
            source_text="Hello",
            target_text="[ERROR]",
            source_lang="en",
            target_lang="th",
            confidence=0.9,
            processing_time_ms=500,
            model_used="test"
        )
        assert manager._is_result_acceptable(error_result, MTBackendType.MARIANMT) is False
    
    def test_backend_recommendations(self):
        """Test backend recommendation system."""
        manager = MTManager()
        
        # Test with no performance history
        recommendations = manager.get_backend_recommendations()
        assert len(recommendations) == 3
        assert all(isinstance(rec, tuple) and len(rec) == 2 for rec in recommendations)
        assert all(isinstance(rec[0], MTBackendType) and isinstance(rec[1], float) for rec in recommendations)
        
        # All should have score 0.0 with no history
        assert all(rec[1] == 0.0 for rec in recommendations)
    
    def test_error_handling_without_models(self):
        """Test error handling when no models are loaded."""
        manager = MTManager()
        
        # Should raise error when trying to translate without models
        with pytest.raises(RuntimeError, match="No models loaded"):
            manager.translate("Hello")
        
        # Should return None for metadata when no backend is active
        assert manager.get_active_backend_metadata() is None
        
        # Should return empty supported pairs when no backends loaded
        assert manager.get_supported_pairs() == []