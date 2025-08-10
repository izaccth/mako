"""Audio capture system with device selection and microphone input."""

import sounddevice as sd
import numpy as np
import threading
import queue
import time
from typing import Optional, List, Dict, Any, Callable
from dataclasses import dataclass
from .data_models import AudioChunk


@dataclass
class AudioDevice:
    """Audio device information."""
    id: int
    name: str
    channels: int
    sample_rate: float
    is_default: bool


class AudioCapture:
    """Handles microphone input and device selection."""
    
    def __init__(self, 
                 sample_rate: int = 16000,
                 channels: int = 1,
                 chunk_size: int = 1024,
                 device_id: Optional[int] = None):
        """Initialize audio capture.
        
        Args:
            sample_rate: Audio sample rate in Hz
            channels: Number of audio channels (1 for mono)
            chunk_size: Size of audio chunks in samples
            device_id: Specific device ID to use, None for default
        """
        self.sample_rate = sample_rate
        self.channels = channels
        self.chunk_size = chunk_size
        self.device_id = device_id
        
        self._stream = None
        self._is_capturing = False
        self._audio_queue = queue.Queue(maxsize=100)  # Limit queue size
        self._callback_lock = threading.Lock()
        
        # Validate parameters
        if sample_rate <= 0:
            raise ValueError("Sample rate must be positive")
        if channels not in [1, 2]:
            raise ValueError("Channels must be 1 (mono) or 2 (stereo)")
        if chunk_size <= 0:
            raise ValueError("Chunk size must be positive")
    
    def get_available_devices(self) -> List[AudioDevice]:
        """Get list of available audio input devices.
        
        Returns:
            List of AudioDevice objects
        """
        devices = []
        device_list = sd.query_devices()
        default_input = sd.default.device[0] if sd.default.device else None
        
        for i, device_info in enumerate(device_list):
            if device_info['max_input_channels'] > 0:  # Input device
                devices.append(AudioDevice(
                    id=i,
                    name=device_info['name'],
                    channels=device_info['max_input_channels'],
                    sample_rate=device_info['default_samplerate'],
                    is_default=(i == default_input)
                ))
        
        return devices
    
    def start_capture(self, device_id: Optional[int] = None) -> bool:
        """Start audio capture.
        
        Args:
            device_id: Device ID to use, None for default or instance default
            
        Returns:
            True if capture started successfully, False otherwise
        """
        if self._is_capturing:
            return True
            
        try:
            # Use provided device_id, instance device_id, or system default
            target_device = device_id if device_id is not None else self.device_id
            
            # Validate device if specified
            if target_device is not None:
                devices = sd.query_devices()
                if target_device >= len(devices) or target_device < 0:
                    raise ValueError(f"Invalid device ID: {target_device}")
                
                device_info = devices[target_device]
                if device_info['max_input_channels'] == 0:
                    raise ValueError(f"Device {target_device} is not an input device")
            
            # Create audio stream
            self._stream = sd.InputStream(
                device=target_device,
                channels=self.channels,
                samplerate=self.sample_rate,
                blocksize=self.chunk_size,
                dtype=np.float32,
                callback=self._audio_callback
            )
            
            self._stream.start()
            self._is_capturing = True
            return True
            
        except Exception as e:
            print(f"Failed to start audio capture: {e}")
            return False
    
    def stop_capture(self) -> None:
        """Stop audio capture."""
        if not self._is_capturing:
            return
            
        self._is_capturing = False
        
        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None
        
        # Clear any remaining audio data
        while not self._audio_queue.empty():
            try:
                self._audio_queue.get_nowait()
            except queue.Empty:
                break
    
    def get_audio_chunk(self, timeout: float = 1.0) -> Optional[AudioChunk]:
        """Get next audio chunk from capture buffer.
        
        Args:
            timeout: Maximum time to wait for audio data in seconds
            
        Returns:
            AudioChunk if available, None if timeout or not capturing
        """
        if not self._is_capturing:
            return None
            
        try:
            audio_data, timestamp = self._audio_queue.get(timeout=timeout)
            
            # Calculate duration in milliseconds
            duration_ms = int((len(audio_data) / self.sample_rate) * 1000)
            
            # Calculate audio level (RMS)
            audio_level = float(np.sqrt(np.mean(audio_data ** 2))) if len(audio_data) > 0 else 0.0
            audio_level = min(audio_level, 1.0)  # Clamp to [0, 1]
            
            return AudioChunk(
                data=audio_data,
                sample_rate=self.sample_rate,
                timestamp=timestamp,
                duration_ms=duration_ms,
                is_speech=False,  # Will be determined by VAD
                audio_level=audio_level
            )
            
        except queue.Empty:
            return None
    
    def is_capturing(self) -> bool:
        """Check if audio capture is active.
        
        Returns:
            True if capturing, False otherwise
        """
        return self._is_capturing
    
    def get_audio_level(self) -> float:
        """Get current audio input level (0.0 to 1.0).
        
        Returns:
            Current audio level as RMS value
        """
        if not self._is_capturing:
            return 0.0
            
        try:
            # Peek at the most recent audio data without removing it
            with self._callback_lock:
                if hasattr(self, '_last_audio_data'):
                    rms = np.sqrt(np.mean(self._last_audio_data ** 2))
                    return min(float(rms), 1.0)  # Clamp to [0, 1]
        except:
            pass
            
        return 0.0
    
    def _audio_callback(self, indata: np.ndarray, frames: int, time_info, status) -> None:
        """Audio stream callback function.
        
        Args:
            indata: Input audio data
            frames: Number of frames
            time_info: Timing information
            status: Stream status
        """
        if status:
            print(f"Audio callback status: {status}")
        
        if not self._is_capturing:
            return
            
        # Convert to mono if stereo
        if indata.shape[1] > 1:
            audio_data = np.mean(indata, axis=1)
        else:
            audio_data = indata[:, 0]
        
        # Store for level calculation
        with self._callback_lock:
            self._last_audio_data = audio_data.copy()
        
        # Add to queue with timestamp
        timestamp = time.time()
        try:
            self._audio_queue.put_nowait((audio_data.copy(), timestamp))
        except queue.Full:
            # Remove oldest item and add new one
            try:
                self._audio_queue.get_nowait()
                self._audio_queue.put_nowait((audio_data.copy(), timestamp))
            except queue.Empty:
                pass
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop_capture()