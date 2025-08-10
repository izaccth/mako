#!/bin/bash

# Installation Script for Real-time Offline Interpretation System
# This script installs the system using uv for fast, reliable dependency management

set -e  # Exit on any error

echo "🚀 Installing Real-time Offline Interpretation System with uv"
echo "============================================================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Parse command line arguments
INSTALL_TYPE="user"
ENABLE_GPU=false
SKIP_SYSTEM_DEPS=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --system)
            INSTALL_TYPE="system"
            shift
            ;;
        --gpu)
            ENABLE_GPU=true
            shift
            ;;
        --skip-system-deps)
            SKIP_SYSTEM_DEPS=true
            shift
            ;;
        --help)
            echo "Usage: $0 [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  --system           Install system-wide (requires sudo)"
            echo "  --gpu              Enable GPU support (CUDA)"
            echo "  --skip-system-deps Skip system dependency installation"
            echo "  --help             Show this help message"
            exit 0
            ;;
        *)
            print_error "Unknown option: $1"
            echo "Use --help for usage information"
            exit 1
            ;;
    esac
done

# Check if running on supported OS
if ! grep -q "Ubuntu" /etc/os-release 2>/dev/null; then
    print_warning "This script is optimized for Ubuntu 24.04. Other distributions may require manual adjustments."
fi

# Install system dependencies if not skipped
if [ "$SKIP_SYSTEM_DEPS" = false ]; then
    print_status "Installing system dependencies..."
    
    # Update package list
    sudo apt update
    
    # Install audio system dependencies
    print_status "Installing audio system dependencies..."
    sudo apt install -y pulseaudio pulseaudio-utils alsa-utils portaudio19-dev
    
    # Install GUI dependencies
    print_status "Installing GUI dependencies..."
    sudo apt install -y python3-pyqt6 python3-pyqt6.qtmultimedia
    
    # Install build tools
    print_status "Installing build tools..."
    sudo apt install -y build-essential git curl
    
    # Install CUDA if GPU support is enabled
    if [ "$ENABLE_GPU" = true ]; then
        if command_exists nvidia-smi; then
            print_status "Installing CUDA toolkit for GPU support..."
            sudo apt install -y nvidia-cuda-toolkit
            print_success "CUDA support enabled"
        else
            print_warning "No NVIDIA GPU detected. GPU support disabled."
            ENABLE_GPU=false
        fi
    fi
else
    print_status "Skipping system dependency installation"
fi

# Install uv if not available
if ! command_exists uv; then
    print_status "Installing uv package manager..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.cargo/bin:$PATH"
    
    # Verify uv installation
    if ! command_exists uv; then
        print_error "Failed to install uv. Please install manually: https://docs.astral.sh/uv/getting-started/installation/"
        exit 1
    fi
    print_success "uv installed successfully!"
else
    print_success "uv is already installed"
fi

# Install Python 3.11 using uv
print_status "Installing Python 3.11 using uv..."
uv python install 3.11

# Create virtual environment
if [ "$INSTALL_TYPE" = "system" ]; then
    print_status "Creating system-wide virtual environment..."
    sudo uv venv /opt/interpretation --python 3.11
    VENV_PATH="/opt/interpretation"
    PYTHON_PATH="$VENV_PATH/bin/python"
    UV_PYTHON="$VENV_PATH/bin/python"
else
    print_status "Creating user virtual environment..."
    uv venv --python 3.11
    VENV_PATH=".venv"
    PYTHON_PATH="$VENV_PATH/bin/python"
    UV_PYTHON="python"
fi

# Install PyTorch with appropriate backend
if [ "$ENABLE_GPU" = true ]; then
    print_status "Installing PyTorch with CUDA support..."
    uv add torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
else
    print_status "Installing PyTorch (CPU-only)..."
    uv add torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
fi

# Install the package using uv
print_status "Installing interpretation system package..."
if [ -f "pyproject.toml" ]; then
    # Install from source
    uv sync
    print_success "Package installed from source"
else
    # Install from PyPI (if published)
    uv add realtime-offline-interpretation
    print_success "Package installed from PyPI"
fi

# Create necessary directories
print_status "Creating application directories..."
if [ "$INSTALL_TYPE" = "system" ]; then
    sudo mkdir -p /var/cache/interpretation_models/{asr,mt,config}
    sudo mkdir -p /var/log/interpretation
    sudo chown -R $USER:$USER /var/cache/interpretation_models
    sudo chown -R $USER:$USER /var/log/interpretation
    MODEL_CACHE_DIR="/var/cache/interpretation_models"
    LOG_DIR="/var/log/interpretation"
else
    mkdir -p ~/.cache/interpretation_models/{asr,mt,config}
    mkdir -p ~/.local/share/interpretation/logs
    MODEL_CACHE_DIR="$HOME/.cache/interpretation_models"
    LOG_DIR="$HOME/.local/share/interpretation/logs"
fi

# Create desktop entry for GUI application
if [ "$INSTALL_TYPE" = "system" ]; then
    print_status "Creating system desktop entry..."
    sudo tee /usr/share/applications/interpretation.desktop > /dev/null <<EOF
[Desktop Entry]
Name=Real-time Interpretation
Comment=Real-time offline Thai-English interpretation system
Exec=$PYTHON_PATH -m src.main
Icon=applications-multimedia
Terminal=false
Type=Application
Categories=AudioVideo;Audio;
Keywords=interpretation;translation;speech;ASR;MT;
EOF
else
    print_status "Creating user desktop entry..."
    mkdir -p ~/.local/share/applications
    tee ~/.local/share/applications/interpretation.desktop > /dev/null <<EOF
[Desktop Entry]
Name=Real-time Interpretation
Comment=Real-time offline Thai-English interpretation system
Exec=$PWD/$PYTHON_PATH -m src.main
Icon=applications-multimedia
Terminal=false
Type=Application
Categories=AudioVideo;Audio;
Keywords=interpretation;translation;speech;ASR;MT;
EOF
fi

# Create systemd service for system installation
if [ "$INSTALL_TYPE" = "system" ]; then
    print_status "Creating systemd service..."
    sudo tee /etc/systemd/system/interpretation.service > /dev/null <<EOF
[Unit]
Description=Real-time Offline Interpretation System
After=network.target sound.target graphical-session.target
Wants=graphical-session.target

[Service]
Type=simple
User=$USER
Group=$USER
WorkingDirectory=$(pwd)
Environment=HOME=$HOME
Environment=XDG_RUNTIME_DIR=/run/user/$(id -u $USER)
Environment=DISPLAY=:0
Environment=MODEL_CACHE_DIR=$MODEL_CACHE_DIR
Environment=LOG_DIR=$LOG_DIR
ExecStart=$PYTHON_PATH -m src.main
Restart=on-failure
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=graphical-session.target
EOF
    
    sudo systemctl daemon-reload
    print_success "Systemd service created"
fi

# Verify installation
print_status "Verifying installation..."
if [ "$INSTALL_TYPE" = "system" ]; then
    if sudo $PYTHON_PATH -c "import src.main; print('Installation verified successfully')"; then
        print_success "Installation verification passed"
    else
        print_error "Installation verification failed"
        exit 1
    fi
else
    if uv run python -c "import src.main; print('Installation verified successfully')"; then
        print_success "Installation verification passed"
    else
        print_error "Installation verification failed"
        exit 1
    fi
fi

print_success "Installation complete!"
echo ""
echo "🎉 Installation Summary:"
echo "   • Installation type: $INSTALL_TYPE"
echo "   • GPU support: $([ "$ENABLE_GPU" = true ] && echo "enabled" || echo "disabled")"
echo "   • Python version: $(uv python --version 2>/dev/null || echo "3.11")"
echo "   • Virtual environment: $VENV_PATH"
echo "   • Model cache: $MODEL_CACHE_DIR"
echo "   • Log directory: $LOG_DIR"
echo ""

if [ "$INSTALL_TYPE" = "system" ]; then
    echo "To start the service:"
    echo "   sudo systemctl enable interpretation"
    echo "   sudo systemctl start interpretation"
    echo ""
    echo "To check service status:"
    echo "   sudo systemctl status interpretation"
    echo ""
fi

echo "To run the application manually:"
if [ "$INSTALL_TYPE" = "system" ]; then
    echo "   $PYTHON_PATH -m src.main"
else
    echo "   uv run python -m src.main"
fi
echo ""
echo "To run tests:"
echo "   uv run pytest"
echo ""
print_success "Ready to use! 🚀"