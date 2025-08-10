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
- Python 3.11+ (managed via uv)
- uv package manager (recommended)
- CUDA 11.8+ (for GPU acceleration)

## Installation

### Prerequisites
- Git
- Ubuntu 24.04 LTS (recommended) or compatible Linux distribution
- uv package manager (will be installed automatically)

### Quick Setup with uv (Recommended)

For automated setup using modern Python tooling, use the provided setup script:
```bash
# Clone the repository
git clone https://github.com/interpretation-team/realtime-offline-interpretation.git
cd realtime-offline-interpretation

# Run automated setup script with uv
./setup_dev_env.sh
```

This script will:
- Install uv package manager
- Install Python 3.11
- Create virtual environment
- Install all dependencies
- Set up system dependencies
- Run tests to verify installation

### Manual Setup with uv

1. **Clone the repository:**
```bash
git clone https://github.com/interpretation-team/realtime-offline-interpretation.git
cd realtime-offline-interpretation
```

2. **Install uv package manager:**
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.cargo/bin:$PATH"
```

3. **Install Python 3.11 and create virtual environment:**
```bash
# Install Python 3.11
uv python install 3.11

# Create virtual environment
uv venv
```

4. **Install dependencies:**
```bash
# For CUDA-enabled systems
uv add torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

# For CPU-only systems
uv add torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu

# Sync all dependencies
uv sync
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
# Run test suite
uv run pytest tests/ -v

# Test application startup
uv run python -m src.main --help
```

### uv Environment Management

**Running the application:**
```bash
uv run python -m src.main
```

**Running tests:**
```bash
uv run pytest
```

**Adding new dependencies:**
```bash
# Runtime dependency
uv add <package-name>

# Development dependency
uv add --dev <package-name>
```

**Syncing dependencies:**
```bash
# Install/update all dependencies
uv sync

# Sync without dev dependencies (production)
uv sync --no-dev
```

### Development Setup with uv

Development dependencies are automatically managed through `pyproject.toml`:
```bash
# Sync all dependencies including dev tools
uv sync

# Run development tools
uv run black src/ tests/        # Code formatting
uv run flake8 src/ tests/       # Linting
uv run mypy src/                # Type checking
uv run pytest                   # Testing
```

For a complete development setup, see `QUICKSTART.md`.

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
uv run pytest tests/ -v --cov=src
```

### Code Formatting
```bash
uv run black src/ tests/
uv run flake8 src/ tests/
uv run mypy src/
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