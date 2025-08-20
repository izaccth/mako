# Mako Installation Guide

Complete installation and setup guide for Mako, a real-time offline interpretation system for Thai-English language pairs.

## Table of Contents

1. [Quick Start](#quick-start)
2. [System Requirements](#system-requirements)
3. [Installation Methods](#installation-methods)
4. [Model Setup](#model-setup)
5. [Configuration](#configuration)
6. [Validation and Testing](#validation-and-testing)
7. [Troubleshooting](#troubleshooting)

## Quick Start

For users who want to get started immediately:

```bash
# Clone the repository
git clone https://github.com/izaccth/mako.git
cd mako

# Run automated setup script
./setup_dev_env.sh

# Start the application
uv run python -m src.main
```

This will:
- Install uv package manager
- Install Python 3.11 and create virtual environment
- Install all dependencies (with GPU support if available)
- Set up necessary directories
- Run validation tests
- Be ready to download models and launch the application

## System Requirements

### Minimum Requirements

- **Operating System**: Ubuntu 24.04 LTS (recommended) or Ubuntu 22.04+
- **Processor**: Intel i5 or AMD Ryzen 5 (4+ cores)
- **Memory**: 8GB RAM
- **Storage**: 10GB free space for models and cache
- **Audio**: Working microphone and speakers/headphones
- **Internet**: Required only for initial model download

### Recommended Requirements

- **Operating System**: Ubuntu 24.04 LTS
- **Processor**: Intel i7 gen 10+ or AMD Ryzen 7 3700X+
- **Memory**: 32GB RAM (system uses up to 12GB)
- **Graphics**: NVIDIA RTX 3070 or equivalent (8GB+ VRAM)
- **Storage**: 20GB+ SSD storage
- **Audio**: High-quality USB microphone
- **Internet**: Broadband connection for model downloads

### Software Dependencies

- **Python**: 3.11+ (managed via uv)
- **uv**: Package manager (installed automatically)
- **CUDA**: 11.8+ (for GPU acceleration, optional)
- **Audio System**: PulseAudio with ALSA support

## Installation Methods

### Method 1: Automated Setup (Recommended)

The automated setup script handles all dependencies and configuration:

```bash
# Clone repository
git clone https://github.com/izaccth/mako.git
cd mako

# Run setup script
./setup_dev_env.sh
```

This script will:
- Install uv package manager
- Install Python 3.11
- Create virtual environment
- Install all dependencies
- Set up system dependencies
- Download essential models
- Run validation tests

### Method 2: Manual Installation with uv

For users who prefer manual control over the installation process:

#### Step 1: Install System Dependencies

```bash
# Update package list
sudo apt update

# Install audio system dependencies
sudo apt install -y pulseaudio pulseaudio-utils alsa-utils portaudio19-dev

# Install GUI framework dependencies
sudo apt install -y python3-pyqt6 python3-pyqt6.qtmultimedia

# Install Qt platform libraries
sudo apt install -y libxcb1-dev libxcb-cursor-dev libxcb-xinerama0-dev
sudo apt install -y libwayland-dev libxkbcommon-dev  # Optional: Wayland support

# Install development tools
sudo apt install -y build-essential git curl
```

#### Step 2: Install uv Package Manager

```bash
# Install uv
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.cargo/bin:$PATH"

# Verify installation
uv --version
```

#### Step 3: Set Up Python Environment

```bash
# Clone repository
git clone https://github.com/izaccth/mako.git
cd mako

# Install Python 3.11 and create virtual environment
uv python install 3.11
uv sync
```

#### Step 4: Install PyTorch

Choose the appropriate PyTorch installation based on your hardware:

```bash
# For CUDA-enabled systems (recommended)
uv add torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

# For CPU-only systems
uv add torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
```

#### Step 5: Install Optional GPU Support

For systems with NVIDIA GPUs:

```bash
# Install CUDA toolkit (optional, for GPU acceleration)
sudo apt install nvidia-cuda-toolkit

# Verify CUDA installation
nvidia-smi
```

### Method 3: Development Setup

For developers who need additional development tools:

```bash
# Clone repository
git clone https://github.com/izaccth/mako.git
cd mako

# Install development environment
./setup_dev_env.sh

# Install additional development dependencies
uv sync --all-extras

# Verify development setup
uv run pytest tests/ -v
```

## Model Setup

Mako requires AI models for speech recognition (ASR) and machine translation (MT). The model setup process is automated but can be customized based on your needs.

### Automated Model Setup

```bash
# Run interactive model setup wizard
./scripts/setup_models.sh wizard
```

The wizard will:
1. Analyze your system capabilities
2. Recommend appropriate models
3. Download and validate selected models
4. Configure model registry

### Manual Model Selection

#### Essential Models (Minimum Setup)

For basic functionality with minimal storage requirements:

```bash
./scripts/setup_models.sh download --models faster_whisper_base marianmt_th_en marianmt_en_th
```

#### Recommended Models (Balanced Setup)

For good quality with reasonable resource usage:

```bash
./scripts/setup_models.sh download --models pythaiASR marianmt_th_en marianmt_en_th faster_whisper_base
```

#### Complete Models (Full Setup)

For maximum quality and language support:

```bash
./scripts/setup_models.sh download --all
```

### Available Models

#### ASR (Speech Recognition) Models

| Model | Size | Languages | Description | Use Case |
|-------|------|-----------|-------------|----------|
| `pythaiASR` | 1.2GB | Thai | Wav2Vec2-based Thai ASR | Best for Thai speech |
| `faster_whisper_base` | 244MB | Multi | Fast Whisper base model | Balanced speed/quality |
| `faster_whisper_small` | 769MB | Multi | Fast Whisper small model | Better accuracy |

#### MT (Machine Translation) Models

| Model | Size | Languages | Description | Use Case |
|-------|------|-----------|-------------|----------|
| `marianmt_th_en` | 300MB | Thai→English | OPUS Thai-English | Fast Thai to English |
| `marianmt_en_th` | 300MB | English→Thai | OPUS English-Thai | Fast English to Thai |
| `m2m100_418M` | 1.6GB | Multi | Facebook M2M-100 | Multilingual support |
| `nllb_200_600M` | 2.4GB | Multi | Meta NLLB-200 | High-quality multilingual |

### Model Management Commands

```bash
# List available models
./scripts/setup_models.sh list

# Validate installed models
./scripts/setup_models.sh validate

# Clean model cache
./scripts/setup_models.sh clean

# Update specific model
./scripts/setup_models.sh download --models pythaiASR --force-update
```

## Configuration

Mako uses a comprehensive configuration system with YAML or JSON files. Configuration can be customized for different use cases and environments.

### Configuration Locations

Mako looks for configuration files in this order:
1. `./config/config.yaml` (local to project)
2. `~/.config/interpretation/config.yaml` (user-specific)
3. `/etc/interpretation/config.yaml` (system-wide)

### Quick Configuration Setup

#### Copy a Template

```bash
# Copy and customize the main template
cp config/config.yaml.template ~/.config/interpretation/config.yaml

# Edit configuration
nano ~/.config/interpretation/config.yaml
```

#### Use Pre-configured Examples

```bash
# Development configuration (CPU-only, debug logging)
cp config/examples/development.yaml ~/.config/interpretation/config.yaml

# Production configuration (GPU-enabled, optimized)
cp config/examples/production.yaml ~/.config/interpretation/config.yaml

# CPU-only configuration
cp config/examples/cpu-only.yaml ~/.config/interpretation/config.yaml

# Monitoring-disabled configuration
cp config/examples/monitoring-disabled.yaml ~/.config/interpretation/config.yaml
```

### Key Configuration Sections

#### System Resources

```yaml
system:
  max_memory_usage_gb: 12        # Maximum RAM usage
  max_gpu_temperature: 75        # GPU temperature limit
  enable_logging: true           # Enable application logging
  log_level: "INFO"             # Logging verbosity
  thread_pool_size: 4           # Processing threads
```

#### Audio Processing

```yaml
audio:
  sample_rate: 16000            # Audio sample rate (Hz)
  buffer_size: 4096             # Audio buffer size
  device_id: null               # Audio device (null = default)
  noise_reduction: true         # Enable noise reduction
  vad_threshold: 0.5            # Voice activity detection threshold
```

#### ASR Configuration

```yaml
asr:
  primary_model: "pythaiASR"    # Primary ASR model
  fallback_models: ["faster_whisper_base"]  # Fallback models
  device_preference: "cuda"     # Processing device (cuda/cpu/auto)
  confidence_threshold: 0.7     # Minimum confidence for results
  language: "th"                # Source language
```

#### MT Configuration

```yaml
mt:
  primary_model: "marianmt_th_en"  # Primary translation model
  fallback_models: ["m2m100_418M"]  # Fallback models
  device_preference: "cuda"        # Processing device
  confidence_threshold: 0.8        # Minimum confidence for results
  source_language: "th"            # Source language
  target_language: "en"            # Target language
```

#### Monitoring Configuration

```yaml
monitoring:
  enabled: true                          # Enable monitoring
  log_dir: null                         # Log directory (null = default)
  collection_interval_seconds: 5.0      # Metrics collection frequency
  enable_performance_monitoring: true    # Performance metrics
  enable_system_monitoring: true        # System resource monitoring
  enable_health_monitoring: true        # Component health monitoring
```

### Hardware-Specific Configuration

#### For GPU Systems

```yaml
system:
  max_memory_usage_gb: 16
  enable_mixed_precision: true

asr:
  device_preference: "cuda"

mt:
  device_preference: "cuda"
```

#### For CPU-Only Systems

```yaml
system:
  max_memory_usage_gb: 8
  thread_pool_size: 6

asr:
  device_preference: "cpu"
  primary_model: "faster_whisper_base"

mt:
  device_preference: "cpu"
```

#### For Memory-Constrained Systems

```yaml
system:
  max_memory_usage_gb: 6

model:
  max_cache_size_gb: 8
  cleanup_on_exit: true

asr:
  primary_model: "faster_whisper_base"

mt:
  primary_model: "marianmt_th_en"
```

## Validation and Testing

### Installation Validation

After installation, validate that everything is working correctly:

```bash
# Comprehensive installation validation
./scripts/validate_installation.py --verbose

# Test setup instructions
./scripts/test_setup_instructions.py --verbose

# Basic installation test (legacy)
./scripts/test_installation.sh --verbose
```

### Configuration Validation

```bash
# Validate all configuration files
./scripts/validate_configuration.py --verbose

# Validate specific configuration file
./scripts/validate_configuration.py --file config/examples/production.yaml

# Generate validation report
./scripts/validate_configuration.py --output config_validation_report.json
```

### Model Validation

```bash
# Validate all installed models
./scripts/setup_models.sh validate

# Validate specific models
./scripts/setup_models.sh validate --models pythaiASR marianmt_th_en

# List available models
./scripts/setup_models.sh list
```

### Application Testing

```bash
# Test application startup
uv run python -c "from src import main; print('Application import successful')"

# Test configuration loading
uv run python -c "
from src.config.manager import ConfigurationManager
cm = ConfigurationManager()
print('Configuration loaded successfully')
"

# Test audio system
uv run python -c "
import sounddevice as sd
devices = sd.query_devices()
print(f'Audio devices found: {len(devices)}')
"

# Run full test suite
uv run pytest tests/ -v --tb=short
```

### Performance Testing

```bash
# Monitor system resources
uv run python -c "
import psutil
print(f'CPU: {psutil.cpu_percent()}%')
print(f'Memory: {psutil.virtual_memory().percent}%')
if hasattr(psutil, 'sensors_temperatures'):
    temps = psutil.sensors_temperatures()
    if temps: print(f'Temperatures: {temps}')
"

# Test GPU if available
nvidia-smi --query-gpu=name,memory.total,memory.used,temperature.gpu --format=csv
```

## Troubleshooting

### Common Installation Issues

#### 1. uv Installation Fails

**Problem**: uv package manager installation fails

**Solutions**:
```bash
# Alternative installation method
pip install uv

# Or use system package manager
sudo apt install uv  # If available in repositories

# Manual installation
wget https://github.com/astral-sh/uv/releases/latest/download/uv-x86_64-unknown-linux-gnu.tar.gz
tar -xzf uv-x86_64-unknown-linux-gnu.tar.gz
sudo mv uv /usr/local/bin/
```

#### 2. Audio System Issues

**Problem**: Audio devices not detected or microphone not working

**Solutions**:
```bash
# Check audio devices
aplay -l
arecord -l

# Test microphone
arecord -d 5 test.wav && aplay test.wav

# Restart PulseAudio
pulseaudio --kill
pulseaudio --start

# Check user permissions
sudo usermod -aG audio $USER
# Log out and back in

# Install missing audio packages
sudo apt install pulseaudio pulseaudio-utils alsa-utils portaudio19-dev
```

#### 3. Model Download Failures

**Problem**: Models fail to download from Hugging Face Hub

**Solutions**:
```bash
# Check internet connectivity
ping huggingface.co

# Clear Hugging Face cache
rm -rf ~/.cache/huggingface

# Check disk space
df -h ~/.cache

# Try manual download
uv run python -c "
from huggingface_hub import snapshot_download
snapshot_download('pythainlp/wav2vec2-large-xlsr-53-th', local_dir='./test_model')
"

# Use alternative download method
./scripts/setup_models.sh download --models pythaiASR --verbose
```

#### 4. GPU/CUDA Issues

**Problem**: CUDA not detected or GPU memory errors

**Solutions**:
```bash
# Check NVIDIA driver
nvidia-smi

# Check CUDA installation
nvcc --version

# Test PyTorch CUDA
uv run python -c "
import torch
print(f'CUDA available: {torch.cuda.is_available()}')
print(f'CUDA devices: {torch.cuda.device_count()}')
"

# Reinstall PyTorch with CUDA
uv remove torch torchvision torchaudio
uv add torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

# Install CUDA toolkit if missing
sudo apt install nvidia-cuda-toolkit
```

#### 5. Permission Issues

**Problem**: Permission denied errors during setup

**Solutions**:
```bash
# Fix cache directory permissions
sudo chown -R $USER:$USER ~/.cache/interpretation_models

# Fix installation directory permissions
sudo chown -R $USER:$USER ~/.local/share/interpretation

# Ensure scripts are executable
chmod +x scripts/*.sh

# Check file permissions
ls -la scripts/
```

#### 6. Memory Issues

**Problem**: Out of memory errors during model loading

**Solutions**:
```bash
# Check available memory
free -h

# Use smaller models
./scripts/setup_models.sh download --models faster_whisper_base marianmt_th_en

# Configure memory limits
export MAX_MEMORY_USAGE_GB=8

# Enable CPU-only mode
export FORCE_CPU_MODE=true

# Close other applications
# Restart system if necessary
```

#### 7. GUI Platform Issues

**Problem**: GUI won't start, Qt platform plugin errors

**Solutions**:
```bash
# Run comprehensive GUI diagnostics
uv run python -m src.main --gui-diagnostics

# Install missing Qt dependencies (Ubuntu/Debian)
sudo apt-get install python3-pyqt6 libxcb-cursor0-dev

# Try different Qt platform plugins
QT_QPA_PLATFORM=xcb uv run python -m src.main
QT_QPA_PLATFORM=wayland uv run python -m src.main

# Use headless mode as fallback
uv run python -m src.main --headless

# Enable Qt debugging
QT_DEBUG_PLUGINS=1 uv run python -m src.main
```

For detailed GUI troubleshooting, see the [GUI Platform Compatibility Guide](gui-platform-compatibility.md).

### Getting Help

#### Debug Information Collection

```bash
# Collect system information
./scripts/test_installation.sh --verbose > system_info.txt 2>&1

# Collect model information
./scripts/setup_models.sh list > model_info.txt

# Collect application logs
mkdir -p logs_backup
cp ~/.local/share/interpretation/logs/* logs_backup/ 2>/dev/null || true
```

#### Support Channels

1. **GitHub Issues**: Report bugs and feature requests at https://github.com/izaccth/mako/issues
2. **Documentation**: Check README.md, USER_MANUAL.md, and other guides
3. **Community**: Join discussions for questions and tips

#### Log Files

- **Application Logs**: `~/.local/share/interpretation/logs/`
- **Error Logs**: `~/.local/share/interpretation/logs/error.log`
- **Setup Logs**: `~/.local/share/interpretation/logs/setup.log`

### Advanced Troubleshooting

#### Debug Mode

```bash
# Enable debug logging
export LOG_LEVEL=DEBUG

# Run with verbose output
./scripts/setup_models.sh wizard --verbose

# Check detailed logs
tail -f ~/.local/share/interpretation/logs/setup.log
```

#### Clean Installation

If all else fails, perform a clean installation:

```bash
# Remove existing installation
rm -rf ~/.cache/interpretation_models
rm -rf ~/.local/share/interpretation
rm -rf ~/.config/interpretation

# Remove virtual environment
uv clean

# Start fresh installation
./setup_dev_env.sh
```

---

## Related Documentation

- **[User Manual](../user/user-manual.md)** - Complete usage guide after installation
- **[Configuration Reference](configuration.md)** - All configuration options
- **[System Requirements](system-requirements.md)** - Hardware and software requirements
- **[Production Checklist](production-checklist.md)** - Production deployment guide
- **[Troubleshooting Guide](../user/troubleshooting.md)** - Additional troubleshooting help
- **[Navigation Guide](../NAVIGATION.md)** - Find any documentation quickly

**Last Updated**: 2025-01-16 | **Maintained By**: Mako Development Team