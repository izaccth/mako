# Production Deployment Guide

This document provides comprehensive instructions for deploying Mako in production environments using modern Python tooling with uv.

## Overview

Mako is a real-time offline interpretation system designed for production deployment on Ubuntu 24.04 systems. This guide covers installation, configuration, monitoring, and maintenance procedures for production environments.

## System Requirements

### Minimum Requirements
- **OS**: Ubuntu 24.04 LTS (recommended), Ubuntu 22.04+ (supported)
- **CPU**: Intel i7 gen 10 or AMD Ryzen 7 3700X equivalent
- **RAM**: 16GB minimum, 32GB recommended
- **Storage**: 50GB free disk space (SSD recommended)
- **Audio**: Microphone input device
- **Network**: Internet connection for initial model download (offline operation thereafter)

### Recommended Production Hardware
- **CPU**: Intel i7 gen 10+ or AMD Ryzen 7 3700X+
- **RAM**: 32GB DDR4
- **GPU**: NVIDIA RTX 3070 or better (optional but recommended)
- **Storage**: 100GB+ SSD with high IOPS
- **Audio**: Professional USB audio interface

### Software Dependencies
- **Python**: 3.11+ (managed via uv)
- **uv**: Latest version (package manager)
- **CUDA**: 11.8+ (for GPU acceleration)
- **System Libraries**: PulseAudio, ALSA, PortAudio, PyQt6

## Installation Methods

### Method 1: Production Package Installation (Recommended)

This method installs Mako from a pre-built wheel package for production use.

```bash
# Download the production installer
wget https://github.com/your-repo/mako/releases/latest/download/install_production.sh
chmod +x install_production.sh

# Install with GPU support (recommended)
sudo ./install_production.sh --system --gpu --service

# Or install for single user
./install_production.sh --gpu
```

**Installation Options:**
- `--system`: System-wide installation (requires sudo)
- `--gpu`: Enable CUDA GPU acceleration
- `--service`: Install as systemd service
- `--wheel PATH`: Install from specific wheel file
- `--no-models`: Skip automatic model download

### Method 2: From Source (Development/Customization)

```bash
# Install system dependencies
sudo apt update
sudo apt install -y \
    pulseaudio pulseaudio-utils alsa-utils portaudio19-dev \
    python3-pyqt6 python3-pyqt6.qtmultimedia \
    build-essential git curl pkg-config \
    libffi-dev libssl-dev libbz2-dev

# Install uv package manager
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.cargo/bin:$PATH"

# Clone and install
git clone https://github.com/your-repo/mako.git
cd mako
uv python install 3.11
uv sync

# Build production package
./scripts/build.sh

# Install from built wheel
./scripts/install_production.sh --wheel dist/mako-*.whl --gpu
```

### Method 3: Docker Deployment

```dockerfile
FROM ubuntu:24.04

# Install system dependencies
RUN apt-get update && apt-get install -y \
    python3.11 python3-pip curl \
    pulseaudio alsa-utils portaudio19-dev \
    python3-pyqt6 python3-pyqt6.qtmultimedia \
    build-essential pkg-config \
    && rm -rf /var/lib/apt/lists/*

# Install uv
RUN curl -LsSf https://astral.sh/uv/install.sh | sh
ENV PATH="/root/.cargo/bin:$PATH"

# Create application user
RUN useradd -m -s /bin/bash mako
USER mako
WORKDIR /home/mako

# Copy application
COPY --chown=mako:mako . /home/mako/mako/
WORKDIR /home/mako/mako

# Install dependencies
RUN uv python install 3.11 && uv sync

# Create entrypoint
COPY docker-entrypoint.sh /usr/local/bin/
ENTRYPOINT ["docker-entrypoint.sh"]
CMD ["uv", "run", "python", "-m", "src.main"]
```

## Configuration

### Production Configuration

Create production configuration at `/etc/mako/config.yaml`:

```yaml
# Production Configuration for Mako
system:
  max_memory_usage_gb: 24
  max_gpu_temperature: 75
  processing_timeout_ms: 2000
  enable_logging: true
  log_level: "INFO"
  model_cache_size: 3

audio:
  sample_rate: 16000
  buffer_size: 4096
  channels: 1
  device_id: null  # Auto-detect
  noise_reduction: true
  auto_gain_control: true

asr:
  primary_model: "pythaiASR"
  fallback_models: ["thonburian_whisper", "faster_whisper"]
  device_preference: "cuda"  # or "cpu"
  confidence_threshold: 0.7
  max_processing_time_ms: 1500

mt:
  primary_model: "marianmt_opus"
  fallback_models: ["m2m_100", "nllb_200"]
  device_preference: "cuda"  # or "cpu"
  confidence_threshold: 0.8
  max_processing_time_ms: 500

ui:
  theme: "light"
  font_size: 12
  show_confidence: true
  show_processing_time: true
  auto_scroll_history: true
  max_history_items: 100

paths:
  model_cache: "/var/cache/mako/models"
  log_dir: "/var/log/mako"
  data_dir: "/var/lib/mako"
```

### Environment Variables

```bash
# Core configuration
export MAKO_CONFIG_DIR="/etc/mako"
export MAKO_CACHE_DIR="/var/cache/mako"
export MAKO_LOG_DIR="/var/log/mako"
export MAKO_DATA_DIR="/var/lib/mako"

# GPU configuration
export CUDA_VISIBLE_DEVICES=0
export CUDA_DEVICE_ORDER=PCI_BUS_ID

# Performance tuning
export OMP_NUM_THREADS=8
export MKL_NUM_THREADS=8
export PYTORCH_CUDA_ALLOC_CONF=max_split_size_mb:512
```

## Model Management

### Automatic Model Setup

Models are automatically downloaded during installation:

```bash
# Manual model setup
python -m mako.scripts.setup_models \
    --cache-dir /var/cache/mako/models \
    --gpu \
    --validate
```

### Model Storage Structure

```
/var/cache/mako/models/
├── asr/
│   ├── pythaiASR/
│   │   ├── model.bin
│   │   ├── config.json
│   │   └── tokenizer.json
│   ├── thonburian_whisper/
│   └── faster_whisper/
├── mt/
│   ├── marianmt_opus/
│   │   ├── th-en/
│   │   └── en-th/
│   ├── m2m_100/
│   └── nllb_200/
└── config/
    ├── model_registry.json
    └── performance_profiles.json
```

### Model Validation

```bash
# Validate all models
mako --validate-models

# Test specific model
mako --test-model pythaiASR --input test_audio.wav
```

## Service Management

### Systemd Service

The production installer creates a systemd service:

```bash
# Service management
sudo systemctl enable mako
sudo systemctl start mako
sudo systemctl status mako
sudo systemctl stop mako
sudo systemctl restart mako

# View logs
sudo journalctl -u mako -f
sudo journalctl -u mako --since "1 hour ago"
```

### Service Configuration

Service file location: `/etc/systemd/system/mako.service`

```ini
[Unit]
Description=Mako - Real-time Offline Interpretation System
After=network.target sound.target graphical-session.target
Wants=graphical-session.target

[Service]
Type=simple
User=mako
Group=mako
WorkingDirectory=/opt/mako
Environment=HOME=/home/mako
Environment=XDG_RUNTIME_DIR=/run/user/1001
Environment=DISPLAY=:0
Environment=MAKO_CONFIG_DIR=/etc/mako
Environment=MAKO_CACHE_DIR=/var/cache/mako
Environment=MAKO_LOG_DIR=/var/log/mako
Environment=MAKO_DATA_DIR=/var/lib/mako
Environment=CUDA_VISIBLE_DEVICES=0
ExecStart=/opt/mako/mako-launcher.sh --headless
Restart=on-failure
RestartSec=10
StandardOutput=journal
StandardError=journal
TimeoutStartSec=120
TimeoutStopSec=30

[Install]
WantedBy=graphical-session.target
```

## Monitoring and Logging

### Log Management

```bash
# Application logs
tail -f /var/log/mako/application.log
tail -f /var/log/mako/performance.log
tail -f /var/log/mako/error.log

# System logs
journalctl -u mako -f

# Log rotation (automatic via logrotate)
sudo logrotate -f /etc/logrotate.d/mako
```

### Performance Monitoring

```bash
# System resources
htop
iotop
nvidia-smi -l 1

# Application metrics
mako --status
mako --performance-report

# Custom monitoring script
#!/bin/bash
while true; do
    echo "$(date): CPU=$(top -bn1 | grep "Cpu(s)" | awk '{print $2}'), GPU=$(nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits)%"
    sleep 60
done
```

### Health Checks

```bash
# Service health
systemctl is-active mako

# Application health
mako --health-check

# Model availability
mako --check-models

# Audio system
aplay -l
pulseaudio --check
```

## Security Configuration

### User and Permissions

```bash
# Create dedicated user
sudo useradd -r -s /bin/false -d /opt/mako mako
sudo usermod -a -G audio mako

# Set permissions
sudo chown -R mako:mako /opt/mako /var/cache/mako /var/log/mako /var/lib/mako
sudo chmod 755 /opt/mako
sudo chmod 644 /etc/mako/config.yaml
```

### Firewall Configuration

```bash
# Basic firewall setup (if needed)
sudo ufw enable
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow ssh

# Application-specific ports (if web interface enabled)
sudo ufw allow 8080/tcp
```

### SELinux/AppArmor (Optional)

```bash
# AppArmor profile for additional security
sudo tee /etc/apparmor.d/mako <<EOF
#include <tunables/global>

/opt/mako/mako-launcher.sh {
  #include <abstractions/base>
  #include <abstractions/python>
  
  /opt/mako/** r,
  /var/cache/mako/** rw,
  /var/log/mako/** rw,
  /var/lib/mako/** rw,
  /etc/mako/** r,
  
  /dev/snd/** rw,
  /proc/asound/** r,
  
  network inet stream,
  network inet dgram,
}
EOF

sudo apparmor_parser -r /etc/apparmor.d/mako
```

## Backup and Recovery

### Backup Strategy

```bash
#!/bin/bash
# backup-mako.sh

BACKUP_DIR="/backup/mako/$(date +%Y%m%d_%H%M%S)"
mkdir -p "$BACKUP_DIR"

# Configuration backup
tar -czf "$BACKUP_DIR/config.tar.gz" /etc/mako/

# Application data backup
tar -czf "$BACKUP_DIR/data.tar.gz" /var/lib/mako/

# Model cache backup (optional - can be re-downloaded)
tar -czf "$BACKUP_DIR/models.tar.gz" /var/cache/mako/models/

# Database backup (if applicable)
# mysqldump -u mako -p mako_db > "$BACKUP_DIR/database.sql"

echo "Backup completed: $BACKUP_DIR"
```

### Recovery Process

```bash
#!/bin/bash
# restore-mako.sh

BACKUP_DIR="$1"
if [ -z "$BACKUP_DIR" ]; then
    echo "Usage: $0 <backup_directory>"
    exit 1
fi

# Stop service
sudo systemctl stop mako

# Restore configuration
sudo tar -xzf "$BACKUP_DIR/config.tar.gz" -C /

# Restore data
sudo tar -xzf "$BACKUP_DIR/data.tar.gz" -C /

# Restore models (if needed)
sudo tar -xzf "$BACKUP_DIR/models.tar.gz" -C /

# Fix permissions
sudo chown -R mako:mako /var/cache/mako /var/log/mako /var/lib/mako

# Start service
sudo systemctl start mako

echo "Recovery completed"
```

## Performance Optimization

### System Tuning

```bash
# CPU governor for performance
echo performance | sudo tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor

# Memory optimization
echo 1 | sudo tee /proc/sys/vm/swappiness
echo 10 | sudo tee /proc/sys/vm/dirty_ratio

# Audio system optimization
echo "default-sample-rate = 16000" | sudo tee -a /etc/pulse/daemon.conf
echo "default-fragments = 4" | sudo tee -a /etc/pulse/daemon.conf
echo "default-fragment-size-msec = 25" | sudo tee -a /etc/pulse/daemon.conf
```

### GPU Optimization

```bash
# GPU persistence mode
sudo nvidia-smi -pm 1

# GPU power limit (adjust based on cooling)
sudo nvidia-smi -pl 250

# GPU memory clock optimization
sudo nvidia-smi -ac 877,1911
```

### Application Tuning

```yaml
# config.yaml optimizations
system:
  max_memory_usage_gb: 28  # Leave 4GB for system
  model_cache_size: 5      # Increase for better performance
  processing_timeout_ms: 1500  # Reduce for faster response

audio:
  buffer_size: 2048        # Reduce for lower latency
  
asr:
  confidence_threshold: 0.6  # Lower for more aggressive processing

mt:
  confidence_threshold: 0.7  # Lower for more aggressive processing
```

## Troubleshooting

### Common Issues and Solutions

#### 1. Service Won't Start

```bash
# Check service status
sudo systemctl status mako

# Check logs
sudo journalctl -u mako --no-pager

# Common fixes
sudo systemctl daemon-reload
sudo systemctl reset-failed mako
sudo systemctl start mako
```

#### 2. Audio Device Issues

```bash
# List audio devices
aplay -l
pactl list sources short

# Restart audio system
pulseaudio --kill
pulseaudio --start

# Check permissions
sudo usermod -a -G audio mako
```

#### 3. GPU Not Detected

```bash
# Check NVIDIA driver
nvidia-smi
lsmod | grep nvidia

# Reinstall CUDA
sudo apt purge nvidia-cuda-toolkit
sudo apt install nvidia-cuda-toolkit
sudo reboot
```

#### 4. Model Loading Errors

```bash
# Check disk space
df -h /var/cache/mako

# Clear model cache
sudo rm -rf /var/cache/mako/models/*
mako --download-models

# Check permissions
sudo chown -R mako:mako /var/cache/mako
```

#### 5. Memory Issues

```bash
# Check memory usage
free -h
ps aux --sort=-%mem | head

# Adjust configuration
# Reduce max_memory_usage_gb in config.yaml
# Reduce model_cache_size
# Enable model swapping
```

### Performance Diagnostics

```bash
# Generate performance report
mako --performance-report > performance_report.txt

# Profile application
mako --profile --duration 300 > profile_report.txt

# System resource monitoring
#!/bin/bash
while true; do
    echo "$(date):"
    echo "  CPU: $(top -bn1 | grep "Cpu(s)" | awk '{print $2}')"
    echo "  Memory: $(free | grep Mem | awk '{printf "%.1f%%", $3/$2 * 100.0}')"
    echo "  GPU: $(nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits)%"
    echo "  GPU Temp: $(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader,nounits)°C"
    echo "  Disk: $(df /var/cache/mako | tail -1 | awk '{print $5}')"
    echo ""
    sleep 60
done
```

## Updates and Maintenance

### Update Process

```bash
# Automated update script
#!/bin/bash
# update-mako.sh

echo "Starting Mako update process..."

# Create backup
./backup-mako.sh

# Stop service
sudo systemctl stop mako

# Download latest release
LATEST_URL=$(curl -s https://api.github.com/repos/your-repo/mako/releases/latest | grep browser_download_url | grep wheel | cut -d'"' -f4)
wget "$LATEST_URL" -O /tmp/mako-latest.whl

# Install update
/opt/mako/venv/bin/pip install --upgrade /tmp/mako-latest.whl

# Update configuration if needed
# (Check for breaking changes in release notes)

# Start service
sudo systemctl start mako

# Verify update
sleep 10
if systemctl is-active --quiet mako; then
    echo "Update successful"
    mako --version
else
    echo "Update failed, check logs"
    sudo journalctl -u mako --no-pager -n 50
fi
```

### Maintenance Tasks

```bash
# Weekly maintenance script
#!/bin/bash
# maintenance-mako.sh

echo "Starting weekly maintenance..."

# Log rotation
sudo logrotate -f /etc/logrotate.d/mako

# Clean old model cache
find /var/cache/mako/models -name "*.tmp" -mtime +7 -delete

# Update system packages
sudo apt update && sudo apt upgrade -y

# Check disk space
DISK_USAGE=$(df /var/cache/mako | tail -1 | awk '{print $5}' | sed 's/%//')
if [ "$DISK_USAGE" -gt 80 ]; then
    echo "Warning: Disk usage is ${DISK_USAGE}%"
    # Clean old logs
    find /var/log/mako -name "*.log.*" -mtime +30 -delete
fi

# Performance check
mako --health-check

echo "Maintenance completed"
```

## Testing Installation

### Installation Validation

```bash
# Run installation test
./scripts/test_installation.sh --full

# Test specific components
mako --test-audio
mako --test-models
mako --test-gpu

# Performance validation
mako --benchmark --duration 60
```

### Continuous Integration

```bash
# CI/CD pipeline test
#!/bin/bash
set -e

# Build package
./scripts/build.sh

# Test installation
./scripts/test_installation.sh

# Run integration tests
uv run pytest tests/integration/

# Performance benchmarks
./scripts/performance_validator.py

echo "CI/CD tests passed"
```

## Support and Documentation

### Getting Help

- **GitHub Issues**: https://github.com/your-repo/mako/issues
- **Documentation**: https://github.com/your-repo/mako/wiki
- **User Manual**: See `docs/USER_MANUAL.md`
- **API Documentation**: See `docs/API.md`

### Reporting Issues

When reporting issues, include:

```bash
# System information
mako --system-info > system_info.txt

# Recent logs
sudo journalctl -u mako --since "1 hour ago" > recent_logs.txt

# Configuration (sanitized)
cat /etc/mako/config.yaml > config.txt

# Performance report
mako --performance-report > performance.txt
```

### Community Resources

- **Discord**: https://discord.gg/mako
- **Forum**: https://forum.mako.ai
- **Stack Overflow**: Tag questions with `mako-interpretation`

This deployment guide provides comprehensive coverage for production deployment of Mako. For additional customization or specific deployment scenarios, consult the development documentation or contact support.