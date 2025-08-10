"""Unit tests for audio capture functionality."""

import pytest
import numpy as np
import time
import threading
from unittest.mock import Mock, patch, MagicMock
from src.audio.capture import AudioCapture, AudioDevice
from src.audio.data_models import AudioChunk


class TestAudioCapture:
    """Test cases for AudioCapture class."""
    
    def test_init_default_parameters(self):
        """Test AudioCapture initialization with default parameters."""
        capture = AudioCapture()
        
        assert capture.sample_rate == 16000
        assert capture.channels == 1
        assert capture.chunk_size == 1024
        assert capture.device_id is None
        assert not capture.is_capturing()
    
    def test_init_custom_parameters(self):
        """Test AudioCapture initialization with custom parameters."""
        capture = AudioCapture(
            sample_rate=44100,
            channels=2,
            chunk_size=2048,
            device_id=1
        )
        
        assert capture.sample_rate == 44100
        assert capture.channels == 2
        assert capture.chunk_size == 2048
        assert capture.device_id == 1
    
    def test_init_invalid_parameters(self):
        """Test AudioCapture initialization with invalid parameters."""
        with pytest.raises(ValueError, match="Sample rate must be positive"):
            AudioCapture(sample_rate=0)
        
        with pytest.raises(ValueError, match="Channels must be 1 \\(mono\\) or 2 \\(stereo\\)"):
            AudioCapture(channels=3)
        
        with pytest.raises(ValueError, match="Chunk size must be positive"):
            AudioCapture(chunk_size=0)
    
    @patch('src.audio.capture.sd.query_devices')
    def test_get_available_devices(self, mock_query_devices):
        """Test getting available audio devices."""
        # Mock device list
        mock_devices = [
            {
                'name': 'Microphone 1',
                'max_input_channels': 2,
                'default_samplerate': 44100.0
            },
            {
                'name': 'Speaker 1',
                'max_input_channels': 0,  # Output only
                'default_samplerate': 44100.0
            },
            {
                'name': 'Microphone 2',
                'max_input_channels': 1,
                'default_samplerate': 16000.0
            }
        ]
        mock_query_devices.return_value = mock_devices
        
        with patch('src.audio.capture.sd.default.device', [0, None]):
            capture = AudioCapture()
            devices = capture.get_available_devices()
        
        # Should only return input devices
        assert len(devices) == 2
        assert devices[0].name == 'Microphone 1'
        assert devices[0].channels == 2
        assert devices[0].is_default == True
        assert devices[1].name == 'Microphone 2'
        assert devices[1].channels == 1
        assert devices[1].is_default == False
    
    @patch('src.audio.capture.sd.InputStream')
    @patch('src.audio.capture.sd.query_devices')
    def test_start_capture_success(self, mock_query_devices, mock_input_stream):
        """Test successful audio capture start."""
        # Mock device validation
        mock_query_devices.return_value = [
            {'max_input_channels': 2, 'name': 'Test Mic'}
        ]
        
        # Mock stream
        mock_stream = Mock()
        mock_input_stream.return_value = mock_stream
        
        capture = AudioCapture()
        result = capture.start_capture(device_id=0)
        
        assert result == True
        assert capture.is_capturing() == True
        mock_stream.start.assert_called_once()
    
    @patch('src.audio.capture.sd.InputStream')
    def test_start_capture_failure(self, mock_input_stream):
        """Test audio capture start failure."""
        # Mock stream creation failure
        mock_input_stream.side_effect = Exception("Device not found")
        
        capture = AudioCapture()
        result = capture.start_capture()
        
        assert result == False
        assert capture.is_capturing() == False
    
    @patch('src.audio.capture.sd.query_devices')
    def test_start_capture_invalid_device(self, mock_query_devices):
        """Test audio capture with invalid device ID."""
        mock_query_devices.return_value = [
            {'max_input_channels': 2, 'name': 'Test Mic'}
        ]
        
        capture = AudioCapture()
        result = capture.start_capture(device_id=99)  # Invalid device ID
        
        assert result == False
        assert capture.is_capturing() == False
    
    @patch('src.audio.capture.sd.query_devices')
    def test_start_capture_output_only_device(self, mock_query_devices):
        """Test audio capture with output-only device."""
        mock_query_devices.return_value = [
            {'max_input_channels': 0, 'name': 'Speaker'}  # Output only
        ]
        
        capture = AudioCapture()
        result = capture.start_capture(device_id=0)
        
        assert result == False
        assert capture.is_capturing() == False
    
    def test_stop_capture(self):
        """Test stopping audio capture."""
        capture = AudioCapture()
        
        # Mock active stream
        mock_stream = Mock()
        capture._stream = mock_stream
        capture._is_capturing = True
        
        capture.stop_capture()
        
        assert capture.is_capturing() == False
        mock_stream.stop.assert_called_once()
        mock_stream.close.assert_called_once()
        assert capture._stream is None
    
    def test_stop_capture_not_capturing(self):
        """Test stopping capture when not capturing."""
        capture = AudioCapture()
        
        # Should not raise exception
        capture.stop_capture()
        assert capture.is_capturing() == False
    
    def test_get_audio_chunk_not_capturing(self):
        """Test getting audio chunk when not capturing."""
        capture = AudioCapture()
        
        chunk = capture.get_audio_chunk()
        assert chunk is None
    
    def test_get_audio_chunk_timeout(self):
        """Test getting audio chunk with timeout."""
        capture = AudioCapture()
        capture._is_capturing = True
        
        # Empty queue should timeout
        chunk = capture.get_audio_chunk(timeout=0.1)
        assert chunk is None
    
    def test_get_audio_chunk_success(self):
        """Test successful audio chunk retrieval."""
        capture = AudioCapture()
        capture._is_capturing = True
        
        # Add mock audio data to queue
        test_audio = np.random.random(1024).astype(np.float32)
        test_timestamp = time.time()
        capture._audio_queue.put((test_audio, test_timestamp))
        
        chunk = capture.get_audio_chunk(timeout=0.1)
        
        assert chunk is not None
        assert isinstance(chunk, AudioChunk)
        assert len(chunk.data) == len(test_audio)
        assert chunk.sample_rate == capture.sample_rate
        assert chunk.timestamp == test_timestamp
        assert chunk.duration_ms > 0
    
    def test_get_audio_level_not_capturing(self):
        """Test getting audio level when not capturing."""
        capture = AudioCapture()
        
        level = capture.get_audio_level()
        assert level == 0.0
    
    def test_get_audio_level_with_data(self):
        """Test getting audio level with data."""
        capture = AudioCapture()
        capture._is_capturing = True
        
        # Mock last audio data
        test_audio = np.array([0.5, -0.3, 0.8, -0.2], dtype=np.float32)
        capture._last_audio_data = test_audio
        
        level = capture.get_audio_level()
        
        # Should return RMS value
        expected_rms = np.sqrt(np.mean(test_audio ** 2))
        assert abs(level - expected_rms) < 0.001
    
    def test_audio_callback_mono(self):
        """Test audio callback with mono input."""
        capture = AudioCapture(channels=1)
        capture._is_capturing = True
        
        # Mock audio input (mono)
        test_audio = np.random.random((1024, 1)).astype(np.float32)
        
        capture._audio_callback(test_audio, 1024, None, None)
        
        # Check that audio was added to queue
        assert not capture._audio_queue.empty()
        audio_data, timestamp = capture._audio_queue.get()
        assert len(audio_data) == 1024
        assert hasattr(capture, '_last_audio_data')
    
    def test_audio_callback_stereo_to_mono(self):
        """Test audio callback converting stereo to mono."""
        capture = AudioCapture(channels=1)
        capture._is_capturing = True
        
        # Mock stereo audio input
        test_audio = np.random.random((1024, 2)).astype(np.float32)
        
        capture._audio_callback(test_audio, 1024, None, None)
        
        # Check that audio was converted to mono and added to queue
        assert not capture._audio_queue.empty()
        audio_data, timestamp = capture._audio_queue.get()
        assert len(audio_data) == 1024
        # Should be average of stereo channels
        expected_mono = np.mean(test_audio, axis=1)
        np.testing.assert_array_almost_equal(audio_data, expected_mono)
    
    def test_audio_callback_queue_full(self):
        """Test audio callback when queue is full."""
        capture = AudioCapture()
        capture._is_capturing = True
        
        # Fill queue to capacity
        for _ in range(capture._audio_queue.maxsize):
            capture._audio_queue.put((np.array([0.0]), time.time()))
        
        # Mock new audio input
        test_audio = np.random.random((1024, 1)).astype(np.float32)
        
        # Should handle full queue gracefully
        capture._audio_callback(test_audio, 1024, None, None)
        
        # Queue should still be full but with new data
        assert capture._audio_queue.full()
    
    def test_audio_callback_not_capturing(self):
        """Test audio callback when not capturing."""
        capture = AudioCapture()
        capture._is_capturing = False
        
        test_audio = np.random.random((1024, 1)).astype(np.float32)
        
        capture._audio_callback(test_audio, 1024, None, None)
        
        # Should not add to queue
        assert capture._audio_queue.empty()
    
    def test_context_manager(self):
        """Test AudioCapture as context manager."""
        with patch('src.audio.capture.sd.InputStream'):
            with AudioCapture() as capture:
                assert isinstance(capture, AudioCapture)
            
            # Should call stop_capture on exit
            assert not capture.is_capturing()


class TestAudioDevice:
    """Test cases for AudioDevice dataclass."""
    
    def test_audio_device_creation(self):
        """Test AudioDevice creation."""
        device = AudioDevice(
            id=1,
            name="Test Microphone",
            channels=2,
            sample_rate=44100.0,
            is_default=True
        )
        
        assert device.id == 1
        assert device.name == "Test Microphone"
        assert device.channels == 2
        assert device.sample_rate == 44100.0
        assert device.is_default == True
    
    def test_audio_device_equality(self):
        """Test AudioDevice equality comparison."""
        device1 = AudioDevice(1, "Mic", 1, 16000.0, False)
        device2 = AudioDevice(1, "Mic", 1, 16000.0, False)
        device3 = AudioDevice(2, "Mic", 1, 16000.0, False)
        
        assert device1 == device2
        assert device1 != device3