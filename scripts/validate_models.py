#!/usr/bin/env python3
"""Model validation and integrity checking script."""

import sys
import json
import hashlib
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

try:
    from src.models.loader import ModelLoader
    from src.models.data_models import ModelType
    from src.config import setup_logging, get_logger
except ImportError as e:
    print(f"Error importing modules: {e}")
    print("Please ensure you're running from the project root directory")
    sys.exit(1)


class ModelValidator:
    """Comprehensive model validation and integrity checking."""
    
    def __init__(self, cache_dir: Optional[Path] = None):
        """Initialize the model validator."""
        self.logger = get_logger(__name__)
        
        # Setup cache directory
        if cache_dir is None:
            cache_dir = Path.home() / ".cache" / "interpretation_models"
        
        self.cache_dir = Path(cache_dir)
        
        # Initialize model loader
        self.model_loader = ModelLoader(
            cache_dir=self.cache_dir,
            verify_checksums=True
        )
        
        self.validation_results = {}
        
    def validate_all_models(self) -> Dict[str, Dict]:
        """Validate all available models."""
        self.logger.info("Starting comprehensive model validation...")
        
        results = {
            "validation_time": datetime.now().isoformat(),
            "cache_directory": str(self.cache_dir),
            "models": {},
            "summary": {
                "total_models": 0,
                "valid_models": 0,
                "invalid_models": 0,
                "missing_models": 0
            }
        }
        
        # Validate each model type
        for model_type in [ModelType.ASR, ModelType.MT]:
            models = self.model_loader.list_available_models(model_type)
            
            for model in models:
                model_key = f"{model_type.value}:{model.name}"
                self.logger.info(f"Validating model: {model_key}")
                
                validation_result = self.validate_single_model(model.name, model_type)
                results["models"][model_key] = validation_result
                
                # Update summary
                results["summary"]["total_models"] += 1
                if validation_result["overall_status"] == "valid":
                    results["summary"]["valid_models"] += 1
                elif validation_result["overall_status"] == "invalid":
                    results["summary"]["invalid_models"] += 1
                else:
                    results["summary"]["missing_models"] += 1
        
        self.validation_results = results
        return results
    
    def validate_single_model(self, model_name: str, model_type: ModelType) -> Dict:
        """Validate a single model comprehensively."""
        result = {
            "model_name": model_name,
            "model_type": model_type.value,
            "validation_time": datetime.now().isoformat(),
            "checks": {},
            "overall_status": "unknown",
            "errors": [],
            "warnings": []
        }
        
        try:
            # Get model metadata
            metadata = self.model_loader.get_model_metadata(model_name, model_type)
            if not metadata:
                result["overall_status"] = "missing"
                result["errors"].append("Model metadata not found in registry")
                return result
            
            # Check 1: File existence
            result["checks"]["file_exists"] = self._check_file_existence(metadata)
            
            # Check 2: File size validation
            result["checks"]["file_size"] = self._check_file_size(metadata)
            
            # Check 3: Checksum validation
            result["checks"]["checksum"] = self._check_checksum(metadata)
            
            # Check 4: Model structure validation
            result["checks"]["structure"] = self._check_model_structure(metadata)
            
            # Check 5: Model loading test
            result["checks"]["loading"] = self._check_model_loading(metadata)
            
            # Check 6: Basic functionality test
            result["checks"]["functionality"] = self._check_model_functionality(metadata)
            
            # Determine overall status
            result["overall_status"] = self._determine_overall_status(result["checks"])
            
        except Exception as e:
            result["overall_status"] = "error"
            result["errors"].append(f"Validation error: {str(e)}")
            self.logger.error(f"Error validating {model_name}: {e}")
        
        return result
    
    def _check_file_existence(self, metadata) -> Dict:
        """Check if model files exist."""
        check = {
            "status": "unknown",
            "details": {},
            "errors": []
        }
        
        try:
            # Check main model file
            if metadata.model_path.exists():
                check["details"]["model_file"] = True
                check["details"]["model_path"] = str(metadata.model_path)
            else:
                check["details"]["model_file"] = False
                check["errors"].append(f"Model file not found: {metadata.model_path}")
            
            # Check config file if specified
            if metadata.config_path:
                if metadata.config_path.exists():
                    check["details"]["config_file"] = True
                    check["details"]["config_path"] = str(metadata.config_path)
                else:
                    check["details"]["config_file"] = False
                    check["errors"].append(f"Config file not found: {metadata.config_path}")
            else:
                check["details"]["config_file"] = "not_required"
            
            # Determine status
            if check["details"]["model_file"] and (
                check["details"]["config_file"] in [True, "not_required"]
            ):
                check["status"] = "pass"
            else:
                check["status"] = "fail"
                
        except Exception as e:
            check["status"] = "error"
            check["errors"].append(f"File existence check error: {str(e)}")
        
        return check
    
    def _check_file_size(self, metadata) -> Dict:
        """Check if file sizes match expected values."""
        check = {
            "status": "unknown",
            "details": {},
            "errors": []
        }
        
        try:
            if metadata.model_path.exists():
                actual_size_mb = metadata.model_path.stat().st_size / (1024 * 1024)
                expected_size_mb = metadata.size_mb
                
                check["details"]["actual_size_mb"] = round(actual_size_mb, 2)
                check["details"]["expected_size_mb"] = expected_size_mb
                
                # Allow 10% tolerance
                size_diff_percent = abs(actual_size_mb - expected_size_mb) / expected_size_mb * 100
                check["details"]["size_diff_percent"] = round(size_diff_percent, 2)
                
                if size_diff_percent <= 10:
                    check["status"] = "pass"
                elif size_diff_percent <= 25:
                    check["status"] = "warning"
                    check["errors"].append(f"File size differs by {size_diff_percent:.1f}%")
                else:
                    check["status"] = "fail"
                    check["errors"].append(f"File size differs significantly: {size_diff_percent:.1f}%")
            else:
                check["status"] = "fail"
                check["errors"].append("Model file not found for size check")
                
        except Exception as e:
            check["status"] = "error"
            check["errors"].append(f"File size check error: {str(e)}")
        
        return check
    
    def _check_checksum(self, metadata) -> Dict:
        """Check file checksum if available."""
        check = {
            "status": "unknown",
            "details": {},
            "errors": []
        }
        
        try:
            if not metadata.checksum:
                check["status"] = "skip"
                check["details"]["reason"] = "No checksum provided"
                return check
            
            if not metadata.model_path.exists():
                check["status"] = "fail"
                check["errors"].append("Model file not found for checksum verification")
                return check
            
            # Calculate checksum
            calculated_checksum = self._calculate_file_checksum(metadata.model_path)
            expected_checksum = metadata.checksum
            
            check["details"]["calculated_checksum"] = calculated_checksum
            check["details"]["expected_checksum"] = expected_checksum
            
            if calculated_checksum == expected_checksum:
                check["status"] = "pass"
            else:
                check["status"] = "fail"
                check["errors"].append("Checksum mismatch - file may be corrupted")
                
        except Exception as e:
            check["status"] = "error"
            check["errors"].append(f"Checksum check error: {str(e)}")
        
        return check
    
    def _check_model_structure(self, metadata) -> Dict:
        """Check model file structure and format."""
        check = {
            "status": "unknown",
            "details": {},
            "errors": []
        }
        
        try:
            if not metadata.model_path.exists():
                check["status"] = "fail"
                check["errors"].append("Model file not found")
                return check
            
            # Check if it's a directory (for some model formats)
            if metadata.model_path.is_dir():
                check["details"]["type"] = "directory"
                
                # Check for common model files
                common_files = ["config.json", "pytorch_model.bin", "model.safetensors"]
                found_files = []
                
                for file_name in common_files:
                    file_path = metadata.model_path / file_name
                    if file_path.exists():
                        found_files.append(file_name)
                
                check["details"]["found_files"] = found_files
                
                if found_files:
                    check["status"] = "pass"
                else:
                    check["status"] = "warning"
                    check["errors"].append("No common model files found in directory")
            
            else:
                check["details"]["type"] = "file"
                
                # Check file extension
                extension = metadata.model_path.suffix.lower()
                check["details"]["extension"] = extension
                
                # Common model file extensions
                valid_extensions = [".bin", ".pt", ".pth", ".safetensors", ".onnx", ".pb"]
                
                if extension in valid_extensions:
                    check["status"] = "pass"
                else:
                    check["status"] = "warning"
                    check["errors"].append(f"Unusual file extension: {extension}")
                
        except Exception as e:
            check["status"] = "error"
            check["errors"].append(f"Structure check error: {str(e)}")
        
        return check
    
    def _check_model_loading(self, metadata) -> Dict:
        """Test if model can be loaded (basic test)."""
        check = {
            "status": "skip",
            "details": {"reason": "Loading test not implemented for this model type"},
            "errors": []
        }
        
        # Note: Actual model loading tests would require specific backend implementations
        # This is a placeholder for future implementation
        
        return check
    
    def _check_model_functionality(self, metadata) -> Dict:
        """Test basic model functionality."""
        check = {
            "status": "skip",
            "details": {"reason": "Functionality test not implemented for this model type"},
            "errors": []
        }
        
        # Note: Actual functionality tests would require specific backend implementations
        # This is a placeholder for future implementation
        
        return check
    
    def _calculate_file_checksum(self, file_path: Path, algorithm: str = "sha256") -> str:
        """Calculate file checksum."""
        hash_obj = hashlib.new(algorithm)
        
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_obj.update(chunk)
        
        return hash_obj.hexdigest()
    
    def _determine_overall_status(self, checks: Dict) -> str:
        """Determine overall validation status from individual checks."""
        statuses = [check.get("status", "unknown") for check in checks.values()]
        
        if "error" in statuses:
            return "error"
        elif "fail" in statuses:
            return "invalid"
        elif all(status in ["pass", "skip"] for status in statuses):
            return "valid"
        elif "warning" in statuses:
            return "warning"
        else:
            return "unknown"
    
    def generate_validation_report(self, results: Optional[Dict] = None) -> str:
        """Generate a detailed validation report."""
        if results is None:
            results = self.validation_results
        
        if not results:
            return "No validation results available. Run validation first."
        
        report = []
        report.append("=" * 80)
        report.append("MODEL VALIDATION REPORT")
        report.append("=" * 80)
        report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"Cache Directory: {results['cache_directory']}")
        report.append("")
        
        # Summary
        summary = results["summary"]
        report.append("VALIDATION SUMMARY:")
        report.append(f"  Total Models: {summary['total_models']}")
        report.append(f"  Valid Models: {summary['valid_models']} ✅")
        report.append(f"  Invalid Models: {summary['invalid_models']} ❌")
        report.append(f"  Missing Models: {summary['missing_models']} ⚠️")
        report.append("")
        
        # Detailed results
        report.append("DETAILED RESULTS:")
        report.append("-" * 40)
        
        for model_key, model_result in results["models"].items():
            status_icon = {
                "valid": "✅",
                "invalid": "❌",
                "warning": "⚠️",
                "missing": "❓",
                "error": "💥"
            }.get(model_result["overall_status"], "❓")
            
            report.append(f"\n{model_key}: {status_icon} {model_result['overall_status'].upper()}")
            
            # Show check details
            for check_name, check_result in model_result["checks"].items():
                check_icon = {
                    "pass": "✅",
                    "fail": "❌",
                    "warning": "⚠️",
                    "skip": "⏭️",
                    "error": "💥"
                }.get(check_result["status"], "❓")
                
                report.append(f"  {check_name}: {check_icon} {check_result['status']}")
                
                # Show errors if any
                if check_result.get("errors"):
                    for error in check_result["errors"]:
                        report.append(f"    - {error}")
        
        report.append("\n" + "=" * 80)
        
        return "\n".join(report)
    
    def save_validation_results(self, output_path: Path, results: Optional[Dict] = None) -> bool:
        """Save validation results to JSON file."""
        if results is None:
            results = self.validation_results
        
        try:
            with open(output_path, 'w') as f:
                json.dump(results, f, indent=2, default=str)
            
            self.logger.info(f"Validation results saved to: {output_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error saving validation results: {e}")
            return False


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Validate model installation and integrity"
    )
    parser.add_argument(
        "--cache-dir",
        type=Path,
        help="Model cache directory"
    )
    parser.add_argument(
        "--model-name",
        help="Validate specific model by name"
    )
    parser.add_argument(
        "--model-type",
        choices=["asr", "mt"],
        help="Model type for specific model validation"
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Save results to JSON file"
    )
    parser.add_argument(
        "--report",
        type=Path,
        help="Save detailed report to text file"
    )
    parser.add_argument(
        "--quiet", "-q",
        action="store_true",
        help="Suppress detailed output"
    )
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging()
    
    try:
        # Initialize validator
        validator = ModelValidator(cache_dir=args.cache_dir)
        
        if args.model_name and args.model_type:
            # Validate specific model
            if not args.quiet:
                print(f"🔍 Validating model: {args.model_name} ({args.model_type})")
            
            model_type = ModelType(args.model_type)
            result = validator.validate_single_model(args.model_name, model_type)
            
            if not args.quiet:
                status_icon = {
                    "valid": "✅",
                    "invalid": "❌",
                    "warning": "⚠️",
                    "missing": "❓",
                    "error": "💥"
                }.get(result["overall_status"], "❓")
                
                print(f"Result: {status_icon} {result['overall_status'].upper()}")
                
                if result.get("errors"):
                    print("Errors:")
                    for error in result["errors"]:
                        print(f"  - {error}")
            
            # Save single result if requested
            if args.output:
                validator.save_validation_results(args.output, {"models": {f"{args.model_type}:{args.model_name}": result}})
            
            sys.exit(0 if result["overall_status"] == "valid" else 1)
        
        else:
            # Validate all models
            if not args.quiet:
                print("🔍 Validating all models...")
            
            results = validator.validate_all_models()
            
            if not args.quiet:
                summary = results["summary"]
                print(f"\n📊 Validation Summary:")
                print(f"  Total: {summary['total_models']}")
                print(f"  Valid: {summary['valid_models']} ✅")
                print(f"  Invalid: {summary['invalid_models']} ❌")
                print(f"  Missing: {summary['missing_models']} ⚠️")
            
            # Save results if requested
            if args.output:
                validator.save_validation_results(args.output, results)
                if not args.quiet:
                    print(f"📄 Results saved to: {args.output}")
            
            # Generate and save report if requested
            if args.report:
                report = validator.generate_validation_report(results)
                args.report.write_text(report)
                if not args.quiet:
                    print(f"📄 Report saved to: {args.report}")
            elif not args.quiet:
                # Print report to console
                report = validator.generate_validation_report(results)
                print(f"\n{report}")
            
            # Exit with appropriate code
            if results["summary"]["invalid_models"] > 0:
                sys.exit(1)
            elif results["summary"]["missing_models"] > 0:
                sys.exit(2)
            else:
                sys.exit(0)
    
    except KeyboardInterrupt:
        print("\n⏹️  Validation interrupted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"💥 Validation failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()