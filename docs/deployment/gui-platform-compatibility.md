# GUI Platform Compatibility Guide

This guide covers Qt platform plugin compatibility, troubleshooting GUI initialization issues, and ensuring Mako runs correctly across different Linux environments and display configurations.

## Table of Contents

1. [Overview](#overview)
2. [Platform Detection](#platform-detection)
3. [Qt Dependencies](#qt-dependencies)
4. [Installation Instructions](#installation-instructions)
5. [Diagnostic Tools](#diagnostic-tools)
6. [Headless Mode](#headless-mode)
7. [Troubleshooting](#troubleshooting)

## Overview

Mako uses Qt6 for its graphical user interface, which requires proper platform plugin configuration to work correctly across different Linux environments. The application includes automatic platform detection, dependency validation, and fallback mechanisms to ensure reliable GUI initialization.

### Supported Platforms

- **X11**: Traditional X Window System (most common)
- **Wayland**: Modern display server protocol
- **Headless**: Command-line only operation
- **Remote**: SSH with X11 forwarding, VNC, remote desktop

### Key Features

- Automatic platform detection and configuration
- Qt platform plugin fallback mechanisms
- Comprehensive dependency validation
- Detailed diagnostic reporting
- Graceful degradation to headless mode
- Platform-specific installation guidance

## Platform Detection

Mako automatically detects your display environment and configures the appropriate Qt platform plugin.

### Detection Process

1. **Environment Analysis**: Checks `DISPLAY`, `WAYLAND_DISPLAY`, and `XDG_SESSION_TYPE`
2. **Desktop Environment**: Identifies GNOME, KDE, XFCE, etc.
3. **Plugin Availability**: Validates available Qt platform plugins
4. **Dependency Check**: Verifies required system libraries
5. **Fallback Selection**: Determines fallback plugin order

### Manual Platform Selection

```bash
# Force specific Qt platform plugin
QT_QPA_PLATFORM=xcb uv run python -m src.main      # X11
QT_QPA_PLATFORM=wayland uv run python -m src.main  # Wayland
QT_QPA_PLATFORM=offscreen uv run python -m src.main --headless  # Headless
```

## Qt Dependencies

### Required Libraries

#### Core Qt6 Libraries
```bash
# Ubuntu/Debian
sudo apt-get install python3-pyqt6 python3-pyqt6.qtmultimedia

# Fedora/RHEL/CentOS
sudo dnf install python3-pyqt6 python3-pyqt6-devel

# Arch Linux
sudo pacman -S python-pyqt6
```

#### X11 Platform Libraries
```bash
# Ubuntu/Debian
sudo apt-get install libxcb1-dev libxcb-cursor-dev libxcb-xinerama0-dev
sudo apt-get install libxcb-randr0-dev libxcb-render0-dev libxcb-shape0-dev
sudo apt-get install libx11-dev libxext-dev libxrender-dev

# Fedora/RHEL/CentOS
sudo dnf install libxcb-devel xcb-util-cursor-devel xcb-util-devel
sudo dnf install libX11-devel libXext-devel libXrender-devel

# Arch Linux
sudo pacman -S libxcb xcb-util-cursor xcb-util
sudo pacman -S libx11 libxext libxrender
```

#### Wayland Platform Libraries
```bash
# Ubuntu/Debian
sudo apt-get install libwayland-dev libwayland-client0
sudo apt-get install libxkbcommon-dev libwayland-cursor0

# Fedora/RHEL/CentOS
sudo dnf install wayland-devel libxkbcommon-devel

# Arch Linux
sudo pacman -S wayland libxkbcommon
```

### Dependency Validation

```bash
# Check all dependencies
uv run python -m src.main --gui-diagnostics

# Validate specific libraries
python3 -c "
import ctypes
try:
    ctypes.CDLL('libxcb-cursor.so.0')
    print('✅ XCB cursor library available')
except OSError:
    print('❌ XCB cursor library missing')
"
```

## Installation Instructions

### Ubuntu 24.04 LTS (Recommended)

```bash
# Update package list
sudo apt-get update

# Install Qt6 and PyQt6
sudo apt-get install python3-pyqt6 python3-pyqt6.qtmultimedia

# Install X11 libraries
sudo apt-get install libxcb1-dev libxcb-cursor-dev libxcb-xinerama0-dev
sudo apt-get install libx11-dev libxext-dev libxrender-dev

# Install Wayland libraries (optional)
sudo apt-get install libwayland-dev libwayland-client0 libxkbcommon-dev

# Verify installation
uv run python -m src.main --gui-diagnostics
```

### Ubuntu 22.04 LTS

```bash
# Update package list
sudo apt-get update

# Install Qt6 (may need to add PPA for latest version)
sudo apt-get install python3-pyqt6 python3-pyqt6.qtmultimedia

# If Qt6 is not available, install Qt5 as fallback
sudo apt-get install python3-pyqt5 python3-pyqt5.qtmultimedia

# Install platform libraries
sudo apt-get install libxcb1-dev libxcb-cursor-dev
sudo apt-get install libwayland-dev libxkbcommon-dev
```

### Fedora 38+

```bash
# Update package list
sudo dnf update

# Install Qt6 and PyQt6
sudo dnf install python3-pyqt6 python3-pyqt6-devel

# Install platform libraries
sudo dnf install libxcb-devel xcb-util-cursor-devel
sudo dnf install wayland-devel libxkbcommon-devel

# Verify installation
uv run python -m src.main --gui-diagnostics
```

### Arch Linux

```bash
# Update package database
sudo pacman -Sy

# Install Qt6 and PyQt6
sudo pacman -S python-pyqt6

# Install platform libraries
sudo pacman -S libxcb xcb-util-cursor
sudo pacman -S wayland libxkbcommon

# Verify installation
uv run python -m src.main --gui-diagnostics
```

### Docker/Container Environments

```dockerfile
# Ubuntu-based container
FROM ubuntu:24.04

# Install GUI dependencies
RUN apt-get update && apt-get install -y \
    python3-pyqt6 \
    python3-pyqt6.qtmultimedia \
    libxcb1-dev \
    libxcb-cursor-dev \
    libxcb-xinerama0-dev \
    && rm -rf /var/lib/apt/lists/*

# Set headless mode by default
ENV QT_QPA_PLATFORM=offscreen
```

## Diagnostic Tools

### GUI Platform Diagnostics

The `--gui-diagnostics` flag provides comprehensive platform compatibility information:

```bash
# Run complete diagnostics
uv run python -m src.main --gui-diagnostics
```

**Output includes:**
- Detected platform (X11/Wayland/Headless)
- Desktop environment information
- Available Qt platform plugins
- Missing dependencies
- Installation commands for your distribution
- Environment variables
- System information

### Example Diagnostic Output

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
```

### Manual Diagnostic Commands

```bash
# Check Qt environment
python3 -c "
import os
print('Qt Environment Variables:')
for var in ['QT_QPA_PLATFORM', 'QT_PLUGIN_PATH', 'QT_DEBUG_PLUGINS']:
    print(f'  {var}: {os.environ.get(var, \"Not set\")}')
"

# Check display environment
echo "Display Environment:"
echo "  DISPLAY: $DISPLAY"
echo "  WAYLAND_DISPLAY: $WAYLAND_DISPLAY"
echo "  XDG_SESSION_TYPE: $XDG_SESSION_TYPE"
echo "  XDG_CURRENT_DESKTOP: $XDG_CURRENT_DESKTOP"

# Test Qt platform plugins
QT_DEBUG_PLUGINS=1 python3 -c "
from PyQt6.QtWidgets import QApplication
import sys
app = QApplication(sys.argv)
print('Qt platform plugin loaded successfully')
"
```

### Automated Validation

```bash
# Comprehensive system validation
./scripts/validate_installation.py --verbose

# GUI-specific validation
python3 -c "
from src.gui.platform_compatibility import PlatformCompatibilityManager
from src.config.schemas import ApplicationConfig
import asyncio

async def validate():
    config = ApplicationConfig()
    manager = PlatformCompatibilityManager(config)
    
    platform_info = await manager.detect_platform()
    dependency_status = await manager.validate_dependencies()
    
    print(f'Platform: {platform_info.display_server.value}')
    print(f'GUI Support: {dependency_status.has_gui_support}')
    print(f'Missing Packages: {dependency_status.missing_packages}')

asyncio.run(validate())
"
```

## Headless Mode

### When to Use Headless Mode

- Server environments without display
- Docker containers
- SSH sessions without X11 forwarding
- Systems with GUI compatibility issues
- Automated processing workflows
- CI/CD pipelines

### Starting Headless Mode

```bash
# Automatic headless detection
uv run python -m src.main --headless

# Force headless mode
QT_QPA_PLATFORM=offscreen uv run python -m src.main --headless

# Check if headless mode is needed
uv run python -m src.main --gui-diagnostics
```

### Headless Mode Features

**Available:**
- ✅ Real-time audio processing
- ✅ Speech recognition
- ✅ Machine translation
- ✅ Command-line interface
- ✅ Configuration management
- ✅ Performance monitoring
- ✅ All core functionality

**Not Available:**
- ❌ Graphical user interface
- ❌ Visual audio waveforms
- ❌ GUI-based settings
- ❌ Visual status indicators

### Headless Configuration

```yaml
# config.yaml - Optimize for headless operation
gui:
  headless_mode: true
  enable_fallback: true
  platform_detection_timeout: 2.0

system:
  enable_logging: true
  log_level: "INFO"

monitoring:
  enabled: true
  enable_performance_monitoring: true
```

## Troubleshooting

### Common Issues and Solutions

#### Issue: "Could not load Qt platform plugin"

**Cause**: Missing Qt platform libraries or incorrect plugin configuration

**Solutions**:
1. Install missing dependencies:
   ```bash
   uv run python -m src.main --gui-diagnostics
   # Follow installation instructions provided
   ```

2. Try different platform plugins:
   ```bash
   QT_QPA_PLATFORM=xcb uv run python -m src.main
   QT_QPA_PLATFORM=wayland uv run python -m src.main
   ```

3. Use headless mode as fallback:
   ```bash
   uv run python -m src.main --headless
   ```

#### Issue: "xcb-cursor" Library Errors

**Cause**: Missing XCB cursor development libraries

**Solutions**:
```bash
# Ubuntu/Debian
sudo apt-get install libxcb-cursor0-dev

# Fedora/RHEL
sudo dnf install xcb-util-cursor-devel

# Arch Linux
sudo pacman -S xcb-util-cursor
```

#### Issue: Wayland Compatibility Problems

**Cause**: Missing Wayland libraries or configuration issues

**Solutions**:
1. Install Wayland libraries:
   ```bash
   # Ubuntu/Debian
   sudo apt-get install libwayland-dev libxkbcommon-dev
   ```

2. Use XWayland compatibility:
   ```bash
   QT_QPA_PLATFORM=xcb uv run python -m src.main
   ```

3. Configure Wayland environment:
   ```bash
   export QT_QPA_PLATFORM=wayland
   export QT_WAYLAND_DISABLE_WINDOWDECORATION=1
   ```

#### Issue: SSH/Remote Display Problems

**Cause**: X11 forwarding not enabled or display permissions

**Solutions**:
1. Enable X11 forwarding:
   ```bash
   ssh -X username@hostname
   # or
   ssh -Y username@hostname
   ```

2. Check display variables:
   ```bash
   echo $DISPLAY  # Should show forwarded display
   ```

3. Test X11 forwarding:
   ```bash
   xeyes  # Should open a simple GUI window
   ```

4. Use headless mode for remote servers:
   ```bash
   uv run python -m src.main --headless
   ```

#### Issue: High DPI Display Problems

**Cause**: Qt not configured for high DPI displays

**Solutions**:
```bash
# Enable Qt high DPI scaling
export QT_AUTO_SCREEN_SCALE_FACTOR=1
export QT_ENABLE_HIGHDPI_SCALING=1

# Or set specific scale factor
export QT_SCALE_FACTOR=1.5  # 150% scaling

uv run python -m src.main
```

### Debug Mode

Enable detailed debugging for troubleshooting:

```bash
# Enable Qt plugin debugging
QT_DEBUG_PLUGINS=1 uv run python -m src.main

# Enable application debug logging
uv run python -m src.main --log-level DEBUG

# Combine both
QT_DEBUG_PLUGINS=1 uv run python -m src.main --log-level DEBUG
```

### Getting Help

If you encounter issues not covered here:

1. **Run diagnostics first**:
   ```bash
   uv run python -m src.main --gui-diagnostics
   ```

2. **Collect system information**:
   ```bash
   ./scripts/validate_installation.py --verbose > system_info.txt
   ```

3. **Check logs**:
   ```bash
   tail -f ~/.local/share/interpretation/logs/error.log
   ```

4. **Try headless mode**:
   ```bash
   uv run python -m src.main --headless
   ```

5. **Report issues** with:
   - Output from `--gui-diagnostics`
   - System information
   - Error logs
   - Steps to reproduce

---

## Related Documentation

- **[Installation Guide](installation.md)** - Complete setup instructions
- **[Troubleshooting Guide](../user/troubleshooting.md)** - General troubleshooting
- **[System Requirements](system-requirements.md)** - Hardware and software requirements
- **[Configuration Reference](configuration.md)** - All configuration options

**Last Updated**: 2025-01-18 | **Maintained By**: Mako Development Team