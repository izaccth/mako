#!/usr/bin/env python3
"""Simple validation script for ASR Manager implementation."""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def test_imports():
    """Test that all imports work correctly."""
    try:
        # Test basic imports without torch dependencies
        from src.asr.manager import ASRModelType
        print("✓ ASRModelType imported successfully")
        
        # Test enum values
        assert ASRModelType.PYTHAISR.value == "pythaiASR"
        assert ASRModelType.THONBURIAN_WHISPER.value == "thonburian_whisper"
        assert ASRModelType.FASTER_WHISPER.value == "faster_whisper"
        print("✓ ASRModelType enum values are correct")
        
        return True
    except Exception as e:
        print(f"✗ Import test failed: {e}")
        return False

def test_manager_structure():
    """Test ASR Manager class structure without instantiation."""
    try:
        from src.asr.manager import ASRManager
        
        # Check that class has expected methods
        expected_methods = [
            'load_model', 'transcribe', 'transcribe_batch', 'switch_model',
            'get_available_models', 'get_current_model', 'get_model_health',
            'get_supported_languages', 'is_model_loaded', 'unload_all_models',
            'set_confidence_threshold', 'get_performance_stats', 
            'get_model_recommendations'
        ]
        
        for method in expected_methods:
            if not hasattr(ASRManager, method):
                print(f"✗ Missing method: {method}")
                return False
        
        print("✓ ASRManager has all expected methods")
        return True
        
    except Exception as e:
        print(f"✗ Manager structure test failed: {e}")
        return False

def test_interface_compatibility():
    """Test that the manager interface is compatible with requirements."""
    try:
        from src.asr.interfaces import IASRBackend
        from src.asr.manager import ASRManager
        
        # Check that load_model signature is correct
        import inspect
        load_model_sig = inspect.signature(ASRManager.load_model)
        params = list(load_model_sig.parameters.keys())
        
        expected_params = ['self', 'model_type', 'model_name', 'device']
        if params != expected_params:
            print(f"✗ load_model signature mismatch. Expected: {expected_params}, Got: {params}")
            return False
        
        print("✓ ASRManager interface is compatible")
        return True
        
    except Exception as e:
        print(f"✗ Interface compatibility test failed: {e}")
        return False

def main():
    """Run all validation tests."""
    print("Validating ASR Manager implementation...")
    print("=" * 50)
    
    tests = [
        test_imports,
        test_manager_structure,
        test_interface_compatibility,
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
        print()
    
    print("=" * 50)
    print(f"Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("✓ All validation tests passed!")
        return 0
    else:
        print("✗ Some validation tests failed!")
        return 1

if __name__ == "__main__":
    sys.exit(main())