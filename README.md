# Real-time Offline Interpretation System

A modular, pipeline-based system for real-time speech-to-text translation between Thai and English languages, running entirely offline on local hardware.

## Features

- **Real-time Processing**: Sub-2 second total processing latency
- **Offline Operation**: No internet connectivity required
- **Multiple Model Support**: Configurable ASR and MT backends with automatic fallback
- **GPU Acceleration**: Optimized for CUDA-enabled hardware with CPU fallback
- **Professional GUI**: Desktop application with comprehensive monitoring and controls
- **Extensible Architecture**: Designed to scale to 4-5 language pairs

## Supported Language Pairs

- Thai → English
- English → Thai

## System Requirements

### Recommended Hardware
- CPU: Intel i7 gen 10 or equivalent
- RAM: 32GB (system uses up to 12GB)
- GPU: NVIDIA RTX 3070 or equivalent (8GB VRAM)
- Storage: 10GB free space for models

### Software Requirements
- Ubuntu 24.04 LTS (primary target)
- Python 3.9+
- CUDA 11.8+ (for GPU acceleration)

## Installation

### Prerequisites
- Python 3.9+ with pip
- Git
- Ubuntu 24.04 LTS (recommended) or compatible Linux distribution

### Quick Setup (Recommended)

For automated setup, use the provided setup script:
```bash
# Clone the repository
git clone https://github.com/interpretation-team/realtime-offline-interpretation.git
cd realtime-offline-interpretation

# Run automated setup script
./setup_dev_env.sh
```

### Manual Step-by-Step Installation

1. **Clone the repository:**
```bash
git clone https://github.com/interpretation-team/realtime-offline-interpretation.git
cd realtime-offline-interpretation
```

2. **Create and activate virtual environment:**
```bash
# Create virtual environment
python3 -m venv int_env

# Activate virtual environment (Linux/macOS)
source int_env/bin/activate

# On Windows (if applicable)
# int_env\Scripts\activate
```

3. **Upgrade pip and install Python dependencies:**
```bash
# Ensure latest pip
pip install --upgrade pip

# Install all Python dependencies
pip install -r requirements.txt
```

4. **Install system dependencies (Ubuntu/Debian):**
```bash
# Update package list
sudo apt update

# Audio system dependencies
sudo apt install pulseaudio pulseaudio-utils alsa-utils

# Development libraries for audio processing
sudo apt install portaudio19-dev python3-pyaudio

# GUI framework dependencies
sudo apt install python3-pyqt6 python3-pyqt6.qtmultimedia

# Optional: CUDA toolkit for GPU acceleration
# Follow NVIDIA's official installation guide for your system
```

5. **Verify installation:**
```bash
# Test configuration system
python -m src.main --config-check

# Run test suite
python -m pytest tests/ -v
```

### Virtual Environment Management

**Activating the environment:**
```bash
source int_env/bin/activate
```

**Deactivating the environment:**
```bash
deactivate
```

**Updating dependencies:**
```bash
# With virtual environment activated
pip install --upgrade -r requirements.txt
```

### Development Setup

For development work, install additional development dependencies:
```bash
# Install development tools
pip install pytest pytest-cov black flake8 mypy

# Install pre-commit hooks (optional)
pip install pre-commit
pre-commit install
```

## Architecture

The system follows a modular architecture with the following components:

- **Audio Processing**: Handles microphone input, buffering, and preprocessing
- **ASR Pipeline**: Speech recognition with PyThaiASR, Whisper backends
- **MT Pipeline**: Translation with MarianMT, M2M-100, NLLB models
- **Model Manager**: Intelligent model loading, caching, and switching
- **Resource Monitor**: System performance monitoring and optimization
- **GUI Controller**: Desktop interface with real-time feedback

## Configuration

The system uses a comprehensive configuration system with dataclass schemas. Configuration files are stored in `~/.config/interpretation/config.json`.

Key configuration sections:
- ASR settings (models, thresholds, timeouts)
- MT settings (models, confidence levels)
- Audio processing (sample rates, devices)
- System resources (memory limits, GPU temperature)
- GUI preferences (themes, display options)

## Development

### Project Structure
```
src/
├── audio/          # Audio processing components
├── asr/            # ASR pipeline and backends
├── mt/             # MT pipeline and backends
├── gui/            # Desktop GUI application
└── config/         # Configuration management
```

### Running Tests
```bash
pytest tests/ -v --cov=src
```

### Code Formatting
```bash
black src/ tests/
flake8 src/ tests/
```

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Ensure all tests pass
6. Submit a pull request

## Support

For issues and questions, please open an issue on the GitHub repository.