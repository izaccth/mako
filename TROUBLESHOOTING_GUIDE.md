# Troubleshooting Guide

This guide provides solutions for common issues encountered during deployment and operation of the Real-time Thai-English Interpretation System.

## Quick Diagnostic Commands

Run these commands to quickly diagnose system status:

```bash
# System validation
uv run python scripts/validate_production_deployment.py --verbose

# Check Python environment
uv run python --version
uv --version

# Check dependencies
uv run python -c "import torch, transformers, PyQt6, sounddevice; print('Core dependencies OK')"

# Check audio system
uv run python -c "import sounddevice as sd; print(f'Audio devices: {len(sd.query_devices())}')"

# Check GPU
nvidia-smi
uv run python -c "import torch; print(f'CUDA: {torch.cuda.is_available()}')"
```

## Installation Issues

### uv Package Manager Issues

**Problem**: `uv: command not found`
```bash
# Solution: Install uv
curl -LsSf https://astral.sh/uv/install.sh | sh
source ~/.bashrc  # or restart terminal
```

**Problem**: `uv sync` fails with permission errors
```bash
# Solution: Check permissions and clean cache
rm -rf .venv
uv cache clean
uv venv
uv sync
```

**Problem**: Dependency conflicts during `uv add`
```bash
# Solution: Update and resolve conflicts
uv sync --upgrade
uv add <package> --resolution=highest
```

### Python Environment Issues

**Problem**: Wrong Python version
```bash
# Check current version
python3 --version

# Install correct version with uv
uv python install 3.11
uv python pin 3.11

# Recreate environment
rm -rf .venv
uv venv --python 3.11
uv sync
```

**Problem**: Virtual environment not activated
```bash
# With uv, you don't need to manually activate
# Always use: uv run <command>
uv run python -m src.main
```

### Dependency Installation Issues

**Problem**: PyTorch CUDA installation fails
```bash
# Solution: Install with specific CUDA version
uv add torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

# Verify installation
uv run python -c "import torch; print(torch.cuda.is_available())"
```

**Problem**: PyQt6 installation issues on Ubuntu
```bash
# Solution: Install system dependencies first
sudo apt update
sudo apt install python3-pyqt6 python3-pyqt6.qtmultimedia
sudo apt install qt6-base-dev qt6-tools-dev

# Then install Python package
uv add PyQt6
```

**Problem**: Audio dependencies fail to install
```bash
# Solution: Install system audio libraries
sudo apt install portaudio19-dev python3-pyaudio
sudo apt install pulseaudio pulseaudio-utils alsa-utils

# Then install Python packages
uv add sounddevice librosa
```

## Audio System Issues

### Microphone Detection Issues

**Problem**: No audio input devices detected
```bash
# Diagnosis
arecord -l  # List audio devices
pulseaudio --check  # Check PulseAudio status

# Solutions
sudo systemctl restart pulseaudio
sudo alsa force-reload

# Test with Python
uv run python -c "import sounddevice as sd; print(sd.query_devices())"
```

**Problem**: Permission denied accessing audio device
```bash
# Solution: Add user to audio group
sudo usermod -a -G audio $USER
# Logout and login again

# Or check device permissions
ls -l /dev/snd/
```

**Problem**: Audio quality is poor or distorted
```bash
# Check audio levels
alsamixer

# Test recording quality
arecord -f cd -d 5 test.wav
aplay test.wav

# Adjust sample rate in application settings
# Default: 16kHz, try 44.1kHz for better quality
```

### PulseAudio Issues

**Problem**: PulseAudio not running
```bash
# Start PulseAudio
pulseaudio --start

# Check status
pulseaudio --check
echo $?  # Should return 0 if running

# Restart if needed
pulseaudio --kill
pulseaudio --start
```

**Problem**: Audio device conflicts
```bash
# List PulseAudio devices
pactl list sources short
pactl list sinks short

# Set default device
pactl set-default-source <source_name>
pactl set-default-sink <sink_name>
```

## Model and AI Issues

### Model Download Issues

**Problem**: Models fail to download
```bash
# Check internet connection
ping huggingface.co

# Check disk space
df -h

# Clear cache and retry
rm -rf ~/.cache/huggingface
rm -rf ~/.cache/interpretation_models
uv run python scripts/setup_models.py
```

**Problem**: Model loading fails with CUDA errors
```bash
# Check CUDA installation
nvidia-smi
nvcc --version

# Test PyTorch CUDA
uv run python -c "import torch; print(torch.cuda.is_available(), torch.version.cuda)"

# Force CPU mode if GPU issues persist
export CUDA_VISIBLE_DEVICES=""
uv run python -m src.main
```

**Problem**: Out of memory errors during model loading
```bash
# Check available memory
free -h
nvidia-smi  # For GPU memory

# Solutions:
# 1. Close other applications
# 2. Use smaller models
# 3. Enable model offloading
# 4. Increase swap space (not recommended for production)
```

### ASR (Speech Recognition) Issues

**Problem**: Poor Thai speech recognition accuracy
```bash
# Solutions:
# 1. Check microphone quality and positioning
# 2. Reduce background noise
# 3. Speak clearly and at moderate pace
# 4. Try different ASR models in settings
# 5. Adjust confidence thresholds
```

**Problem**: ASR processing is too slow
```bash
# Check model being used
# PyThaiASR: ~800-1200ms (fastest for Thai)
# Whisper models: ~1000-1500ms
# Faster-Whisper: ~600-1000ms (fastest overall)

# Enable GPU acceleration
uv run python -c "import torch; print(f'GPU available: {torch.cuda.is_available()}')"

# Monitor resource usage
htop
nvidia-smi -l 1
```

### MT (Machine Translation) Issues

**Problem**: Poor translation quality
```bash
# Solutions:
# 1. Try different MT models:
#    - MarianMT: Best for Thai-English pairs
#    - M2M-100: Good multilingual support
#    - NLLB-200: Comprehensive language coverage
# 2. Check input text quality from ASR
# 3. Adjust confidence thresholds
```

**Problem**: Translation is too slow
```bash
# Check model performance:
# MarianMT: ~200-400ms (fastest)
# M2M-100: ~300-500ms
# NLLB-200: ~400-600ms (slowest but most comprehensive)

# Enable batch processing for better throughput
# Monitor GPU utilization
```

## GPU and Performance Issues

### NVIDIA Driver Issues

**Problem**: `nvidia-smi` command not found
```bash
# Install NVIDIA drivers
sudo apt update
sudo apt install nvidia-driver-535  # or latest version
sudo reboot

# Verify installation
nvidia-smi
```

**Problem**: CUDA version mismatch
```bash
# Check CUDA versions
nvcc --version  # CUDA toolkit version
nvidia-smi  # Driver CUDA version

# Install compatible PyTorch version
uv add torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

**Problem**: GPU memory errors
```bash
# Check GPU memory usage
nvidia-smi

# Solutions:
# 1. Reduce batch sizes
# 2. Use model offloading
# 3. Clear GPU cache
uv run python -c "import torch; torch.cuda.empty_cache()"
```

### Performance Issues

**Problem**: High CPU usage
```bash
# Monitor CPU usage
htop
top -p $(pgrep -f "python.*src.main")

# Solutions:
# 1. Enable GPU acceleration
# 2. Reduce concurrent processing
# 3. Use lighter models
# 4. Optimize audio buffer sizes
```

**Problem**: Memory leaks
```bash
# Monitor memory usage over time
watch -n 5 'ps aux | grep python | grep -v grep'

# Solutions:
# 1. Restart application periodically
# 2. Enable garbage collection
# 3. Check for circular references
# 4. Monitor model cache sizes
```

**Problem**: Application becomes unresponsive
```bash
# Check for deadlocks or blocking operations
ps aux | grep python
strace -p <pid>  # Trace system calls

# Solutions:
# 1. Restart application
# 2. Check for infinite loops
# 3. Verify async operations
# 4. Monitor resource usage
```

## GUI and Interface Issues

### PyQt6 Issues

**Problem**: GUI doesn't start
```bash
# Check display environment
echo $DISPLAY
xhost +local:

# Test PyQt6 installation
uv run python -c "from PyQt6.QtWidgets import QApplication; print('PyQt6 OK')"

# Check system Qt installation
apt list --installed | grep qt6
```

**Problem**: Thai text not displaying correctly
```bash
# Install Thai fonts
sudo apt install fonts-noto-cjk fonts-noto-color-emoji
sudo apt install fonts-thai-tlwg

# Check font configuration
fc-list | grep -i thai

# Restart application after font installation
```

**Problem**: Audio visualization not working
```bash
# Check audio input in real-time
uv run python -c "
import sounddevice as sd
import numpy as np
def callback(indata, frames, time, status):
    print(f'Audio level: {np.max(np.abs(indata)):.3f}')
with sd.InputStream(callback=callback):
    input('Press Enter to stop...')
"
```

### Interface Responsiveness Issues

**Problem**: GUI freezes during processing
```bash
# This indicates blocking operations in main thread
# Solutions:
# 1. Ensure all heavy operations use threading
# 2. Check for synchronous calls in GUI thread
# 3. Verify async/await usage in pipeline
# 4. Monitor thread usage
```

**Problem**: Settings dialog doesn't save changes
```bash
# Check configuration file permissions
ls -la src/config/
ls -la ~/.config/interpretation/  # If config stored in user dir

# Verify configuration loading
uv run python -c "from src.config.schemas import ApplicationConfig; print('Config OK')"
```

## Network and Connectivity Issues

### Model Download Issues

**Problem**: Slow model downloads
```bash
# Check internet speed
speedtest-cli

# Use different mirror or CDN
export HF_ENDPOINT=https://hf-mirror.com  # Alternative Hugging Face mirror

# Download models manually if needed
wget <model_url> -P ~/.cache/huggingface/transformers/
```

**Problem**: Firewall blocking downloads
```bash
# Check firewall status
sudo ufw status

# Allow HTTPS traffic
sudo ufw allow out 443

# Check proxy settings if in corporate environment
echo $https_proxy
echo $http_proxy
```

## System Resource Issues

### Disk Space Issues

**Problem**: Insufficient disk space
```bash
# Check disk usage
df -h
du -sh ~/.cache/

# Clean up space
# Remove old model cache
rm -rf ~/.cache/huggingface/transformers/models--*

# Clean pip cache
pip cache purge

# Clean uv cache
uv cache clean
```

**Problem**: Temporary files filling up disk
```bash
# Check temp directories
du -sh /tmp/
du -sh ~/.cache/

# Clean temporary files
sudo apt autoclean
sudo apt autoremove
```

### Memory Issues

**Problem**: System running out of RAM
```bash
# Check memory usage
free -h
ps aux --sort=-%mem | head -10

# Solutions:
# 1. Close unnecessary applications
# 2. Reduce model cache size
# 3. Use swap (not recommended for production)
# 4. Upgrade RAM
```

## Logging and Debugging

### Enable Debug Logging

```bash
# Set environment variables for detailed logging
export PYTHONPATH=.
export LOG_LEVEL=DEBUG

# Run with verbose output
uv run python -m src.main --verbose

# Check log files
tail -f ~/.local/share/interpretation/logs/app.log
```

### Collect Diagnostic Information

```bash
# Create diagnostic report
uv run python scripts/validate_production_deployment.py --output diagnostic_report.json --format json

# System information
uname -a
lsb_release -a
free -h
df -h
nvidia-smi
lsusb  # USB devices (for audio interfaces)
```

## Emergency Procedures

### Application Won't Start

1. **Check basic requirements**:
   ```bash
   uv run python --version
   uv run python -c "import sys; print(sys.path)"
   ```

2. **Reset environment**:
   ```bash
   rm -rf .venv
   uv venv
   uv sync
   ```

3. **Run in safe mode** (minimal configuration):
   ```bash
   uv run python -c "
   from src.config.schemas import ApplicationConfig
   config = ApplicationConfig()
   print('Basic config loads')
   "
   ```

### Complete System Reset

If all else fails, perform a complete reset:

```bash
# 1. Backup any custom configurations
cp -r src/config/ ~/backup_config/

# 2. Clean all caches
rm -rf .venv
rm -rf ~/.cache/huggingface/
rm -rf ~/.cache/interpretation_models/
uv cache clean

# 3. Reinstall everything
uv venv
uv sync
uv run python scripts/setup_models.py

# 4. Restore custom configurations
cp -r ~/backup_config/* src/config/

# 5. Test basic functionality
uv run python scripts/validate_production_deployment.py
```

## Getting Help

### Log Collection for Support

When reporting issues, collect the following information:

```bash
# System information
uv run python scripts/validate_production_deployment.py --output system_info.json

# Application logs
cp ~/.local/share/interpretation/logs/app.log ./

# System logs
journalctl --since "1 hour ago" > system_logs.txt

# Package information
uv export > requirements_actual.txt
```

### Support Channels

1. **Technical Issues**: Check GitHub issues or internal support system
2. **Model Problems**: Contact AI/ML team
3. **System Administration**: Contact IT support
4. **Performance Issues**: Contact performance engineering team

### Useful Commands for Support

```bash
# Quick system check
uv run python -c "
import sys, torch, transformers, PyQt6, sounddevice
print(f'Python: {sys.version}')
print(f'PyTorch: {torch.__version__}')
print(f'CUDA: {torch.cuda.is_available()}')
print(f'Transformers: {transformers.__version__}')
print(f'Audio devices: {len(sounddevice.query_devices())}')
print('All imports successful')
"

# Performance snapshot
ps aux | grep python
nvidia-smi
free -h
df -h
```