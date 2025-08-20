#!/usr/bin/env python3
"""
Setup Instructions Testing Script for Mako
Tests all setup instructions on a clean Ubuntu 24.04 LTS system
"""

import os
import sys
import subprocess
import tempfile
import shutil
from pathlib import Path
from typing import List, Dict, Tuple
import argparse
import json
from datetime import datetime

class SetupTester:
    """Tests setup instructions step by step"""
    
    def __init__(self, verbose: bool = False, dry_run: bool = False):
        self.verbose = verbose
        self.dry_run = dry_run
        self.project_root = Path(__file__).parent.parent
        self.test_results = []
        
    def log(self, message: str, level: str = "INFO"):
        """Log message with timestamp"""
        if self.verbose or level in ["ERROR", "WARNING"]:
            timestamp = datetime.now().strftime("%H:%M:%S")
            print(f"[{timestamp}] {level}: {message}")
    
    def run_command(self, cmd: List[str], timeout: int = 300, check: bool = True) -> Tuple[bool, str, str]:
        """Run command and return success, stdout, stderr"""
        if self.dry_run:
            self.log(f"DRY RUN: {' '.join(cmd)}")
            return True, "dry-run-output", ""
        
        try:
            self.log(f"Running: {' '.join(cmd)}")
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=self.project_root
            )
            
            success = result.returncode == 0
            if not success and check:
                self.log(f"Command failed with exit code {result.returncode}", "ERROR")
                if result.stderr:
                    self.log(f"STDERR: {result.stderr}", "ERROR")
            
            return success, result.stdout, result.stderr
            
        except subprocess.TimeoutExpired:
            self.log(f"Command timed out after {timeout}s", "ERROR")
            return False, "", f"Timeout after {timeout}s"
        except Exception as e:
            self.log(f"Command execution error: {e}", "ERROR")
            return False, "", str(e)
    
    def test_system_requirements(self) -> bool:
        """Test system requirements check"""
        self.log("=== Testing System Requirements ===")
        
        tests = [
            ("OS Version Check", ["lsb_release", "-a"]),
            ("Python Version", ["python3", "--version"]),
            ("Memory Check", ["free", "-h"]),
            ("Disk Space", ["df", "-h", "."]),
            ("CPU Info", ["nproc"]),
        ]
        
        all_passed = True
        for test_name, cmd in tests:
            success, stdout, stderr = self.run_command(cmd, check=False)
            self.test_results.append({
                "test": test_name,
                "passed": success,
                "output": stdout,
                "error": stderr
            })
            
            if success:
                self.log(f"✓ {test_name}: {stdout.strip()}")
            else:
                self.log(f"✗ {test_name}: {stderr}", "ERROR")
                all_passed = False
        
        return all_passed
    
    def test_system_dependencies(self) -> bool:
        """Test system dependency installation"""
        self.log("=== Testing System Dependencies Installation ===")
        
        # Update package list
        success, stdout, stderr = self.run_command(["sudo", "apt", "update"])
        if not success:
            self.log("Failed to update package list", "ERROR")
            return False
        
        # Install dependencies
        dependencies = [
            "curl", "git", "build-essential",
            "pulseaudio", "pulseaudio-utils", "alsa-utils", "portaudio19-dev",
            "python3-pyqt6", "python3-pyqt6.qtmultimedia"
        ]
        
        install_cmd = ["sudo", "apt", "install", "-y"] + dependencies
        success, stdout, stderr = self.run_command(install_cmd, timeout=600)
        
        self.test_results.append({
            "test": "System Dependencies Installation",
            "passed": success,
            "output": stdout,
            "error": stderr
        })
        
        if success:
            self.log("✓ System dependencies installed successfully")
        else:
            self.log("✗ System dependencies installation failed", "ERROR")
        
        return success
    
    def test_uv_installation(self) -> bool:
        """Test uv package manager installation"""
        self.log("=== Testing uv Installation ===")
        
        # Check if uv is already installed
        success, stdout, stderr = self.run_command(["uv", "--version"], check=False)
        if success:
            self.log(f"✓ uv already installed: {stdout.strip()}")
            return True
        
        # Install uv
        install_cmd = ["curl", "-LsSf", "https://astral.sh/uv/install.sh"]
        success, stdout, stderr = self.run_command(install_cmd)
        if not success:
            self.log("Failed to download uv installer", "ERROR")
            return False
        
        # Run installer
        success, stdout, stderr = self.run_command(["sh"], input=stdout)
        if not success:
            self.log("Failed to install uv", "ERROR")
            return False
        
        # Update PATH and test
        os.environ["PATH"] = f"{os.path.expanduser('~/.cargo/bin')}:{os.environ['PATH']}"
        success, stdout, stderr = self.run_command(["uv", "--version"])
        
        self.test_results.append({
            "test": "uv Installation",
            "passed": success,
            "output": stdout,
            "error": stderr
        })
        
        if success:
            self.log(f"✓ uv installed successfully: {stdout.strip()}")
        else:
            self.log("✗ uv installation verification failed", "ERROR")
        
        return success
    
    def test_python_environment_setup(self) -> bool:
        """Test Python environment setup with uv"""
        self.log("=== Testing Python Environment Setup ===")
        
        # Install Python 3.11
        success, stdout, stderr = self.run_command(["uv", "python", "install", "3.11"])
        if not success:
            self.log("Failed to install Python 3.11", "ERROR")
            return False
        
        # Create virtual environment
        success, stdout, stderr = self.run_command(["uv", "venv", "--python", "3.11"])
        if not success:
            self.log("Failed to create virtual environment", "ERROR")
            return False
        
        self.test_results.append({
            "test": "Python Environment Setup",
            "passed": success,
            "output": stdout,
            "error": stderr
        })
        
        if success:
            self.log("✓ Python environment setup successful")
        else:
            self.log("✗ Python environment setup failed", "ERROR")
        
        return success
    
    def test_dependency_installation(self) -> bool:
        """Test Python dependency installation"""
        self.log("=== Testing Dependency Installation ===")
        
        # Check for GPU and install appropriate PyTorch
        gpu_available, _, _ = self.run_command(["nvidia-smi"], check=False)
        
        if gpu_available:
            self.log("GPU detected, installing CUDA PyTorch")
            torch_cmd = [
                "uv", "add", "torch", "torchvision", "torchaudio",
                "--index-url", "https://download.pytorch.org/whl/cu118"
            ]
        else:
            self.log("No GPU detected, installing CPU PyTorch")
            torch_cmd = [
                "uv", "add", "torch", "torchvision", "torchaudio",
                "--index-url", "https://download.pytorch.org/whl/cpu"
            ]
        
        success, stdout, stderr = self.run_command(torch_cmd, timeout=600)
        if not success:
            self.log("Failed to install PyTorch", "ERROR")
            return False
        
        # Sync all dependencies
        success, stdout, stderr = self.run_command(["uv", "sync"], timeout=600)
        
        self.test_results.append({
            "test": "Dependency Installation",
            "passed": success,
            "output": stdout,
            "error": stderr
        })
        
        if success:
            self.log("✓ Dependencies installed successfully")
        else:
            self.log("✗ Dependency installation failed", "ERROR")
        
        return success
    
    def test_application_imports(self) -> bool:
        """Test critical application imports"""
        self.log("=== Testing Application Imports ===")
        
        imports = [
            ("PyTorch", "import torch; print(f'PyTorch {torch.__version__}')"),
            ("Transformers", "import transformers; print(f'Transformers {transformers.__version__}')"),
            ("PyQt6", "from PyQt6.QtWidgets import QApplication; print('PyQt6 OK')"),
            ("Audio", "import sounddevice; print(f'Audio devices: {len(sounddevice.query_devices())}')"),
            ("YAML", "import yaml; print('YAML OK')"),
            ("Main App", "from src import main; print('Main app import OK')"),
        ]
        
        all_passed = True
        for test_name, import_code in imports:
            success, stdout, stderr = self.run_command([
                "uv", "run", "python", "-c", import_code
            ])
            
            self.test_results.append({
                "test": f"Import: {test_name}",
                "passed": success,
                "output": stdout,
                "error": stderr
            })
            
            if success:
                self.log(f"✓ {test_name}: {stdout.strip()}")
            else:
                self.log(f"✗ {test_name}: {stderr}", "ERROR")
                all_passed = False
        
        return all_passed
    
    def test_configuration_validation(self) -> bool:
        """Test configuration file validation"""
        self.log("=== Testing Configuration Validation ===")
        
        # Run configuration validation script
        success, stdout, stderr = self.run_command([
            "python3", "scripts/validate_configuration.py", "--verbose"
        ])
        
        self.test_results.append({
            "test": "Configuration Validation",
            "passed": success,
            "output": stdout,
            "error": stderr
        })
        
        if success:
            self.log("✓ Configuration validation passed")
        else:
            self.log("✗ Configuration validation failed", "ERROR")
        
        return success
    
    def test_model_setup(self) -> bool:
        """Test model setup process"""
        self.log("=== Testing Model Setup ===")
        
        # Test model setup script
        success, stdout, stderr = self.run_command([
            "./scripts/setup_models.sh", "list"
        ])
        
        if not success:
            self.log("Model setup script not working", "ERROR")
            return False
        
        # Test downloading a small model (if not dry run)
        if not self.dry_run:
            success, stdout, stderr = self.run_command([
                "./scripts/setup_models.sh", "download", "--models", "faster_whisper_base"
            ], timeout=600)
        else:
            success = True
        
        self.test_results.append({
            "test": "Model Setup",
            "passed": success,
            "output": stdout,
            "error": stderr
        })
        
        if success:
            self.log("✓ Model setup working")
        else:
            self.log("✗ Model setup failed", "ERROR")
        
        return success
    
    def test_application_startup(self) -> bool:
        """Test application startup"""
        self.log("=== Testing Application Startup ===")
        
        # Test basic application startup (import only)
        success, stdout, stderr = self.run_command([
            "uv", "run", "python", "-c",
            "from src.config.manager import ConfigurationManager; cm = ConfigurationManager(); print('Config loaded')"
        ])
        
        self.test_results.append({
            "test": "Application Startup",
            "passed": success,
            "output": stdout,
            "error": stderr
        })
        
        if success:
            self.log("✓ Application startup test passed")
        else:
            self.log("✗ Application startup test failed", "ERROR")
        
        return success
    
    def test_complete_setup(self) -> bool:
        """Test complete setup process"""
        self.log("=== Testing Complete Setup Process ===")
        
        # Run the setup script
        success, stdout, stderr = self.run_command(["./setup_dev_env.sh"], timeout=1800)
        
        self.test_results.append({
            "test": "Complete Setup Script",
            "passed": success,
            "output": stdout,
            "error": stderr
        })
        
        if success:
            self.log("✓ Complete setup script passed")
        else:
            self.log("✗ Complete setup script failed", "ERROR")
        
        return success
    
    def run_all_tests(self) -> Dict:
        """Run all setup tests"""
        self.log("Starting Mako Setup Instructions Testing")
        
        test_functions = [
            ("System Requirements", self.test_system_requirements),
            ("System Dependencies", self.test_system_dependencies),
            ("uv Installation", self.test_uv_installation),
            ("Python Environment", self.test_python_environment_setup),
            ("Dependency Installation", self.test_dependency_installation),
            ("Application Imports", self.test_application_imports),
            ("Configuration Validation", self.test_configuration_validation),
            ("Model Setup", self.test_model_setup),
            ("Application Startup", self.test_application_startup),
        ]
        
        results = {}
        overall_success = True
        
        for test_name, test_func in test_functions:
            try:
                success = test_func()
                results[test_name] = success
                if not success:
                    overall_success = False
            except Exception as e:
                self.log(f"Test {test_name} crashed: {e}", "ERROR")
                results[test_name] = False
                overall_success = False
        
        # Generate report
        report = {
            "timestamp": datetime.now().isoformat(),
            "overall_success": overall_success,
            "test_results": results,
            "detailed_results": self.test_results,
            "summary": {
                "total_tests": len(test_functions),
                "passed": sum(1 for success in results.values() if success),
                "failed": sum(1 for success in results.values() if not success)
            }
        }
        
        return report
    
    def print_summary(self, report: Dict):
        """Print test summary"""
        print("\n" + "="*60)
        print("SETUP INSTRUCTIONS TEST SUMMARY")
        print("="*60)
        
        for test_name, success in report["test_results"].items():
            status = "✓" if success else "✗"
            print(f"{status} {test_name}")
        
        summary = report["summary"]
        print(f"\nResults: {summary['passed']}/{summary['total_tests']} tests passed")
        
        if report["overall_success"]:
            print("✅ All setup instructions work correctly!")
        else:
            print("❌ Some setup instructions have issues")

def main():
    parser = argparse.ArgumentParser(description="Test Mako setup instructions")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    parser.add_argument("--dry-run", action="store_true", help="Dry run (don't execute commands)")
    parser.add_argument("--output", "-o", help="Output report to file")
    parser.add_argument("--test", help="Run specific test only")
    
    args = parser.parse_args()
    
    tester = SetupTester(verbose=args.verbose, dry_run=args.dry_run)
    
    if args.test:
        # Run specific test
        test_methods = {
            "system": tester.test_system_requirements,
            "deps": tester.test_system_dependencies,
            "uv": tester.test_uv_installation,
            "python": tester.test_python_environment_setup,
            "install": tester.test_dependency_installation,
            "imports": tester.test_application_imports,
            "config": tester.test_configuration_validation,
            "models": tester.test_model_setup,
            "startup": tester.test_application_startup,
            "complete": tester.test_complete_setup,
        }
        
        if args.test in test_methods:
            success = test_methods[args.test]()
            print(f"Test '{args.test}': {'PASSED' if success else 'FAILED'}")
            sys.exit(0 if success else 1)
        else:
            print(f"Unknown test: {args.test}")
            print(f"Available tests: {', '.join(test_methods.keys())}")
            sys.exit(1)
    else:
        # Run all tests
        report = tester.run_all_tests()
        tester.print_summary(report)
        
        # Save report if requested
        if args.output:
            with open(args.output, 'w') as f:
                json.dump(report, f, indent=2)
            print(f"\nDetailed report saved to: {args.output}")
        
        # Exit with appropriate code
        sys.exit(0 if report["overall_success"] else 1)

if __name__ == "__main__":
    main()