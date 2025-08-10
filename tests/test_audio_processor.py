"""Unit tests for audio processor functionality."""

import pytest
import numpy as np
import time
import threading
from unittest.mock import Mock, patch, MagicMock
from src.audio.processor import AudioProcessor
from src.audio.data_models import AudioChunk


class TestAudioProcessor:
    """Test cases for AudioProcessor class."""
    
    def test_init_default_parameters(self):
        """Test AudioProcessor initialization with default parameters."""
        processor = AudioProcessor()
        
        assert processor.sample_rate == 16000
        assert processor.channels == 1
        assert processor.chunk_size == 1024
        assert processor.buffer_duration == 10.0
        assert processor.vad_aggressiveness == 2
        assert processor.device_id is None
        assert not processor.is_processing()
    
    def test_init_custom_parameters(self):
        """Test AudioProcessor initialization with custom parameters."""
        processor = AudioProcessor(
            sample_rate=48000,  # Valid WebRTC VAD sample rate
            channels=2,
            chunk_size=2048,
            buffer_duration=5.0,
            vad_aggressiveness=3,
            device_id=1
        )
        
        assert processor.sample_rate == 48000
        assert processor.channels == 2
        assert processor.chunk_size == 2048
        assert processor.buffer_duration == 5.0
        assert processor.vad_aggressiveness == 3
        assert processor.device_id == 1
    
    @patch('src.audio.processor.AudioCapture')
    @patch('src.audio.processor.AudioBuffer')
    @patch('src.audio.processor.VoiceActivityDetector')
    def test_component_initialization(self, mock_vad, mock_buffer, mock_capture):
        """Test that components are initialized correctly."""
        processor = AudioProcessor(
            sample_rate=22050,
            channels=1,
            chunk_size=512,
            buffer_duration=8.0,
            vad_aggressiveness=1,
            device_id=2
        )
        
        # Check AudioCapture initialization
        mock_capture.assert_called_once_with(
            sample_rate=22050,
            channels=1,
            chunk_size=512,
            device_id=2
        )
        
        # Check AudioBuffer initialization
        mock_buffer.assert_called_once_with(
            max_duration_seconds=8.0,
            sample_rate=22050
        )
        
        # Check VoiceActivityDetector initialization
        mock_vad.assert_called_once_with(
            aggressiveness=1,
            sample_rate=22050
        )
    
    @patch('src.audio.processor.AudioCapture')
    def test_start_processing_success(self, mock_capture_class):
        """Test successful processing start."""
        mock_capture = Mock()
        mock_capture.start_capture.return_value = True
        mock_capture_class.return_value = mock_capture
        
        processor = AudioProcessor()
        result = processor.start_processing(device_id=1)
        
        assert result == True
        assert processor.is_processing() == True
        mock_capture.start_capture.assert_called_once_with(1)
        assert processor._processing_thread is not None
        assert processor._processing_thread.is_alive()
        
        # Clean up
        processor.stop_processing()
    
    @patch('src.audio.processor.AudioCapture')
    def test_start_processing_failure(self, mock_capture_class):
        """Test processing start failure."""
        mock_capture = Mock()
        mock_capture.start_capture.return_value = False
        mock_capture_class.return_value = mock_capture
        
        processor = AudioProcessor()
        result = processor.start_processing()
        
        assert result == False
        assert processor.is_processing() == False
        assert processor._processing_thread is None
    
    @patch('src.audio.processor.AudioCapture')
    def test_start_processing_already_processing(self, mock_capture_class):
        """Test starting processing when already processing."""
        mock_capture = Mock()
        mock_capture.start_capture.return_value = True
        mock_capture_class.return_value = mock_capture
        
        processor = AudioProcessor()
        processor._is_processing = True
        
        result = processor.start_processing()
        
        assert result == True
        # Should not call start_capture again
        mock_capture.start_capture.assert_not_called()
    
    @patch('src.audio.processor.AudioCapture')
    @patch('src.audio.processor.AudioBuffer')
    @patch('src.audio.processor.VoiceActivityDetector')
    def test_stop_processing(self, mock_vad_class, mock_buffer_class, mock_capture_class):
        """Test stopping processing."""
        mock_capture = Mock()
        mock_buffer = Mock()
        mock_vad = Mock()
        
        mock_capture_class.return_value = mock_capture
        mock_buffer_class.return_value = mock_buffer
        mock_vad_class.return_value = mock_vad
        
        processor = AudioProcessor()
        
        # Start processing first
        mock_capture.start_capture.return_value = True
        processor.start_processing()
        
        # Stop processing
        processor.stop_processing()
        
        assert processor.is_processing() == False
        mock_capture.stop_capture.assert_called_once()
        mock_buffer.clear.assert_called_once()
        mock_vad.reset_state.assert_called_once()
    
    def test_stop_processing_not_processing(self):
        """Test stopping processing when not processing."""
        processor = AudioProcessor()
        
        # Should not raise exception
        processor.stop_processing()
        assert processor.is_processing() == False
    
    def test_set_speech_callback(self):
        """Test setting speech callback."""
        processor = AudioProcessor()
        
        def speech_callback(chunk):
            pass
        
        processor.set_speech_callback(speech_callback)
        assert processor._speech_callback == speech_callback
    
    def test_set_audio_callback(self):
        """Test setting audio callback."""
        processor = AudioProcessor()
        
        def audio_callback(chunk):
            pass
        
        processor.set_audio_callback(audio_callback)
        assert processor._audio_callback == audio_callback
    
    @patch('src.audio.processor.AudioCapture')
    def test_get_audio_level(self, mock_capture_class):
        """Test getting audio level."""
        mock_capture = Mock()
        mock_capture.get_audio_level.return_value = 0.75
        mock_capture_class.return_value = mock_capture
        
        processor = AudioProcessor()
        level = processor.get_audio_level()
        
        assert level == 0.75
        mock_capture.get_audio_level.assert_called_once()
    
    @patch('src.audio.processor.VoiceActivityDetector')
    def test_is_speech_detected(self, mock_vad_class):
        """Test speech detection status."""
        mock_vad = Mock()
        mock_vad.get_speech_state.return_value = True
        mock_vad_class.return_value = mock_vad
        
        processor = AudioProcessor()
        result = processor.is_speech_detected()
        
        assert result == True
        mock_vad.get_speech_state.assert_called_once()
    
    @patch('src.audio.processor.AudioBuffer')
    def test_get_recent_audio(self, mock_buffer_class):
        """Test getting recent audio."""
        mock_buffer = Mock()
        test_chunk = AudioChunk(
            data=np.random.random(800).astype(np.float32),
            sample_rate=16000,
            timestamp=time.time(),
            duration_ms=50,
            is_speech=False
        ,
            audio_level=0.5
        )
        mock_buffer.get_latest_chunk.return_value = test_chunk
        mock_buffer_class.return_value = mock_buffer
        
        processor = AudioProcessor()
        result = processor.get_recent_audio(0.05)
        
        assert result == test_chunk
        mock_buffer.get_latest_chunk.assert_called_once_with(0.05)
    
    @patch('src.audio.processor.AudioBuffer')
    def test_get_overlapping_chunks(self, mock_buffer_class):
        """Test getting overlapping chunks."""
        mock_buffer = Mock()
        test_chunks = [
            AudioChunk(
            data=np.random.random(400).astype(np.float32),
            sample_rate=16000,
            timestamp=time.time(),
            duration_ms=25,
            is_speech=False
            ,
            audio_level=0.5
        )
        ]
        mock_buffer.get_overlapping_chunks.return_value = test_chunks
        mock_buffer_class.return_value = mock_buffer
        
        processor = AudioProcessor()
        result = processor.get_overlapping_chunks(0.025)
        
        assert result == test_chunks
        mock_buffer.get_overlapping_chunks.assert_called_once_with(0.025)
    
    @patch('src.audio.processor.AudioCapture')
    def test_get_available_devices(self, mock_capture_class):
        """Test getting available devices."""
        mock_capture = Mock()
        test_devices = [Mock(), Mock()]
        mock_capture.get_available_devices.return_value = test_devices
        mock_capture_class.return_value = mock_capture
        
        processor = AudioProcessor()
        result = processor.get_available_devices()
        
        assert result == test_devices
        mock_capture.get_available_devices.assert_called_once()
    
    def test_get_statistics_initial(self):
        """Test getting initial statistics."""
        processor = AudioProcessor()
        
        stats = processor.get_statistics()
        
        assert stats['total_chunks_processed'] == 0
        assert stats['speech_chunks_detected'] == 0
        assert stats['speech_detection_ratio'] == 0.0
        assert stats['last_speech_time'] == 0.0
        assert stats['is_processing'] == False
        assert 'is_speech_active' in stats
        assert 'current_audio_level' in stats
        assert 'buffer_info' in stats
        assert 'vad_config' in stats
    
    def test_reset_statistics(self):
        """Test resetting statistics."""
        processor = AudioProcessor()
        
        # Set some statistics
        processor._total_chunks_processed = 100
        processor._speech_chunks_detected = 25
        processor._last_speech_time = time.time()
        
        processor.reset_statistics()
        
        assert processor._total_chunks_processed == 0
        assert processor._speech_chunks_detected == 0
        assert processor._last_speech_time == 0.0
    
    @patch('src.audio.processor.AudioCapture')
    @patch('src.audio.processor.AudioBuffer')
    @patch('src.audio.processor.VoiceActivityDetector')
    def test_processing_loop_with_speech(self, mock_vad_class, mock_buffer_class, mock_capture_class):
        """Test processing loop with speech detection."""
        # Setup mocks
        mock_capture = Mock()
        mock_buffer = Mock()
        mock_vad = Mock()
        
        mock_capture_class.return_value = mock_capture
        mock_buffer_class.return_value = mock_buffer
        mock_vad_class.return_value = mock_vad
        
        # Create test chunk
        test_chunk = AudioChunk(
            data=np.random.random(1024).astype(np.float32),
            sample_rate=16000,
            timestamp=time.time(),
            duration_ms=64,
            is_speech=False
        ,
            audio_level=0.5
        )
        
        # Mock capture to return chunk once, then None
        mock_capture.get_audio_chunk.side_effect = [test_chunk, None]
        mock_capture.start_capture.return_value = True
        
        # Mock VAD to detect speech
        mock_vad.update_speech_state.return_value = True
        
        # Setup callbacks
        speech_callback = Mock()
        audio_callback = Mock()
        
        processor = AudioProcessor()
        processor.set_speech_callback(speech_callback)
        processor.set_audio_callback(audio_callback)
        
        # Start processing
        processor.start_processing()
        
        # Wait a bit for processing
        time.sleep(0.1)
        
        # Stop processing
        processor.stop_processing()
        
        # Verify interactions
        mock_buffer.add_chunk.assert_called()
        mock_vad.update_speech_state.assert_called()
        
        # Check that chunk was marked as speech
        added_chunk = mock_buffer.add_chunk.call_args[0][0]
        assert added_chunk.is_speech == True
        
        # Verify callbacks were called
        speech_callback.assert_called()
        audio_callback.assert_called()
    
    @patch('src.audio.processor.AudioCapture')
    @patch('src.audio.processor.AudioBuffer')
    @patch('src.audio.processor.VoiceActivityDetector')
    def test_processing_loop_callback_exception(self, mock_vad_class, mock_buffer_class, mock_capture_class):
        """Test processing loop handles callback exceptions gracefully."""
        # Setup mocks
        mock_capture = Mock()
        mock_buffer = Mock()
        mock_vad = Mock()
        
        mock_capture_class.return_value = mock_capture
        mock_buffer_class.return_value = mock_buffer
        mock_vad_class.return_value = mock_vad
        
        # Create test chunk
        test_chunk = AudioChunk(
            data=np.random.random(1024).astype(np.float32),
            sample_rate=16000,
            timestamp=time.time(),
            duration_ms=64,
            is_speech=False
        ,
            audio_level=0.5
        )
        
        mock_capture.get_audio_chunk.side_effect = [test_chunk, None]
        mock_capture.start_capture.return_value = True
        mock_vad.update_speech_state.return_value = True
        
        # Setup callback that raises exception
        def failing_callback(chunk):
            raise Exception("Callback error")
        
        processor = AudioProcessor()
        processor.set_speech_callback(failing_callback)
        
        # Start processing
        processor.start_processing()
        
        # Wait a bit for processing
        time.sleep(0.1)
        
        # Stop processing - should not raise exception
        processor.stop_processing()
        
        # Processing should have continued despite callback error
        mock_buffer.add_chunk.assert_called()
    
    @patch('src.audio.processor.AudioCapture')
    @patch('src.audio.processor.AudioBuffer')
    @patch('src.audio.processor.VoiceActivityDetector')
    def test_processing_loop_statistics_update(self, mock_vad_class, mock_buffer_class, mock_capture_class):
        """Test that processing loop updates statistics correctly."""
        # Setup mocks
        mock_capture = Mock()
        mock_buffer = Mock()
        mock_vad = Mock()
        
        mock_capture_class.return_value = mock_capture
        mock_buffer_class.return_value = mock_buffer
        mock_vad_class.return_value = mock_vad
        
        # Create test chunks
        test_chunks = [
            AudioChunk(
            data=np.random.random(1024).astype(np.float32),
            sample_rate=16000,
            timestamp=time.time(),
            duration_ms=64,
            is_speech=False
            ,
            audio_level=0.5
        ),
            AudioChunk(
            data=np.random.random(1024).astype(np.float32),
            sample_rate=16000,
            timestamp=time.time(),
            duration_ms=64,
            is_speech=False
            ,
            audio_level=0.5
        )
        ]
        
        # Mock capture to return chunks
        mock_capture.get_audio_chunk.side_effect = test_chunks + [None]
        mock_capture.start_capture.return_value = True
        
        # Mock VAD - first chunk has speech, second doesn't
        mock_vad.update_speech_state.side_effect = [True, False]
        
        processor = AudioProcessor()
        
        # Start processing
        processor.start_processing()
        
        # Wait for processing
        time.sleep(0.1)
        
        # Stop processing
        processor.stop_processing()
        
        # Check statistics
        stats = processor.get_statistics()
        assert stats['total_chunks_processed'] == 2
        assert stats['speech_chunks_detected'] == 1
        assert stats['speech_detection_ratio'] == 0.5
        assert stats['last_speech_time'] > 0
    
    def test_context_manager(self):
        """Test AudioProcessor as context manager."""
        with patch('src.audio.processor.AudioCapture'):
            with AudioProcessor() as processor:
                assert isinstance(processor, AudioProcessor)
            
            # Should call stop_processing on exit
            assert not processor.is_processing()