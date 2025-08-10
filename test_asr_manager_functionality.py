#!/usr/bin/env python3
"""Functional tests for ASR Manager without torch dependencies."""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from unittest.mock import Mock, patch
import time
import numpy as np

def test_manager_initialization():
    """Test ASR Manager initialization."""
    from src.asr.manager import ASRManager, ASRModelType
    
    manager = ASRManager()
    
    # Test initial state
    assert manager.current_backend is None
    assert manager.current_model_type is None
    assert manager.confidence_threshold == 0.7
    assert not manager.is_model_loaded()
    
    # Test default model names
    expected_models = {
        ASRModelType.PYTHAISR: "airesearch/wav2vec2-large-xlsr-53-th",
        ASRModelType.THONBURIAN_WHISPER: "biodatlab/whisper-th-medium-combined",
        ASRModelType.FASTER_WHISPER: "base",
    }
    assert manager.default_model_names == expected_models
    
    # Test fallback order
    expected_order = [
        ASRModelType.PYTHAISR,
        ASRModelType.THONBURIAN_WHISPER,
        ASRModelType.FASTER_WHISPER,
    ]
    assert manager.fallback_order == expected_order
    
    print("✓ Manager initialization test passed")

def test_confidence_threshold():
    """Test confidence threshold setting."""
    from src.asr.manager import ASRManager
    
    manager = ASRManager()
    
    # Test valid thresholds
    manager.set_confidence_threshold(0.8)
    assert manager.confidence_threshold == 0.8
    
    manager.set_confidence_threshold(0.0)
    assert manager.confidence_threshold == 0.0
    
    manager.set_confidence_threshold(1.0)
    assert manager.confidence_threshold == 1.0
    
    # Test invalid thresholds
    try:
        manager.set_confidence_threshold(-0.1)
        assert False, "Should have raised ValueError"
    except ValueError:
        pass
    
    try:
        manager.set_confidence_threshold(1.1)
        assert False, "Should have raised ValueError"
    except ValueError:
        pass
    
    print("✓ Confidence threshold test passed")

def test_performance_recording():
    """Test performance recording functionality."""
    from src.asr.manager import ASRManager, ASRModelType
    
    manager = ASRManager()
    
    # Record some performance data
    manager._record_performance(ASRModelType.PYTHAISR, 1.5)
    manager._record_performance(ASRModelType.PYTHAISR, 2.0)
    manager._record_performance(ASRModelType.PYTHAISR, 1.0)
    
    # Check performance stats
    stats = manager.get_performance_stats()
    pythaisr_stats = stats[ASRModelType.PYTHAISR.value]
    
    assert pythaisr_stats["total_calls"] == 3
    assert pythaisr_stats["average_time"] == 1.5
    assert pythaisr_stats["min_time"] == 1.0
    assert pythaisr_stats["max_time"] == 2.0
    
    # Test performance limit (should keep only last 100)
    for i in range(150):
        manager._record_performance(ASRModelType.PYTHAISR, float(i))
    
    assert len(manager.performance_history[ASRModelType.PYTHAISR]) == 100
    assert manager.performance_history[ASRModelType.PYTHAISR][0] == 50.0  # First of last 100
    assert manager.performance_history[ASRModelType.PYTHAISR][-1] == 149.0  # Last recorded
    
    print("✓ Performance recording test passed")

def test_health_monitoring():
    """Test health monitoring functionality."""
    from src.asr.manager import ASRManager, ASRModelType
    
    manager = ASRManager()
    
    # Record health data
    health_status = {
        "is_healthy": True,
        "model_loaded": True,
        "device": "cuda",
        "error_count": 0
    }
    
    for i in range(5):
        manager._record_model_health(ASRModelType.PYTHAISR, health_status.copy())
    
    # Check that health history was recorded
    assert len(manager.model_health_history[ASRModelType.PYTHAISR]) == 5
    
    # Test health limit (should keep only last 50)
    for i in range(60):
        manager._record_model_health(ASRModelType.PYTHAISR, health_status.copy())
    
    assert len(manager.model_health_history[ASRModelType.PYTHAISR]) == 50
    
    print("✓ Health monitoring test passed")

def test_model_recommendations():
    """Test model recommendation functionality."""
    from src.asr.manager import ASRManager, ASRModelType
    
    manager = ASRManager()
    
    # Test with no performance history
    try:
        recommendations = manager.get_model_recommendations()
        assert recommendations["recommended_model"] == ASRModelType.PYTHAISR.value
        assert "No performance history available" in recommendations["reasons"][0]
        
        # Add performance data
        manager._record_performance(ASRModelType.PYTHAISR, 0.8)
        manager._record_performance(ASRModelType.PYTHAISR, 0.9)
        manager._record_performance(ASRModelType.PYTHAISR, 0.7)
        
        manager._record_performance(ASRModelType.THONBURIAN_WHISPER, 1.2)
        manager._record_performance(ASRModelType.THONBURIAN_WHISPER, 1.3)
        
        # Mock backend health status
        with patch.object(manager, '_get_backend') as mock_get_backend:
            mock_backend = Mock()
            mock_backend.get_health_status.return_value = {"is_healthy": True}
            mock_get_backend.return_value = mock_backend
            
            recommendations = manager.get_model_recommendations()
            
            assert "recommended_model" in recommendations
            assert "performance_analysis" in recommendations
            assert len(recommendations["reasons"]) > 0
            
            # PyThaiASR should be recommended (faster average time)
            assert recommendations["recommended_model"] == "pythaiASR"
        
        print("✓ Model recommendations test passed")
    except Exception as e:
        print(f"✗ Model recommendations test failed: {e}")
        import traceback
        traceback.print_exc()
        raise

def test_available_models():
    """Test getting available models."""
    from src.asr.manager import ASRManager, ASRModelType
    
    manager = ASRManager()
    
    models = manager.get_available_models()
    assert len(models) == 3
    assert ASRModelType.PYTHAISR in models
    assert ASRModelType.THONBURIAN_WHISPER in models
    assert ASRModelType.FASTER_WHISPER in models
    
    print("✓ Available models test passed")

def test_model_health_comprehensive():
    """Test comprehensive model health functionality."""
    from src.asr.manager import ASRManager, ASRModelType
    
    manager = ASRManager()
    
    # Mock backends to avoid torch dependency
    with patch.object(manager, '_get_backend') as mock_get_backend:
        mock_backend = Mock()
        mock_backend.get_health_status.return_value = {
            "is_healthy": True,
            "model_loaded": False,
            "device": "cpu"
        }
        mock_get_backend.return_value = mock_backend
        
        # Set current model
        manager.current_model_type = ASRModelType.PYTHAISR
        
        health = manager.get_model_health()
        
        # Verify structure
        assert "current_model" in health
        assert "performance_history" in health
        assert "confidence_threshold" in health
        assert "fallback_order" in health
        assert health["current_model"] == ASRModelType.PYTHAISR.value
        
        # Verify all model types are included
        for model_type in ASRModelType:
            assert model_type.value in health
            assert health[model_type.value]["is_healthy"] is True
    
    print("✓ Comprehensive model health test passed")

def main():
    """Run all functional tests."""
    print("Running ASR Manager functional tests...")
    print("=" * 50)
    
    tests = [
        test_manager_initialization,
        test_confidence_threshold,
        test_performance_recording,
        test_health_monitoring,
        test_model_recommendations,
        test_available_models,
        test_model_health_comprehensive,
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            print(f"✗ {test.__name__} failed: {e}")
        print()
    
    print("=" * 50)
    print(f"Results: {passed}/{total} functional tests passed")
    
    if passed == total:
        print("✓ All functional tests passed!")
        return 0
    else:
        print("✗ Some functional tests failed!")
        return 1

if __name__ == "__main__":
    sys.exit(main())