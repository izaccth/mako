# Mako Diagnostic Tools Guide

This guide covers all diagnostic tools available in Mako for troubleshooting installation, configuration, and runtime issues.

## Table of Contents

1. [Overview](#overview)
2. [GUI Platform Diagnostics](#gui-platform-diagnostics)
3. [Installation Validation](#installation-validation)
4. [Configuration Validation](#configuration-validation)
5. [System Information Collection](#system-information-collection)
6. [Performance Diagnostics](#performance-diagnostics)
7. [Audio System Diagnostics](#audio-system-diagnostics)
8. [Model Validation](#model-validation)

## Overview

Mako includes comprehensive diagnostic tools to help identify and resolve issues quickly. These tools provide detailed information about your system, configuration, and runtime environment.

### Available Diagnostic Commands

```bash
# GUI platform diagnostics
uv run python -m src.main --gui-diagnostics

# Configuration validation
uv run python -m src.main --config-check

# Installation validation
./scripts/validate_installation.py --verbose

# Configuration validation (detailed)
./scripts/validate_configuration.py --verbose

# Model validation
./scripts/setup_models.sh validate

# System information collection
./scripts/test_setup_instructions.py --verbose
```

## GUI Platform Diagnostics

The GUI platform diagnostics tool provides comprehensive information about Qt platform compatibility and GUI initialization issues.

### Usage

```bash
# Run GUI platform diagnostics
uv run python -m src.main --gui-diagnostics
```

### Output Information

The diagnostic tool provides:

- **Platform Detection**: X11, Wayland, or Headless environment
- **Desktop Environment**: GNOME, KDE, XFCE, etc.
- **Available Qt Plugins**: xcb, wayland, offscreen
- **Missing Dependencies**: Required packages not installed
- **Installation Commands**: Distribution-specific installation instructions
- **Environment Variables**: Display and Qt-related variables
- **System Information**: Hardware and software details

### Example Output

```
🔍 GUI Platform Diagnostics Report
==================================================
Platform: x11
Desktop Environment: GNOME
Available Plugins: xcb, wayland, offscreen
Missing Dependencies: libxcb-cursor0-dev

📦 Missing Packages:
  - libxcb-cursor0-dev

💡 Installation Commands:
  ubuntu: sudo apt-get install libxcb-cursor0-dev
  fedora: sudo dnf install xcb-util-cursor-devel

🖥️ Environment Information:
  DISPLAY: :0
  XDG_SESSION_TYPE: x11
  XDG_CURRENT_DESKTOP: GNOME

🔧 System Information:
  OS: Ubuntu 24.04 LTS
  Python: 3.11.5
  Qt Version: 6.4.2
```

### Interpreting Results

**Platform Detection:**
- `x11`: X11 display server detected
- `wayland`: Wayland display server detected
- `headless`: No display server detected
- `unknown`: Could not determine display server

**Missing Dependencies:**
- Lists specific packages needed for GUI functionality
- Provides installation commands for your distribution

**Recommendations:**
- Follow installation commands provided
- Try headless mode if GUI issues persist
- Check environment variables if display issues occur

## Installation Validation

Comprehensive validation of the entire Mako installation.

### Usage

```bash
# Run installation validation
./scripts/validate_installation.py --verbose

# Save results to file
./scripts/validate_installation.py --verbose --output validation_report.json
```

### Validation Checks

The installation validator checks:

1. **Python Environment**
   - Python version compatibility
   - Virtual environment setup
   - Package manager (uv) availability

2. **Dependencies**
   - Required Python packages
   - System libraries
   - Audio system components
   - GUI framework libraries

3. **Configuration**
   - Configuration file validity
   - Schema compliance
   - Required settings

4. **Models**
   - Model availability
   - Model integrity
   - Model compatibility

5. **System Resources**
   - Available memory
   - Disk space
   - GPU availability (if applicable)

### Example Output

```
🔍 Mako Installation Validation
===============================

✅ Python Environment
  Python Version: 3.11.5 ✓
  Virtual Environment: Active ✓
  Package Manager (uv): Available ✓

✅ Dependencies
  PyQt6: 6.4.2 ✓
  PyTorch: 2.1.0 ✓
  Transformers: 4.35.0 ✓
  Audio Libraries: Available ✓

⚠️  GUI Dependencies
  XCB Libraries: Missing ❌
  Wayland Libraries: Available ✓

✅ Configuration
  Config File: Valid ✓
  Schema Compliance: Passed ✓

✅ Models
  ASR Models: 2 available ✓
  MT Models: 2 available ✓

✅ System Resources
  Memory: 16GB available ✓
  Disk Space: 50GB free ✓
  GPU: NVIDIA RTX 3070 ✓

📋 Summary: 5/6 checks passed
❗ Action Required: Install XCB libraries
```

## Configuration Validation

Detailed validation of configuration files and settings.

### Usage

```bash
# Validate current configuration
uv run python -m src.main --config-check

# Validate specific configuration file
./scripts/validate_configuration.py --file config/examples/production.yaml

# Comprehensive configuration validation
./scripts/validate_configuration.py --verbose --output config_validation.json
```

### Validation Features

1. **YAML Syntax**: Validates YAML file structure
2. **Schema Compliance**: Checks against configuration schema
3. **Value Validation**: Validates setting values and ranges
4. **Dependency Checks**: Ensures compatible settings
5. **Security Validation**: Checks for security issues
6. **Performance Warnings**: Identifies potential performance issues

### Example Output

```
🔍 Configuration Validation Report
==================================

✅ YAML Syntax: Valid
✅ Schema Compliance: Passed
✅ Required Fields: All present

⚠️  Validation Warnings:
  - High memory usage configured (16GB)
  - Debug logging enabled (may impact performance)

✅ Security Checks: Passed
✅ Dependency Compatibility: Valid

📊 Configuration Summary:
  Audio Sample Rate: 16000 Hz
  ASR Model: pythaiASR
  MT Model: marianmt_th_en
  GPU Acceleration: Enabled
  Monitoring: Enabled

✅ Configuration is valid and ready for use
```

## System Information Collection

Collect comprehensive system information for troubleshooting.

### Usage

```bash
# Collect system information
./scripts/test_setup_instructions.py --verbose --output system_info.json

# Quick system check
python3 -c "
import platform, sys, os
print(f'OS: {platform.platform()}')
print(f'Python: {sys.version}')
print(f'Display: {os.environ.get(\"DISPLAY\", \"Not set\")}')
"
```

### Information Collected

1. **Operating System**
   - Distribution and version
   - Kernel version
   - Architecture

2. **Hardware**
   - CPU information
   - Memory details
   - GPU information
   - Storage details

3. **Software Environment**
   - Python version and path
   - Installed packages
   - Environment variables

4. **Display System**
   - Display server type
   - Desktop environment
   - Graphics drivers

5. **Audio System**
   - Audio devices
   - PulseAudio status
   - ALSA configuration

### Example Output

```json
{
  "system": {
    "platform": "Linux-6.2.0-39-generic-x86_64-with-glibc2.35",
    "distribution": "Ubuntu 24.04 LTS",
    "python_version": "3.11.5",
    "architecture": "x86_64"
  },
  "hardware": {
    "cpu_count": 8,
    "memory_total": "16GB",
    "gpu": "NVIDIA GeForce RTX 3070"
  },
  "display": {
    "server": "x11",
    "desktop": "GNOME",
    "resolution": "1920x1080"
  },
  "audio": {
    "devices": ["USB Audio Device", "Built-in Audio"],
    "pulseaudio": "running"
  }
}
```

## Performance Diagnostics

Monitor and diagnose performance issues.

### Usage

```bash
# Monitor system resources
htop

# Check GPU usage (if available)
nvidia-smi -l 1

# Monitor Mako performance
uv run python -c "
from src.config.monitoring import get_monitoring_manager
manager = get_monitoring_manager()
print('Monitoring system initialized')
"
```

### Performance Metrics

1. **CPU Usage**: Per-core utilization
2. **Memory Usage**: RAM and swap utilization
3. **GPU Usage**: GPU utilization and memory
4. **Disk I/O**: Read/write operations
5. **Network**: Network utilization (if applicable)
6. **Application Metrics**: Mako-specific performance data

### Performance Analysis

```bash
# Check system performance
python3 -c "
import psutil
print(f'CPU Usage: {psutil.cpu_percent()}%')
print(f'Memory Usage: {psutil.virtual_memory().percent}%')
print(f'Disk Usage: {psutil.disk_usage(\"/\").percent}%')
"

# Monitor Mako process
ps aux | grep python | grep src.main
```

## Audio System Diagnostics

Diagnose audio system issues.

### Usage

```bash
# List audio devices
aplay -l    # Playback devices
arecord -l  # Recording devices

# Test microphone
arecord -d 5 test.wav && aplay test.wav

# Check PulseAudio
pulseaudio --check
pactl list sources short
pactl list sinks short

# Test audio with Mako
uv run python -c "
import sounddevice as sd
devices = sd.query_devices()
print(f'Audio devices found: {len(devices)}')
for i, device in enumerate(devices):
    print(f'{i}: {device[\"name\"]} ({device[\"max_input_channels\"]} in, {device[\"max_output_channels\"]} out)')
"
```

### Audio Troubleshooting

1. **No Audio Devices**:
   ```bash
   # Check if audio system is running
   systemctl --user status pulseaudio
   
   # Restart audio system
   pulseaudio --kill
   pulseaudio --start
   ```

2. **Permission Issues**:
   ```bash
   # Add user to audio group
   sudo usermod -aG audio $USER
   # Log out and back in
   ```

3. **Device Selection**:
   ```bash
   # Set default audio device
   pactl set-default-source alsa_input.usb-device
   ```

## Model Validation

Validate AI models and their integrity.

### Usage

```bash
# Validate all models
./scripts/setup_models.sh validate

# List available models
./scripts/setup_models.sh list

# Check specific model
./scripts/setup_models.sh validate --models pythaiASR

# Model integrity check
python3 -c "
from pathlib import Path
model_dir = Path.home() / '.cache' / 'interpretation_models'
if model_dir.exists():
    models = list(model_dir.rglob('*.bin'))
    print(f'Found {len(models)} model files')
    for model in models[:5]:  # Show first 5
        size = model.stat().st_size / (1024*1024)
        print(f'  {model.name}: {size:.1f} MB')
else:
    print('Model directory not found')
"
```

### Model Validation Checks

1. **File Integrity**: Verify model files are not corrupted
2. **Compatibility**: Check model compatibility with current version
3. **Performance**: Validate model loading and inference
4. **Dependencies**: Ensure required libraries are available

### Example Output

```
🔍 Model Validation Report
==========================

✅ ASR Models:
  pythaiASR: Valid (1.2GB) ✓
  faster_whisper_base: Valid (244MB) ✓

✅ MT Models:
  marianmt_th_en: Valid (300MB) ✓
  marianmt_en_th: Valid (300MB) ✓

✅ Model Registry: Up to date
✅ Model Dependencies: Available

📊 Summary: 4/4 models validated successfully
💾 Total Model Size: 2.0GB
```

## Automated Diagnostic Script

Create a comprehensive diagnostic script that runs all checks:

```bash
#!/bin/bash
# comprehensive_diagnostics.sh

echo "🔍 Mako Comprehensive Diagnostics"
echo "================================="

echo "1. GUI Platform Diagnostics..."
uv run python -m src.main --gui-diagnostics

echo -e "\n2. Installation Validation..."
./scripts/validate_installation.py --verbose

echo -e "\n3. Configuration Validation..."
./scripts/validate_configuration.py --verbose

echo -e "\n4. Model Validation..."
./scripts/setup_models.sh validate

echo -e "\n5. System Information..."
./scripts/test_setup_instructions.py --verbose

echo -e "\n6. Audio System Check..."
echo "Audio devices:"
aplay -l 2>/dev/null || echo "No playback devices found"
arecord -l 2>/dev/null || echo "No recording devices found"

echo -e "\n7. Performance Check..."
python3 -c "
import psutil
print(f'CPU: {psutil.cpu_percent()}%')
print(f'Memory: {psutil.virtual_memory().percent}%')
print(f'Disk: {psutil.disk_usage(\"/\").percent}%')
"

echo -e "\n✅ Diagnostic scan complete!"
echo "Check output above for any issues that need attention."
```

Make it executable and run:

```bash
chmod +x comprehensive_diagnostics.sh
./comprehensive_diagnostics.sh > diagnostic_report.txt 2>&1
```

## Getting Help

If diagnostic tools indicate issues:

1. **Follow specific recommendations** provided by each tool
2. **Check the troubleshooting guide** for detailed solutions
3. **Collect diagnostic output** when reporting issues
4. **Try headless mode** if GUI issues persist
5. **Consult platform-specific documentation** for your distribution

### Support Information Collection

When seeking help, collect this information:

```bash
# Create support package
mkdir mako_support_info
cd mako_support_info

# Run all diagnostics
uv run python -m src.main --gui-diagnostics > gui_diagnostics.txt 2>&1
./scripts/validate_installation.py --verbose > installation_validation.txt 2>&1
./scripts/validate_configuration.py --verbose > config_validation.txt 2>&1

# System information
uname -a > system_info.txt
lsb_release -a >> system_info.txt 2>/dev/null
python3 --version >> system_info.txt
uv --version >> system_info.txt

# Package information
uv pip list > packages.txt 2>/dev/null

# Create archive
cd ..
tar -czf mako_support_info.tar.gz mako_support_info/
echo "Support information collected in mako_support_info.tar.gz"
```

---

## Related Documentation

- **[Troubleshooting Guide](troubleshooting.md)** - Detailed problem solutions
- **[GUI Platform Compatibility](../deployment/gui-platform-compatibility.md)** - GUI-specific troubleshooting
- **[Installation Guide](../deployment/installation.md)** - Setup and installation help
- **[Configuration Reference](../deployment/configuration.md)** - Configuration options

**Last Updated**: 2025-01-18 | **Maintained By**: Mako Development Team