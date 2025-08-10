"""Tests for data models."""

import pytest
import numpy as np
from datetime import datetime
from src.audio.data_models import AudioChunk, SystemMetrics, ASRResult, TranslationResult, ProcessingSession
from src.config.data_models import ASRConfig, MTConfig, AudioConfig, SystemConfig, UIConfig


class TestAudioChunk:
    """Test AudioChunk data model."""
    
    def test_valid_audio_chunk(self):
        """Test creating a valid audio chunk."""
        data = np.array([0.1, 0.2, 0.3])
        chunk = AudioChunk(
            data=data,
            sample_rate=16000,
            timestamp=1234567890.0,
            duration_ms=100,
            is_speech=True,
            audio_level=0.5
        )
        
        assert np.array_equal(chunk.data, data)
        assert chunk.sample_rate == 16000
        assert chunk.timestamp == 1234567890.0
        assert chunk.duration_ms == 100
        assert chunk.is_speech is True
        assert chunk.audio_level == 0.5
    
    def test_invalid_audio_data(self):
        """Test validation of audio data."""
        with pytest.raises(ValueError, match="Audio data cannot be None"):
            AudioChunk(
                data=None,
                sample_rate=16000,
                timestamp=1234567890.0,
                duration_ms=100,
                is_speech=True,
                audio_level=0.5
            )
    
    def test_invalid_sample_rate(self):
        """Test validation of sample rate."""
        with pytest.raises(ValueError, match="Sample rate must be positive"):
            AudioChunk(
                data=np.array([0.1, 0.2]),
                sample_rate=0,
                timestamp=1234567890.0,
                duration_ms=100,
                is_speech=True,
                audio_level=0.5
            )
    
    def test_invalid_duration(self):
        """Test validation of duration."""
        with pytest.raises(ValueError, match="Duration cannot be negative"):
            AudioChunk(
                data=np.array([0.1, 0.2]),
                sample_rate=16000,
                timestamp=1234567890.0,
                duration_ms=-1,
                is_speech=True,
                audio_level=0.5
            )
    
    def test_invalid_audio_level(self):
        """Test validation of audio level."""
        with pytest.raises(ValueError, match="Audio level must be between 0.0 and 1.0"):
            AudioChunk(
                data=np.array([0.1, 0.2]),
                sample_rate=16000,
                timestamp=1234567890.0,
                duration_ms=100,
                is_speech=True,
                audio_level=1.5
            )


class TestASRResult:
    """Test ASRResult data model."""
    
    def test_valid_asr_result(self):
        """Test creating a valid ASR result."""
        timestamp = datetime.now()
        result = ASRResult(
            text="สวัสดี",
            confidence=0.95,
            language="th",
            processing_time_ms=800,
            model_used="pythaiASR",
            alternatives=["สวัสดีครับ", "สวัสดีค่ะ"],
            timestamp=timestamp
        )
        
        assert result.text == "สวัสดี"
        assert result.confidence == 0.95
        assert result.language == "th"
        assert result.processing_time_ms == 800
        assert result.model_used == "pythaiASR"
        assert result.alternatives == ["สวัสดีครับ", "สวัสดีค่ะ"]
        assert result.timestamp == timestamp
    
    def test_invalid_empty_text(self):
        """Test validation of empty text."""
        with pytest.raises(ValueError, match="Text cannot be empty"):
            ASRResult(
                text="",
                confidence=0.95,
                language="th",
                processing_time_ms=800,
                model_used="pythaiASR"
            )
    
    def test_invalid_confidence(self):
        """Test validation of confidence score."""
        with pytest.raises(ValueError, match="Confidence must be between 0.0 and 1.0"):
            ASRResult(
                text="สวัสดี",
                confidence=1.5,
                language="th",
                processing_time_ms=800,
                model_used="pythaiASR"
            )
    
    def test_invalid_processing_time(self):
        """Test validation of processing time."""
        with pytest.raises(ValueError, match="Processing time cannot be negative"):
            ASRResult(
                text="สวัสดี",
                confidence=0.95,
                language="th",
                processing_time_ms=-100,
                model_used="pythaiASR"
            )


class TestTranslationResult:
    """Test TranslationResult data model."""
    
    def test_valid_translation_result(self):
        """Test creating a valid translation result."""
        timestamp = datetime.now()
        result = TranslationResult(
            source_text="สวัสดี",
            target_text="Hello",
            source_lang="th",
            target_lang="en",
            confidence=0.92,
            processing_time_ms=300,
            model_used="marianmt_opus",
            alternatives=["Hi", "Greetings"],
            timestamp=timestamp
        )
        
        assert result.source_text == "สวัสดี"
        assert result.target_text == "Hello"
        assert result.source_lang == "th"
        assert result.target_lang == "en"
        assert result.confidence == 0.92
        assert result.processing_time_ms == 300
        assert result.model_used == "marianmt_opus"
        assert result.alternatives == ["Hi", "Greetings"]
        assert result.timestamp == timestamp
    
    def test_invalid_empty_source_text(self):
        """Test validation of empty source text."""
        with pytest.raises(ValueError, match="Source text cannot be empty"):
            TranslationResult(
                source_text="",
                target_text="Hello",
                source_lang="th",
                target_lang="en",
                confidence=0.92,
                processing_time_ms=300,
                model_used="marianmt_opus"
            )
    
    def test_invalid_empty_target_text(self):
        """Test validation of empty target text."""
        with pytest.raises(ValueError, match="Target text cannot be empty"):
            TranslationResult(
                source_text="สวัสดี",
                target_text="",
                source_lang="th",
                target_lang="en",
                confidence=0.92,
                processing_time_ms=300,
                model_used="marianmt_opus"
            )


class TestSystemMetrics:
    """Test SystemMetrics data model."""
    
    def test_valid_system_metrics(self):
        """Test creating valid system metrics."""
        timestamp = datetime.now()
        metrics = SystemMetrics(
            cpu_usage=50.0,
            memory_usage=60.0,
            gpu_usage=70.0,
            gpu_temperature=65.0,
            total_processing_time_ms=1000,
            timestamp=timestamp,
            active_models=["pythaiASR", "marianmt_opus"]
        )
        
        assert metrics.cpu_usage == 50.0
        assert metrics.memory_usage == 60.0
        assert metrics.gpu_usage == 70.0
        assert metrics.gpu_temperature == 65.0
        assert metrics.total_processing_time_ms == 1000
        assert metrics.timestamp == timestamp
        assert metrics.active_models == ["pythaiASR", "marianmt_opus"]
    
    def test_invalid_cpu_usage(self):
        """Test validation of CPU usage."""
        with pytest.raises(ValueError, match="CPU usage must be between 0 and 100"):
            SystemMetrics(
                cpu_usage=150.0,
                memory_usage=60.0,
                gpu_usage=70.0,
                gpu_temperature=65.0,
                total_processing_time_ms=1000,
                timestamp=datetime.now()
            )
    
    def test_invalid_memory_usage(self):
        """Test validation of memory usage."""
        with pytest.raises(ValueError, match="Memory usage must be between 0 and 100"):
            SystemMetrics(
                cpu_usage=50.0,
                memory_usage=-10.0,
                gpu_usage=70.0,
                gpu_temperature=65.0,
                total_processing_time_ms=1000,
                timestamp=datetime.now()
            )
    
    def test_invalid_gpu_temperature(self):
        """Test validation of GPU temperature."""
        with pytest.raises(ValueError, match="GPU temperature cannot be negative"):
            SystemMetrics(
                cpu_usage=50.0,
                memory_usage=60.0,
                gpu_usage=70.0,
                gpu_temperature=-10.0,
                total_processing_time_ms=1000,
                timestamp=datetime.now()
            )


class TestProcessingSession:
    """Test ProcessingSession data model."""
    
    def test_valid_processing_session(self):
        """Test creating a valid processing session."""
        start_time = datetime.now()
        session = ProcessingSession(
            session_id="session_123",
            start_time=start_time,
            language_pair="th-en"
        )
        
        assert session.session_id == "session_123"
        assert session.start_time == start_time
        assert session.language_pair == "th-en"
        assert session.translations == []
        assert session.total_processing_time == 0
        assert session.average_confidence == 0.0
    
    def test_add_translation(self):
        """Test adding translation to session."""
        session = ProcessingSession(
            session_id="session_123",
            start_time=datetime.now(),
            language_pair="th-en"
        )
        
        translation = TranslationResult(
            source_text="สวัสดี",
            target_text="Hello",
            source_lang="th",
            target_lang="en",
            confidence=0.92,
            processing_time_ms=300,
            model_used="marianmt_opus"
        )
        
        session.add_translation(translation)
        
        assert len(session.translations) == 1
        assert session.total_processing_time == 300
        assert session.average_confidence == 0.92
    
    def test_invalid_empty_session_id(self):
        """Test validation of empty session ID."""
        with pytest.raises(ValueError, match="Session ID cannot be empty"):
            ProcessingSession(
                session_id="",
                start_time=datetime.now(),
                language_pair="th-en"
            )


class TestASRConfig:
    """Test ASRConfig data model."""
    
    def test_valid_asr_config(self):
        """Test creating a valid ASR configuration."""
        config = ASRConfig(
            primary_model="pythaiASR",
            fallback_models=["thonburian_whisper", "faster_whisper"],
            device_preference="cuda",
            confidence_threshold=0.7,
            max_processing_time_ms=1500
        )
        
        assert config.primary_model == "pythaiASR"
        assert config.fallback_models == ["thonburian_whisper", "faster_whisper"]
        assert config.device_preference == "cuda"
        assert config.confidence_threshold == 0.7
        assert config.max_processing_time_ms == 1500
    
    def test_invalid_confidence_threshold(self):
        """Test validation of confidence threshold."""
        with pytest.raises(ValueError, match="Confidence threshold must be between 0.0 and 1.0"):
            ASRConfig(confidence_threshold=1.5)
    
    def test_invalid_device_preference(self):
        """Test validation of device preference."""
        with pytest.raises(ValueError, match="Device preference must be 'cuda', 'cpu', or 'auto'"):
            ASRConfig(device_preference="invalid")


class TestMTConfig:
    """Test MTConfig data model."""
    
    def test_valid_mt_config(self):
        """Test creating a valid MT configuration."""
        config = MTConfig(
            primary_model="marianmt_opus",
            fallback_models=["m2m_100", "nllb_200"],
            device_preference="cuda",
            confidence_threshold=0.8,
            max_processing_time_ms=500
        )
        
        assert config.primary_model == "marianmt_opus"
        assert config.fallback_models == ["m2m_100", "nllb_200"]
        assert config.device_preference == "cuda"
        assert config.confidence_threshold == 0.8
        assert config.max_processing_time_ms == 500


class TestAudioConfig:
    """Test AudioConfig data model."""
    
    def test_valid_audio_config(self):
        """Test creating a valid audio configuration."""
        config = AudioConfig(
            sample_rate=16000,
            buffer_size=4096,
            channels=1,
            device_id="default",
            noise_reduction=True,
            auto_gain_control=True
        )
        
        assert config.sample_rate == 16000
        assert config.buffer_size == 4096
        assert config.channels == 1
        assert config.device_id == "default"
        assert config.noise_reduction is True
        assert config.auto_gain_control is True
    
    def test_invalid_sample_rate(self):
        """Test validation of sample rate."""
        with pytest.raises(ValueError, match="Sample rate must be positive"):
            AudioConfig(sample_rate=0)


class TestSystemConfig:
    """Test SystemConfig data model."""
    
    def test_valid_system_config(self):
        """Test creating a valid system configuration."""
        config = SystemConfig(
            max_memory_usage_gb=12,
            max_gpu_temperature=75,
            processing_timeout_ms=2000,
            enable_logging=True,
            log_level="INFO",
            model_cache_size=3
        )
        
        assert config.max_memory_usage_gb == 12
        assert config.max_gpu_temperature == 75
        assert config.processing_timeout_ms == 2000
        assert config.enable_logging is True
        assert config.log_level == "INFO"
        assert config.model_cache_size == 3
    
    def test_invalid_log_level(self):
        """Test validation of log level."""
        with pytest.raises(ValueError, match="Log level must be a valid logging level"):
            SystemConfig(log_level="INVALID")


class TestUIConfig:
    """Test UIConfig data model."""
    
    def test_valid_ui_config(self):
        """Test creating a valid UI configuration."""
        config = UIConfig(
            theme="light",
            font_size=12,
            show_confidence=True,
            show_processing_time=True,
            auto_scroll_history=True,
            max_history_items=100
        )
        
        assert config.theme == "light"
        assert config.font_size == 12
        assert config.show_confidence is True
        assert config.show_processing_time is True
        assert config.auto_scroll_history is True
        assert config.max_history_items == 100
    
    def test_invalid_theme(self):
        """Test validation of theme."""
        with pytest.raises(ValueError, match="Theme must be 'light', 'dark', or 'auto'"):
            UIConfig(theme="invalid")