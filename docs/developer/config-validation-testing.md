# Configuration Validation Testing Guide

This document describes the comprehensive configuration validation test suite implemented for the Mako project to ensure all configuration examples are valid and functional.

## Overview

The configuration validation test suite provides automated testing to:

- Verify all example configurations pass validation
- Test that each configuration loads without errors  
- Verify required fields are present in each configuration
- Prevent future configuration validation regressions through CI integration

## Test Suite Components

### 1. Core Test Module

**File**: `tests/test_config_examples_validation.py`

This is the main test module containing comprehensive validation tests:

#### Test Classes

- **`TestConfigurationExamplesValidation`**: Core validation tests
- **`TestConfigurationExamplesIntegration`**: Integration tests with application components
- **`TestConfigurationExamplesPerformance`**: Performance validation tests

#### Key Test Methods

- `test_all_example_configurations_exist()`: Verifies all expected config files exist
- `test_configuration_files_are_valid_yaml()`: Validates YAML syntax
- `test_required_sections_present()`: Checks for required configuration sections
- `test_required_fields_present_*()`: Validates required fields in each section
- `test_configurations_pass_validator()`: Runs configurations through the validator
- `test_validator_reports_100_percent_success()`: Ensures 100% validation success rate

### 2. CI Integration Script

**File**: `scripts/validate_config_examples.py`

A comprehensive validation script designed for CI pipeline integration:

#### Features

- Validates all configuration examples using the ConfigValidator
- Runs pytest validation tests
- Checks for required configuration files
- Generates detailed JSON reports
- Provides exit codes for CI integration

#### Usage

```bash
# Run all validation checks
python scripts/validate_config_examples.py --verbose

# Run specific checks only
python scripts/validate_config_examples.py --check-only files
python scripts/validate_config_examples.py --check-only validation
python scripts/validate_config_examples.py --check-only pytest

# Generate report to specific file
python scripts/validate_config_examples.py --output validation_report.json
```

### 3. GitHub Actions Workflow

**File**: `.github/workflows/config-validation.yml`

Automated CI pipeline that runs on:
- Push to main/develop branches
- Pull requests affecting configuration files
- Manual workflow dispatch

#### Pipeline Stages

1. **validate-config-examples**: Core validation tests
2. **validate-config-loading**: Configuration loading tests
3. **validate-config-startup**: Application startup tests with each config
4. **summary**: Pipeline results summary

### 4. Makefile Targets

**File**: `Makefile`

Convenient targets for local development:

```bash
# Quick configuration check
make config-check

# Run configuration validator
make config-validate

# Run configuration tests
make config-test

# Comprehensive validation
make config-full

# Simulate CI pipeline
make ci-config
```

## Running the Tests

### Local Development

#### Run All Configuration Tests

```bash
# Using pytest directly
python -m pytest tests/test_config_examples_validation.py -v

# Using make target
make config-test
```

#### Run Specific Test Categories

```bash
# Unit tests only
python -m pytest tests/test_config_examples_validation.py -m unit -v

# Integration tests only  
python -m pytest tests/test_config_examples_validation.py -m integration -v

# Performance tests only
python -m pytest tests/test_config_examples_validation.py -m slow -v
```

#### Run Configuration Validator

```bash
# Direct validator execution
python scripts/config_validator.py --verbose

# Using make target
make config-validate
```

#### Comprehensive Validation

```bash
# Run all validation checks
python scripts/validate_config_examples.py --verbose

# Using make target
make config-full
```

### CI Pipeline

The validation runs automatically on:
- Pushes to main/develop branches
- Pull requests affecting configuration files
- Manual workflow triggers

#### Manual CI Trigger

1. Go to the Actions tab in GitHub
2. Select "Configuration Examples Validation" workflow
3. Click "Run workflow"

## Test Coverage

### Configuration Files Tested

- `config/examples/development.yaml`
- `config/examples/production.yaml`
- `config/examples/cpu-only.yaml`
- `config/examples/monitoring-disabled.yaml`

### Validation Checks

#### File Structure
- ✅ All required configuration files exist
- ✅ Files are valid YAML syntax
- ✅ Root structure is a dictionary

#### Required Sections
- ✅ `audio` section present
- ✅ `asr` section present
- ✅ `mt` section present
- ✅ `gui` section present
- ✅ `logging` section present

#### Required Fields

**Audio Section**:
- ✅ `sample_rate` (integer, positive)
- ✅ `chunk_size` (integer, positive)
- ✅ `channels` (integer, positive)

**ASR Section**:
- ✅ `backend` (string, non-empty)
- ✅ `model` (string, non-empty)

**MT Section**:
- ✅ `backend` (string, non-empty)
- ✅ `model` (string, non-empty)

**GUI Section**:
- ✅ `theme` (string, valid value)

**Logging Section**:
- ✅ `level` (string, valid log level)

#### Value Validation
- ✅ Theme values: `light`, `dark`, `auto`
- ✅ Log levels: `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`
- ✅ Sample rates: 8000-48000 Hz
- ✅ Chunk sizes: 512-8192 samples

#### Configuration-Specific Requirements
- ✅ Development config uses DEBUG logging
- ✅ Production config uses pythaiASR backend
- ✅ CPU-only config uses CPU device preference
- ✅ Monitoring-disabled config has monitoring disabled

#### Integration Tests
- ✅ Configurations load with ConfigManager
- ✅ Application can initialize with each config
- ✅ No validation errors in loaded configurations

## Adding New Tests

### Adding a New Validation Test

1. Add test method to appropriate test class in `tests/test_config_examples_validation.py`
2. Use descriptive test name following pattern `test_<what_is_being_tested>`
3. Add appropriate pytest markers (`@pytest.mark.unit`, `@pytest.mark.integration`, etc.)
4. Include clear assertions with helpful error messages

Example:
```python
def test_new_validation_requirement(self, example_config_files):
    """Test that new requirement is met in all configurations."""
    for config_file in example_config_files:
        with open(config_file, 'r') as f:
            config_data = yaml.safe_load(f)
        
        # Add your validation logic here
        assert condition, f"Configuration {config_file.name} fails new requirement"
```

### Adding New Configuration Files

1. Add the new configuration file to `config/examples/`
2. Update the `expected_configs` list in `test_all_example_configurations_exist()`
3. Add any specific requirements for the new config in `test_configuration_specific_requirements()`

### Extending CI Validation

1. Update `scripts/validate_config_examples.py` to include new checks
2. Modify `.github/workflows/config-validation.yml` if new workflow steps are needed
3. Add new make targets to `Makefile` if convenient shortcuts are desired

## Troubleshooting

### Common Test Failures

#### Missing Required Fields
```
AssertionError: Configuration development.yaml missing required ASR field: backend
```
**Solution**: Add the missing field to the configuration file.

#### Invalid Field Values
```
AssertionError: Invalid theme 'custom' in production.yaml. Valid options: ['light', 'dark', 'auto']
```
**Solution**: Use a valid value from the allowed options.

#### YAML Syntax Errors
```
yaml.scanner.ScannerError: while scanning a simple key
```
**Solution**: Fix YAML syntax in the configuration file.

#### Validator Import Errors
```
ImportError: No module named 'config_validator'
```
**Solution**: Ensure you're running from the project root and dependencies are installed.

### Debugging Test Failures

1. **Run with verbose output**:
   ```bash
   python -m pytest tests/test_config_examples_validation.py -v -s
   ```

2. **Run specific failing test**:
   ```bash
   python -m pytest tests/test_config_examples_validation.py::TestClass::test_method -v
   ```

3. **Check configuration validator output**:
   ```bash
   python scripts/config_validator.py --verbose
   ```

4. **Generate detailed validation report**:
   ```bash
   python scripts/validate_config_examples.py --verbose --output debug_report.json
   cat debug_report.json | jq '.'
   ```

## Best Practices

### Test Development
- Write tests that are specific and focused on one aspect
- Use descriptive test names and error messages
- Include both positive and negative test cases
- Mock external dependencies in unit tests

### Configuration Management
- Keep configuration examples up-to-date with schema changes
- Test configurations with realistic values
- Document configuration-specific requirements
- Maintain consistency across similar configurations

### CI Integration
- Ensure tests are fast and reliable
- Provide clear failure messages for CI debugging
- Generate artifacts for failed builds
- Use appropriate test markers for different test types

## Related Documentation

- [Configuration Management Guide](../user/configuration.md)
- [Development Setup Guide](setup.md)
- [Testing Guidelines](testing.md)
- [CI/CD Pipeline Documentation](../deployment/ci-cd.md)