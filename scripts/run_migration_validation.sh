#!/bin/bash

# Simple wrapper script for migration validation
# This script provides an easy way to run migration validation with common options

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_info() {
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

# Get script directory and project root
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
VALIDATOR_SCRIPT="$PROJECT_ROOT/validate_migration.py"

# Check if validation script exists
if [ ! -f "$VALIDATOR_SCRIPT" ]; then
    print_error "Validation script not found: $VALIDATOR_SCRIPT"
    exit 1
fi

# Function to show usage
show_usage() {
    echo "Migration Validation Runner"
    echo ""
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Options:"
    echo "  --quick, -q     Run quick validation (recommended for CI/CD)"
    echo "  --full, -f      Run full validation with dependency comparison"
    echo "  --help, -h      Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0 --quick      # Quick validation (faster)"
    echo "  $0 --full       # Full validation (comprehensive)"
    echo "  $0              # Default: quick validation"
}

# Default to quick validation
VALIDATION_TYPE="quick"

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --quick|-q)
            VALIDATION_TYPE="quick"
            shift
            ;;
        --full|-f)
            VALIDATION_TYPE="full"
            shift
            ;;
        --help|-h)
            show_usage
            exit 0
            ;;
        *)
            print_error "Unknown option: $1"
            show_usage
            exit 1
            ;;
    esac
done

# Run validation
print_info "Starting migration validation..."
print_info "Project root: $PROJECT_ROOT"
print_info "Validation type: $VALIDATION_TYPE"

echo ""

if [ "$VALIDATION_TYPE" = "quick" ]; then
    python3 "$VALIDATOR_SCRIPT" --project-root "$PROJECT_ROOT" --quick
else
    python3 "$VALIDATOR_SCRIPT" --project-root "$PROJECT_ROOT"
fi

VALIDATION_EXIT_CODE=$?

echo ""

if [ $VALIDATION_EXIT_CODE -eq 0 ]; then
    print_success "Migration validation completed successfully!"
    print_info "✅ All checks passed - migration is working correctly"
    print_info "📄 Check migration_validation_report.md for detailed results"
else
    print_error "Migration validation failed!"
    print_warning "❌ Some checks failed - review the issues below:"
    print_warning "📄 Check migration_validation_report.md for detailed error information"
    print_warning "🔄 Consider running rollback instructions if needed"
fi

exit $VALIDATION_EXIT_CODE