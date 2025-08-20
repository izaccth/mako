#!/bin/bash
"""
Simple script to run individual documentation validation tools
"""

set -e

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SCRIPTS_DIR="$PROJECT_ROOT/scripts"

echo "Mako Documentation Validation Tools"
echo "=================================="
echo

# Function to run a validation tool
run_validation() {
    local tool_name="$1"
    local script_path="$2"
    local description="$3"
    
    echo "Running $tool_name..."
    echo "Description: $description"
    echo "----------------------------------------"
    
    if [ -f "$script_path" ]; then
        python3 "$script_path" --project-root "$PROJECT_ROOT" "$@"
        echo
    else
        echo "Error: $script_path not found"
        echo
        return 1
    fi
}

# Parse command line arguments
case "${1:-all}" in
    "framework"|"doc")
        run_validation "Documentation Framework" "$SCRIPTS_DIR/doc_validation_framework.py" \
            "Validates setup scripts, configuration files, and basic documentation structure"
        ;;
    
    "links")
        run_validation "Link Checker" "$SCRIPTS_DIR/link_checker.py" \
            "Validates all internal and external links in documentation"
        ;;
    
    "config")
        run_validation "Configuration Validator" "$SCRIPTS_DIR/config_validator.py" \
            "Validates configuration examples and templates"
        ;;
    
    "completeness")
        run_validation "Documentation Completeness Checker" "$SCRIPTS_DIR/doc_completeness_checker.py" \
            "Checks that all required documentation exists and is complete"
        ;;
    
    "all"|"comprehensive")
        run_validation "Comprehensive Documentation Validation" "$SCRIPTS_DIR/run_doc_validation.py" \
            "Runs all validation tools and generates comprehensive report"
        ;;
    
    "help"|"-h"|"--help")
        echo "Usage: $0 [TOOL] [OPTIONS]"
        echo
        echo "Available tools:"
        echo "  framework     - Validate documentation framework (setup scripts, configs)"
        echo "  links         - Validate all links in documentation"
        echo "  config        - Validate configuration files and examples"
        echo "  completeness  - Check documentation completeness"
        echo "  all           - Run comprehensive validation (default)"
        echo "  help          - Show this help message"
        echo
        echo "Examples:"
        echo "  $0                    # Run comprehensive validation"
        echo "  $0 links              # Check only links"
        echo "  $0 config --verbose   # Validate configs with verbose output"
        echo
        ;;
    
    *)
        echo "Unknown tool: $1"
        echo "Use '$0 help' to see available options"
        exit 1
        ;;
esac