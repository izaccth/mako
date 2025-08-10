"""Audio preprocessing for noise reduction and normalization."""

import numpy as np
import scipy.signal
from typing import Optional, Tuple
from .data_models import AudioChunk


class AudioPreprocessor:
    """Audio preprocessing for noise reduction, normalization, and format conversion."""
    
    def __init__(self,
                 sample_rate: int = 16000,
                 enable_noise_reduction: bool = True,
                 enable_normalization: bool = True,
                 enable_high_pass_filter: bool = True,
                 high_pass_cutoff: float = 80.0,
                 noise_gate_threshold: float = 0.01):
        """Initialize audio preprocessor.
        
        Args:
            sample_rate: Target sample rate in Hz
            enable_noise_reduction: Enable basic noise reduction
            enable_normalization: Enable audio normalization
            enable_high_pass_filter: Enable high-pass filter for low-frequency noise
            high_pass_cutoff: High-pass filter cutoff frequency in Hz
            noise_gate_threshold: Noise gate threshold (0.0 to 1.0)
        """
        self.sample_rate = sample_rate
        self.enable_noise_reduction = enable_noise_reduction
        self.enable_normalization = enable_normalization
        self.enable_high_pass_filter = enable_high_pass_filter
        self.high_pass_cutoff = high_pass_cutoff
        self.noise_gate_threshold = noise_gate_threshold
        
        # Validate parameters
        if sample_rate <= 0:
            raise ValueError("Sample rate must be positive")
        if not (0.0 <= noise_gate_threshold <= 1.0):
            raise ValueError("Noise gate threshold must be between 0.0 and 1.0")
        if high_pass_cutoff <= 0:
            raise ValueError("High-pass cutoff must be positive")
        
        # Initialize filters
        self._init_filters()
        
        # Noise estimation for adaptive noise reduction
        self._noise_estimate = None
        self._noise_update_rate = 0.1
        
        # Normalization parameters
        self._target_rms = 0.1
        self._max_gain = 10.0
    
    def _init_filters(self) -> None:
        """Initialize audio filters."""
        if self.enable_high_pass_filter and self.sample_rate > 0:
            # Design high-pass Butterworth filter
            nyquist = self.sample_rate / 2
            normalized_cutoff = self.high_pass_cutoff / nyquist
            
            # Ensure cutoff is within valid range
            normalized_cutoff = min(normalized_cutoff, 0.99)
            
            self._hp_b, self._hp_a = scipy.signal.butter(
                N=2,  # 2nd order filter
                Wn=normalized_cutoff,
                btype='high',
                analog=False
            )
            
            # Initialize filter state
            self._hp_zi = scipy.signal.lfilter_zi(self._hp_b, self._hp_a)
        else:
            self._hp_b = None
            self._hp_a = None
            self._hp_zi = None
    
    def process_chunk(self, chunk: AudioChunk) -> AudioChunk:
        """Process audio chunk with preprocessing pipeline.
        
        Args:
            chunk: Input AudioChunk to process
            
        Returns:
            Processed AudioChunk
        """
        if chunk is None or len(chunk.data) == 0:
            return chunk
        
        # Copy data to avoid modifying original
        processed_data = chunk.data.copy().astype(np.float32)
        
        # Apply preprocessing pipeline
        if self.enable_high_pass_filter:
            processed_data = self._apply_high_pass_filter(processed_data)
        
        if self.enable_noise_reduction:
            processed_data = self._apply_noise_reduction(processed_data)
        
        processed_data = self._apply_noise_gate(processed_data)
        
        if self.enable_normalization:
            processed_data = self._apply_normalization(processed_data)
        
        # Create new chunk with processed data
        return AudioChunk(
            data=processed_data,
            sample_rate=chunk.sample_rate,
            timestamp=chunk.timestamp,
            duration_ms=chunk.duration_ms,
            is_speech=chunk.is_speech,
            audio_level=chunk.audio_level
        )
    
    def _apply_high_pass_filter(self, audio_data: np.ndarray) -> np.ndarray:
        """Apply high-pass filter to remove low-frequency noise.
        
        Args:
            audio_data: Input audio data
            
        Returns:
            Filtered audio data
        """
        if self._hp_b is None or self._hp_a is None:
            return audio_data
        
        try:
            # Apply filter with state to maintain continuity between chunks
            filtered_data, self._hp_zi = scipy.signal.lfilter(
                self._hp_b, self._hp_a, audio_data, zi=self._hp_zi
            )
            return filtered_data.astype(np.float32)
        except Exception:
            # Return original data if filtering fails
            return audio_data
    
    def _apply_noise_reduction(self, audio_data: np.ndarray) -> np.ndarray:
        """Apply basic noise reduction using spectral subtraction.
        
        Args:
            audio_data: Input audio data
            
        Returns:
            Noise-reduced audio data
        """
        # Simple noise reduction using moving average for noise estimation
        if len(audio_data) < 10:
            return audio_data
        
        # Calculate current RMS
        current_rms = np.sqrt(np.mean(audio_data ** 2))
        
        # Update noise estimate (use minimum RMS as noise floor)
        if self._noise_estimate is None:
            self._noise_estimate = current_rms
        else:
            # Adaptive noise floor estimation
            if current_rms < self._noise_estimate:
                self._noise_estimate = current_rms
            else:
                # Slowly increase noise estimate to adapt to changing conditions
                self._noise_estimate += (current_rms - self._noise_estimate) * 0.001
        
        # Apply noise reduction if signal is above noise floor
        if current_rms > self._noise_estimate * 2.0:
            # Simple spectral subtraction approximation
            noise_factor = min(self._noise_estimate / (current_rms + 1e-10), 0.5)
            return audio_data * (1.0 - noise_factor)
        
        return audio_data
    
    def _apply_noise_gate(self, audio_data: np.ndarray) -> np.ndarray:
        """Apply noise gate to suppress low-level noise.
        
        Args:
            audio_data: Input audio data
            
        Returns:
            Gated audio data
        """
        if self.noise_gate_threshold <= 0:
            return audio_data
        
        # Calculate RMS in overlapping windows
        window_size = min(len(audio_data) // 4, 512)
        if window_size < 10:
            return audio_data
        
        gated_data = audio_data.copy()
        
        for i in range(0, len(audio_data) - window_size, window_size // 2):
            window = audio_data[i:i + window_size]
            window_rms = np.sqrt(np.mean(window ** 2))
            
            if window_rms < self.noise_gate_threshold:
                # Apply gate (reduce amplitude)
                gate_factor = window_rms / self.noise_gate_threshold
                gated_data[i:i + window_size] *= gate_factor
        
        return gated_data
    
    def _apply_normalization(self, audio_data: np.ndarray) -> np.ndarray:
        """Apply audio normalization to maintain consistent levels.
        
        Args:
            audio_data: Input audio data
            
        Returns:
            Normalized audio data
        """
        if len(audio_data) == 0:
            return audio_data
        
        # Calculate current RMS
        current_rms = np.sqrt(np.mean(audio_data ** 2))
        
        if current_rms < 1e-10:  # Avoid division by zero
            return audio_data
        
        # Calculate gain to reach target RMS
        gain = self._target_rms / current_rms
        
        # Limit maximum gain to prevent over-amplification
        gain = min(gain, self._max_gain)
        
        # Apply gain
        normalized_data = audio_data * gain
        
        # Prevent clipping
        max_val = np.max(np.abs(normalized_data))
        if max_val > 1.0:
            normalized_data = normalized_data / max_val
        
        return normalized_data
    
    def calculate_audio_level(self, audio_data: np.ndarray) -> float:
        """Calculate real-time audio level for GUI feedback.
        
        Args:
            audio_data: Input audio data
            
        Returns:
            Audio level (0.0 to 1.0)
        """
        if audio_data is None or len(audio_data) == 0:
            return 0.0
        
        # Calculate RMS level
        rms = np.sqrt(np.mean(audio_data.astype(np.float64) ** 2))
        
        # Convert to dB scale for better visualization
        if rms > 1e-10:
            db_level = 20 * np.log10(rms)
            # Normalize to 0-1 range (assuming -60dB to 0dB range)
            normalized_level = max(0.0, (db_level + 60.0) / 60.0)
            return min(1.0, normalized_level)
        
        return 0.0
    
    def calculate_peak_level(self, audio_data: np.ndarray) -> float:
        """Calculate peak audio level.
        
        Args:
            audio_data: Input audio data
            
        Returns:
            Peak level (0.0 to 1.0)
        """
        if audio_data is None or len(audio_data) == 0:
            return 0.0
        
        return min(1.0, np.max(np.abs(audio_data)))
    
    def convert_sample_rate(self, 
                          audio_data: np.ndarray, 
                          source_rate: int, 
                          target_rate: int) -> np.ndarray:
        """Convert audio sample rate.
        
        Args:
            audio_data: Input audio data
            source_rate: Source sample rate in Hz
            target_rate: Target sample rate in Hz
            
        Returns:
            Resampled audio data
        """
        if source_rate == target_rate or len(audio_data) == 0:
            return audio_data
        
        try:
            # Calculate resampling ratio
            ratio = target_rate / source_rate
            
            # Use scipy's resample for high-quality resampling
            num_samples = int(len(audio_data) * ratio)
            resampled_data = scipy.signal.resample(audio_data, num_samples)
            
            return resampled_data.astype(np.float32)
            
        except Exception:
            # Fallback to simple linear interpolation
            return self._simple_resample(audio_data, source_rate, target_rate)
    
    def _simple_resample(self, 
                        audio_data: np.ndarray, 
                        source_rate: int, 
                        target_rate: int) -> np.ndarray:
        """Simple linear interpolation resampling fallback.
        
        Args:
            audio_data: Input audio data
            source_rate: Source sample rate
            target_rate: Target sample rate
            
        Returns:
            Resampled audio data
        """
        if len(audio_data) == 0:
            return audio_data
        
        # Calculate new length
        ratio = target_rate / source_rate
        new_length = int(len(audio_data) * ratio)
        
        # Create new time indices
        old_indices = np.arange(len(audio_data))
        new_indices = np.linspace(0, len(audio_data) - 1, new_length)
        
        # Interpolate
        resampled_data = np.interp(new_indices, old_indices, audio_data)
        
        return resampled_data.astype(np.float32)
    
    def convert_bit_depth(self, 
                         audio_data: np.ndarray, 
                         target_dtype: np.dtype) -> np.ndarray:
        """Convert audio bit depth.
        
        Args:
            audio_data: Input audio data (assumed to be float32 in [-1, 1])
            target_dtype: Target data type (e.g., np.int16, np.int32)
            
        Returns:
            Converted audio data
        """
        if audio_data.dtype == target_dtype:
            return audio_data
        
        if target_dtype == np.int16:
            # Convert to 16-bit integer
            return (audio_data * 32767).astype(np.int16)
        elif target_dtype == np.int32:
            # Convert to 32-bit integer
            return (audio_data * 2147483647).astype(np.int32)
        elif target_dtype == np.float32:
            # Ensure float32
            return audio_data.astype(np.float32)
        elif target_dtype == np.float64:
            # Convert to float64
            return audio_data.astype(np.float64)
        else:
            raise ValueError(f"Unsupported target dtype: {target_dtype}")
    
    def get_config(self) -> dict:
        """Get preprocessor configuration.
        
        Returns:
            Dictionary with preprocessor configuration
        """
        return {
            'sample_rate': self.sample_rate,
            'enable_noise_reduction': self.enable_noise_reduction,
            'enable_normalization': self.enable_normalization,
            'enable_high_pass_filter': self.enable_high_pass_filter,
            'high_pass_cutoff': self.high_pass_cutoff,
            'noise_gate_threshold': self.noise_gate_threshold,
            'target_rms': self._target_rms,
            'max_gain': self._max_gain,
            'current_noise_estimate': self._noise_estimate
        }
    
    def reset_state(self) -> None:
        """Reset preprocessor state."""
        self._noise_estimate = None
        if self.enable_high_pass_filter and self._hp_b is not None:
            self._hp_zi = scipy.signal.lfilter_zi(self._hp_b, self._hp_a)
    
    def set_noise_gate_threshold(self, threshold: float) -> None:
        """Set noise gate threshold.
        
        Args:
            threshold: New threshold value (0.0 to 1.0)
        """
        if not (0.0 <= threshold <= 1.0):
            raise ValueError("Threshold must be between 0.0 and 1.0")
        self.noise_gate_threshold = threshold
    
    def set_target_rms(self, target_rms: float) -> None:
        """Set target RMS for normalization.
        
        Args:
            target_rms: New target RMS value
        """
        if target_rms <= 0:
            raise ValueError("Target RMS must be positive")
        self._target_rms = target_rms