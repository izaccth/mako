#!/usr/bin/env python3
"""
Configuration Examples Validation Script for CI Pipeline

This script validates all configuration examples and can be integrated into
CI pipelines to prevent configuration validation regressions.
"""

import sys
import json
import subprocess
from pathlib import Path
from typing import Dict, List, Any, Optional
import argparse
import logging

# Add src to path for importing config modules
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

try:
    from config_validator import ConfigValidator
    VALIDATOR_AVAILABLE = True
except ImportError:
    VALIDATOR_AVAILABLE = False

logger = logging.getLogger(__name__)


class ConfigExamplesValidator:
    """Validator for configuration examples with CI integration."""
    
    def __init__(self, project_root: str = "."):
        self.project_root = Path(project_root).resolve()
        self.validator = None
        
        if VALIDATOR_AVAILABLE:
            self.validator = ConfigValidator(str(self.project_root))
    
    def validate_examples(self) -> Dict[str, Any]:
        """
        Validate all configuration examples.
        
        Returns:
            dict: Validation results with summary and details
        """
        if not self.validator:
            return {
                "success": False,
                "error": "ConfigValidator not available",
                "summary": {
                    "total_configs": 0,
                    "valid_configs": 0,
                    "invalid_configs": 0,
                    "success_rate": 0.0
                }
            }
        
        try:
            # Run validation on all configurations
            results = self.validator.validate_all_configs()
            
            # Filter to only example configurations
            example_results = [r for r in results if 'examples' in r.file_path]
            
            if not example_results:
                return {
                    "success": False,
                    "error": "No example configurations found",
                    "summary": {
                        "total_configs": 0,
                        "valid_configs": 0,
                        "invalid_configs": 0,
                        "success_rate": 0.0
                    }
                }
            
            # Calculate summary statistics
            total_configs = len(example_results)
            valid_configs = sum(1 for r in example_results if r.is_valid)
            invalid_configs = total_configs - valid_configs
            success_rate = (valid_configs / total_configs * 100) if total_configs > 0 else 0
            
            # Collect detailed results
            detailed_results = []
            for result in example_results:
                detailed_results.append({
                    "file": result.file_path,
                    "valid": result.is_valid,
                    "format_valid": result.format_valid,
                    "schema_valid": result.schema_valid,
                    "issues": [
                        {
                            "severity": issue.severity,
                            "message": issue.message,
                            "path": issue.path
                        }
                        for issue in result.issues
                    ]
                })
            
            return {
                "success": success_rate == 100.0,
                "summary": {
                    "total_configs": total_configs,
                    "valid_configs": valid_configs,
                    "invalid_configs": invalid_configs,
                    "success_rate": success_rate
                },
                "results": detailed_results,
                "invalid_configs": [r.file_path for r in example_results if not r.is_valid]
            }
            
        except Exception as e:
            logger.error(f"Error during validation: {e}")
            return {
                "success": False,
                "error": str(e),
                "summary": {
                    "total_configs": 0,
                    "valid_configs": 0,
                    "invalid_configs": 0,
                    "success_rate": 0.0
                }
            }
    
    def run_pytest_validation(self) -> Dict[str, Any]:
        """
        Run pytest validation tests for configuration examples.
        
        Returns:
            dict: Test results with summary
        """
        test_file = self.project_root / "tests" / "test_config_examples_validation.py"
        
        if not test_file.exists():
            return {
                "success": False,
                "error": f"Test file not found: {test_file}",
                "exit_code": -1
            }
        
        try:
            # Run pytest on the configuration validation tests
            result = subprocess.run([
                sys.executable, "-m", "pytest",
                str(test_file),
                "-v",
                "--tb=short",
                "-x",  # Stop on first failure
                "--json-report",
                "--json-report-file=/tmp/config_test_report.json"
            ], capture_output=True, text=True, timeout=120)
            
            # Try to load JSON report if available
            json_report = None
            json_report_file = Path("/tmp/config_test_report.json")
            if json_report_file.exists():
                try:
                    with open(json_report_file, 'r') as f:
                        json_report = json.load(f)
                except Exception:
                    pass
            
            return {
                "success": result.returncode == 0,
                "exit_code": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "json_report": json_report
            }
            
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "error": "Test execution timed out",
                "exit_code": -2
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "exit_code": -3
            }
    
    def check_required_files(self) -> Dict[str, Any]:
        """
        Check that all required configuration example files exist.
        
        Returns:
            dict: File existence check results
        """
        examples_dir = self.project_root / "config" / "examples"
        required_files = [
            "development.yaml",
            "production.yaml",
            "cpu-only.yaml",
            "monitoring-disabled.yaml"
        ]
        
        results = {
            "success": True,
            "missing_files": [],
            "existing_files": [],
            "total_required": len(required_files)
        }
        
        for filename in required_files:
            file_path = examples_dir / filename
            if file_path.exists():
                results["existing_files"].append(filename)
            else:
                results["missing_files"].append(filename)
                results["success"] = False
        
        return results
    
    def generate_ci_report(self, output_file: Optional[str] = None) -> str:
        """
        Generate a comprehensive CI report for configuration validation.
        
        Args:
            output_file: Optional output file path for the report
            
        Returns:
            str: Path to the generated report file
        """
        if output_file is None:
            output_file = str(self.project_root / "config_examples_validation_report.json")
        
        # Run all validation checks
        file_check = self.check_required_files()
        validation_results = self.validate_examples()
        pytest_results = self.run_pytest_validation()
        
        # Compile comprehensive report
        report = {
            "timestamp": self._get_timestamp(),
            "project_root": str(self.project_root),
            "overall_success": (
                file_check["success"] and 
                validation_results["success"] and 
                pytest_results["success"]
            ),
            "checks": {
                "required_files": file_check,
                "configuration_validation": validation_results,
                "pytest_validation": pytest_results
            },
            "summary": {
                "total_required_files": file_check["total_required"],
                "missing_files_count": len(file_check["missing_files"]),
                "total_configs_validated": validation_results.get("summary", {}).get("total_configs", 0),
                "valid_configs_count": validation_results.get("summary", {}).get("valid_configs", 0),
                "validation_success_rate": validation_results.get("summary", {}).get("success_rate", 0.0),
                "pytest_success": pytest_results["success"]
            }
        }
        
        # Save report to file
        with open(output_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        return output_file
    
    def _get_timestamp(self) -> str:
        """Get current timestamp."""
        from datetime import datetime
        return datetime.now().isoformat()


def main():
    """Main entry point for the configuration examples validator."""
    parser = argparse.ArgumentParser(
        description="Validate configuration examples for CI pipeline"
    )
    parser.add_argument(
        "--project-root", 
        default=".", 
        help="Project root directory"
    )
    parser.add_argument(
        "--output", 
        help="Output file for validation report"
    )
    parser.add_argument(
        "--verbose", "-v", 
        action="store_true", 
        help="Verbose output"
    )
    parser.add_argument(
        "--fail-fast", 
        action="store_true", 
        help="Exit immediately on first failure"
    )
    parser.add_argument(
        "--check-only", 
        choices=["files", "validation", "pytest", "all"],
        default="all",
        help="Run only specific checks"
    )
    
    args = parser.parse_args()
    
    # Configure logging
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s - %(levelname)s - %(message)s"
    )
    
    # Create validator
    validator = ConfigExamplesValidator(args.project_root)
    
    # Track overall success
    overall_success = True
    
    # Run requested checks
    if args.check_only in ["files", "all"]:
        logger.info("Checking required configuration files...")
        file_results = validator.check_required_files()
        
        if file_results["success"]:
            logger.info(f"✓ All {file_results['total_required']} required files found")
        else:
            logger.error(f"✗ Missing files: {file_results['missing_files']}")
            overall_success = False
            if args.fail_fast:
                sys.exit(1)
    
    if args.check_only in ["validation", "all"]:
        logger.info("Running configuration validation...")
        validation_results = validator.validate_examples()
        
        if validation_results["success"]:
            summary = validation_results["summary"]
            logger.info(f"✓ Configuration validation passed: {summary['valid_configs']}/{summary['total_configs']} configs valid ({summary['success_rate']:.1f}%)")
        else:
            logger.error(f"✗ Configuration validation failed")
            if "error" in validation_results:
                logger.error(f"Error: {validation_results['error']}")
            if "invalid_configs" in validation_results:
                logger.error(f"Invalid configs: {validation_results['invalid_configs']}")
            overall_success = False
            if args.fail_fast:
                sys.exit(1)
    
    if args.check_only in ["pytest", "all"]:
        logger.info("Running pytest validation tests...")
        pytest_results = validator.run_pytest_validation()
        
        if pytest_results["success"]:
            logger.info("✓ Pytest validation tests passed")
        else:
            logger.error("✗ Pytest validation tests failed")
            if args.verbose and pytest_results.get("stderr"):
                logger.error(f"STDERR: {pytest_results['stderr']}")
            overall_success = False
            if args.fail_fast:
                sys.exit(1)
    
    # Generate comprehensive report
    if args.check_only == "all":
        logger.info("Generating comprehensive validation report...")
        report_file = validator.generate_ci_report(args.output)
        logger.info(f"Report saved to: {report_file}")
    
    # Final summary
    if overall_success:
        logger.info("🎉 All configuration validation checks passed!")
        print("\n" + "="*60)
        print("CONFIGURATION VALIDATION: PASSED")
        print("="*60)
        sys.exit(0)
    else:
        logger.error("❌ Configuration validation checks failed!")
        print("\n" + "="*60)
        print("CONFIGURATION VALIDATION: FAILED")
        print("="*60)
        sys.exit(1)


if __name__ == "__main__":
    main()