#!/bin/bash

# Production Installation Script for Mako
# This script installs Mako from wheel package for production deployment

set -e  # Exit on any error

echo "🚀 Installing Mako for Production"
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

# Default configuration
INSTALL_TYPE="user"
ENABLE_GPU=false
SKIP_SYSTEM_DEPS=false
WHEEL_PATH=""
INSTALL_MODELS=true
SERVICE_INSTALL=false

# Parse command line arguments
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
        --wheel)
            WHEEL_PATH="$2"
            shift 2
            ;;
        --no-models)
            INSTALL_MODELS=false
            shift
            ;;
        --service)
            SERVICE_INSTALL=true
            shift
            ;;
        --help)
            echo "Usage: $0 [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  --system           Install system-wide (requires sudo)"
            echo "  --gpu              Enable GPU support (CUDA)"
            echo "  --skip-system-deps Skip system dependency installation"
            echo "  --wheel PATH       Install from specific wheel file"
            echo "  --no-models        Skip model download and setup"
            echo "  --service          Install as systemd service"
            echo "  --help             Show this help message"
            echo ""
            echo "Examples:"
            echo "  $0 --gpu --wheel dist/mako-0.1.0-py3-none-any.whl"
            echo "  $0 --system --service --gpu"
            exit 0
            ;;
        *)
            print_error "Unknown option: $1"
            echo "Use --help for usage information"
            exit 1
            ;;
    esac
done

# Validate system requirements
print_status "Validating system requirements..."

# Check OS compatibility
if ! grep -q "Ubuntu" /etc/os-release 2>/dev/null; then
    print_warning "This script is optimized for Ubuntu. Other distributions may require manual adjustments."
fi

# Check Python version
if ! python3 -c "import sys; assert sys.version_info >= (3, 11)" 2>/dev/null; then
    print_error "Python 3.11+ is required"
    exit 1
fi

# Install system dependencies if not skipped
if [ "$SKIP_SYSTEM_DEPS" = false ]; then
    print_status "Installing system dependencies..."
    
    # Update package list
    sudo apt update
    
    # Install audio system dependencies
    print_status "Installing audio system dependencies..."
    sudo apt install -y \
        pulseaudio \
        pulseaudio-utils \
        alsa-utils \
        portaudio19-dev \
        libasound2-dev \
        libpulse-dev
    
    # Install GUI dependencies
    print_status "Installing GUI dependencies..."
    sudo apt install -y \
        python3-pyqt6 \
        python3-pyqt6.qtmultimedia \
        python3-pyqt6.qtcore \
        python3-pyqt6.qtgui \
        python3-pyqt6.qtwidgets
    
    # Install build tools and system libraries
    print_status "Installing build tools and system libraries..."
    sudo apt install -y \
        build-essential \
        git \
        curl \
        wget \
        pkg-config \
        libffi-dev \
        libssl-dev \
        libbz2-dev \
        libreadline-dev \
        libsqlite3-dev \
        libncurses5-dev \
        libncursesw5-dev \
        xz-utils \
        tk-dev \
        libxml2-dev \
        libxmlsec1-dev \
        libffi-dev \
        liblzma-dev
    
    # Install CUDA if GPU support is enabled
    if [ "$ENABLE_GPU" = true ]; then
        if command_exists nvidia-smi; then
            print_status "Installing CUDA toolkit for GPU support..."
            sudo apt install -y nvidia-cuda-toolkit
            
            # Verify CUDA installation
            if nvcc --version >/dev/null 2>&1; then
                print_success "CUDA support enabled"
            else
                print_warning "CUDA installation may be incomplete"
            fi
        else
            print_warning "No NVIDIA GPU detected. GPU support disabled."
            ENABLE_GPU=false
        fi
    fi
    
    print_success "System dependencies installed"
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
    print_success "uv is already installed ($(uv --version))"
fi

# Install Python 3.11 using uv
print_status "Ensuring Python 3.11 is available..."
uv python install 3.11

# Set up installation directories
if [ "$INSTALL_TYPE" = "system" ]; then
    INSTALL_DIR="/opt/mako"
    VENV_PATH="$INSTALL_DIR/venv"
    CONFIG_DIR="/etc/mako"
    DATA_DIR="/var/lib/mako"
    CACHE_DIR="/var/cache/mako"
    LOG_DIR="/var/log/mako"
    
    print_status "Creating system directories..."
    sudo mkdir -p "$INSTALL_DIR" "$CONFIG_DIR" "$DATA_DIR" "$CACHE_DIR" "$LOG_DIR"
    sudo chown -R $USER:$USER "$INSTALL_DIR" "$DATA_DIR" "$CACHE_DIR" "$LOG_DIR"
    
else
    INSTALL_DIR="$HOME/.local/share/mako"
    VENV_PATH="$INSTALL_DIR/venv"
    CONFIG_DIR="$HOME/.config/mako"
    DATA_DIR="$HOME/.local/share/mako/data"
    CACHE_DIR="$HOME/.cache/mako"
    LOG_DIR="$HOME/.local/share/mako/logs"
    
    print_status "Creating user directories..."
    mkdir -p "$INSTALL_DIR" "$CONFIG_DIR" "$DATA_DIR" "$CACHE_DIR" "$LOG_DIR"
fi

# Create virtual environment
print_status "Creating virtual environment at $VENV_PATH..."
uv venv "$VENV_PATH" --python 3.11

# Activate virtual environment for installation
export VIRTUAL_ENV="$VENV_PATH"
export PATH="$VENV_PATH/bin:$PATH"

# Install PyTorch with appropriate backend
if [ "$ENABLE_GPU" = true ]; then
    print_status "Installing PyTorch with CUDA support..."
    uv pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
else
    print_status "Installing PyTorch (CPU-only)..."
    uv pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
fi

# Install Mako package
if [ -n "$WHEEL_PATH" ] && [ -f "$WHEEL_PATH" ]; then
    print_status "Installing Mako from wheel: $WHEEL_PATH"
    uv pip install "$WHEEL_PATH"
elif [ -f "pyproject.toml" ]; then
    print_status "Installing Mako from source..."
    uv pip install .
else
    print_status "Installing Mako from PyPI..."
    uv pip install mako
fi

# Install additional GPU dependencies if enabled
if [ "$ENABLE_GPU" = true ]; then
    print_status "Installing GPU-specific dependencies..."
    uv pip install nvidia-ml-py ctranslate2
fi

# Verify installation
print_status "Verifying installation..."
if python -c "import src.main; print('Mako installation verified')" 2>/dev/null; then
    print_success "Installation verification passed"
else
    print_error "Installation verification failed"
    exit 1
fi

# Set up configuration
print_status "Setting up configuration..."

# Create default configuration
cat > "$CONFIG_DIR/config.yaml" <<EOF
# Mako Configuration File
# Generated during production installation

system:
  max_memory_usage_gb: 12
  max_gpu_temperature: 75
  processing_timeout_ms: 2000
  enable_logging: true
  log_level: "INFO"
  model_cache_size: 3

audio:
  sample_rate: 16000
  buffer_size: 4096
  channels: 1
  device_id: null
  noise_reduction: true
  auto_gain_control: true

asr:
  primary_model: "pythaiASR"
  fallback_models: ["thonburian_whisper", "faster_whisper"]
  device_preference: "$([ "$ENABLE_GPU" = true ] && echo "cuda" || echo "cpu")"
  confidence_threshold: 0.7
  max_processing_time_ms: 1500

mt:
  primary_model: "marianmt_opus"
  fallback_models: ["m2m_100", "nllb_200"]
  device_preference: "$([ "$ENABLE_GPU" = true ] && echo "cuda" || echo "cpu")"
  confidence_threshold: 0.8
  max_processing_time_ms: 500

ui:
  theme: "light"
  font_size: 12
  show_confidence: true
  show_processing_time: true
  auto_scroll_history: true
  max_history_items: 100

paths:
  model_cache: "$CACHE_DIR/models"
  log_dir: "$LOG_DIR"
  data_dir: "$DATA_DIR"
EOF

# Create model cache directories
print_status "Creating model cache structure..."
mkdir -p "$CACHE_DIR/models"/{asr,mt,config}

# Download and set up models if requested
if [ "$INSTALL_MODELS" = true ]; then
    print_status "Setting up models..."
    
    # Check if setup script is available
    if [ -f "scripts/setup_models_automated.py" ]; then
        python scripts/setup_models_automated.py --cache-dir "$CACHE_DIR/models" --gpu="$ENABLE_GPU"
    elif python -c "import mako.scripts.setup_models" 2>/dev/null; then
        python -m mako.scripts.setup_models --cache-dir "$CACHE_DIR/models" --gpu="$ENABLE_GPU"
    else
        print_warning "Model setup script not found. Models will be downloaded on first use."
    fi
fi

# Create launcher script
print_status "Creating launcher script..."
LAUNCHER_SCRIPT="$INSTALL_DIR/mako-launcher.sh"

cat > "$LAUNCHER_SCRIPT" <<EOF
#!/bin/bash
# Mako Launcher Script

export VIRTUAL_ENV="$VENV_PATH"
export PATH="$VENV_PATH/bin:\$PATH"
export MAKO_CONFIG_DIR="$CONFIG_DIR"
export MAKO_CACHE_DIR="$CACHE_DIR"
export MAKO_LOG_DIR="$LOG_DIR"
export MAKO_DATA_DIR="$DATA_DIR"

# Set GPU environment if enabled
$([ "$ENABLE_GPU" = true ] && echo 'export CUDA_VISIBLE_DEVICES=0')

# Launch Mako
cd "$INSTALL_DIR"
exec python -m src.main "\$@"
EOF

chmod +x "$LAUNCHER_SCRIPT"

# Create desktop entry
print_status "Creating desktop entry..."
if [ "$INSTALL_TYPE" = "system" ]; then
    DESKTOP_FILE="/usr/share/applications/mako.desktop"
    sudo tee "$DESKTOP_FILE" > /dev/null <<EOF
[Desktop Entry]
Name=Mako
Comment=Real-time offline Thai-English interpretation system
Exec=$LAUNCHER_SCRIPT
Icon=applications-multimedia
Terminal=false
Type=Application
Categories=AudioVideo;Audio;Office;
Keywords=interpretation;translation;speech;ASR;MT;Thai;English;
StartupNotify=true
EOF
else
    DESKTOP_FILE="$HOME/.local/share/applications/mako.desktop"
    mkdir -p "$(dirname "$DESKTOP_FILE")"
    tee "$DESKTOP_FILE" > /dev/null <<EOF
[Desktop Entry]
Name=Mako
Comment=Real-time offline Thai-English interpretation system
Exec=$LAUNCHER_SCRIPT
Icon=applications-multimedia
Terminal=false
Type=Application
Categories=AudioVideo;Audio;Office;
Keywords=interpretation;translation;speech;ASR;MT;Thai;English;
StartupNotify=true
EOF
fi

# Create command-line symlink
if [ "$INSTALL_TYPE" = "system" ]; then
    print_status "Creating system command-line interface..."
    sudo ln -sf "$LAUNCHER_SCRIPT" /usr/local/bin/mako
else
    print_status "Creating user command-line interface..."
    mkdir -p "$HOME/.local/bin"
    ln -sf "$LAUNCHER_SCRIPT" "$HOME/.local/bin/mako"
    
    # Add to PATH if not already there
    if ! echo "$PATH" | grep -q "$HOME/.local/bin"; then
        echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$HOME/.bashrc"
        print_status "Added $HOME/.local/bin to PATH in .bashrc"
    fi
fi

# Install systemd service if requested
if [ "$SERVICE_INSTALL" = true ]; then
    print_status "Installing systemd service..."
    
    SERVICE_FILE="/etc/systemd/system/mako.service"
    sudo tee "$SERVICE_FILE" > /dev/null <<EOF
[Unit]
Description=Mako - Real-time Offline Interpretation System
After=network.target sound.target graphical-session.target
Wants=graphical-session.target

[Service]
Type=simple
User=$USER
Group=$USER
WorkingDirectory=$INSTALL_DIR
Environment=HOME=$HOME
Environment=XDG_RUNTIME_DIR=/run/user/$(id -u $USER)
Environment=DISPLAY=:0
Environment=MAKO_CONFIG_DIR=$CONFIG_DIR
Environment=MAKO_CACHE_DIR=$CACHE_DIR
Environment=MAKO_LOG_DIR=$LOG_DIR
Environment=MAKO_DATA_DIR=$DATA_DIR
ExecStart=$LAUNCHER_SCRIPT --headless
Restart=on-failure
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=graphical-session.target
EOF
    
    sudo systemctl daemon-reload
    print_success "Systemd service installed"
    
    echo ""
    echo "To enable and start the service:"
    echo "  sudo systemctl enable mako"
    echo "  sudo systemctl start mako"
    echo ""
    echo "To check service status:"
    echo "  sudo systemctl status mako"
fi

# Create uninstall script
print_status "Creating uninstall script..."
UNINSTALL_SCRIPT="$INSTALL_DIR/uninstall.sh"

cat > "$UNINSTALL_SCRIPT" <<EOF
#!/bin/bash
# Mako Uninstall Script

echo "Uninstalling Mako..."

# Stop and disable service if exists
if systemctl is-active --quiet mako 2>/dev/null; then
    sudo systemctl stop mako
    sudo systemctl disable mako
    sudo rm -f /etc/systemd/system/mako.service
    sudo systemctl daemon-reload
fi

# Remove directories
$([ "$INSTALL_TYPE" = "system" ] && echo "sudo rm -rf $INSTALL_DIR $CONFIG_DIR $DATA_DIR $CACHE_DIR $LOG_DIR" || echo "rm -rf $INSTALL_DIR $CONFIG_DIR $DATA_DIR $CACHE_DIR $LOG_DIR")

# Remove desktop entry
$([ "$INSTALL_TYPE" = "system" ] && echo "sudo rm -f /usr/share/applications/mako.desktop" || echo "rm -f $HOME/.local/share/applications/mako.desktop")

# Remove command-line interface
$([ "$INSTALL_TYPE" = "system" ] && echo "sudo rm -f /usr/local/bin/mako" || echo "rm -f $HOME/.local/bin/mako")

echo "Mako uninstalled successfully"
EOF

chmod +x "$UNINSTALL_SCRIPT"

# Final verification
print_status "Performing final verification..."

# Test basic functionality
if "$LAUNCHER_SCRIPT" --version >/dev/null 2>&1; then
    print_success "Launcher script working"
elif python -c "import src.main" 2>/dev/null; then
    print_success "Python module import working"
else
    print_warning "Some functionality may not be working correctly"
fi

# Generate installation report
INSTALL_REPORT="$INSTALL_DIR/installation_report.txt"
cat > "$INSTALL_REPORT" <<EOF
Mako - Production Installation Report
=====================================================

Installation Date: $(date)
Installation Type: $INSTALL_TYPE
GPU Support: $ENABLE_GPU
Models Installed: $INSTALL_MODELS
Service Installed: $SERVICE_INSTALL

Installation Paths:
- Install Directory: $INSTALL_DIR
- Virtual Environment: $VENV_PATH
- Configuration: $CONFIG_DIR
- Data Directory: $DATA_DIR
- Cache Directory: $CACHE_DIR
- Log Directory: $LOG_DIR

Executables:
- Launcher Script: $LAUNCHER_SCRIPT
- Desktop Entry: $DESKTOP_FILE
- Command Line: $([ "$INSTALL_TYPE" = "system" ] && echo "/usr/local/bin/mako" || echo "$HOME/.local/bin/mako")
- Uninstall Script: $UNINSTALL_SCRIPT

System Information:
- OS: $(cat /etc/os-release | grep PRETTY_NAME | cut -d'"' -f2)
- Python: $(python --version)
- uv: $(uv --version)
- GPU: $(nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "Not available")

Package Information:
$(python -c "
try:
    import pkg_resources
    dist = pkg_resources.get_distribution('mako')
    print(f'Version: {dist.version}')
    print(f'Location: {dist.location}')
except:
    print('Package information not available')
")
EOF

print_success "Installation completed successfully!"
echo ""
echo "🎉 Installation Summary:"
echo "   • Installation type: $INSTALL_TYPE"
echo "   • GPU support: $([ "$ENABLE_GPU" = true ] && echo "enabled" || echo "disabled")"
echo "   • Models installed: $([ "$INSTALL_MODELS" = true ] && echo "yes" || echo "no")"
echo "   • Service installed: $([ "$SERVICE_INSTALL" = true ] && echo "yes" || echo "no")"
echo "   • Install directory: $INSTALL_DIR"
echo "   • Configuration: $CONFIG_DIR/config.yaml"
echo ""
echo "To run Mako:"
if [ "$INSTALL_TYPE" = "system" ]; then
    echo "   mako                    # Command line"
else
    echo "   $HOME/.local/bin/mako   # Command line"
fi
echo "   $LAUNCHER_SCRIPT        # Direct launcher"
echo "   Desktop application     # From applications menu"
echo ""
echo "Configuration file: $CONFIG_DIR/config.yaml"
echo "Installation report: $INSTALL_REPORT"
echo "Uninstall script: $UNINSTALL_SCRIPT"
echo ""
print_success "Ready to use! 🚀"