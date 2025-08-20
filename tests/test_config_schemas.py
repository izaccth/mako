"""Tests for configuration schemas module."""

import pytest
import json
import yaml
from pathlib import Path
from tempfile import TemporaryDirectory
from dataclasses import asdict
from typing import Dict, Any

from src.config.schemas import (
    ASRConfig,
    MTConfig,
    AudioConfig,
    GuiConfig,
    SystemConfig,
    LoggingConfig,
    ModelConfig,
    LanguageConfig,
    MonitoringConfig,
    ApplicationConfig
)


@pytest.mark.unit
class TestASRConfig:
    """Test ASRConfig dataclass."""
    
    def test_default_values(self):
        """Test default ASR configuration values."""
        config = ASRConfig()
        
        assert config.primary_model == "pythaiASR"
        assert config.fallback_models == ["thonburian_whisper", "faster_whisper"]
        assert config.device_preference == "cuda"
        assert config.confidence_threshold == 0.7
        assert config.timeout_ms == 1500
        assert config.sample_rate == 16000
        assert config.chunk_duration_ms == 1000
        assert config.enable_vad is True
        assert config.vad_threshold == 0.5
    
    def test_custom_values(self):
        """Test custom ASR configuration values."""
        config = ASRConfig(
            primary_model="whisper",
            device_preference="cpu",
            confidence_threshold=0.8,
            enable_vad=False
        )
        
        assert config.primary_model == "whisper"
        assert config.device_preference == "cpu"
        assert config.confidence_threshold == 0.8
        assert config.enable_vad is False


@pytest.mark.unit
class TestMTConfig:
    """Test MTConfig dataclass."""
    
    def test_default_values(self):
        """Test default MT configuration values."""
        config = MTConfig()
        
        assert config.primary_model == "marianmt_opus"
        assert config.fallback_models == ["m2m_100", "nllb_200"]
        assert config.device_preference == "cuda"
        assert config.confidence_threshold == 0.8
        assert config.timeout_ms == 500
        assert config.enable_alternatives is True
        assert config.max_alternatives == 3
        assert config.batch_size == 1
    
    def test_custom_values(self):
        """Test custom MT configuration values."""
        config = MTConfig(
            primary_model="nllb_200",
            batch_size=4,
            enable_alternatives=False
        )
        
        assert config.primary_model == "nllb_200"
        assert config.batch_size == 4
        assert config.enable_alternatives is False


@pytest.mark.unit
class TestAudioConfig:
    """Test AudioConfig dataclass."""
    
    def test_default_values(self):
        """Test default audio configuration values."""
        config = AudioConfig()
        
        assert config.sample_rate == 16000
        assert config.channels == 1
        assert config.bit_depth == 16
        assert config.buffer_size == 4096
        assert config.device_id is None
        assert config.input_gain == 1.0
        assert config.noise_reduction is True
        assert config.auto_gain_control is True
        assert config.echo_cancellation is False
    
    def test_custom_values(self):
        """Test custom audio configuration values."""
        config = AudioConfig(
            sample_rate=44100,
            channels=2,
            device_id="default",
            input_gain=1.5
        )
        
        assert config.sample_rate == 44100
        assert config.channels == 2
        assert config.device_id == "default"
        assert config.input_gain == 1.5


@pytest.mark.unit
class TestGuiConfig:
    """Test GuiConfig dataclass."""
    
    def test_default_values(self):
        """Test default GUI configuration values."""
        config = GuiConfig()
        
        assert config.theme == "light"
        assert config.font_size == 12
        assert config.window_width == 800
        assert config.window_height == 600
        assert config.always_on_top is False
        assert config.minimize_to_tray is True
        assert config.show_confidence_scores is True
        assert config.show_processing_time is False
        assert config.auto_scroll_history is True
        assert config.max_history_items == 100


@pytest.mark.unit
class TestSystemConfig:
    """Test SystemConfig dataclass."""
    
    def test_default_values(self):
        """Test default system configuration values."""
        config = SystemConfig()
        
        assert config.max_memory_usage_gb == 12
        assert config.max_gpu_temperature == 75
        assert config.processing_timeout_ms == 2000
        assert config.enable_gpu_acceleration is True
        assert config.thread_pool_size == 8
        assert config.model_cache_size_gb == 8
        assert config.enable_performance_monitoring is True
        assert config.garbage_collection_interval == 300


@pytest.mark.unit
class TestLoggingConfig:
    """Test LoggingConfig dataclass."""
    
    def test_default_values(self):
        """Test default logging configuration values."""
        config = LoggingConfig()
        
        assert config.log_level == "INFO"
        assert config.log_dir is None
        assert config.enable_file_logging is True
        assert config.enable_console_logging is True
        assert config.enable_performance_logging is True
        assert config.max_log_file_size_mb == 10
        assert config.max_log_files == 5
        assert config.log_format == "detailed"


@pytest.mark.unit
class TestModelConfig:
    """Test ModelConfig dataclass."""
    
    def test_default_values(self):
        """Test default model configuration values."""
        config = ModelConfig()
        
        assert config.model_cache_dir is None
        assert config.auto_download_models is True
        assert config.verify_model_integrity is True
        assert config.enable_model_updates is True
        assert config.model_update_check_interval == 86400
        assert config.compression_enabled is True
        assert config.cleanup_old_models is True


@pytest.mark.unit
class TestLanguageConfig:
    """Test LanguageConfig dataclass."""
    
    def test_default_values(self):
        """Test default language configuration values."""
        config = LanguageConfig()
        
        assert config.default_source_language == "th"
        assert config.default_target_language == "en"
        assert config.supported_pairs == [("th", "en"), ("en", "th")]
        assert config.auto_detect_language is False
        assert config.language_detection_threshold == 0.8


@pytest.mark.unit
class TestMonitoringConfig:
    """Test MonitoringConfig dataclass."""
    
    def test_default_values(self):
        """Test default monitoring configuration values."""
        config = MonitoringConfig()
        
        assert config.enabled is True
        assert config.log_dir is None
        assert config.collection_interval_seconds == 5.0
        assert config.max_metrics_in_memory == 10000
        assert config.enable_performance_monitoring is True
        assert config.enable_system_monitoring is True
        assert config.enable_health_monitoring is True
        assert config.auto_export_interval_hours == 1
        assert config.max_log_files == 10
    
    def test_validation_success(self):
        """Test successful monitoring configuration validation."""
        config = MonitoringConfig(
            collection_interval_seconds=1.0,
            max_metrics_in_memory=1000,
            auto_export_interval_hours=2,
            max_log_files=5
        )
        
        # Should not raise any exception
        assert config.collection_interval_seconds == 1.0
    
    def test_validation_negative_interval(self):
        """Test validation with negative collection interval."""
        with pytest.raises(ValueError, match="Collection interval must be positive"):
            MonitoringConfig(collection_interval_seconds=-1.0)
    
    def test_validation_zero_metrics(self):
        """Test validation with zero max metrics."""
        with pytest.raises(ValueError, match="Max metrics in memory must be positive"):
            MonitoringConfig(max_metrics_in_memory=0)
    
    def test_validation_negative_export_interval(self):
        """Test validation with negative export interval."""
        with pytest.raises(ValueError, match="Auto export interval must be positive"):
            MonitoringConfig(auto_export_interval_hours=-1)
    
    def test_validation_zero_log_files(self):
        """Test validation with zero max log files."""
        with pytest.raises(ValueError, match="Max log files must be positive"):
            MonitoringConfig(max_log_files=0)
    
    def test_validation_invalid_log_dir(self):
        """Test validation with invalid log directory."""
        with pytest.raises(ValueError, match="Invalid log directory path format"):
            MonitoringConfig(log_dir="\x00invalid")
    
    def test_validation_valid_log_dir(self):
        """Test validation with valid log directory."""
        config = MonitoringConfig(log_dir="/tmp/logs")
        assert config.log_dir == "/tmp/logs"
        
        config = MonitoringConfig(log_dir="relative/path")
        assert config.log_dir == "relative/path"


@pytest.mark.unit
class TestApplicationConfig:
    """Test ApplicationConfig dataclass."""
    
    def test_default_initialization(self):
        """Test default application configuration initialization."""
        config = ApplicationConfig()
        
        assert isinstance(config.asr, ASRConfig)
        assert isinstance(config.mt, MTConfig)
        assert isinstance(config.audio, AudioConfig)
        assert isinstance(config.gui, GuiConfig)
        assert isinstance(config.system, SystemConfig)
        assert isinstance(config.logging, LoggingConfig)
        assert isinstance(config.model, ModelConfig)
        assert isinstance(config.language, LanguageConfig)
        assert isinstance(config.monitoring, MonitoringConfig)
        
        assert config.version == "0.1.0"
        assert config.config_version == "1.0"
        assert config.last_updated is None
    
    def test_to_dict(self):
        """Test converting configuration to dictionary."""
        config = ApplicationConfig()
        config_dict = config.to_dict()
        
        assert isinstance(config_dict, dict)
        assert "asr" in config_dict
        assert "mt" in config_dict
        assert "audio" in config_dict
        assert "gui" in config_dict
        assert "system" in config_dict
        assert "logging" in config_dict
        assert "model" in config_dict
        assert "language" in config_dict
        assert "monitoring" in config_dict
        assert "version" in config_dict
        
        # Check nested structure
        assert isinstance(config_dict["asr"], dict)
        assert "primary_model" in config_dict["asr"]
        
        # Check tuple conversion to list
        assert isinstance(config_dict["language"]["supported_pairs"], list)
        assert config_dict["language"]["supported_pairs"] == [["th", "en"], ["en", "th"]]
    
    def test_from_dict(self):
        """Test creating configuration from dictionary."""
        config_dict = {
            "asr": {
                "primary_model": "whisper",
                "confidence_threshold": 0.9
            },
            "mt": {
                "batch_size": 4
            },
            "language": {
                "supported_pairs": [["en", "fr"], ["fr", "en"]]
            },
            "version": "0.2.0"
        }
        
        config = ApplicationConfig.from_dict(config_dict)
        
        assert config.asr.primary_model == "whisper"
        assert config.asr.confidence_threshold == 0.9
        assert config.mt.batch_size == 4
        assert config.language.supported_pairs == [("en", "fr"), ("fr", "en")]
        assert config.version == "0.2.0"
    
    def test_save_to_json_file(self):
        """Test saving configuration to JSON file."""
        config = ApplicationConfig()
        config.asr.primary_model = "test_model"
        
        with TemporaryDirectory() as temp_dir:
            file_path = Path(temp_dir) / "config.json"
            config.save_to_file(file_path)
            
            assert file_path.exists()
            
            # Verify content
            with open(file_path, 'r') as f:
                saved_data = json.load(f)
            
            assert saved_data["asr"]["primary_model"] == "test_model"
    
    def test_save_to_yaml_file(self):
        """Test saving configuration to YAML file."""
        config = ApplicationConfig()
        config.asr.primary_model = "test_model"
        
        with TemporaryDirectory() as temp_dir:
            file_path = Path(temp_dir) / "config.yaml"
            config.save_to_file(file_path)
            
            assert file_path.exists()
            
            # Verify content
            with open(file_path, 'r') as f:
                saved_data = yaml.safe_load(f)
            
            assert saved_data["asr"]["primary_model"] == "test_model"
    
    def test_load_from_json_file(self):
        """Test loading configuration from JSON file."""
        config_data = {
            "asr": {"primary_model": "loaded_model"},
            "version": "0.3.0"
        }
        
        with TemporaryDirectory() as temp_dir:
            file_path = Path(temp_dir) / "config.json"
            
            with open(file_path, 'w') as f:
                json.dump(config_data, f)
            
            config = ApplicationConfig.load_from_file(file_path)
            
            assert config.asr.primary_model == "loaded_model"
            assert config.version == "0.3.0"
    
    def test_load_from_yaml_file(self):
        """Test loading configuration from YAML file."""
        config_data = {
            "asr": {"primary_model": "loaded_model"},
            "version": "0.3.0"
        }
        
        with TemporaryDirectory() as temp_dir:
            file_path = Path(temp_dir) / "config.yml"
            
            with open(file_path, 'w') as f:
                yaml.dump(config_data, f)
            
            config = ApplicationConfig.load_from_file(file_path)
            
            assert config.asr.primary_model == "loaded_model"
            assert config.version == "0.3.0"
    
    def test_load_from_nonexistent_file(self):
        """Test loading configuration from non-existent file returns default."""
        with TemporaryDirectory() as temp_dir:
            file_path = Path(temp_dir) / "nonexistent.json"
            config = ApplicationConfig.load_from_file(file_path)
            
            # Should return default configuration
            assert isinstance(config, ApplicationConfig)
            assert config.asr.primary_model == "pythaiASR"  # Default value
    
    def test_validate_success(self):
        """Test successful configuration validation."""
        config = ApplicationConfig()
        errors = config.validate()
        
        assert isinstance(errors, list)
        assert len(errors) == 0  # No validation errors
    
    def test_validate_asr_confidence_threshold(self):
        """Test validation of ASR confidence threshold."""
        config = ApplicationConfig()
        config.asr.confidence_threshold = 1.5  # Invalid: > 1
        
        errors = config.validate()
        
        assert len(errors) > 0
        assert any("ASR confidence threshold must be between 0 and 1" in error for error in errors)
    
    def test_validate_negative_timeout(self):
        """Test validation of negative timeout values."""
        config = ApplicationConfig()
        config.asr.timeout_ms = -100
        config.mt.timeout_ms = -50
        
        errors = config.validate()
        
        assert any("ASR timeout must be positive" in error for error in errors)
        assert any("MT timeout must be positive" in error for error in errors)
    
    def test_validate_audio_channels(self):
        """Test validation of audio channels."""
        config = ApplicationConfig()
        config.audio.channels = 3  # Invalid: not 1 or 2
        
        errors = config.validate()
        
        assert any("Audio channels must be 1 (mono) or 2 (stereo)" in error for error in errors)
    
    def test_validate_system_memory(self):
        """Test validation of system memory settings."""
        config = ApplicationConfig()
        config.system.max_memory_usage_gb = -5
        config.system.max_gpu_temperature = 150  # Invalid: > 100
        
        errors = config.validate()
        
        assert any("Max memory usage must be positive" in error for error in errors)
        assert any("Max GPU temperature must be between 1 and 100" in error for error in errors)
    
    def test_validate_language_settings(self):
        """Test validation of language settings."""
        config = ApplicationConfig()
        config.language.default_source_language = "invalid"
        config.language.default_target_language = "also_invalid"
        
        errors = config.validate()
        
        assert any("Default source language must be one of" in error for error in errors)
        assert any("Default target language must be one of" in error for error in errors)
    
    def test_validate_monitoring_config(self):
        """Test validation of monitoring configuration."""
        config = ApplicationConfig()
        config.monitoring.collection_interval_seconds = -1.0
        config.monitoring.max_metrics_in_memory = 0
        
        errors = config.validate()
        
        assert any("Collection interval must be positive" in error for error in errors)
        assert any("Max metrics in memory must be positive" in error for error in errors)
    
    def test_get_model_paths(self):
        """Test getting model storage paths."""
        config = ApplicationConfig()
        paths = config.get_model_paths()
        
        assert isinstance(paths, dict)
        assert "asr" in paths
        assert "mt" in paths
        assert "config" in paths
        
        assert isinstance(paths["asr"], Path)
        assert isinstance(paths["mt"], Path)
        assert isinstance(paths["config"], Path)
    
    def test_get_model_paths_custom_dir(self):
        """Test getting model paths with custom directory."""
        config = ApplicationConfig()
        config.model.model_cache_dir = "/custom/path"
        
        paths = config.get_model_paths()
        
        assert str(paths["asr"]).startswith("/custom/path")
        assert str(paths["mt"]).startswith("/custom/path")
        assert str(paths["config"]).startswith("/custom/path")
    
    def test_get_log_dir_default(self):
        """Test getting default log directory."""
        config = ApplicationConfig()
        log_dir = config.get_log_dir()
        
        assert isinstance(log_dir, Path)
        assert "interpretation_logs" in str(log_dir)
    
    def test_get_log_dir_custom(self):
        """Test getting custom log directory."""
        config = ApplicationConfig()
        config.logging.log_dir = "/custom/logs"
        
        log_dir = config.get_log_dir()
        
        assert str(log_dir) == "/custom/logs"


@pytest.mark.integration
class TestConfigurationSerialization:
    """Integration tests for configuration serialization."""
    
    def test_round_trip_json(self):
        """Test JSON serialization round trip."""
        original_config = ApplicationConfig()
        original_config.asr.primary_model = "test_model"
        original_config.mt.batch_size = 8
        original_config.language.supported_pairs = [("en", "fr"), ("de", "es")]
        
        with TemporaryDirectory() as temp_dir:
            file_path = Path(temp_dir) / "test_config.json"
            
            # Save and load
            original_config.save_to_file(file_path)
            loaded_config = ApplicationConfig.load_from_file(file_path)
            
            # Verify data integrity
            assert loaded_config.asr.primary_model == "test_model"
            assert loaded_config.mt.batch_size == 8
            assert loaded_config.language.supported_pairs == [("en", "fr"), ("de", "es")]
    
    def test_round_trip_yaml(self):
        """Test YAML serialization round trip."""
        original_config = ApplicationConfig()
        original_config.asr.primary_model = "test_model"
        original_config.mt.batch_size = 8
        original_config.language.supported_pairs = [("en", "fr"), ("de", "es")]
        
        with TemporaryDirectory() as temp_dir:
            file_path = Path(temp_dir) / "test_config.yaml"
            
            # Save and load
            original_config.save_to_file(file_path)
            loaded_config = ApplicationConfig.load_from_file(file_path)
            
            # Verify data integrity
            assert loaded_config.asr.primary_model == "test_model"
            assert loaded_config.mt.batch_size == 8
            assert loaded_config.language.supported_pairs == [("en", "fr"), ("de", "es")]
    
    def test_partial_configuration_loading(self):
        """Test loading partial configuration data."""
        partial_data = {
            "asr": {
                "primary_model": "partial_model"
            },
            "version": "0.5.0"
        }
        
        with TemporaryDirectory() as temp_dir:
            file_path = Path(temp_dir) / "partial_config.json"
            
            with open(file_path, 'w') as f:
                json.dump(partial_data, f)
            
            config = ApplicationConfig.load_from_file(file_path)
            
            # Should have partial data
            assert config.asr.primary_model == "partial_model"
            assert config.version == "0.5.0"
            
            # Should have defaults for missing data
            assert config.mt.primary_model == "marianmt_opus"  # Default
            assert config.audio.sample_rate == 16000  # Default