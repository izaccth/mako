#!/bin/bash

# Build Script for Real-time Offline Interpretation System
# This script builds wheel and sdist packages using uv

set -e  # Exit on any error

echo "🔨 Building Real-time Offline Interpretation System with uv"
echo "=========================================================="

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
CLEAN_BUILD=false
SKIP_TESTS=false
BUILD_TYPE="all"  # all, wheel, sdist

while [[ $# -gt 0 ]]; do
    case $1 in
        --clean)
            CLEAN_BUILD=true
            shift
            ;;
        --skip-tests)
            SKIP_TESTS=true
            shift
            ;;
        --wheel-only)
            BUILD_TYPE="wheel"
            shift
            ;;
        --sdist-only)
            BUILD_TYPE="sdist"
            shift
            ;;
        --help)
            echo "Usage: $0 [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  --clean        Clean build directory before building"
            echo "  --skip-tests   Skip running tests before building"
            echo "  --wheel-only   Build only wheel package"
            echo "  --sdist-only   Build only source distribution"
            echo "  --help         Show this help message"
            exit 0
            ;;
        *)
            print_error "Unknown option: $1"
            echo "Use --help for usage information"
            exit 1
            ;;
    esac
done

# Check if uv is available
if ! command_exists uv; then
    print_error "uv is not installed. Please install uv first:"
    echo "curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi

# Check if pyproject.toml exists
if [ ! -f "pyproject.toml" ]; then
    print_error "pyproject.toml not found. Are you in the project root directory?"
    exit 1
fi

# Clean build directory if requested
if [ "$CLEAN_BUILD" = true ]; then
    print_status "Cleaning build directory..."
    rm -rf build/ dist/ *.egg-info/
    find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
    find . -type f -name "*.pyc" -delete 2>/dev/null || true
    print_success "Build directory cleaned"
fi

# Ensure virtual environment exists and sync dependencies
print_status "Setting up build environment..."
if [ ! -d ".venv" ]; then
    print_status "Creating virtual environment..."
    uv venv --python 3.11
fi

print_status "Syncing dependencies..."
uv sync

# Run tests if not skipped
if [ "$SKIP_TESTS" = false ]; then
    print_status "Running tests before building..."
    if uv run pytest tests/ -v --tb=short; then
        print_success "All tests passed"
    else
        print_error "Tests failed. Build aborted."
        print_warning "Use --skip-tests to build anyway"
        exit 1
    fi
else
    print_warning "Skipping tests"
fi

# Validate package metadata
print_status "Validating package metadata..."
uv run python -c "
import tomllib
with open('pyproject.toml', 'rb') as f:
    config = tomllib.load(f)
    
project = config.get('project', {})
required_fields = ['name', 'version', 'description', 'authors']
missing_fields = [field for field in required_fields if not project.get(field)]

if missing_fields:
    print(f'Missing required fields in pyproject.toml: {missing_fields}')
    exit(1)
    
print('Package metadata validation passed')
"

# Build packages using uv
print_status "Building packages..."

case $BUILD_TYPE in
    "wheel")
        print_status "Building wheel package..."
        uv build --wheel
        ;;
    "sdist")
        print_status "Building source distribution..."
        uv build --sdist
        ;;
    "all")
        print_status "Building wheel and source distribution..."
        uv build
        ;;
esac

# Verify built packages
print_status "Verifying built packages..."
if [ -d "dist" ]; then
    WHEEL_COUNT=$(find dist -name "*.whl" | wc -l)
    SDIST_COUNT=$(find dist -name "*.tar.gz" | wc -l)
    
    print_success "Build completed successfully!"
    echo ""
    echo "📦 Built packages:"
    ls -la dist/
    echo ""
    echo "Package counts:"
    echo "  • Wheel packages: $WHEEL_COUNT"
    echo "  • Source distributions: $SDIST_COUNT"
    
    # Test wheel installation in clean environment
    if [ $WHEEL_COUNT -gt 0 ]; then
        print_status "Testing wheel installation..."
        WHEEL_FILE=$(find dist -name "*.whl" | head -1)
        
        # Create temporary test environment
        TEST_ENV_DIR=$(mktemp -d)
        cd "$TEST_ENV_DIR"
        
        # Install uv in test environment if needed
        if ! command_exists uv; then
            curl -LsSf https://astral.sh/uv/install.sh | sh
            export PATH="$HOME/.cargo/bin:$PATH"
        fi
        
        uv venv test-env --python 3.11
        source test-env/bin/activate
        
        # Install the wheel
        if uv pip install "$OLDPWD/$WHEEL_FILE"; then
            print_success "Wheel installation test passed"
        else
            print_warning "Wheel installation test failed"
        fi
        
        # Cleanup
        deactivate
        cd "$OLDPWD"
        rm -rf "$TEST_ENV_DIR"
    fi
    
else
    print_error "No packages were built"
    exit 1
fi

# Generate build report
print_status "Generating build report..."
BUILD_REPORT="build_report.txt"
cat > "$BUILD_REPORT" <<EOF
Real-time Offline Interpretation System - Build Report
=====================================================

Build Date: $(date)
Build Type: $BUILD_TYPE
Clean Build: $CLEAN_BUILD
Tests Skipped: $SKIP_TESTS

Package Information:
$(uv run python -c "
import tomllib
with open('pyproject.toml', 'rb') as f:
    config = tomllib.load(f)
    project = config['project']
    print(f'Name: {project[\"name\"]}')
    print(f'Version: {project[\"version\"]}')
    print(f'Description: {project[\"description\"]}')
")

Built Packages:
$(ls -la dist/ 2>/dev/null || echo "No packages found")

Dependencies:
$(uv tree 2>/dev/null || echo "Dependency tree not available")

Build Environment:
- Python Version: $(uv run python --version)
- uv Version: $(uv --version)
- Platform: $(uname -a)

EOF

print_success "Build report saved to $BUILD_REPORT"

echo ""
echo "🎉 Build Summary:"
echo "   • Build type: $BUILD_TYPE"
echo "   • Clean build: $CLEAN_BUILD"
echo "   • Tests run: $([ "$SKIP_TESTS" = false ] && echo "yes" || echo "no")"
echo "   • Packages built: $(ls dist/ 2>/dev/null | wc -l)"
echo "   • Build report: $BUILD_REPORT"
echo ""
echo "To install the built package:"
echo "   uv pip install dist/*.whl"
echo ""
echo "To upload to PyPI (if configured):"
echo "   uv publish"
echo ""
print_success "Build completed! 🚀"