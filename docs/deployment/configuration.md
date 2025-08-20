# Mako Configuration Reference

Complete reference for configuring Mako, including all available options, examples, and best practices.

## Table of Contents

1. [Configuration Overview](#configuration-overview)
2. [Configuration Files](#configuration-files)
3. [Configuration Sections](#configuration-sections)
4. [Environment-Specific Configurations](#environment-specific-configurations)
5. [Advanced Configuration](#advanced-configuration)
6. [Configuration Validation](#configuration-validation)
7. [Troubleshooting Configuration Issues](#troubleshooting-configuration-issues)

## Configuration Overview

Mako uses a hierarchical configuration system that supports both YAML and JSON formats. The configuration system is built on dataclass schemas that provide validation and type safety.

### Configuration Hierarchy

Mako loads configuration files in the following order (later files override earlier ones):

1. **Default values** (built into the application)
2. **System-wide configuration**: `/etc/interpretation/config.yaml`
3. **User configuration**: `~/.config/interpretation/config.yaml`
4. **Project configuration**: `./config/config.yaml`
5. **Environment variables** (for specific overrides)

### Configuration Formats

Both YAML and JSON formats are supported:

```bash
# YAML format (recommended)
~/.config/interpretation/config.yaml

# JSON format (alternative)
~/.config/interpretation/config.json
```

## Configuration Files

### Templates and Examples

The `config/` directory contains templates and examples:

```
config/
├── config.yaml.template      # Complete template with all options
├── config.json.template      # JSON version of template
└── examples/
    ├── development.yaml      # Development environment
    ├── production.yaml       # Production environment
    ├── cpu-only.yaml        # CPU-only systems
    └── monitoring-disabled.yaml  # Monitoring disabled
```

### Creating Your Configuration

#### Option 1: Copy Template

```bash
# Copy and customize template
cp config/config.yaml.template ~/.config/interpretation/config.yaml
nano ~/.config/interpretation/config.yaml
```

#### Option 2: Use Example

```bash
# Use development configuration
cp config/examples/development.yaml ~/.config/interpretation/config.yaml

# Use production configuration
cp config/examples/production.yaml ~/.config/interpretation/config.yaml
```

#### Option 3: Generate Default

```bash
# Generate default configuration
uv run python -m src.main --generate-config ~/.config/interpretation/config.yaml
```

## Configuration Sections

### Audio Configuration

Controls audio capture and processing settings.

```yaml
audio:
  sample_rate: 16000              # Audio sample rate in Hz (8000, 16000, 44100, 48000)
  buffer_size: 4096               # Audio buffer size in samples (1024, 2048, 4096, 8192)
  device_id: null                 # Audio device ID (null for default, or specific device ID)
  noise_reduction: true           # Enable noise reduction preprocessing
  vad_threshold: 0.5              # Voice Activity Detection threshold (0.0-1.0)
  silence_timeout_seconds: 2.0    # Seconds of silence before stopping recording
```

#### Audio Device Selection

```bash
# List available audio devices
uv run python -c "
import sounddevice as sd
devices = sd.query_devices()
for i, device in enumerate(devices):
    if device['max_input_channels'] > 0:
        print(f'{i}: {device[\"name\"]} ({device[\"hostapi\"]})')
"

# Use specific device
audio:
  device_id: 5  # Use device ID from list above
```

#### Audio Quality Settings

```yaml
# High quality (more CPU usage)
audio:
  sample_rate: 44100
  buffer_size: 8192
  noise_reduction: true

# Low latency (less CPU usage)
audio:
  sample_rate: 16000
  buffer_size: 1024
  noise_reduction: false

# Balanced (recommended)
audio:
  sample_rate: 16000
  buffer_size: 4096
  noise_reduction: true
```

### ASR (Automatic Speech Recognition) Configuration

Controls speech recognition models and processing.

```yaml
asr:
  primary_model: "pythaiASR"                    # Primary ASR model name
  fallback_models: ["faster_whisper_base"]      # List of fallback models
  device_preference: "cuda"                     # Processing device: cuda, cpu, auto
  confidence_threshold: 0.7                     # Minimum confidence (0.0-1.0)
  language: "th"                               # Source language code
  enable_fallback: true                        # Enable automatic fallback
  timeout_seconds: 30.0                       # Processing timeout
  batch_size: 1                               # Batch processing size
```

#### Available ASR Models

| Model Name | Size | Languages | Device | Description |
|------------|------|-----------|---------|-------------|
| `pythaiASR` | 1.2GB | Thai | GPU/CPU | Best for Thai speech recognition |
| `faster_whisper_base` | 244MB | Multi | GPU/CPU | Fast multilingual model |
| `faster_whisper_small` | 769MB | Multi | GPU/CPU | Better accuracy multilingual |
| `thonburian_whisper` | 1.5GB | Thai | GPU/CPU | Thai-optimized Whisper |

#### ASR Device Configuration

```yaml
# GPU-optimized (recommended for NVIDIA GPUs)
asr:
  device_preference: "cuda"
  batch_size: 4
  primary_model: "pythaiASR"

# CPU-optimized (for systems without GPU)
asr:
  device_preference: "cpu"
  batch_size: 1
  primary_model: "faster_whisper_base"

# Automatic device selection
asr:
  device_preference: "auto"  # Automatically choose best available device
```

### MT (Machine Translation) Configuration

Controls translation models and processing.

```yaml
mt:
  primary_model: "marianmt_th_en"              # Primary translation model
  fallback_models: ["m2m100_418M"]             # List of fallback models
  device_preference: "cuda"                    # Processing device: cuda, cpu, auto
  confidence_threshold: 0.8                    # Minimum confidence (0.0-1.0)
  source_language: "th"                       # Source language code
  target_language: "en"                       # Target language code
  enable_fallback: true                       # Enable automatic fallback
  timeout_seconds: 15.0                       # Processing timeout
  batch_size: 1                              # Batch processing size
```

#### Available MT Models

| Model Name | Size | Language Pairs | Device | Description |
|------------|------|----------------|---------|-------------|
| `marianmt_th_en` | 300MB | Thai→English | GPU/CPU | Fast Thai to English |
| `marianmt_en_th` | 300MB | English→Thai | GPU/CPU | Fast English to Thai |
| `m2m100_418M` | 1.6GB | Multi | GPU/CPU | Facebook multilingual |
| `nllb_200_600M` | 2.4GB | Multi | GPU/CPU | Meta high-quality multilingual |

#### Language Pair Configuration

```yaml
# Thai to English
mt:
  source_language: "th"
  target_language: "en"
  primary_model: "marianmt_th_en"
  fallback_models: ["m2m100_418M"]

# English to Thai
mt:
  source_language: "en"
  target_language: "th"
  primary_model: "marianmt_en_th"
  fallback_models: ["m2m100_418M"]

# Bidirectional (runtime switching)
mt:
  source_language: "auto"  # Detect at runtime
  target_language: "auto"  # Switch based on source
  primary_model: "m2m100_418M"  # Use multilingual model
```

### GUI Configuration

Controls the desktop application interface.

```yaml
gui:
  theme: "light"                    # Theme: light, dark, auto
  font_size: 12                     # Font size in points
  font_family: "Ubuntu"             # Font family name
  show_confidence: true             # Show confidence scores
  window_width: 1200                # Default window width
  window_height: 800                # Default window height
  enable_audio_visualization: true   # Show audio waveform
  auto_scroll: true                 # Auto-scroll to new results
  history_limit: 1000              # Maximum history entries
```

#### Theme Configuration

```yaml
# Light theme
gui:
  theme: "light"
  
# Dark theme
gui:
  theme: "dark"
  
# Auto theme (follows system)
gui:
  theme: "auto"

# Custom theme colors
gui:
  theme: "custom"
  colors:
    background: "#f0f0f0"
    foreground: "#333333"
    accent: "#007acc"
    success: "#28a745"
    warning: "#ffc107"
    error: "#dc3545"
```

### System Configuration

Controls system resource management and performance.

```yaml
system:
  max_memory_usage_gb: 12           # Maximum RAM usage in GB
  max_gpu_temperature: 75           # GPU temperature limit in Celsius
  enable_logging: true              # Enable application logging
  log_level: "INFO"                # Log level: DEBUG, INFO, WARNING, ERROR, CRITICAL
  thread_pool_size: 4              # Number of processing threads
  enable_mixed_precision: false    # Use FP16 for GPU processing
  cleanup_on_exit: true           # Clean up resources on exit
```

#### Performance Tuning

```yaml
# High-performance configuration
system:
  max_memory_usage_gb: 24
  thread_pool_size: 8
  enable_mixed_precision: true
  max_gpu_temperature: 80

# Conservative configuration
system:
  max_memory_usage_gb: 8
  thread_pool_size: 2
  enable_mixed_precision: false
  max_gpu_temperature: 70

# Balanced configuration (recommended)
system:
  max_memory_usage_gb: 12
  thread_pool_size: 4
  enable_mixed_precision: false
  max_gpu_temperature: 75
```

### Logging Configuration

Controls application logging behavior.

```yaml
logging:
  level: "INFO"                                    # Log level
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"  # Log format
  file_logging: true                               # Enable file logging
  console_logging: true                            # Enable console logging
  max_file_size_mb: 10                            # Maximum log file size
  backup_count: 5                                 # Number of backup files
  log_dir: null                                   # Custom log directory (null = default)
```

#### Log Levels

- **DEBUG**: Detailed diagnostic information
- **INFO**: General information about application operation
- **WARNING**: Warning messages for potential issues
- **ERROR**: Error messages for handled exceptions
- **CRITICAL**: Critical errors that may cause application failure

#### Custom Log Configuration

```yaml
# Development logging (verbose)
logging:
  level: "DEBUG"
  format: "%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s"
  file_logging: true
  console_logging: true

# Production logging (minimal)
logging:
  level: "WARNING"
  format: "%(asctime)s - %(levelname)s - %(message)s"
  file_logging: true
  console_logging: false

# Performance logging
logging:
  level: "INFO"
  format: "%(asctime)s - %(name)s - %(message)s"
  max_file_size_mb: 50
  backup_count: 10
```

### Model Management Configuration

Controls model caching and management.

```yaml
model:
  cache_dir: null                   # Model cache directory (null = default)
  max_cache_size_gb: 20            # Maximum cache size in GB
  auto_download: true              # Automatically download missing models
  verify_checksums: true           # Verify model file integrity
  cleanup_on_exit: false          # Clean up models on exit
  preload_models: []               # Models to preload on startup
  lazy_load: true                  # Load models on demand
```

#### Cache Management

```yaml
# Large cache (high-end systems)
model:
  max_cache_size_gb: 50
  preload_models: ["pythaiASR", "marianmt_th_en", "marianmt_en_th"]
  lazy_load: false

# Small cache (resource-constrained systems)
model:
  max_cache_size_gb: 10
  preload_models: []
  lazy_load: true
  cleanup_on_exit: true

# Custom cache location
model:
  cache_dir: "/mnt/ssd/model_cache"
  max_cache_size_gb: 30
```

### Language Configuration

Controls language processing settings.

```yaml
language:
  source: "th"                      # Default source language
  target: "en"                      # Default target language
  supported_languages: ["th", "en"] # List of supported languages
  auto_detect: false               # Enable automatic language detection
  fallback_language: "en"          # Fallback language for detection failures
```

### Monitoring Configuration

Controls performance and system monitoring.

```yaml
monitoring:
  enabled: true                          # Enable/disable monitoring
  log_dir: null                         # Custom log directory (null = default)
  collection_interval_seconds: 5.0      # Metrics collection frequency
  max_metrics_in_memory: 10000          # Maximum metrics to keep in memory
  enable_performance_monitoring: true    # Monitor performance metrics
  enable_system_monitoring: true        # Monitor system resources
  enable_health_monitoring: true        # Monitor component health
  auto_export_interval_hours: 1         # Automatic metrics export frequency
  max_log_files: 10                     # Maximum log files to retain
```

#### Monitoring Levels

```yaml
# Full monitoring (development/debugging)
monitoring:
  enabled: true
  collection_interval_seconds: 1.0
  enable_performance_monitoring: true
  enable_system_monitoring: true
  enable_health_monitoring: true

# Basic monitoring (production)
monitoring:
  enabled: true
  collection_interval_seconds: 10.0
  enable_performance_monitoring: true
  enable_system_monitoring: false
  enable_health_monitoring: true

# Monitoring disabled (minimal overhead)
monitoring:
  enabled: false
```

## Environment-Specific Configurations

### Development Environment

Optimized for development with detailed logging and debugging features:

```yaml
# Development configuration
audio:
  buffer_size: 2048
  vad_threshold: 0.4

asr:
  primary_model: "faster_whisper_base"
  device_preference: "cpu"
  confidence_threshold: 0.6

mt:
  device_preference: "cpu"
  confidence_threshold: 0.7

system:
  max_memory_usage_gb: 8
  log_level: "DEBUG"
  thread_pool_size: 2

logging:
  level: "DEBUG"
  console_logging: true

monitoring:
  collection_interval_seconds: 2.0
  log_dir: "./logs/monitoring"
```

### Production Environment

Optimized for production deployment with performance and reliability:

```yaml
# Production configuration
audio:
  buffer_size: 4096
  noise_reduction: true

asr:
  primary_model: "pythaiASR"
  device_preference: "cuda"
  confidence_threshold: 0.8

mt:
  primary_model: "marianmt_th_en"
  device_preference: "cuda"
  confidence_threshold: 0.85

system:
  max_memory_usage_gb: 16
  log_level: "INFO"
  thread_pool_size: 6
  enable_mixed_precision: true

gui:
  show_confidence: false
  enable_audio_visualization: false

logging:
  level: "INFO"
  console_logging: false
  max_file_size_mb: 20

model:
  cache_dir: "/var/cache/interpretation_models"
  auto_download: false

monitoring:
  log_dir: "/var/log/interpretation/monitoring"
  collection_interval_seconds: 10.0
```

### CPU-Only Environment

Optimized for systems without GPU acceleration:

```yaml
# CPU-only configuration
asr:
  primary_model: "faster_whisper_base"
  device_preference: "cpu"
  batch_size: 1

mt:
  primary_model: "marianmt_th_en"
  device_preference: "cpu"
  batch_size: 1

system:
  max_memory_usage_gb: 8
  thread_pool_size: 6
  enable_mixed_precision: false

model:
  max_cache_size_gb: 10
  preload_models: []
  lazy_load: true
```

### Memory-Constrained Environment

Optimized for systems with limited RAM:

```yaml
# Memory-constrained configuration
system:
  max_memory_usage_gb: 6
  thread_pool_size: 2

model:
  max_cache_size_gb: 4
  cleanup_on_exit: true
  lazy_load: true

asr:
  primary_model: "faster_whisper_base"
  batch_size: 1

mt:
  primary_model: "marianmt_th_en"
  batch_size: 1

monitoring:
  max_metrics_in_memory: 5000
```

## Advanced Configuration

### Environment Variable Overrides

Specific configuration values can be overridden using environment variables:

```bash
# Override log level
export MAKO_LOG_LEVEL=DEBUG

# Override device preference
export MAKO_ASR_DEVICE=cpu
export MAKO_MT_DEVICE=cuda

# Override memory limit
export MAKO_MAX_MEMORY_GB=16

# Override model cache directory
export MAKO_MODEL_CACHE_DIR=/custom/path
```

### Runtime Configuration Changes

Some configuration values can be changed at runtime:

```python
from src.config.manager import ConfigurationManager

# Get configuration manager
config_manager = ConfigurationManager()

# Update configuration
config_manager.update_config({
    'system': {
        'log_level': 'DEBUG'
    },
    'asr': {
        'confidence_threshold': 0.6
    }
})

# Save changes
config_manager.save_config()
```

### Configuration Profiles

Create multiple configuration profiles for different use cases:

```bash
# Create profile directory
mkdir -p ~/.config/interpretation/profiles

# Create profiles
cp config/examples/development.yaml ~/.config/interpretation/profiles/dev.yaml
cp config/examples/production.yaml ~/.config/interpretation/profiles/prod.yaml
cp config/examples/cpu-only.yaml ~/.config/interpretation/profiles/cpu.yaml

# Use specific profile
uv run python -m src.main --config-profile dev
uv run python -m src.main --config-profile prod
```

### Configuration Inheritance

Create base configurations that can be extended:

```yaml
# base.yaml
system: &system_base
  enable_logging: true
  log_level: "INFO"
  thread_pool_size: 4

audio: &audio_base
  sample_rate: 16000
  buffer_size: 4096

# development.yaml
<<: *system_base
<<: *audio_base

system:
  <<: *system_base
  log_level: "DEBUG"
  max_memory_usage_gb: 8

# production.yaml
<<: *system_base
<<: *audio_base

system:
  <<: *system_base
  max_memory_usage_gb: 16
  enable_mixed_precision: true
```

## Configuration Validation

### Automatic Validation

Mako automatically validates configuration on startup:

```bash
# Check configuration validity
uv run python -m src.main --config-check

# Validate specific configuration file
uv run python -m src.main --config-check --config /path/to/config.yaml
```

### Manual Validation

```python
from src.config.manager import ConfigurationManager
from src.config.schemas import ConfigurationSchema

# Load and validate configuration
try:
    config_manager = ConfigurationManager()
    config = config_manager.load_config()
    print("✅ Configuration is valid")
except Exception as e:
    print(f"❌ Configuration error: {e}")
```

### Common Validation Errors

#### Invalid Numeric Values

```yaml
# ❌ Invalid - negative values not allowed
monitoring:
  collection_interval_seconds: -1.0
  max_metrics_in_memory: -100

# ✅ Valid - positive values
monitoring:
  collection_interval_seconds: 5.0
  max_metrics_in_memory: 10000
```

#### Invalid Device Preferences

```yaml
# ❌ Invalid - unsupported device
asr:
  device_preference: "tpu"

# ✅ Valid - supported devices
asr:
  device_preference: "cuda"  # or "cpu" or "auto"
```

#### Invalid Model Names

```yaml
# ❌ Invalid - model doesn't exist
asr:
  primary_model: "nonexistent_model"

# ✅ Valid - available model
asr:
  primary_model: "pythaiASR"
```

## Troubleshooting Configuration Issues

### Configuration Not Loading

**Problem**: Configuration file is not being loaded

**Solutions**:
```bash
# Check file exists and permissions
ls -la ~/.config/interpretation/config.yaml

# Validate YAML syntax
uv run python -c "
import yaml
with open('~/.config/interpretation/config.yaml') as f:
    yaml.safe_load(f)
print('YAML syntax is valid')
"

# Check configuration search paths
uv run python -c "
from src.config.manager import ConfigurationManager
cm = ConfigurationManager()
print('Configuration search paths:')
for path in cm.get_config_paths():
    print(f'  {path}')
"
```

### Invalid Configuration Values

**Problem**: Configuration contains invalid values

**Solutions**:
```bash
# Run configuration validation
uv run python -m src.main --config-check --verbose

# Check specific section
uv run python -c "
from src.config.schemas import MonitoringConfig
config = {'collection_interval_seconds': -1.0}
try:
    MonitoringConfig(**config)
except Exception as e:
    print(f'Validation error: {e}')
"
```

### Configuration Conflicts

**Problem**: Multiple configuration files with conflicting values

**Solutions**:
```bash
# Show effective configuration
uv run python -m src.main --show-config

# Show configuration sources
uv run python -c "
from src.config.manager import ConfigurationManager
cm = ConfigurationManager()
cm.show_config_sources()
"
```

### Reset Configuration

**Problem**: Configuration is corrupted or needs to be reset

**Solutions**:
```bash
# Reset to default configuration
uv run python -m src.main --reset-config

# Backup current configuration
cp ~/.config/interpretation/config.yaml ~/.config/interpretation/config.yaml.backup

# Generate new default configuration
uv run python -m src.main --generate-config ~/.config/interpretation/config.yaml
```

---

## Related Documentation

- **[Installation Guide](installation.md)** - Complete setup instructions
- **[System Requirements](system-requirements.md)** - Hardware and software requirements
- **[Production Checklist](production-checklist.md)** - Production deployment guide
- **[User Manual](../user/user-manual.md)** - Complete usage guide
- **[Configuration Examples](../examples/)** - Ready-to-use configuration templates
- **[Navigation Guide](../NAVIGATION.md)** - Find any documentation quickly

**Last Updated**: 2025-01-16 | **Maintained By**: Mako Development Team