"""Audio visualization components for real-time GUI feedback."""

import numpy as np
from typing import List, Tuple, Optional
from collections import deque
import time


class AudioLevelMeter:
    """Real-time audio level meter for GUI visualization."""
    
    def __init__(self,
                 history_length: int = 50,
                 peak_hold_time: float = 1.0,
                 decay_rate: float = 0.95):
        """Initialize audio level meter.
        
        Args:
            history_length: Number of level samples to keep in history
            peak_hold_time: Time to hold peak values in seconds
            decay_rate: Rate at which levels decay (0.0 to 1.0)
        """
        self.history_length = history_length
        self.peak_hold_time = peak_hold_time
        self.decay_rate = decay_rate
        
        # Level history
        self._rms_history = deque(maxlen=history_length)
        self._peak_history = deque(maxlen=history_length)
        self._time_history = deque(maxlen=history_length)
        
        # Peak hold tracking
        self._held_peak = 0.0
        self._peak_hold_timestamp = 0.0
        
        # Current levels
        self._current_rms = 0.0
        self._current_peak = 0.0
        
        # Smoothing
        self._smoothed_rms = 0.0
        self._smoothed_peak = 0.0
        
        # Validate parameters
        if history_length <= 0:
            raise ValueError("History length must be positive")
        if not (0.0 <= decay_rate <= 1.0):
            raise ValueError("Decay rate must be between 0.0 and 1.0")
        if peak_hold_time < 0:
            raise ValueError("Peak hold time cannot be negative")
    
    def update(self, audio_data: np.ndarray) -> None:
        """Update meter with new audio data.
        
        Args:
            audio_data: Audio data array
        """
        if audio_data is None or len(audio_data) == 0:
            # Update with silence
            self._update_levels(0.0, 0.0)
            return
        
        # Calculate RMS level
        rms = np.sqrt(np.mean(audio_data.astype(np.float64) ** 2))
        
        # Calculate peak level
        peak = np.max(np.abs(audio_data))
        
        # Update levels
        self._update_levels(float(rms), float(peak))
    
    def _update_levels(self, rms: float, peak: float) -> None:
        """Update internal level tracking.
        
        Args:
            rms: RMS level
            peak: Peak level
        """
        current_time = time.time()
        
        # Update current levels
        self._current_rms = rms
        self._current_peak = peak
        
        # Apply smoothing
        self._smoothed_rms = (self._smoothed_rms * self.decay_rate + 
                             rms * (1.0 - self.decay_rate))
        self._smoothed_peak = (self._smoothed_peak * self.decay_rate + 
                              peak * (1.0 - self.decay_rate))
        
        # Update peak hold
        if peak > self._held_peak:
            self._held_peak = peak
            self._peak_hold_timestamp = current_time
        elif current_time - self._peak_hold_timestamp > self.peak_hold_time:
            # Decay held peak
            self._held_peak *= self.decay_rate
        
        # Add to history
        self._rms_history.append(rms)
        self._peak_history.append(peak)
        self._time_history.append(current_time)
    
    def get_current_rms(self) -> float:
        """Get current RMS level.
        
        Returns:
            Current RMS level (0.0 to 1.0)
        """
        return min(1.0, self._current_rms)
    
    def get_current_peak(self) -> float:
        """Get current peak level.
        
        Returns:
            Current peak level (0.0 to 1.0)
        """
        return min(1.0, self._current_peak)
    
    def get_smoothed_rms(self) -> float:
        """Get smoothed RMS level.
        
        Returns:
            Smoothed RMS level (0.0 to 1.0)
        """
        return min(1.0, self._smoothed_rms)
    
    def get_smoothed_peak(self) -> float:
        """Get smoothed peak level.
        
        Returns:
            Smoothed peak level (0.0 to 1.0)
        """
        return min(1.0, self._smoothed_peak)
    
    def get_held_peak(self) -> float:
        """Get held peak level.
        
        Returns:
            Held peak level (0.0 to 1.0)
        """
        return min(1.0, self._held_peak)
    
    def get_rms_history(self) -> List[float]:
        """Get RMS level history.
        
        Returns:
            List of historical RMS levels
        """
        return list(self._rms_history)
    
    def get_peak_history(self) -> List[float]:
        """Get peak level history.
        
        Returns:
            List of historical peak levels
        """
        return list(self._peak_history)
    
    def get_time_history(self) -> List[float]:
        """Get timestamp history.
        
        Returns:
            List of timestamps corresponding to level history
        """
        return list(self._time_history)
    
    def get_db_level(self, linear_level: float) -> float:
        """Convert linear level to dB.
        
        Args:
            linear_level: Linear level (0.0 to 1.0)
            
        Returns:
            Level in dB (-60 to 0)
        """
        if linear_level <= 1e-10:
            return -60.0
        
        db = 20 * np.log10(linear_level)
        return max(-60.0, db)
    
    def reset(self) -> None:
        """Reset meter state."""
        self._rms_history.clear()
        self._peak_history.clear()
        self._time_history.clear()
        self._held_peak = 0.0
        self._peak_hold_timestamp = 0.0
        self._current_rms = 0.0
        self._current_peak = 0.0
        self._smoothed_rms = 0.0
        self._smoothed_peak = 0.0


class SpectrumAnalyzer:
    """Real-time spectrum analyzer for audio visualization."""
    
    def __init__(self,
                 sample_rate: int = 16000,
                 fft_size: int = 1024,
                 overlap: float = 0.5,
                 window_type: str = 'hann'):
        """Initialize spectrum analyzer.
        
        Args:
            sample_rate: Audio sample rate in Hz
            fft_size: FFT size (power of 2)
            overlap: Overlap ratio between FFT windows (0.0 to 1.0)
            window_type: Window function type ('hann', 'hamming', 'blackman')
        """
        self.sample_rate = sample_rate
        self.fft_size = fft_size
        self.overlap = overlap
        self.window_type = window_type
        
        # Create window function
        if window_type == 'hann':
            self.window = np.hanning(fft_size)
        elif window_type == 'hamming':
            self.window = np.hamming(fft_size)
        elif window_type == 'blackman':
            self.window = np.blackman(fft_size)
        else:
            self.window = np.ones(fft_size)  # Rectangular window
        
        # Validate parameters
        if fft_size <= 0 or (fft_size & (fft_size - 1)) != 0:
            raise ValueError("FFT size must be a positive power of 2")
        if not (0.0 <= overlap < 1.0):
            raise ValueError("Overlap must be between 0.0 and 1.0")
        if sample_rate <= 0:
            raise ValueError("Sample rate must be positive")
        
        # Frequency bins
        self.frequencies = np.fft.fftfreq(fft_size, 1.0 / sample_rate)[:fft_size // 2]
        
        # Current spectrum
        self._current_spectrum = np.zeros(fft_size // 2)
        self._smoothed_spectrum = np.zeros(fft_size // 2)
        
        # Smoothing factor
        self._smoothing_factor = 0.8
        
        # Audio buffer for windowing
        self._audio_buffer = np.zeros(fft_size)
    
    def update(self, audio_data: np.ndarray) -> None:
        """Update spectrum with new audio data.
        
        Args:
            audio_data: Audio data array
        """
        if audio_data is None or len(audio_data) == 0:
            return
        
        # Add new data to buffer
        if len(audio_data) >= self.fft_size:
            # Use the last fft_size samples
            self._audio_buffer = audio_data[-self.fft_size:].copy()
        else:
            # Shift buffer and add new data
            shift_amount = len(audio_data)
            self._audio_buffer[:-shift_amount] = self._audio_buffer[shift_amount:]
            self._audio_buffer[-shift_amount:] = audio_data
        
        # Compute FFT
        self._compute_spectrum()
    
    def _compute_spectrum(self) -> None:
        """Compute power spectrum from current audio buffer."""
        # Apply window
        windowed_data = self._audio_buffer * self.window
        
        # Compute FFT
        fft_result = np.fft.fft(windowed_data)
        
        # Compute power spectrum (magnitude squared)
        power_spectrum = np.abs(fft_result[:self.fft_size // 2]) ** 2
        
        # Convert to dB scale
        power_spectrum_db = 10 * np.log10(power_spectrum + 1e-10)
        
        # Normalize to 0-1 range (assuming -80dB to 0dB range)
        normalized_spectrum = np.clip((power_spectrum_db + 80.0) / 80.0, 0.0, 1.0)
        
        # Update current spectrum
        self._current_spectrum = normalized_spectrum
        
        # Apply smoothing
        self._smoothed_spectrum = (self._smoothed_spectrum * self._smoothing_factor + 
                                  normalized_spectrum * (1.0 - self._smoothing_factor))
    
    def get_spectrum(self, smoothed: bool = True) -> np.ndarray:
        """Get current power spectrum.
        
        Args:
            smoothed: Whether to return smoothed spectrum
            
        Returns:
            Power spectrum array (0.0 to 1.0)
        """
        if smoothed:
            return self._smoothed_spectrum.copy()
        else:
            return self._current_spectrum.copy()
    
    def get_frequencies(self) -> np.ndarray:
        """Get frequency bins.
        
        Returns:
            Frequency array in Hz
        """
        return self.frequencies.copy()
    
    def get_frequency_bands(self, num_bands: int = 10) -> Tuple[np.ndarray, np.ndarray]:
        """Get spectrum divided into frequency bands.
        
        Args:
            num_bands: Number of frequency bands
            
        Returns:
            Tuple of (band_frequencies, band_levels)
        """
        if num_bands <= 0:
            raise ValueError("Number of bands must be positive")
        
        # Create logarithmic frequency bands
        min_freq = max(1.0, self.frequencies[1])  # Avoid DC component
        max_freq = self.frequencies[-1]
        
        band_edges = np.logspace(
            np.log10(min_freq), 
            np.log10(max_freq), 
            num_bands + 1
        )
        
        band_centers = np.sqrt(band_edges[:-1] * band_edges[1:])
        band_levels = np.zeros(num_bands)
        
        # Average spectrum within each band
        for i in range(num_bands):
            # Find frequency indices for this band
            start_idx = np.searchsorted(self.frequencies, band_edges[i])
            end_idx = np.searchsorted(self.frequencies, band_edges[i + 1])
            
            if end_idx > start_idx:
                band_levels[i] = np.mean(self._smoothed_spectrum[start_idx:end_idx])
        
        return band_centers, band_levels
    
    def reset(self) -> None:
        """Reset analyzer state."""
        self._current_spectrum.fill(0.0)
        self._smoothed_spectrum.fill(0.0)
        self._audio_buffer.fill(0.0)


class WaveformVisualizer:
    """Real-time waveform visualizer."""
    
    def __init__(self,
                 buffer_duration: float = 2.0,
                 sample_rate: int = 16000,
                 downsample_factor: int = 4):
        """Initialize waveform visualizer.
        
        Args:
            buffer_duration: Duration of waveform to display in seconds
            sample_rate: Audio sample rate in Hz
            downsample_factor: Factor to downsample for visualization
        """
        self.buffer_duration = buffer_duration
        self.sample_rate = sample_rate
        self.downsample_factor = downsample_factor
        
        # Validate parameters
        if buffer_duration <= 0:
            raise ValueError("Buffer duration must be positive")
        if sample_rate <= 0:
            raise ValueError("Sample rate must be positive")
        if downsample_factor <= 0:
            raise ValueError("Downsample factor must be positive")
        
        # Calculate buffer size
        self.buffer_size = int(buffer_duration * sample_rate // downsample_factor)
        
        # Waveform buffer
        self._waveform_buffer = deque(maxlen=self.buffer_size)
        self._time_buffer = deque(maxlen=self.buffer_size)
        
        # Current time offset
        self._time_offset = 0.0
    
    def update(self, audio_data: np.ndarray, timestamp: float) -> None:
        """Update waveform with new audio data.
        
        Args:
            audio_data: Audio data array
            timestamp: Timestamp of the audio data
        """
        if audio_data is None or len(audio_data) == 0:
            return
        
        # Downsample audio data
        if self.downsample_factor > 1:
            downsampled_data = audio_data[::self.downsample_factor]
        else:
            downsampled_data = audio_data
        
        # Add to buffer
        time_step = self.downsample_factor / self.sample_rate
        for i, sample in enumerate(downsampled_data):
            sample_time = timestamp + i * time_step
            self._waveform_buffer.append(float(sample))
            self._time_buffer.append(sample_time)
    
    def get_waveform(self) -> Tuple[np.ndarray, np.ndarray]:
        """Get current waveform data.
        
        Returns:
            Tuple of (time_array, amplitude_array)
        """
        if len(self._waveform_buffer) == 0:
            return np.array([]), np.array([])
        
        time_array = np.array(list(self._time_buffer))
        amplitude_array = np.array(list(self._waveform_buffer))
        
        return time_array, amplitude_array
    
    def get_latest_samples(self, num_samples: int) -> Tuple[np.ndarray, np.ndarray]:
        """Get the most recent samples.
        
        Args:
            num_samples: Number of recent samples to return
            
        Returns:
            Tuple of (time_array, amplitude_array)
        """
        if len(self._waveform_buffer) == 0:
            return np.array([]), np.array([])
        
        num_samples = min(num_samples, len(self._waveform_buffer))
        
        time_array = np.array(list(self._time_buffer)[-num_samples:])
        amplitude_array = np.array(list(self._waveform_buffer)[-num_samples:])
        
        return time_array, amplitude_array
    
    def reset(self) -> None:
        """Reset visualizer state."""
        self._waveform_buffer.clear()
        self._time_buffer.clear()
        self._time_offset = 0.0