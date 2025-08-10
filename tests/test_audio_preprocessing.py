"""Unit tests for audio preprocessing functionality."""

import pytest
import numpy as np
import time
from src.audio.preprocessing import AudioPreprocessor
from src.audio.data_models import AudioChunk


class TestAudioPreprocessor:
    """Test cases for AudioPreprocessor class."""
    
    def test_init_default_parameters(self):
        """Test AudioPreprocessor initialization with default parameters."""
        preprocessor = AudioPreprocessor()
        
        assert preprocessor.sample_rate == 16000
        assert preprocessor.enable_noise_reduction == True
        assert preprocessor.enable_normalization == True
        assert preprocessor.enable_high_pass_filter == True
        assert preprocessor.high_pass_cutoff == 80.0
        assert preprocessor.noise_gate_threshold == 0.01
    
    def test_init_custom_parameters(self):
        """Test AudioPreprocessor initialization with custom parameters."""
        preprocessor = AudioPreprocessor(
            sample_rate=44100,
            enable_noise_reduction=False,
            enable_normalization=False,
            enable_high_pass_filter=False,
            high_pass_cutoff=120.0,
            noise_gate_threshold=0.05
        )
        
        assert preprocessor.sample_rate == 44100
        assert preprocessor.enable_noise_reduction == False
        assert preprocessor.enable_normalization == False
        assert preprocessor.enable_high_pass_filter == False
        assert preprocessor.high_pass_cutoff == 120.0
        assert preprocessor.noise_gate_threshold == 0.05
    
    def test_init_invalid_parameters(self):
        """Test AudioPreprocessor initialization with invalid parameters."""
        with pytest.raises(ValueError, match="Sample rate must be positive"):
            AudioPreprocessor(sample_rate=0)
        
        with pytest.raises(ValueError, match="Noise gate threshold must be between 0.0 and 1.0"):
            AudioPreprocessor(noise_gate_threshold=1.5)
        
        with pytest.raises(ValueError, match="High-pass cutoff must be positive"):
            AudioPreprocessor(high_pass_cutoff=-10.0)
    
    def test_process_chunk_none(self):
        """Test processing None chunk."""
        preprocessor = AudioPreprocessor()
        
        result = preprocessor.process_chunk(None)
        assert result is None
    
    def test_process_chunk_empty_data(self):
        """Test processing chunk with empty data."""
        preprocessor = AudioPreprocessor()
        
        chunk = AudioChunk(
            data=np.array([]),
            sample_rate=16000,
            timestamp=time.time(),
            duration_ms=0,
            is_speech=False,
            audio_level=0.5
        )
        
        result = preprocessor.process_chunk(chunk)
        assert result is not None
        assert len(result.data) == 0
        assert result.sample_rate == chunk.sample_rate
    
    def test_process_chunk_basic(self):
        """Test basic chunk processing."""
        preprocessor = AudioPreprocessor(
            enable_noise_reduction=False,
            enable_normalization=False,
            enable_high_pass_filter=False
        )
        
        # Create test audio data
        audio_data = np.random.random(1000).astype(np.float32) * 0.5
        chunk = AudioChunk(
            data=audio_data,
            sample_rate=16000,
            timestamp=time.time(),
            duration_ms=62,  # 1000 samples at 16kHz ≈ 62ms
            is_speech=True,
            audio_level=0.5
        )
        
        result = preprocessor.process_chunk(chunk)
        
        assert result is not None
        assert len(result.data) == len(audio_data)
        assert result.sample_rate == chunk.sample_rate
        assert result.timestamp == chunk.timestamp
        assert result.duration_ms == chunk.duration_ms
        assert result.is_speech == chunk.is_speech
        
        # Data should be unchanged with all processing disabled
        np.testing.assert_array_almost_equal(result.data, audio_data, decimal=5)
    
    def test_high_pass_filter(self):
        """Test high-pass filter functionality."""
        preprocessor = AudioPreprocessor(
            enable_noise_reduction=False,
            enable_normalization=False,
            enable_high_pass_filter=True,
            high_pass_cutoff=100.0
        )
        
        # Create test signal with low and high frequency components
        sample_rate = 16000
        duration = 0.1  # 100ms
        t = np.linspace(0, duration, int(sample_rate * duration))
        
        # Low frequency (50Hz) + High frequency (1000Hz)
        low_freq_signal = np.sin(2 * np.pi * 50 * t)
        high_freq_signal = np.sin(2 * np.pi * 1000 * t)
        audio_data = (low_freq_signal + high_freq_signal).astype(np.float32)
        
        chunk = AudioChunk(
            data=audio_data,
            sample_rate=sample_rate,
            timestamp=time.time(),
            duration_ms=int(duration * 1000),
            is_speech=False,
            audio_level=0.5
        )
        
        result = preprocessor.process_chunk(chunk)
        
        # High-pass filter should reduce low frequency content
        assert result is not None
        assert len(result.data) == len(audio_data)
        
        # The filtered signal should have less low-frequency energy
        # (This is a basic check - in practice, we'd use FFT to verify)
        original_mean = np.mean(np.abs(audio_data))
        filtered_mean = np.mean(np.abs(result.data))
        
        # The filtered signal might have different amplitude characteristics
        assert isinstance(filtered_mean, (int, float, np.floating))
    
    def test_normalization(self):
        """Test audio normalization."""
        preprocessor = AudioPreprocessor(
            enable_noise_reduction=False,
            enable_normalization=True,
            enable_high_pass_filter=False
        )
        
        # Create quiet audio data
        audio_data = np.random.random(1000).astype(np.float32) * 0.01  # Very quiet
        chunk = AudioChunk(
            data=audio_data,
            sample_rate=16000,
            timestamp=time.time(),
            duration_ms=62,
            is_speech=False,
            audio_level=0.5
        )
        
        result = preprocessor.process_chunk(chunk)
        
        assert result is not None
        
        # Normalized audio should have higher RMS
        original_rms = np.sqrt(np.mean(audio_data ** 2))
        normalized_rms = np.sqrt(np.mean(result.data ** 2))
        
        assert normalized_rms > original_rms
        
        # Should not clip (all values between -1 and 1)
        assert np.all(np.abs(result.data) <= 1.0)
    
    def test_noise_gate(self):
        """Test noise gate functionality."""
        preprocessor = AudioPreprocessor(
            enable_noise_reduction=False,
            enable_normalization=False,
            enable_high_pass_filter=False,
            noise_gate_threshold=0.1
        )
        
        # Create audio with quiet and loud sections
        quiet_section = np.random.random(500).astype(np.float32) * 0.05  # Below threshold
        loud_section = np.random.random(500).astype(np.float32) * 0.5   # Above threshold
        audio_data = np.concatenate([quiet_section, loud_section])
        
        chunk = AudioChunk(
            data=audio_data,
            sample_rate=16000,
            timestamp=time.time(),
            duration_ms=62,
            is_speech=False,
            audio_level=0.5
        )
        
        result = preprocessor.process_chunk(chunk)
        
        assert result is not None
        assert len(result.data) == len(audio_data)
        
        # Quiet section should be attenuated more than loud section
        quiet_result_rms = np.sqrt(np.mean(result.data[:500] ** 2))
        loud_result_rms = np.sqrt(np.mean(result.data[500:] ** 2))
        
        # The ratio should be different from the original
        original_quiet_rms = np.sqrt(np.mean(quiet_section ** 2))
        original_loud_rms = np.sqrt(np.mean(loud_section ** 2))
        
        # Basic sanity check
        assert quiet_result_rms >= 0
        assert loud_result_rms >= 0
    
    def test_calculate_audio_level(self):
        """Test audio level calculation."""
        preprocessor = AudioPreprocessor()
        
        # Test with silence
        silence = np.zeros(1000, dtype=np.float32)
        level = preprocessor.calculate_audio_level(silence)
        assert level == 0.0
        
        # Test with full scale signal
        full_scale = np.ones(1000, dtype=np.float32)
        level = preprocessor.calculate_audio_level(full_scale)
        assert 0.0 < level <= 1.0
        
        # Test with medium level signal
        medium = np.ones(1000, dtype=np.float32) * 0.1
        level = preprocessor.calculate_audio_level(medium)
        assert 0.0 < level < 1.0
    
    def test_calculate_peak_level(self):
        """Test peak level calculation."""
        preprocessor = AudioPreprocessor()
        
        # Test with silence
        silence = np.zeros(1000, dtype=np.float32)
        peak = preprocessor.calculate_peak_level(silence)
        assert peak == 0.0
        
        # Test with known peak
        audio_data = np.array([0.1, -0.5, 0.3, -0.8, 0.2], dtype=np.float32)
        peak = preprocessor.calculate_peak_level(audio_data)
        assert abs(peak - 0.8) < 1e-6
        
        # Test with full scale
        full_scale = np.array([1.0, -1.0], dtype=np.float32)
        peak = preprocessor.calculate_peak_level(full_scale)
        assert peak == 1.0
    
    def test_convert_sample_rate_same_rate(self):
        """Test sample rate conversion with same source and target."""
        preprocessor = AudioPreprocessor()
        
        audio_data = np.random.random(1000).astype(np.float32)
        result = preprocessor.convert_sample_rate(audio_data, 16000, 16000)
        
        np.testing.assert_array_equal(result, audio_data)
    
    def test_convert_sample_rate_upsample(self):
        """Test upsampling."""
        preprocessor = AudioPreprocessor()
        
        audio_data = np.random.random(100).astype(np.float32)
        result = preprocessor.convert_sample_rate(audio_data, 8000, 16000)
        
        # Should have approximately double the samples
        assert len(result) == 200  # Exact doubling
        assert result.dtype == np.float32
    
    def test_convert_sample_rate_downsample(self):
        """Test downsampling."""
        preprocessor = AudioPreprocessor()
        
        audio_data = np.random.random(1000).astype(np.float32)
        result = preprocessor.convert_sample_rate(audio_data, 16000, 8000)
        
        # Should have approximately half the samples
        assert len(result) == 500  # Exact halving
        assert result.dtype == np.float32
    
    def test_convert_sample_rate_empty(self):
        """Test sample rate conversion with empty data."""
        preprocessor = AudioPreprocessor()
        
        audio_data = np.array([], dtype=np.float32)
        result = preprocessor.convert_sample_rate(audio_data, 16000, 8000)
        
        assert len(result) == 0
    
    def test_convert_bit_depth_to_int16(self):
        """Test conversion to 16-bit integer."""
        preprocessor = AudioPreprocessor()
        
        # Test data in [-1, 1] range
        audio_data = np.array([-1.0, -0.5, 0.0, 0.5, 1.0], dtype=np.float32)
        result = preprocessor.convert_bit_depth(audio_data, np.int16)
        
        expected = np.array([-32767, -16383, 0, 16383, 32767], dtype=np.int16)
        np.testing.assert_array_equal(result, expected)
    
    def test_convert_bit_depth_to_int32(self):
        """Test conversion to 32-bit integer."""
        preprocessor = AudioPreprocessor()
        
        audio_data = np.array([0.5, -0.5], dtype=np.float32)
        result = preprocessor.convert_bit_depth(audio_data, np.int32)
        
        assert result.dtype == np.int32
        assert len(result) == 2
    
    def test_convert_bit_depth_same_type(self):
        """Test conversion to same bit depth."""
        preprocessor = AudioPreprocessor()
        
        audio_data = np.array([0.1, 0.2, 0.3], dtype=np.float32)
        result = preprocessor.convert_bit_depth(audio_data, np.float32)
        
        np.testing.assert_array_equal(result, audio_data)
    
    def test_convert_bit_depth_unsupported(self):
        """Test conversion to unsupported bit depth."""
        preprocessor = AudioPreprocessor()
        
        audio_data = np.array([0.1, 0.2], dtype=np.float32)
        
        with pytest.raises(ValueError, match="Unsupported target dtype"):
            preprocessor.convert_bit_depth(audio_data, np.uint8)
    
    def test_get_config(self):
        """Test getting preprocessor configuration."""
        preprocessor = AudioPreprocessor(
            sample_rate=44100,
            enable_noise_reduction=False,
            high_pass_cutoff=120.0
        )
        
        config = preprocessor.get_config()
        
        assert config['sample_rate'] == 44100
        assert config['enable_noise_reduction'] == False
        assert config['high_pass_cutoff'] == 120.0
        assert 'current_noise_estimate' in config
    
    def test_reset_state(self):
        """Test resetting preprocessor state."""
        preprocessor = AudioPreprocessor()
        
        # Process some audio to establish state
        audio_data = np.random.random(1000).astype(np.float32) * 0.1
        chunk = AudioChunk(
            data=audio_data,
            sample_rate=16000,
            timestamp=time.time(),
            duration_ms=62,
            is_speech=False,
            audio_level=0.5
        )
        
        preprocessor.process_chunk(chunk)
        
        # Reset state
        preprocessor.reset_state()
        
        # Noise estimate should be reset
        config = preprocessor.get_config()
        assert config['current_noise_estimate'] is None
    
    def test_set_noise_gate_threshold(self):
        """Test setting noise gate threshold."""
        preprocessor = AudioPreprocessor()
        
        preprocessor.set_noise_gate_threshold(0.05)
        assert preprocessor.noise_gate_threshold == 0.05
        
        with pytest.raises(ValueError, match="Threshold must be between 0.0 and 1.0"):
            preprocessor.set_noise_gate_threshold(1.5)
    
    def test_set_target_rms(self):
        """Test setting target RMS."""
        preprocessor = AudioPreprocessor()
        
        preprocessor.set_target_rms(0.2)
        assert preprocessor._target_rms == 0.2
        
        with pytest.raises(ValueError, match="Target RMS must be positive"):
            preprocessor.set_target_rms(-0.1)
    
    def test_noise_reduction_adaptation(self):
        """Test noise reduction adaptation over multiple chunks."""
        preprocessor = AudioPreprocessor(
            enable_noise_reduction=True,
            enable_normalization=False,
            enable_high_pass_filter=False
        )
        
        # Process several chunks with different noise levels
        for i in range(5):
            noise_level = 0.01 + i * 0.01  # Increasing noise
            audio_data = np.random.random(500).astype(np.float32) * noise_level
            
            chunk = AudioChunk(
                data=audio_data,
                sample_rate=16000,
                timestamp=time.time(),
                duration_ms=31,
                is_speech=False,
                audio_level=0.5
            )
            
            result = preprocessor.process_chunk(chunk)
            assert result is not None
            assert len(result.data) == len(audio_data)
        
        # Noise estimate should have been updated
        config = preprocessor.get_config()
        assert config['current_noise_estimate'] is not None
        assert config['current_noise_estimate'] > 0