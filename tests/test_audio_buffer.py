"""Unit tests for audio buffer functionality."""

import pytest
import numpy as np
import time
from src.audio.buffer import AudioBuffer
from src.audio.data_models import AudioChunk


class TestAudioBuffer:
    """Test cases for AudioBuffer class."""
    
    def test_init_default_parameters(self):
        """Test AudioBuffer initialization with default parameters."""
        buffer = AudioBuffer()
        
        assert buffer.max_duration_seconds == 10.0
        assert buffer.sample_rate == 16000
        assert buffer.overlap_ratio == 0.5
        assert buffer.max_samples == 160000  # 10 * 16000
        assert buffer.get_buffer_size() == 0
        assert buffer.get_buffer_duration() == 0.0
    
    def test_init_custom_parameters(self):
        """Test AudioBuffer initialization with custom parameters."""
        buffer = AudioBuffer(
            max_duration_seconds=5.0,
            sample_rate=44100,
            overlap_ratio=0.25
        )
        
        assert buffer.max_duration_seconds == 5.0
        assert buffer.sample_rate == 44100
        assert buffer.overlap_ratio == 0.25
        assert buffer.max_samples == 220500  # 5 * 44100
    
    def test_init_invalid_parameters(self):
        """Test AudioBuffer initialization with invalid parameters."""
        with pytest.raises(ValueError, match="Max duration must be positive"):
            AudioBuffer(max_duration_seconds=0)
        
        with pytest.raises(ValueError, match="Sample rate must be positive"):
            AudioBuffer(sample_rate=0)
        
        with pytest.raises(ValueError, match="Overlap ratio must be between 0.0 and 1.0"):
            AudioBuffer(overlap_ratio=1.5)
        
        with pytest.raises(ValueError, match="Overlap ratio must be between 0.0 and 1.0"):
            AudioBuffer(overlap_ratio=-0.1)
    
    def test_add_chunk_valid(self):
        """Test adding valid audio chunk to buffer."""
        buffer = AudioBuffer(max_duration_seconds=1.0, sample_rate=1000)
        
        # Create test chunk
        audio_data = np.random.random(500).astype(np.float32)
        chunk = AudioChunk(
            data=audio_data,
            sample_rate=1000,
            timestamp=time.time(),
            duration_ms=500,
            is_speech=False
        ,
            audio_level=0.5
        )
        
        buffer.add_chunk(chunk)
        
        assert buffer.get_buffer_size() == 500
        assert buffer.get_buffer_duration() == 0.5
    
    def test_add_chunk_none(self):
        """Test adding None chunk to buffer."""
        buffer = AudioBuffer()
        
        buffer.add_chunk(None)
        
        assert buffer.get_buffer_size() == 0
    
    def test_add_chunk_empty_data(self):
        """Test adding chunk with empty data."""
        buffer = AudioBuffer()
        
        chunk = AudioChunk(
            data=np.array([]),
            sample_rate=16000,
            timestamp=time.time(),
            duration_ms=0,
            is_speech=False
        ,
            audio_level=0.5
        )
        
        buffer.add_chunk(chunk)
        
        assert buffer.get_buffer_size() == 0
    
    def test_add_chunk_overflow(self):
        """Test adding chunks that exceed buffer capacity."""
        buffer = AudioBuffer(max_duration_seconds=0.1, sample_rate=1000)  # 100 samples max
        
        # Add chunk that exceeds capacity
        audio_data = np.random.random(150).astype(np.float32)
        chunk = AudioChunk(
            data=audio_data,
            sample_rate=1000,
            timestamp=time.time(),
            duration_ms=150,
            is_speech=False
        ,
            audio_level=0.5
        )
        
        buffer.add_chunk(chunk)
        
        # Should be limited to max capacity
        assert buffer.get_buffer_size() == 100
        assert buffer.is_full()
    
    def test_get_chunk_sufficient_data(self):
        """Test getting chunk when sufficient data is available."""
        buffer = AudioBuffer(sample_rate=1000)
        
        # Add test data
        audio_data = np.random.random(1000).astype(np.float32)
        chunk = AudioChunk(
            data=audio_data,
            sample_rate=1000,
            timestamp=123.456,
            duration_ms=1000,
            is_speech=False
        ,
            audio_level=0.5
        )
        buffer.add_chunk(chunk)
        
        # Get chunk
        result = buffer.get_chunk(0.5)  # 500 samples
        
        assert result is not None
        assert len(result.data) == 500
        assert result.sample_rate == 1000
        assert result.timestamp == 123.456
        assert result.duration_ms == 500
        
        # Original buffer should still have all data
        assert buffer.get_buffer_size() == 1000
    
    def test_get_chunk_insufficient_data(self):
        """Test getting chunk when insufficient data is available."""
        buffer = AudioBuffer(sample_rate=1000)
        
        # Add small amount of data
        audio_data = np.random.random(100).astype(np.float32)
        chunk = AudioChunk(
            data=audio_data,
            sample_rate=1000,
            timestamp=time.time(),
            duration_ms=100,
            is_speech=False
        ,
            audio_level=0.5
        )
        buffer.add_chunk(chunk)
        
        # Try to get larger chunk
        result = buffer.get_chunk(0.5)  # 500 samples needed
        
        assert result is None
    
    def test_get_chunk_remove_from_buffer(self):
        """Test getting chunk with removal from buffer."""
        buffer = AudioBuffer(sample_rate=1000)
        
        # Add test data
        audio_data = np.random.random(1000).astype(np.float32)
        chunk = AudioChunk(
            data=audio_data,
            sample_rate=1000,
            timestamp=time.time(),
            duration_ms=1000,
            is_speech=False
        ,
            audio_level=0.5
        )
        buffer.add_chunk(chunk)
        
        # Get chunk with removal
        result = buffer.get_chunk(0.5, remove_from_buffer=True)
        
        assert result is not None
        assert len(result.data) == 500
        
        # Buffer should have remaining data
        assert buffer.get_buffer_size() == 500
    
    def test_get_chunk_invalid_duration(self):
        """Test getting chunk with invalid duration."""
        buffer = AudioBuffer()
        
        result = buffer.get_chunk(0)
        assert result is None
        
        result = buffer.get_chunk(-1)
        assert result is None
    
    def test_get_overlapping_chunks(self):
        """Test getting overlapping chunks from buffer."""
        buffer = AudioBuffer(sample_rate=1000, overlap_ratio=0.5)
        
        # Add test data (2 seconds)
        audio_data = np.random.random(2000).astype(np.float32)
        chunk = AudioChunk(
            data=audio_data,
            sample_rate=1000,
            timestamp=100.0,
            duration_ms=2000,
            is_speech=False
        ,
            audio_level=0.5
        )
        buffer.add_chunk(chunk)
        
        # Get overlapping chunks (0.5 second chunks with 50% overlap)
        chunks = buffer.get_overlapping_chunks(0.5)
        
        # Should get multiple overlapping chunks
        assert len(chunks) > 1
        
        # Check first chunk
        assert len(chunks[0].data) == 500
        assert chunks[0].timestamp == 100.0
        assert chunks[0].duration_ms == 500
        
        # Check overlap (second chunk should start at 250 samples)
        # With 50% overlap, step size is 250 samples = 0.25 seconds
        expected_second_timestamp = 100.0 + 0.25
        assert abs(chunks[1].timestamp - expected_second_timestamp) < 0.001
    
    def test_get_overlapping_chunks_custom_step(self):
        """Test getting overlapping chunks with custom step size."""
        buffer = AudioBuffer(sample_rate=1000)
        
        # Add test data
        audio_data = np.random.random(2000).astype(np.float32)
        chunk = AudioChunk(
            data=audio_data,
            sample_rate=1000,
            timestamp=0.0,
            duration_ms=2000,
            is_speech=False
        ,
            audio_level=0.5
        )
        buffer.add_chunk(chunk)
        
        # Get chunks with custom step
        chunks = buffer.get_overlapping_chunks(
            chunk_duration=0.5,
            step_duration=0.1
        )
        
        # Should get many chunks with small step
        assert len(chunks) > 10
        
        # Check step size
        if len(chunks) >= 2:
            time_diff = chunks[1].timestamp - chunks[0].timestamp
            assert abs(time_diff - 0.1) < 0.001
    
    def test_get_overlapping_chunks_insufficient_data(self):
        """Test getting overlapping chunks with insufficient data."""
        buffer = AudioBuffer(sample_rate=1000)
        
        # Add small amount of data
        audio_data = np.random.random(100).astype(np.float32)
        chunk = AudioChunk(
            data=audio_data,
            sample_rate=1000,
            timestamp=time.time(),
            duration_ms=100,
            is_speech=False
        ,
            audio_level=0.5
        )
        buffer.add_chunk(chunk)
        
        # Try to get larger chunks
        chunks = buffer.get_overlapping_chunks(0.5)
        
        assert len(chunks) == 0
    
    def test_get_latest_chunk(self):
        """Test getting latest chunk from buffer."""
        buffer = AudioBuffer(sample_rate=1000)
        
        # Add test data
        audio_data = np.random.random(1000).astype(np.float32)
        chunk = AudioChunk(
            data=audio_data,
            sample_rate=1000,
            timestamp=100.0,
            duration_ms=1000,
            is_speech=False
        ,
            audio_level=0.5
        )
        buffer.add_chunk(chunk)
        
        # Get latest chunk
        result = buffer.get_latest_chunk(0.3)  # 300 samples
        
        assert result is not None
        assert len(result.data) == 300
        
        # Should be from the end of the buffer
        # The timestamp should be from the start of the extracted portion
        expected_start_time = 100.0 + (700 / 1000)  # 700 samples from start
        assert abs(result.timestamp - expected_start_time) < 0.001
    
    def test_get_latest_chunk_insufficient_data(self):
        """Test getting latest chunk with insufficient data."""
        buffer = AudioBuffer(sample_rate=1000)
        
        # Add small amount of data
        audio_data = np.random.random(100).astype(np.float32)
        chunk = AudioChunk(
            data=audio_data,
            sample_rate=1000,
            timestamp=time.time(),
            duration_ms=100,
            is_speech=False
        ,
            audio_level=0.5
        )
        buffer.add_chunk(chunk)
        
        # Try to get larger chunk
        result = buffer.get_latest_chunk(0.5)
        
        assert result is None
    
    def test_clear(self):
        """Test clearing buffer."""
        buffer = AudioBuffer(sample_rate=1000)
        
        # Add test data
        audio_data = np.random.random(500).astype(np.float32)
        chunk = AudioChunk(
            data=audio_data,
            sample_rate=1000,
            timestamp=time.time(),
            duration_ms=500,
            is_speech=False
        ,
            audio_level=0.5
        )
        buffer.add_chunk(chunk)
        
        assert buffer.get_buffer_size() > 0
        
        buffer.clear()
        
        assert buffer.get_buffer_size() == 0
        assert buffer.get_buffer_duration() == 0.0
        assert not buffer.is_full()
    
    def test_is_full(self):
        """Test buffer full detection."""
        buffer = AudioBuffer(max_duration_seconds=0.1, sample_rate=1000)  # 100 samples max
        
        assert not buffer.is_full()
        
        # Add data to fill buffer
        audio_data = np.random.random(100).astype(np.float32)
        chunk = AudioChunk(
            data=audio_data,
            sample_rate=1000,
            timestamp=time.time(),
            duration_ms=100,
            is_speech=False
        ,
            audio_level=0.5
        )
        buffer.add_chunk(chunk)
        
        assert buffer.is_full()
    
    def test_get_buffer_info(self):
        """Test getting buffer information."""
        buffer = AudioBuffer(
            max_duration_seconds=2.0,
            sample_rate=1000,
            overlap_ratio=0.3
        )
        
        # Add some data
        audio_data = np.random.random(500).astype(np.float32)
        chunk = AudioChunk(
            data=audio_data,
            sample_rate=1000,
            timestamp=time.time(),
            duration_ms=500,
            is_speech=False
        ,
            audio_level=0.5
        )
        buffer.add_chunk(chunk)
        
        info = buffer.get_buffer_info()
        
        assert info['current_samples'] == 500
        assert info['max_samples'] == 2000
        assert info['current_duration_seconds'] == 0.5
        assert info['max_duration_seconds'] == 2.0
        assert info['is_full'] == False
        assert info['sample_rate'] == 1000
        assert info['overlap_ratio'] == 0.3
    
    def test_thread_safety(self):
        """Test buffer thread safety with concurrent access."""
        import threading
        import time
        
        buffer = AudioBuffer(sample_rate=1000)
        results = []
        errors = []
        
        def add_chunks():
            try:
                for i in range(100):
                    audio_data = np.random.random(10).astype(np.float32)
                    chunk = AudioChunk(
            data=audio_data,
            sample_rate=1000,
            timestamp=time.time(),
            duration_ms=10,
            is_speech=False
                    ,
            audio_level=0.5
        )
                    buffer.add_chunk(chunk)
                    time.sleep(0.001)
            except Exception as e:
                errors.append(e)
        
        def get_chunks():
            try:
                for i in range(50):
                    result = buffer.get_chunk(0.05)
                    results.append(result)
                    time.sleep(0.002)
            except Exception as e:
                errors.append(e)
        
        # Start threads
        thread1 = threading.Thread(target=add_chunks)
        thread2 = threading.Thread(target=get_chunks)
        
        thread1.start()
        thread2.start()
        
        thread1.join()
        thread2.join()
        
        # Should not have any errors
        assert len(errors) == 0
        
        # Should have some successful results
        successful_results = [r for r in results if r is not None]
        assert len(successful_results) > 0