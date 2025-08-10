#!/usr/bin/env python3
"""Production deployment validation script for real-time interpretation system."""

import os
import sys
import subprocess
import json
import time
import logging
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class ValidationResult:
    """Result of a validation check."""
    name: str
    passed: bool
    message: str
    details: Dict[str, Any] = field(default_factory=dict)
    execution_time_ms: float = 0.0


@dataclass
class DeploymentReport:
    """Complete deployment validation report."""
    timestamp: datetime
    system_info: Dict[str, Any]
    validation_results: List[ValidationResult]
    overall_success: bool
    total_execution_time_ms: float
    recommendations: List[str] = field(default_factory=list)


class ProductionValidator:
    """Validates production deployment of the interpretation system."""
    
    def __init__(self, verbose: bool = False):
        """Initialize the validator."""
        self.verbose = verbose
        self.logger = self._setup_logging()
        self.validation_results: List[ValidationResult] = []
        self.start_time = time.time()
        
    def _setup_logging(self) -> logging.Logger:
        """Setup logging configuration."""
        logging.basicConfig(
            level=logging.INFO if self.verbose else logging.WARNING,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        return logging.getLogger(__name__)
    
    def validate_deployment(self) -> DeploymentReport:
        """Run complete deployment validation."""
        self.logger.info("Starting production deployment validation...")
        
        # Collect system information
        system_info = self._collect_system_info()
        
        # Run all validation checks
        self._validate_system_requirements()
        self._validate_python_environment()
        self._validate_dependencies()
        self._validate_project_structure()
        self._validate_configuration()
        self._validate_model_setup()
        self._validate_audio_system()
        self._validate_gpu_setup()
        self._validate_performance_requirements()
        self._validate_security_settings()
        
        # Generate report
        total_time = (time.time() - self.start_time) * 1000
        overall_success = all(result.passed for result in self.validation_results)
        
        report = DeploymentReport(
            timestamp=datetime.now(),
            system_info=system_info,
            validation_results=self.validation_results,
            overall_success=overall_success,
            total_execution_time_ms=total_time,
            recommendations=self._generate_recommendations()
        )
        
        return report    

    def _collect_system_info(self) -> Dict[str, Any]:
        """Collect system information."""
        try:
            import platform
            import psutil
            
            info = {
                "os": platform.system(),
                "os_version": platform.version(),
                "architecture": platform.architecture()[0],
                "python_version": platform.python_version(),
                "cpu_count": psutil.cpu_count(),
                "memory_total_gb": psutil.virtual_memory().total / (1024**3),
                "disk_free_gb": psutil.disk_usage('/').free / (1024**3),
                "hostname": platform.node()
            }
            
            # Try to get GPU info
            try:
                result = subprocess.run(['nvidia-smi', '--query-gpu=name,memory.total', '--format=csv,noheader,nounits'], 
                                      capture_output=True, text=True, timeout=10)
                if result.returncode == 0:
                    gpu_lines = result.stdout.strip().split('\n')
                    info["gpu_info"] = [line.strip() for line in gpu_lines if line.strip()]
                else:
                    info["gpu_info"] = ["No NVIDIA GPU detected"]
            except (subprocess.TimeoutExpired, FileNotFoundError):
                info["gpu_info"] = ["GPU detection failed"]
            
            return info
            
        except Exception as e:
            self.logger.error(f"Failed to collect system info: {e}")
            return {"error": str(e)}
    
    def _validate_system_requirements(self) -> None:
        """Validate system requirements."""
        start_time = time.time()
        
        try:
            import platform
            import psutil
            
            # Check OS
            os_name = platform.system()
            if os_name != "Linux":
                self._add_result("system_os", False, f"Unsupported OS: {os_name}. Ubuntu 24.04 recommended.")
            else:
                # Try to get Ubuntu version
                try:
                    with open('/etc/os-release', 'r') as f:
                        os_info = f.read()
                    if "Ubuntu" in os_info and "24.04" in os_info:
                        self._add_result("system_os", True, "Ubuntu 24.04 detected")
                    else:
                        self._add_result("system_os", True, f"Linux detected: {os_info.split('PRETTY_NAME=')[1].split('\\n')[0] if 'PRETTY_NAME=' in os_info else 'Unknown'}")
                except:
                    self._add_result("system_os", True, "Linux detected")
            
            # Check memory
            memory_gb = psutil.virtual_memory().total / (1024**3)
            if memory_gb < 16:
                self._add_result("system_memory", False, f"Insufficient memory: {memory_gb:.1f}GB. 32GB recommended.")
            elif memory_gb < 32:
                self._add_result("system_memory", True, f"Adequate memory: {memory_gb:.1f}GB. 32GB recommended for optimal performance.")
            else:
                self._add_result("system_memory", True, f"Excellent memory: {memory_gb:.1f}GB")
            
            # Check CPU
            cpu_count = psutil.cpu_count()
            if cpu_count < 4:
                self._add_result("system_cpu", False, f"Insufficient CPU cores: {cpu_count}. 8+ cores recommended.")
            elif cpu_count < 8:
                self._add_result("system_cpu", True, f"Adequate CPU cores: {cpu_count}. 8+ cores recommended for optimal performance.")
            else:
                self._add_result("system_cpu", True, f"Excellent CPU cores: {cpu_count}")
            
            # Check disk space
            disk_free_gb = psutil.disk_usage('/').free / (1024**3)
            if disk_free_gb < 10:
                self._add_result("system_disk", False, f"Insufficient disk space: {disk_free_gb:.1f}GB. 20GB+ recommended.")
            elif disk_free_gb < 20:
                self._add_result("system_disk", True, f"Adequate disk space: {disk_free_gb:.1f}GB. 20GB+ recommended.")
            else:
                self._add_result("system_disk", True, f"Excellent disk space: {disk_free_gb:.1f}GB")
                
        except Exception as e:
            self._add_result("system_requirements", False, f"System validation failed: {e}")
        
        self._update_execution_time("system_requirements", start_time)
    
    def _validate_python_environment(self) -> None:
        """Validate Python environment."""
        start_time = time.time()
        
        try:
            import sys
            
            # Check Python version
            version = sys.version_info
            if version.major != 3 or version.minor < 11:
                self._add_result("python_version", False, f"Python {version.major}.{version.minor} detected. Python 3.11+ required.")
            else:
                self._add_result("python_version", True, f"Python {version.major}.{version.minor}.{version.micro} detected")
            
            # Check if uv is available
            try:
                result = subprocess.run(['uv', '--version'], capture_output=True, text=True, timeout=10)
                if result.returncode == 0:
                    uv_version = result.stdout.strip()
                    self._add_result("uv_available", True, f"uv detected: {uv_version}")
                else:
                    self._add_result("uv_available", False, "uv not available. Install with: curl -LsSf https://astral.sh/uv/install.sh | sh")
            except (subprocess.TimeoutExpired, FileNotFoundError):
                self._add_result("uv_available", False, "uv not found. Install with: curl -LsSf https://astral.sh/uv/install.sh | sh")
            
            # Check virtual environment
            if hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix):
                self._add_result("virtual_env", True, "Virtual environment detected")
            else:
                self._add_result("virtual_env", False, "No virtual environment detected. Use 'uv venv' to create one.")
                
        except Exception as e:
            self._add_result("python_environment", False, f"Python environment validation failed: {e}")
        
        self._update_execution_time("python_environment", start_time)
    
    def _validate_dependencies(self) -> None:
        """Validate Python dependencies."""
        start_time = time.time()
        
        required_packages = [
            "torch", "transformers", "accelerate", "faster-whisper",
            "PyQt6", "sounddevice", "librosa", "psutil", "GPUtil",
            "numpy", "scipy"
        ]
        
        missing_packages = []
        installed_packages = []
        
        for package in required_packages:
            try:
                __import__(package.replace("-", "_"))
                installed_packages.append(package)
            except ImportError:
                missing_packages.append(package)
        
        if missing_packages:
            self._add_result("dependencies", False, 
                           f"Missing packages: {', '.join(missing_packages)}. Install with: uv add {' '.join(missing_packages)}")
        else:
            self._add_result("dependencies", True, f"All required packages installed: {', '.join(installed_packages)}")
        
        self._update_execution_time("dependencies", start_time)
    
    def _validate_project_structure(self) -> None:
        """Validate project structure."""
        start_time = time.time()
        
        required_files = [
            "pyproject.toml", "uv.lock", "README.md",
            "src/__init__.py", "src/main.py", "src/app_orchestrator.py",
            "src/asr/__init__.py", "src/mt/__init__.py", "src/audio/__init__.py",
            "src/gui/__init__.py", "src/config/__init__.py", "src/models/__init__.py"
        ]
        
        required_dirs = [
            "src", "tests", "scripts", ".kiro/specs"
        ]
        
        missing_files = []
        missing_dirs = []
        
        for file_path in required_files:
            if not Path(file_path).exists():
                missing_files.append(file_path)
        
        for dir_path in required_dirs:
            if not Path(dir_path).is_dir():
                missing_dirs.append(dir_path)
        
        if missing_files or missing_dirs:
            message = []
            if missing_files:
                message.append(f"Missing files: {', '.join(missing_files)}")
            if missing_dirs:
                message.append(f"Missing directories: {', '.join(missing_dirs)}")
            self._add_result("project_structure", False, "; ".join(message))
        else:
            self._add_result("project_structure", True, "All required files and directories present")
        
        self._update_execution_time("project_structure", start_time)
    
    def _validate_configuration(self) -> None:
        """Validate configuration files."""
        start_time = time.time()
        
        try:
            # Check pyproject.toml
            if Path("pyproject.toml").exists():
                with open("pyproject.toml", "r") as f:
                    content = f.read()
                    if "realtime-interpretation" in content and "dependencies" in content:
                        self._add_result("pyproject_toml", True, "pyproject.toml is properly configured")
                    else:
                        self._add_result("pyproject_toml", False, "pyproject.toml missing required configuration")
            else:
                self._add_result("pyproject_toml", False, "pyproject.toml not found")
            
            # Check uv.lock
            if Path("uv.lock").exists():
                self._add_result("uv_lock", True, "uv.lock file present")
            else:
                self._add_result("uv_lock", False, "uv.lock not found. Run 'uv sync' to generate.")
            
            # Check for configuration directory
            if Path("src/config").is_dir():
                config_files = list(Path("src/config").glob("*.py"))
                if len(config_files) >= 3:  # Expect at least a few config files
                    self._add_result("config_files", True, f"Configuration files present: {len(config_files)} files")
                else:
                    self._add_result("config_files", False, "Insufficient configuration files")
            else:
                self._add_result("config_files", False, "Configuration directory not found")
                
        except Exception as e:
            self._add_result("configuration", False, f"Configuration validation failed: {e}")
        
        self._update_execution_time("configuration", start_time)
    
    def _add_result(self, name: str, passed: bool, message: str, details: Optional[Dict[str, Any]] = None) -> None:
        """Add a validation result."""
        result = ValidationResult(
            name=name,
            passed=passed,
            message=message,
            details=details or {}
        )
        self.validation_results.append(result)
        
        if self.verbose:
            status = "PASS" if passed else "FAIL"
            self.logger.info(f"[{status}] {name}: {message}")
    
    def _update_execution_time(self, name: str, start_time: float) -> None:
        """Update execution time for the last result with matching name."""
        execution_time = (time.time() - start_time) * 1000
        for result in reversed(self.validation_results):
            if result.name.startswith(name):
                result.execution_time_ms = execution_time
                break  
  
    def _validate_model_setup(self) -> None:
        """Validate model setup and availability."""
        start_time = time.time()
        
        try:
            # Check if models directory exists
            models_cache = Path.home() / ".cache" / "interpretation_models"
            if models_cache.exists():
                self._add_result("models_cache", True, f"Models cache directory exists: {models_cache}")
                
                # Check for ASR models
                asr_dir = models_cache / "asr"
                if asr_dir.exists():
                    asr_models = list(asr_dir.glob("*/"))
                    if asr_models:
                        self._add_result("asr_models", True, f"ASR models found: {len(asr_models)} models")
                    else:
                        self._add_result("asr_models", False, "No ASR models found. Run model setup script.")
                else:
                    self._add_result("asr_models", False, "ASR models directory not found")
                
                # Check for MT models
                mt_dir = models_cache / "mt"
                if mt_dir.exists():
                    mt_models = list(mt_dir.glob("*/"))
                    if mt_models:
                        self._add_result("mt_models", True, f"MT models found: {len(mt_models)} models")
                    else:
                        self._add_result("mt_models", False, "No MT models found. Run model setup script.")
                else:
                    self._add_result("mt_models", False, "MT models directory not found")
            else:
                self._add_result("models_cache", False, "Models cache directory not found. Run 'python scripts/setup_models.py'")
            
            # Test model loading (basic import test)
            try:
                from transformers import AutoTokenizer
                self._add_result("transformers_import", True, "Transformers library can be imported")
            except ImportError as e:
                self._add_result("transformers_import", False, f"Cannot import transformers: {e}")
                
        except Exception as e:
            self._add_result("model_setup", False, f"Model setup validation failed: {e}")
        
        self._update_execution_time("model_setup", start_time)
    
    def _validate_audio_system(self) -> None:
        """Validate audio system setup."""
        start_time = time.time()
        
        try:
            # Check PortAudio
            try:
                import sounddevice as sd
                devices = sd.query_devices()
                input_devices = [d for d in devices if d['max_input_channels'] > 0]
                
                if input_devices:
                    self._add_result("audio_input", True, f"Audio input devices available: {len(input_devices)}")
                else:
                    self._add_result("audio_input", False, "No audio input devices found")
                    
                # Test default device
                try:
                    default_device = sd.query_devices(kind='input')
                    self._add_result("audio_default", True, f"Default input device: {default_device['name']}")
                except Exception as e:
                    self._add_result("audio_default", False, f"No default input device: {e}")
                    
            except ImportError:
                self._add_result("sounddevice", False, "sounddevice not available. Install with: uv add sounddevice")
            
            # Check ALSA/PulseAudio
            try:
                result = subprocess.run(['pulseaudio', '--check'], capture_output=True, timeout=5)
                if result.returncode == 0:
                    self._add_result("pulseaudio", True, "PulseAudio is running")
                else:
                    self._add_result("pulseaudio", False, "PulseAudio not running")
            except (subprocess.TimeoutExpired, FileNotFoundError):
                self._add_result("pulseaudio", False, "PulseAudio not found")
                
        except Exception as e:
            self._add_result("audio_system", False, f"Audio system validation failed: {e}")
        
        self._update_execution_time("audio_system", start_time)
    
    def _validate_gpu_setup(self) -> None:
        """Validate GPU setup for acceleration."""
        start_time = time.time()
        
        try:
            # Check NVIDIA driver
            try:
                result = subprocess.run(['nvidia-smi'], capture_output=True, text=True, timeout=10)
                if result.returncode == 0:
                    self._add_result("nvidia_driver", True, "NVIDIA driver installed and working")
                    
                    # Parse GPU info
                    lines = result.stdout.split('\n')
                    gpu_lines = [line for line in lines if 'MiB' in line and 'GPU' not in line]
                    if gpu_lines:
                        self._add_result("gpu_memory", True, f"GPU memory info available: {len(gpu_lines)} GPU(s)")
                else:
                    self._add_result("nvidia_driver", False, "nvidia-smi failed")
            except (subprocess.TimeoutExpired, FileNotFoundError):
                self._add_result("nvidia_driver", False, "NVIDIA driver not found")
            
            # Check CUDA
            try:
                import torch
                if torch.cuda.is_available():
                    cuda_version = torch.version.cuda
                    gpu_count = torch.cuda.device_count()
                    gpu_name = torch.cuda.get_device_name(0) if gpu_count > 0 else "Unknown"
                    
                    self._add_result("cuda_pytorch", True, 
                                   f"CUDA available: v{cuda_version}, {gpu_count} GPU(s), Primary: {gpu_name}")
                else:
                    self._add_result("cuda_pytorch", False, "CUDA not available in PyTorch")
            except ImportError:
                self._add_result("cuda_pytorch", False, "PyTorch not available")
                
        except Exception as e:
            self._add_result("gpu_setup", False, f"GPU setup validation failed: {e}")
        
        self._update_execution_time("gpu_setup", start_time)
    
    def _validate_performance_requirements(self) -> None:
        """Validate performance requirements."""
        start_time = time.time()
        
        try:
            # Test basic import performance
            import_start = time.time()
            try:
                import torch
                import transformers
                import sounddevice
                import_time = (time.time() - import_start) * 1000
                
                if import_time < 5000:  # Less than 5 seconds
                    self._add_result("import_performance", True, f"Fast imports: {import_time:.0f}ms")
                else:
                    self._add_result("import_performance", False, f"Slow imports: {import_time:.0f}ms")
            except ImportError as e:
                self._add_result("import_performance", False, f"Import failed: {e}")
            
            # Test memory allocation
            try:
                import psutil
                process = psutil.Process()
                memory_before = process.memory_info().rss / 1024 / 1024  # MB
                
                # Allocate some memory
                test_data = [0] * 1000000  # 1M integers
                memory_after = process.memory_info().rss / 1024 / 1024  # MB
                memory_used = memory_after - memory_before
                
                del test_data  # Clean up
                
                if memory_used < 100:  # Less than 100MB for test allocation
                    self._add_result("memory_allocation", True, f"Memory allocation efficient: {memory_used:.1f}MB")
                else:
                    self._add_result("memory_allocation", False, f"Memory allocation inefficient: {memory_used:.1f}MB")
                    
            except Exception as e:
                self._add_result("memory_allocation", False, f"Memory test failed: {e}")
                
        except Exception as e:
            self._add_result("performance_requirements", False, f"Performance validation failed: {e}")
        
        self._update_execution_time("performance_requirements", start_time)
    
    def _validate_security_settings(self) -> None:
        """Validate security settings."""
        start_time = time.time()
        
        try:
            # Check file permissions
            sensitive_files = ["pyproject.toml", "uv.lock"]
            for file_path in sensitive_files:
                if Path(file_path).exists():
                    stat = Path(file_path).stat()
                    # Check if file is readable by others
                    if stat.st_mode & 0o044:  # Others can read
                        self._add_result(f"permissions_{file_path}", True, f"{file_path} has appropriate permissions")
                    else:
                        self._add_result(f"permissions_{file_path}", False, f"{file_path} has restrictive permissions")
            
            # Check for sensitive data in config
            config_files = list(Path("src/config").glob("*.py")) if Path("src/config").exists() else []
            sensitive_patterns = ["password", "secret", "key", "token"]
            
            found_sensitive = False
            for config_file in config_files:
                try:
                    with open(config_file, 'r') as f:
                        content = f.read().lower()
                        for pattern in sensitive_patterns:
                            if pattern in content and "=" in content:
                                found_sensitive = True
                                break
                except:
                    continue
            
            if found_sensitive:
                self._add_result("sensitive_data", False, "Potential sensitive data found in config files")
            else:
                self._add_result("sensitive_data", True, "No obvious sensitive data in config files")
                
        except Exception as e:
            self._add_result("security_settings", False, f"Security validation failed: {e}")
        
        self._update_execution_time("security_settings", start_time)
    
    def _generate_recommendations(self) -> List[str]:
        """Generate recommendations based on validation results."""
        recommendations = []
        
        failed_results = [r for r in self.validation_results if not r.passed]
        
        if failed_results:
            recommendations.append("Address the following failed validations:")
            for result in failed_results:
                recommendations.append(f"  - {result.name}: {result.message}")
        
        # Add general recommendations
        recommendations.extend([
            "",
            "General recommendations for production deployment:",
            "1. Ensure all system requirements are met (32GB RAM, 8+ CPU cores, 20GB+ disk)",
            "2. Install and configure NVIDIA drivers for GPU acceleration",
            "3. Run model setup script to download required models",
            "4. Test audio input/output devices before deployment",
            "5. Configure monitoring and logging for production use",
            "6. Set up backup and recovery procedures",
            "7. Implement proper security measures and access controls",
            "8. Test the complete system with real audio input",
            "9. Monitor resource usage during operation",
            "10. Keep dependencies updated and secure"
        ])
        
        return recommendations


def main():
    """Main entry point for the validation script."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Validate production deployment")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    parser.add_argument("--output", "-o", help="Output report to JSON file")
    parser.add_argument("--format", choices=["json", "text"], default="text", help="Output format")
    
    args = parser.parse_args()
    
    # Run validation
    validator = ProductionValidator(verbose=args.verbose)
    report = validator.validate_deployment()
    
    # Output results
    if args.format == "json":
        report_dict = {
            "timestamp": report.timestamp.isoformat(),
            "system_info": report.system_info,
            "validation_results": [
                {
                    "name": r.name,
                    "passed": r.passed,
                    "message": r.message,
                    "details": r.details,
                    "execution_time_ms": r.execution_time_ms
                }
                for r in report.validation_results
            ],
            "overall_success": report.overall_success,
            "total_execution_time_ms": report.total_execution_time_ms,
            "recommendations": report.recommendations
        }
        
        if args.output:
            with open(args.output, 'w') as f:
                json.dump(report_dict, f, indent=2)
            print(f"Report saved to {args.output}")
        else:
            print(json.dumps(report_dict, indent=2))
    else:
        # Text format
        print("=" * 80)
        print("PRODUCTION DEPLOYMENT VALIDATION REPORT")
        print("=" * 80)
        print(f"Timestamp: {report.timestamp}")
        print(f"Overall Status: {'PASS' if report.overall_success else 'FAIL'}")
        print(f"Total Execution Time: {report.total_execution_time_ms:.0f}ms")
        print()
        
        print("SYSTEM INFORMATION:")
        print("-" * 40)
        for key, value in report.system_info.items():
            if isinstance(value, list):
                print(f"{key}: {', '.join(map(str, value))}")
            else:
                print(f"{key}: {value}")
        print()
        
        print("VALIDATION RESULTS:")
        print("-" * 40)
        passed_count = sum(1 for r in report.validation_results if r.passed)
        total_count = len(report.validation_results)
        print(f"Passed: {passed_count}/{total_count}")
        print()
        
        for result in report.validation_results:
            status = "PASS" if result.passed else "FAIL"
            print(f"[{status}] {result.name}: {result.message}")
            if result.execution_time_ms > 0:
                print(f"        Execution time: {result.execution_time_ms:.0f}ms")
        print()
        
        if report.recommendations:
            print("RECOMMENDATIONS:")
            print("-" * 40)
            for rec in report.recommendations:
                print(rec)
        
        if args.output:
            with open(args.output, 'w') as f:
                f.write(f"Production Deployment Validation Report\n")
                f.write(f"Generated: {report.timestamp}\n")
                f.write(f"Overall Status: {'PASS' if report.overall_success else 'FAIL'}\n\n")
                
                f.write("Validation Results:\n")
                for result in report.validation_results:
                    status = "PASS" if result.passed else "FAIL"
                    f.write(f"[{status}] {result.name}: {result.message}\n")
                
                f.write("\nRecommendations:\n")
                for rec in report.recommendations:
                    f.write(f"{rec}\n")
            
            print(f"\nReport saved to {args.output}")
    
    # Exit with appropriate code
    sys.exit(0 if report.overall_success else 1)


if __name__ == "__main__":
    main()