# Mako Documentation

A real-time offline interpretation system for Thai-English language pairs, running entirely on local hardware without requiring internet connectivity.

> **📋 Find anything quickly:** Use the **[Complete Table of Contents](TABLE_OF_CONTENTS.md)** or **[Navigation Guide](NAVIGATION.md)** to find any documentation.

## Documentation Structure

This documentation is organized into four main categories:

### User Documentation
- **[User Manual](user/user-manual.md)** - Comprehensive usage guide
- **[Troubleshooting](user/troubleshooting.md)** - Common issues and solutions

### Deployment Documentation  
- **[Installation Guide](deployment/installation.md)** - Complete setup instructions
- **[Configuration Reference](deployment/configuration.md)** - All configuration options
- **[System Requirements](deployment/system-requirements.md)** - Hardware and software requirements
- **[Production Checklist](deployment/production-checklist.md)** - Production deployment guide

### Developer Documentation
- **[Development Setup](developer/setup.md)** - Development environment setup
- **[Model Distribution Guide](developer/model-distribution.md)** - Team model management
- **[Deprecated Files](developer/deprecated-files.md)** - Legacy file information

### Configuration Examples
- **[Development Examples](examples/development/)** - Development configurations
- **[Production Examples](examples/production/)** - Production configurations  
- **[Specialized Examples](examples/specialized/)** - Special use case configurations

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

> **📖 New to Mako?** Follow the complete [User Manual](user/user-manual.md) for detailed guidance, or check [System Requirements](deployment/system-requirements.md) first.

## System Requirements

### Minimum Requirements
- **OS**: Ubuntu 24.04 LTS (recommended) or Ubuntu 22.04+
- **CPU**: Intel i5 or AMD Ryzen 5 (4+ cores)
- **RAM**: 8GB (system uses up to 6GB)
- **Storage**: 10GB free space for models
- **Audio**: Working microphone and speakers

### Recommended Requirements
- **OS**: Ubuntu 24.04 LTS
- **CPU**: Intel i7 gen 10+ or AMD Ryzen 7 3700X+
- **RAM**: 32GB (system uses up to 12GB)
- **GPU**: NVIDIA RTX 3070 or equivalent (8GB+ VRAM)
- **Storage**: 20GB+ SSD storage
- **Audio**: High-quality USB microphone

## Installation

### Automated Installation (Recommended)

The setup script handles all dependencies and configuration:

```bash
# Clone repository
git clone https://github.com/izaccth/mako.git
cd mako

# Run automated setup
./setup_dev_env.sh
```

This installs:
- uv package manager
- Python 3.11 and virtual environment
- All system and Python dependencies
- Essential AI models
- Configuration templates

### Manual Installation

For custom installations, see the [Installation Guide](deployment/installation.md) for detailed instructions including:
- Manual dependency installation
- Custom model selection
- GPU/CUDA setup
- Troubleshooting common issues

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

### Example Workflow
```
1. Select Thai→English mode
2. Click "Start Speaking"
3. Say: "สวัสดีครับ ผมชื่อจอห์น"
4. See: "Hello, my name is John."
```

## Configuration

Mako uses a flexible configuration system supporting YAML and JSON formats.

### Quick Configuration

```bash
# Use development configuration (CPU-only, debug logging)
cp config/examples/development.yaml ~/.config/interpretation/config.yaml

# Use production configuration (GPU-enabled, optimized)
cp config/examples/production.yaml ~/.config/interpretation/config.yaml

# Use CPU-only configuration
cp config/examples/cpu-only.yaml ~/.config/interpretation/config.yaml
```

### Configuration Locations

Mako searches for configuration in this order:
1. `./config/config.yaml` (project-local)
2. `~/.config/interpretation/config.yaml` (user-specific)
3. `/etc/interpretation/config.yaml` (system-wide)

### Key Settings

- **Audio**: Sample rates, devices, noise reduction
- **ASR Models**: pythaiASR (Thai), Whisper (multilingual)
- **MT Models**: MarianMT (fast), M2M-100 (quality)
- **System**: Memory limits, GPU settings, performance tuning
- **Monitoring**: Performance metrics, system monitoring

For complete configuration options, see the [Configuration Reference](deployment/configuration.md).

## Architecture

Mako follows a modular, pipeline-based architecture:

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│    Audio    │───▶│     ASR     │───▶│     MT      │
│ Processing  │    │  Pipeline   │    │  Pipeline   │
└─────────────┘    └─────────────┘    └─────────────┘
       │                   │                   │
       ▼                   ▼                   ▼
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│    GUI      │    │   Model     │    │  Resource   │
│ Controller  │    │  Manager    │    │  Monitor    │
└─────────────┘    └─────────────┘    └─────────────┘
```

### Core Components

- **Audio Processing**: Real-time audio capture, buffering, and preprocessing
- **ASR Pipeline**: Speech recognition with multiple model backends
- **MT Pipeline**: Machine translation with automatic fallback
- **Model Manager**: Intelligent model loading, caching, and switching
- **Resource Monitor**: System performance monitoring and optimization
- **GUI Controller**: Desktop interface with real-time feedback

### Project Structure
```
src/
├── audio/          # Audio capture and processing
├── asr/            # Speech recognition backends
├── mt/             # Machine translation backends
├── gui/            # Desktop application interface
├── models/         # Model management and caching
└── config/         # Configuration management
```

## Development

### Development Environment

```bash
# Set up development environment
./setup_dev_env.sh

# Install development dependencies
uv sync --all-extras

# Run tests
uv run pytest tests/ -v --cov=src

# Code formatting and linting
uv run black src/ tests/
uv run flake8 src/ tests/
uv run mypy src/
```

### Development Guidelines

- **Python 3.11+** with full type hints
- **Dataclasses** for data structures
- **Async/await** for audio processing and model operations
- **pytest** with >80% test coverage
- **Module boundaries** - use manager classes for cross-module communication

### Running Commands

```bash
# Start application
uv run python -m src.main

# Run tests
uv run pytest

# Add dependencies
uv add <package-name>              # Runtime dependency
uv add --dev <package-name>        # Development dependency

# Sync dependencies
uv sync                            # All dependencies
uv sync --no-dev                   # Production only
```

## Documentation

- **[Installation Guide](deployment/installation.md)**: Complete setup instructions
- **[Configuration Reference](deployment/configuration.md)**: All configuration options
- **[User Manual](user/user-manual.md)**: Comprehensive usage guide
- **[Model Distribution Guide](developer/model-distribution.md)**: Team model management
- **[Complete Navigation Guide](NAVIGATION.md)**: Find any documentation quickly

## Support

### Getting Help

- **GitHub Issues**: Bug reports and feature requests
- **Documentation**: Comprehensive guides and references
- **Community**: Discussions and user support

### Troubleshooting

Common issues and solutions:

```bash
# Check installation
uv run python -m src.main --version

# Validate configuration
uv run python -m src.main --config-check

# Test audio system
arecord -d 5 test.wav && aplay test.wav

# Debug mode
uv run python -m src.main --debug
```

For detailed troubleshooting, see the [Troubleshooting Guide](user/troubleshooting.md) and [Installation Guide](deployment/installation.md#troubleshooting).

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes with tests
4. Ensure all tests pass (`uv run pytest`)
5. Format code (`uv run black src/ tests/`)
6. Submit a pull request

For development guidelines, see the [Development Setup Guide](developer/setup.md).

---

## Documentation Navigation

- **📋 [Complete Table of Contents](TABLE_OF_CONTENTS.md)** - Master index of all documentation
- **🧭 [Navigation Guide](NAVIGATION.md)** - Find any documentation quickly
- **🚀 [Quick Start](../README.md#quick-start)** - Get started in 5 minutes  
- **📖 [User Manual](user/user-manual.md)** - Complete usage guide
- **⚙️ [Installation Guide](deployment/installation.md)** - Setup instructions
- **🔧 [Configuration Reference](deployment/configuration.md)** - All configuration options
- **🛠️ [Development Setup](developer/setup.md)** - Developer environment
- **❓ [Troubleshooting](user/troubleshooting.md)** - Common issues and solutions

**Last Updated**: 2025-01-16 | **Maintained By**: Mako Development Team