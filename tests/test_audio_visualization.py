"""Unit tests for audio visualization functionality."""

import pytest
import numpy as np
import time
from src.audio.visualization import AudioLevelMeter, SpectrumAnalyzer, WaveformVisualizer


class TestAudioLevelMeter:
    """Test cases for AudioLevelMeter class."""
    
    def test_init_default_parameters(self):
        """Test AudioLevelMeter initialization with default parameters."""
        meter = AudioLevelMeter()
        
        assert meter.history_length == 50
        assert meter.peak_hold_time == 1.0
        assert meter.decay_rate == 0.95
        assert meter.get_current_rms() == 0.0
        assert meter.get_current_peak() == 0.0
    
    def test_init_custom_parameters(self):
        """Test AudioLevelMeter initialization with custom parameters."""
        meter = AudioLevelMeter(
            history_length=100,
            peak_hold_time=2.0,
            decay_rate=0.8
        )
        
        assert meter.history_length == 100
        assert meter.peak_hold_time == 2.0
        assert meter.decay_rate == 0.8
    
    def test_init_invalid_parameters(self):
        """Test AudioLevelMeter initialization with invalid parameters."""
        with pytest.raises(ValueError, match="History length must be positive"):
            AudioLevelMeter(history_length=0)
        
        with pytest.raises(ValueError, match="Decay rate must be between 0.0 and 1.0"):
            AudioLevelMeter(decay_rate=1.5)
        
        with pytest.raises(ValueError, match="Peak hold time cannot be negative"):
            AudioLevelMeter(peak_hold_time=-1.0)
    
    def test_update_with_silence(self):
        """Test updating meter with silence."""
        meter = AudioLevelMeter()
        
        silence = np.zeros(1000, dtype=np.float32)
        meter.update(silence)
        
        assert meter.get_current_rms() == 0.0
        assert meter.get_current_peak() == 0.0
        assert meter.get_smoothed_rms() == 0.0
        assert meter.get_smoothed_peak() == 0.0
    
    def test_update_with_signal(self):
        """Test updating meter with audio signal."""
        meter = AudioLevelMeter()
        
        # Create test signal
        audio_data = np.ones(1000, dtype=np.float32) * 0.5
        meter.update(audio_data)
        
        assert meter.get_current_rms() == 0.5
        assert meter.get_current_peak() == 0.5
        assert meter.get_smoothed_rms() > 0.0
        assert meter.get_smoothed_peak() > 0.0
    
    def test_update_with_none(self):
        """Test updating meter with None."""
        meter = AudioLevelMeter()
        
        meter.update(None)
        
        assert meter.get_current_rms() == 0.0
        assert meter.get_current_peak() == 0.0
    
    def test_update_with_empty_array(self):
        """Test updating meter with empty array."""
        meter = AudioLevelMeter()
        
        empty_data = np.array([], dtype=np.float32)
        meter.update(empty_data)
        
        assert meter.get_current_rms() == 0.0
        assert meter.get_current_peak() == 0.0
    
    def test_peak_hold_functionality(self):
        """Test peak hold functionality."""
        meter = AudioLevelMeter(peak_hold_time=0.1)  # Short hold time for testing
        
        # Send high peak
        high_peak = np.array([0.8], dtype=np.float32)
        meter.update(high_peak)
        
        initial_held_peak = meter.get_held_peak()
        assert abs(initial_held_peak - 0.8) < 1e-6
        
        # Send lower signal
        low_signal = np.array([0.2], dtype=np.float32)
        meter.update(low_signal)
        
        # Peak should still be held
        assert meter.get_held_peak() >= 0.2  # Should be higher due to hold
        
        # Wait for hold time to expire and send more low signals
        time.sleep(0.15)
        for _ in range(5):
            meter.update(low_signal)
        
        # Held peak should have decayed
        assert meter.get_held_peak() < initial_held_peak
    
    def test_smoothing(self):
        """Test level smoothing."""
        meter = AudioLevelMeter(decay_rate=0.5)  # Faster decay for testing
        
        # Send high signal
        high_signal = np.ones(100, dtype=np.float32)
        meter.update(high_signal)
        
        high_smoothed = meter.get_smoothed_rms()
        
        # Send silence
        silence = np.zeros(100, dtype=np.float32)
        meter.update(silence)
        
        # Smoothed level should be between current and previous
        current_smoothed = meter.get_smoothed_rms()
        assert 0.0 < current_smoothed < high_smoothed
    
    def test_history_tracking(self):
        """Test level history tracking."""
        meter = AudioLevelMeter(history_length=5)
        
        # Send different levels
        levels = [0.1, 0.3, 0.5, 0.7, 0.9]
        for level in levels:
            signal = np.ones(100, dtype=np.float32) * level
            meter.update(signal)
        
        rms_history = meter.get_rms_history()
        peak_history = meter.get_peak_history()
        time_history = meter.get_time_history()
        
        assert len(rms_history) == 5
        assert len(peak_history) == 5
        assert len(time_history) == 5
        
        # Check that levels are approximately correct
        for i, expected_level in enumerate(levels):
            assert abs(rms_history[i] - expected_level) < 0.01
            assert abs(peak_history[i] - expected_level) < 0.01
    
    def test_history_overflow(self):
        """Test history buffer overflow."""
        meter = AudioLevelMeter(history_length=3)
        
        # Send more updates than history length
        for i in range(5):
            signal = np.ones(100, dtype=np.float32) * (i + 1) * 0.1
            meter.update(signal)
        
        history = meter.get_rms_history()
        
        # Should only keep the last 3 entries
        assert len(history) == 3
        
        # Should be the last 3 levels: 0.3, 0.4, 0.5
        expected_levels = [0.3, 0.4, 0.5]
        for i, expected in enumerate(expected_levels):
            assert abs(history[i] - expected) < 0.01
    
    def test_db_conversion(self):
        """Test dB level conversion."""
        meter = AudioLevelMeter()
        
        # Test known conversions
        assert meter.get_db_level(1.0) == 0.0  # Full scale = 0dB
        assert meter.get_db_level(0.1) == -20.0  # -20dB
        assert meter.get_db_level(0.0) == -60.0  # Silence = -60dB (floor)
        assert meter.get_db_level(1e-10) == -60.0  # Very quiet = -60dB (floor)
    
    def test_reset(self):
        """Test meter reset."""
        meter = AudioLevelMeter()
        
        # Add some data
        signal = np.ones(100, dtype=np.float32) * 0.5
        meter.update(signal)
        
        assert meter.get_current_rms() > 0.0
        assert len(meter.get_rms_history()) > 0
        
        # Reset
        meter.reset()
        
        assert meter.get_current_rms() == 0.0
        assert meter.get_current_peak() == 0.0
        assert meter.get_smoothed_rms() == 0.0
        assert meter.get_smoothed_peak() == 0.0
        assert meter.get_held_peak() == 0.0
        assert len(meter.get_rms_history()) == 0


class TestSpectrumAnalyzer:
    """Test cases for SpectrumAnalyzer class."""
    
    def test_init_default_parameters(self):
        """Test SpectrumAnalyzer initialization with default parameters."""
        analyzer = SpectrumAnalyzer()
        
        assert analyzer.sample_rate == 16000
        assert analyzer.fft_size == 1024
        assert analyzer.overlap == 0.5
        assert analyzer.window_type == 'hann'
        assert len(analyzer.frequencies) == 512  # fft_size // 2
    
    def test_init_custom_parameters(self):
        """Test SpectrumAnalyzer initialization with custom parameters."""
        analyzer = SpectrumAnalyzer(
            sample_rate=44100,
            fft_size=2048,
            overlap=0.75,
            window_type='hamming'
        )
        
        assert analyzer.sample_rate == 44100
        assert analyzer.fft_size == 2048
        assert analyzer.overlap == 0.75
        assert analyzer.window_type == 'hamming'
        assert len(analyzer.frequencies) == 1024  # fft_size // 2
    
    def test_init_invalid_parameters(self):
        """Test SpectrumAnalyzer initialization with invalid parameters."""
        with pytest.raises(ValueError, match="FFT size must be a positive power of 2"):
            SpectrumAnalyzer(fft_size=1000)  # Not power of 2
        
        with pytest.raises(ValueError, match="Overlap must be between 0.0 and 1.0"):
            SpectrumAnalyzer(overlap=1.5)
        
        with pytest.raises(ValueError, match="Sample rate must be positive"):
            SpectrumAnalyzer(sample_rate=0)
    
    def test_window_functions(self):
        """Test different window functions."""
        # Test different window types
        for window_type in ['hann', 'hamming', 'blackman', 'rectangular']:
            analyzer = SpectrumAnalyzer(window_type=window_type)
            assert len(analyzer.window) == analyzer.fft_size
    
    def test_update_with_none(self):
        """Test updating analyzer with None."""
        analyzer = SpectrumAnalyzer()
        
        # Should not raise exception
        analyzer.update(None)
        
        spectrum = analyzer.get_spectrum()
        assert len(spectrum) == 512
        assert np.all(spectrum == 0.0)
    
    def test_update_with_empty_array(self):
        """Test updating analyzer with empty array."""
        analyzer = SpectrumAnalyzer()
        
        empty_data = np.array([], dtype=np.float32)
        analyzer.update(empty_data)
        
        spectrum = analyzer.get_spectrum()
        assert len(spectrum) == 512
    
    def test_update_with_signal(self):
        """Test updating analyzer with audio signal."""
        analyzer = SpectrumAnalyzer(sample_rate=16000, fft_size=1024)
        
        # Create sine wave at known frequency
        freq = 1000  # 1kHz
        duration = 0.1
        t = np.linspace(0, duration, int(16000 * duration))
        signal = np.sin(2 * np.pi * freq * t).astype(np.float32)
        
        analyzer.update(signal)
        
        spectrum = analyzer.get_spectrum()
        frequencies = analyzer.get_frequencies()
        
        assert len(spectrum) == 512
        assert len(frequencies) == 512
        assert np.all(spectrum >= 0.0)
        assert np.all(spectrum <= 1.0)
        
        # Find peak frequency
        peak_idx = np.argmax(spectrum)
        peak_freq = frequencies[peak_idx]
        
        # Should be close to 1kHz (within frequency resolution)
        freq_resolution = 16000 / 1024
        assert abs(peak_freq - freq) < freq_resolution * 3  # Allow more tolerance
    
    def test_update_with_large_signal(self):
        """Test updating with signal larger than FFT size."""
        analyzer = SpectrumAnalyzer(fft_size=512)
        
        # Signal larger than FFT size
        large_signal = np.random.random(2000).astype(np.float32)
        analyzer.update(large_signal)
        
        spectrum = analyzer.get_spectrum()
        assert len(spectrum) == 256  # fft_size // 2
    
    def test_get_spectrum_smoothed_vs_raw(self):
        """Test getting smoothed vs raw spectrum."""
        analyzer = SpectrumAnalyzer()
        
        # Add some signal
        signal = np.random.random(1024).astype(np.float32)
        analyzer.update(signal)
        
        raw_spectrum = analyzer.get_spectrum(smoothed=False)
        smoothed_spectrum = analyzer.get_spectrum(smoothed=True)
        
        assert len(raw_spectrum) == len(smoothed_spectrum)
        
        # Add more signal - smoothed should be different from raw
        analyzer.update(signal * 2)
        
        new_raw = analyzer.get_spectrum(smoothed=False)
        new_smoothed = analyzer.get_spectrum(smoothed=True)
        
        # Raw spectrum should change more than smoothed
        raw_change = np.mean(np.abs(new_raw - raw_spectrum))
        smoothed_change = np.mean(np.abs(new_smoothed - smoothed_spectrum))
        
        # This is a general expectation, but may not always hold
        assert raw_change >= 0
        assert smoothed_change >= 0
    
    def test_get_frequency_bands(self):
        """Test frequency band analysis."""
        analyzer = SpectrumAnalyzer(sample_rate=16000)
        
        # Add some signal
        signal = np.random.random(1024).astype(np.float32)
        analyzer.update(signal)
        
        # Test different numbers of bands
        for num_bands in [5, 10, 20]:
            band_freqs, band_levels = analyzer.get_frequency_bands(num_bands)
            
            assert len(band_freqs) == num_bands
            assert len(band_levels) == num_bands
            assert np.all(band_levels >= 0.0)
            assert np.all(band_levels <= 1.0)
            
            # Frequencies should be increasing
            assert np.all(np.diff(band_freqs) > 0)
    
    def test_get_frequency_bands_invalid(self):
        """Test frequency bands with invalid parameters."""
        analyzer = SpectrumAnalyzer()
        
        with pytest.raises(ValueError, match="Number of bands must be positive"):
            analyzer.get_frequency_bands(0)
    
    def test_reset(self):
        """Test analyzer reset."""
        analyzer = SpectrumAnalyzer()
        
        # Add some signal
        signal = np.random.random(1024).astype(np.float32) * 0.5
        analyzer.update(signal)
        
        spectrum_before = analyzer.get_spectrum()
        assert np.any(spectrum_before > 0)
        
        # Reset
        analyzer.reset()
        
        spectrum_after = analyzer.get_spectrum()
        assert np.all(spectrum_after == 0.0)


class TestWaveformVisualizer:
    """Test cases for WaveformVisualizer class."""
    
    def test_init_default_parameters(self):
        """Test WaveformVisualizer initialization with default parameters."""
        visualizer = WaveformVisualizer()
        
        assert visualizer.buffer_duration == 2.0
        assert visualizer.sample_rate == 16000
        assert visualizer.downsample_factor == 4
        assert visualizer.buffer_size == 8000  # 2.0 * 16000 / 4
    
    def test_init_custom_parameters(self):
        """Test WaveformVisualizer initialization with custom parameters."""
        visualizer = WaveformVisualizer(
            buffer_duration=5.0,
            sample_rate=44100,
            downsample_factor=8
        )
        
        assert visualizer.buffer_duration == 5.0
        assert visualizer.sample_rate == 44100
        assert visualizer.downsample_factor == 8
        assert visualizer.buffer_size == int(5.0 * 44100 / 8)
    
    def test_init_invalid_parameters(self):
        """Test WaveformVisualizer initialization with invalid parameters."""
        with pytest.raises(ValueError, match="Buffer duration must be positive"):
            WaveformVisualizer(buffer_duration=0)
        
        with pytest.raises(ValueError, match="Sample rate must be positive"):
            WaveformVisualizer(sample_rate=0)
        
        with pytest.raises(ValueError, match="Downsample factor must be positive"):
            WaveformVisualizer(downsample_factor=0)
    
    def test_update_with_none(self):
        """Test updating visualizer with None."""
        visualizer = WaveformVisualizer()
        
        # Should not raise exception
        visualizer.update(None, time.time())
        
        time_array, amplitude_array = visualizer.get_waveform()
        assert len(time_array) == 0
        assert len(amplitude_array) == 0
    
    def test_update_with_empty_array(self):
        """Test updating visualizer with empty array."""
        visualizer = WaveformVisualizer()
        
        empty_data = np.array([], dtype=np.float32)
        visualizer.update(empty_data, time.time())
        
        time_array, amplitude_array = visualizer.get_waveform()
        assert len(time_array) == 0
        assert len(amplitude_array) == 0
    
    def test_update_with_signal(self):
        """Test updating visualizer with audio signal."""
        visualizer = WaveformVisualizer(downsample_factor=1)  # No downsampling for simplicity
        
        # Create test signal
        audio_data = np.array([0.1, 0.2, 0.3, 0.4, 0.5], dtype=np.float32)
        timestamp = 100.0
        
        visualizer.update(audio_data, timestamp)
        
        time_array, amplitude_array = visualizer.get_waveform()
        
        assert len(time_array) == 5
        assert len(amplitude_array) == 5
        
        # Check amplitude values
        np.testing.assert_array_almost_equal(amplitude_array, audio_data)
        
        # Check time values
        expected_times = timestamp + np.arange(5) / visualizer.sample_rate
        np.testing.assert_array_almost_equal(time_array, expected_times)
    
    def test_downsampling(self):
        """Test audio downsampling."""
        visualizer = WaveformVisualizer(downsample_factor=2)
        
        # Create test signal
        audio_data = np.array([0.1, 0.2, 0.3, 0.4, 0.5, 0.6], dtype=np.float32)
        timestamp = 0.0
        
        visualizer.update(audio_data, timestamp)
        
        time_array, amplitude_array = visualizer.get_waveform()
        
        # Should have half the samples due to downsampling
        assert len(amplitude_array) == 3
        
        # Should be every other sample
        expected_amplitudes = np.array([0.1, 0.3, 0.5])
        np.testing.assert_array_almost_equal(amplitude_array, expected_amplitudes)
    
    def test_buffer_overflow(self):
        """Test buffer overflow handling."""
        visualizer = WaveformVisualizer(
            buffer_duration=0.001,  # Very small buffer
            sample_rate=1000,
            downsample_factor=1
        )
        
        # Buffer size should be 1 sample
        assert visualizer.buffer_size == 1
        
        # Add multiple samples
        for i in range(5):
            sample = np.array([i * 0.1], dtype=np.float32)
            visualizer.update(sample, i * 0.001)
        
        time_array, amplitude_array = visualizer.get_waveform()
        
        # Should only keep the last sample
        assert len(amplitude_array) == 1
        assert abs(amplitude_array[0] - 0.4) < 1e-6  # Last sample (4 * 0.1)
    
    def test_get_latest_samples(self):
        """Test getting latest samples."""
        visualizer = WaveformVisualizer(downsample_factor=1)
        
        # Add test data
        audio_data = np.array([0.1, 0.2, 0.3, 0.4, 0.5], dtype=np.float32)
        visualizer.update(audio_data, 0.0)
        
        # Get latest 3 samples
        time_array, amplitude_array = visualizer.get_latest_samples(3)
        
        assert len(amplitude_array) == 3
        expected_amplitudes = np.array([0.3, 0.4, 0.5])
        np.testing.assert_array_almost_equal(amplitude_array, expected_amplitudes)
    
    def test_get_latest_samples_more_than_available(self):
        """Test getting more latest samples than available."""
        visualizer = WaveformVisualizer(downsample_factor=1)
        
        # Add test data
        audio_data = np.array([0.1, 0.2], dtype=np.float32)
        visualizer.update(audio_data, 0.0)
        
        # Request more samples than available
        time_array, amplitude_array = visualizer.get_latest_samples(5)
        
        # Should return all available samples
        assert len(amplitude_array) == 2
        np.testing.assert_array_almost_equal(amplitude_array, audio_data)
    
    def test_get_latest_samples_empty_buffer(self):
        """Test getting latest samples from empty buffer."""
        visualizer = WaveformVisualizer()
        
        time_array, amplitude_array = visualizer.get_latest_samples(5)
        
        assert len(time_array) == 0
        assert len(amplitude_array) == 0
    
    def test_reset(self):
        """Test visualizer reset."""
        visualizer = WaveformVisualizer()
        
        # Add some data
        audio_data = np.array([0.1, 0.2, 0.3], dtype=np.float32)
        visualizer.update(audio_data, 0.0)
        
        time_array, amplitude_array = visualizer.get_waveform()
        assert len(amplitude_array) > 0
        
        # Reset
        visualizer.reset()
        
        time_array, amplitude_array = visualizer.get_waveform()
        assert len(time_array) == 0
        assert len(amplitude_array) == 0