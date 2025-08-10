# Setup Guide

This comprehensive guide covers the complete setup process for the Real-time Offline Interpretation System, including model download, validation, and troubleshooting.

## Table of Contents

- [Quick Start](#quick-start)
- [Model Setup](#model-setup)
- [System Configuration](#system-configuration)
- [Validation and Testing](#validation-and-testing)
- [Troubleshooting](#troubleshooting)
- [Advanced Configuration](#advanced-configuration)
- [Performance Optimization](#performance-optimization)

## Quick Start

### 1. System Installation

```bash
# Clone the repository
git clone https://github.com/interpretation-team/realtime-offline-interpretation.git
cd realtime-offline-interpretation

# Install system dependencies and application
./scripts/install.sh --gpu  # Include --gpu for CUDA support

# Or for development setup
./setup_dev_env.sh
```

### 2. Model Setup

```bash
# Run interactive model setup wizard
./scripts/setup_models.sh wizard

# Or download all default models
./scripts/setup_models.sh download --all

# Or download specific models
./scripts/setup_models.sh download --models pythaiASR marianmt_th_en
```

### 3. Validation

```bash
# Test installation
./scripts/test_installation.sh

# Validate models
./scripts/setup_models.sh validate

# Run the application
uv run python -m src.main
```

## Model Setup

### Interactive Setup Wizard

The setup wizard provides a user-friendly way to select and download models based on your system capabilities:

```bash
./scripts/setup_models.sh wizard
```

The wizard will:
1. Analyze your system (RAM, GPU, disk space)
2. Present available models with descriptions
3. Allow you to select models based on your needs
4. Download and validate selected models
5. Provide setup completion summary

### Available Models

#### ASR (Automatic Speech Recognition) Models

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

### Manual Model Management

#### List Available Models

```bash
./scripts/setup_models.sh list
```

#### Download Specific Models

```bash
# Download single model
./scripts/setup_models.sh download --models pythaiASR

# Download multiple models
./scripts/setup_models.sh download --models pythaiASR marianmt_th_en faster_whisper_base

# Download all models
./scripts/setup_models.sh download --all
```

#### Custom Cache Directory

```bash
# Use custom cache directory
./scripts/setup_models.sh wizard --cache-dir /path/to/custom/cache

# Set environment variable
export MODEL_CACHE_DIR="/path/to/custom/cache"
./scripts/setup_models.sh wizard
```

#### Validate Models

```bash
# Validate all models
./scripts/setup_models.sh validate

# Validate with verbose output
./scripts/setup_models.sh validate --verbose
```

#### Clean Cache

```bash
# Clean all cached models
./scripts/setup_models.sh clean

# Clean and restart setup
./scripts/setup_models.sh clean && ./scripts/setup_models.sh wizard
```

## System Configuration

### Hardware-Specific Setup

#### For GPU Systems (NVIDIA RTX 3070+)

```bash
# Install with GPU support
./scripts/install.sh --gpu

# Verify CUDA installation
nvidia-smi
uv run python -c "import torch; print(torch.cuda.is_available())"

# Download GPU-optimized models
./scripts/setup_models.sh download --models pythaiASR m2m100_418M
```

#### For CPU-Only Systems

```bash
# Install without GPU support
./scripts/install.sh

# Download lightweight models
./scripts/setup_models.sh download --models faster_whisper_base marianmt_th_en marianmt_en_th
```

#### For Memory-Constrained Systems (<16GB RAM)

```bash
# Download only essential models
./scripts/setup_models.sh download --models faster_whisper_base marianmt_th_en

# Configure memory limits
export MAX_MEMORY_USAGE_GB=8
```

### Configuration Files

#### System Configuration

Create `~/.config/interpretation/config.yaml`:

```yaml
# System configuration
system:
  max_memory_usage_gb: 12
  max_gpu_temperature: 75
  enable_logging: true
  log_level: "INFO"
  model_cache_size: 3

# Audio configuration
audio:
  sample_rate: 16000
  buffer_size: 4096
  device_id: null  # null for default device
  noise_reduction: true

# ASR configuration
asr:
  primary_model: "pythaiASR"
  fallback_models: ["faster_whisper_base"]
  device_preference: "cuda"  # cuda, cpu, auto
  confidence_threshold: 0.7

# MT configuration
mt:
  primary_model: "marianmt_th_en"
  fallback_models: ["m2m100_418M"]
  device_preference: "cuda"
  confidence_threshold: 0.8

# UI configuration
ui:
  theme: "light"  # light, dark, auto
  font_size: 12
  show_confidence: true
```

#### Model Registry

The model registry is automatically maintained at:
`~/.cache/interpretation_models/config/model_registry.json`

Example registry entry:
```json
{
  "pythaiASR": {
    "name": "pythaiASR",
    "type": "asr",
    "source": "huggingface",
    "model_id": "pythainlp/wav2vec2-large-xlsr-53-th",
    "size_mb": 1200,
    "description": "Thai ASR model based on Wav2Vec2",
    "supported_languages": ["th"],
    "requirements": ["transformers", "torch"],
    "local_path": "/home/user/.cache/interpretation_models/asr/pythaiASR"
  }
}
```

## Validation and Testing

### Installation Testing

```bash
# Basic installation test
./scripts/test_installation.sh

# Full test including model loading
./scripts/test_installation.sh --full

# Skip system dependency checks
./scripts/test_installation.sh --skip-system-check

# Verbose output for debugging
./scripts/test_installation.sh --verbose
```

### Model Validation

```bash
# Validate all models
./scripts/setup_models.sh validate

# Validate specific model type
uv run python -c "
from scripts.setup_models import ModelRegistry, ModelDownloader
registry = ModelRegistry()
downloader = ModelDownloader()

for model in registry.list_models('asr'):
    if downloader.validate_model(model):
        print(f'✅ {model.name}: Valid')
    else:
        print(f'❌ {model.name}: Invalid')
"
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
```

## Troubleshooting

### Common Issues and Solutions

#### 1. Model Download Failures

**Problem**: Models fail to download from Hugging Face Hub

**Solutions**:
```bash
# Check internet connectivity
ping huggingface.co

# Clear Hugging Face cache
rm -rf ~/.cache/huggingface

# Use alternative download method
uv run python -c "
from huggingface_hub import snapshot_download
snapshot_download('pythainlp/wav2vec2-large-xlsr-53-th', local_dir='./test_model')
"

# Check disk space
df -h ~/.cache

# Try with verbose output
./scripts/setup_models.sh download --models pythaiASR --verbose
```

#### 2. Model Validation Failures

**Problem**: Downloaded models fail validation

**Solutions**:
```bash
# Check model files
ls -la ~/.cache/interpretation_models/asr/pythaiASR/

# Verify model integrity
./scripts/setup_models.sh validate --verbose

# Re-download corrupted models
./scripts/setup_models.sh clean
./scripts/setup_models.sh download --models pythaiASR

# Check dependencies
uv run python -c "import transformers, torch; print('Dependencies OK')"
```

#### 3. GPU/CUDA Issues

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

# Install CUDA toolkit
sudo apt install nvidia-cuda-toolkit

# Reinstall PyTorch with CUDA
uv remove torch torchvision torchaudio
uv add torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

#### 4. Audio System Issues

**Problem**: Microphone not detected or audio errors

**Solutions**:
```bash
# Check audio devices
aplay -l
arecord -l

# Test microphone
arecord -d 5 test.wav
aplay test.wav

# Fix PulseAudio
pulseaudio --kill
pulseaudio --start

# Check permissions
sudo usermod -aG audio $USER

# Install audio dependencies
sudo apt install pulseaudio pulseaudio-utils alsa-utils portaudio19-dev

# Test with Python
uv run python -c "
import sounddevice as sd
print('Available devices:')
print(sd.query_devices())
"
```

#### 5. Memory Issues

**Problem**: Out of memory errors during model loading

**Solutions**:
```bash
# Check memory usage
free -h

# Use smaller models
./scripts/setup_models.sh download --models faster_whisper_base marianmt_th_en

# Configure memory limits
export MAX_MEMORY_USAGE_GB=8

# Enable CPU-only mode
export FORCE_CPU_MODE=true

# Monitor memory usage
uv run python -c "
import psutil
print(f'Memory usage: {psutil.virtual_memory().percent}%')
"
```

#### 6. Permission Issues

**Problem**: Permission denied errors during setup

**Solutions**:
```bash
# Fix cache directory permissions
sudo chown -R $USER:$USER ~/.cache/interpretation_models

# Fix installation directory permissions
sudo chown -R $USER:$USER ~/.local/share/interpretation

# Use user installation
./scripts/install.sh  # Don't use --system flag

# Check file permissions
ls -la scripts/
chmod +x scripts/*.sh
```

### Debug Mode

Enable debug mode for detailed troubleshooting:

```bash
# Enable debug logging
export LOG_LEVEL=DEBUG

# Run with verbose output
./scripts/setup_models.sh wizard --verbose

# Check logs
tail -f ~/.local/share/interpretation/logs/setup.log

# Python debug mode
uv run python -c "
import logging
logging.basicConfig(level=logging.DEBUG)
from scripts.setup_models import main
main()
"
```

### Getting Help

#### Log Collection

```bash
# Collect system information
./scripts/test_installation.sh --verbose > system_info.txt 2>&1

# Collect model information
./scripts/setup_models.sh list > model_info.txt

# Collect application logs
cp ~/.local/share/interpretation/logs/* ./logs_backup/
```

#### Support Channels

1. **GitHub Issues**: Report bugs and feature requests
2. **Documentation**: Check README.md and DEPLOYMENT.md
3. **Community**: Join discussions for questions and tips

## Advanced Configuration

### Custom Model Integration

#### Adding Custom Models

```python
# Add custom model to registry
from scripts.setup_models import ModelInfo, ModelRegistry

custom_model = ModelInfo(
    name="custom_thai_asr",
    type="asr",
    source="huggingface",
    model_id="your-org/custom-thai-model",
    size_mb=800,
    description="Custom Thai ASR model",
    supported_languages=["th"],
    requirements=["transformers", "torch"]
)

registry = ModelRegistry()
registry.add_model(custom_model)
```

#### Model Configuration

```yaml
# Custom model configuration
models:
  custom_thai_asr:
    enabled: true
    priority: 1
    device: "cuda"
    batch_size: 4
    max_length: 512
```

### Batch Model Operations

```bash
# Download models in parallel
./scripts/setup_models.sh download --models pythaiASR marianmt_th_en &
./scripts/setup_models.sh download --models faster_whisper_base m2m100_418M &
wait

# Validate all models
for model in pythaiASR marianmt_th_en faster_whisper_base; do
    echo "Validating $model..."
    ./scripts/setup_models.sh validate --models $model
done
```

### Automated Setup Scripts

#### Production Deployment Script

```bash
#!/bin/bash
# production_setup.sh

set -e

echo "Setting up production environment..."

# Install system
./scripts/install.sh --system --gpu

# Download essential models
./scripts/setup_models.sh download --models pythaiASR marianmt_th_en marianmt_en_th

# Validate installation
./scripts/test_installation.sh

# Start service
sudo systemctl enable interpretation
sudo systemctl start interpretation

echo "Production setup complete!"
```

#### Development Setup Script

```bash
#!/bin/bash
# dev_setup.sh

set -e

echo "Setting up development environment..."

# Install development environment
./setup_dev_env.sh

# Download all models for testing
./scripts/setup_models.sh download --all

# Run tests
uv run pytest

echo "Development setup complete!"
```

## Performance Optimization

### Model Selection for Performance

#### Speed-Optimized Setup

```bash
# Fast models for real-time performance
./scripts/setup_models.sh download --models faster_whisper_base marianmt_th_en marianmt_en_th
```

#### Quality-Optimized Setup

```bash
# High-quality models for best results
./scripts/setup_models.sh download --models pythaiASR m2m100_418M
```

#### Balanced Setup

```bash
# Balanced speed and quality
./scripts/setup_models.sh download --models faster_whisper_small marianmt_th_en m2m100_418M
```

### System Optimization

#### GPU Optimization

```bash
# Enable GPU memory optimization
export CUDA_MEMORY_FRACTION=0.8
export PYTORCH_CUDA_ALLOC_CONF=max_split_size_mb:512

# Use mixed precision
export ENABLE_MIXED_PRECISION=true
```

#### CPU Optimization

```bash
# Optimize CPU usage
export OMP_NUM_THREADS=4
export MKL_NUM_THREADS=4

# Enable CPU optimizations
export ENABLE_CPU_OPTIMIZATION=true
```

### Monitoring and Maintenance

#### Performance Monitoring

```bash
# Monitor system resources
uv run python -c "
import psutil, GPUtil
print(f'CPU: {psutil.cpu_percent()}%')
print(f'Memory: {psutil.virtual_memory().percent}%')
for gpu in GPUtil.getGPUs():
    print(f'GPU {gpu.id}: {gpu.load*100:.1f}% ({gpu.temperature}°C)')
"
```

#### Regular Maintenance

```bash
# Weekly maintenance script
#!/bin/bash
# maintenance.sh

# Validate models
./scripts/setup_models.sh validate

# Clean temporary files
find ~/.cache/interpretation_models -name "*.tmp" -delete

# Update models if needed
./scripts/setup_models.sh download --models pythaiASR --force-update

# Run system tests
./scripts/test_installation.sh
```

This comprehensive setup guide provides everything needed to successfully install, configure, and maintain the Real-time Offline Interpretation System with proper model management and troubleshooting support.