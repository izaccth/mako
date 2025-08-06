#!/bin/bash

# Real-time Offline Interpretation System - Development Environment Setup Script
# This script sets up the development environment for the interpretation system

set -e  # Exit on any error

echo "🚀 Setting up Real-time Offline Interpretation System development environment..."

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

# Check if Python 3.9+ is available
print_status "Checking Python version..."
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
    PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
    PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)
    
    if [ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -ge 9 ]; then
        print_success "Python $PYTHON_VERSION found"
    else
        print_error "Python 3.9+ required, found $PYTHON_VERSION"
        exit 1
    fi
else
    print_error "Python 3 not found. Please install Python 3.9+"
    exit 1
fi

# Check if virtual environment module is available
print_status "Checking virtual environment support..."
if python3 -c "import venv" 2>/dev/null; then
    print_success "Virtual environment support available"
else
    print_error "Virtual environment module not found. Install with: sudo apt install python3-venv"
    exit 1
fi

# Create virtual environment if it doesn't exist
if [ ! -d "int_env" ]; then
    print_status "Creating virtual environment..."
    python3 -m venv int_env
    print_success "Virtual environment created"
else
    print_warning "Virtual environment already exists"
fi

# Activate virtual environment
print_status "Activating virtual environment..."
source int_env/bin/activate

# Upgrade pip
print_status "Upgrading pip..."
pip install --upgrade pip

# Install Python dependencies
print_status "Installing Python dependencies..."
if [ -f "requirements.txt" ]; then
    pip install -r requirements.txt
    print_success "Python dependencies installed"
else
    print_warning "requirements.txt not found, skipping Python dependencies"
fi

# Check for system dependencies (Ubuntu/Debian)
if command -v apt &> /dev/null; then
    print_status "Checking system dependencies..."
    
    # Check if running as root or with sudo
    if [ "$EUID" -eq 0 ]; then
        APT_CMD="apt"
    else
        APT_CMD="sudo apt"
    fi
    
    print_status "Installing system dependencies (requires sudo)..."
    echo "The following system packages will be installed:"
    echo "  - pulseaudio pulseaudio-utils alsa-utils"
    echo "  - portaudio19-dev python3-pyaudio"
    echo "  - python3-pyqt6 python3-pyqt6.qtmultimedia"
    
    read -p "Continue with system package installation? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        $APT_CMD update
        $APT_CMD install -y pulseaudio pulseaudio-utils alsa-utils
        $APT_CMD install -y portaudio19-dev python3-pyaudio
        $APT_CMD install -y python3-pyqt6 python3-pyqt6.qtmultimedia
        print_success "System dependencies installed"
    else
        print_warning "Skipped system dependencies installation"
        print_warning "You may need to install them manually for full functionality"
    fi
else
    print_warning "apt package manager not found. Please install system dependencies manually."
fi

# Verify installation
print_status "Verifying installation..."

# Test configuration system
if python -m src.main --config-check > /dev/null 2>&1; then
    print_success "Configuration system working"
else
    print_error "Configuration system test failed"
fi

# Run test suite
print_status "Running test suite..."
if python -m pytest tests/ -v --tb=short; then
    print_success "All tests passed"
else
    print_error "Some tests failed"
fi

# Print setup completion message
echo
print_success "🎉 Development environment setup complete!"
echo
echo "To activate the environment in the future, run:"
echo "  source int_env/bin/activate"
echo
echo "To verify the setup, run:"
echo "  python -m src.main --config-check"
echo "  python -m pytest tests/ -v"
echo
echo "To deactivate the environment when done:"
echo "  deactivate"
echo
print_status "Happy coding! 🚀"