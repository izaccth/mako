# Deployment Guide

This guide covers deployment of the Real-time Offline Interpretation System using modern Python tooling with `uv` for fast, reliable dependency management.

## Table of Contents

- [System Requirements](#system-requirements)
- [Quick Installation](#quick-installation)
- [Development Setup](#development-setup)
- [Production Deployment](#production-deployment)
- [Building from Source](#building-from-source)
- [Configuration](#configuration)
- [Troubleshooting](#troubleshooting)
- [Performance Optimization](#performance-optimization)

## System Requirements

### Minimum Requirements

- **Operating System**: Ubuntu 24.04 LTS (recommended), Ubuntu 22.04 LTS, or compatible Linux distribution
- **Python**: 3.11 or higher (managed via `uv`)
- **CPU**: Intel i5 or AMD Ryzen 5 (4+ cores)
- **RAM**: 8GB minimum, 16GB recommended
- **Storage**: 10GB free space for models and cache
- **Audio**: Working microphone and speakers/headphones

### Recommended Requirements

- **CPU**: Intel i7 gen 10 or AMD Ryzen 7 (8+ cores)
- **RAM**: 32GB for optimal performance
- **GPU**: NVIDIA RTX 3070 or better with 8GB+ VRAM
- **Storage**: 20GB+ SSD storage for models and cache
- **Audio**: High-quality USB microphone

### System Dependencies

```bash
# Audio system
sudo apt install pulseaudio pulseaudio-utils alsa-utils portaudio19-dev

# GUI dependencies
sudo apt install python3-pyqt6 python3-pyqt6.qtmultimedia

# Build tools
sudo apt install build-essential git curl

# CUDA support (optional, for GPU acceleration)
sudo apt install nvidia-cuda-toolkit
```

## Quick Installation

### Option 1: Using Installation Script (Recommended)

```bash
# Clone the repository
git clone https://github.com/interpretation-team/realtime-offline-interpretation.git
cd realtime-offline-interpretation

# Run installation script
./scripts/install.sh

# For GPU support
./scripts/install.sh --gpu

# For system-wide installation
./scripts/install.sh --system --gpu
```

### Option 2: Manual Installation with uv

```bash
# Install uv if not available
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.cargo/bin:$PATH"

# Install Python 3.11
uv python install 3.11

# Clone and setup
git clone https://github.com/interpretation-team/realtime-offline-interpretation.git
cd realtime-offline-interpretation

# Create virtual environment and install dependencies
uv venv --python 3.11
uv sync

# Install PyTorch with CUDA support (if GPU available)
uv add torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

# Or CPU-only version
uv add torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
```

### Option 3: Install from PyPI (when published)

```bash
# Install uv
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install the package
uv tool install realtime-offline-interpretation

# Or in a project
uv add realtime-offline-interpretation
```

## Development Setup

### Setting up Development Environment

```bash
# Clone repository
git clone https://github.com/interpretation-team/realtime-offline-interpretation.git
cd realtime-offline-interpretation

# Run development setup script
./setup_dev_env.sh

# Or manually with uv
uv python install 3.11
uv venv --python 3.11
uv sync --dev

# Install PyTorch with appropriate backend
uv add torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118  # GPU
# OR
uv add torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu   # CPU
```

### Development Commands

```bash
# Run the application
uv run python -m src.main

# Run tests
uv run pytest

# Run tests with coverage
uv run pytest --cov=src --cov-report=html

# Format code
uv run black src/ tests/

# Type checking
uv run mypy src/

# Add new dependency
uv add <package-name>

# Add development dependency
uv add --dev <package-name>

# Update dependencies
uv sync --upgrade

# Build package
uv build
```

## Production Deployment

### Option 1: Systemd Service (Recommended)

```bash
# Install system-wide
./scripts/install.sh --system --gpu

# Enable and start service
sudo systemctl enable interpretation
sudo systemctl start interpretation

# Check status
sudo systemctl status interpretation

# View logs
journalctl -u interpretation -f
```

### Option 2: Docker Deployment

```dockerfile
# Dockerfile
FROM ubuntu:24.04

# Install system dependencies
RUN apt-get update && apt-get install -y \
    pulseaudio pulseaudio-utils alsa-utils portaudio19-dev \
    python3-pyqt6 python3-pyqt6.qtmultimedia \
    build-essential git curl \
    && rm -rf /var/lib/apt/lists/*

# Install uv
RUN curl -LsSf https://astral.sh/uv/install.sh | sh
ENV PATH="/root/.cargo/bin:$PATH"

# Install Python 3.11
RUN uv python install 3.11

# Copy application
WORKDIR /app
COPY . .

# Install dependencies
RUN uv venv --python 3.11 && \
    uv sync && \
    uv add torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu

# Create necessary directories
RUN mkdir -p /var/cache/interpretation_models/{asr,mt,config}

# Expose any necessary ports (if web interface is added)
# EXPOSE 8080

# Run application
CMD ["uv", "run", "python", "-m", "src.main"]
```

```bash
# Build and run Docker container
docker build -t interpretation-system .
docker run -it --rm \
    --device /dev/snd \
    -e PULSE_RUNTIME_PATH=/mnt/pulse \
    -v /run/user/$(id -u)/pulse:/mnt/pulse \
    -v interpretation_models:/var/cache/interpretation_models \
    interpretation-system
```

### Option 3: Manual Production Setup

```bash
# Create production user
sudo useradd -m -s /bin/bash interpretation
sudo usermod -aG audio interpretation

# Install as production user
sudo -u interpretation bash -c "
cd /home/interpretation
git clone https://github.com/interpretation-team/realtime-offline-interpretation.git
cd realtime-offline-interpretation
./scripts/install.sh --gpu
"

# Create systemd service
sudo tee /etc/systemd/system/interpretation.service > /dev/null <<EOF
[Unit]
Description=Real-time Offline Interpretation System
After=network.target sound.target

[Service]
Type=simple
User=interpretation
Group=interpretation
WorkingDirectory=/home/interpretation/realtime-offline-interpretation
Environment=HOME=/home/interpretation
ExecStart=/home/interpretation/realtime-offline-interpretation/.venv/bin/python -m src.main
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable interpretation
sudo systemctl start interpretation
```

## Building from Source

### Building Packages

```bash
# Build wheel and source distribution
./scripts/build.sh

# Build only wheel
./scripts/build.sh --wheel-only

# Build with clean environment
./scripts/build.sh --clean

# Skip tests during build
./scripts/build.sh --skip-tests
```

### Manual Build Process

```bash
# Ensure development environment is set up
uv sync --dev

# Run tests
uv run pytest

# Build packages
uv build

# Verify built packages
ls -la dist/

# Test wheel installation
uv pip install dist/*.whl
```

### Publishing to PyPI

```bash
# Build packages
uv build

# Publish to PyPI (requires authentication)
uv publish

# Publish to test PyPI
uv publish --repository testpypi
```

## Configuration

### Environment Variables

```bash
# Model cache directory
export MODEL_CACHE_DIR="$HOME/.cache/interpretation_models"

# Log directory
export LOG_DIR="$HOME/.local/share/interpretation/logs"

# Enable debug logging
export LOG_LEVEL="DEBUG"

# GPU device selection
export CUDA_VISIBLE_DEVICES="0"

# Audio device selection
export AUDIO_DEVICE_ID="default"
```

### Configuration Files

The system uses configuration files in the following locations:

- **User config**: `~/.config/interpretation/config.yaml`
- **System config**: `/etc/interpretation/config.yaml`
- **Local config**: `./config/config.yaml`

Example configuration:

```yaml
# config.yaml
audio:
  sample_rate: 16000
  buffer_size: 4096
  device_id: null  # null for default device
  noise_reduction: true

asr:
  primary_model: "pythaiASR"
  fallback_models: ["thonburian_whisper", "faster_whisper"]
  device_preference: "cuda"  # cuda, cpu, auto
  confidence_threshold: 0.7

mt:
  primary_model: "marianmt_opus"
  fallback_models: ["m2m_100", "nllb_200"]
  device_preference: "cuda"
  confidence_threshold: 0.8

system:
  max_memory_usage_gb: 12
  max_gpu_temperature: 75
  enable_logging: true
  log_level: "INFO"

ui:
  theme: "light"  # light, dark, auto
  font_size: 12
  show_confidence: true
```

## Troubleshooting

### Common Issues

#### 1. uv Installation Issues

```bash
# If uv installation fails
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.cargo/bin:$PATH"

# Verify installation
uv --version

# If still not working, install via pip
pip install uv
```

#### 2. Audio Issues

```bash
# Check audio devices
aplay -l
arecord -l

# Test microphone
arecord -d 5 test.wav
aplay test.wav

# Fix PulseAudio issues
pulseaudio --kill
pulseaudio --start

# Check permissions
sudo usermod -aG audio $USER
```

#### 3. GPU Issues

```bash
# Check NVIDIA driver
nvidia-smi

# Check CUDA installation
nvcc --version

# Test PyTorch CUDA
uv run python -c "import torch; print(torch.cuda.is_available())"

# Install CUDA toolkit if missing
sudo apt install nvidia-cuda-toolkit
```

#### 4. Model Loading Issues

```bash
# Clear model cache
rm -rf ~/.cache/interpretation_models/*

# Check disk space
df -h ~/.cache

# Check internet connectivity for model downloads
ping huggingface.co

# Manual model download
uv run python -c "
from transformers import AutoModel
model = AutoModel.from_pretrained('model_name')
"
```

#### 5. GUI Issues

```bash
# Check X11 forwarding (if using SSH)
echo $DISPLAY

# Install GUI dependencies
sudo apt install python3-pyqt6 python3-pyqt6.qtmultimedia

# Test GUI
uv run python -c "
from PyQt6.QtWidgets import QApplication, QLabel
import sys
app = QApplication(sys.argv)
label = QLabel('Test')
label.show()
print('GUI test successful')
"
```

### Performance Issues

#### Memory Optimization

```bash
# Monitor memory usage
uv run python -c "
import psutil
print(f'Memory usage: {psutil.virtual_memory().percent}%')
"

# Reduce model cache size
export MODEL_CACHE_SIZE=2  # Reduce from default 3

# Use CPU-only mode to save GPU memory
export FORCE_CPU_MODE=true
```

#### GPU Optimization

```bash
# Monitor GPU usage
nvidia-smi -l 1

# Check GPU temperature
nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader,nounits

# Reduce GPU memory usage
export CUDA_MEMORY_FRACTION=0.8
```

### Logging and Debugging

```bash
# Enable debug logging
export LOG_LEVEL=DEBUG

# View application logs
tail -f ~/.local/share/interpretation/logs/app.log

# View system service logs
journalctl -u interpretation -f

# Run with verbose output
uv run python -m src.main --verbose
```

## Performance Optimization

### Hardware-Specific Optimizations

#### For Intel i7 gen 10 + RTX 3070 + 32GB RAM

```yaml
# Optimized config.yaml
system:
  max_memory_usage_gb: 12
  max_gpu_temperature: 75
  thread_pool_size: 8
  enable_mixed_precision: true

asr:
  batch_size: 4
  max_sequence_length: 512
  use_gpu_acceleration: true

mt:
  batch_size: 8
  beam_size: 4
  use_gpu_acceleration: true
```

#### CPU-Only Optimization

```yaml
system:
  max_memory_usage_gb: 8
  thread_pool_size: 4
  enable_cpu_optimization: true

asr:
  batch_size: 1
  use_onnx_runtime: true

mt:
  batch_size: 2
  use_quantization: true
```

### Model Selection for Performance

```bash
# Fast but lower quality
export ASR_MODEL="faster_whisper_base"
export MT_MODEL="marianmt_opus"

# Balanced performance and quality
export ASR_MODEL="pythaiASR"
export MT_MODEL="m2m_100"

# High quality but slower
export ASR_MODEL="thonburian_whisper_large"
export MT_MODEL="nllb_200"
```

### Monitoring Performance

```bash
# Real-time performance monitoring
uv run python -c "
from src.config.monitoring import PerformanceMonitor
monitor = PerformanceMonitor()
monitor.start_monitoring()
"

# Generate performance report
uv run python -c "
from src.config.monitoring import generate_performance_report
generate_performance_report()
"
```

## Support and Contributing

### Getting Help

- **Documentation**: Check this deployment guide and README.md
- **Issues**: Report bugs and issues on GitHub
- **Discussions**: Join community discussions for questions

### Contributing

```bash
# Fork and clone the repository
git clone https://github.com/yourusername/realtime-offline-interpretation.git
cd realtime-offline-interpretation

# Set up development environment
./setup_dev_env.sh

# Create feature branch
git checkout -b feature/your-feature

# Make changes and test
uv run pytest

# Format code
uv run black src/ tests/

# Submit pull request
```

### Development Workflow

```bash
# Daily development workflow
uv sync                    # Sync dependencies
uv run pytest            # Run tests
uv run black src/         # Format code
uv run mypy src/          # Type checking
uv run python -m src.main # Test application
```

This deployment guide provides comprehensive instructions for setting up, configuring, and troubleshooting the Real-time Offline Interpretation System using modern Python tooling with `uv`.