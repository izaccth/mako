#!/bin/bash
# Quick setup script for dev2
# Usage: ./scripts/setup_dev2.sh [storage-type]

set -e

STORAGE_TYPE=${1:-"s3"}  # s3, gcs, http, local
DEVELOPER_NAME="dev2"

echo "🚀 Setting up development environment for $DEVELOPER_NAME"
echo "Storage type: $STORAGE_TYPE"
echo "================================================"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

print_status() { echo -e "${BLUE}[INFO]${NC} $1"; }
print_success() { echo -e "${GREEN}[SUCCESS]${NC} $1"; }
print_warning() { echo -e "${YELLOW}[WARNING]${NC} $1"; }
print_error() { echo -e "${RED}[ERROR]${NC} $1"; }

# Check if we're in the project directory
if [ ! -f "pyproject.toml" ]; then
    print_error "pyproject.toml not found. Are you in the project root directory?"
    exit 1
fi

# 1. Install system dependencies
print_status "Installing system dependencies..."
./scripts/install.sh

# 2. Set up development environment
print_status "Setting up development environment..."
./setup_dev_env.sh

# 3. Configure storage backend
print_status "Configuring storage backend: $STORAGE_TYPE"

case $STORAGE_TYPE in
    "s3")
        print_status "Setting up AWS S3 storage..."
        
        # Check if AWS CLI is installed
        if ! command -v aws &> /dev/null; then
            print_warning "AWS CLI not found. Installing..."
            curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
            unzip awscliv2.zip
            sudo ./aws/install
            rm -rf aws awscliv2.zip
        fi
        
        # Configure AWS credentials if not already done
        if [ ! -f ~/.aws/credentials ]; then
            print_warning "AWS credentials not configured. Please run 'aws configure' after this script."
        fi
        
        # Test S3 access
        if aws sts get-caller-identity &>/dev/null; then
            print_success "AWS credentials configured successfully"
        else
            print_warning "AWS credentials need to be configured. Run: aws configure"
        fi
        ;;
        
    "gcs")
        print_status "Setting up Google Cloud Storage..."
        
        # Check if gcloud is installed
        if ! command -v gcloud &> /dev/null; then
            print_warning "Google Cloud SDK not found. Please install it manually:"
            echo "curl https://sdk.cloud.google.com | bash"
        fi
        ;;
        
    "http")
        print_status "Using HTTP storage backend..."
        print_warning "Make sure your CDN/HTTP server is accessible"
        ;;
        
    "local")
        print_status "Using local storage backend..."
        
        # Create shared directory if it doesn't exist
        SHARED_DIR="/mnt/shared-models"
        if [ ! -d "$SHARED_DIR" ]; then
            print_warning "Shared directory $SHARED_DIR not found."
            print_status "Creating local model directory..."
            mkdir -p ~/shared-models
            ln -sf ~/shared-models "$SHARED_DIR" 2>/dev/null || true
        fi
        ;;
        
    *)
        print_error "Unknown storage type: $STORAGE_TYPE"
        echo "Supported types: s3, gcs, http, local"
        exit 1
        ;;
esac

# 4. Create developer-specific configuration
print_status "Creating developer configuration..."
mkdir -p ~/.config/interpretation

cat > ~/.config/interpretation/config.yaml << EOF
# Configuration for $DEVELOPER_NAME
developer:
  name: "$DEVELOPER_NAME"
  storage_backend: "$STORAGE_TYPE"
  model_preference: "balanced"  # lightweight, balanced, quality
  cache_size_gb: 20

system:
  max_memory_usage_gb: 12
  enable_logging: true
  log_level: "INFO"
  model_cache_size: 3

audio:
  sample_rate: 16000
  buffer_size: 4096
  device_id: null
  noise_reduction: true

asr:
  primary_model: "faster_whisper_base"
  fallback_models: ["pythaiASR"]
  device_preference: "auto"
  confidence_threshold: 0.7

mt:
  primary_model: "marianmt_th_en"
  fallback_models: ["m2m100_418M"]
  device_preference: "auto"
  confidence_threshold: 0.8

ui:
  theme: "light"
  font_size: 12
  show_confidence: true
EOF

print_success "Configuration created at ~/.config/interpretation/config.yaml"

# 5. Download essential models
print_status "Downloading essential models for development..."

# Create a minimal model manifest for dev2
cat > /tmp/dev2_models.json << EOF
{
  "developer": "$DEVELOPER_NAME",
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "storage_backend": "$STORAGE_TYPE",
  "models": [
    {
      "name": "faster_whisper_base",
      "type": "asr",
      "priority": "high",
      "description": "Fast and lightweight ASR model"
    },
    {
      "name": "marianmt_th_en",
      "type": "mt", 
      "priority": "high",
      "description": "Thai to English translation"
    },
    {
      "name": "marianmt_en_th",
      "type": "mt",
      "priority": "high", 
      "description": "English to Thai translation"
    }
  ]
}
EOF

# Download models based on storage type
case $STORAGE_TYPE in
    "s3"|"gcs"|"http")
        # Use enhanced downloader if available
        if [ -f "scripts/setup_models_enhanced.py" ]; then
            print_status "Using enhanced model downloader..."
            uv run python scripts/setup_models_enhanced.py --sync-manifest /tmp/dev2_models.json
        else
            print_status "Using standard model downloader..."
            ./scripts/setup_models.sh download --models faster_whisper_base marianmt_th_en marianmt_en_th
        fi
        ;;
    "local")
        print_status "Using local model setup..."
        ./scripts/setup_models.sh download --models faster_whisper_base marianmt_th_en marianmt_en_th
        ;;
esac

# 6. Validate installation
print_status "Validating installation..."
if ./scripts/test_installation.sh; then
    print_success "Installation validation passed"
else
    print_warning "Installation validation had issues. Check the output above."
fi

# 7. Validate models
print_status "Validating downloaded models..."
if ./scripts/setup_models.sh validate; then
    print_success "Model validation passed"
else
    print_warning "Some models failed validation. They may still be downloading."
fi

# 8. Create useful aliases and shortcuts
print_status "Creating useful shortcuts..."

# Add aliases to bashrc if not already present
if ! grep -q "# Mako Interpretation Aliases" ~/.bashrc; then
    cat >> ~/.bashrc << 'EOF'

# Mako Interpretation Aliases
alias mako-run='uv run python -m src.main'
alias mako-test='./scripts/test_installation.sh'
alias mako-models='./scripts/setup_models.sh'
alias mako-sync='./scripts/sync_models.sh dev2'
alias mako-validate='./scripts/setup_models.sh validate'
alias mako-clean='./scripts/cleanup_models.sh'
alias mako-monitor='./scripts/monitor_storage.sh'
EOF
    print_success "Added helpful aliases to ~/.bashrc"
fi

# Create desktop shortcut if in GUI environment
if [ -n "$DISPLAY" ] && [ -d ~/Desktop ]; then
    cat > ~/Desktop/Mako-Interpretation.desktop << EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Mako Interpretation System
Comment=Real-time Offline Interpretation
Exec=bash -c 'cd $(pwd) && uv run python -m src.main'
Icon=applications-multimedia
Terminal=true
Categories=AudioVideo;Audio;
EOF
    chmod +x ~/Desktop/Mako-Interpretation.desktop
    print_success "Created desktop shortcut"
fi

# 9. Final summary and next steps
echo ""
echo "🎉 Setup complete for $DEVELOPER_NAME!"
echo "================================================"
echo ""
echo "📋 Summary:"
echo "   • Storage backend: $STORAGE_TYPE"
echo "   • Models downloaded: faster_whisper_base, marianmt_th_en, marianmt_en_th"
echo "   • Configuration: ~/.config/interpretation/config.yaml"
echo "   • Cache directory: ~/.cache/interpretation_models/"
echo ""
echo "🚀 Next Steps:"
echo "   1. Test the application:"
echo "      uv run python -m src.main"
echo ""
echo "   2. Download additional models if needed:"
echo "      ./scripts/setup_models.sh wizard"
echo ""
echo "   3. Useful commands (also available as aliases):"
echo "      mako-run          # Run the application"
echo "      mako-test         # Test installation"
echo "      mako-models       # Manage models"
echo "      mako-validate     # Validate models"
echo ""
echo "   4. For team collaboration:"
echo "      ./scripts/sync_models.sh dev2    # Sync with team models"
echo ""

# Check for potential issues
echo "🔍 System Check:"
if command -v nvidia-smi &> /dev/null; then
    echo "   ✅ NVIDIA GPU detected"
    nvidia-smi --query-gpu=name,memory.total --format=csv,noheader,nounits | head -1
else
    echo "   ℹ️  No NVIDIA GPU detected (CPU-only mode)"
fi

echo "   💾 Available disk space:"
df -h ~/.cache/ | tail -1 | awk '{print "      " $4 " available on " $6}'

echo "   🧠 Available RAM:"
free -h | grep "^Mem:" | awk '{print "      " $7 " available of " $2 " total"}'

echo ""
echo "📚 Documentation:"
echo "   • Setup Guide: SETUP_GUIDE.md"
echo "   • Model Distribution: docs/MODEL_DISTRIBUTION_GUIDE.md"
echo "   • Troubleshooting: TROUBLESHOOTING_GUIDE.md"
echo ""

# Reload bashrc to make aliases available
print_status "Reloading shell configuration..."
echo "Run 'source ~/.bashrc' or start a new terminal to use the new aliases."

print_success "Setup completed successfully! 🎉"