# Mako

A real-time offline interpretation system for Thai-English language pairs, running entirely on local hardware without requiring internet connectivity.

## Quick Start

Get Mako running in minutes:

```bash
# Clone the repository
git clone https://github.com/izaccth/mako.git
cd mako

# Run automated setup (installs everything)
./setup_dev_env.sh

# Start the application
uv run python -m src.main
```

## Documentation

> **📋 Complete Documentation**: See **[docs/](docs/)** directory, **[Table of Contents](docs/TABLE_OF_CONTENTS.md)**, or **[Navigation Guide](docs/NAVIGATION.md)** for all documentation.

### For Users
- **[User Manual](docs/user/user-manual.md)** - Comprehensive usage guide
- **[Troubleshooting](docs/user/troubleshooting.md)** - Common issues and solutions
- **[Diagnostic Tools](docs/user/diagnostic-tools.md)** - System diagnostics and validation

### For Deployment
- **[Installation Guide](docs/deployment/installation.md)** - Complete setup instructions
- **[Configuration Reference](docs/deployment/configuration.md)** - All configuration options
- **[System Requirements](docs/deployment/system-requirements.md)** - Hardware and software requirements
- **[GUI Platform Compatibility](docs/deployment/gui-platform-compatibility.md)** - Qt platform setup and troubleshooting
- **[Production Checklist](docs/deployment/production-checklist.md)** - Production deployment guide

### For Developers
- **[Development Setup](docs/developer/setup.md)** - Development environment setup
- **[Model Distribution Guide](docs/developer/model-distribution.md)** - Team model management
- **[Deprecated Files](docs/developer/deprecated-files.md)** - Legacy file information

### Configuration Examples
- **[Development](docs/examples/development/)** - Development configurations
- **[Production](docs/examples/production/)** - Production configurations  
- **[Specialized](docs/examples/specialized/)** - Special use case configurations

## Features

- **Real-time Processing**: Sub-2 second total processing latency
- **Offline Operation**: No internet connectivity required after initial setup
- **Bidirectional Translation**: Thai ↔ English support with automatic language detection
- **Multiple Model Support**: Configurable ASR and MT backends with automatic fallback
- **GPU Acceleration**: Optimized for CUDA-enabled hardware with CPU fallback
- **Professional GUI**: Desktop application with comprehensive monitoring and controls
- **Extensible Architecture**: Modular design supporting multiple language pairs

## System Requirements

### Minimum Requirements
- **OS**: Ubuntu 24.04 LTS (recommended) or Ubuntu 22.04+
- **CPU**: Intel i5 or AMD Ryzen 5 (4+ cores)
- **RAM**: 8GB (system uses up to 6GB)
- **Storage**: 10GB free space for models
- **Audio**: Working microphone and speakers
- **Display**: X11 or Wayland (GUI mode) or headless support

### Recommended Requirements
- **OS**: Ubuntu 24.04 LTS
- **CPU**: Intel i7 gen 10+ or AMD Ryzen 7 3700X+
- **RAM**: 32GB (system uses up to 12GB)
- **GPU**: NVIDIA RTX 3070 or equivalent (8GB+ VRAM)
- **Storage**: 20GB+ SSD storage
- **Audio**: High-quality USB microphone
- **Display**: X11 with proper Qt6 libraries

### Platform Compatibility

**Supported Display Systems:**
- **X11**: Full GUI support with automatic platform detection
- **Wayland**: Full GUI support with fallback to XWayland
- **Headless**: Command-line interface for servers and containers
- **Remote**: SSH with X11 forwarding, VNC, remote desktop

**GUI Dependencies:**
- Qt6 platform libraries (automatically detected and installed)
- XCB libraries for X11 support
- Wayland libraries for Wayland support
- Automatic fallback to headless mode if GUI unavailable

## Basic Usage

1. **Launch Mako**
   ```bash
   uv run python -m src.main
   ```

2. **Select Language Direction**
   - Click the **Thai ↔ English** toggle
   - Thai→English: Speak Thai, get English text
   - English→Thai: Speak English, get Thai text

3. **Start Speaking**
   - Click **"Start Speaking"** or use push-to-talk (Spacebar)
   - Speak clearly at normal pace
   - View results in real-time

## Troubleshooting

### GUI Won't Start?

```bash
# Run platform diagnostics
uv run python -m src.main --gui-diagnostics

# Try headless mode
uv run python -m src.main --headless

# Install missing Qt dependencies (Ubuntu/Debian)
sudo apt-get install python3-pyqt6 libxcb-cursor0-dev
```

### Common Issues

- **"Qt platform plugin" errors**: Install Qt6 libraries and run diagnostics
- **Audio not working**: Check microphone permissions and PulseAudio
- **Models not downloading**: Check internet connection and disk space
- **High memory usage**: Use CPU-only mode or smaller models

For detailed troubleshooting, see the [Troubleshooting Guide](docs/user/troubleshooting.md).

## Support

- **GitHub Issues**: Bug reports and feature requests
- **Documentation**: Comprehensive guides and references in the `docs/` directory
- **Community**: Discussions and user support

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes with tests
4. Ensure all tests pass (`uv run pytest`)
5. Format code (`uv run black src/ tests/`)
6. Submit a pull request

For detailed development guidelines, see the [Development Setup Guide](docs/developer/setup.md).