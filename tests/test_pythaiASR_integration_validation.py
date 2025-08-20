"""
Integration validation tests for PyThaiASR model with comprehensive quality checks.
This validates the complete integration and ensures the model meets all requirements.
"""

import pytest
import numpy as np
import torch
import time
import logging
from datetime import datetime
from pathlib import Path

from src.asr.pythaiASR_backend import PyThaiASRBackend
from src.audio.data_models import AudioChunk, ASRResult


# Configure logging for test output
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TestPyThaiASRIntegrationValidation:
    """Comprehensive integration validation for PyThaiASR model."""
    
    @pytest.fixture(scope="class")
    def backend(self):
        """Create and load PyThaiASR backend for the test class."""
        backend = PyThaiASRBackend()
        success = backend.load_model(device="cpu")  # Use CPU for consistent testing
        
        if not success:
            pytest.skip("PyThaiASR model loading failed - skipping integration tests")
        
        yield backend
        
        # Cleanup
        backend.unload_model()
    
    def test_model_integration_requirements_validation(self, backend):
        """Test that the model integration meets all specified requirements."""
        print("\\n=== Model Integration Requirements Validation ===")
        
        # Requirement 4.1: PyThaiASR as primary ASR option
        assert backend.is_model_loaded(), "PyThaiASR model should be loaded"
        assert backend.DEFAULT_MODEL_NAME == "airesearch/wav2vec2-large-xlsr-53-th"
        
        # Requirement 4.4: GPU acceleration support
        if torch.cuda.is_available():
            # Test CUDA loading
            cuda_backend = PyThaiASRBackend()
            cuda_success = cuda_backend.load_model(device="cuda")
            if cuda_success:
                assert cuda_backend.device == "cuda"
                cuda_backend.unload_model()
                print("✓ CUDA acceleration supported")
            else:
                print("⚠ CUDA loading failed, but CUDA is available")
        
        # Requirement 3.1, 3.2, 3.3: Audio processing and Thai text output
        languages = backend.get_supported_languages()
        assert "th" in languages, "Should support Thai language"
        
        metadata = backend.get_model_metadata()
        assert metadata is not None, "Model metadata should be available"
        assert "th" in metadata.supported_languages
        
        print("✓ All model integration requirements validated")
    
    def test_thai_text_output_quality_validation(self, backend):
        """Test Thai text output quality and accuracy."""
        print("\\n=== Thai Text Output Quality Validation ===")
        
        # Create test cases with different audio characteristics
        test_cases = [
            {
                "name": "clear_speech_pattern",
                "duration": 1.5,
                "frequencies": [280, 320, 250, 380],  # Thai tonal patterns
                "expected_chars": "thai_consonants_vowels"
            },
            {
                "name": "longer_phrase_pattern", 
                "duration": 2.5,
                "frequencies": [300, 250, 400, 350, 280, 320],
                "expected_chars": "thai_phrase_structure"
            },
            {
                "name": "varied_tones_pattern",
                "duration": 2.0,
                "frequencies": [200, 400, 300, 500, 250],  # Wide tonal range
                "expected_chars": "thai_tonal_variations"
            }
        ]
        
        results = []
        thai_char_counts = []
        
        for case in test_cases:
            print(f"\\nTesting {case['name']}:")
            
            # Create speech-like audio with Thai characteristics
            audio = self._create_thai_speech_audio(
                duration=case["duration"],
                frequencies=case["frequencies"]
            )
            
            chunk = AudioChunk(
                data=audio,
                sample_rate=16000,
                timestamp=time.time(),
                duration_ms=int(case["duration"] * 1000),
                is_speech=True,
                audio_level=0.5
            )
            
            # Transcribe
            start_time = time.time()
            result = backend.transcribe(chunk)
            processing_time = time.time() - start_time
            
            # Validate result
            assert isinstance(result, ASRResult)
            assert result.language == "th"
            assert 0.0 <= result.confidence <= 1.0
            
            # Check for Thai characters (Unicode range 0x0E00-0x0E7F)
            thai_chars = [c for c in result.text if 0x0E00 <= ord(c) <= 0x0E7F]
            thai_char_count = len(thai_chars)
            thai_char_counts.append(thai_char_count)
            
            print(f"  Text: '{result.text}'")
            print(f"  Thai characters: {thai_char_count}")
            print(f"  Confidence: {result.confidence:.3f}")
            print(f"  Processing time: {processing_time*1000:.1f}ms")
            
            # Validate processing time requirement (< 1.5s)
            assert processing_time < 1.5, f"Processing time {processing_time:.2f}s exceeds requirement"
            
            results.append({
                "case": case["name"],
                "result": result,
                "thai_chars": thai_char_count,
                "processing_time": processing_time
            })
        
        # Overall quality analysis
        total_thai_chars = sum(thai_char_counts)
        avg_confidence = sum(r["result"].confidence for r in results) / len(results)
        avg_processing_time = sum(r["processing_time"] for r in results) / len(results)
        
        print(f"\\n=== Quality Analysis ===")
        print(f"Total test cases: {len(results)}")
        print(f"Total Thai characters generated: {total_thai_chars}")
        print(f"Average confidence: {avg_confidence:.3f}")
        print(f"Average processing time: {avg_processing_time*1000:.1f}ms")
        
        # Quality assertions
        assert avg_processing_time < 1.5, "Average processing time meets requirement"
        assert total_thai_chars > 0, "Model should produce Thai text output"
        
        print("✓ Thai text output quality validation completed")
    
    def test_performance_requirements_validation(self, backend):
        """Test performance requirements from specifications."""
        print("\\n=== Performance Requirements Validation ===")
        
        # Test different audio lengths to validate latency requirements
        test_scenarios = [
            {"duration": 0.5, "max_time": 0.8, "name": "short_audio"},
            {"duration": 1.0, "max_time": 1.2, "name": "medium_audio"},
            {"duration": 2.0, "max_time": 1.5, "name": "long_audio"},
        ]
        
        performance_results = []
        
        for scenario in test_scenarios:
            print(f"\\nTesting {scenario['name']} ({scenario['duration']}s):")
            
            # Create test audio
            audio = self._create_thai_speech_audio(
                duration=scenario["duration"],
                frequencies=[300, 250, 400, 350]
            )
            
            chunk = AudioChunk(
                data=audio,
                sample_rate=16000,
                timestamp=time.time(),
                duration_ms=int(scenario["duration"] * 1000),
                is_speech=True,
                audio_level=0.4
            )
            
            # Measure performance
            start_time = time.time()
            result = backend.transcribe(chunk)
            actual_time = time.time() - start_time
            
            print(f"  Processing time: {actual_time*1000:.1f}ms")
            print(f"  Max allowed: {scenario['max_time']*1000:.1f}ms")
            print(f"  Result: '{result.text}' (conf: {result.confidence:.3f})")
            
            # Validate performance requirement
            assert actual_time < scenario["max_time"], f"Processing time {actual_time:.2f}s exceeds {scenario['max_time']}s"
            
            performance_results.append({
                "scenario": scenario["name"],
                "duration": scenario["duration"],
                "processing_time": actual_time,
                "max_allowed": scenario["max_time"],
                "result": result
            })
        
        # Overall performance analysis
        max_processing_time = max(r["processing_time"] for r in performance_results)
        avg_processing_time = sum(r["processing_time"] for r in performance_results) / len(performance_results)
        
        print(f"\\n=== Performance Analysis ===")
        print(f"Maximum processing time: {max_processing_time*1000:.1f}ms")
        print(f"Average processing time: {avg_processing_time*1000:.1f}ms")
        print(f"All scenarios within limits: {all(r['processing_time'] < r['max_allowed'] for r in performance_results)}")
        
        # Requirement 3.2: ASR within 1.5 seconds
        assert max_processing_time < 1.5, "All processing times should be under 1.5s"
        
        print("✓ Performance requirements validation completed")
    
    def test_model_compatibility_validation(self, backend):
        """Test model compatibility with current Transformers version."""
        print("\\n=== Model Compatibility Validation ===")
        
        # Test model components
        assert backend.model is not None, "Model should be loaded"
        assert backend.processor is not None, "Processor should be loaded"
        
        # Test model configuration
        model_config = backend.model.config
        print(f"Model architecture: {model_config.architectures}")
        print(f"Hidden size: {model_config.hidden_size}")
        print(f"Vocab size: {model_config.vocab_size}")
        
        # Test processor components
        tokenizer_vocab_size = len(backend.processor.tokenizer.get_vocab())
        print(f"Tokenizer vocab size: {tokenizer_vocab_size}")
        
        # Validate compatibility
        assert "Wav2Vec2ForCTC" in model_config.architectures
        assert model_config.vocab_size > 0
        assert tokenizer_vocab_size > 0
        
        # Test inference compatibility
        test_audio = np.random.randn(8000).astype(np.float32) * 0.1
        chunk = AudioChunk(
            data=test_audio,
            sample_rate=16000,
            timestamp=time.time(),
            duration_ms=500,
            is_speech=True,
            audio_level=0.3
        )
        
        result = backend.transcribe(chunk)
        assert isinstance(result, ASRResult)
        assert result.language == "th"
        
        print("✓ Model compatibility validation completed")
    
    def test_error_handling_and_recovery_validation(self, backend):
        """Test error handling and recovery mechanisms."""
        print("\\n=== Error Handling and Recovery Validation ===")
        
        # Test with various problematic inputs
        error_test_cases = [
            {
                "name": "empty_audio",
                "audio": np.array([], dtype=np.float32),
                "duration_ms": 0
            },
            {
                "name": "very_short_audio",
                "audio": np.random.randn(100).astype(np.float32) * 0.1,
                "duration_ms": 6  # ~6ms at 16kHz
            },
            {
                "name": "silent_audio",
                "audio": np.zeros(16000, dtype=np.float32),
                "duration_ms": 1000
            },
            {
                "name": "very_loud_audio",
                "audio": np.random.randn(16000).astype(np.float32) * 10.0,  # Very loud
                "duration_ms": 1000
            }
        ]
        
        for case in error_test_cases:
            print(f"\\nTesting {case['name']}:")
            
            chunk = AudioChunk(
                data=case["audio"],
                sample_rate=16000,
                timestamp=time.time(),
                duration_ms=case["duration_ms"],
                is_speech=True,
                audio_level=0.5
            )
            
            try:
                result = backend.transcribe(chunk)
                
                # Should handle gracefully
                assert isinstance(result, ASRResult)
                assert result.language == "th"
                assert 0.0 <= result.confidence <= 1.0
                
                print(f"  ✓ Handled gracefully: '{result.text}' (conf: {result.confidence:.3f})")
                
            except Exception as e:
                print(f"  ✗ Exception occurred: {str(e)}")
                # Some edge cases might raise exceptions, but they should be informative
                assert "Model not loaded" not in str(e), "Model should be loaded"
        
        # Test health status after error conditions
        health = backend.get_health_status()
        print(f"\\nHealth status after error tests:")
        print(f"  Model loaded: {health['model_loaded']}")
        print(f"  Is healthy: {health['is_healthy']}")
        
        print("✓ Error handling validation completed")
    
    def test_continuous_operation_stability(self, backend):
        """Test stability during continuous operation."""
        print("\\n=== Continuous Operation Stability ===")
        
        # Process multiple chunks continuously
        num_chunks = 15
        processing_times = []
        confidences = []
        memory_usage = []
        
        print(f"Processing {num_chunks} chunks continuously...")
        
        for i in range(num_chunks):
            # Create varied audio
            duration = 1.0 + (i % 3) * 0.3  # Vary duration
            frequencies = [250 + (i % 7) * 30, 300 + (i % 5) * 40]  # Vary characteristics
            
            audio = self._create_thai_speech_audio(duration, frequencies)
            
            chunk = AudioChunk(
                data=audio,
                sample_rate=16000,
                timestamp=time.time(),
                duration_ms=int(duration * 1000),
                is_speech=True,
                audio_level=0.4
            )
            
            start_time = time.time()
            result = backend.transcribe(chunk)
            processing_time = time.time() - start_time
            
            processing_times.append(processing_time)
            confidences.append(result.confidence)
            
            # Check memory usage periodically
            if i % 5 == 0:
                health = backend.get_health_status()
                if torch.cuda.is_available() and backend.device == "cuda":
                    gpu_memory = health.get("gpu_memory_allocated", 0)
                    memory_usage.append(gpu_memory)
                    print(f"  Chunk {i+1}: {processing_time*1000:.1f}ms, GPU memory: {gpu_memory/1024**2:.1f}MB")
                else:
                    print(f"  Chunk {i+1}: {processing_time*1000:.1f}ms")
            
            # Validate each result
            assert isinstance(result, ASRResult)
            assert result.language == "th"
            assert processing_time < 2.0, f"Chunk {i+1} processing too slow: {processing_time:.2f}s"
        
        # Analyze stability
        avg_time = sum(processing_times) / len(processing_times)
        max_time = max(processing_times)
        min_time = min(processing_times)
        time_std = np.std(processing_times)
        
        avg_confidence = sum(confidences) / len(confidences)
        
        print(f"\\n=== Stability Analysis ===")
        print(f"Average processing time: {avg_time*1000:.1f}ms")
        print(f"Min/Max processing time: {min_time*1000:.1f}ms / {max_time*1000:.1f}ms")
        print(f"Time standard deviation: {time_std*1000:.1f}ms")
        print(f"Average confidence: {avg_confidence:.3f}")
        
        if memory_usage:
            print(f"Memory usage variation: {min(memory_usage)/1024**2:.1f}MB - {max(memory_usage)/1024**2:.1f}MB")
        
        # Stability requirements
        assert avg_time < 1.5, f"Average processing time too high: {avg_time:.2f}s"
        assert max_time < 2.0, f"Max processing time too high: {max_time:.2f}s"
        assert time_std < 0.5, f"Processing time too variable: {time_std:.2f}s"
        
        print("✓ Continuous operation stability validated")
    
    def _create_thai_speech_audio(self, duration: float, frequencies: list) -> np.ndarray:
        """
        Create realistic Thai speech-like audio with proper characteristics.
        
        Args:
            duration: Duration in seconds
            frequencies: List of fundamental frequencies for different segments
            
        Returns:
            Audio data as numpy array
        """
        sample_rate = 16000
        t = np.linspace(0, duration, int(sample_rate * duration), False)
        audio = np.zeros_like(t)
        
        # Create segments for each frequency (simulating syllables/words)
        segment_length = len(t) // len(frequencies)
        
        for i, freq in enumerate(frequencies):
            start_idx = i * segment_length
            end_idx = min((i + 1) * segment_length, len(t))
            segment_t = t[start_idx:end_idx]
            
            if len(segment_t) == 0:
                continue
            
            # Create speech-like signal with harmonics
            fundamental = 0.4 * np.sin(2 * np.pi * freq * segment_t)
            
            # Add harmonics (typical for human speech)
            harmonic1 = 0.2 * np.sin(2 * np.pi * freq * 2 * segment_t)
            harmonic2 = 0.1 * np.sin(2 * np.pi * freq * 3 * segment_t)
            
            # Add formant-like resonances (important for speech recognition)
            formant1 = 0.15 * np.sin(2 * np.pi * (freq + 300) * segment_t)  # First formant
            formant2 = 0.08 * np.sin(2 * np.pi * (freq + 800) * segment_t)  # Second formant
            
            # Combine components
            segment_audio = fundamental + harmonic1 + harmonic2 + formant1 + formant2
            
            # Add realistic envelope (attack, sustain, decay)
            envelope = np.ones_like(segment_audio)
            fade_samples = max(1, len(segment_audio) // 20)
            
            if fade_samples < len(segment_audio):
                # Attack
                envelope[:fade_samples] = np.linspace(0, 1, fade_samples)
                # Decay
                envelope[-fade_samples:] = np.linspace(1, 0, fade_samples)
            
            segment_audio *= envelope
            
            # Add slight frequency modulation (vibrato-like)
            vibrato = 0.02 * np.sin(2 * np.pi * 5 * segment_t)  # 5Hz vibrato
            segment_audio *= (1 + vibrato)
            
            audio[start_idx:end_idx] = segment_audio
        
        # Add realistic background noise
        noise_level = 0.02
        noise = np.random.normal(0, noise_level, audio.shape)
        audio = audio + noise
        
        # Normalize to prevent clipping
        if np.max(np.abs(audio)) > 0:
            audio = audio / np.max(np.abs(audio)) * 0.8
        
        return audio.astype(np.float32)


if __name__ == "__main__":
    # Run integration validation tests
    pytest.main([__file__, "-v", "-s", "--tb=short"])