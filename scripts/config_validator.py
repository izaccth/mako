#!/usr/bin/env python3
"""
Configuration Example Validator

This tool validates all configuration examples and templates to ensure they
are syntactically correct and contain all required sections.
"""

import os
import sys
import json
import yaml
import tempfile
import subprocess
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
import logging

# Add src to path for importing config schemas
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

try:
    from config.schemas import ConfigSchema, AudioConfig, ASRConfig, MTConfig, GUIConfig, LoggingConfig
    from config.manager import ConfigManager
    SCHEMAS_AVAILABLE = True
except ImportError:
    SCHEMAS_AVAILABLE = False
    logging.warning("Config schemas not available - will perform basic validation only")

logger = logging.getLogger(__name__)

@dataclass
class ValidationIssue:
    """Represents a validation issue found in a configuration"""
    severity: str  # 'error', 'warning', 'info'
    message: str
    path: Optional[str] = None
    line_number: Optional[int] = None
    details: Optional[Dict[str, Any]] = None

@dataclass
class ConfigValidationResult:
    """Result of validating a single configuration file"""
    file_path: str
    is_valid: bool
    format_valid: bool
    schema_valid: bool
    issues: List[ValidationIssue] = field(default_factory=list)
    config_data: Optional[Dict[str, Any]] = None

class ConfigValidator:
    """Validates configuration files and examples"""
    
    def __init__(self, project_root: str = "."):
        self.project_root = Path(project_root).resolve()
        
        # Define required configuration sections and their expected structure
        self.required_sections = {
            'audio': {
                'required_keys': ['sample_rate', 'chunk_size', 'channels'],
                'optional_keys': ['format', 'device_index', 'buffer_size'],
                'types': {
                    'sample_rate': int,
                    'chunk_size': int,
                    'channels': int,
                    'format': str,
                    'device_index': (int, type(None)),
                    'buffer_size': int
                }
            },
            'asr': {
                'required_keys': ['backend', 'model'],
                'optional_keys': ['language', 'device', 'batch_size', 'beam_size'],
                'types': {
                    'backend': str,
                    'model': str,
                    'language': str,
                    'device': str,
                    'batch_size': int,
                    'beam_size': int
                }
            },
            'mt': {
                'required_keys': ['backend', 'model'],
                'optional_keys': ['source_language', 'target_language', 'device', 'batch_size'],
                'types': {
                    'backend': str,
                    'model': str,
                    'source_language': str,
                    'target_language': str,
                    'device': str,
                    'batch_size': int
                }
            },
            'gui': {
                'required_keys': ['theme'],
                'optional_keys': ['window_size', 'font_size', 'auto_scroll'],
                'types': {
                    'theme': str,
                    'window_size': list,
                    'font_size': int,
                    'auto_scroll': bool
                }
            },
            'logging': {
                'required_keys': ['level'],
                'optional_keys': ['format', 'file', 'max_size', 'backup_count'],
                'types': {
                    'level': str,
                    'format': str,
                    'file': str,
                    'max_size': str,
                    'backup_count': int
                }
            },
            'monitoring': {
                'required_keys': ['enabled'],
                'optional_keys': ['interval', 'metrics', 'alerts'],
                'types': {
                    'enabled': bool,
                    'interval': int,
                    'metrics': list,
                    'alerts': dict
                }
            }
        }
        
        # Valid values for certain configuration options
        self.valid_values = {
            'asr.backend': ['whisper', 'pythaiASR'],
            'mt.backend': ['m2m100', 'marianmt', 'nllb'],
            'gui.theme': ['light', 'dark', 'auto'],
            'logging.level': ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'],
            'audio.format': ['int16', 'int32', 'float32']
        }
    
    def find_config_files(self) -> List[Path]:
        """Find all configuration files in the project"""
        config_files = []
        
        # Configuration directories to search
        config_dirs = [
            self.project_root / "config",
            self.project_root / "config" / "examples",
            self.project_root / "docs" / "examples"
        ]
        
        for config_dir in config_dirs:
            if config_dir.exists():
                # Find YAML and JSON files
                config_files.extend(config_dir.rglob("*.yaml"))
                config_files.extend(config_dir.rglob("*.yml"))
                config_files.extend(config_dir.rglob("*.json"))
        
        return config_files
    
    def validate_all_configs(self) -> List[ConfigValidationResult]:
        """Validate all configuration files"""
        config_files = self.find_config_files()
        results = []
        
        logger.info(f"Found {len(config_files)} configuration files to validate")
        
        for config_file in config_files:
            try:
                result = self.validate_config_file(config_file)
                results.append(result)
                
                if result.is_valid:
                    logger.info(f"✓ {config_file.name} - Valid")
                else:
                    logger.warning(f"✗ {config_file.name} - Invalid ({len(result.issues)} issues)")
            
            except Exception as e:
                logger.error(f"Error validating {config_file}: {e}")
                results.append(ConfigValidationResult(
                    file_path=str(config_file.relative_to(self.project_root)),
                    is_valid=False,
                    format_valid=False,
                    schema_valid=False,
                    issues=[ValidationIssue(
                        severity='error',
                        message=f"Validation failed: {str(e)}"
                    )]
                ))
        
        return results
    
    def validate_config_file(self, config_path: Path) -> ConfigValidationResult:
        """Validate a single configuration file"""
        result = ConfigValidationResult(
            file_path=str(config_path.relative_to(self.project_root)),
            is_valid=True,
            format_valid=True,
            schema_valid=True
        )
        
        try:
            # Read and parse the configuration file
            content = config_path.read_text(encoding='utf-8')
            
            if config_path.suffix in ['.yaml', '.yml']:
                config_data = yaml.safe_load(content)
            elif config_path.suffix == '.json':
                config_data = json.loads(content)
            else:
                result.issues.append(ValidationIssue(
                    severity='error',
                    message=f"Unsupported file format: {config_path.suffix}"
                ))
                result.is_valid = False
                result.format_valid = False
                return result
            
            result.config_data = config_data
            
            # Validate format and structure
            self._validate_format(config_data, result)
            
            # Validate against schema if available
            if SCHEMAS_AVAILABLE:
                self._validate_with_schema(config_data, result)
            
            # Validate configuration completeness and correctness
            self._validate_configuration_logic(config_data, result)
            
            # Test configuration loading if it's not a template
            if not config_path.name.endswith('.template'):
                self._test_config_loading(config_path, result)
        
        except yaml.YAMLError as e:
            result.issues.append(ValidationIssue(
                severity='error',
                message=f"YAML syntax error: {str(e)}",
                details={'error_type': 'yaml_syntax'}
            ))
            result.is_valid = False
            result.format_valid = False
        
        except json.JSONDecodeError as e:
            result.issues.append(ValidationIssue(
                severity='error',
                message=f"JSON syntax error: {str(e)}",
                line_number=e.lineno,
                details={'error_type': 'json_syntax'}
            ))
            result.is_valid = False
            result.format_valid = False
        
        except Exception as e:
            result.issues.append(ValidationIssue(
                severity='error',
                message=f"Unexpected error: {str(e)}",
                details={'error_type': 'unexpected'}
            ))
            result.is_valid = False
        
        # Update overall validity
        result.is_valid = result.format_valid and result.schema_valid and not any(
            issue.severity == 'error' for issue in result.issues
        )
        
        return result
    
    def _validate_format(self, config_data: Dict[str, Any], result: ConfigValidationResult):
        """Validate the basic format and structure of the configuration"""
        if not isinstance(config_data, dict):
            result.issues.append(ValidationIssue(
                severity='error',
                message="Configuration must be a dictionary/object at root level"
            ))
            result.format_valid = False
            return
        
        # Check for required top-level sections
        missing_sections = []
        for section_name in self.required_sections:
            if section_name not in config_data:
                # Only require core sections, monitoring is optional
                if section_name in ['audio', 'asr', 'mt', 'gui', 'logging']:
                    missing_sections.append(section_name)
        
        if missing_sections:
            result.issues.append(ValidationIssue(
                severity='error',
                message=f"Missing required sections: {missing_sections}",
                details={'missing_sections': missing_sections}
            ))
            result.format_valid = False
        
        # Validate each section
        for section_name, section_data in config_data.items():
            if section_name in self.required_sections:
                self._validate_section(section_name, section_data, result)
    
    def _validate_section(self, section_name: str, section_data: Any, result: ConfigValidationResult):
        """Validate a specific configuration section"""
        section_spec = self.required_sections[section_name]
        
        if not isinstance(section_data, dict):
            result.issues.append(ValidationIssue(
                severity='error',
                message=f"Section '{section_name}' must be a dictionary",
                path=section_name
            ))
            return
        
        # Check required keys
        missing_keys = []
        for required_key in section_spec['required_keys']:
            if required_key not in section_data:
                missing_keys.append(required_key)
        
        if missing_keys:
            result.issues.append(ValidationIssue(
                severity='error',
                message=f"Section '{section_name}' missing required keys: {missing_keys}",
                path=section_name,
                details={'missing_keys': missing_keys}
            ))
        
        # Validate key types and values
        for key, value in section_data.items():
            key_path = f"{section_name}.{key}"
            
            # Check if key is known
            all_keys = section_spec['required_keys'] + section_spec['optional_keys']
            if key not in all_keys:
                result.issues.append(ValidationIssue(
                    severity='warning',
                    message=f"Unknown configuration key: {key_path}",
                    path=key_path
                ))
                continue
            
            # Validate type
            if key in section_spec['types']:
                expected_type = section_spec['types'][key]
                if not isinstance(value, expected_type):
                    result.issues.append(ValidationIssue(
                        severity='error',
                        message=f"Invalid type for {key_path}: expected {expected_type.__name__}, got {type(value).__name__}",
                        path=key_path,
                        details={'expected_type': expected_type.__name__, 'actual_type': type(value).__name__}
                    ))
            
            # Validate specific values
            if key_path in self.valid_values:
                valid_options = self.valid_values[key_path]
                if value not in valid_options:
                    result.issues.append(ValidationIssue(
                        severity='error',
                        message=f"Invalid value for {key_path}: '{value}'. Valid options: {valid_options}",
                        path=key_path,
                        details={'valid_options': valid_options, 'actual_value': value}
                    ))
    
    def _validate_with_schema(self, config_data: Dict[str, Any], result: ConfigValidationResult):
        """Validate configuration against the project's schema classes"""
        try:
            # Create a temporary config file for testing
            with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as temp_file:
                yaml.dump(config_data, temp_file)
                temp_path = temp_file.name
            
            try:
                # Try to load with ConfigManager
                config_manager = ConfigManager(temp_path)
                config = config_manager.load_config()
                
                result.issues.append(ValidationIssue(
                    severity='info',
                    message="Configuration successfully validated against project schemas"
                ))
            
            except Exception as e:
                result.issues.append(ValidationIssue(
                    severity='error',
                    message=f"Schema validation failed: {str(e)}",
                    details={'schema_error': str(e)}
                ))
                result.schema_valid = False
            
            finally:
                # Clean up temporary file
                os.unlink(temp_path)
        
        except Exception as e:
            result.issues.append(ValidationIssue(
                severity='warning',
                message=f"Could not perform schema validation: {str(e)}"
            ))
    
    def _validate_configuration_logic(self, config_data: Dict[str, Any], result: ConfigValidationResult):
        """Validate the logical consistency of the configuration"""
        # Check for logical inconsistencies
        
        # Audio configuration logic
        if 'audio' in config_data:
            audio_config = config_data['audio']
            
            # Sample rate should be reasonable
            if 'sample_rate' in audio_config:
                sample_rate = audio_config['sample_rate']
                if sample_rate < 8000 or sample_rate > 48000:
                    result.issues.append(ValidationIssue(
                        severity='warning',
                        message=f"Unusual sample rate: {sample_rate}. Typical values are 16000, 22050, 44100, 48000",
                        path='audio.sample_rate'
                    ))
            
            # Chunk size should be reasonable
            if 'chunk_size' in audio_config:
                chunk_size = audio_config['chunk_size']
                if chunk_size < 512 or chunk_size > 8192:
                    result.issues.append(ValidationIssue(
                        severity='warning',
                        message=f"Unusual chunk size: {chunk_size}. Typical values are 1024, 2048, 4096",
                        path='audio.chunk_size'
                    ))
        
        # ASR configuration logic
        if 'asr' in config_data:
            asr_config = config_data['asr']
            
            # Check backend-model compatibility
            if 'backend' in asr_config and 'model' in asr_config:
                backend = asr_config['backend']
                model = asr_config['model']
                
                # Basic compatibility checks
                if backend == 'whisper' and not any(whisper_model in model.lower() 
                                                  for whisper_model in ['tiny', 'base', 'small', 'medium', 'large']):
                    result.issues.append(ValidationIssue(
                        severity='warning',
                        message=f"Model '{model}' may not be compatible with Whisper backend",
                        path='asr.model'
                    ))
        
        # MT configuration logic
        if 'mt' in config_data:
            mt_config = config_data['mt']
            
            # Check if source and target languages are different
            if 'source_language' in mt_config and 'target_language' in mt_config:
                if mt_config['source_language'] == mt_config['target_language']:
                    result.issues.append(ValidationIssue(
                        severity='warning',
                        message="Source and target languages are the same",
                        path='mt'
                    ))
    
    def _test_config_loading(self, config_path: Path, result: ConfigValidationResult):
        """Test if the configuration can be loaded by the application"""
        if not SCHEMAS_AVAILABLE:
            return
        
        try:
            # Try to create a ConfigManager instance with this config
            config_manager = ConfigManager(str(config_path))
            config = config_manager.load_config()
            
            result.issues.append(ValidationIssue(
                severity='info',
                message="Configuration successfully loaded by application"
            ))
        
        except Exception as e:
            result.issues.append(ValidationIssue(
                severity='error',
                message=f"Configuration cannot be loaded by application: {str(e)}",
                details={'loading_error': str(e)}
            ))
    
    def generate_report(self, results: List[ConfigValidationResult], output_file: Optional[str] = None) -> str:
        """Generate a comprehensive configuration validation report"""
        if output_file is None:
            output_file = str(self.project_root / "config_validation_report.json")
        
        # Calculate summary statistics
        total_configs = len(results)
        valid_configs = sum(1 for r in results if r.is_valid)
        invalid_configs = total_configs - valid_configs
        
        total_issues = sum(len(r.issues) for r in results)
        error_count = sum(1 for r in results for issue in r.issues if issue.severity == 'error')
        warning_count = sum(1 for r in results for issue in r.issues if issue.severity == 'warning')
        
        report_data = {
            "timestamp": self._get_timestamp(),
            "summary": {
                "total_configurations": total_configs,
                "valid_configurations": valid_configs,
                "invalid_configurations": invalid_configs,
                "success_rate": f"{(valid_configs / total_configs * 100):.1f}%" if total_configs > 0 else "0%",
                "total_issues": total_issues,
                "errors": error_count,
                "warnings": warning_count
            },
            "results": [
                {
                    "file_path": result.file_path,
                    "is_valid": result.is_valid,
                    "format_valid": result.format_valid,
                    "schema_valid": result.schema_valid,
                    "issues": [
                        {
                            "severity": issue.severity,
                            "message": issue.message,
                            "path": issue.path,
                            "line_number": issue.line_number,
                            "details": issue.details
                        }
                        for issue in result.issues
                    ]
                }
                for result in results
            ]
        }
        
        with open(output_file, 'w') as f:
            json.dump(report_data, f, indent=2)
        
        return output_file
    
    def _get_timestamp(self) -> str:
        """Get current timestamp"""
        from datetime import datetime
        return datetime.now().isoformat()


def main():
    """Main entry point for configuration validator"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Validate configuration files and examples")
    parser.add_argument("--project-root", default=".", help="Project root directory")
    parser.add_argument("--output", help="Output file for validation report")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.basicConfig(level=logging.DEBUG)
    else:
        logging.basicConfig(level=logging.INFO)
    
    # Run validation
    validator = ConfigValidator(args.project_root)
    results = validator.validate_all_configs()
    
    # Generate report
    report_file = validator.generate_report(results, args.output)
    
    # Print summary
    valid_count = sum(1 for r in results if r.is_valid)
    invalid_count = len(results) - valid_count
    total_issues = sum(len(r.issues) for r in results)
    error_count = sum(1 for r in results for issue in r.issues if issue.severity == 'error')
    warning_count = sum(1 for r in results for issue in r.issues if issue.severity == 'warning')
    
    print(f"\nConfiguration Validation Summary:")
    print(f"Total configurations: {len(results)}")
    print(f"Valid configurations: {valid_count}")
    print(f"Invalid configurations: {invalid_count}")
    print(f"Success rate: {(valid_count / len(results) * 100):.1f}%" if results else "0%")
    print(f"Total issues: {total_issues} ({error_count} errors, {warning_count} warnings)")
    print(f"\nDetailed report saved to: {report_file}")
    
    # Show invalid configurations
    if invalid_count > 0:
        print(f"\nInvalid configurations:")
        for result in results:
            if not result.is_valid:
                print(f"  {result.file_path}")
                for issue in result.issues:
                    if issue.severity == 'error':
                        print(f"    ERROR: {issue.message}")
    
    # Exit with error code if there are invalid configurations
    if invalid_count > 0:
        exit(1)


if __name__ == "__main__":
    main()