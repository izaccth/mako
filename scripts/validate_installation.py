#!/usr/bin/env python3
"""
Comprehensive Installation Validation Script for Mako
Tests all aspects of the installation on Ubuntu 24.04 LTS
"""

import os
import sys
import subprocess
import json
import yaml
import tempfile
import shutil
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import argparse
from dataclasses import dataclass
from datetime import datetime

@dataclass
class ValidationResult:
    """Result of a validation test"""
    name: str
    passed: bool
    message: str
    details: Optional[str] = None
    critical: bool = False

class InstallationValidator:
    """Comprehensive installation validator for Mako"""
    
    def __init__(self, verbose: bool = False):
        self.verbose = verbose
        self.results: List[ValidationResult] = []
        self.project_root = Path(__file__).parent.parent
        
    def log(self, message: str, level: str = "INFO"):
        """Log message with timestamp"""
        if self.verbose or level in ["ERROR", "WARNING"]:
            timestamp = datetime.now().strftime("%H:%M:%S")
            print(f"[{timestamp}] {level}: {message}")
    
    def run_command(self, cmd: List[str], capture_output: bool = True, timeout: int = 30) -> Tuple[bool, str, str]:
        """Run command and return success, stdout, stderr"""
        try:
            self.log(f"Running: {' '.join(cmd)}")
            result = subprocess.run(
                cmd, 
                capture_output=capture_output, 
                text=True, 
                timeout=timeout,
                cwd=self.project_root
            )
            return result.returncode == 0, result.stdout, result.stderr
        except subprocess.TimeoutExpired:
            return False, "", f"Command timed out after {timeout}s"
        except Exception as e:
            return False, "", str(e)
    
    def add_result(self, name: str, passed: bool, message: str, details: str = None, critical: bool = False):
        """Add validation result"""
        result = ValidationResult(name, passed, message, details, critical)
        self.results.append(result)
        
        status = "✓" if passed else "✗"
        level = "ERROR" if not passed and critical else "INFO"
        self.log(f"{status} {name}: {message}", level)
        
        if details and self.verbose:
            self.log(f"  Details: {details}")
    
    def validate_system_requirements(self):
        """Validate system requirements"""
        self.log("=== System Requirements Validation ===")
        
        # Check OS version
        try:
            with open('/etc/os-release', 'r') as f:
                os_info = f.read()
            
            if 'Ubuntu 24.04' in os_info:
                self.add_result("OS Version", True, "Ubuntu 24.04 LTS detected")
            elif 'Ubuntu' in os_info:
                self.add_result("OS Version", True, "Ubuntu detected (not 24.04)", 
                              "Recommended: Ubuntu 24.04 LTS")
            else:
                self.add_result("OS Version", False, "Non-Ubuntu OS detected", 
                              "This may cause compatibility issues", critical=True)
        except Exception as e:
            self.add_result("OS Version", False, "Could not detect OS version", str(e))
        
        # Check Python version
        success, stdout, stderr = self.run_command([sys.executable, "--version"])
        if success:
            version = stdout.strip()
            if "Python 3.11" in version or "Python 3.12" in version:
                self.add_result("Python Version", True, f"{version} detected")
            else:
                self.add_result("Python Version", False, f"Unsupported Python version: {version}",
                              "Required: Python 3.11+", critical=True)
        else:
            self.add_result("Python Version", False, "Could not check Python version", stderr)
        
        # Check memory
        try:
            with open('/proc/meminfo', 'r') as f:
                meminfo = f.read()
            
            for line in meminfo.split('\n'):
                if line.startswith('MemTotal:'):
                    mem_kb = int(line.split()[1])
                    mem_gb = mem_kb / (1024 * 1024)
                    
                    if mem_gb >= 32:
                        self.add_result("Memory", True, f"{mem_gb:.1f}GB RAM (Excellent)")
                    elif mem_gb >= 16:
                        self.add_result("Memory", True, f"{mem_gb:.1f}GB RAM (Good)")
                    elif mem_gb >= 8:
                        self.add_result("Memory", True, f"{mem_gb:.1f}GB RAM (Minimum)", 
                                      "Consider upgrading for better performance")
                    else:
                        self.add_result("Memory", False, f"{mem_gb:.1f}GB RAM (Insufficient)",
                                      "Minimum 8GB required", critical=True)
                    break
        except Exception as e:
            self.add_result("Memory", False, "Could not check memory", str(e))
        
        # Check disk space
        try:
            statvfs = os.statvfs(str(self.project_root))
            free_bytes = statvfs.f_frsize * statvfs.f_bavail
            free_gb = free_bytes / (1024**3)
            
            if free_gb >= 20:
                self.add_result("Disk Space", True, f"{free_gb:.1f}GB free (Good)")
            elif free_gb >= 10:
                self.add_result("Disk Space", True, f"{free_gb:.1f}GB free (Minimum)")
            else:
                self.add_result("Disk Space", False, f"{free_gb:.1f}GB free (Insufficient)",
                              "Minimum 10GB required", critical=True)
        except Exception as e:
            self.add_result("Disk Space", False, "Could not check disk space", str(e))
    
    def validate_system_dependencies(self):
        """Validate system dependencies"""
        self.log("=== System Dependencies Validation ===")
        
        dependencies = [
            ("git", "Git version control", True),
            ("curl", "HTTP client", True),
            ("gcc", "C compiler", True),
            ("make", "Build tool", True),
            ("pulseaudio", "Audio system", True),
            ("aplay", "ALSA audio player", True),
            ("arecord", "ALSA audio recorder", True),
            ("nvidia-smi", "NVIDIA GPU driver", False),
            ("nvcc", "CUDA compiler", False),
        ]
        
        for cmd, desc, required in dependencies:
            success, stdout, stderr = self.run_command(["which", cmd])
            if success:
                # Get version if possible
                version_success, version_out, _ = self.run_command([cmd, "--version"])
                version_info = version_out.split('\n')[0] if version_success else "Unknown version"
                self.add_result(f"Dependency: {desc}", True, f"{cmd} found", version_info)
            else:
                self.add_result(f"Dependency: {desc}", not required, 
                              f"{cmd} not found", 
                              f"Install with: sudo apt install {cmd}" if required else "Optional dependency",
                              critical=required)
        
        # Check PyQt6 system packages
        success, stdout, stderr = self.run_command([
            sys.executable, "-c", "import PyQt6.QtWidgets; print('PyQt6 OK')"
        ])
        if success:
            self.add_result("PyQt6 System Package", True, "PyQt6 available")
        else:
            self.add_result("PyQt6 System Package", False, "PyQt6 not available",
                          "Install with: sudo apt install python3-pyqt6", critical=True)
        
        # Check audio system
        success, stdout, stderr = self.run_command(["pulseaudio", "--check"])
        if success:
            self.add_result("Audio System", True, "PulseAudio running")
        else:
            # Try to start PulseAudio
            start_success, _, _ = self.run_command(["pulseaudio", "--start"])
            if start_success:
                self.add_result("Audio System", True, "PulseAudio started")
            else:
                self.add_result("Audio System", False, "PulseAudio not working",
                              "Audio functionality may not work", critical=True)
    
    def validate_uv_installation(self):
        """Validate uv package manager"""
        self.log("=== uv Package Manager Validation ===")
        
        # Check if uv is installed
        success, stdout, stderr = self.run_command(["uv", "--version"])
        if success:
            version = stdout.strip()
            self.add_result("uv Installation", True, f"uv {version} found")
            
            # Test uv functionality
            success, stdout, stderr = self.run_command(["uv", "python", "list"])
            if success:
                self.add_result("uv Python Management", True, "uv can manage Python versions")
                
                # Check if Python 3.11 is available
                if "3.11" in stdout:
                    self.add_result("uv Python 3.11", True, "Python 3.11 available via uv")
                else:
                    self.add_result("uv Python 3.11", False, "Python 3.11 not installed via uv",
                                  "Run: uv python install 3.11")
            else:
                self.add_result("uv Python Management", False, "uv Python management not working", stderr)
        else:
            self.add_result("uv Installation", False, "uv not found",
                          "Install with: curl -LsSf https://astral.sh/uv/install.sh | sh", critical=True)
    
    def validate_project_structure(self):
        """Validate project structure"""
        self.log("=== Project Structure Validation ===")
        
        required_files = [
            ("pyproject.toml", "Project configuration"),
            ("README.md", "Project documentation"),
            ("src/__init__.py", "Source package"),
            ("src/main.py", "Main application"),
            ("tests/__init__.py", "Test package"),
            ("setup_dev_env.sh", "Development setup script"),
        ]
        
        for file_path, description in required_files:
            full_path = self.project_root / file_path
            if full_path.exists():
                self.add_result(f"File: {description}", True, f"{file_path} exists")
            else:
                self.add_result(f"File: {description}", False, f"{file_path} missing", critical=True)
        
        # Check directory structure
        required_dirs = [
            ("src", "Source code"),
            ("tests", "Test code"),
            ("config", "Configuration"),
            ("docs", "Documentation"),
            ("scripts", "Utility scripts"),
        ]
        
        for dir_path, description in required_dirs:
            full_path = self.project_root / dir_path
            if full_path.is_dir():
                file_count = len(list(full_path.rglob("*")))
                self.add_result(f"Directory: {description}", True, 
                              f"{dir_path}/ exists ({file_count} files)")
            else:
                self.add_result(f"Directory: {description}", False, f"{dir_path}/ missing")
    
    def validate_virtual_environment(self):
        """Validate virtual environment"""
        self.log("=== Virtual Environment Validation ===")
        
        venv_path = self.project_root / ".venv"
        if venv_path.exists():
            self.add_result("Virtual Environment", True, ".venv directory exists")
            
            # Check Python executable
            python_exe = venv_path / "bin" / "python"
            if python_exe.exists():
                self.add_result("Virtual Environment Python", True, "Python executable found")
                
                # Test virtual environment activation
                success, stdout, stderr = self.run_command([str(python_exe), "--version"])
                if success:
                    version = stdout.strip()
                    self.add_result("Virtual Environment Version", True, f"Python {version}")
                else:
                    self.add_result("Virtual Environment Version", False, "Cannot run Python", stderr)
            else:
                self.add_result("Virtual Environment Python", False, "Python executable missing")
        else:
            self.add_result("Virtual Environment", False, ".venv directory missing",
                          "Run: uv venv")
    
    def validate_dependencies(self):
        """Validate Python dependencies"""
        self.log("=== Python Dependencies Validation ===")
        
        # Test uv sync
        success, stdout, stderr = self.run_command(["uv", "sync", "--dry-run"])
        if success:
            self.add_result("Dependency Resolution", True, "uv can resolve dependencies")
        else:
            self.add_result("Dependency Resolution", False, "Dependency resolution failed", stderr)
        
        # Test critical imports
        critical_imports = [
            ("torch", "PyTorch machine learning library"),
            ("transformers", "Hugging Face transformers"),
            ("PyQt6.QtWidgets", "GUI framework"),
            ("sounddevice", "Audio input/output"),
            ("librosa", "Audio processing"),
            ("yaml", "YAML configuration"),
            ("requests", "HTTP requests"),
        ]
        
        for module, description in critical_imports:
            success, stdout, stderr = self.run_command([
                "uv", "run", "python", "-c", f"import {module}; print('{module} OK')"
            ])
            if success:
                self.add_result(f"Import: {description}", True, f"{module} importable")
            else:
                self.add_result(f"Import: {description}", False, f"Cannot import {module}", 
                              stderr, critical=True)
    
    def validate_configuration(self):
        """Validate configuration files"""
        self.log("=== Configuration Validation ===")
        
        # Check configuration templates
        config_files = [
            ("config/config.yaml.template", "Main configuration template"),
            ("config/examples/development.yaml", "Development configuration"),
            ("config/examples/production.yaml", "Production configuration"),
            ("config/examples/cpu-only.yaml", "CPU-only configuration"),
        ]
        
        for config_path, description in config_files:
            full_path = self.project_root / config_path
            if full_path.exists():
                try:
                    with open(full_path, 'r') as f:
                        config_data = yaml.safe_load(f)
                    
                    # Basic validation
                    required_sections = ['audio', 'asr', 'mt', 'system']
                    missing_sections = [s for s in required_sections if s not in config_data]
                    
                    if not missing_sections:
                        self.add_result(f"Config: {description}", True, "Valid YAML with required sections")
                    else:
                        self.add_result(f"Config: {description}", False, 
                                      f"Missing sections: {missing_sections}")
                        
                except yaml.YAMLError as e:
                    self.add_result(f"Config: {description}", False, "Invalid YAML", str(e))
                except Exception as e:
                    self.add_result(f"Config: {description}", False, "Cannot read file", str(e))
            else:
                self.add_result(f"Config: {description}", False, f"{config_path} missing")
    
    def validate_scripts(self):
        """Validate setup and utility scripts"""
        self.log("=== Scripts Validation ===")
        
        scripts = [
            ("setup_dev_env.sh", "Development environment setup"),
            ("setup_production.sh", "Production setup"),
            ("scripts/test_installation.sh", "Installation testing"),
            ("scripts/setup_models.sh", "Model setup"),
        ]
        
        for script_path, description in scripts:
            full_path = self.project_root / script_path
            if full_path.exists():
                if os.access(full_path, os.X_OK):
                    self.add_result(f"Script: {description}", True, f"{script_path} executable")
                else:
                    self.add_result(f"Script: {description}", False, f"{script_path} not executable",
                                  f"Run: chmod +x {script_path}")
            else:
                self.add_result(f"Script: {description}", False, f"{script_path} missing")
    
    def validate_application_startup(self):
        """Validate application can start"""
        self.log("=== Application Startup Validation ===")
        
        # Test basic import
        success, stdout, stderr = self.run_command([
            "uv", "run", "python", "-c", "from src import main; print('Import successful')"
        ])
        if success:
            self.add_result("Application Import", True, "Main application module importable")
        else:
            self.add_result("Application Import", False, "Cannot import main application", 
                          stderr, critical=True)
        
        # Test configuration loading
        success, stdout, stderr = self.run_command([
            "uv", "run", "python", "-c", 
            "from src.config.manager import ConfigurationManager; cm = ConfigurationManager(); print('Config OK')"
        ])
        if success:
            self.add_result("Configuration Loading", True, "Configuration system working")
        else:
            self.add_result("Configuration Loading", False, "Configuration system failed", stderr)
        
        # Test audio system
        success, stdout, stderr = self.run_command([
            "uv", "run", "python", "-c", 
            "import sounddevice as sd; devices = sd.query_devices(); print(f'Audio devices: {len(devices)}')"
        ])
        if success:
            device_count = stdout.strip().split(':')[-1].strip() if ':' in stdout else "Unknown"
            self.add_result("Audio System Test", True, f"Audio system accessible ({device_count} devices)")
        else:
            self.add_result("Audio System Test", False, "Audio system not accessible", stderr)
    
    def validate_tests(self):
        """Validate test suite"""
        self.log("=== Test Suite Validation ===")
        
        # Check if pytest is available
        success, stdout, stderr = self.run_command(["uv", "run", "pytest", "--version"])
        if success:
            version = stdout.strip()
            self.add_result("Test Framework", True, f"pytest available: {version}")
            
            # Run a quick test
            success, stdout, stderr = self.run_command([
                "uv", "run", "pytest", "tests/", "-v", "--tb=short", "-x"
            ], timeout=60)
            
            if success:
                # Count test results
                lines = stdout.split('\n')
                passed_count = sum(1 for line in lines if ' PASSED' in line)
                failed_count = sum(1 for line in lines if ' FAILED' in line)
                
                if failed_count == 0:
                    self.add_result("Test Suite", True, f"All tests passed ({passed_count} tests)")
                else:
                    self.add_result("Test Suite", False, 
                                  f"{failed_count} tests failed, {passed_count} passed", stderr)
            else:
                self.add_result("Test Suite", False, "Test suite execution failed", stderr)
        else:
            self.add_result("Test Framework", False, "pytest not available", stderr)
    
    def generate_report(self) -> Dict:
        """Generate validation report"""
        passed = sum(1 for r in self.results if r.passed)
        failed = sum(1 for r in self.results if not r.passed)
        critical_failed = sum(1 for r in self.results if not r.passed and r.critical)
        
        report = {
            "timestamp": datetime.now().isoformat(),
            "summary": {
                "total_tests": len(self.results),
                "passed": passed,
                "failed": failed,
                "critical_failed": critical_failed,
                "success_rate": (passed / len(self.results)) * 100 if self.results else 0
            },
            "system_info": {
                "python_version": sys.version,
                "platform": sys.platform,
                "project_root": str(self.project_root)
            },
            "results": [
                {
                    "name": r.name,
                    "passed": r.passed,
                    "message": r.message,
                    "details": r.details,
                    "critical": r.critical
                }
                for r in self.results
            ]
        }
        
        return report
    
    def run_validation(self, skip_tests: bool = False):
        """Run complete validation"""
        self.log("Starting Mako Installation Validation")
        self.log(f"Project root: {self.project_root}")
        
        try:
            self.validate_system_requirements()
            self.validate_system_dependencies()
            self.validate_uv_installation()
            self.validate_project_structure()
            self.validate_virtual_environment()
            self.validate_dependencies()
            self.validate_configuration()
            self.validate_scripts()
            self.validate_application_startup()
            
            if not skip_tests:
                self.validate_tests()
            
        except KeyboardInterrupt:
            self.log("Validation interrupted by user", "WARNING")
        except Exception as e:
            self.log(f"Validation error: {e}", "ERROR")
        
        return self.generate_report()

def main():
    parser = argparse.ArgumentParser(description="Validate Mako installation")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    parser.add_argument("--skip-tests", action="store_true", help="Skip test suite validation")
    parser.add_argument("--output", "-o", help="Output report to file")
    parser.add_argument("--format", choices=["json", "yaml"], default="json", help="Report format")
    
    args = parser.parse_args()
    
    validator = InstallationValidator(verbose=args.verbose)
    report = validator.run_validation(skip_tests=args.skip_tests)
    
    # Print summary
    print("\n" + "="*60)
    print("VALIDATION SUMMARY")
    print("="*60)
    print(f"Total tests: {report['summary']['total_tests']}")
    print(f"Passed: {report['summary']['passed']}")
    print(f"Failed: {report['summary']['failed']}")
    print(f"Critical failures: {report['summary']['critical_failed']}")
    print(f"Success rate: {report['summary']['success_rate']:.1f}%")
    
    if report['summary']['critical_failed'] > 0:
        print("\n❌ CRITICAL ISSUES FOUND - Installation may not work properly")
        for result in report['results']:
            if not result['passed'] and result['critical']:
                print(f"  • {result['name']}: {result['message']}")
    elif report['summary']['failed'] > 0:
        print("\n⚠️  Some non-critical issues found")
    else:
        print("\n✅ All validations passed!")
    
    # Save report
    if args.output:
        with open(args.output, 'w') as f:
            if args.format == "yaml":
                yaml.dump(report, f, default_flow_style=False)
            else:
                json.dump(report, f, indent=2)
        print(f"\nDetailed report saved to: {args.output}")
    
    # Exit with appropriate code
    sys.exit(1 if report['summary']['critical_failed'] > 0 else 0)

if __name__ == "__main__":
    main()