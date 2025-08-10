"""Interfaces for audio processing components."""

from abc import ABC, abstractmethod
from typing import List, Optional, Iterator
from src.audio.data_models import AudioChunk


class IAudioProcessor(ABC):
    """Interface for audio processing components."""
    
    @abstractmethod
    def start_capture(self) -> bool:
        """
        Start audio capture.
        
        Returns:
            True if capture started successfully, False otherwise
        """
        pass
    
    @abstractmethod
    def stop_capture(self) -> None:
        """Stop audio capture."""
        pass
    
    @abstractmethod
    def is_capturing(self) -> bool:
        """
        Check if audio capture is active.
        
        Returns:
            True if capturing, False otherwise
        """
        pass
    
    @abstractmethod
    def get_audio_chunk(self) -> Optional[AudioChunk]:
        """
        Get the next available audio chunk.
        
        Returns:
            AudioChunk if available, None otherwise
        """
        pass
    
    @abstractmethod
    def get_audio_stream(self) -> Iterator[AudioChunk]:
        """
        Get continuous stream of audio chunks.
        
        Returns:
            Iterator yielding AudioChunk objects
        """
        pass
    
    @abstractmethod
    def configure_audio(self, sample_rate: int, channels: int, buffer_size: int) -> bool:
        """
        Configure audio capture parameters.
        
        Args:
            sample_rate: Audio sample rate in Hz
            channels: Number of audio channels
            buffer_size: Buffer size in samples
            
        Returns:
            True if configuration successful, False otherwise
        """
        pass
    
    @abstractmethod
    def get_available_devices(self) -> List[dict]:
        """
        Get list of available audio input devices.
        
        Returns:
            List of device information dictionaries
        """
        pass
    
    @abstractmethod
    def set_device(self, device_id: Optional[str]) -> bool:
        """
        Set the audio input device.
        
        Args:
            device_id: Device ID or None for default device
            
        Returns:
            True if device set successfully, False otherwise
        """
        pass
    
    @abstractmethod
    def get_audio_level(self) -> float:
        """
        Get current audio input level.
        
        Returns:
            Audio level between 0.0 and 1.0
        """
        pass
    
    @abstractmethod
    def enable_voice_activity_detection(self, enabled: bool) -> None:
        """
        Enable or disable voice activity detection.
        
        Args:
            enabled: True to enable VAD, False to disable
        """
        pass
    
    @abstractmethod
    def get_health_status(self) -> dict:
        """
        Get health status of the audio processor.
        
        Returns:
            Dictionary with health information
        """
        pass