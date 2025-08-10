# Quick Start Guide - Real-time Offline Interpretation System

This guide helps you get started with the Real-time Offline Interpretation System using modern Python tooling with `uv`.

## Prerequisites

- Ubuntu 24.04 LTS (recommended)
- Git
- Internet connection for initial setup

## Quick Setup

### 1. Clone the Repository

```bash
git clone <repository-url>
cd realtime-offline-interpretation
```

### 2. Run Setup Script

For development:
```bash
./setup_dev_env.sh
```

For production:
```bash
./setup_production.sh
```

## Manual Setup with uv

If you prefer manual setup or the script doesn't work:

### 1. Install uv

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.cargo/bin:$PATH"
```

### 2. Install Python 3.11

```bash
uv python install 3.11
```

### 3. Create Virtual Environment

```bash
uv venv
```

### 4. Install Dependencies

For CUDA-enabled systems:
```bash
uv add torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
uv sync
```

For CPU-only systems:
```bash
uv add torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
uv sync
```

### 5. Install System Dependencies (Ubuntu)

```bash
sudo apt update
sudo apt install -y pulseaudio pulseaudio-utils alsa-utils portaudio19-dev
sudo apt install -y python3-pyqt6 python3-pyqt6.qtmultimedia
sudo apt install -y build-essential git curl
```

## Running the Application

### Development Mode

```bash
uv run python -m src.main
```

### Running Tests

```bash
uv run pytest
```

### Code Formatting

```bash
uv run black src/ tests/
```

### Type Checking

```bash
uv run mypy src/
```

## Common uv Commands

### Adding Dependencies

```bash
# Add runtime dependency
uv add <package-name>

# Add development dependency
uv add --dev <package-name>

# Add with specific version
uv add "package-name>=1.0.0"
```

### Managing Environment

```bash
# Sync dependencies (install/update)
uv sync

# Sync without dev dependencies
uv sync --no-dev

# Update all dependencies
uv sync --upgrade

# Show installed packages
uv pip list
```

### Running Commands

```bash
# Run Python script
uv run python script.py

# Run module
uv run python -m module.name

# Run with specific Python version
uv run --python 3.11 python script.py
```

## Project Structure

```
realtime-offline-interpretation/
├── .python-version          # Python version (3.11)
├── pyproject.toml           # Project configuration and dependencies
├── uv.lock                  # Locked dependencies (auto-generated)
├── setup_dev_env.sh         # Development setup script
├── setup_production.sh      # Production setup script
├── src/                     # Source code
│   ├── __init__.py
│   ├── main.py             # Application entry point
│   ├── audio/              # Audio processing modules
│   ├── asr/                # ASR (speech recognition) modules
│   ├── mt/                 # MT (machine translation) modules
│   ├── models/             # Model management modules
│   ├── config/             # Configuration modules
│   └── gui/                # GUI modules
├── tests/                  # Test suite
└── README.md               # Project documentation
```

## Troubleshooting

### uv not found

If `uv` command is not found after installation:
```bash
export PATH="$HOME/.cargo/bin:$PATH"
# Add to ~/.bashrc or ~/.zshrc for persistence
echo 'export PATH="$HOME/.cargo/bin:$PATH"' >> ~/.bashrc
```

### CUDA Issues

If you have CUDA but PyTorch doesn't detect it:
```bash
# Reinstall PyTorch with CUDA
uv remove torch torchvision torchaudio
uv add torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

### Audio Issues

If audio capture doesn't work:
```bash
# Check audio system
pulseaudio --check -v
# Restart if needed
pulseaudio --kill && pulseaudio --start
```

### GUI Issues

If PyQt6 GUI doesn't start:
```bash
# Install system Qt6 packages
sudo apt install python3-pyqt6 python3-pyqt6.qtmultimedia
# Set display if using SSH
export DISPLAY=:0
```

## Performance Tips

1. **Use CUDA**: Install NVIDIA drivers and CUDA toolkit for GPU acceleration
2. **Memory**: Ensure at least 16GB RAM for optimal performance
3. **Storage**: Use SSD for model caching directory (`~/.cache/interpretation_models/`)
4. **CPU**: Multi-core CPU recommended (i7 gen 10 or equivalent)

## Next Steps

1. Run the application: `uv run python -m src.main`
2. Check the configuration: Review `src/config/` modules
3. Run tests: `uv run pytest`
4. Read the full documentation in `README.md`

For detailed development information, see the design document at `.kiro/specs/realtime-offline-interpretation/design.md`.