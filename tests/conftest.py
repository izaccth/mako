"""Pytest configuration and shared fixtures for comprehensive testing."""

import pytest
import tempfile
import numpy as np
from pathlib import Path
from datetime import datetime
from unittest.mock import Mock, MagicMock, patch
from typing import Dict, Any, List, Optional

# Import all data models for fixtures
from src.audio.data_models import AudioChunk, ASRResult, TranslationResult, SystemMetrics, ProcessingSession
from src.config.data_models import ASRConfig, MTConfig, AudioConfig, SystemConfig, UIConfig
from src.models.data_models import ModelMetadata, ModelType, DeviceType, LoadRequest


# Audio Test Fixtures
@pytest.fixture
def sample_audio_data():
    """Generate sample audio data for testing."""
    # Generate 1 second of 16kHz audio with sine wave
    sample_rate = 16000
    duration = 1.0
    frequency = 440.0  # A4 note
    t = np.linspace(0, duration, int(sample_rate * duration), False)
    audio_data = np.sin(2 * np.pi * frequency * t).astype(np.float32)
    return audio_data


@pytest.fixture
def sample_audio_chunk(sample_audio_data):
    """Create a sample AudioChunk for testing."""
    return AudioChunk(
        data=sample_audio_data[:1024],  # First 1024 samples
        sample_rate=16000,
        timestamp=datetime.now().timestamp(),
        duration_ms=64,  # 1024 samples at 16kHz = ~64ms
        is_speech=True,
        audio_level=0.5
    )


@pytest.fixture
def sample_audio_chunks(sample_audio_data):
    """Create multiple sample AudioChunks for batch testing."""
    chunks = []
    chunk_size = 1024
    for i in range(0, len(sample_audio_data), chunk_size):
        chunk_data = sample_audio_data[i:i + chunk_size]
        if len(chunk_data) == chunk_size:
            chunks.append(AudioChunk(
                data=chunk_data,
                sample_rate=16000,
                timestamp=datetime.now().timestamp() + i / 16000,
                duration_ms=int(len(chunk_data) / 16000 * 1000),
                is_speech=True,
                audio_level=np.random.uniform(0.3, 0.8)
            ))
    return chunks


@pytest.fixture
def noisy_audio_data():
    """Generate noisy audio data for testing noise handling."""
    clean_audio = np.sin(2 * np.pi * 440 * np.linspace(0, 1, 16000)).astype(np.float32)
    noise = np.random.normal(0, 0.1, 16000).astype(np.float32)
    return clean_audio + noise


# ASR Test Fixtures
@pytest.fixture
def sample_asr_result():
    """Create a sample ASRResult for testing."""
    return ASRResult(
        text="สวัสดีครับ",
        confidence=0.95,
        language="th",
        processing_time_ms=800,
        model_used="pythaiASR",
        alternatives=["สวัสดี", "สวัสดีค่ะ"],
        timestamp=datetime.now()
    )


@pytest.fixture
def sample_asr_results():
    """Create multiple sample ASRResults for batch testing."""
    texts = ["สวัสดี", "ขอบคุณ", "ลาก่อน"]
    results = []
    for i, text in enumerate(texts):
        results.append(ASRResult(
            text=text,
            confidence=0.9 - i * 0.05,
            language="th",
            processing_time_ms=800 + i * 100,
            model_used="pythaiASR",
            alternatives=[f"{text}ครับ", f"{text}ค่ะ"],
            timestamp=datetime.now()
        ))
    return results


@pytest.fixture
def low_confidence_asr_result():
    """Create a low confidence ASRResult for testing fallback scenarios."""
    return ASRResult(
        text="unclear speech",
        confidence=0.3,
        language="th",
        processing_time_ms=1200,
        model_used="pythaiASR",
        alternatives=["unclear", "speech"],
        timestamp=datetime.now()
    )


# MT Test Fixtures
@pytest.fixture
def sample_translation_result():
    """Create a sample TranslationResult for testing."""
    return TranslationResult(
        source_text="สวัสดีครับ",
        target_text="Hello",
        source_lang="th",
        target_lang="en",
        confidence=0.92,
        processing_time_ms=300,
        model_used="marianmt_opus",
        alternatives=["Hi", "Greetings"],
        timestamp=datetime.now()
    )


@pytest.fixture
def sample_translation_results():
    """Create multiple sample TranslationResults for batch testing."""
    pairs = [
        ("สวัสดี", "Hello"),
        ("ขอบคุณ", "Thank you"),
        ("ลาก่อน", "Goodbye")
    ]
    results = []
    for i, (source, target) in enumerate(pairs):
        results.append(TranslationResult(
            source_text=source,
            target_text=target,
            source_lang="th",
            target_lang="en",
            confidence=0.9 - i * 0.05,
            processing_time_ms=300 + i * 50,
            model_used="marianmt_opus",
            alternatives=[f"{target} there", f"{target} friend"],
            timestamp=datetime.now()
        ))
    return results


@pytest.fixture
def reverse_translation_result():
    """Create a reverse (en->th) TranslationResult for testing."""
    return TranslationResult(
        source_text="Hello",
        target_text="สวัสดี",
        source_lang="en",
        target_lang="th",
        confidence=0.88,
        processing_time_ms=350,
        model_used="marianmt_opus",
        alternatives=["สวัสดีครับ", "สวัสดีค่ะ"],
        timestamp=datetime.now()
    )


# System Metrics Fixtures
@pytest.fixture
def sample_system_metrics():
    """Create sample SystemMetrics for testing."""
    return SystemMetrics(
        cpu_usage=45.5,
        memory_usage=62.3,
        gpu_usage=78.9,
        gpu_temperature=68.5,
        total_processing_time_ms=1100,
        timestamp=datetime.now(),
        active_models=["pythaiASR", "marianmt_opus"]
    )


@pytest.fixture
def high_resource_metrics():
    """Create high resource usage SystemMetrics for testing resource management."""
    return SystemMetrics(
        cpu_usage=85.0,
        memory_usage=90.0,
        gpu_usage=95.0,
        gpu_temperature=78.0,
        total_processing_time_ms=2500,
        timestamp=datetime.now(),
        active_models=["pythaiASR", "marianmt_opus", "m2m_100"]
    )


# Configuration Fixtures
@pytest.fixture
def sample_asr_config():
    """Create sample ASRConfig for testing."""
    return ASRConfig(
        primary_model="pythaiASR",
        fallback_models=["thonburian_whisper", "faster_whisper"],
        device_preference="cuda",
        confidence_threshold=0.7,
        max_processing_time_ms=1500
    )


@pytest.fixture
def sample_mt_config():
    """Create sample MTConfig for testing."""
    return MTConfig(
        primary_model="marianmt_opus",
        fallback_models=["m2m_100", "nllb_200"],
        device_preference="cuda",
        confidence_threshold=0.8,
        max_processing_time_ms=500
    )


@pytest.fixture
def sample_audio_config():
    """Create sample AudioConfig for testing."""
    return AudioConfig(
        sample_rate=16000,
        buffer_size=4096,
        channels=1,
        device_id=None,
        noise_reduction=True,
        auto_gain_control=True
    )


@pytest.fixture
def sample_system_config():
    """Create sample SystemConfig for testing."""
    return SystemConfig(
        max_memory_usage_gb=12,
        max_gpu_temperature=75,
        processing_timeout_ms=2000,
        enable_logging=True,
        log_level="INFO",
        model_cache_size=3
    )


@pytest.fixture
def sample_ui_config():
    """Create sample UIConfig for testing."""
    return UIConfig(
        theme="light",
        font_size=12,
        show_confidence=True,
        show_processing_time=True,
        auto_scroll_history=True,
        max_history_items=100
    )


# Processing Session Fixtures
@pytest.fixture
def sample_processing_session():
    """Create sample ProcessingSession for testing."""
    return ProcessingSession(
        session_id="test_session_123",
        start_time=datetime.now(),
        language_pair="th-en"
    )


@pytest.fixture
def processing_session_with_translations(sample_processing_session, sample_translation_results):
    """Create ProcessingSession with multiple translations."""
    for translation in sample_translation_results:
        sample_processing_session.add_translation(translation)
    return sample_processing_session


# Model Metadata Fixtures
@pytest.fixture
def sample_asr_model_metadata():
    """Create sample ModelMetadata for ASR model."""
    return ModelMetadata(
        name="pythaiASR",
        version="1.0.0",
        model_type=ModelType.ASR,
        size_mb=512,
        supported_languages=["th"],
        device_requirements=[DeviceType.CUDA, DeviceType.CPU],
        model_path=Path("/tmp/pythaiASR"),
        description="Thai ASR model using PyThaiASR"
    )


@pytest.fixture
def sample_mt_model_metadata():
    """Create sample ModelMetadata for MT model."""
    return ModelMetadata(
        name="marianmt_opus",
        version="1.0.0",
        model_type=ModelType.MT,
        size_mb=300,
        supported_languages=["th", "en"],
        device_requirements=[DeviceType.CUDA, DeviceType.CPU],
        model_path=Path("/tmp/marianmt_opus"),
        description="MarianMT OPUS model for Thai-English translation"
    )


# Monitoring Mock Fixtures
@pytest.fixture(autouse=True)
def mock_monitoring_dependencies():
    """Mock monitoring dependencies that may not be available in test environment."""
    import sys
    from unittest.mock import Mock, patch
    
    # Mock psutil if not available
    if 'psutil' not in sys.modules:
        mock_psutil = Mock()
        mock_psutil.cpu_percent.return_value = 45.0
        mock_psutil.virtual_memory.return_value = Mock(
            percent=60.0, used=8*1024**3, available=4*1024**3
        )
        mock_psutil.disk_usage.return_value = Mock(percent=50.0)
        sys.modules['psutil'] = mock_psutil
    
    # Mock GPUtil if not available
    if 'GPUtil' not in sys.modules:
        mock_gputil = Mock()
        mock_gpu = Mock()
        mock_gpu.load = 0.7
        mock_gpu.memoryUsed = 2048  # MB
        mock_gpu.temperature = 65
        mock_gputil.getGPUs.return_value = [mock_gpu]
        sys.modules['GPUtil'] = mock_gputil
    
    yield


# Mock Backend Fixtures
@pytest.fixture
def mock_asr_backend():
    """Create a mock ASR backend for testing."""
    mock = Mock()
    mock.load_model.return_value = True
    mock.transcribe.return_value = ASRResult(
        text="สวัสดี",
        confidence=0.95,
        language="th",
        processing_time_ms=800,
        model_used="mock_asr"
    )
    mock.transcribe_batch.return_value = [
        ASRResult(
            text="สวัสดี",
            confidence=0.95,
            language="th",
            processing_time_ms=800,
            model_used="mock_asr"
        )
    ]
    mock.get_supported_languages.return_value = ["th", "en"]
    mock.is_model_loaded.return_value = True
    mock.unload_model.return_value = True
    mock.get_health_status.return_value = {"status": "healthy", "load_time": 1.5}
    return mock


@pytest.fixture
def mock_mt_backend():
    """Create a mock MT backend for testing."""
    mock = Mock()
    mock.load_model.return_value = True
    mock.translate.return_value = TranslationResult(
        source_text="สวัสดี",
        target_text="Hello",
        source_lang="th",
        target_lang="en",
        confidence=0.92,
        processing_time_ms=300,
        model_used="mock_mt"
    )
    mock.translate_batch.return_value = [
        TranslationResult(
            source_text="สวัสดี",
            target_text="Hello",
            source_lang="th",
            target_lang="en",
            confidence=0.92,
            processing_time_ms=300,
            model_used="mock_mt"
        )
    ]
    mock.get_supported_pairs.return_value = [("th", "en"), ("en", "th")]
    mock.is_model_loaded.return_value = True
    mock.unload_model.return_value = True
    mock.get_health_status.return_value = {"status": "healthy", "load_time": 2.1}
    return mock


@pytest.fixture
def mock_audio_processor():
    """Create a mock audio processor for testing."""
    mock = Mock()
    mock.start_capture.return_value = True
    mock.stop_capture.return_value = None
    mock.is_capturing.return_value = True
    mock.get_audio_chunk.return_value = AudioChunk(
        data=np.random.rand(1024).astype(np.float32),
        sample_rate=16000,
        timestamp=datetime.now().timestamp(),
        duration_ms=64,
        is_speech=True,
        audio_level=0.5
    )
    mock.get_audio_level.return_value = 0.5
    mock.get_available_devices.return_value = [
        {"id": "default", "name": "Default Audio Device"},
        {"id": "usb_mic", "name": "USB Microphone"}
    ]
    mock.set_device.return_value = True
    mock.get_health_status.return_value = {"status": "healthy", "device": "default"}
    return mock


@pytest.fixture
def mock_model_manager():
    """Create a mock model manager for testing."""
    mock = Mock()
    mock.load_model.return_value = True
    mock.unload_model.return_value = True
    mock.get_model.return_value = Mock()
    mock.is_model_loaded.return_value = True
    mock.get_loaded_models.return_value = ["pythaiASR", "marianmt_opus"]
    mock.get_available_models.return_value = [
        "pythaiASR", "thonburian_whisper", "faster_whisper",
        "marianmt_opus", "m2m_100", "nllb_200"
    ]
    mock.get_resource_info.return_value = {
        "cpu_usage": 45.0,
        "memory_usage": 60.0,
        "gpu_usage": 70.0
    }
    mock.get_cache_stats.return_value = {
        "cache_size": 3,
        "cache_usage": 2,
        "hit_rate": 0.85
    }
    return mock


# Temporary Directory Fixtures
@pytest.fixture
def temp_dir():
    """Create a temporary directory for testing."""
    with tempfile.TemporaryDirectory() as temp_dir:
        yield Path(temp_dir)


@pytest.fixture
def temp_config_file(temp_dir):
    """Create a temporary configuration file."""
    config_file = temp_dir / "test_config.json"
    return config_file


@pytest.fixture
def temp_model_dir(temp_dir):
    """Create a temporary model directory structure."""
    model_dir = temp_dir / "models"
    model_dir.mkdir()
    
    # Create subdirectories for different model types
    (model_dir / "asr").mkdir()
    (model_dir / "mt").mkdir()
    (model_dir / "config").mkdir()
    
    return model_dir


# Error Simulation Fixtures
@pytest.fixture
def failing_asr_backend():
    """Create a mock ASR backend that fails for testing error handling."""
    mock = Mock()
    mock.load_model.side_effect = Exception("Model loading failed")
    mock.transcribe.side_effect = Exception("Transcription failed")
    mock.is_model_loaded.return_value = False
    return mock


@pytest.fixture
def failing_mt_backend():
    """Create a mock MT backend that fails for testing error handling."""
    mock = Mock()
    mock.load_model.side_effect = Exception("Model loading failed")
    mock.translate.side_effect = Exception("Translation failed")
    mock.is_model_loaded.return_value = False
    return mock


@pytest.fixture
def timeout_asr_backend():
    """Create a mock ASR backend that times out for testing timeout handling."""
    mock = Mock()
    mock.load_model.return_value = True
    mock.transcribe.side_effect = TimeoutError("ASR processing timeout")
    mock.is_model_loaded.return_value = True
    return mock


# Performance Testing Fixtures
@pytest.fixture
def performance_test_data():
    """Create data for performance testing."""
    return {
        "audio_chunks": [
            np.random.rand(1024).astype(np.float32) for _ in range(100)
        ],
        "text_samples": [
            "สวัสดีครับ", "ขอบคุณมากครับ", "ยินดีที่ได้รู้จัก",
            "Hello there", "Thank you very much", "Nice to meet you"
        ] * 20,
        "expected_latencies": {
            "asr_max_ms": 1500,
            "mt_max_ms": 500,
            "total_max_ms": 2000
        }
    }


# Parameterized Test Data
@pytest.fixture(params=["pythaiASR", "thonburian_whisper", "faster_whisper"])
def asr_model_name(request):
    """Parameterized fixture for different ASR models."""
    return request.param


@pytest.fixture(params=["marianmt_opus", "m2m_100", "nllb_200"])
def mt_model_name(request):
    """Parameterized fixture for different MT models."""
    return request.param


@pytest.fixture(params=["cuda", "cpu", "auto"])
def device_preference(request):
    """Parameterized fixture for different device preferences."""
    return request.param


@pytest.fixture(params=[("th", "en"), ("en", "th")])
def language_pair(request):
    """Parameterized fixture for different language pairs."""
    return request.param


@pytest.fixture(params=[0.5, 0.7, 0.9])
def confidence_threshold(request):
    """Parameterized fixture for different confidence thresholds."""
    return request.param


# Integration Test Fixtures
@pytest.fixture
def integration_test_setup(temp_dir, mock_asr_backend, mock_mt_backend, mock_audio_processor):
    """Set up complete system for integration testing."""
    return {
        "temp_dir": temp_dir,
        "asr_backend": mock_asr_backend,
        "mt_backend": mock_mt_backend,
        "audio_processor": mock_audio_processor,
        "config_file": temp_dir / "integration_config.json"
    }


# Stress Test Fixtures
@pytest.fixture
def stress_test_data():
    """Create data for stress testing."""
    return {
        "concurrent_requests": 10,
        "duration_minutes": 5,
        "audio_chunks_per_second": 16,  # 16kHz / 1024 samples
        "expected_memory_limit_gb": 12,
        "expected_cpu_limit_percent": 80
    }


# Monitoring Configuration Fixtures
@pytest.fixture
def sample_monitoring_config():
    """Create sample MonitoringConfig for testing."""
    from src.config.schemas import MonitoringConfig
    return MonitoringConfig(
        enabled=True,
        log_dir=None,  # Will use default
        collection_interval_seconds=5.0,
        max_metrics_in_memory=10000,
        enable_performance_monitoring=True,
        enable_system_monitoring=True,
        enable_health_monitoring=True,
        auto_export_interval_hours=1,
        max_log_files=10
    )


@pytest.fixture
def custom_monitoring_config(temp_dir):
    """Create custom MonitoringConfig with temporary directory."""
    from src.config.schemas import MonitoringConfig
    custom_log_dir = temp_dir / "custom_monitoring_logs"
    custom_log_dir.mkdir(parents=True, exist_ok=True)
    
    return MonitoringConfig(
        enabled=True,
        log_dir=str(custom_log_dir),
        collection_interval_seconds=10.0,
        max_metrics_in_memory=5000,
        enable_performance_monitoring=False,
        enable_system_monitoring=True,
        enable_health_monitoring=True,
        auto_export_interval_hours=2,
        max_log_files=5
    )


@pytest.fixture
def disabled_monitoring_config():
    """Create disabled MonitoringConfig for testing graceful degradation."""
    from src.config.schemas import MonitoringConfig
    return MonitoringConfig(
        enabled=False,
        log_dir=None,
        collection_interval_seconds=5.0,
        max_metrics_in_memory=1000,
        enable_performance_monitoring=False,
        enable_system_monitoring=False,
        enable_health_monitoring=False,
        auto_export_interval_hours=1,
        max_log_files=5
    )


@pytest.fixture
def monitoring_config_with_temp_dir(temp_dir):
    """Create MonitoringConfig with temporary directory for testing."""
    from src.config.schemas import MonitoringConfig
    monitoring_log_dir = temp_dir / "monitoring_logs"
    monitoring_log_dir.mkdir(parents=True, exist_ok=True)
    
    return MonitoringConfig(
        enabled=True,
        log_dir=str(monitoring_log_dir),
        collection_interval_seconds=1.0,  # Fast for testing
        max_metrics_in_memory=1000,
        enable_performance_monitoring=True,
        enable_system_monitoring=True,
        enable_health_monitoring=True,
        auto_export_interval_hours=1,
        max_log_files=3
    )


@pytest.fixture
def mock_monitoring_manager():
    """Create a mock monitoring manager for testing."""
    mock = Mock()
    mock.start.return_value = None
    mock.stop.return_value = None
    mock.register_component.return_value = None
    mock.record_performance.return_value = None
    mock.get_health_report.return_value = {
        'timestamp': datetime.now().isoformat(),
        'system_metrics': {
            'cpu_percent': 45.0,
            'memory_percent': 60.0,
            'gpu_utilization': 70.0,
            'gpu_temperature': 65.0
        },
        'component_health': {},
        'performance_stats': {},
        'issues': []
    }
    
    # Mock context manager for measure_operation
    mock_context = Mock()
    mock_context.__enter__ = Mock(return_value=mock_context)
    mock_context.__exit__ = Mock(return_value=None)
    mock.measure_operation.return_value = mock_context
    
    return mock


@pytest.fixture
def failing_monitoring_manager():
    """Create a mock monitoring manager that fails for testing error handling."""
    mock = Mock()
    mock.start.side_effect = Exception("Monitoring initialization failed")
    mock.stop.side_effect = Exception("Monitoring stop failed")
    mock.register_component.side_effect = Exception("Component registration failed")
    mock.record_performance.side_effect = Exception("Performance recording failed")
    mock.get_health_report.side_effect = Exception("Health report generation failed")
    return mock


# Complete Application Configuration Fixtures
@pytest.fixture
def sample_application_config_with_monitoring(sample_monitoring_config):
    """Create complete ApplicationConfig with monitoring for testing."""
    from src.config.schemas import ApplicationConfig
    config = ApplicationConfig()
    config.monitoring = sample_monitoring_config
    return config


@pytest.fixture
def application_config_with_custom_monitoring(custom_monitoring_config):
    """Create ApplicationConfig with custom monitoring configuration."""
    from src.config.schemas import ApplicationConfig
    config = ApplicationConfig()
    config.monitoring = custom_monitoring_config
    return config


@pytest.fixture
def application_config_with_disabled_monitoring(disabled_monitoring_config):
    """Create ApplicationConfig with disabled monitoring."""
    from src.config.schemas import ApplicationConfig
    config = ApplicationConfig()
    config.monitoring = disabled_monitoring_config
    return config


@pytest.fixture
def temp_config_dir(temp_dir):
    """Create temporary configuration directory."""
    config_dir = temp_dir / "config"
    config_dir.mkdir(parents=True, exist_ok=True)
    return config_dir


@pytest.fixture
def temp_monitoring_log_dir(temp_dir):
    """Create temporary monitoring log directory."""
    log_dir = temp_dir / "monitoring_logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    return log_dir


# Configuration Management Fixtures
@pytest.fixture
def reset_config_manager():
    """Reset the global configuration manager for clean test state."""
    from src.config.manager import reset_config_manager
    reset_config_manager()
    yield
    reset_config_manager()  # Also reset after test


# Test Markers
def pytest_configure(config):
    """Configure pytest markers."""
    config.addinivalue_line(
        "markers", "unit: mark test as a unit test"
    )
    config.addinivalue_line(
        "markers", "integration: mark test as an integration test"
    )
    config.addinivalue_line(
        "markers", "performance: mark test as a performance test"
    )
    config.addinivalue_line(
        "markers", "stress: mark test as a stress test"
    )
    config.addinivalue_line(
        "markers", "slow: mark test as slow running"
    )


# Test Collection Hooks
def pytest_collection_modifyitems(config, items):
    """Modify test collection to add markers based on test names."""
    for item in items:
        # Add unit marker to all test files starting with test_
        if item.fspath.basename.startswith("test_"):
            item.add_marker(pytest.mark.unit)
        
        # Add integration marker to integration tests
        if "integration" in item.fspath.basename:
            item.add_marker(pytest.mark.integration)
        
        # Add performance marker to performance tests
        if "performance" in item.name or "benchmark" in item.name:
            item.add_marker(pytest.mark.performance)
            item.add_marker(pytest.mark.slow)
        
        # Add stress marker to stress tests
        if "stress" in item.name or "load" in item.name:
            item.add_marker(pytest.mark.stress)
            item.add_marker(pytest.mark.slow)