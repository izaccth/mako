"""
Test suite for configuration examples validation.

This module provides comprehensive validation tests for all configuration examples
to ensure they pass validation, load correctly, and contain all required fields.
"""

import pytest
import yaml
import json
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional
from unittest.mock import patch, MagicMock

# Add src to path for importing config modules
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

try:
    from config.manager import ConfigManager
    from config.schemas import ApplicationConfig
    SCHEMAS_AVAILABLE = True
except ImportError:
    SCHEMAS_AVAILABLE = False

# Import the validator
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
try:
    from config_validator import ConfigValidator, ValidationIssue, ConfigValidationResult
    VALIDATOR_AVAILABLE = True
except ImportError:
    VALIDATOR_AVAILABLE = False


@pytest.mark.unit
class TestConfigurationExamplesValidation:
    """Test suite for configuration examples validation."""
    
    @pytest.fixture
    def project_root(self):
        """Get project root directory."""
        return Path(__file__).parent.parent
    
    @pytest.fixture
    def config_examples_dir(self, project_root):
        """Get configuration examples directory."""
        return project_root / "config" / "examples"
    
    @pytest.fixture
    def example_config_files(self, config_examples_dir):
        """Get all example configuration files."""
        if not config_examples_dir.exists():
            pytest.skip("Configuration examples directory not found")
        
        config_files = list(config_examples_dir.glob("*.yaml")) + list(config_examples_dir.glob("*.yml"))
        if not config_files:
            pytest.skip("No configuration example files found")
        
        return config_files
    
    @pytest.fixture
    def config_validator(self, project_root):
        """Create ConfigValidator instance."""
        if not VALIDATOR_AVAILABLE:
            pytest.skip("ConfigValidator not available")
        
        return ConfigValidator(str(project_root))
    
    def test_all_example_configurations_exist(self, config_examples_dir):
        """Test that all expected configuration examples exist."""
        expected_configs = [
            "development.yaml",
            "production.yaml", 
            "cpu-only.yaml",
            "monitoring-disabled.yaml"
        ]
        
        for config_name in expected_configs:
            config_path = config_examples_dir / config_name
            assert config_path.exists(), f"Configuration example {config_name} not found"
            assert config_path.is_file(), f"Configuration example {config_name} is not a file"
    
    def test_configuration_files_are_valid_yaml(self, example_config_files):
        """Test that all configuration files are valid YAML."""
        for config_file in example_config_files:
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    yaml_content = yaml.safe_load(f)
                
                assert yaml_content is not None, f"Configuration {config_file.name} is empty"
                assert isinstance(yaml_content, dict), f"Configuration {config_file.name} root must be a dictionary"
                
            except yaml.YAMLError as e:
                pytest.fail(f"Configuration {config_file.name} has invalid YAML syntax: {e}")
            except Exception as e:
                pytest.fail(f"Error reading configuration {config_file.name}: {e}")
    
    def test_required_sections_present(self, example_config_files):
        """Test that all required configuration sections are present."""
        required_sections = ['audio', 'asr', 'mt', 'gui', 'logging']
        
        for config_file in example_config_files:
            with open(config_file, 'r', encoding='utf-8') as f:
                config_data = yaml.safe_load(f)
            
            for section in required_sections:
                assert section in config_data, f"Configuration {config_file.name} missing required section: {section}"
                assert isinstance(config_data[section], dict), f"Section {section} in {config_file.name} must be a dictionary"
    
    def test_required_fields_present_audio_section(self, example_config_files):
        """Test that required fields are present in audio section."""
        required_audio_fields = ['sample_rate', 'chunk_size', 'channels']
        
        for config_file in example_config_files:
            with open(config_file, 'r', encoding='utf-8') as f:
                config_data = yaml.safe_load(f)
            
            audio_section = config_data.get('audio', {})
            for field in required_audio_fields:
                assert field in audio_section, f"Configuration {config_file.name} missing required audio field: {field}"
                
                # Validate field types
                if field in ['sample_rate', 'chunk_size', 'channels']:
                    assert isinstance(audio_section[field], int), f"Audio field {field} in {config_file.name} must be an integer"
                    assert audio_section[field] > 0, f"Audio field {field} in {config_file.name} must be positive"
    
    def test_required_fields_present_asr_section(self, example_config_files):
        """Test that required fields are present in ASR section."""
        required_asr_fields = ['backend', 'model']
        
        for config_file in example_config_files:
            with open(config_file, 'r', encoding='utf-8') as f:
                config_data = yaml.safe_load(f)
            
            asr_section = config_data.get('asr', {})
            for field in required_asr_fields:
                assert field in asr_section, f"Configuration {config_file.name} missing required ASR field: {field}"
                assert isinstance(asr_section[field], str), f"ASR field {field} in {config_file.name} must be a string"
                assert len(asr_section[field].strip()) > 0, f"ASR field {field} in {config_file.name} cannot be empty"
    
    def test_required_fields_present_mt_section(self, example_config_files):
        """Test that required fields are present in MT section."""
        required_mt_fields = ['backend', 'model']
        
        for config_file in example_config_files:
            with open(config_file, 'r', encoding='utf-8') as f:
                config_data = yaml.safe_load(f)
            
            mt_section = config_data.get('mt', {})
            for field in required_mt_fields:
                assert field in mt_section, f"Configuration {config_file.name} missing required MT field: {field}"
                assert isinstance(mt_section[field], str), f"MT field {field} in {config_file.name} must be a string"
                assert len(mt_section[field].strip()) > 0, f"MT field {field} in {config_file.name} cannot be empty"
    
    def test_required_fields_present_gui_section(self, example_config_files):
        """Test that required fields are present in GUI section."""
        required_gui_fields = ['theme']
        
        for config_file in example_config_files:
            with open(config_file, 'r', encoding='utf-8') as f:
                config_data = yaml.safe_load(f)
            
            gui_section = config_data.get('gui', {})
            for field in required_gui_fields:
                assert field in gui_section, f"Configuration {config_file.name} missing required GUI field: {field}"
                assert isinstance(gui_section[field], str), f"GUI field {field} in {config_file.name} must be a string"
    
    def test_required_fields_present_logging_section(self, example_config_files):
        """Test that required fields are present in logging section."""
        required_logging_fields = ['level']
        
        for config_file in example_config_files:
            with open(config_file, 'r', encoding='utf-8') as f:
                config_data = yaml.safe_load(f)
            
            logging_section = config_data.get('logging', {})
            for field in required_logging_fields:
                assert field in logging_section, f"Configuration {config_file.name} missing required logging field: {field}"
                assert isinstance(logging_section[field], str), f"Logging field {field} in {config_file.name} must be a string"
    
    def test_field_value_validation(self, example_config_files):
        """Test that configuration field values are valid."""
        valid_themes = ['light', 'dark', 'auto']
        valid_log_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        
        for config_file in example_config_files:
            with open(config_file, 'r', encoding='utf-8') as f:
                config_data = yaml.safe_load(f)
            
            # Validate GUI theme
            if 'gui' in config_data and 'theme' in config_data['gui']:
                theme = config_data['gui']['theme']
                assert theme in valid_themes, f"Invalid theme '{theme}' in {config_file.name}. Valid options: {valid_themes}"
            
            # Validate logging level
            if 'logging' in config_data and 'level' in config_data['logging']:
                level = config_data['logging']['level']
                assert level in valid_log_levels, f"Invalid log level '{level}' in {config_file.name}. Valid options: {valid_log_levels}"
            
            # Validate audio sample rate
            if 'audio' in config_data and 'sample_rate' in config_data['audio']:
                sample_rate = config_data['audio']['sample_rate']
                assert 8000 <= sample_rate <= 48000, f"Invalid sample rate {sample_rate} in {config_file.name}. Should be between 8000 and 48000"
            
            # Validate audio chunk size
            if 'audio' in config_data and 'chunk_size' in config_data['audio']:
                chunk_size = config_data['audio']['chunk_size']
                assert 512 <= chunk_size <= 8192, f"Invalid chunk size {chunk_size} in {config_file.name}. Should be between 512 and 8192"
    
    @pytest.mark.skipif(not VALIDATOR_AVAILABLE, reason="ConfigValidator not available")
    def test_configurations_pass_validator(self, config_validator, example_config_files):
        """Test that all configuration examples pass the configuration validator."""
        for config_file in example_config_files:
            result = config_validator.validate_config_file(config_file)
            
            # Collect error messages for better debugging
            error_messages = [issue.message for issue in result.issues if issue.severity == 'error']
            
            assert result.is_valid, f"Configuration {config_file.name} failed validation. Errors: {error_messages}"
            assert result.format_valid, f"Configuration {config_file.name} has format issues"
            
            # Check that there are no critical errors
            critical_errors = [issue for issue in result.issues if issue.severity == 'error']
            assert len(critical_errors) == 0, f"Configuration {config_file.name} has critical errors: {[e.message for e in critical_errors]}"
    
    @pytest.mark.skipif(not VALIDATOR_AVAILABLE, reason="ConfigValidator not available")
    def test_validator_reports_100_percent_success(self, config_validator):
        """Test that the validator reports 100% success rate for all examples."""
        results = config_validator.validate_all_configs()
        
        # Filter results to only include example configurations
        example_results = [r for r in results if 'examples' in r.file_path]
        
        if not example_results:
            pytest.skip("No example configurations found in validator results")
        
        valid_count = sum(1 for r in example_results if r.is_valid)
        total_count = len(example_results)
        success_rate = (valid_count / total_count * 100) if total_count > 0 else 0
        
        assert success_rate == 100.0, f"Validator success rate is {success_rate:.1f}%, expected 100%. Invalid configs: {[r.file_path for r in example_results if not r.is_valid]}"
    
    @pytest.mark.skipif(not SCHEMAS_AVAILABLE, reason="Config schemas not available")
    def test_configurations_load_with_config_manager(self, example_config_files):
        """Test that all configuration examples load successfully with ConfigManager."""
        for config_file in example_config_files:
            try:
                # Mock the ConfigManager to avoid file system dependencies
                with patch('src.config.manager.ConfigManager') as mock_config_manager:
                    mock_instance = MagicMock()
                    mock_config_manager.return_value = mock_instance
                    
                    # Mock successful config loading
                    mock_config = ApplicationConfig()
                    mock_instance.load_config.return_value = mock_config
                    
                    # Test that we can create a ConfigManager instance
                    config_manager = ConfigManager(str(config_file))
                    config = config_manager.load_config()
                    
                    assert config is not None, f"Failed to load configuration from {config_file.name}"
                    
            except Exception as e:
                pytest.fail(f"Configuration {config_file.name} failed to load with ConfigManager: {e}")
    
    def test_configuration_specific_requirements(self, config_examples_dir):
        """Test configuration-specific requirements for each example."""
        
        # Test development.yaml specific requirements
        dev_config_path = config_examples_dir / "development.yaml"
        if dev_config_path.exists():
            with open(dev_config_path, 'r') as f:
                dev_config = yaml.safe_load(f)
            
            # Development should use faster models and more detailed logging
            assert dev_config.get('logging', {}).get('level') == 'DEBUG', "Development config should use DEBUG logging"
            assert dev_config.get('asr', {}).get('backend') in ['whisper', 'faster_whisper'], "Development should use faster ASR backend"
        
        # Test production.yaml specific requirements
        prod_config_path = config_examples_dir / "production.yaml"
        if prod_config_path.exists():
            with open(prod_config_path, 'r') as f:
                prod_config = yaml.safe_load(f)
            
            # Production should use high-quality models and appropriate logging
            assert prod_config.get('logging', {}).get('level') in ['INFO', 'WARNING'], "Production config should use INFO or WARNING logging"
            assert prod_config.get('asr', {}).get('backend') == 'pythaiASR', "Production should use pythaiASR backend"
        
        # Test cpu-only.yaml specific requirements
        cpu_config_path = config_examples_dir / "cpu-only.yaml"
        if cpu_config_path.exists():
            with open(cpu_config_path, 'r') as f:
                cpu_config = yaml.safe_load(f)
            
            # CPU-only should have device preferences set to CPU
            assert cpu_config.get('asr', {}).get('device_preference') == 'cpu', "CPU-only config should use CPU for ASR"
            assert cpu_config.get('mt', {}).get('device_preference') == 'cpu', "CPU-only config should use CPU for MT"
        
        # Test monitoring-disabled.yaml specific requirements
        monitoring_config_path = config_examples_dir / "monitoring-disabled.yaml"
        if monitoring_config_path.exists():
            with open(monitoring_config_path, 'r') as f:
                monitoring_config = yaml.safe_load(f)
            
            # Monitoring should be disabled
            assert monitoring_config.get('monitoring', {}).get('enabled') == False, "Monitoring-disabled config should have monitoring disabled"
    
    def test_configuration_consistency(self, example_config_files):
        """Test consistency across configuration examples."""
        configs = {}
        
        # Load all configurations
        for config_file in example_config_files:
            with open(config_file, 'r') as f:
                configs[config_file.name] = yaml.safe_load(f)
        
        # Test that all configs have the same version
        versions = set()
        for config_name, config_data in configs.items():
            if 'version' in config_data:
                versions.add(config_data['version'])
        
        assert len(versions) <= 1, f"Inconsistent versions across configurations: {versions}"
        
        # Test that all configs have consistent field types for common fields
        for config_name, config_data in configs.items():
            # Audio sample rate should be consistent type
            if 'audio' in config_data and 'sample_rate' in config_data['audio']:
                assert isinstance(config_data['audio']['sample_rate'], int), f"Sample rate in {config_name} should be integer"
            
            # Confidence thresholds should be floats
            if 'asr' in config_data and 'confidence_threshold' in config_data['asr']:
                assert isinstance(config_data['asr']['confidence_threshold'], (int, float)), f"ASR confidence threshold in {config_name} should be numeric"
            
            if 'mt' in config_data and 'confidence_threshold' in config_data['mt']:
                assert isinstance(config_data['mt']['confidence_threshold'], (int, float)), f"MT confidence threshold in {config_name} should be numeric"


@pytest.mark.integration
class TestConfigurationExamplesIntegration:
    """Integration tests for configuration examples."""
    
    @pytest.fixture
    def project_root(self):
        """Get project root directory."""
        return Path(__file__).parent.parent
    
    def test_config_validator_script_execution(self, project_root):
        """Test that the config validator script runs successfully on all examples."""
        validator_script = project_root / "scripts" / "config_validator.py"
        
        if not validator_script.exists():
            pytest.skip("Config validator script not found")
        
        try:
            # Run the validator script
            result = subprocess.run([
                sys.executable, str(validator_script),
                "--project-root", str(project_root)
            ], capture_output=True, text=True, timeout=30)
            
            # Check that the script executed successfully
            assert result.returncode == 0, f"Config validator script failed. STDERR: {result.stderr}"
            
            # Check that the output indicates success
            assert "100%" in result.stdout or "success" in result.stdout.lower(), f"Validator output doesn't indicate success: {result.stdout}"
            
        except subprocess.TimeoutExpired:
            pytest.fail("Config validator script timed out")
        except Exception as e:
            pytest.fail(f"Error running config validator script: {e}")
    
    @pytest.mark.skipif(not SCHEMAS_AVAILABLE, reason="Config schemas not available")
    def test_application_startup_with_examples(self, project_root):
        """Test that the application can start with each example configuration."""
        config_examples_dir = project_root / "config" / "examples"
        
        if not config_examples_dir.exists():
            pytest.skip("Configuration examples directory not found")
        
        example_files = list(config_examples_dir.glob("*.yaml"))
        
        for config_file in example_files:
            try:
                # Mock the application startup to avoid actually starting the full application
                with patch('src.main.main') as mock_main:
                    mock_main.return_value = 0
                    
                    # Test that we can import and use the configuration
                    config_manager = ConfigManager(str(config_file))
                    config = config_manager.load_config()
                    
                    # Validate the loaded configuration
                    validation_errors = config.validate()
                    assert len(validation_errors) == 0, f"Configuration {config_file.name} has validation errors: {validation_errors}"
                    
            except Exception as e:
                pytest.fail(f"Failed to test application startup with {config_file.name}: {e}")


@pytest.mark.slow
class TestConfigurationExamplesPerformance:
    """Performance tests for configuration examples."""
    
    @pytest.fixture
    def project_root(self):
        """Get project root directory."""
        return Path(__file__).parent.parent
    
    def test_configuration_loading_performance(self, project_root):
        """Test that configuration loading is performant."""
        config_examples_dir = project_root / "config" / "examples"
        
        if not config_examples_dir.exists():
            pytest.skip("Configuration examples directory not found")
        
        example_files = list(config_examples_dir.glob("*.yaml"))
        
        import time
        
        for config_file in example_files:
            start_time = time.time()
            
            # Load configuration multiple times to test performance
            for _ in range(10):
                with open(config_file, 'r') as f:
                    yaml.safe_load(f)
            
            end_time = time.time()
            avg_time = (end_time - start_time) / 10
            
            # Configuration loading should be fast (< 100ms per load)
            assert avg_time < 0.1, f"Configuration {config_file.name} loading is too slow: {avg_time:.3f}s average"
    
    @pytest.mark.skipif(not VALIDATOR_AVAILABLE, reason="ConfigValidator not available")
    def test_validation_performance(self, project_root):
        """Test that configuration validation is performant."""
        validator = ConfigValidator(str(project_root))
        
        import time
        start_time = time.time()
        
        # Run validation multiple times
        for _ in range(5):
            results = validator.validate_all_configs()
        
        end_time = time.time()
        avg_time = (end_time - start_time) / 5
        
        # Validation should complete quickly (< 2 seconds)
        assert avg_time < 2.0, f"Configuration validation is too slow: {avg_time:.3f}s average"


# Utility functions for CI integration
def run_configuration_validation_suite():
    """
    Run the complete configuration validation test suite.
    
    This function can be called from CI scripts to run all configuration
    validation tests and return a summary of results.
    
    Returns:
        dict: Summary of test results including pass/fail counts and details
    """
    import pytest
    
    # Run the tests and capture results
    test_file = Path(__file__)
    result = pytest.main([
        str(test_file),
        "-v",
        "--tb=short",
        "-x"  # Stop on first failure
    ])
    
    return {
        "exit_code": result,
        "success": result == 0,
        "test_file": str(test_file)
    }


if __name__ == "__main__":
    # Allow running this test file directly
    import pytest
    pytest.main([__file__, "-v"])