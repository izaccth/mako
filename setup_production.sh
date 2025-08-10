#!/bin/bash

# Production Setup Script for Real-time Offline Interpretation System
# This script sets up the production environment using uv

set -e  # Exit on any error

echo "🚀 Setting up Real-time Offline Interpretation System for Production with uv"
echo "=========================================================================="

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

# Check if running on Ubuntu
if ! grep -q "Ubuntu" /etc/os-release 2>/dev/null; then
    print_warning "This script is optimized for Ubuntu 24.04. Other distributions may require manual adjustments."
fi

# Install system dependencies
print_status "Installing system dependencies..."
sudo apt update

# Install audio system dependencies
sudo apt install -y pulseaudio pulseaudio-utils alsa-utils portaudio19-dev

# Install GUI dependencies
sudo apt install -y python3-pyqt6 python3-pyqt6.qtmultimedia

# Install essential tools
sudo apt install -y build-essential git curl

# Check for CUDA support
if command_exists nvidia-smi; then
    print_success "NVIDIA GPU detected. Installing CUDA toolkit..."
    sudo apt install -y nvidia-cuda-toolkit
else
    print_warning "No NVIDIA GPU detected. System will run in CPU-only mode."
fi

# Install uv if not available
if ! command_exists uv; then
    print_status "Installing uv package manager..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.cargo/bin:$PATH"
    
    if ! command_exists uv; then
        print_error "Failed to install uv. Please install manually."
        exit 1
    fi
    print_success "uv installed successfully!"
fi

# Install Python 3.11
print_status "Installing Python 3.11..."
uv python install 3.11

# Create production virtual environment
print_status "Creating production virtual environment..."
uv venv --python 3.11

# Install dependencies
print_status "Installing production dependencies..."
if command_exists nvidia-smi; then
    uv add torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
else
    uv add torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
fi

uv sync --no-dev

# Create necessary directories
print_status "Creating application directories..."
mkdir -p ~/.cache/interpretation_models/{asr,mt,config}
mkdir -p /var/log/interpretation
sudo chown $USER:$USER /var/log/interpretation

# Download and cache models
print_status "Downloading and caching models..."
uv run python -c "
import os
print('Model download will be implemented in model management tasks')
print('Models will be cached in:', os.path.expanduser('~/.cache/interpretation_models'))
"

# Create systemd service file (optional)
print_status "Creating systemd service file..."
sudo tee /etc/systemd/system/interpretation.service > /dev/null <<EOF
[Unit]
Description=Real-time Offline Interpretation System
After=network.target sound.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$(pwd)
Environment=PATH=$HOME/.cargo/bin:/usr/local/bin:/usr/bin:/bin
ExecStart=$(pwd)/.venv/bin/python -m src.main
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

print_success "Production setup complete!"
echo ""
echo "🎉 Production Setup Summary:"
echo "   • System dependencies installed"
echo "   • Python 3.11 and uv configured"
echo "   • Production dependencies installed"
echo "   • Model cache directories created"
echo "   • Systemd service created"
echo ""
echo "To start the service:"
echo "   sudo systemctl enable interpretation"
echo "   sudo systemctl start interpretation"
echo ""
echo "To run manually:"
echo "   uv run python -m src.main"
echo ""
print_success "Production deployment ready! 🚀"