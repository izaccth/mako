#!/usr/bin/env python3
"""
Configuration Validation Script for Mako
Validates all configuration files and examples
"""

import os
import sys
import yaml
import json
from pathlib import Path
from typing import Dict, List, Any, Optional
import argparse
from dataclasses import dataclass
from datetime import datetime

@dataclass
class ConfigValidationResult:
    """Result of configuration validation"""
    file_path: str
    valid: bool
    errors: List[str]
    warnings: List[str]
    schema_version: Optional[str] = None

class ConfigurationValidator:
    """Validates Mako configuration files"""
    
    def __init__(self, verbose: bool = False):
        self.verbose = verbose
        self.project_root = Path(__file__).parent.parent
        self.results: List[ConfigValidationResult] = []
        
        # Define expected configuration schema
        self.required_sections = {
            'audio': {
                'required_fields': ['sample_rate', 'buffer_size', 'device_id', 'noise_reduction'],
                'optional_fields': ['vad_threshold', 'silence_timeout_seconds']
            },
            'asr': {
                'required_fields': ['primary_model', 'device_preference', 'confidence_threshold', 'language'],
                'optional_fields': ['fallback_models', 'enable_fallback']
            },
            'mt': {
                'required_fields': ['primary_model', 'device_preference', 'confidence_threshold', 'source_language', 'target_language'],
                'optional_fields': ['fallback_models', 'enable_fallback']
            },
            'system': {
                'required_fields': ['max_memory_usage_gb', 'enable_logging', 'log_level'],
                'optional_fields': ['max_gpu_temperature', 'thread_pool_size', 'enable_mixed_precision']
            },
            'monitoring': {
                'required_fields': ['enabled', 'collection_interval_seconds'],
                'optional_fields': ['log_dir', 'max_metrics_in_memory', 'enable_performance_monitoring', 
                                  'enable_system_monitoring', 'enable_health_monitoring']
            }
        }
        
        # Valid values for specific fields
        self.valid_values = {
            'device_preference': ['cuda', 'cpu', 'auto'],
            'log_level': ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'],
            'theme': ['light', 'dark', 'auto'],
            'language': ['th', 'en', 'auto'],
            'source_language': ['th', 'en'],
            'target_language': ['th', 'en']
        }
        
        # Reasonable ranges for numeric values
        self.numeric_ranges = {
            'sample_rate': (8000, 48000),
            'buffer_size': (512, 8192),
            'confidence_threshold': (0.0, 1.0),
            'vad_threshold': (0.0, 1.0),
            'max_memory_usage_gb': (4, 128),
            'max_gpu_temperature': (0, 90),  # 0 is valid for CPU-only systems
            'thread_pool_size': (1, 32),
            'collection_interval_seconds': (1.0, 300.0),
            'font_size': (8, 24),
            'window_width': (800, 3840),
            'window_height': (600, 2160)
        }
    
    def log(self, message: str, level: str = "INFO"):
        """Log message with timestamp"""
        if self.verbose or level in ["ERROR", "WARNING"]:
            timestamp = datetime.now().strftime("%H:%M:%S")
            print(f"[{timestamp}] {level}: {message}")
    
    def validate_yaml_syntax(self, file_path: Path) -> tuple[bool, Optional[Dict], List[str]]:
        """Validate YAML syntax and return parsed data"""
        errors = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Check for common YAML issues
            if '\t' in content:
                errors.append("Contains tab characters (use spaces for indentation)")
            
            # Parse YAML
            data = yaml.safe_load(content)
            
            if data is None:
                errors.append("File is empty or contains only comments")
                return False, None, errors
            
            if not isinstance(data, dict):
                errors.append("Root element must be a dictionary/object")
                return False, None, errors
            
            return True, data, errors
            
        except yaml.YAMLError as e:
            errors.append(f"YAML syntax error: {str(e)}")
            return False, None, errors
        except Exception as e:
            errors.append(f"File reading error: {str(e)}")
            return False, None, errors
    
    def validate_section_structure(self, data: Dict, section_name: str) -> List[str]:
        """Validate a configuration section structure"""
        errors = []
        
        if section_name not in data:
            errors.append(f"Missing required section: {section_name}")
            return errors
        
        section_data = data[section_name]
        if not isinstance(section_data, dict):
            errors.append(f"Section '{section_name}' must be a dictionary")
            return errors
        
        schema = self.required_sections.get(section_name, {})
        required_fields = schema.get('required_fields', [])
        
        # Check required fields
        for field in required_fields:
            if field not in section_data:
                errors.append(f"Missing required field in {section_name}: {field}")
        
        return errors
    
    def validate_field_values(self, data: Dict) -> List[str]:
        """Validate field values against expected types and ranges"""
        errors = []
        
        def validate_recursive(obj: Dict, path: str = ""):
            for key, value in obj.items():
                full_path = f"{path}.{key}" if path else key
                
                # Check enum values (only for string values)
                if key in self.valid_values and isinstance(value, str):
                    if value not in self.valid_values[key]:
                        errors.append(f"Invalid value for {full_path}: '{value}'. "
                                    f"Valid values: {self.valid_values[key]}")
                
                # Check numeric ranges
                if key in self.numeric_ranges and isinstance(value, (int, float)):
                    min_val, max_val = self.numeric_ranges[key]
                    if not (min_val <= value <= max_val):
                        errors.append(f"Value for {full_path} ({value}) outside valid range "
                                    f"[{min_val}, {max_val}]")
                
                # Validate specific field types
                if key == 'device_id' and value is not None and not isinstance(value, (int, str)):
                    errors.append(f"device_id must be null, integer, or string, got {type(value).__name__}")
                
                if key.endswith('_models') and isinstance(value, list):
                    for i, model in enumerate(value):
                        if not isinstance(model, str):
                            errors.append(f"{full_path}[{i}] must be a string")
                
                # Recurse into nested dictionaries
                if isinstance(value, dict):
                    validate_recursive(value, full_path)
        
        validate_recursive(data)
        return errors
    
    def validate_model_references(self, data: Dict) -> List[str]:
        """Validate model references are consistent"""
        errors = []
        warnings = []
        
        # Known model names (this could be loaded from a registry)
        known_models = {
            'asr': ['pythaiASR', 'faster_whisper', 'faster_whisper_base', 'faster_whisper_small', 
                   'thonburian_whisper'],
            'mt': ['marianmt_opus', 'marianmt_th_en', 'marianmt_en_th', 'm2m_100', 'm2m100_418M', 
                  'nllb_200', 'nllb_200_600M']
        }
        
        # Check ASR models
        if 'asr' in data:
            asr_config = data['asr']
            
            if 'primary_model' in asr_config:
                model = asr_config['primary_model']
                if model not in known_models['asr']:
                    warnings.append(f"Unknown ASR model: {model}")
            
            if 'fallback_models' in asr_config:
                for model in asr_config['fallback_models']:
                    if model not in known_models['asr']:
                        warnings.append(f"Unknown ASR fallback model: {model}")
        
        # Check MT models
        if 'mt' in data:
            mt_config = data['mt']
            
            if 'primary_model' in mt_config:
                model = mt_config['primary_model']
                if model not in known_models['mt']:
                    warnings.append(f"Unknown MT model: {model}")
            
            if 'fallback_models' in mt_config:
                for model in mt_config['fallback_models']:
                    if model not in known_models['mt']:
                        warnings.append(f"Unknown MT fallback model: {model}")
        
        return warnings  # These are warnings, not errors
    
    def validate_language_consistency(self, data: Dict) -> List[str]:
        """Validate language settings are consistent"""
        errors = []
        
        # Extract language settings
        asr_lang = data.get('asr', {}).get('language')
        mt_source = data.get('mt', {}).get('source_language')
        mt_target = data.get('mt', {}).get('target_language')
        global_source = data.get('language', {}).get('source') if 'language' in data else None
        global_target = data.get('language', {}).get('target') if 'language' in data else None
        
        # Check consistency between ASR and MT source language
        if asr_lang and mt_source and asr_lang != mt_source:
            errors.append(f"ASR language ({asr_lang}) doesn't match MT source language ({mt_source})")
        
        # Check global language settings consistency
        if global_source and mt_source and global_source != mt_source:
            errors.append(f"Global source language ({global_source}) doesn't match MT source ({mt_source})")
        
        if global_target and mt_target and global_target != mt_target:
            errors.append(f"Global target language ({global_target}) doesn't match MT target ({mt_target})")
        
        # Check that source and target languages are different
        if mt_source and mt_target and mt_source == mt_target:
            errors.append("Source and target languages cannot be the same")
        
        return errors
    
    def validate_hardware_consistency(self, data: Dict) -> List[str]:
        """Validate hardware-related settings are consistent"""
        warnings = []
        
        # Check device preferences
        asr_device = data.get('asr', {}).get('device_preference')
        mt_device = data.get('mt', {}).get('device_preference')
        
        # If both use CUDA, check GPU temperature limit is set
        if asr_device == 'cuda' or mt_device == 'cuda':
            gpu_temp_limit = data.get('system', {}).get('max_gpu_temperature')
            if not gpu_temp_limit:
                warnings.append("GPU device preference set but no GPU temperature limit configured")
        
        # Check memory settings
        max_memory = data.get('system', {}).get('max_memory_usage_gb')
        cache_size = data.get('model', {}).get('max_cache_size_gb')
        
        if max_memory and cache_size and cache_size > max_memory:
            warnings.append(f"Model cache size ({cache_size}GB) exceeds max memory usage ({max_memory}GB)")
        
        return warnings
    
    def validate_config_file(self, file_path: Path) -> ConfigValidationResult:
        """Validate a single configuration file"""
        self.log(f"Validating: {file_path}")
        
        errors = []
        warnings = []
        
        # Check file exists and is readable
        if not file_path.exists():
            return ConfigValidationResult(str(file_path), False, ["File does not exist"], [])
        
        if not file_path.is_file():
            return ConfigValidationResult(str(file_path), False, ["Path is not a file"], [])
        
        # Validate YAML syntax
        valid_yaml, data, yaml_errors = self.validate_yaml_syntax(file_path)
        errors.extend(yaml_errors)
        
        if not valid_yaml or data is None:
            return ConfigValidationResult(str(file_path), False, errors, warnings)
        
        # Get schema version if available
        schema_version = data.get('config_version', 'unknown')
        
        # Validate structure
        for section_name in self.required_sections:
            section_errors = self.validate_section_structure(data, section_name)
            errors.extend(section_errors)
        
        # Validate field values
        value_errors = self.validate_field_values(data)
        errors.extend(value_errors)
        
        # Validate model references (warnings only)
        model_warnings = self.validate_model_references(data)
        warnings.extend(model_warnings)
        
        # Validate language consistency
        lang_errors = self.validate_language_consistency(data)
        errors.extend(lang_errors)
        
        # Validate hardware consistency (warnings only)
        hw_warnings = self.validate_hardware_consistency(data)
        warnings.extend(hw_warnings)
        
        is_valid = len(errors) == 0
        
        return ConfigValidationResult(
            str(file_path), 
            is_valid, 
            errors, 
            warnings, 
            schema_version
        )
    
    def validate_all_configs(self) -> List[ConfigValidationResult]:
        """Validate all configuration files"""
        config_files = [
            "config/config.yaml.template",
            "config/config.json.template",
            "config/examples/development.yaml",
            "config/examples/production.yaml",
            "config/examples/cpu-only.yaml",
            "config/examples/monitoring-disabled.yaml",
        ]
        
        results = []
        
        for config_file in config_files:
            file_path = self.project_root / config_file
            result = self.validate_config_file(file_path)
            results.append(result)
            self.results.append(result)
        
        return results
    
    def generate_report(self) -> Dict:
        """Generate validation report"""
        valid_count = sum(1 for r in self.results if r.valid)
        invalid_count = len(self.results) - valid_count
        
        total_errors = sum(len(r.errors) for r in self.results)
        total_warnings = sum(len(r.warnings) for r in self.results)
        
        report = {
            "timestamp": datetime.now().isoformat(),
            "summary": {
                "total_files": len(self.results),
                "valid_files": valid_count,
                "invalid_files": invalid_count,
                "total_errors": total_errors,
                "total_warnings": total_warnings,
                "success_rate": (valid_count / len(self.results)) * 100 if self.results else 0
            },
            "files": [
                {
                    "path": r.file_path,
                    "valid": r.valid,
                    "schema_version": r.schema_version,
                    "errors": r.errors,
                    "warnings": r.warnings
                }
                for r in self.results
            ]
        }
        
        return report
    
    def print_summary(self):
        """Print validation summary"""
        print("\n" + "="*60)
        print("CONFIGURATION VALIDATION SUMMARY")
        print("="*60)
        
        for result in self.results:
            status = "✓" if result.valid else "✗"
            file_name = Path(result.file_path).name
            print(f"{status} {file_name}")
            
            if result.errors:
                for error in result.errors:
                    print(f"    ERROR: {error}")
            
            if result.warnings and self.verbose:
                for warning in result.warnings:
                    print(f"    WARNING: {warning}")
        
        valid_count = sum(1 for r in self.results if r.valid)
        total_count = len(self.results)
        
        print(f"\nResults: {valid_count}/{total_count} files valid")
        
        if valid_count == total_count:
            print("✅ All configuration files are valid!")
        else:
            print("❌ Some configuration files have errors")

def main():
    parser = argparse.ArgumentParser(description="Validate Mako configuration files")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    parser.add_argument("--file", "-f", help="Validate specific file")
    parser.add_argument("--output", "-o", help="Output report to file")
    parser.add_argument("--format", choices=["json", "yaml"], default="json", help="Report format")
    
    args = parser.parse_args()
    
    validator = ConfigurationValidator(verbose=args.verbose)
    
    if args.file:
        # Validate single file
        file_path = Path(args.file)
        result = validator.validate_config_file(file_path)
        validator.results = [result]
    else:
        # Validate all configuration files
        validator.validate_all_configs()
    
    # Generate and display report
    report = validator.generate_report()
    validator.print_summary()
    
    # Save report if requested
    if args.output:
        with open(args.output, 'w') as f:
            if args.format == "yaml":
                yaml.dump(report, f, default_flow_style=False)
            else:
                json.dump(report, f, indent=2)
        print(f"\nDetailed report saved to: {args.output}")
    
    # Exit with appropriate code
    invalid_count = report['summary']['invalid_files']
    sys.exit(1 if invalid_count > 0 else 0)

if __name__ == "__main__":
    main()