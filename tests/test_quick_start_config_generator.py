"""
Unit tests for Quick Start Configuration Generator

Tests configuration generation functionality with different hardware profiles.
"""

import pytest
import tempfile
import os
from unittest.mock import Mock, patch, mock_open
from pathlib import Path

from scripts.quick_start.config_generator import (
    QuickConfigGenerator,
    ConfigTemplate,
    ConfigGenerationOptions,
    ConfigGenerationError,
    ConfigTemplates,
    generate_quick_config,
    write_quick_config,
    get_recommended_template
)
from scripts.quick_start.system_detector import SystemInfo, OSInfo, HardwareInfo, ResourceInfo, DependencyStatus
from scripts.quick_start.environment_setup import DirectoryStructure
from scripts.quick_start.dependency_installer import InstallationProgress


@pytest.fixture
def mock_system_info_low():
    """Create mock system info for low-resource system"""
    return SystemInfo(
        os_info=OSInfo(
            platform="linux",
            distribution="ubuntu",
            version="22.04",
            package_manager="apt",
            architecture="x86_64"
        ),
        hardware_info=HardwareInfo(
            cpu_cores=2,
            cpu_frequency_mhz=1800.0,
            memory_gb=2.0,
            gpu_available=False,
            gpu_memory_gb=None,
            gpu_vendor=None,
            storage_gb=50.0,
            architecture="x86_64"
        ),
        resource_info=ResourceInfo(
            recommended_mode="minimal",
            max_memory_usage_gb=0.8,
            enable_gpu=False,
            model_cache_size_gb=0.5,
            concurrent_processing=False,
            performance_tier="low"
        ),
        dependency_status=DependencyStatus(
            python_version="3.11.5",
            python_compatible=True,
            uv_available=True,
            git_available=True,
            audio_system_available=True,
            gui_system_available=True,
            missing_system_packages=[]
        )
    )


@pytest.fixture
def mock_system_info_standard():
    """Create mock system info for standard system"""
    return SystemInfo(
        os_info=OSInfo(
            platform="linux",
            distribution="ubuntu",
            version="22.04",
            package_manager="apt",
            architecture="x86_64"
        ),
        hardware_info=HardwareInfo(
            cpu_cores=4,
            cpu_frequency_mhz=2400.0,
            memory_gb=8.0,
            gpu_available=False,
            gpu_memory_gb=None,
            gpu_vendor=None,
            storage_gb=100.0,
            architecture="x86_64"
        ),
        resource_info=ResourceInfo(
            recommended_mode="standard",
            max_memory_usage_gb=3.2,
            enable_gpu=False,
            model_cache_size_gb=2.0,
            concurrent_processing=True,
            performance_tier="medium"
        ),
        dependency_status=DependencyStatus(
            python_version="3.11.5",
            python_compatible=True,
            uv_available=True,
            git_available=True,
            audio_system_available=True,
            gui_system_available=True,
            missing_system_packages=[]
        )
    )


@pytest.fixture
def mock_system_info_gpu():
    """Create mock system info for GPU system"""
    return SystemInfo(
        os_info=OSInfo(
            platform="linux",
            distribution="ubuntu",
            version="22.04",
            package_manager="apt",
            architecture="x86_64"
        ),
        hardware_info=HardwareInfo(
            cpu_cores=8,
            cpu_frequency_mhz=3200.0,
            memory_gb=16.0,
            gpu_available=True,
            gpu_memory_gb=8.0,
            gpu_vendor="nvidia",
            storage_gb=500.0,
            architecture="x86_64"
        ),
        resource_info=ResourceInfo(
            recommended_mode="performance",
            max_memory_usage_gb=6.4,
            enable_gpu=True,
            model_cache_size_gb=4.0,
            concurrent_processing=True,
            performance_tier="high"
        ),
        dependency_status=DependencyStatus(
            python_version="3.11.5",
            python_compatible=True,
            uv_available=True,
            git_available=True,
            audio_system_available=True,
            gui_system_available=True,
            missing_system_packages=[]
        )
    )


@pytest.fixture
def mock_directory_structure():
    """Create mock directory structure"""
    return DirectoryStructure(
        install_dir="/test/install",
        venv_dir="/test/install/venv",
        config_dir="/test/install/config",
        cache_dir="/test/install/cache",
        log_dir="/test/install/logs",
        models_dir="/test/install/cache/models",
        temp_dir="/test/install/temp"
    )


@pytest.fixture
def mock_progress_callback():
    """Create mock progress callback"""
    return Mock()


class TestConfigTemplate:
    """Test ConfigTemplate class"""
    
    def test_config_template_creation(self):
        """Test ConfigTemplate creation"""
        template = ConfigTemplate(
            name="test",
            description="Test template",
            config_data={"test": "value"},
            hardware_requirements={"min_memory_gb": 2.0},
            recommended_for=["testing"]
        )
        
        assert template.name == "test"
        assert template.description == "Test template"
        assert template.config_data == {"test": "value"}
        assert template.hardware_requirements == {"min_memory_gb": 2.0}
        assert template.recommended_for == ["testing"]


class TestConfigGenerationOptions:
    """Test ConfigGenerationOptions class"""
    
    def test_default_options(self):
        """Test default configuration options"""
        options = ConfigGenerationOptions()
        
        assert options.template_type == "auto"
        assert options.enable_gpu is None
        assert options.memory_limit_gb is None
        assert options.enable_monitoring is True
        assert options.log_level == "INFO"
        assert options.language_pair == ("th", "en")
        assert options.enable_fallbacks is True
        assert options.performance_mode == "balanced"
    
    def test_custom_options(self):
        """Test custom configuration options"""
        options = ConfigGenerationOptions(
            template_type="gpu",
            enable_gpu=True,
            memory_limit_gb=8.0,
            enable_monitoring=False,
            log_level="DEBUG",
            language_pair=("en", "th"),
            performance_mode="performance"
        )
        
        assert options.template_type == "gpu"
        assert options.enable_gpu is True
        assert options.memory_limit_gb == 8.0
        assert options.enable_monitoring is False
        assert options.log_level == "DEBUG"
        assert options.language_pair == ("en", "th")
        assert options.performance_mode == "performance"


class TestQuickConfigGenerator:
    """Test QuickConfigGenerator class"""
    
    def test_init(self, mock_system_info_standard, mock_progress_callback):
        """Test QuickConfigGenerator initialization"""
        generator = QuickConfigGenerator(mock_system_info_standard, mock_progress_callback)
        
        assert generator.system_info == mock_system_info_standard
        assert generator.progress_callback == mock_progress_callback
        assert len(generator.templates) == 4  # minimal, standard, gpu, low_resource
    
    def test_template_initialization(self, mock_system_info_standard):
        """Test template initialization"""
        generator = QuickConfigGenerator(mock_system_info_standard)
        
        templates = generator.templates
        assert "minimal" in templates
        assert "standard" in templates
        assert "gpu" in templates
        assert "low_resource" in templates
        
        # Check template properties
        minimal = templates["minimal"]
        assert minimal.name == "minimal"
        assert "minimal" in minimal.description.lower()
        assert minimal.hardware_requirements["gpu_required"] is False
        
        gpu = templates["gpu"]
        assert gpu.name == "gpu"
        assert "gpu" in gpu.description.lower()
        assert gpu.hardware_requirements["gpu_required"] is True
    
    def test_select_template_auto_low_resource(self, mock_system_info_low):
        """Test automatic template selection for low-resource system"""
        generator = QuickConfigGenerator(mock_system_info_low)
        options = ConfigGenerationOptions(template_type="auto")
        
        template = generator._select_template(options)
        
        assert template.name == "low_resource"
    
    def test_select_template_auto_standard(self, mock_system_info_standard):
        """Test automatic template selection for standard system"""
        generator = QuickConfigGenerator(mock_system_info_standard)
        options = ConfigGenerationOptions(template_type="auto")
        
        template = generator._select_template(options)
        
        assert template.name == "standard"
    
    def test_select_template_auto_gpu(self, mock_system_info_gpu):
        """Test automatic template selection for GPU system"""
        generator = QuickConfigGenerator(mock_system_info_gpu)
        options = ConfigGenerationOptions(template_type="auto")
        
        template = generator._select_template(options)
        
        assert template.name == "gpu"
    
    def test_select_template_explicit(self, mock_system_info_standard):
        """Test explicit template selection"""
        generator = QuickConfigGenerator(mock_system_info_standard)
        options = ConfigGenerationOptions(template_type="minimal")
        
        template = generator._select_template(options)
        
        assert template.name == "minimal"
    
    def test_select_template_invalid(self, mock_system_info_standard):
        """Test invalid template selection"""
        generator = QuickConfigGenerator(mock_system_info_standard)
        options = ConfigGenerationOptions(template_type="invalid")
        
        with pytest.raises(ConfigGenerationError, match="Unknown template type"):
            generator._select_template(options)
    
    def test_optimize_for_hardware_memory(self, mock_system_info_standard):
        """Test hardware optimization for memory"""
        generator = QuickConfigGenerator(mock_system_info_standard)
        config = {"system": {"max_memory_usage_gb": 10}}
        options = ConfigGenerationOptions(memory_limit_gb=4.0)
        
        optimized = generator._optimize_for_hardware(config, options)
        
        assert optimized["system"]["max_memory_usage_gb"] == 4
    
    def test_optimize_for_hardware_gpu_enabled(self, mock_system_info_gpu):
        """Test hardware optimization with GPU enabled"""
        generator = QuickConfigGenerator(mock_system_info_gpu)
        config = {
            "asr": {"device_preference": "cpu"},
            "mt": {"device_preference": "cpu"},
            "system": {"enable_gpu_acceleration": False}
        }
        options = ConfigGenerationOptions(enable_gpu=True)
        
        optimized = generator._optimize_for_hardware(config, options)
        
        assert optimized["asr"]["device_preference"] == "cuda"
        assert optimized["mt"]["device_preference"] == "cuda"
        assert optimized["system"]["enable_gpu_acceleration"] is True
    
    def test_optimize_for_hardware_gpu_disabled(self, mock_system_info_gpu):
        """Test hardware optimization with GPU disabled"""
        generator = QuickConfigGenerator(mock_system_info_gpu)
        config = {
            "asr": {"device_preference": "cuda"},
            "mt": {"device_preference": "cuda"},
            "system": {"enable_gpu_acceleration": True}
        }
        options = ConfigGenerationOptions(enable_gpu=False)
        
        optimized = generator._optimize_for_hardware(config, options)
        
        assert optimized["asr"]["device_preference"] == "cpu"
        assert optimized["mt"]["device_preference"] == "cpu"
        assert optimized["system"]["enable_gpu_acceleration"] is False
    
    def test_optimize_for_hardware_performance_mode(self, mock_system_info_standard):
        """Test hardware optimization with performance modes"""
        generator = QuickConfigGenerator(mock_system_info_standard)
        
        # Test minimal performance mode
        config_minimal = {
            "asr": {"timeout_ms": 1000},
            "mt": {"timeout_ms": 500, "batch_size": 1},
            "system": {"processing_timeout_ms": 2000},
            "monitoring": {"enabled": True}
        }
        options = ConfigGenerationOptions(performance_mode="minimal")
        optimized = generator._optimize_for_hardware(config_minimal, options)
        
        assert optimized["asr"]["timeout_ms"] == 2000  # doubled
        assert optimized["mt"]["timeout_ms"] == 1000  # doubled
        assert optimized["monitoring"]["enabled"] is False
        
        # Test performance mode with fresh config
        config_performance = {
            "asr": {"timeout_ms": 1000},
            "mt": {"timeout_ms": 500, "batch_size": 1},
            "system": {"processing_timeout_ms": 2000},
            "monitoring": {"enabled": True}
        }
        options = ConfigGenerationOptions(performance_mode="performance")
        optimized = generator._optimize_for_hardware(config_performance, options)
        
        assert optimized["asr"]["timeout_ms"] == 500  # halved
        assert optimized["mt"]["timeout_ms"] == 250  # halved
        assert optimized["mt"]["batch_size"] == 2  # doubled
    
    def test_configure_paths(self, mock_system_info_standard, mock_directory_structure):
        """Test path configuration"""
        generator = QuickConfigGenerator(mock_system_info_standard)
        config = {
            "model": {"model_cache_dir": None},
            "logging": {"log_dir": None, "log_level": "INFO"},
            "monitoring": {"log_dir": None},
            "language": {"default_source_language": "en", "default_target_language": "th"}
        }
        options = ConfigGenerationOptions(
            language_pair=("th", "en"),
            log_level="DEBUG"
        )
        
        configured = generator._configure_paths(config, mock_directory_structure, options)
        
        assert configured["model"]["model_cache_dir"] == mock_directory_structure.models_dir
        assert configured["logging"]["log_dir"] == mock_directory_structure.log_dir
        assert configured["logging"]["log_level"] == "DEBUG"
        assert configured["language"]["default_source_language"] == "th"
        assert configured["language"]["default_target_language"] == "en"
    
    def test_configure_paths_custom(self, mock_system_info_standard, mock_directory_structure):
        """Test path configuration with custom paths"""
        generator = QuickConfigGenerator(mock_system_info_standard)
        config = {
            "model": {"model_cache_dir": None},
            "logging": {"log_dir": None},
            "monitoring": {"log_dir": None}
        }
        options = ConfigGenerationOptions(
            custom_paths={
                "model_cache": "/custom/models",
                "log_dir": "/custom/logs"
            }
        )
        
        configured = generator._configure_paths(config, mock_directory_structure, options)
        
        assert configured["model"]["model_cache_dir"] == "/custom/models"
        assert configured["logging"]["log_dir"] == "/custom/logs"
    
    def test_validate_config_valid(self, mock_system_info_standard):
        """Test configuration validation with valid config"""
        generator = QuickConfigGenerator(mock_system_info_standard)
        config = {
            "audio": {},
            "asr": {"confidence_threshold": 0.7},
            "mt": {"confidence_threshold": 0.8},
            "gui": {},
            "system": {"max_memory_usage_gb": 4, "thread_pool_size": 2},
            "logging": {},
            "model": {"model_cache_dir": "/test/models"},
            "language": {},
            "monitoring": {}
        }
        
        assert generator._validate_config(config) is True
    
    def test_validate_config_invalid_structure(self, mock_system_info_standard):
        """Test configuration validation with invalid structure"""
        generator = QuickConfigGenerator(mock_system_info_standard)
        config = {"audio": {}}  # Missing required sections
        
        assert generator._validate_config(config) is False
    
    def test_validate_config_invalid_values(self, mock_system_info_standard):
        """Test configuration validation with invalid values"""
        generator = QuickConfigGenerator(mock_system_info_standard)
        config = {
            "audio": {},
            "asr": {"confidence_threshold": 1.5},  # Invalid threshold
            "mt": {"confidence_threshold": 0.8},
            "gui": {},
            "system": {"max_memory_usage_gb": -1, "thread_pool_size": 2},  # Invalid memory
            "logging": {},
            "model": {"model_cache_dir": "/test/models"},
            "language": {},
            "monitoring": {}
        }
        
        assert generator._validate_config(config) is False
    
    def test_generate_config_success(self, mock_system_info_standard, mock_directory_structure, mock_progress_callback):
        """Test successful configuration generation"""
        generator = QuickConfigGenerator(mock_system_info_standard, mock_progress_callback)
        options = ConfigGenerationOptions(template_type="standard")
        
        config = generator.generate_config(mock_directory_structure, options)
        
        assert isinstance(config, dict)
        assert "audio" in config
        assert "asr" in config
        assert "mt" in config
        assert config["model"]["model_cache_dir"] == mock_directory_structure.models_dir
        
        # Verify progress reporting (should be called at least 4 times)
        assert mock_progress_callback.call_count >= 4
    
    def test_generate_config_validation_failure(self, mock_system_info_standard, mock_directory_structure):
        """Test configuration generation with validation failure"""
        generator = QuickConfigGenerator(mock_system_info_standard)
        
        # Mock validation to fail
        with patch.object(generator, '_validate_config', return_value=False):
            with pytest.raises(ConfigGenerationError, match="Generated configuration failed validation"):
                generator.generate_config(mock_directory_structure)
    
    @patch('builtins.open', new_callable=mock_open)
    @patch('yaml.dump')
    @patch('pathlib.Path.mkdir')
    def test_write_config_yaml(self, mock_mkdir, mock_yaml_dump, mock_file, mock_system_info_standard):
        """Test writing configuration to YAML file"""
        generator = QuickConfigGenerator(mock_system_info_standard)
        config = {"test": "value"}
        
        result = generator.write_config(config, "/test/config.yaml", "yaml")
        
        assert result is True
        mock_file.assert_called_once_with(Path("/test/config.yaml"), 'w')
        mock_yaml_dump.assert_called_once()
    
    @patch('builtins.open', new_callable=mock_open)
    @patch('json.dump')
    @patch('pathlib.Path.mkdir')
    def test_write_config_json(self, mock_mkdir, mock_json_dump, mock_file, mock_system_info_standard):
        """Test writing configuration to JSON file"""
        generator = QuickConfigGenerator(mock_system_info_standard)
        config = {"test": "value"}
        
        result = generator.write_config(config, "/test/config.json", "json")
        
        assert result is True
        mock_file.assert_called_once_with(Path("/test/config.json"), 'w')
        mock_json_dump.assert_called_once()
    
    @patch('builtins.open', side_effect=OSError("Permission denied"))
    def test_write_config_failure(self, mock_file, mock_system_info_standard):
        """Test configuration writing failure"""
        generator = QuickConfigGenerator(mock_system_info_standard)
        config = {"test": "value"}
        
        result = generator.write_config(config, "/test/config.yaml")
        
        assert result is False
    
    def test_get_available_templates(self, mock_system_info_standard):
        """Test getting available templates"""
        generator = QuickConfigGenerator(mock_system_info_standard)
        
        templates = generator.get_available_templates()
        
        assert len(templates) == 4
        template_names = [t.name for t in templates]
        assert "minimal" in template_names
        assert "standard" in template_names
        assert "gpu" in template_names
        assert "low_resource" in template_names
    
    def test_get_recommended_template(self, mock_system_info_gpu):
        """Test getting recommended template"""
        generator = QuickConfigGenerator(mock_system_info_gpu)
        
        template = generator.get_recommended_template()
        
        assert template.name == "gpu"
    
    def test_report_progress(self, mock_system_info_standard, mock_progress_callback):
        """Test progress reporting"""
        generator = QuickConfigGenerator(mock_system_info_standard, mock_progress_callback)
        
        generator._report_progress("Test step", 2, 5)
        
        mock_progress_callback.assert_called_once()
        call_args = mock_progress_callback.call_args[0][0]
        assert call_args.current_step == "Test step"
        assert call_args.completed_steps == 2
        assert call_args.total_steps == 5
        assert call_args.progress_percent == 40.0


class TestConfigTemplates:
    """Test ConfigTemplates static class"""
    
    def test_minimal_config(self):
        """Test minimal configuration template"""
        config = ConfigTemplates.minimal_config()
        
        assert isinstance(config, dict)
        assert config["system"]["max_memory_usage_gb"] == 2
        assert config["asr"]["device_preference"] == "cpu"
        assert config["monitoring"]["enabled"] is False
    
    def test_standard_config(self):
        """Test standard configuration template"""
        config = ConfigTemplates.standard_config()
        
        assert isinstance(config, dict)
        assert config["system"]["max_memory_usage_gb"] == 4
        assert config["asr"]["device_preference"] == "auto"
        assert config["monitoring"]["enabled"] is True
    
    def test_gpu_config(self):
        """Test GPU configuration template"""
        config = ConfigTemplates.gpu_config()
        
        assert isinstance(config, dict)
        assert config["system"]["max_memory_usage_gb"] == 8
        assert config["asr"]["device_preference"] == "cuda"
        assert config["mt"]["device_preference"] == "cuda"
    
    def test_low_resource_config(self):
        """Test low-resource configuration template"""
        config = ConfigTemplates.low_resource_config()
        
        assert isinstance(config, dict)
        assert config["system"]["max_memory_usage_gb"] == 1
        assert config["system"]["thread_pool_size"] == 1
        assert config["gui"]["max_history_items"] == 20


class TestConvenienceFunctions:
    """Test convenience functions"""
    
    @patch('scripts.quick_start.config_generator.QuickConfigGenerator')
    def test_generate_quick_config(self, mock_generator_class, mock_system_info_standard, mock_directory_structure, mock_progress_callback):
        """Test generate_quick_config convenience function"""
        mock_generator = Mock()
        mock_generator.generate_config.return_value = {"test": "config"}
        mock_generator_class.return_value = mock_generator
        
        options = ConfigGenerationOptions()
        result = generate_quick_config(mock_system_info_standard, mock_directory_structure, options, mock_progress_callback)
        
        mock_generator_class.assert_called_once_with(mock_system_info_standard, mock_progress_callback)
        mock_generator.generate_config.assert_called_once_with(mock_directory_structure, options)
        assert result == {"test": "config"}
    
    @patch('scripts.quick_start.config_generator.QuickConfigGenerator')
    def test_write_quick_config(self, mock_generator_class):
        """Test write_quick_config convenience function"""
        mock_generator = Mock()
        mock_generator.write_config.return_value = True
        mock_generator_class.return_value = mock_generator
        
        config = {"test": "config"}
        result = write_quick_config(config, "/test/config.yaml", "yaml")
        
        mock_generator_class.assert_called_once_with(None)
        mock_generator.write_config.assert_called_once_with(config, "/test/config.yaml", "yaml")
        assert result is True
    
    @patch('scripts.quick_start.config_generator.QuickConfigGenerator')
    def test_get_recommended_template(self, mock_generator_class, mock_system_info_standard):
        """Test get_recommended_template convenience function"""
        mock_generator = Mock()
        mock_template = ConfigTemplate("test", "Test template", {})
        mock_generator.get_recommended_template.return_value = mock_template
        mock_generator_class.return_value = mock_generator
        
        options = ConfigGenerationOptions()
        result = get_recommended_template(mock_system_info_standard, options)
        
        mock_generator_class.assert_called_once_with(mock_system_info_standard)
        mock_generator.get_recommended_template.assert_called_once_with(options)
        assert result == mock_template


class TestTemplateContent:
    """Test template content and structure"""
    
    def test_minimal_template_structure(self, mock_system_info_low):
        """Test minimal template has correct structure"""
        generator = QuickConfigGenerator(mock_system_info_low)
        config = generator._create_minimal_template()
        
        # Check resource constraints
        assert config["system"]["max_memory_usage_gb"] == 2
        assert config["system"]["thread_pool_size"] == 2
        assert config["system"]["model_cache_size_gb"] == 1
        assert config["asr"]["device_preference"] == "cpu"
        assert config["mt"]["device_preference"] == "cpu"
        assert config["monitoring"]["enabled"] is False
    
    def test_gpu_template_structure(self, mock_system_info_gpu):
        """Test GPU template has correct structure"""
        generator = QuickConfigGenerator(mock_system_info_gpu)
        config = generator._create_gpu_template()
        
        # Check GPU optimizations
        assert config["asr"]["device_preference"] == "cuda"
        assert config["mt"]["device_preference"] == "cuda"
        assert config["system"]["enable_gpu_acceleration"] is True
        assert config["mt"]["batch_size"] == 4
        assert config["system"]["max_memory_usage_gb"] == 8
    
    def test_template_consistency(self, mock_system_info_standard):
        """Test all templates have consistent structure"""
        generator = QuickConfigGenerator(mock_system_info_standard)
        
        templates = ["minimal", "standard", "gpu", "low_resource"]
        required_sections = ["audio", "asr", "mt", "gui", "system", "logging", "model", "language", "monitoring"]
        
        for template_name in templates:
            if template_name == "minimal":
                config = generator._create_minimal_template()
            elif template_name == "standard":
                config = generator._create_standard_template()
            elif template_name == "gpu":
                config = generator._create_gpu_template()
            elif template_name == "low_resource":
                config = generator._create_low_resource_template()
            
            # Check all required sections exist
            for section in required_sections:
                assert section in config, f"Section {section} missing from {template_name} template"
            
            # Check basic validation
            assert generator._validate_config(config), f"{template_name} template failed validation"


if __name__ == "__main__":
    pytest.main([__file__])