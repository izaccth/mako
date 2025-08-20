#!/bin/bash

# Development Environment Setup Script for Real-time Offline Interpretation System
# This script sets up the development environment using uv for fast, reliable dependency management

set -e  # Exit on any error

echo "🚀 Setting up Real-time Offline Interpretation System Development Environment with uv"
echo "===================================================================================="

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

# Check if running on Ubuntu
if ! grep -q "Ubuntu" /etc/os-release 2>/dev/null; then
    print_warning "This script is optimized for Ubuntu 24.04. Other distributions may require manual adjustments."
fi

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check and install system dependencies
print_status "Checking system dependencies..."

# Update package list
print_status "Updating package list..."
sudo apt update

# Install audio system dependencies
print_status "Installing audio system dependencies..."
sudo apt install -y pulseaudio pulseaudio-utils alsa-utils portaudio19-dev

# Install GUI dependencies
print_status "Installing GUI dependencies..."
sudo apt install -y python3-pyqt6 python3-pyqt6.qtmultimedia

# Install development tools
print_status "Installing development tools..."
sudo apt install -y build-essential git curl

# Check for CUDA (optional)
if command_exists nvidia-smi; then
    print_success "NVIDIA GPU detected. CUDA support available."
    if ! command_exists nvcc; then
        print_warning "CUDA toolkit not found. Installing..."
        sudo apt install -y nvidia-cuda-toolkit
    fi
else
    print_warning "No NVIDIA GPU detected. System will run in CPU-only mode."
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

# Create virtual environment using uv
print_status "Creating virtual environment using uv..."
uv venv

# Sync all dependencies using uv (PyTorch and all other dependencies are defined in pyproject.toml)
print_status "Syncing all dependencies using uv..."
if command_exists nvidia-smi; then
    print_status "Installing dependencies with GPU support..."
    # Install PyTorch with CUDA support first
    uv add torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
    uv sync
else
    print_status "Installing dependencies (CPU-only mode)..."
    # Install PyTorch CPU version first
    uv add torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
    uv sync
fi

# Create necessary directories
print_status "Creating necessary directories..."
mkdir -p ~/.cache/interpretation_models/{asr,mt,config}
mkdir -p logs

# Run tests to verify installation
print_status "Running tests to verify installation..."
uv run pytest tests/ -v --tb=short

print_success "Development environment setup complete!"
echo ""
echo "🎉 Setup Summary:"
echo "   • Python 3.11 installed via uv"
echo "   • Virtual environment created with uv"
echo "   • All dependencies synced with uv"
echo "   • Tests passing"
echo ""
echo "To run the application:"
echo "   uv run python -m src.main"
echo ""
echo "To run tests:"
echo "   uv run pytest"
echo ""
echo "To add new dependencies:"
echo "   uv add <package-name>"
echo ""
echo "To add development dependencies:"
echo "   uv add --dev <package-name>"
echo ""
echo "To sync dependencies:"
echo "   uv sync"
echo ""
print_success "Happy coding with uv! 🚀"