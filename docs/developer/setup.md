# Advanced Setup Guide

This guide covers advanced setup scenarios, production deployment, and specialized configurations for Mako.

> **Note**: For basic installation, see the [Installation Guide](../deployment/installation.md). This guide focuses on advanced use cases.

## Table of Contents

- [Production Deployment](#production-deployment)
- [Advanced Model Management](#advanced-model-management)
- [Performance Optimization](#performance-optimization)
- [Custom Model Integration](#custom-model-integration)
- [Monitoring and Maintenance](#monitoring-and-maintenance)

## Production Deployment

### System-Wide Installation

For production environments, install Mako system-wide:

```bash
# Install system-wide with GPU support
sudo ./scripts/install.sh --system --gpu

# Create system service
sudo tee /etc/systemd/system/mako.service << 'EOF'
[Unit]
Description=Mako Interpretation Service
After=network.target

[Service]
Type=simple
User=mako
Group=mako
WorkingDirectory=/opt/mako
ExecStart=/opt/mako/.venv/bin/python -m src.main --headless
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Enable and start service
sudo systemctl enable mako
sudo systemctl start mako
```

### Production Configuration

Create optimized production configuration:

```bash
# Create production config directory
sudo mkdir -p /etc/interpretation

# Copy production configuration
sudo cp config/examples/production.yaml /etc/interpretation/config.yaml

# Set appropriate permissions
sudo chown -R mako:mako /etc/interpretation
sudo chmod 640 /etc/interpretation/config.yaml
```

### Load Balancing and High Availability

For high-traffic environments, set up multiple Mako instances:

```bash
# Create load balancer configuration (nginx)
sudo tee /etc/nginx/sites-available/mako << 'EOF'
upstream mako_backend {
    server 127.0.0.1:8080;
    server 127.0.0.1:8081;
    server 127.0.0.1:8082;
}

server {
    listen 80;
    server_name mako.example.com;
    
    location / {
        proxy_pass http://mako_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
EOF

# Enable site
sudo ln -s /etc/nginx/sites-available/mako /etc/nginx/sites-enabled/
sudo systemctl reload nginx
```

## Advanced Model Management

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

---

## Related Documentation

- **[Installation Guide](../deployment/installation.md)** - Basic installation instructions
- **[Configuration Reference](../deployment/configuration.md)** - All configuration options
- **[Model Distribution Guide](model-distribution.md)** - Team model management
- **[User Manual](../user/user-manual.md)** - Complete usage guide
- **[Troubleshooting Guide](../user/troubleshooting.md)** - Common issues and solutions
- **[Navigation Guide](../NAVIGATION.md)** - Find any documentation quickly

**Last Updated**: 2025-01-16 | **Maintained By**: Mako Development Team