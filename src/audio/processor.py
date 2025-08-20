"""Main audio processor integrating capture, buffering, and VAD."""

import threading
import time
import numpy as np
from typing import Optional, Callable, List
from .capture import AudioCapture
from .buffer import AudioBuffer
from .vad import VoiceActivityDetector
from .data_models import AudioChunk


class AudioProcessor:
    """Main audio processing system integrating capture, buffering, and VAD."""
    
    def __init__(self,
                 sample_rate: int = 16000,
                 channels: int = 1,
                 chunk_size: int = 1024,
                 buffer_duration: float = 10.0,
                 vad_aggressiveness: int = 2,
                 device_id: Optional[int] = None):
        """Initialize audio processor.
        
        Args:
            sample_rate: Audio sample rate in Hz
            channels: Number of audio channels
            chunk_size: Audio chunk size in samples
            buffer_duration: Buffer duration in seconds
            vad_aggressiveness: VAD aggressiveness level (0-3)
            device_id: Audio device ID, None for default
        """
        self.sample_rate = sample_rate
        self.channels = channels
        self.chunk_size = chunk_size
        self.buffer_duration = buffer_duration
        self.vad_aggressiveness = vad_aggressiveness
        self.device_id = device_id
        
        # Initialize components
        self.capture = AudioCapture(
            sample_rate=sample_rate,
            channels=channels,
            chunk_size=chunk_size,
            device_id=device_id
        )
        
        self.buffer = AudioBuffer(
            max_duration_seconds=buffer_duration,
            sample_rate=sample_rate
        )
        
        self.vad = VoiceActivityDetector(
            aggressiveness=vad_aggressiveness,
            sample_rate=sample_rate
        )
        
        # Processing state
        self._is_processing = False
        self._processing_thread = None
        self._stop_event = threading.Event()
        
        # Callbacks
        self._speech_callback: Optional[Callable[[AudioChunk], None]] = None
        self._audio_callback: Optional[Callable[[AudioChunk], None]] = None
        
        # Statistics
        self._total_chunks_processed = 0
        self._speech_chunks_detected = 0
        self._last_speech_time = 0.0
    
    def start_processing(self, device_id: Optional[int] = None) -> bool:
        """Start audio processing.
        
        Args:
            device_id: Audio device ID to use
            
        Returns:
            True if processing started successfully
        """
        if self._is_processing:
            return True
        
        # Start audio capture
        if not self.capture.start_capture(device_id):
            return False
        
        # Start processing thread
        self._stop_event.clear()
        self._processing_thread = threading.Thread(
            target=self._processing_loop,
            daemon=True
        )
        self._processing_thread.start()
        
        self._is_processing = True
        return True
    
    def stop_processing(self) -> None:
        """Stop audio processing."""
        if not self._is_processing:
            return
        
        # Signal stop and wait for thread
        self._stop_event.set()
        if self._processing_thread and self._processing_thread.is_alive():
            self._processing_thread.join(timeout=2.0)
        
        # Stop capture
        self.capture.stop_capture()
        
        # Clear buffer
        self.buffer.clear()
        
        # Reset VAD state
        self.vad.reset_state()
        
        self._is_processing = False
        self._processing_thread = None
    
    def set_speech_callback(self, callback: Callable[[AudioChunk], None]) -> None:
        """Set callback for speech detection events.
        
        Args:
            callback: Function to call when speech is detected
        """
        self._speech_callback = callback
    
    def set_audio_callback(self, callback: Callable[[AudioChunk], None]) -> None:
        """Set callback for all audio chunks.
        
        Args:
            callback: Function to call for each audio chunk
        """
        self._audio_callback = callback
    
    def get_audio_level(self) -> float:
        """Get current audio input level.
        
        Returns:
            Audio level (0.0 to 1.0)
        """
        return self.capture.get_audio_level()
    
    def is_speech_detected(self) -> bool:
        """Check if speech is currently being detected.
        
        Returns:
            True if speech is active
        """
        return self.vad.get_speech_state()
    
    def get_recent_audio(self, duration_seconds: float) -> Optional[AudioChunk]:
        """Get recent audio from buffer.
        
        Args:
            duration_seconds: Duration of audio to retrieve
            
        Returns:
            AudioChunk if available
        """
        return self.buffer.get_latest_chunk(duration_seconds)
    
    def get_current_audio_data(self) -> Optional[np.ndarray]:
        """Get current audio data for real-time visualization.
        
        Returns:
            Current audio data array or None if not available
        """
        try:
            # Get the most recent audio chunk
            recent_chunk = self.buffer.get_latest_chunk(0.1)  # Last 100ms
            if recent_chunk and recent_chunk.data is not None:
                return recent_chunk.data
            return None
        except Exception:
            return None
    
    def get_overlapping_chunks(self, chunk_duration: float) -> List[AudioChunk]:
        """Get overlapping audio chunks from buffer.
        
        Args:
            chunk_duration: Duration of each chunk
            
        Returns:
            List of overlapping AudioChunk objects
        """
        return self.buffer.get_overlapping_chunks(chunk_duration)
    
    def get_available_devices(self) -> List:
        """Get available audio input devices.
        
        Returns:
            List of available audio devices
        """
        return self.capture.get_available_devices()
    
    def get_statistics(self) -> dict:
        """Get processing statistics.
        
        Returns:
            Dictionary with processing statistics
        """
        return {
            'total_chunks_processed': self._total_chunks_processed,
            'speech_chunks_detected': self._speech_chunks_detected,
            'speech_detection_ratio': (
                self._speech_chunks_detected / max(1, self._total_chunks_processed)
            ),
            'last_speech_time': self._last_speech_time,
            'is_processing': self._is_processing,
            'is_speech_active': self.is_speech_detected(),
            'current_audio_level': self.get_audio_level(),
            'buffer_info': self.buffer.get_buffer_info(),
            'vad_config': self.vad.get_config()
        }
    
    def reset_statistics(self) -> None:
        """Reset processing statistics."""
        self._total_chunks_processed = 0
        self._speech_chunks_detected = 0
        self._last_speech_time = 0.0
    
    def _processing_loop(self) -> None:
        """Main processing loop running in separate thread."""
        while not self._stop_event.is_set():
            try:
                # Get audio chunk from capture
                chunk = self.capture.get_audio_chunk(timeout=0.1)
                
                if chunk is None:
                    continue
                
                # Update statistics
                self._total_chunks_processed += 1
                
                # Add to buffer
                self.buffer.add_chunk(chunk)
                
                # Perform VAD
                is_speech = self.vad.update_speech_state(chunk)
                
                # Update chunk with speech detection result
                chunk.is_speech = is_speech
                
                if is_speech:
                    self._speech_chunks_detected += 1
                    self._last_speech_time = time.time()
                    
                    # Call speech callback if set
                    if self._speech_callback:
                        try:
                            self._speech_callback(chunk)
                        except Exception as e:
                            print(f"Error in speech callback: {e}")
                
                # Call audio callback if set
                if self._audio_callback:
                    try:
                        self._audio_callback(chunk)
                    except Exception as e:
                        print(f"Error in audio callback: {e}")
                
            except Exception as e:
                print(f"Error in audio processing loop: {e}")
                time.sleep(0.01)  # Brief pause on error
    
    def is_processing(self) -> bool:
        """Check if audio processing is active.
        
        Returns:
            True if processing is active
        """
        return self._is_processing
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop_processing()
    
    async def initialize(self) -> bool:
        """Initialize the audio processor."""
        try:
            # Audio processor doesn't need async initialization
            # Just validate that components are ready
            return True
        except Exception as e:
            print(f"Failed to initialize audio processor: {e}")
            return False
    
    async def health_check(self) -> bool:
        """Perform health check on audio processor."""
        try:
            # Check if components are available
            if not self.capture or not self.buffer or not self.vad:
                return False
            
            # Check if processing is working
            if self._is_processing:
                # Check if processing thread is alive
                if not self._processing_thread or not self._processing_thread.is_alive():
                    return False
            
            return True
        except Exception:
            return False