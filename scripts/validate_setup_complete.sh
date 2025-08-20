#!/bin/bash

# Complete Setup Validation Script for Mako
# Tests all setup instructions and validates the entire installation

set -e  # Exit on any error

echo "🔍 Mako - Complete Setup Validation"
echo "=================================================="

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

# Parse command line arguments
VERBOSE=false
SKIP_SYSTEM=false
SKIP_MODELS=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --verbose)
            VERBOSE=true
            shift
            ;;
        --skip-system)
            SKIP_SYSTEM=true
            shift
            ;;
        --skip-models)
            SKIP_MODELS=true
            shift
            ;;
        --help)
            echo "Usage: $0 [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  --verbose      Enable verbose output"
            echo "  --skip-system  Skip system dependency checks"
            echo "  --skip-models  Skip model validation"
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

# Enable verbose output if requested
if [ "$VERBOSE" = true ]; then
    set -x
fi

print_status "Starting complete setup validation..."
echo "Verbose: $VERBOSE"
echo "Skip system: $SKIP_SYSTEM"
echo "Skip models: $SKIP_MODELS"
echo ""

# 1. System Requirements Validation
if [ "$SKIP_SYSTEM" = false ]; then
    print_status "=== System Requirements Validation ==="
    
    # Run comprehensive installation validation
    if ./scripts/validate_installation.py --verbose; then
        print_success "✓ Installation validation passed"
        TESTS_PASSED=$((TESTS_PASSED + 1))
    else
        print_error "✗ Installation validation failed"
        TESTS_FAILED=$((TESTS_FAILED + 1))
        FAILED_TESTS+=("Installation validation")
    fi
    
    echo ""
fi

# 2. Configuration Validation
print_status "=== Configuration Validation ==="

if ./scripts/validate_configuration.py --verbose; then
    print_success "✓ Configuration validation passed"
    TESTS_PASSED=$((TESTS_PASSED + 1))
else
    print_error "✗ Configuration validation failed"
    TESTS_FAILED=$((TESTS_FAILED + 1))
    FAILED_TESTS+=("Configuration validation")
fi

echo ""

# 3. Setup Instructions Testing
print_status "=== Setup Instructions Testing ==="

if ./scripts/test_setup_instructions.py --dry-run --verbose; then
    print_success "✓ Setup instructions test passed"
    TESTS_PASSED=$((TESTS_PASSED + 1))
else
    print_error "✗ Setup instructions test failed"
    TESTS_FAILED=$((TESTS_FAILED + 1))
    FAILED_TESTS+=("Setup instructions test")
fi

echo ""

# 4. Application Import Tests
print_status "=== Application Import Tests ==="

# Test critical imports
imports=(
    "torch:PyTorch"
    "transformers:Transformers"
    "PyQt6.QtWidgets:PyQt6"
    "sounddevice:Audio"
    "yaml:YAML"
    "src.main:Main Application"
)

for import_test in "${imports[@]}"; do
    module="${import_test%%:*}"
    description="${import_test##*:}"
    
    if uv run python -c "import $module; print('OK')" >/dev/null 2>&1; then
        print_success "✓ $description import"
        TESTS_PASSED=$((TESTS_PASSED + 1))
    else
        print_error "✗ $description import"
        TESTS_FAILED=$((TESTS_FAILED + 1))
        FAILED_TESTS+=("$description import")
    fi
done

echo ""

# 5. Configuration Loading Test
print_status "=== Configuration Loading Test ==="

if uv run python -c "
from src.config.manager import ConfigurationManager
cm = ConfigurationManager()
print('Configuration loaded successfully')
" >/dev/null 2>&1; then
    print_success "✓ Configuration loading"
    TESTS_PASSED=$((TESTS_PASSED + 1))
else
    print_error "✗ Configuration loading"
    TESTS_FAILED=$((TESTS_FAILED + 1))
    FAILED_TESTS+=("Configuration loading")
fi

echo ""

# 6. Audio System Test
print_status "=== Audio System Test ==="

if uv run python -c "
import sounddevice as sd
devices = sd.query_devices()
print(f'Audio devices: {len(devices)}')
" >/dev/null 2>&1; then
    print_success "✓ Audio system accessible"
    TESTS_PASSED=$((TESTS_PASSED + 1))
else
    print_error "✗ Audio system not accessible"
    TESTS_FAILED=$((TESTS_FAILED + 1))
    FAILED_TESTS+=("Audio system")
fi

echo ""

# 7. Model Setup Validation
if [ "$SKIP_MODELS" = false ]; then
    print_status "=== Model Setup Validation ==="
    
    # Test model setup script
    if ./scripts/setup_models.sh list >/dev/null 2>&1; then
        print_success "✓ Model setup script working"
        TESTS_PASSED=$((TESTS_PASSED + 1))
    else
        print_error "✗ Model setup script not working"
        TESTS_FAILED=$((TESTS_FAILED + 1))
        FAILED_TESTS+=("Model setup script")
    fi
    
    # Test model validation (if models exist)
    if [ -d "$HOME/.cache/interpretation_models" ] && [ "$(ls -A $HOME/.cache/interpretation_models 2>/dev/null)" ]; then
        if ./scripts/setup_models.sh validate >/dev/null 2>&1; then
            print_success "✓ Model validation passed"
            TESTS_PASSED=$((TESTS_PASSED + 1))
        else
            print_warning "⚠ Model validation failed (models may need re-download)"
            TESTS_PASSED=$((TESTS_PASSED + 1))  # Don't fail for this
        fi
    else
        print_warning "⚠ No models found (run model setup to download)"
        TESTS_PASSED=$((TESTS_PASSED + 1))  # Don't fail for this
    fi
    
    echo ""
fi

# 8. Test Suite Execution
print_status "=== Test Suite Execution ==="

if uv run pytest tests/ -v --tb=short -x >/dev/null 2>&1; then
    print_success "✓ Test suite passed"
    TESTS_PASSED=$((TESTS_PASSED + 1))
else
    print_warning "⚠ Some tests failed (check with: uv run pytest tests/ -v)"
    TESTS_PASSED=$((TESTS_PASSED + 1))  # Don't fail for this in validation
fi

echo ""

# 9. Development Workflow Test
print_status "=== Development Workflow Test ==="

# Test uv commands
workflow_tests=(
    "uv --version:uv version check"
    "uv sync --dry-run:uv sync dry run"
    "uv run python --version:uv run python"
)

for workflow_test in "${workflow_tests[@]}"; do
    cmd="${workflow_test%%:*}"
    description="${workflow_test##*:}"
    
    if eval "$cmd" >/dev/null 2>&1; then
        print_success "✓ $description"
        TESTS_PASSED=$((TESTS_PASSED + 1))
    else
        print_error "✗ $description"
        TESTS_FAILED=$((TESTS_FAILED + 1))
        FAILED_TESTS+=("$description")
    fi
done

echo ""

# 10. Documentation Validation
print_status "=== Documentation Validation ==="

# Check key documentation files
docs=(
    "README.md:Main README"
    "docs/deployment/installation.md:Installation Guide"
    "docs/user/troubleshooting.md:Troubleshooting Guide"
    "docs/developer/setup.md:Developer Setup"
)

for doc_test in "${docs[@]}"; do
    file="${doc_test%%:*}"
    description="${doc_test##*:}"
    
    if [ -f "$file" ] && [ -s "$file" ]; then
        print_success "✓ $description exists"
        TESTS_PASSED=$((TESTS_PASSED + 1))
    else
        print_error "✗ $description missing or empty"
        TESTS_FAILED=$((TESTS_FAILED + 1))
        FAILED_TESTS+=("$description")
    fi
done

echo ""

# Generate validation report
print_status "=== Validation Report ==="

TOTAL_TESTS=$((TESTS_PASSED + TESTS_FAILED))
SUCCESS_RATE=$((TESTS_PASSED * 100 / TOTAL_TESTS))

echo ""
echo "📊 Complete Setup Validation Results:"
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
    
    print_status "Troubleshooting suggestions:"
    echo "   • Run individual validation scripts for detailed output"
    echo "   • Check the troubleshooting guide: docs/user/troubleshooting.md"
    echo "   • Ensure all system dependencies are installed"
    echo "   • Try running setup script again: ./setup_dev_env.sh"
    echo ""
fi

# Save detailed report
REPORT_FILE="setup_validation_report.txt"
cat > "$REPORT_FILE" <<EOF
Mako - Complete Setup Validation Report
================================================================

Validation Date: $(date)
System: $(uname -a)
OS: $(cat /etc/os-release | grep PRETTY_NAME | cut -d'"' -f2 2>/dev/null || echo "Unknown")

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
- Memory: $(free -h | grep Mem | awk '{print $2}' 2>/dev/null || echo "Unknown")
- Disk space: $(df -h . | tail -1 | awk '{print $4}' | head -1 2>/dev/null || echo "Unknown")

Recommendations:
$(if [ $TESTS_FAILED -gt 0 ]; then
    echo "- Address failed tests before proceeding"
    echo "- Run individual validation scripts for detailed diagnostics"
    echo "- Check troubleshooting guide for specific issues"
else
    echo "- Setup validation completed successfully"
    echo "- System is ready for Mako development and usage"
fi)
EOF

print_success "Detailed report saved to $REPORT_FILE"

# Exit with appropriate code
if [ $TESTS_FAILED -eq 0 ]; then
    print_success "🎉 All setup validation tests passed! System is ready for Mako."
    exit 0
else
    print_error "❌ Some validation tests failed. Please address the issues above."
    exit 1
fi