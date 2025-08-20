#!/bin/bash

# Migration Validation Script Wrapper
# Provides easy access to the migration validation functionality

set -e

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

# Get script directory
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
    echo "Migration Validation Script"
    echo ""
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Options:"
    echo "  --quick, -q     Run quick validation (skip dependency comparison)"
    echo "  --full, -f      Run full validation (default)"
    echo "  --help, -h      Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0              # Run full validation"
    echo "  $0 --quick      # Run quick validation"
    echo "  $0 --full       # Run full validation (explicit)"
}

# Parse command line arguments
VALIDATION_TYPE="full"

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
print_status "Starting migration validation..."
print_status "Project root: $PROJECT_ROOT"
print_status "Validation type: $VALIDATION_TYPE"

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
    print_status "Check migration_validation_report.md for detailed results"
else
    print_error "Migration validation failed!"
    print_warning "Check migration_validation_report.md for detailed error information"
    print_warning "Consider running rollback instructions if needed"
fi

exit $VALIDATION_EXIT_CODE