"""Integration tests for audio processing components."""

import pytest
import numpy as np
import time
from unittest.mock import Mock, patch
from src.audio.capture import AudioCapture
from src.audio.buffer import AudioBuffer
from src.audio.vad import VoiceActivityDetector
from src.audio.data_models import AudioChunk


class TestAudioIntegration:
    """Integration tests for audio processing components."""
    
    def test_capture_buffer_integration(self):
        """Test integration between AudioCapture and AudioBuffer."""
        buffer = AudioBuffer(max_duration_seconds=2.0, sample_rate=16000)
        
        # Create mock audio data
        test_audio = np.random.random(1024).astype(np.float32)
        chunk = AudioChunk(
            data=test_audio,
            sample_rate=16000,
            timestamp=time.time(),
            duration_ms=64,  # 1024 samples at 16kHz = 64ms
            is_speech=False,
            audio_level=0.5
        )
        
        # Add chunk to buffer
        buffer.add_chunk(chunk)
        
        # Verify buffer contains data
        assert buffer.get_buffer_size() == 1024
        assert buffer.get_buffer_duration() == 0.064
        
        # Get chunk back from buffer
        retrieved_chunk = buffer.get_chunk(0.064)
        assert retrieved_chunk is not None
        assert len(retrieved_chunk.data) == 1024
        assert retrieved_chunk.sample_rate == 16000
        assert retrieved_chunk.audio_level > 0.0
    
    def test_buffer_vad_integration(self):
        """Test integration between AudioBuffer and VoiceActivityDetector."""
        buffer = AudioBuffer(sample_rate=16000)
        vad = VoiceActivityDetector(sample_rate=16000, frame_duration_ms=30)
        
        # Create test audio chunk (enough for VAD processing)
        audio_data = np.random.random(1920).astype(np.float32)  # 4 frames worth
        chunk = AudioChunk(
            data=audio_data,
            sample_rate=16000,
            timestamp=time.time(),
            duration_ms=120,
            is_speech=False,
            audio_level=0.3
        )
        
        # Add to buffer
        buffer.add_chunk(chunk)
        
        # Get chunk from buffer for VAD processing
        vad_chunk = buffer.get_chunk(0.12)  # 120ms
        assert vad_chunk is not None
        
        # Process with VAD (mock the WebRTC VAD)
        with patch('src.audio.vad.webrtcvad.Vad') as mock_vad_class:
            mock_vad = Mock()
            mock_vad.is_speech.return_value = True
            mock_vad_class.return_value = mock_vad
            
            # Test speech detection
            is_speech = vad.is_speech(vad_chunk)
            assert isinstance(is_speech, bool)
            
            # Test speech segments detection
            segments = vad.detect_speech_segments(vad_chunk)
            assert isinstance(segments, list)
    
    def test_full_audio_pipeline_simulation(self):
        """Test simulation of full audio processing pipeline."""
        # Initialize components
        buffer = AudioBuffer(max_duration_seconds=5.0, sample_rate=16000)
        vad = VoiceActivityDetector(sample_rate=16000)
        
        # Simulate continuous audio capture
        total_samples_processed = 0
        speech_chunks_detected = 0
        
        with patch('src.audio.vad.webrtcvad.Vad') as mock_vad_class:
            mock_vad = Mock()
            # Simulate alternating speech/silence pattern
            mock_vad.is_speech.side_effect = lambda *args: (total_samples_processed // 480) % 2 == 0
            mock_vad_class.return_value = mock_vad
            
            # Simulate 10 audio chunks
            for i in range(10):
                # Create audio chunk (30ms worth)
                chunk_samples = 480  # 30ms at 16kHz
                audio_data = np.random.random(chunk_samples).astype(np.float32)
                
                chunk = AudioChunk(
                    data=audio_data,
                    sample_rate=16000,
                    timestamp=time.time() + i * 0.03,
                    duration_ms=30,
                    is_speech=False,
                    audio_level=float(np.sqrt(np.mean(audio_data ** 2)))
                )
                
                # Add to buffer
                buffer.add_chunk(chunk)
                total_samples_processed += chunk_samples
                
                # Process with VAD if we have enough data
                if buffer.get_buffer_duration() >= 0.03:
                    vad_chunk = buffer.get_latest_chunk(0.03)
                    if vad_chunk and vad.is_speech(vad_chunk):
                        speech_chunks_detected += 1
        
        # Verify pipeline processed data
        assert buffer.get_buffer_size() == 4800  # 10 chunks * 480 samples
        assert buffer.get_buffer_duration() == 0.3  # 300ms
        assert speech_chunks_detected > 0  # Should detect some speech
        
        # Test buffer cleanup
        buffer.clear()
        assert buffer.get_buffer_size() == 0
        assert buffer.get_buffer_duration() == 0.0
    
    def test_audio_level_calculation_consistency(self):
        """Test that audio level calculation is consistent across components."""
        # Create test audio with known RMS
        audio_data = np.array([0.5, -0.5, 0.8, -0.3], dtype=np.float32)
        expected_rms = np.sqrt(np.mean(audio_data ** 2))
        
        # Test AudioCapture audio level calculation
        capture = AudioCapture()
        capture._is_capturing = True
        capture._last_audio_data = audio_data
        capture_level = capture.get_audio_level()
        
        # Test AudioBuffer audio level calculation
        buffer = AudioBuffer(sample_rate=1000)
        chunk = AudioChunk(
            data=audio_data,
            sample_rate=1000,
            timestamp=time.time(),
            duration_ms=4,
            is_speech=False,
            audio_level=expected_rms
        )
        buffer.add_chunk(chunk)
        
        retrieved_chunk = buffer.get_chunk(0.004)
        assert retrieved_chunk is not None
        
        # Both should calculate similar audio levels
        assert abs(capture_level - expected_rms) < 0.001
        assert abs(retrieved_chunk.audio_level - expected_rms) < 0.001
    
    def test_error_handling_integration(self):
        """Test error handling across integrated components."""
        buffer = AudioBuffer(sample_rate=16000)
        vad = VoiceActivityDetector(sample_rate=16000)
        
        # Test with None chunk
        buffer.add_chunk(None)
        assert buffer.get_buffer_size() == 0
        
        result = vad.is_speech(None)
        assert result == False
        
        # Test with empty chunk
        empty_chunk = AudioChunk(
            data=np.array([]),
            sample_rate=16000,
            timestamp=time.time(),
            duration_ms=0,
            is_speech=False,
            audio_level=0.0
        )
        
        buffer.add_chunk(empty_chunk)
        assert buffer.get_buffer_size() == 0
        
        result = vad.is_speech(empty_chunk)
        assert result == False
        
        # Test buffer overflow handling
        small_buffer = AudioBuffer(max_duration_seconds=0.01, sample_rate=1000)  # 10 samples max
        
        large_audio = np.random.random(50).astype(np.float32)
        large_chunk = AudioChunk(
            data=large_audio,
            sample_rate=1000,
            timestamp=time.time(),
            duration_ms=50,
            is_speech=False,
            audio_level=0.5
        )
        
        small_buffer.add_chunk(large_chunk)
        assert small_buffer.get_buffer_size() <= 10  # Should be limited
        assert small_buffer.is_full()
    
    @patch('src.audio.capture.sd.InputStream')
    @patch('src.audio.capture.sd.query_devices')
    def test_capture_integration_with_mocked_hardware(self, mock_query_devices, mock_input_stream):
        """Test AudioCapture integration with mocked audio hardware."""
        # Mock device list
        mock_query_devices.return_value = [
            {'name': 'Test Mic', 'max_input_channels': 1, 'default_samplerate': 16000.0}
        ]
        
        # Mock audio stream
        mock_stream = Mock()
        mock_input_stream.return_value = mock_stream
        
        # Test capture initialization and integration
        capture = AudioCapture(sample_rate=16000, channels=1)
        buffer = AudioBuffer(sample_rate=16000)
        
        # Start capture
        assert capture.start_capture(device_id=0) == True
        assert capture.is_capturing() == True
        
        # Simulate audio callback
        test_audio = np.random.random((480, 1)).astype(np.float32)
        capture._audio_callback(test_audio, 480, None, None)
        
        # Get audio chunk and add to buffer
        chunk = capture.get_audio_chunk(timeout=0.1)
        if chunk:
            buffer.add_chunk(chunk)
            assert buffer.get_buffer_size() > 0
        
        # Stop capture
        capture.stop_capture()
        assert capture.is_capturing() == False
        mock_stream.stop.assert_called_once()
        mock_stream.close.assert_called_once()