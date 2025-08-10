"""Audio buffering system with circular buffer for continuous streaming."""

import numpy as np
import threading
import time
from typing import Optional, List
from collections import deque
from .data_models import AudioChunk


class AudioBuffer:
    """Circular buffer for continuous audio streaming."""
    
    def __init__(self, 
                 max_duration_seconds: float = 10.0,
                 sample_rate: int = 16000,
                 overlap_ratio: float = 0.5):
        """Initialize audio buffer.
        
        Args:
            max_duration_seconds: Maximum buffer duration in seconds
            sample_rate: Audio sample rate in Hz
            overlap_ratio: Overlap ratio for chunk extraction (0.0 to 1.0)
        """
        self.max_duration_seconds = max_duration_seconds
        self.sample_rate = sample_rate
        self.overlap_ratio = overlap_ratio
        
        # Calculate buffer size in samples
        self.max_samples = int(max_duration_seconds * sample_rate)
        
        # Circular buffer using deque for efficient operations
        self._buffer = deque(maxlen=self.max_samples)
        self._timestamps = deque(maxlen=self.max_samples)
        self._lock = threading.RLock()
        
        # Validate parameters
        if max_duration_seconds <= 0:
            raise ValueError("Max duration must be positive")
        if sample_rate <= 0:
            raise ValueError("Sample rate must be positive")
        if not (0.0 <= overlap_ratio < 1.0):
            raise ValueError("Overlap ratio must be between 0.0 and 1.0")
    
    def add_chunk(self, chunk: AudioChunk) -> None:
        """Add audio chunk to buffer.
        
        Args:
            chunk: AudioChunk to add to buffer
        """
        if chunk is None or len(chunk.data) == 0:
            return
            
        with self._lock:
            # Add samples to buffer
            for i, sample in enumerate(chunk.data):
                # Calculate timestamp for this sample
                sample_timestamp = chunk.timestamp + (i / chunk.sample_rate)
                
                self._buffer.append(sample)
                self._timestamps.append(sample_timestamp)
    
    def get_chunk(self, duration_seconds: float, 
                  remove_from_buffer: bool = False) -> Optional[AudioChunk]:
        """Get audio chunk of specified duration from buffer.
        
        Args:
            duration_seconds: Duration of chunk to extract in seconds
            remove_from_buffer: Whether to remove extracted data from buffer
            
        Returns:
            AudioChunk if sufficient data available, None otherwise
        """
        if duration_seconds <= 0:
            return None
            
        samples_needed = int(duration_seconds * self.sample_rate)
        
        with self._lock:
            if len(self._buffer) < samples_needed:
                return None
            
            # Extract samples
            if remove_from_buffer:
                # Remove from front of buffer
                audio_data = np.array([self._buffer.popleft() 
                                     for _ in range(samples_needed)])
                timestamps = [self._timestamps.popleft() 
                            for _ in range(samples_needed)]
            else:
                # Copy from front of buffer without removing
                audio_data = np.array(list(self._buffer)[:samples_needed])
                timestamps = list(self._timestamps)[:samples_needed]
            
            if len(timestamps) == 0:
                return None
            
            # Calculate audio level (RMS)
            audio_level = float(np.sqrt(np.mean(audio_data ** 2))) if len(audio_data) > 0 else 0.0
            audio_level = min(audio_level, 1.0)  # Clamp to [0, 1]
                
            return AudioChunk(
                data=audio_data,
                sample_rate=self.sample_rate,
                timestamp=timestamps[0],
                duration_ms=int(duration_seconds * 1000),
                is_speech=False,  # Will be determined by VAD
                audio_level=audio_level
            )
    
    def get_overlapping_chunks(self, chunk_duration: float, 
                              step_duration: Optional[float] = None) -> List[AudioChunk]:
        """Get overlapping audio chunks from buffer.
        
        Args:
            chunk_duration: Duration of each chunk in seconds
            step_duration: Step size between chunks, None for automatic based on overlap_ratio
            
        Returns:
            List of overlapping AudioChunk objects
        """
        if step_duration is None:
            step_duration = chunk_duration * (1.0 - self.overlap_ratio)
        
        chunks = []
        chunk_samples = int(chunk_duration * self.sample_rate)
        step_samples = int(step_duration * self.sample_rate)
        
        with self._lock:
            buffer_length = len(self._buffer)
            
            if buffer_length < chunk_samples:
                return chunks
            
            # Extract overlapping chunks
            start_idx = 0
            while start_idx + chunk_samples <= buffer_length:
                end_idx = start_idx + chunk_samples
                
                # Extract chunk data
                audio_data = np.array(list(self._buffer)[start_idx:end_idx])
                timestamps = list(self._timestamps)[start_idx:end_idx]
                
                if len(timestamps) > 0:
                    # Calculate audio level (RMS)
                    audio_level = float(np.sqrt(np.mean(audio_data ** 2))) if len(audio_data) > 0 else 0.0
                    audio_level = min(audio_level, 1.0)  # Clamp to [0, 1]
                    
                    chunk = AudioChunk(
                        data=audio_data,
                        sample_rate=self.sample_rate,
                        timestamp=timestamps[0],
                        duration_ms=int(chunk_duration * 1000),
                        is_speech=False,  # Will be determined by VAD
                        audio_level=audio_level
                    )
                    chunks.append(chunk)
                
                start_idx += step_samples
        
        return chunks
    
    def get_latest_chunk(self, duration_seconds: float) -> Optional[AudioChunk]:
        """Get the most recent audio chunk of specified duration.
        
        Args:
            duration_seconds: Duration of chunk to extract in seconds
            
        Returns:
            AudioChunk if sufficient data available, None otherwise
        """
        if duration_seconds <= 0:
            return None
            
        samples_needed = int(duration_seconds * self.sample_rate)
        
        with self._lock:
            if len(self._buffer) < samples_needed:
                return None
            
            # Extract from end of buffer
            audio_data = np.array(list(self._buffer)[-samples_needed:])
            timestamps = list(self._timestamps)[-samples_needed:]
            
            if len(timestamps) == 0:
                return None
            
            # Calculate audio level (RMS)
            audio_level = float(np.sqrt(np.mean(audio_data ** 2))) if len(audio_data) > 0 else 0.0
            audio_level = min(audio_level, 1.0)  # Clamp to [0, 1]
                
            return AudioChunk(
                data=audio_data,
                sample_rate=self.sample_rate,
                timestamp=timestamps[0],
                duration_ms=int(duration_seconds * 1000),
                is_speech=False,  # Will be determined by VAD
                audio_level=audio_level
            )
    
    def clear(self) -> None:
        """Clear all data from buffer."""
        with self._lock:
            self._buffer.clear()
            self._timestamps.clear()
    
    def get_buffer_duration(self) -> float:
        """Get current buffer duration in seconds.
        
        Returns:
            Current buffer duration in seconds
        """
        with self._lock:
            return len(self._buffer) / self.sample_rate
    
    def get_buffer_size(self) -> int:
        """Get current buffer size in samples.
        
        Returns:
            Current buffer size in samples
        """
        with self._lock:
            return len(self._buffer)
    
    def is_full(self) -> bool:
        """Check if buffer is at maximum capacity.
        
        Returns:
            True if buffer is full, False otherwise
        """
        with self._lock:
            return len(self._buffer) >= self.max_samples
    
    def get_buffer_info(self) -> dict:
        """Get buffer status information.
        
        Returns:
            Dictionary with buffer status information
        """
        with self._lock:
            return {
                'current_samples': len(self._buffer),
                'max_samples': self.max_samples,
                'current_duration_seconds': self.get_buffer_duration(),
                'max_duration_seconds': self.max_duration_seconds,
                'is_full': self.is_full(),
                'sample_rate': self.sample_rate,
                'overlap_ratio': self.overlap_ratio
            }