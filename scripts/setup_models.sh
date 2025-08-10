#!/bin/bash

# Model Setup Script Wrapper
# This script provides a convenient interface to the Python model setup script

set -e  # Exit on any error

echo "🤖 Real-time Interpretation System - Model Setup"
echo "================================================"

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

# Check if uv is available
if ! command_exists uv; then
    print_error "uv is not installed. Please install uv first:"
    echo "curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi

# Check if we're in the project directory
if [ ! -f "pyproject.toml" ]; then
    print_error "pyproject.toml not found. Are you in the project root directory?"
    exit 1
fi

# Parse command line arguments
COMMAND=""
MODELS=()
CACHE_DIR=""
VERBOSE=false

while [[ $# -gt 0 ]]; do
    case $1 in
        wizard|setup)
            COMMAND="wizard"
            shift
            ;;
        list)
            COMMAND="list"
            shift
            ;;
        download)
            COMMAND="download"
            shift
            ;;
        validate)
            COMMAND="validate"
            shift
            ;;
        clean)
            COMMAND="clean"
            shift
            ;;
        --models)
            shift
            while [[ $# -gt 0 && ! "$1" =~ ^-- ]]; do
                MODELS+=("$1")
                shift
            done
            ;;
        --all)
            MODELS=("--all")
            shift
            ;;
        --cache-dir)
            CACHE_DIR="$2"
            shift 2
            ;;
        --verbose)
            VERBOSE=true
            shift
            ;;
        --help)
            echo "Usage: $0 COMMAND [OPTIONS]"
            echo ""
            echo "Commands:"
            echo "  wizard     Run interactive setup wizard"
            echo "  setup      Alias for wizard"
            echo "  list       List available models"
            echo "  download   Download specific models"
            echo "  validate   Validate existing models"
            echo "  clean      Clean model cache"
            echo ""
            echo "Options:"
            echo "  --models MODEL1 MODEL2  Specific models to download"
            echo "  --all                   Download all default models"
            echo "  --cache-dir DIR         Custom cache directory"
            echo "  --verbose               Enable verbose output"
            echo "  --help                  Show this help message"
            echo ""
            echo "Examples:"
            echo "  $0 wizard                           # Interactive setup"
            echo "  $0 list                             # List available models"
            echo "  $0 download --all                   # Download all models"
            echo "  $0 download --models pythaiASR      # Download specific model"
            echo "  $0 validate                         # Validate existing models"
            echo "  $0 clean                            # Clean cache"
            exit 0
            ;;
        *)
            print_error "Unknown option: $1"
            echo "Use --help for usage information"
            exit 1
            ;;
    esac
done

# Default to wizard if no command specified
if [ -z "$COMMAND" ]; then
    COMMAND="wizard"
fi

# Build Python command arguments
PYTHON_ARGS=()

case $COMMAND in
    wizard)
        PYTHON_ARGS+=("--wizard")
        ;;
    list)
        PYTHON_ARGS+=("--list")
        ;;
    download)
        if [ ${#MODELS[@]} -eq 0 ]; then
            print_error "No models specified for download. Use --models or --all"
            exit 1
        fi
        if [[ "${MODELS[0]}" == "--all" ]]; then
            PYTHON_ARGS+=("--all")
        else
            PYTHON_ARGS+=("--models" "${MODELS[@]}")
        fi
        ;;
    validate)
        PYTHON_ARGS+=("--validate")
        ;;
    clean)
        PYTHON_ARGS+=("--clean")
        ;;
esac

if [ -n "$CACHE_DIR" ]; then
    PYTHON_ARGS+=("--cache-dir" "$CACHE_DIR")
fi

if [ "$VERBOSE" = true ]; then
    PYTHON_ARGS+=("--verbose")
fi

# Check system requirements
print_status "Checking system requirements..."

# Check Python dependencies
if ! uv run python -c "import requests, tqdm" >/dev/null 2>&1; then
    print_warning "Missing required Python packages. Installing..."
    uv add requests tqdm
fi

# Check for optional dependencies
if ! uv run python -c "import huggingface_hub" >/dev/null 2>&1; then
    print_warning "huggingface_hub not found. Installing..."
    uv add huggingface_hub
fi

# Create cache directory if specified
if [ -n "$CACHE_DIR" ]; then
    mkdir -p "$CACHE_DIR"
    print_status "Using cache directory: $CACHE_DIR"
else
    print_status "Using default cache directory: ~/.cache/interpretation_models"
fi

# Run the Python script
print_status "Running model setup script..."
echo ""

if uv run python scripts/setup_models.py "${PYTHON_ARGS[@]}"; then
    print_success "Model setup completed successfully!"
    
    # Show next steps based on command
    case $COMMAND in
        wizard|download)
            echo ""
            echo "🎯 Next Steps:"
            echo "   1. Test the installation:"
            echo "      ./scripts/test_installation.sh"
            echo ""
            echo "   2. Run the application:"
            echo "      uv run python -m src.main"
            echo ""
            echo "   3. Validate models anytime:"
            echo "      $0 validate"
            ;;
        validate)
            echo ""
            echo "💡 If any models failed validation, try:"
            echo "   $0 clean && $0 wizard"
            ;;
    esac
    
else
    print_error "Model setup failed!"
    echo ""
    echo "🔧 Troubleshooting:"
    echo "   • Check internet connectivity"
    echo "   • Ensure sufficient disk space"
    echo "   • Try running with --verbose for more details"
    echo "   • Clean cache and retry: $0 clean && $0 wizard"
    exit 1
fi