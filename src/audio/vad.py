"""Voice Activity Detection using WebRTC VAD."""

import webrtcvad
import numpy as np
from typing import Optional, List
from .data_models import AudioChunk


class VoiceActivityDetector:
    """Voice Activity Detection using WebRTC VAD."""
    
    def __init__(self, 
                 aggressiveness: int = 2,
                 sample_rate: int = 16000,
                 frame_duration_ms: int = 30):
        """Initialize VAD.
        
        Args:
            aggressiveness: VAD aggressiveness level (0-3, higher = more aggressive)
            sample_rate: Audio sample rate (must be 8000, 16000, 32000, or 48000)
            frame_duration_ms: Frame duration in ms (must be 10, 20, or 30)
        """
        # Validate parameters
        if aggressiveness not in [0, 1, 2, 3]:
            raise ValueError("Aggressiveness must be 0, 1, 2, or 3")
        if sample_rate not in [8000, 16000, 32000, 48000]:
            raise ValueError("Sample rate must be 8000, 16000, 32000, or 48000")
        if frame_duration_ms not in [10, 20, 30]:
            raise ValueError("Frame duration must be 10, 20, or 30 ms")
        
        self.aggressiveness = aggressiveness
        self.sample_rate = sample_rate
        self.frame_duration_ms = frame_duration_ms
        
        # Calculate frame size in samples
        self.frame_size = int(sample_rate * frame_duration_ms / 1000)
        
        # Initialize WebRTC VAD
        self.vad = webrtcvad.Vad(aggressiveness)
        
        # Speech detection parameters
        self.speech_threshold = 0.5  # Ratio of speech frames to consider speech
        self.min_speech_frames = 3   # Minimum consecutive speech frames
        self.min_silence_frames = 10 # Minimum silence frames to end speech
        
        # State tracking
        self._speech_frame_count = 0
        self._silence_frame_count = 0
        self._is_speech_active = False
    
    def is_speech(self, audio_chunk: AudioChunk) -> bool:
        """Detect if audio chunk contains speech.
        
        Args:
            audio_chunk: AudioChunk to analyze
            
        Returns:
            True if speech detected, False otherwise
        """
        if audio_chunk is None or len(audio_chunk.data) == 0:
            return False
        
        # Convert audio to required format for WebRTC VAD
        audio_data = self._prepare_audio_for_vad(audio_chunk.data)
        
        if audio_data is None:
            return False
        
        # Analyze frames
        speech_frames = 0
        total_frames = 0
        
        # Process audio in frames
        for i in range(0, len(audio_data) - self.frame_size + 1, self.frame_size):
            frame = audio_data[i:i + self.frame_size]
            
            if len(frame) == self.frame_size:
                # Convert to bytes for WebRTC VAD
                frame_bytes = self._float_to_int16_bytes(frame)
                
                try:
                    if self.vad.is_speech(frame_bytes, self.sample_rate):
                        speech_frames += 1
                    total_frames += 1
                except Exception as e:
                    # Handle VAD errors gracefully
                    continue
        
        if total_frames == 0:
            return False
        
        # Calculate speech ratio
        speech_ratio = speech_frames / total_frames
        return speech_ratio >= self.speech_threshold
    
    def detect_speech_segments(self, audio_chunk: AudioChunk) -> List[tuple]:
        """Detect speech segments in audio chunk.
        
        Args:
            audio_chunk: AudioChunk to analyze
            
        Returns:
            List of (start_time, end_time) tuples for speech segments
        """
        if audio_chunk is None or len(audio_chunk.data) == 0:
            return []
        
        audio_data = self._prepare_audio_for_vad(audio_chunk.data)
        if audio_data is None:
            return []
        
        segments = []
        current_segment_start = None
        
        # Process audio in frames
        frame_time_ms = self.frame_duration_ms
        
        for i in range(0, len(audio_data) - self.frame_size + 1, self.frame_size):
            frame = audio_data[i:i + self.frame_size]
            frame_start_time = (i / self.sample_rate) * 1000  # Convert to ms
            
            if len(frame) == self.frame_size:
                frame_bytes = self._float_to_int16_bytes(frame)
                
                try:
                    is_speech_frame = self.vad.is_speech(frame_bytes, self.sample_rate)
                    
                    if is_speech_frame:
                        if current_segment_start is None:
                            current_segment_start = frame_start_time
                    else:
                        if current_segment_start is not None:
                            # End current segment
                            segments.append((
                                current_segment_start + audio_chunk.timestamp * 1000,
                                frame_start_time + audio_chunk.timestamp * 1000
                            ))
                            current_segment_start = None
                            
                except Exception:
                    continue
        
        # Handle case where speech continues to end of chunk
        if current_segment_start is not None:
            end_time = (len(audio_data) / self.sample_rate) * 1000
            segments.append((
                current_segment_start + audio_chunk.timestamp * 1000,
                end_time + audio_chunk.timestamp * 1000
            ))
        
        return segments
    
    def update_speech_state(self, audio_chunk: AudioChunk) -> bool:
        """Update speech state with temporal smoothing.
        
        Args:
            audio_chunk: AudioChunk to analyze
            
        Returns:
            True if currently in speech state, False otherwise
        """
        is_current_speech = self.is_speech(audio_chunk)
        
        if is_current_speech:
            self._speech_frame_count += 1
            self._silence_frame_count = 0
            
            # Start speech if we have enough consecutive speech frames
            if (self._speech_frame_count >= self.min_speech_frames and 
                not self._is_speech_active):
                self._is_speech_active = True
        else:
            self._silence_frame_count += 1
            self._speech_frame_count = 0
            
            # End speech if we have enough consecutive silence frames
            if (self._silence_frame_count >= self.min_silence_frames and 
                self._is_speech_active):
                self._is_speech_active = False
        
        return self._is_speech_active
    
    def reset_state(self) -> None:
        """Reset speech detection state."""
        self._speech_frame_count = 0
        self._silence_frame_count = 0
        self._is_speech_active = False
    
    def get_speech_state(self) -> bool:
        """Get current speech state.
        
        Returns:
            True if currently in speech state, False otherwise
        """
        return self._is_speech_active
    
    def _prepare_audio_for_vad(self, audio_data: np.ndarray) -> Optional[np.ndarray]:
        """Prepare audio data for WebRTC VAD.
        
        Args:
            audio_data: Raw audio data as float32 array
            
        Returns:
            Prepared audio data or None if invalid
        """
        if audio_data is None or len(audio_data) == 0:
            return None
        
        # Ensure audio is in correct format
        if audio_data.dtype != np.float32:
            audio_data = audio_data.astype(np.float32)
        
        # Normalize to [-1, 1] range
        if np.max(np.abs(audio_data)) > 1.0:
            audio_data = audio_data / np.max(np.abs(audio_data))
        
        return audio_data
    
    def _float_to_int16_bytes(self, audio_data: np.ndarray) -> bytes:
        """Convert float32 audio to int16 bytes for WebRTC VAD.
        
        Args:
            audio_data: Float32 audio data
            
        Returns:
            Audio data as int16 bytes
        """
        # Convert to int16 range
        int16_data = (audio_data * 32767).astype(np.int16)
        return int16_data.tobytes()
    
    def set_aggressiveness(self, aggressiveness: int) -> None:
        """Set VAD aggressiveness level.
        
        Args:
            aggressiveness: VAD aggressiveness level (0-3)
        """
        if aggressiveness not in [0, 1, 2, 3]:
            raise ValueError("Aggressiveness must be 0, 1, 2, or 3")
        
        self.aggressiveness = aggressiveness
        self.vad.set_mode(aggressiveness)
    
    def get_config(self) -> dict:
        """Get VAD configuration.
        
        Returns:
            Dictionary with VAD configuration
        """
        return {
            'aggressiveness': self.aggressiveness,
            'sample_rate': self.sample_rate,
            'frame_duration_ms': self.frame_duration_ms,
            'frame_size': self.frame_size,
            'speech_threshold': self.speech_threshold,
            'min_speech_frames': self.min_speech_frames,
            'min_silence_frames': self.min_silence_frames
        }