"""Unit tests for Voice Activity Detection functionality."""

import pytest
import numpy as np
import time
from unittest.mock import Mock, patch
from src.audio.vad import VoiceActivityDetector
from src.audio.data_models import AudioChunk


class TestVoiceActivityDetector:
    """Test cases for VoiceActivityDetector class."""
    
    def test_init_default_parameters(self):
        """Test VAD initialization with default parameters."""
        vad = VoiceActivityDetector()
        
        assert vad.aggressiveness == 2
        assert vad.sample_rate == 16000
        assert vad.frame_duration_ms == 30
        assert vad.frame_size == 480  # 16000 * 30 / 1000
        assert vad.speech_threshold == 0.5
        assert vad.min_speech_frames == 3
        assert vad.min_silence_frames == 10
    
    def test_init_custom_parameters(self):
        """Test VAD initialization with custom parameters."""
        vad = VoiceActivityDetector(
            aggressiveness=3,
            sample_rate=8000,
            frame_duration_ms=20
        )
        
        assert vad.aggressiveness == 3
        assert vad.sample_rate == 8000
        assert vad.frame_duration_ms == 20
        assert vad.frame_size == 160  # 8000 * 20 / 1000
    
    def test_init_invalid_aggressiveness(self):
        """Test VAD initialization with invalid aggressiveness."""
        with pytest.raises(ValueError, match="Aggressiveness must be 0, 1, 2, or 3"):
            VoiceActivityDetector(aggressiveness=4)
        
        with pytest.raises(ValueError, match="Aggressiveness must be 0, 1, 2, or 3"):
            VoiceActivityDetector(aggressiveness=-1)
    
    def test_init_invalid_sample_rate(self):
        """Test VAD initialization with invalid sample rate."""
        with pytest.raises(ValueError, match="Sample rate must be 8000, 16000, 32000, or 48000"):
            VoiceActivityDetector(sample_rate=22050)
    
    def test_init_invalid_frame_duration(self):
        """Test VAD initialization with invalid frame duration."""
        with pytest.raises(ValueError, match="Frame duration must be 10, 20, or 30 ms"):
            VoiceActivityDetector(frame_duration_ms=25)
    
    @patch('src.audio.vad.webrtcvad.Vad')
    def test_is_speech_none_chunk(self, mock_vad_class):
        """Test speech detection with None chunk."""
        mock_vad = Mock()
        mock_vad_class.return_value = mock_vad
        
        vad = VoiceActivityDetector()
        result = vad.is_speech(None)
        
        assert result == False
    
    @patch('src.audio.vad.webrtcvad.Vad')
    def test_is_speech_empty_chunk(self, mock_vad_class):
        """Test speech detection with empty chunk."""
        mock_vad = Mock()
        mock_vad_class.return_value = mock_vad
        
        vad = VoiceActivityDetector()
        
        chunk = AudioChunk(
            data=np.array([]),
            sample_rate=16000,
            timestamp=time.time(),
            duration_ms=0,
            is_speech=False
        ,
            audio_level=0.5
        )
        
        result = vad.is_speech(chunk)
        assert result == False
    
    @patch('src.audio.vad.webrtcvad.Vad')
    def test_is_speech_with_speech(self, mock_vad_class):
        """Test speech detection with speech audio."""
        mock_vad = Mock()
        mock_vad.is_speech.return_value = True
        mock_vad_class.return_value = mock_vad
        
        vad = VoiceActivityDetector(sample_rate=16000, frame_duration_ms=30)
        
        # Create chunk with enough data for multiple frames
        audio_data = np.random.random(1440).astype(np.float32)  # 3 frames worth
        chunk = AudioChunk(
            data=audio_data,
            sample_rate=16000,
            timestamp=time.time(),
            duration_ms=90,
            is_speech=False
        ,
            audio_level=0.5
        )
        
        result = vad.is_speech(chunk)
        
        assert result == True
        assert mock_vad.is_speech.call_count == 3  # 3 frames
    
    @patch('src.audio.vad.webrtcvad.Vad')
    def test_is_speech_without_speech(self, mock_vad_class):
        """Test speech detection with non-speech audio."""
        mock_vad = Mock()
        mock_vad.is_speech.return_value = False
        mock_vad_class.return_value = mock_vad
        
        vad = VoiceActivityDetector(sample_rate=16000, frame_duration_ms=30)
        
        # Create chunk with enough data for multiple frames
        audio_data = np.random.random(1440).astype(np.float32)  # 3 frames worth
        chunk = AudioChunk(
            data=audio_data,
            sample_rate=16000,
            timestamp=time.time(),
            duration_ms=90,
            is_speech=False
        ,
            audio_level=0.5
        )
        
        result = vad.is_speech(chunk)
        
        assert result == False
    
    @patch('src.audio.vad.webrtcvad.Vad')
    def test_is_speech_partial_speech(self, mock_vad_class):
        """Test speech detection with partial speech frames."""
        mock_vad = Mock()
        # Return True for first frame, False for others
        mock_vad.is_speech.side_effect = [True, False, False]
        mock_vad_class.return_value = mock_vad
        
        vad = VoiceActivityDetector(sample_rate=16000, frame_duration_ms=30)
        vad.speech_threshold = 0.5  # Need 50% speech frames
        
        # Create chunk with 3 frames
        audio_data = np.random.random(1440).astype(np.float32)
        chunk = AudioChunk(
            data=audio_data,
            sample_rate=16000,
            timestamp=time.time(),
            duration_ms=90,
            is_speech=False
        ,
            audio_level=0.5
        )
        
        result = vad.is_speech(chunk)
        
        # 1/3 = 0.33 < 0.5 threshold, so should be False
        assert result == False
    
    @patch('src.audio.vad.webrtcvad.Vad')
    def test_is_speech_vad_exception(self, mock_vad_class):
        """Test speech detection when VAD raises exception."""
        mock_vad = Mock()
        mock_vad.is_speech.side_effect = Exception("VAD error")
        mock_vad_class.return_value = mock_vad
        
        vad = VoiceActivityDetector()
        
        audio_data = np.random.random(480).astype(np.float32)
        chunk = AudioChunk(
            data=audio_data,
            sample_rate=16000,
            timestamp=time.time(),
            duration_ms=30,
            is_speech=False
        ,
            audio_level=0.5
        )
        
        # Should handle exception gracefully
        result = vad.is_speech(chunk)
        assert result == False
    
    @patch('src.audio.vad.webrtcvad.Vad')
    def test_detect_speech_segments(self, mock_vad_class):
        """Test speech segment detection."""
        mock_vad = Mock()
        # Pattern: speech, speech, silence, speech
        mock_vad.is_speech.side_effect = [True, True, False, True]
        mock_vad_class.return_value = mock_vad
        
        vad = VoiceActivityDetector(sample_rate=16000, frame_duration_ms=30)
        
        # Create chunk with 4 frames
        audio_data = np.random.random(1920).astype(np.float32)  # 4 frames
        chunk = AudioChunk(
            data=audio_data,
            sample_rate=16000,
            timestamp=100.0,  # Start at 100 seconds
            duration_ms=120,
            is_speech=False,
            audio_level=0.5
        )
        
        segments = vad.detect_speech_segments(chunk)
        
        # Should detect 2 segments: [0-60ms] and [90-120ms]
        assert len(segments) == 2
        
        # First segment (frames 0-1)
        start1, end1 = segments[0]
        assert abs(start1 - 100000.0) < 1.0  # 100s in ms
        assert abs(end1 - 100060.0) < 1.0   # 100s + 60ms
        
        # Second segment (frame 3)
        start2, end2 = segments[1]
        assert abs(start2 - 100090.0) < 1.0  # 100s + 90ms
        assert abs(end2 - 100120.0) < 1.0   # 100s + 120ms
    
    @patch('src.audio.vad.webrtcvad.Vad')
    def test_detect_speech_segments_continuous(self, mock_vad_class):
        """Test speech segment detection with continuous speech."""
        mock_vad = Mock()
        mock_vad.is_speech.return_value = True
        mock_vad_class.return_value = mock_vad
        
        vad = VoiceActivityDetector(sample_rate=16000, frame_duration_ms=30)
        
        audio_data = np.random.random(960).astype(np.float32)  # 2 frames
        chunk = AudioChunk(
            data=audio_data,
            sample_rate=16000,
            timestamp=50.0,
            duration_ms=60,
            is_speech=False
        ,
            audio_level=0.5
        )
        
        segments = vad.detect_speech_segments(chunk)
        
        # Should detect 1 continuous segment
        assert len(segments) == 1
        start, end = segments[0]
        assert abs(start - 50000.0) < 1.0  # 50s in ms
        assert abs(end - 50060.0) < 1.0   # 50s + 60ms
    
    @patch('src.audio.vad.webrtcvad.Vad')
    def test_update_speech_state_start_speech(self, mock_vad_class):
        """Test speech state update when speech starts."""
        mock_vad = Mock()
        mock_vad.is_speech.return_value = True
        mock_vad_class.return_value = mock_vad
        
        vad = VoiceActivityDetector()
        vad.min_speech_frames = 2
        
        audio_data = np.random.random(480).astype(np.float32)
        chunk = AudioChunk(
            data=audio_data,
            sample_rate=16000,
            timestamp=time.time(),
            duration_ms=30,
            is_speech=False
        ,
            audio_level=0.5
        )
        
        # First frame - not enough for speech state
        result1 = vad.update_speech_state(chunk)
        assert result1 == False
        assert vad.get_speech_state() == False
        
        # Second frame - should trigger speech state
        result2 = vad.update_speech_state(chunk)
        assert result2 == True
        assert vad.get_speech_state() == True
    
    @patch('src.audio.vad.webrtcvad.Vad')
    def test_update_speech_state_end_speech(self, mock_vad_class):
        """Test speech state update when speech ends."""
        mock_vad = Mock()
        mock_vad_class.return_value = mock_vad
        
        vad = VoiceActivityDetector()
        vad.min_silence_frames = 2
        vad._is_speech_active = True  # Start in speech state
        
        audio_data = np.random.random(480).astype(np.float32)
        chunk = AudioChunk(
            data=audio_data,
            sample_rate=16000,
            timestamp=time.time(),
            duration_ms=30,
            is_speech=False
        ,
            audio_level=0.5
        )
        
        # Mock silence
        mock_vad.is_speech.return_value = False
        
        # First silence frame - not enough to end speech
        result1 = vad.update_speech_state(chunk)
        assert result1 == True
        assert vad.get_speech_state() == True
        
        # Second silence frame - should end speech state
        result2 = vad.update_speech_state(chunk)
        assert result2 == False
        assert vad.get_speech_state() == False
    
    def test_reset_state(self):
        """Test resetting speech detection state."""
        vad = VoiceActivityDetector()
        
        # Set some state
        vad._speech_frame_count = 5
        vad._silence_frame_count = 3
        vad._is_speech_active = True
        
        vad.reset_state()
        
        assert vad._speech_frame_count == 0
        assert vad._silence_frame_count == 0
        assert vad._is_speech_active == False
        assert vad.get_speech_state() == False
    
    def test_set_aggressiveness(self):
        """Test setting VAD aggressiveness."""
        with patch('src.audio.vad.webrtcvad.Vad') as mock_vad_class:
            mock_vad = Mock()
            mock_vad_class.return_value = mock_vad
            
            vad = VoiceActivityDetector(aggressiveness=1)
            
            vad.set_aggressiveness(3)
            
            assert vad.aggressiveness == 3
            mock_vad.set_mode.assert_called_with(3)
    
    def test_set_aggressiveness_invalid(self):
        """Test setting invalid VAD aggressiveness."""
        vad = VoiceActivityDetector()
        
        with pytest.raises(ValueError, match="Aggressiveness must be 0, 1, 2, or 3"):
            vad.set_aggressiveness(5)
    
    def test_get_config(self):
        """Test getting VAD configuration."""
        vad = VoiceActivityDetector(
            aggressiveness=1,
            sample_rate=8000,
            frame_duration_ms=20
        )
        
        config = vad.get_config()
        
        assert config['aggressiveness'] == 1
        assert config['sample_rate'] == 8000
        assert config['frame_duration_ms'] == 20
        assert config['frame_size'] == 160
        assert config['speech_threshold'] == 0.5
        assert config['min_speech_frames'] == 3
        assert config['min_silence_frames'] == 10
    
    def test_prepare_audio_for_vad_none(self):
        """Test audio preparation with None input."""
        vad = VoiceActivityDetector()
        
        result = vad._prepare_audio_for_vad(None)
        assert result is None
    
    def test_prepare_audio_for_vad_empty(self):
        """Test audio preparation with empty input."""
        vad = VoiceActivityDetector()
        
        result = vad._prepare_audio_for_vad(np.array([]))
        assert result is None
    
    def test_prepare_audio_for_vad_normalization(self):
        """Test audio preparation with normalization."""
        vad = VoiceActivityDetector()
        
        # Audio data exceeding [-1, 1] range
        audio_data = np.array([2.0, -3.0, 1.5, -0.5], dtype=np.float32)
        
        result = vad._prepare_audio_for_vad(audio_data)
        
        assert result is not None
        assert np.max(np.abs(result)) <= 1.0
        # Should be normalized by max absolute value (3.0)
        expected = audio_data / 3.0
        np.testing.assert_array_almost_equal(result, expected)
    
    def test_prepare_audio_for_vad_dtype_conversion(self):
        """Test audio preparation with dtype conversion."""
        vad = VoiceActivityDetector()
        
        # Audio data as int16
        audio_data = np.array([100, -200, 300], dtype=np.int16)
        
        result = vad._prepare_audio_for_vad(audio_data)
        
        assert result is not None
        assert result.dtype == np.float32
    
    def test_float_to_int16_bytes(self):
        """Test conversion from float32 to int16 bytes."""
        vad = VoiceActivityDetector()
        
        # Test data in [-1, 1] range
        audio_data = np.array([0.5, -0.5, 1.0, -1.0], dtype=np.float32)
        
        result = vad._float_to_int16_bytes(audio_data)
        
        assert isinstance(result, bytes)
        assert len(result) == 8  # 4 samples * 2 bytes per sample
        
        # Convert back to verify
        int16_data = np.frombuffer(result, dtype=np.int16)
        expected = np.array([16383, -16383, 32767, -32767], dtype=np.int16)
        np.testing.assert_array_equal(int16_data, expected)