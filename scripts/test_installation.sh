#!/bin/bash

# Test Installation Script for Real-time Offline Interpretation System
# This script tests package installation and execution on clean Ubuntu 24.04 system

set -e  # Exit on any error

echo "🧪 Testing Real-time Offline Interpretation System Installation"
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

# Test results tracking
TESTS_PASSED=0
TESTS_FAILED=0
FAILED_TESTS=()

# Function to run test and track results
run_test() {
    local test_name="$1"
    local test_command="$2"
    
    print_status "Running test: $test_name"
    
    if eval "$test_command" >/dev/null 2>&1; then
        print_success "✓ $test_name"
        TESTS_PASSED=$((TESTS_PASSED + 1))
        return 0
    else
        print_error "✗ $test_name"
        FAILED_TESTS+=("$test_name")
        TESTS_FAILED=$((TESTS_FAILED + 1))
        return 1
    fi
}

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Parse command line arguments
TEST_TYPE="basic"
SKIP_SYSTEM_CHECK=false
VERBOSE=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --full)
            TEST_TYPE="full"
            shift
            ;;
        --skip-system-check)
            SKIP_SYSTEM_CHECK=true
            shift
            ;;
        --verbose)
            VERBOSE=true
            shift
            ;;
        --help)
            echo "Usage: $0 [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  --full              Run full test suite including model loading"
            echo "  --skip-system-check Skip system dependency checks"
            echo "  --verbose           Enable verbose output"
            echo "  --help              Show this help message"
            exit 0
            ;;
        *)
            print_error "Unknown option: $1"
            echo "Use --help for usage information"
            exit 1
            ;;
    esac
done

# Enable verbose output if requested
if [ "$VERBOSE" = true ]; then
    set -x
fi

print_status "Starting installation tests..."
echo "Test type: $TEST_TYPE"
echo "Skip system check: $SKIP_SYSTEM_CHECK"
echo "Verbose: $VERBOSE"
echo ""

# System compatibility tests
if [ "$SKIP_SYSTEM_CHECK" = false ]; then
    print_status "=== System Compatibility Tests ==="
    
    # Check OS version
    if grep -q "Ubuntu 24.04" /etc/os-release 2>/dev/null; then
        print_success "✓ Running on Ubuntu 24.04"
        TESTS_PASSED=$((TESTS_PASSED + 1))
    elif grep -q "Ubuntu" /etc/os-release 2>/dev/null; then
        print_warning "⚠ Running on Ubuntu (not 24.04)"
        TESTS_PASSED=$((TESTS_PASSED + 1))
    else
        print_error "✗ Not running on Ubuntu"
        TESTS_FAILED=$((TESTS_FAILED + 1))
        FAILED_TESTS+=("Ubuntu OS check")
    fi
    
    # Check Python version
    run_test "Python 3.11+ available" "python3 --version | grep -E 'Python 3\.(11|12|13)'"
    
    # Check system dependencies
    run_test "PulseAudio installed" "which pulseaudio"
    run_test "ALSA utilities installed" "which aplay"
    run_test "PortAudio development files" "pkg-config --exists portaudio-2.0"
    run_test "PyQt6 system packages" "python3 -c 'import PyQt6.QtWidgets'"
    run_test "Build tools available" "which gcc && which make"
    
    # Check optional GPU support
    if command_exists nvidia-smi; then
        run_test "NVIDIA driver working" "nvidia-smi"
        run_test "CUDA toolkit available" "which nvcc"
        print_success "GPU support available"
    else
        print_warning "No GPU support detected (CPU-only mode)"
    fi
    
    echo ""
fi

# uv installation tests
print_status "=== uv Package Manager Tests ==="

if command_exists uv; then
    print_success "✓ uv is installed"
    TESTS_PASSED=$((TESTS_PASSED + 1))
    
    # Test uv functionality
    run_test "uv version check" "uv --version"
    run_test "uv python installation" "uv python list | grep -q '3.11'"
    
else
    print_error "✗ uv is not installed"
    TESTS_FAILED=$((TESTS_FAILED + 1))
    FAILED_TESTS+=("uv installation")
    
    print_status "Installing uv for testing..."
    if curl -LsSf https://astral.sh/uv/install.sh | sh; then
        export PATH="$HOME/.cargo/bin:$PATH"
        if command_exists uv; then
            print_success "✓ uv installed successfully"
            TESTS_PASSED=$((TESTS_PASSED + 1))
        else
            print_error "✗ uv installation failed"
            TESTS_FAILED=$((TESTS_FAILED + 1))
            FAILED_TESTS+=("uv installation")
        fi
    fi
fi

echo ""

# Project structure tests
print_status "=== Project Structure Tests ==="

run_test "pyproject.toml exists" "test -f pyproject.toml"
run_test "src directory exists" "test -d src"
run_test "tests directory exists" "test -d tests"
run_test "README.md exists" "test -f README.md"
run_test "Installation script exists" "test -f scripts/install.sh && test -x scripts/install.sh"
run_test "Build script exists" "test -f scripts/build.sh && test -x scripts/build.sh"

echo ""

# Virtual environment tests
print_status "=== Virtual Environment Tests ==="

if [ -d ".venv" ]; then
    print_success "✓ Virtual environment exists"
    TESTS_PASSED=$((TESTS_PASSED + 1))
    
    run_test "Virtual environment Python" "test -x .venv/bin/python"
    run_test "Virtual environment activation" "source .venv/bin/activate && python --version"
    
else
    print_status "Creating test virtual environment..."
    if uv venv test-env --python 3.11; then
        print_success "✓ Virtual environment created"
        TESTS_PASSED=$((TESTS_PASSED + 1))
        
        # Clean up test environment
        rm -rf test-env
    else
        print_error "✗ Virtual environment creation failed"
        TESTS_FAILED=$((TESTS_FAILED + 1))
        FAILED_TESTS+=("Virtual environment creation")
    fi
fi

echo ""

# Dependency installation tests
print_status "=== Dependency Installation Tests ==="

# Create temporary test environment
TEST_ENV_DIR=$(mktemp -d)
cd "$TEST_ENV_DIR"

print_status "Creating temporary test environment in $TEST_ENV_DIR"

# Copy project files
cp -r "$OLDPWD"/{pyproject.toml,src,tests,uv.lock,README.md} . 2>/dev/null || true

if uv venv test-install --python 3.11; then
    print_success "✓ Test environment created"
    TESTS_PASSED=$((TESTS_PASSED + 1))
    
    # Test dependency sync
    if uv sync; then
        print_success "✓ Dependencies synced"
        TESTS_PASSED=$((TESTS_PASSED + 1))
        
        # Test basic imports
        run_test "Core imports" "uv run python -c 'import src'"
        run_test "PyTorch import" "uv run python -c 'import torch; print(torch.__version__)'"
        run_test "Transformers import" "uv run python -c 'import transformers'"
        run_test "PyQt6 import" "uv run python -c 'import PyQt6.QtWidgets'"
        run_test "Audio libraries" "uv run python -c 'import sounddevice, librosa'"
        
    else
        print_error "✗ Dependency sync failed"
        TESTS_FAILED=$((TESTS_FAILED + 1))
        FAILED_TESTS+=("Dependency sync")
    fi
    
else
    print_error "✗ Test environment creation failed"
    TESTS_FAILED=$((TESTS_FAILED + 1))
    FAILED_TESTS+=("Test environment creation")
fi

# Return to original directory and cleanup
cd "$OLDPWD"
rm -rf "$TEST_ENV_DIR"

echo ""

# Package building tests
print_status "=== Package Building Tests ==="

if [ -f "scripts/build.sh" ]; then
    # Test build script
    if ./scripts/build.sh --skip-tests; then
        print_success "✓ Package build successful"
        TESTS_PASSED=$((TESTS_PASSED + 1))
        
        # Check built packages
        if [ -d "dist" ] && [ "$(ls -1 dist/ | wc -l)" -gt 0 ]; then
            print_success "✓ Packages created in dist/"
            TESTS_PASSED=$((TESTS_PASSED + 1))
            
            # List built packages
            print_status "Built packages:"
            ls -la dist/
            
        else
            print_error "✗ No packages found in dist/"
            TESTS_FAILED=$((TESTS_FAILED + 1))
            FAILED_TESTS+=("Package creation")
        fi
        
    else
        print_error "✗ Package build failed"
        TESTS_FAILED=$((TESTS_FAILED + 1))
        FAILED_TESTS+=("Package build")
    fi
else
    print_warning "Build script not found, skipping build tests"
fi

echo ""

# Application tests (if full test requested)
if [ "$TEST_TYPE" = "full" ]; then
    print_status "=== Application Tests ==="
    
    # Test application startup (dry run)
    run_test "Application import" "uv run python -c 'from src import main'"
    run_test "Configuration loading" "uv run python -c 'from src.config.manager import ConfigurationManager; cm = ConfigurationManager()'"
    run_test "Audio system check" "uv run python -c 'import sounddevice; print(len(sounddevice.query_devices()))'"
    
    # Test model loading (if models are available)
    if [ -d "$HOME/.cache/interpretation_models" ]; then
        print_status "Testing model loading..."
        run_test "Model cache accessible" "test -d $HOME/.cache/interpretation_models"
    else
        print_warning "Model cache not found, skipping model tests"
    fi
    
    echo ""
fi

# Performance tests
print_status "=== Performance Tests ==="

run_test "Memory usage check" "uv run python -c 'import psutil; print(f\"Memory: {psutil.virtual_memory().percent}%\")'"

if command_exists nvidia-smi; then
    run_test "GPU memory check" "nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits"
fi

echo ""

# Generate test report
print_status "=== Test Report ==="

TOTAL_TESTS=$((TESTS_PASSED + TESTS_FAILED))
SUCCESS_RATE=$((TESTS_PASSED * 100 / TOTAL_TESTS))

echo ""
echo "📊 Test Results Summary:"
echo "   • Total tests: $TOTAL_TESTS"
echo "   • Passed: $TESTS_PASSED"
echo "   • Failed: $TESTS_FAILED"
echo "   • Success rate: $SUCCESS_RATE%"
echo ""

if [ $TESTS_FAILED -gt 0 ]; then
    print_error "Failed tests:"
    for test in "${FAILED_TESTS[@]}"; do
        echo "   ✗ $test"
    done
    echo ""
fi

# Save detailed report
REPORT_FILE="installation_test_report.txt"
cat > "$REPORT_FILE" <<EOF
Real-time Offline Interpretation System - Installation Test Report
================================================================

Test Date: $(date)
Test Type: $TEST_TYPE
System: $(uname -a)
OS: $(cat /etc/os-release | grep PRETTY_NAME | cut -d'"' -f2)

Test Results:
- Total tests: $TOTAL_TESTS
- Passed: $TESTS_PASSED
- Failed: $TESTS_FAILED
- Success rate: $SUCCESS_RATE%

Failed Tests:
$(printf '%s\n' "${FAILED_TESTS[@]}")

System Information:
- Python version: $(python3 --version 2>/dev/null || echo "Not available")
- uv version: $(uv --version 2>/dev/null || echo "Not available")
- GPU: $(nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "Not available")
- Memory: $(free -h | grep Mem | awk '{print $2}')
- Disk space: $(df -h . | tail -1 | awk '{print $4}' | head -1)

Dependencies Status:
$(uv tree 2>/dev/null || echo "Dependency tree not available")
EOF

print_success "Detailed report saved to $REPORT_FILE"

# Exit with appropriate code
if [ $TESTS_FAILED -eq 0 ]; then
    print_success "🎉 All tests passed! Installation is working correctly."
    exit 0
else
    print_error "❌ Some tests failed. Please check the issues above."
    exit 1
fi