"""Tests for data models in the audio module."""

import pytest
import numpy as np
from datetime import datetime

from src.audio.data_models import AudioChunk, SystemMetrics


class TestAudioChunk:
    """Test AudioChunk data model."""
    
    def test_audio_chunk_creation(self):
        """Test creating a valid AudioChunk."""
        audio_data = np.random.rand(16000)  # 1 second of audio at 16kHz
        
        chunk = AudioChunk(
            data=audio_data,
            sample_rate=16000,
            timestamp=1234567890.0,
            duration_ms=1000,
            is_speech=True
        )
        
        assert np.array_equal(chunk.data, audio_data)
        assert chunk.sample_rate == 16000
        assert chunk.timestamp == 1234567890.0
        assert chunk.duration_ms == 1000
        assert chunk.is_speech is True
    
    def test_audio_chunk_validation(self):
        """Test AudioChunk validation."""
        # Test empty data
        with pytest.raises(ValueError, match="Audio data cannot be empty"):
            AudioChunk(
                data=np.array([]),
                sample_rate=16000,
                timestamp=1234567890.0,
                duration_ms=1000,
                is_speech=True
            )
        
        # Test None data
        with pytest.raises(ValueError, match="Audio data cannot be empty"):
            AudioChunk(
                data=None,
                sample_rate=16000,
                timestamp=1234567890.0,
                duration_ms=1000,
                is_speech=True
            )
        
        # Test invalid sample rate
        with pytest.raises(ValueError, match="Sample rate must be positive"):
            AudioChunk(
                data=np.random.rand(1000),
                sample_rate=0,
                timestamp=1234567890.0,
                duration_ms=1000,
                is_speech=True
            )
        
        # Test invalid duration
        with pytest.raises(ValueError, match="Duration must be positive"):
            AudioChunk(
                data=np.random.rand(1000),
                sample_rate=16000,
                timestamp=1234567890.0,
                duration_ms=0,
                is_speech=True
            )


class TestSystemMetrics:
    """Test SystemMetrics data model."""
    
    def test_system_metrics_creation(self):
        """Test creating valid SystemMetrics."""
        timestamp = datetime.now()
        
        metrics = SystemMetrics(
            cpu_usage=45.5,
            memory_usage=60.2,
            gpu_usage=80.0,
            gpu_temperature=65.5,
            total_processing_time_ms=1500,
            timestamp=timestamp
        )
        
        assert metrics.cpu_usage == 45.5
        assert metrics.memory_usage == 60.2
        assert metrics.gpu_usage == 80.0
        assert metrics.gpu_temperature == 65.5
        assert metrics.total_processing_time_ms == 1500
        assert metrics.timestamp == timestamp
    
    def test_system_metrics_validation(self):
        """Test SystemMetrics validation."""
        timestamp = datetime.now()
        
        # Test invalid CPU usage
        with pytest.raises(ValueError, match="CPU usage must be between 0 and 100"):
            SystemMetrics(
                cpu_usage=150.0,  # Invalid: > 100
                memory_usage=60.0,
                gpu_usage=80.0,
                gpu_temperature=65.0,
                total_processing_time_ms=1500,
                timestamp=timestamp
            )
        
        with pytest.raises(ValueError, match="CPU usage must be between 0 and 100"):
            SystemMetrics(
                cpu_usage=-10.0,  # Invalid: < 0
                memory_usage=60.0,
                gpu_usage=80.0,
                gpu_temperature=65.0,
                total_processing_time_ms=1500,
                timestamp=timestamp
            )
        
        # Test invalid memory usage
        with pytest.raises(ValueError, match="Memory usage must be between 0 and 100"):
            SystemMetrics(
                cpu_usage=45.0,
                memory_usage=120.0,  # Invalid: > 100
                gpu_usage=80.0,
                gpu_temperature=65.0,
                total_processing_time_ms=1500,
                timestamp=timestamp
            )
        
        # Test invalid GPU usage
        with pytest.raises(ValueError, match="GPU usage must be between 0 and 100"):
            SystemMetrics(
                cpu_usage=45.0,
                memory_usage=60.0,
                gpu_usage=-5.0,  # Invalid: < 0
                gpu_temperature=65.0,
                total_processing_time_ms=1500,
                timestamp=timestamp
            )
        
        # Test invalid GPU temperature
        with pytest.raises(ValueError, match="GPU temperature cannot be negative"):
            SystemMetrics(
                cpu_usage=45.0,
                memory_usage=60.0,
                gpu_usage=80.0,
                gpu_temperature=-10.0,  # Invalid: negative
                total_processing_time_ms=1500,
                timestamp=timestamp
            )
    
    def test_system_metrics_edge_cases(self):
        """Test SystemMetrics with edge case values."""
        timestamp = datetime.now()
        
        # Test boundary values
        metrics = SystemMetrics(
            cpu_usage=0.0,
            memory_usage=100.0,
            gpu_usage=0.0,
            gpu_temperature=0.0,
            total_processing_time_ms=0,
            timestamp=timestamp
        )
        
        assert metrics.cpu_usage == 0.0
        assert metrics.memory_usage == 100.0
        assert metrics.gpu_usage == 0.0
        assert metrics.gpu_temperature == 0.0
        assert metrics.total_processing_time_ms == 0