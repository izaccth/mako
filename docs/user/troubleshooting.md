# Mako Troubleshooting Guide

This guide provides solutions to common issues you may encounter while using Mako. Issues are organized by category with step-by-step solutions.

## Quick Diagnostic Commands

Before diving into specific issues, run these commands to gather system information:

```bash
# Check installation status
./scripts/validate_installation.py --verbose

# Test basic functionality
uv run python -c "from src import main; print('Import successful')"

# Check system requirements
uv --version
python3 --version
nvidia-smi  # If GPU available

# Validate configuration
./scripts/validate_configuration.py --verbose

# Run installation tests
./scripts/test_installation.sh --verbose
```

## Installation Issues

### Issue: Installation Script Fails

**Symptoms:**
- Installation script exits with errors
- Missing dependencies
- Permission denied errors

**Solutions:**

1. **Check System Requirements**
   ```bash
   # Verify Ubuntu version
   lsb_release -a
   
   # Check Python version
   python3 --version
   
   # Verify available disk space
   df -h
   
   # Check memory
   free -h
   ```

2. **Fix Permission Issues**
   ```bash
   # Make installer executable
   chmod +x mako-installer.sh
   
   # Run with proper permissions
   sudo ./mako-installer.sh --system
   ```

3. **Install Missing Dependencies**
   ```bash
   # Update package list
   sudo apt update
   
   # Install required packages
   sudo apt install -y curl git build-essential
   
   # Install audio dependencies
   sudo apt install -y pulseaudio pulseaudio-utils alsa-utils portaudio19-dev
   
   # Install GUI dependencies
   sudo apt install -y python3-pyqt6 python3-pyqt6.qtmultimedia
   ```

4. **Clean Installation**
   ```bash
   # Remove partial installation
   rm -rf ~/.cache/interpretation_models ~/.local/share/interpretation
   
   # Clean uv environment
   uv clean
   
   # Reinstall
   ./setup_dev_env.sh
   ```

### Issue: uv Package Manager Not Working

**Symptoms:**
- `uv: command not found`
- uv installation fails
- Package resolution errors

**Solutions:**

1. **Install uv Manually**
   ```bash
   # Install uv
   curl -LsSf https://astral.sh/uv/install.sh | sh
   
   # Add to PATH
   export PATH="$HOME/.cargo/bin:$PATH"
   echo 'export PATH="$HOME/.cargo/bin:$PATH"' >> ~/.bashrc
   
   # Verify installation
   uv --version
   ```

2. **Fix PATH Issues**
   ```bash
   # Check current PATH
   echo $PATH
   
   # Add uv to PATH temporarily
   export PATH="$HOME/.cargo/bin:$PATH"
   
   # Make permanent
   echo 'export PATH="$HOME/.cargo/bin:$PATH"' >> ~/.bashrc
   source ~/.bashrc
   ```

3. **Alternative Installation**
   ```bash
   # Install via pip as fallback
   pip install uv
   
   # Or use system package manager
   sudo apt install python3-pip
   pip3 install uv
   ```

### Issue: Model Download Failures

**Symptoms:**
- Models fail to download
- Network timeout errors
- Corrupted model files

**Solutions:**

1. **Check Internet Connection**
   ```bash
   # Test connectivity
   ping google.com
   ping huggingface.co
   
   # Check DNS resolution
   nslookup huggingface.co
   ```

2. **Manual Model Download**
   ```bash
   # Download models using setup script
   ./scripts/setup_models.sh download --all
   
   # Download specific model
   ./scripts/setup_models.sh download --models pythaiASR
   
   # Verify model integrity
   ./scripts/setup_models.sh validate
   ```

3. **Clear Model Cache**
   ```bash
   # Clear corrupted models
   rm -rf ~/.cache/interpretation_models/*
   
   # Re-download all models
   ./scripts/setup_models.sh clean
   ./scripts/setup_models.sh wizard
   ```

4. **Use Alternative Download Method**
   ```bash
   # Use wget for manual download
   wget https://huggingface.co/model-url -O model.bin
   
   # Place in correct directory
   mkdir -p ~/.cache/mako/models/asr/pythaiASR/
   mv model.bin ~/.cache/mako/models/asr/pythaiASR/
   ```

## Audio Issues

### Issue: No Microphone Detected

**Symptoms:**
- "No audio input device found"
- Microphone not listed in settings
- Audio levels show no input

**Solutions:**

1. **Check Hardware Connection**
   ```bash
   # List audio devices
   aplay -l
   arecord -l
   
   # Check USB devices (for USB mics)
   lsusb
   
   # Check PCI audio devices
   lspci | grep -i audio
   ```

2. **Test Microphone**
   ```bash
   # Record test audio
   arecord -d 5 -f cd test.wav
   
   # Play back test
   aplay test.wav
   
   # Check if file was created and has content
   ls -la test.wav
   ```

3. **Fix PulseAudio Issues**
   ```bash
   # Restart PulseAudio
   pulseaudio --kill
   pulseaudio --start
   
   # Check PulseAudio status
   pulseaudio --check
   
   # List PulseAudio sources
   pactl list sources short
   
   # Set default source
   pactl set-default-source alsa_input.usb-device
   ```

4. **Check Permissions**
   ```bash
   # Add user to audio group
   sudo usermod -aG audio $USER
   
   # Check group membership
   groups $USER
   
   # Log out and back in for changes to take effect
   ```

### Issue: Poor Audio Quality

**Symptoms:**
- Distorted or unclear audio
- Background noise interference
- Inconsistent audio levels

**Solutions:**

1. **Adjust Audio Settings**
   ```bash
   # Check current audio settings
   pactl info
   
   # Set sample rate
   pactl set-default-sink-sample-rate 16000
   
   # Adjust input volume
   pactl set-source-volume @DEFAULT_SOURCE@ 80%
   ```

2. **Configure Audio Processing**
   - Enable noise reduction in Mako settings
   - Adjust microphone sensitivity
   - Use push-to-talk mode in noisy environments
   - Position microphone 6-12 inches from mouth

3. **Hardware Solutions**
   - Use external USB microphone
   - Use headset to prevent feedback
   - Improve room acoustics
   - Minimize background noise sources

4. **PulseAudio Configuration**
   ```bash
   # Edit PulseAudio configuration
   nano ~/.config/pulse/daemon.conf
   
   # Add these lines:
   default-sample-rate = 16000
   default-fragments = 4
   default-fragment-size-msec = 25
   
   # Restart PulseAudio
   pulseaudio --kill && pulseaudio --start
   ```

### Issue: Audio Latency Problems

**Symptoms:**
- Delay between speaking and processing
- Audio cutting out
- Choppy audio input

**Solutions:**

1. **Reduce Buffer Size**
   - In Mako settings, reduce audio buffer size
   - Try values: 1024, 2048, 4096
   - Lower values = less latency but less stability

2. **Optimize System**
   ```bash
   # Set CPU governor to performance
   sudo cpupower frequency-set -g performance
   
   # Reduce system swappiness
   echo 1 | sudo tee /proc/sys/vm/swappiness
   
   # Increase audio thread priority
   sudo echo "@audio - rtprio 95" >> /etc/security/limits.conf
   ```

3. **Audio System Tuning**
   ```bash
   # Optimize PulseAudio for low latency
   echo "default-fragment-size-msec = 5" >> ~/.config/pulse/daemon.conf
   echo "default-fragments = 2" >> ~/.config/pulse/daemon.conf
   
   # Use ALSA directly (advanced)
   mako --audio-backend alsa
   ```

## Performance Issues

### Issue: Slow Processing Speed

**Symptoms:**
- Long delays between speech and results
- High CPU/memory usage
- System becomes unresponsive

**Solutions:**

1. **Check System Resources**
   ```bash
   # Monitor resource usage
   htop
   
   # Check memory usage
   free -h
   
   # Monitor GPU usage (if available)
   nvidia-smi -l 1
   
   # Check disk I/O
   iotop
   ```

2. **Optimize Mako Settings**
   - Enable GPU acceleration if available
   - Reduce model cache size
   - Use faster but less accurate models
   - Reduce audio quality settings

3. **System Optimization**
   ```bash
   # Close unnecessary applications
   sudo systemctl stop unnecessary-service
   
   # Set CPU governor to performance
   sudo cpupower frequency-set -g performance
   
   # Increase process priority
   sudo renice -10 $(pgrep mako)
   ```

4. **Hardware Upgrades**
   - Add more RAM (recommended: 32GB)
   - Use SSD storage for models
   - Upgrade to better GPU
   - Improve system cooling

### Issue: High Memory Usage

**Symptoms:**
- System runs out of memory
- Swap usage is high
- Other applications become slow

**Solutions:**

1. **Configure Memory Limits**
   ```bash
   # Edit Mako configuration
   nano ~/.config/mako/config.yaml
   
   # Set memory limits:
   system:
     max_memory_usage_gb: 8  # Adjust based on available RAM
     model_cache_size: 2     # Reduce number of cached models
   ```

2. **Monitor Memory Usage**
   ```bash
   # Check Mako memory usage
   ps aux | grep mako
   
   # Monitor memory over time
   watch -n 1 'free -h && ps aux --sort=-%mem | head -10'
   ```

3. **Optimize Model Usage**
   - Use smaller models
   - Enable model swapping
   - Clear model cache regularly
   - Use CPU-only mode if GPU memory is limited

4. **System Memory Management**
   ```bash
   # Clear system caches
   sudo sync && sudo sysctl vm.drop_caches=3
   
   # Adjust swappiness
   echo 10 | sudo tee /proc/sys/vm/swappiness
   
   # Monitor swap usage
   swapon --show
   ```

### Issue: GPU Not Detected or Used

**Symptoms:**
- GPU acceleration not available
- CUDA errors
- Processing falls back to CPU

**Solutions:**

1. **Check GPU Status**
   ```bash
   # Check if GPU is detected
   nvidia-smi
   
   # Check CUDA installation
   nvcc --version
   
   # Test PyTorch CUDA
   python3 -c "import torch; print(torch.cuda.is_available())"
   ```

2. **Install/Update GPU Drivers**
   ```bash
   # Check current driver
   nvidia-smi
   
   # Install latest driver
   sudo apt update
   sudo apt install nvidia-driver-535
   
   # Install CUDA toolkit
   sudo apt install nvidia-cuda-toolkit
   
   # Reboot system
   sudo reboot
   ```

3. **Fix CUDA Issues**
   ```bash
   # Check CUDA environment
   echo $CUDA_HOME
   echo $LD_LIBRARY_PATH
   
   # Set CUDA environment variables
   export CUDA_HOME=/usr/local/cuda
   export LD_LIBRARY_PATH=$CUDA_HOME/lib64:$LD_LIBRARY_PATH
   export PATH=$CUDA_HOME/bin:$PATH
   
   # Add to bashrc
   echo 'export CUDA_HOME=/usr/local/cuda' >> ~/.bashrc
   echo 'export LD_LIBRARY_PATH=$CUDA_HOME/lib64:$LD_LIBRARY_PATH' >> ~/.bashrc
   echo 'export PATH=$CUDA_HOME/bin:$PATH' >> ~/.bashrc
   ```

4. **Reinstall PyTorch with CUDA**
   ```bash
   # Uninstall current PyTorch
   uv remove torch torchvision torchaudio
   
   # Install CUDA version
   uv add torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
   
   # Verify installation
   python3 -c "import torch; print(torch.cuda.is_available(), torch.cuda.device_count())"
   ```

## Model and Recognition Issues

### Issue: Poor Speech Recognition Accuracy

**Symptoms:**
- Incorrect transcriptions
- Missing words or phrases
- Wrong language detection

**Solutions:**

1. **Improve Audio Input**
   - Use high-quality microphone
   - Speak clearly and at normal pace
   - Reduce background noise
   - Position microphone correctly

2. **Adjust Recognition Settings**
   - Lower confidence threshold
   - Try different ASR models
   - Enable noise reduction
   - Adjust audio sensitivity

3. **Language-Specific Tips**
   
   **For Thai:**
   - Speak standard Central Thai
   - Avoid rapid speech or slang
   - Use clear pronunciation
   - Try different Thai models

   **For English:**
   - Use clear pronunciation
   - Avoid heavy accents initially
   - Speak at moderate pace
   - Use standard vocabulary

4. **Model Selection**
   ```bash
   # Try different models
   mako --set-asr-model thonburian_whisper
   mako --set-asr-model faster_whisper
   
   # Check model performance
   mako --benchmark-models
   ```

### Issue: Poor Translation Quality

**Symptoms:**
- Incorrect translations
- Nonsensical output
- Missing context

**Solutions:**

1. **Verify Source Recognition**
   - Ensure speech recognition is accurate first
   - Check source text before translation
   - Fix recognition issues before addressing translation

2. **Try Different Translation Models**
   ```bash
   # Switch translation models
   mako --set-mt-model m2m_100
   mako --set-mt-model nllb_200
   
   # Compare model performance
   mako --compare-mt-models
   ```

3. **Improve Input Quality**
   - Use complete sentences
   - Provide context when possible
   - Avoid ambiguous phrases
   - Use standard language (avoid slang)

4. **Adjust Translation Settings**
   - Lower confidence threshold
   - Enable context awareness
   - Use appropriate formality level
   - Consider domain-specific models

### Issue: Models Not Loading

**Symptoms:**
- "Model loading failed" errors
- Application crashes on startup
- Missing model files

**Solutions:**

1. **Check Model Files**
   ```bash
   # List installed models
   ls -la ~/.cache/mako/models/
   
   # Check model integrity
   mako --verify-models
   
   # Check disk space
   df -h ~/.cache/mako/
   ```

2. **Re-download Models**
   ```bash
   # Clear corrupted models
   rm -rf ~/.cache/mako/models/*
   
   # Download fresh models
   mako --download-models --force
   
   # Verify download
   mako --list-models
   ```

3. **Check Permissions**
   ```bash
   # Fix model directory permissions
   chmod -R 755 ~/.cache/mako/models/
   chown -R $USER:$USER ~/.cache/mako/
   ```

4. **Manual Model Installation**
   ```bash
   # Download specific model manually
   wget https://huggingface.co/model-repo/resolve/main/pytorch_model.bin
   
   # Place in correct directory
   mkdir -p ~/.cache/mako/models/asr/model-name/
   mv pytorch_model.bin ~/.cache/mako/models/asr/model-name/
   ```

## GUI and Platform Issues

### Issue: GUI Won't Start - Qt Platform Plugin Errors

**Symptoms:**
- "qt.qpa.plugin: Could not load the Qt platform plugin" errors
- "xcb-cursor" library errors
- Application crashes before GUI appears
- Black screen or window doesn't display

**Solutions:**

1. **Run GUI Diagnostics**
   ```bash
   # Get comprehensive platform diagnostics
   uv run python -m src.main --gui-diagnostics
   
   # This will show:
   # - Detected platform (X11/Wayland/Headless)
   # - Available Qt plugins
   # - Missing dependencies
   # - Installation instructions
   ```

2. **Install Missing Qt Dependencies**
   
   **For Ubuntu/Debian:**
   ```bash
   # Install Qt6 and platform libraries
   sudo apt-get update
   sudo apt-get install python3-pyqt6 python3-pyqt6.qtmultimedia
   
   # Install XCB libraries (for X11)
   sudo apt-get install libxcb-cursor0-dev libxcb1-dev libxcb-xinerama0-dev
   
   # Install Wayland libraries (for Wayland)
   sudo apt-get install libwayland-dev libwayland-client0 libxkbcommon-dev
   ```
   
   **For Fedora/RHEL/CentOS:**
   ```bash
   # Install Qt6 and platform libraries
   sudo dnf install python3-pyqt6 python3-pyqt6-devel
   
   # Install XCB libraries
   sudo dnf install libxcb-devel xcb-util-cursor-devel
   
   # Install Wayland libraries
   sudo dnf install wayland-devel libxkbcommon-devel
   ```

3. **Try Different Qt Platform Plugins**
   ```bash
   # Try XCB (X11) platform
   QT_QPA_PLATFORM=xcb uv run python -m src.main
   
   # Try Wayland platform
   QT_QPA_PLATFORM=wayland uv run python -m src.main
   
   # Try offscreen platform (headless)
   QT_QPA_PLATFORM=offscreen uv run python -m src.main --headless
   ```

4. **Debug Qt Plugin Loading**
   ```bash
   # Enable Qt plugin debugging
   QT_DEBUG_PLUGINS=1 uv run python -m src.main
   
   # Check available Qt plugins
   find /usr -name "*platform*" -path "*/qt*" 2>/dev/null
   ```

5. **Use Headless Mode as Fallback**
   ```bash
   # Run without GUI
   uv run python -m src.main --headless
   
   # This provides full functionality via command line
   ```

### Issue: Display Server Connection Problems

**Symptoms:**
- "cannot connect to X server" errors
- "No protocol specified" errors
- GUI works locally but not over SSH

**Solutions:**

1. **Check Display Environment**
   ```bash
   # Check display variables
   echo $DISPLAY
   echo $WAYLAND_DISPLAY
   echo $XDG_SESSION_TYPE
   
   # Test X11 connection
   xset q
   
   # Test simple GUI app
   xeyes  # Should open a simple GUI window
   ```

2. **Fix SSH X11 Forwarding**
   ```bash
   # Connect with X11 forwarding enabled
   ssh -X username@hostname
   
   # Or with trusted X11 forwarding
   ssh -Y username@hostname
   
   # Verify forwarding works
   echo $DISPLAY  # Should show something like localhost:10.0
   ```

3. **Fix Display Permissions**
   ```bash
   # Add current user to display access
   xhost +local:$USER
   
   # Or allow all local connections (less secure)
   xhost +local:
   
   # Check current permissions
   xhost
   ```

4. **Use VNC or Remote Desktop**
   ```bash
   # Install VNC server
   sudo apt-get install tightvncserver
   
   # Start VNC session
   vncserver :1 -geometry 1024x768
   
   # Connect with VNC client and run Mako
   ```

### Issue: Wayland Compatibility Problems

**Symptoms:**
- GUI appears but has rendering issues
- Mouse/keyboard input problems
- Window positioning issues

**Solutions:**

1. **Install Wayland Support Libraries**
   ```bash
   # Ubuntu/Debian
   sudo apt-get install libwayland-dev libwayland-client0
   sudo apt-get install libxkbcommon-dev libwayland-cursor0
   
   # Fedora/RHEL
   sudo dnf install wayland-devel libxkbcommon-devel
   ```

2. **Force XCB Platform on Wayland**
   ```bash
   # Use X11 compatibility layer
   QT_QPA_PLATFORM=xcb uv run python -m src.main
   
   # Install XWayland if not present
   sudo apt-get install xwayland  # Ubuntu/Debian
   sudo dnf install xorg-x11-server-Xwayland  # Fedora
   ```

3. **Configure Qt for Wayland**
   ```bash
   # Set Wayland-specific environment variables
   export QT_QPA_PLATFORM=wayland
   export QT_WAYLAND_DISABLE_WINDOWDECORATION=1
   
   # Run application
   uv run python -m src.main
   ```

### Issue: High DPI Display Problems

**Symptoms:**
- GUI appears too small or too large
- Blurry text or icons
- UI elements overlap or are cut off

**Solutions:**

1. **Configure Qt High DPI Scaling**
   ```bash
   # Enable automatic DPI scaling
   export QT_AUTO_SCREEN_SCALE_FACTOR=1
   export QT_ENABLE_HIGHDPI_SCALING=1
   
   # Or set specific scale factor
   export QT_SCALE_FACTOR=1.5  # 150% scaling
   
   # Run application
   uv run python -m src.main
   ```

2. **System DPI Configuration**
   ```bash
   # Check current DPI settings
   xdpyinfo | grep -B2 resolution
   
   # Set DPI in X11 configuration
   echo "Xft.dpi: 144" >> ~/.Xresources
   xrdb ~/.Xresources
   ```

## Application Issues

### Issue: Application Won't Start

**Symptoms:**
- Mako doesn't launch
- Crashes immediately
- Error messages on startup

**Solutions:**

1. **Check Dependencies**
   ```bash
   # Verify all dependencies
   uv run python -c "import PyQt6, torch, transformers; print('All imports successful')"
   
   # Run comprehensive diagnostics
   uv run python -m src.main --gui-diagnostics
   
   # Check system requirements
   ./scripts/validate_installation.py --verbose
   ```

2. **Run in Debug Mode**
   ```bash
   # Start with debug output
   uv run python -m src.main --log-level DEBUG
   
   # Check logs
   tail -f ~/.local/share/interpretation/logs/error.log
   
   # Run from command line to see errors
   uv run python -m src.main
   ```

3. **Reset Configuration**
   ```bash
   # Backup current config
   cp ~/.config/interpretation/config.yaml ~/.config/interpretation/config.yaml.backup
   
   # Reset to defaults
   uv run python -m src.main --reset-config
   
   # Try starting again
   uv run python -m src.main
   ```

4. **Clean Installation**
   ```bash
   # Remove all Mako data
   rm -rf ~/.local/share/interpretation ~/.cache/interpretation ~/.config/interpretation
   
   # Reinstall
   ./setup_dev_env.sh
   ```

### Issue: GUI Problems

**Symptoms:**
- Interface doesn't display correctly
- Buttons don't work
- Window sizing issues

**Solutions:**

1. **Check Display Environment**
   ```bash
   # Check display variable
   echo $DISPLAY
   
   # Test X11 forwarding (if using SSH)
   xeyes
   
   # Check Qt platform
   echo $QT_QPA_PLATFORM
   ```

2. **Fix Qt Issues**
   ```bash
   # Install Qt dependencies
   sudo apt install python3-pyqt6 python3-pyqt6.qtmultimedia
   
   # Set Qt platform explicitly
   export QT_QPA_PLATFORM=xcb
   
   # Test Qt installation
   python3 -c "from PyQt6.QtWidgets import QApplication; app = QApplication([])"
   ```

3. **Reset GUI Settings**
   ```bash
   # Reset window settings
   rm ~/.config/mako/gui_settings.conf
   
   # Reset theme settings
   mako --reset-theme
   ```

4. **Run in Different Modes**
   ```bash
   # Try headless mode
   mako --headless
   
   # Try different themes
   mako --theme dark
   mako --theme light
   ```

### Issue: Configuration Problems

**Symptoms:**
- Settings don't save
- Configuration errors
- Default settings not working

**Solutions:**

1. **Check Configuration File**
   ```bash
   # Locate config file
   find ~ -name "config.yaml" -path "*interpretation*"
   
   # Validate configuration
   uv run python -m src.main --config-check
   
   # Check file permissions
   ls -la ~/.config/interpretation/config.yaml
   ```

2. **Fix Configuration Issues**
   ```bash
   # Backup current config
   cp ~/.config/interpretation/config.yaml ~/.config/interpretation/config.yaml.backup
   
   # Validate configuration
   ./scripts/validate_configuration.py --verbose
   
   # Reset to defaults if needed
   uv run python -m src.main --reset-config
   ```

3. **Manual Configuration**
   ```bash
   # Create config directory
   mkdir -p ~/.config/interpretation/
   
   # Copy default configuration
   cp config/config.yaml.template ~/.config/interpretation/config.yaml
   
   # Edit configuration
   nano ~/.config/interpretation/config.yaml
   ```

## Headless Mode Usage

### When to Use Headless Mode

**Headless mode is ideal for:**
- Server environments without display
- SSH sessions without X11 forwarding
- Automated processing workflows
- Systems with GUI compatibility issues
- Docker containers
- CI/CD pipelines
- Batch processing of audio files

### Starting Headless Mode

```bash
# Start interactive headless mode
uv run python -m src.main --headless

# Run GUI diagnostics first (recommended)
uv run python -m src.main --gui-diagnostics

# Force headless mode even if GUI is available
QT_QPA_PLATFORM=offscreen uv run python -m src.main --headless
```

### Headless Mode Features

**Available Features:**
- ✅ Real-time audio capture and processing
- ✅ Speech recognition (ASR)
- ✅ Machine translation (MT)
- ✅ Command-line interface
- ✅ Performance monitoring
- ✅ Configuration management
- ✅ Batch processing (planned)
- ✅ All core functionality

**Limitations:**
- ❌ No graphical user interface
- ❌ No visual audio waveforms
- ❌ No GUI-based settings
- ❌ No visual status indicators
- ❌ Limited real-time feedback

### Headless Mode Controls

```bash
# In headless mode, use these controls:
# Ctrl+C - Stop listening and exit
# The application will show:
# - Translation results in real-time
# - Processing status
# - Session statistics
```

### Headless Mode Configuration

```yaml
# In config.yaml, optimize for headless operation:
gui:
  headless_mode: true
  diagnostic_mode: false

system:
  enable_logging: true
  log_level: "INFO"

monitoring:
  enabled: true
  enable_performance_monitoring: true
```

### Troubleshooting Headless Mode

**Issue: Audio not working in headless mode**
```bash
# Check audio devices
arecord -l
aplay -l

# Test microphone
arecord -d 5 test.wav && aplay test.wav

# Check PulseAudio
pulseaudio --check
pactl list sources short
```

**Issue: No output in headless mode**
```bash
# Enable debug logging
uv run python -m src.main --headless --log-level DEBUG

# Check logs
tail -f ~/.local/share/interpretation/logs/error.log
```

**Issue: Headless mode not starting**
```bash
# Force offscreen Qt platform
QT_QPA_PLATFORM=offscreen uv run python -m src.main --headless

# Check if GUI libraries are interfering
python3 -c "
import os
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
from PyQt6.QtWidgets import QApplication
app = QApplication([])
print('Headless Qt initialization successful')
"
```

## Network and Connectivity Issues

### Issue: Model Download Timeouts

**Symptoms:**
- Downloads fail with timeout errors
- Slow download speeds
- Interrupted downloads

**Solutions:**

1. **Check Network Connection**
   ```bash
   # Test internet connectivity
   ping -c 4 8.8.8.8
   
   # Test DNS resolution
   nslookup huggingface.co
   
   # Check download speed
   wget -O /dev/null http://speedtest.wdc01.softlayer.com/downloads/test10.zip
   ```

2. **Configure Download Settings**
   ```bash
   # Increase timeout
   mako --download-timeout 600
   
   # Use different mirror
   mako --download-mirror https://mirror.huggingface.co
   
   # Resume interrupted downloads
   mako --resume-downloads
   ```

3. **Manual Download**
   ```bash
   # Download with wget
   wget --continue --timeout=600 https://huggingface.co/model-url
   
   # Use curl with retry
   curl -L --retry 3 --retry-delay 5 -o model.bin https://huggingface.co/model-url
   ```

4. **Proxy Configuration**
   ```bash
   # Set proxy if needed
   export http_proxy=http://proxy.company.com:8080
   export https_proxy=http://proxy.company.com:8080
   
   # Configure git proxy for model downloads
   git config --global http.proxy http://proxy.company.com:8080
   ```

## System Integration Issues

### Issue: Service Management Problems

**Symptoms:**
- Systemd service won't start
- Service crashes repeatedly
- Permission denied errors

**Solutions:**

1. **Check Service Status**
   ```bash
   # Check service status
   sudo systemctl status mako
   
   # View service logs
   sudo journalctl -u mako -f
   
   # Check service file
   sudo systemctl cat mako
   ```

2. **Fix Service Configuration**
   ```bash
   # Reload systemd configuration
   sudo systemctl daemon-reload
   
   # Reset failed service
   sudo systemctl reset-failed mako
   
   # Restart service
   sudo systemctl restart mako
   ```

3. **Fix Permissions**
   ```bash
   # Check service file permissions
   ls -la /etc/systemd/system/mako.service
   
   # Fix ownership
   sudo chown root:root /etc/systemd/system/mako.service
   sudo chmod 644 /etc/systemd/system/mako.service
   ```

4. **Debug Service Issues**
   ```bash
   # Run service manually
   sudo -u mako /opt/mako/bin/mako --debug
   
   # Check environment variables
   sudo systemctl show-environment
   
   # Test service configuration
   sudo systemd-analyze verify /etc/systemd/system/mako.service
   ```

## Getting Additional Help

### Collecting Diagnostic Information

When seeking help, collect this information:

```bash
# Comprehensive system validation
./scripts/validate_installation.py --verbose --output system_validation.json

# Configuration validation
./scripts/validate_configuration.py --verbose --output config_validation.json

# Test setup instructions
./scripts/test_setup_instructions.py --verbose --output setup_test.json

# System information
uv --version > system_info.txt
python3 --version >> system_info.txt
nvidia-smi >> system_info.txt 2>/dev/null || echo "No GPU" >> system_info.txt

# Error logs
tail -n 100 ~/.local/share/interpretation/logs/error.log > error_log.txt 2>/dev/null || echo "No error log found" > error_log.txt

# Model information
./scripts/setup_models.sh list > model_info.txt

# Package information
uv tree > packages.txt 2>/dev/null || uv pip list > packages.txt

# Audio system information
aplay -l > audio_info.txt 2>&1
arecord -l >> audio_info.txt 2>&1
```

### Support Channels

1. **GitHub Issues**: https://github.com/your-repo/mako/issues
2. **Community Forum**: https://forum.mako.ai
3. **Discord**: https://discord.gg/mako
4. **Stack Overflow**: Tag questions with `mako-interpretation`

### Professional Support

For enterprise support or custom solutions:
- Email: support@mako.ai
- Website: https://mako.ai/support

---

## Related Documentation

- **[User Manual](user-manual.md)** - Complete usage guide
- **[Installation Guide](../deployment/installation.md)** - Setup instructions and troubleshooting
- **[Configuration Reference](../deployment/configuration.md)** - All configuration options
- **[Development Setup](../developer/setup.md)** - Developer environment setup
- **[Navigation Guide](../NAVIGATION.md)** - Find any documentation quickly

**Last Updated**: 2025-01-16 | **Maintained By**: Mako Development Team