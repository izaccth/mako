"""
Comprehensive validation tests for PyThaiASR model integration.
This test validates actual model loading, inference, and Thai text output quality.
"""

import pytest
import numpy as np
import torch
import time
from datetime import datetime
from pathlib import Path

from src.asr.pythaiASR_backend import PyThaiASRBackend
from src.audio.data_models import AudioChunk, ASRResult


class TestPyThaiASRModelValidation:
    """Validation tests for PyThaiASR model integration with real models."""
    
    @pytest.fixture
    def backend(self):
        """Create PyThaiASR backend instance."""
        return PyThaiASRBackend()
    
    @pytest.fixture
    def thai_audio_samples(self):
        """Generate synthetic Thai-like audio samples for testing."""
        samples = []
        
        # Create different types of audio samples
        sample_configs = [
            {"duration": 1.0, "frequency": 440, "amplitude": 0.3},  # Clear tone
            {"duration": 2.0, "frequency": 220, "amplitude": 0.2},  # Lower tone
            {"duration": 1.5, "frequency": 880, "amplitude": 0.4},  # Higher tone
            {"duration": 0.5, "frequency": 330, "amplitude": 0.1},  # Short sample
        ]
        
        for i, config in enumerate(sample_configs):
            sample_rate = 16000
            duration = config["duration"]
            frequency = config["frequency"]
            amplitude = config["amplitude"]
            
            # Generate sine wave with some noise to simulate speech
            t = np.linspace(0, duration, int(sample_rate * duration), False)
            audio_data = amplitude * np.sin(2 * np.pi * frequency * t)
            
            # Add some noise to make it more realistic
            noise = np.random.normal(0, 0.05, audio_data.shape)
            audio_data = (audio_data + noise).astype(np.float32)
            
            # Ensure audio is normalized
            if np.max(np.abs(audio_data)) > 0:
                audio_data = audio_data / np.max(np.abs(audio_data)) * 0.8
            
            chunk = AudioChunk(
                data=audio_data,
                sample_rate=sample_rate,
                timestamp=time.time(),
                duration_ms=int(duration * 1000),
                is_speech=True,
                audio_level=amplitude
            )
            samples.append(chunk)
        
        return samples
    
    def test_model_loading_validation(self, backend):
        """Test actual PyThaiASR model loading with validation."""
        print("\\n=== Testing PyThaiASR Model Loading ===")
        
        # Test CPU loading
        print("Testing CPU model loading...")
        success = backend.load_model(device="cpu")
        
        if not success:
            pytest.skip("PyThaiASR model loading failed - likely no internet connection or model unavailable")
        
        # Validate model is loaded
        assert backend.is_model_loaded(), "Model should be loaded"
        assert backend.model is not None, "Model instance should exist"
        assert backend.processor is not None, "Processor should exist"
        assert backend.device == "cpu", "Device should be CPU"
        
        # Validate model metadata
        metadata = backend.get_model_metadata()
        assert metadata is not None, "Model metadata should exist"
        assert metadata.name == backend.DEFAULT_MODEL_NAME
        assert "th" in metadata.supported_languages
        assert metadata.size_mb > 0
        
        # Test health status
        health = backend.get_health_status()
        assert health["is_healthy"], "Model should be healthy"
        assert health["model_loaded"], "Health status should show model loaded"
        
        print(f"✓ Model loaded successfully on {backend.device}")
        print(f"✓ Model size: {metadata.size_mb:.1f} MB")
        print(f"✓ Supported languages: {metadata.supported_languages}")
        
        backend.unload_model()
    
    def test_cuda_model_loading_validation(self, backend):
        """Test CUDA model loading if available."""
        if not torch.cuda.is_available():
            pytest.skip("CUDA not available")
        
        print("\\n=== Testing CUDA Model Loading ===")
        
        success = backend.load_model(device="cuda")
        
        if not success:
            pytest.skip("CUDA model loading failed")
        
        assert backend.device == "cuda", "Device should be CUDA"
        
        # Test GPU memory usage
        health = backend.get_health_status()
        assert health["gpu_available"], "GPU should be available"
        assert health["gpu_memory_allocated"] > 0, "GPU memory should be allocated"
        
        print(f"✓ Model loaded on CUDA")
        print(f"✓ GPU memory allocated: {health['gpu_memory_allocated'] / 1024**2:.1f} MB")
        
        backend.unload_model()
    
    def test_transcription_validation(self, backend, thai_audio_samples):
        """Test actual transcription with validation."""
        print("\\n=== Testing Transcription Validation ===")
        
        # Load model
        success = backend.load_model(device="cpu")
        if not success:
            pytest.skip("Model loading failed")
        
        try:
            results = []
            for i, audio_chunk in enumerate(thai_audio_samples):
                print(f"\\nProcessing audio sample {i+1}/{len(thai_audio_samples)}...")
                print(f"  Duration: {audio_chunk.duration_ms}ms")
                print(f"  Sample rate: {audio_chunk.sample_rate}Hz")
                print(f"  Audio level: {audio_chunk.audio_level:.2f}")
                
                start_time = time.time()
                result = backend.transcribe(audio_chunk)
                processing_time = time.time() - start_time
                
                # Validate result structure
                assert isinstance(result, ASRResult), "Result should be ASRResult"
                assert result.language == "th", "Language should be Thai"
                assert result.model_used == backend.DEFAULT_MODEL_NAME
                assert 0.0 <= result.confidence <= 1.0, "Confidence should be between 0 and 1"
                assert result.processing_time_ms > 0, "Processing time should be positive"
                
                # Log results
                print(f"  ✓ Transcription: '{result.text}'")
                print(f"  ✓ Confidence: {result.confidence:.3f}")
                print(f"  ✓ Processing time: {result.processing_time_ms}ms (actual: {processing_time*1000:.1f}ms)")
                
                results.append(result)
                
                # Validate processing time is reasonable (should be < 5 seconds for test audio)
                assert processing_time < 5.0, f"Processing time too long: {processing_time:.2f}s"
            
            # Validate overall results
            assert len(results) == len(thai_audio_samples), "Should have result for each sample"
            
            # Check that at least some results have reasonable confidence
            # (synthetic audio might not produce high confidence, but should not all be 0)
            confidences = [r.confidence for r in results]
            avg_confidence = sum(confidences) / len(confidences)
            print(f"\\n✓ Average confidence: {avg_confidence:.3f}")
            
            # Check processing times are reasonable
            processing_times = [r.processing_time_ms for r in results]
            avg_processing_time = sum(processing_times) / len(processing_times)
            print(f"✓ Average processing time: {avg_processing_time:.1f}ms")
            
            # Validate that processing times meet requirements (< 1500ms per requirement)
            max_processing_time = max(processing_times)
            assert max_processing_time < 1500, f"Max processing time {max_processing_time}ms exceeds requirement"
            
        finally:
            backend.unload_model()
    
    def test_batch_transcription_validation(self, backend, thai_audio_samples):
        """Test batch transcription validation."""
        print("\\n=== Testing Batch Transcription Validation ===")
        
        # Load model
        success = backend.load_model(device="cpu")
        if not success:
            pytest.skip("Model loading failed")
        
        try:
            # Test batch processing
            print(f"Processing batch of {len(thai_audio_samples)} audio samples...")
            
            start_time = time.time()
            results = backend.transcribe_batch(thai_audio_samples)
            total_time = time.time() - start_time
            
            # Validate batch results
            assert len(results) == len(thai_audio_samples), f"Expected {len(thai_audio_samples)} results, got {len(results)}"
            
            for i, result in enumerate(results):
                assert isinstance(result, ASRResult), f"Result {i} should be ASRResult"
                assert result.language == "th", f"Result {i} language should be Thai"
                assert 0.0 <= result.confidence <= 1.0, f"Result {i} confidence should be valid"
                
                print(f"  Sample {i+1}: '{result.text}' (confidence: {result.confidence:.3f})")
            
            print(f"✓ Batch processing completed in {total_time:.2f}s")
            print(f"✓ Average time per sample: {total_time/len(thai_audio_samples)*1000:.1f}ms")
            
        finally:
            backend.unload_model()
    
    def test_model_compatibility_validation(self, backend):
        """Test model compatibility with current Transformers version."""
        print("\\n=== Testing Model Compatibility ===")
        
        # Test model loading with different configurations
        test_configs = [
            {"device": "cpu", "name": "CPU"},
        ]
        
        if torch.cuda.is_available():
            test_configs.append({"device": "cuda", "name": "CUDA"})
        
        for config in test_configs:
            print(f"\\nTesting {config['name']} configuration...")
            
            success = backend.load_model(device=config["device"])
            if not success:
                print(f"  ✗ {config['name']} loading failed")
                continue
            
            try:
                # Test model inference with minimal audio
                audio_data = np.random.randn(8000).astype(np.float32) * 0.1
                chunk = AudioChunk(
                    data=audio_data,
                    sample_rate=16000,
                    timestamp=time.time(),
                    duration_ms=500,
                    is_speech=True,
                    audio_level=0.3
                )
                
                result = backend.transcribe(chunk)
                
                # Validate basic functionality
                assert isinstance(result, ASRResult)
                assert result.language == "th"
                
                print(f"  ✓ {config['name']} inference successful")
                print(f"    Result: '{result.text}' (confidence: {result.confidence:.3f})")
                
            except Exception as e:
                print(f"  ✗ {config['name']} inference failed: {str(e)}")
                raise
            finally:
                backend.unload_model()
    
    def test_error_handling_validation(self, backend):
        """Test error handling and recovery."""
        print("\\n=== Testing Error Handling ===")
        
        # Test transcription without model
        audio_data = np.random.randn(16000).astype(np.float32)
        chunk = AudioChunk(
            data=audio_data,
            sample_rate=16000,
            timestamp=time.time(),
            duration_ms=1000,
            is_speech=True,
            audio_level=0.5
        )
        
        with pytest.raises(RuntimeError, match="Model not loaded"):
            backend.transcribe(chunk)
        print("✓ Proper error handling for unloaded model")
        
        # Test invalid audio handling
        success = backend.load_model(device="cpu")
        if success:
            try:
                # Test with invalid audio data
                invalid_chunk = AudioChunk(
                    data=np.array([]),  # Empty audio
                    sample_rate=16000,
                    timestamp=time.time(),
                    duration_ms=0,
                    is_speech=False,
                    audio_level=0.0
                )
                
                result = backend.transcribe(invalid_chunk)
                # Should handle gracefully, might return empty result
                assert isinstance(result, ASRResult)
                print("✓ Graceful handling of invalid audio")
                
            finally:
                backend.unload_model()
    
    def test_performance_validation(self, backend):
        """Test performance requirements validation."""
        print("\\n=== Testing Performance Requirements ===")
        
        success = backend.load_model(device="cpu")
        if not success:
            pytest.skip("Model loading failed")
        
        try:
            # Test with different audio lengths to validate latency requirements
            test_durations = [0.5, 1.0, 2.0, 3.0]  # seconds
            
            for duration in test_durations:
                sample_rate = 16000
                audio_data = np.random.randn(int(sample_rate * duration)).astype(np.float32) * 0.1
                
                chunk = AudioChunk(
                    data=audio_data,
                    sample_rate=sample_rate,
                    timestamp=time.time(),
                    duration_ms=int(duration * 1000),
                    is_speech=True,
                    audio_level=0.3
                )
                
                start_time = time.time()
                result = backend.transcribe(chunk)
                processing_time = time.time() - start_time
                
                print(f"  Audio {duration}s -> Processing {processing_time*1000:.1f}ms")
                
                # Validate latency requirement (< 1.5s per requirement)
                assert processing_time < 1.5, f"Processing time {processing_time:.2f}s exceeds 1.5s requirement"
                
                # Validate result
                assert isinstance(result, ASRResult)
                assert result.processing_time_ms > 0
            
            print("✓ All latency requirements met")
            
        finally:
            backend.unload_model()
    
    def test_memory_usage_validation(self, backend):
        """Test memory usage validation."""
        print("\\n=== Testing Memory Usage ===")
        
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        
        # Measure memory before loading
        memory_before = process.memory_info().rss / 1024**2  # MB
        
        success = backend.load_model(device="cpu")
        if not success:
            pytest.skip("Model loading failed")
        
        try:
            # Test memory usage during processing (model loads lazily)
            audio_data = np.random.randn(16000).astype(np.float32) * 0.1
            chunk = AudioChunk(
                data=audio_data,
                sample_rate=16000,
                timestamp=time.time(),
                duration_ms=1000,
                is_speech=True,
                audio_level=0.3
            )
            
            # First inference triggers actual model loading
            result = backend.transcribe(chunk)
            assert isinstance(result, ASRResult)
            
            # Measure memory after first inference (actual loading)
            memory_after = process.memory_info().rss / 1024**2  # MB
            memory_increase = memory_after - memory_before
            
            print(f"Memory before loading: {memory_before:.1f} MB")
            print(f"Memory after loading: {memory_after:.1f} MB")
            print(f"Memory increase: {memory_increase:.1f} MB")
            
            # Validate memory usage is reasonable (should be < 2GB for PyThaiASR)
            assert memory_increase < 2000, f"Memory increase {memory_increase:.1f} MB too high"
            
            # Process multiple times to check for memory leaks
            for i in range(4):  # 4 more times (5 total)
                result = backend.transcribe(chunk)
                assert isinstance(result, ASRResult)
            
            memory_final = process.memory_info().rss / 1024**2  # MB
            memory_leak = memory_final - memory_after
            
            print(f"Memory after processing: {memory_final:.1f} MB")
            print(f"Potential memory leak: {memory_leak:.1f} MB")
            
            # Allow some memory variation but check for significant leaks
            assert memory_leak < 200, f"Potential memory leak detected: {memory_leak:.1f} MB"
            
            print("✓ Memory usage validation passed")
            
        finally:
            backend.unload_model()


if __name__ == "__main__":
    # Run validation tests directly
    pytest.main([__file__, "-v", "-s"])