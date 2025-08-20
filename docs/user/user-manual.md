# Mako User Manual

Welcome to Mako, a real-time offline interpretation system for Thai-English language pairs. This manual will guide you through installation, setup, and usage of the system.

## Table of Contents

1. [Introduction](#introduction)
2. [System Requirements](#system-requirements)
3. [Installation](#installation)
4. [First-Time Setup](#first-time-setup)
5. [Using Mako](#using-mako)
6. [Configuration](#configuration)
7. [Troubleshooting](#troubleshooting)
8. [Advanced Features](#advanced-features)
9. [Performance Tips](#performance-tips)
10. [Support](#support)

## Introduction

Mako is designed to provide real-time, offline interpretation between Thai and English languages. The system uses advanced AI models for speech recognition (ASR) and machine translation (MT) to convert spoken language in real-time without requiring an internet connection.

### Key Features

- **Real-time Processing**: Sub-2 second total processing time
- **Offline Operation**: No internet connection required after setup
- **Bidirectional Translation**: Thai ↔ English support
- **Multiple Model Support**: Automatic fallback between different AI models
- **Professional Interface**: Clean, intuitive desktop application
- **High Accuracy**: Optimized models for Thai-English language pairs
- **Resource Efficient**: Optimized for consumer hardware

### Supported Languages

- **Thai** (ไทย) - Primary support with multiple model options
- **English** - Full bidirectional support

## System Requirements

### Minimum Requirements

- **Operating System**: Ubuntu 24.04 LTS (recommended) or Ubuntu 22.04+
- **Processor**: Intel i5 or AMD Ryzen 5 (4+ cores)
- **Memory**: 8GB RAM
- **Storage**: 10GB free space
- **Audio**: Working microphone and speakers/headphones
- **Internet**: Required only for initial model download

### Recommended Requirements

- **Operating System**: Ubuntu 24.04 LTS
- **Processor**: Intel i7 gen 10+ or AMD Ryzen 7 3700X+
- **Memory**: 32GB RAM
- **Graphics**: NVIDIA RTX 3070 or better (8GB+ VRAM)
- **Storage**: 20GB+ SSD storage
- **Audio**: High-quality USB microphone
- **Internet**: Broadband connection for model downloads

### Hardware Notes

- **GPU Acceleration**: NVIDIA GPUs with CUDA support significantly improve performance
- **Audio Quality**: Better microphones improve speech recognition accuracy
- **SSD Storage**: Recommended for faster model loading
- **Memory**: More RAM allows for better model caching and performance

## Installation

### Quick Installation (Recommended)

1. **Download Mako**
   ```bash
   # Download the latest release
   wget https://github.com/your-repo/mako/releases/latest/download/mako-installer.sh
   chmod +x mako-installer.sh
   ```

2. **Run Installation**
   ```bash
   # For single user installation
   ./mako-installer.sh
   
   # For system-wide installation with GPU support
   sudo ./mako-installer.sh --system --gpu
   ```

3. **Wait for Completion**
   The installer will:
   - Install system dependencies
   - Set up Python environment
   - Download and install Mako
   - Download AI models
   - Create desktop shortcuts

### Manual Installation

If you prefer manual installation or need to customize the process:

1. **Install System Dependencies**
   ```bash
   sudo apt update
   sudo apt install -y \
       pulseaudio pulseaudio-utils alsa-utils portaudio19-dev \
       python3-pyqt6 python3-pyqt6.qtmultimedia \
       build-essential git curl
   ```

2. **Install uv Package Manager**
   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   export PATH="$HOME/.cargo/bin:$PATH"
   ```

3. **Install Mako**
   ```bash
   # From PyPI (when available)
   uv tool install mako
   
   # Or from source
   git clone https://github.com/your-repo/mako.git
   cd mako
   uv sync
   ```

4. **Install GPU Support (Optional)**
   ```bash
   sudo apt install nvidia-cuda-toolkit
   uv add torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
   ```

## First-Time Setup

### 1. Launch Mako

After installation, you can launch Mako in several ways:

- **Desktop Application**: Click the Mako icon in your applications menu
- **Command Line**: Type `mako` in terminal
- **Direct Launch**: Run `python -m src.main` from the installation directory

### 2. Initial Configuration Wizard

When you first launch Mako, the setup wizard will guide you through:

1. **Audio Device Selection**
   - Choose your microphone
   - Test audio input levels
   - Configure audio sensitivity

2. **Model Download**
   - Download required AI models
   - Choose model quality vs. speed preferences
   - Verify model installation

3. **Performance Settings**
   - Configure GPU usage (if available)
   - Set memory limits
   - Choose processing priorities

4. **Interface Preferences**
   - Select theme (light/dark)
   - Configure font sizes
   - Set display preferences

### 3. Audio Setup

Proper audio setup is crucial for good performance:

1. **Microphone Selection**
   - Use a high-quality USB microphone if possible
   - Avoid built-in laptop microphones for best results
   - Position microphone 6-12 inches from your mouth

2. **Audio Levels**
   - Speak normally and adjust input levels
   - Aim for green levels, avoid red (clipping)
   - Test with both quiet and normal speech

3. **Environment**
   - Use in a quiet environment when possible
   - Minimize background noise
   - Consider acoustic treatment for professional use

### 4. Model Verification

Verify that models are working correctly:

1. **Test Speech Recognition**
   - Speak a simple Thai phrase
   - Verify Thai text appears correctly
   - Try the same with English

2. **Test Translation**
   - Verify translations appear in target language
   - Check translation quality and accuracy
   - Test both Thai→English and English→Thai

## Using Mako

### Basic Operation

1. **Start the Application**
   - Launch Mako from desktop or command line
   - Wait for models to load (first launch may take longer)
   - Verify "Ready" status indicator

2. **Select Language Direction**
   - Use the Thai ↔ English toggle button
   - Thai→English: Speak Thai, get English text
   - English→Thai: Speak English, get Thai text

3. **Begin Speaking**
   - Click "Start Speaking" or use push-to-talk
   - Speak clearly at normal pace
   - Watch audio level indicators

4. **View Results**
   - Source language text appears in top panel
   - Translated text appears in bottom panel
   - Confidence scores show translation quality

### Interface Overview

```
┌─────────────────────────────────────────────────────────────┐
│ Mako - Real-time Interpretation                             │
├─────────────────────────────────────────────────────────────┤
│ [Thai ↔ English] [Settings] [History] [Help]               │
├─────────────────────────────────────────────────────────────┤
│ Source Language (Thai)                                      │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ สวัสดีครับ ผมชื่อจอห์น                                    │ │
│ │ Confidence: 95%                                         │ │
│ └─────────────────────────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────────┤
│ Target Language (English)                                   │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ Hello, my name is John.                                 │ │
│ │ Confidence: 92%                                         │ │
│ └─────────────────────────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────────┤
│ [●] Recording  [Audio: ████████░░] [Processing: ASR→MT]     │
│ [Start Speaking] [Stop] [Clear]                             │
└─────────────────────────────────────────────────────────────┘
```

### Operating Modes

#### 1. Continuous Mode (Default)
- Automatically detects when you start and stop speaking
- Processes speech in real-time
- Best for natural conversation flow

#### 2. Push-to-Talk Mode
- Hold spacebar or click button to record
- Release to process speech
- Better for noisy environments
- More precise control over recording

#### 3. Manual Mode
- Click "Start" to begin recording
- Click "Stop" to end recording
- Good for longer speeches or presentations

### Working with Results

#### Viewing Translations
- **Source Text**: Shows what the system heard in original language
- **Target Text**: Shows the translation in target language
- **Confidence Scores**: Indicate reliability of recognition and translation
- **Processing Time**: Shows how long each step took

#### Managing History
- **View History**: Click History button to see past translations
- **Search**: Find specific translations using search function
- **Export**: Save translations to text file
- **Clear**: Remove old translations to free memory

#### Copying Results
- **Copy Source**: Right-click source text to copy
- **Copy Translation**: Right-click translated text to copy
- **Copy Both**: Use Ctrl+C to copy both source and translation
- **Auto-copy**: Enable in settings to automatically copy results

## Configuration

### Audio Settings

Access audio settings through Settings → Audio:

#### Input Device
- **Device Selection**: Choose microphone from dropdown
- **Sample Rate**: 16kHz (recommended) or 44.1kHz
- **Buffer Size**: Adjust for latency vs. stability
- **Channels**: Mono (recommended) or Stereo

#### Audio Processing
- **Noise Reduction**: Enable to filter background noise
- **Auto Gain Control**: Automatically adjust input levels
- **Voice Activity Detection**: Automatically detect speech
- **Sensitivity**: Adjust speech detection threshold

#### Audio Quality
- **Input Level**: Adjust microphone gain
- **Noise Gate**: Filter out quiet background sounds
- **Echo Cancellation**: Reduce audio feedback
- **Audio Enhancement**: Improve speech clarity

### Model Settings

Configure AI models through Settings → Models:

#### ASR (Speech Recognition) Models
- **Primary Model**: pythaiASR (recommended for Thai)
- **Fallback Models**: Thonburian Whisper, Faster-Whisper
- **Device**: GPU (recommended) or CPU
- **Confidence Threshold**: Minimum confidence for results

#### MT (Translation) Models
- **Primary Model**: MarianMT OPUS (recommended)
- **Fallback Models**: M2M-100, NLLB-200
- **Device**: GPU (recommended) or CPU
- **Translation Quality**: Balance speed vs. accuracy

#### Model Management
- **Cache Size**: Number of models to keep in memory
- **Auto-download**: Automatically download missing models
- **Model Updates**: Check for and install model updates
- **Storage Location**: Where models are stored on disk

### Performance Settings

Optimize performance through Settings → Performance:

#### System Resources
- **Memory Limit**: Maximum RAM usage (default: 12GB)
- **GPU Memory**: Maximum GPU memory usage
- **CPU Threads**: Number of processing threads
- **Processing Priority**: System priority level

#### Processing Options
- **Batch Size**: Process multiple inputs together
- **Mixed Precision**: Use FP16 for faster GPU processing
- **Model Quantization**: Reduce model size for speed
- **Parallel Processing**: Process ASR and MT simultaneously

#### Optimization
- **Thermal Management**: Prevent overheating
- **Power Management**: Balance performance and power usage
- **Background Processing**: Continue processing when minimized
- **Startup Optimization**: Faster application startup

### Interface Settings

Customize the interface through Settings → Interface:

#### Appearance
- **Theme**: Light, Dark, or Auto (follows system)
- **Font Size**: Adjust text size for readability
- **Font Family**: Choose preferred font
- **Color Scheme**: Customize colors

#### Layout
- **Window Size**: Default window dimensions
- **Panel Layout**: Arrange source/target panels
- **Button Layout**: Customize control buttons
- **Status Bar**: Show/hide status information

#### Behavior
- **Auto-scroll**: Automatically scroll to new results
- **History Limit**: Maximum number of saved translations
- **Notifications**: Enable/disable system notifications
- **Keyboard Shortcuts**: Customize hotkeys

## Troubleshooting

### Common Issues

#### 1. Application Won't Start

**Symptoms**: Mako doesn't launch or crashes immediately

**Solutions**:
```bash
# Check if all dependencies are installed
mako --check-dependencies

# Verify installation
mako --version

# Run with debug output
mako --debug

# Reinstall if necessary
./mako-installer.sh --repair
```

#### 2. No Audio Input Detected

**Symptoms**: Microphone not working, no audio levels

**Solutions**:
1. **Check Audio Devices**
   ```bash
   # List audio devices
   aplay -l
   arecord -l
   
   # Test microphone
   arecord -d 5 test.wav
   aplay test.wav
   ```

2. **Fix PulseAudio**
   ```bash
   # Restart PulseAudio
   pulseaudio --kill
   pulseaudio --start
   
   # Check PulseAudio status
   pulseaudio --check
   ```

3. **Check Permissions**
   ```bash
   # Add user to audio group
   sudo usermod -aG audio $USER
   # Log out and back in
   ```

#### 3. Poor Speech Recognition

**Symptoms**: Incorrect or missing transcriptions

**Solutions**:
1. **Improve Audio Quality**
   - Use external microphone
   - Reduce background noise
   - Speak clearly and at normal pace
   - Position microphone correctly

2. **Adjust Settings**
   - Lower confidence threshold
   - Enable noise reduction
   - Adjust audio sensitivity
   - Try different ASR model

3. **Check Language**
   - Verify correct language direction
   - Ensure speaking target language
   - Check for mixed languages

#### 4. Slow Performance

**Symptoms**: Long processing times, system lag

**Solutions**:
1. **Check System Resources**
   ```bash
   # Monitor CPU and memory
   htop
   
   # Check GPU usage (if available)
   nvidia-smi
   ```

2. **Optimize Settings**
   - Enable GPU acceleration
   - Reduce model cache size
   - Lower audio quality settings
   - Close other applications

3. **Hardware Upgrades**
   - Add more RAM
   - Use SSD storage
   - Upgrade to better GPU
   - Improve cooling

#### 5. Translation Quality Issues

**Symptoms**: Poor or incorrect translations

**Solutions**:
1. **Model Selection**
   - Try different MT models
   - Check model confidence scores
   - Verify model is properly loaded

2. **Input Quality**
   - Ensure clear speech recognition first
   - Check source text accuracy
   - Avoid complex or technical terms

3. **Context Awareness**
   - Provide context when possible
   - Use complete sentences
   - Avoid ambiguous phrases

### Error Messages

#### "Model Loading Failed"
- **Cause**: Missing or corrupted model files
- **Solution**: Re-download models using `mako --download-models`

#### "CUDA Out of Memory"
- **Cause**: GPU memory exhausted
- **Solution**: Reduce batch size or use CPU mode

#### "Audio Device Not Found"
- **Cause**: Microphone not connected or recognized
- **Solution**: Check connections and restart audio system

#### "Configuration Error"
- **Cause**: Invalid configuration file
- **Solution**: Reset configuration using `mako --reset-config`

### Performance Diagnostics

#### System Information
```bash
# Get system information
mako --system-info

# Check model status
mako --model-status

# Performance report
mako --performance-report
```

#### Log Files
- **Application Logs**: `~/.local/share/mako/logs/`
- **Error Logs**: `~/.local/share/mako/logs/error.log`
- **Performance Logs**: `~/.local/share/mako/logs/performance.log`

#### Debug Mode
```bash
# Run in debug mode
mako --debug --verbose

# Enable detailed logging
export LOG_LEVEL=DEBUG
mako
```

## Advanced Features

### Batch Processing

Process multiple audio files at once:

```bash
# Process audio files
mako --batch --input-dir /path/to/audio --output-dir /path/to/results

# Specify file formats
mako --batch --input "*.wav" --format json
```

### API Integration

Use Mako programmatically:

```python
from mako import MakoAPI

# Initialize API
api = MakoAPI()

# Process audio file
result = api.process_audio("speech.wav", source_lang="th", target_lang="en")
print(f"Translation: {result.translation}")

# Real-time processing
api.start_realtime_processing(callback=handle_result)
```

### Custom Models

Add your own trained models:

1. **Prepare Model**
   - Convert to compatible format
   - Create model configuration
   - Test model compatibility

2. **Install Model**
   ```bash
   mako --install-model /path/to/model --type asr --name custom_model
   ```

3. **Configure Usage**
   - Add to model list in settings
   - Set as primary or fallback
   - Test performance

### Scripting and Automation

Automate Mako operations:

```bash
#!/bin/bash
# Automated translation script

# Start Mako in background
mako --headless --api-port 8080 &

# Process files
for file in *.wav; do
    curl -X POST -F "audio=@$file" http://localhost:8080/translate
done

# Stop Mako
pkill mako
```

### Integration with Other Tools

#### OBS Studio Integration
- Use virtual audio cables
- Stream translations to OBS
- Real-time subtitle generation

#### Zoom/Teams Integration
- Use virtual microphone
- Real-time meeting translation
- Automated meeting notes

## Performance Tips

### Hardware Optimization

#### CPU Optimization
- **Multi-core Usage**: Enable parallel processing
- **CPU Governor**: Set to "performance" mode
- **Process Priority**: Increase Mako priority
- **Thermal Management**: Ensure adequate cooling

#### Memory Optimization
- **RAM Allocation**: Allocate sufficient memory
- **Model Caching**: Keep frequently used models in memory
- **Swap Usage**: Minimize swap file usage
- **Memory Cleanup**: Regular garbage collection

#### GPU Optimization
- **CUDA Settings**: Optimize CUDA memory allocation
- **Mixed Precision**: Use FP16 for faster processing
- **Batch Processing**: Process multiple inputs together
- **Temperature Monitoring**: Prevent thermal throttling

### Software Optimization

#### Model Selection
- **Quality vs Speed**: Choose appropriate models
- **Model Size**: Smaller models for real-time use
- **Fallback Strategy**: Configure smart fallbacks
- **Model Updates**: Keep models current

#### Audio Processing
- **Sample Rate**: Use optimal sample rate (16kHz)
- **Buffer Size**: Balance latency and stability
- **Preprocessing**: Enable appropriate filters
- **Format Optimization**: Use efficient audio formats

#### System Configuration
- **Background Apps**: Close unnecessary applications
- **System Services**: Disable unused services
- **Power Settings**: Use high-performance mode
- **Network**: Disable if not needed

### Usage Best Practices

#### Speaking Techniques
- **Clear Pronunciation**: Speak clearly and distinctly
- **Normal Pace**: Avoid speaking too fast or slow
- **Complete Sentences**: Use full sentences when possible
- **Consistent Volume**: Maintain steady speaking volume

#### Environment Setup
- **Quiet Space**: Use in low-noise environment
- **Microphone Position**: Optimal microphone placement
- **Acoustic Treatment**: Consider sound dampening
- **Lighting**: Good lighting for video calls if needed

#### Workflow Optimization
- **Preparation**: Prepare content in advance
- **Practice**: Practice with system before important use
- **Backup Plans**: Have fallback options ready
- **Regular Maintenance**: Keep system updated and optimized

## Support

### Getting Help

#### Documentation
- **User Manual**: This document
- **[Quick Start Guide](../../README.md#quick-start)** - Get started in 5 minutes
- **[Installation Guide](../deployment/installation.md)** - Complete setup instructions
- **[Troubleshooting Guide](troubleshooting.md)** - Common issues and solutions

#### Online Resources
- **GitHub Repository**: https://github.com/your-repo/mako
- **Issue Tracker**: Report bugs and request features
- **Discussions**: Community support and questions
- **Wiki**: Additional documentation and guides

#### Community Support
- **Discord Server**: Real-time chat support
- **Forum**: Detailed discussions and solutions
- **Stack Overflow**: Technical questions (tag: mako-interpretation)
- **Reddit**: Community discussions

### Reporting Issues

When reporting issues, please include:

1. **System Information**
   ```bash
   mako --system-info > system_info.txt
   ```

2. **Error Logs**
   ```bash
   # Recent error logs
   tail -n 100 ~/.local/share/mako/logs/error.log > error_log.txt
   ```

3. **Configuration**
   ```bash
   # Sanitized configuration (remove sensitive data)
   mako --export-config > config.txt
   ```

4. **Steps to Reproduce**
   - Detailed steps to reproduce the issue
   - Expected vs. actual behavior
   - Screenshots or recordings if helpful

### Contributing

#### Bug Reports
- Use GitHub Issues
- Follow issue template
- Provide detailed information
- Test with latest version

#### Feature Requests
- Describe use case clearly
- Explain expected behavior
- Consider implementation complexity
- Discuss with community first

#### Code Contributions
- Fork repository
- Create feature branch
- Follow coding standards
- Add tests for new features
- Submit pull request

#### Documentation
- Improve existing documentation
- Add examples and tutorials
- Translate to other languages
- Create video guides

### Professional Support

For professional support, training, or custom development:

- **Email**: support@mako.ai
- **Website**: https://mako.ai/support
- **Phone**: Available for enterprise customers
- **Consulting**: Custom implementation services

### License and Legal

Mako is released under the MIT License. See `LICENSE` file for details.

#### Third-Party Components
- PyTorch: BSD License
- Transformers: Apache 2.0 License
- PyQt6: GPL v3 License
- Other dependencies: See `requirements.txt`

#### Privacy Policy
- All processing is done locally
- No data is transmitted to external servers
- Audio data is not stored permanently
- User privacy is protected

---

## Related Documentation

- **[Installation Guide](../deployment/installation.md)** - Complete setup instructions
- **[Troubleshooting Guide](troubleshooting.md)** - Common issues and solutions
- **[Configuration Reference](../deployment/configuration.md)** - All configuration options
- **[Development Setup](../developer/setup.md)** - Developer environment setup
- **[Navigation Guide](../NAVIGATION.md)** - Find any documentation quickly

**Last Updated**: 2025-01-16 | **Maintained By**: Mako Development Team