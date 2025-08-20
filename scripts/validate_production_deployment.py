#!/usr/bin/env python3
"""
Production Deployment Validation Script for Mako

This script validates that the production deployment package is working correctly
on a clean Ubuntu 24.04 system. It tests installation, configuration, model loading,
and basic functionality.
"""

import argparse
import json
import logging
import os
import platform
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('deployment_validation.log')
    ]
)
logger = logging.getLogger(__name__)

class ValidationError(Exception):
    """Custom exception for validation errors"""
    pass

class ProductionValidator:
    """Validates production deployment of Mako"""
    
    def __init__(self, wheel_path: Optional[str] = None, gpu_enabled: bool = False):
        self.wheel_path = wheel_path
        self.gpu_enabled = gpu_enabled
        self.test_results = []
        self.temp_dir = None
        self.install_dir = None
        
    def run_command(self, command: str, check: bool = True, timeout: int = 300) -> Tuple[int, str, str]:
        """Run a shell command and return exit code, stdout, stderr"""
        try:
            logger.info(f"Running command: {command}")
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False
            )
            
            if check and result.returncode != 0:
                logger.error(f"Command failed: {command}")
                logger.error(f"Exit code: {result.returncode}")
                logger.error(f"Stderr: {result.stderr}")
                raise ValidationError(f"Command failed: {command}")
                
            return result.returncode, result.stdout, result.stderr
            
        except subprocess.TimeoutExpired:
            logger.error(f"Command timed out: {command}")
            raise ValidationError(f"Command timed out: {command}")
        except Exception as e:
            logger.error(f"Error running command: {command} - {e}")
            raise ValidationError(f"Error running command: {command} - {e}")
    
    def add_test_result(self, test_name: str, passed: bool, message: str = "", duration: float = 0.0):
        """Add a test result to the results list"""
        result = {
            'test_name': test_name,
            'passed': passed,
            'message': message,
            'duration': duration,
            'timestamp': datetime.now().isoformat()
        }
        self.test_results.append(result)
        
        status = "PASS" if passed else "FAIL"
        logger.info(f"[{status}] {test_name}: {message}")
    
    def validate_system_requirements(self) -> bool:
        """Validate system requirements"""
        logger.info("=== Validating System Requirements ===")
        
        try:
            # Check OS version
            start_time = time.time()
            if not platform.system() == "Linux":
                self.add_test_result(
                    "OS Check", False, 
                    f"Expected Linux, got {platform.system()}", 
                    time.time() - start_time
                )
                return False
            
            # Check Ubuntu version
            try:
                with open('/etc/os-release', 'r') as f:
                    os_info = f.read()
                    if "Ubuntu" not in os_info:
                        self.add_test_result(
                            "Ubuntu Check", False, 
                            "Not running on Ubuntu", 
                            time.time() - start_time
                        )
                        return False
                    
                    if "24.04" in os_info:
                        ubuntu_version = "24.04 (recommended)"
                    elif "22.04" in os_info:
                        ubuntu_version = "22.04 (supported)"
                    else:
                        ubuntu_version = "Unknown version"
                        
            except FileNotFoundError:
                ubuntu_version = "Unknown"
            
            self.add_test_result(
                "OS Check", True, 
                f"Linux Ubuntu {ubuntu_version}", 
                time.time() - start_time
            )
            
            # Check Python version
            start_time = time.time()
            python_version = sys.version_info
            if python_version < (3, 11):
                self.add_test_result(
                    "Python Version", False, 
                    f"Python {python_version.major}.{python_version.minor} < 3.11", 
                    time.time() - start_time
                )
                return False
            
            self.add_test_result(
                "Python Version", True, 
                f"Python {python_version.major}.{python_version.minor}.{python_version.micro}", 
                time.time() - start_time
            )
            
            # Check available memory
            start_time = time.time()
            try:
                with open('/proc/meminfo', 'r') as f:
                    meminfo = f.read()
                    for line in meminfo.split('\n'):
                        if line.startswith('MemTotal:'):
                            mem_kb = int(line.split()[1])
                            mem_gb = mem_kb / 1024 / 1024
                            break
                    else:
                        mem_gb = 0
                
                if mem_gb < 16:
                    self.add_test_result(
                        "Memory Check", False, 
                        f"{mem_gb:.1f}GB < 16GB minimum", 
                        time.time() - start_time
                    )
                    return False
                
                self.add_test_result(
                    "Memory Check", True, 
                    f"{mem_gb:.1f}GB available", 
                    time.time() - start_time
                )
                
            except Exception as e:
                self.add_test_result(
                    "Memory Check", False, 
                    f"Could not check memory: {e}", 
                    time.time() - start_time
                )
                return False
            
            # Check disk space
            start_time = time.time()
            try:
                import shutil
                total, used, free = shutil.disk_usage('/')
                free_gb = free / (1024**3)
                
                if free_gb < 50:
                    self.add_test_result(
                        "Disk Space", False, 
                        f"{free_gb:.1f}GB < 50GB minimum", 
                        time.time() - start_time
                    )
                    return False
                
                self.add_test_result(
                    "Disk Space", True, 
                    f"{free_gb:.1f}GB available", 
                    time.time() - start_time
                )
                
            except Exception as e:
                self.add_test_result(
                    "Disk Space", False, 
                    f"Could not check disk space: {e}", 
                    time.time() - start_time
                )
                return False
            
            # Check GPU if enabled
            if self.gpu_enabled:
                start_time = time.time()
                exit_code, stdout, stderr = self.run_command("nvidia-smi", check=False)
                
                if exit_code == 0:
                    # Extract GPU info
                    gpu_info = "GPU detected"
                    for line in stdout.split('\n'):
                        if 'RTX' in line or 'GTX' in line or 'Tesla' in line:
                            gpu_info = line.strip()
                            break
                    
                    self.add_test_result(
                        "GPU Check", True, 
                        gpu_info, 
                        time.time() - start_time
                    )
                else:
                    self.add_test_result(
                        "GPU Check", False, 
                        "nvidia-smi not available or no GPU detected", 
                        time.time() - start_time
                    )
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"System requirements validation failed: {e}")
            return False
    
    def validate_system_dependencies(self) -> bool:
        """Validate system dependencies are installed"""
        logger.info("=== Validating System Dependencies ===")
        
        dependencies = [
            ("pulseaudio", "pulseaudio --version"),
            ("alsa-utils", "aplay --version"),
            ("portaudio", "pkg-config --exists portaudio-2.0"),
            ("build-essential", "gcc --version"),
            ("curl", "curl --version"),
        ]
        
        all_passed = True
        
        for dep_name, check_command in dependencies:
            start_time = time.time()
            exit_code, stdout, stderr = self.run_command(check_command, check=False)
            
            if exit_code == 0:
                version_info = stdout.split('\n')[0] if stdout else "installed"
                self.add_test_result(
                    f"Dependency: {dep_name}", True, 
                    version_info, 
                    time.time() - start_time
                )
            else:
                self.add_test_result(
                    f"Dependency: {dep_name}", False, 
                    f"Not installed or not working", 
                    time.time() - start_time
                )
                all_passed = False
        
        # Check PyQt6
        start_time = time.time()
        try:
            import PyQt6.QtWidgets
            self.add_test_result(
                "Dependency: PyQt6", True, 
                "PyQt6 available", 
                time.time() - start_time
            )
        except ImportError:
            self.add_test_result(
                "Dependency: PyQt6", False, 
                "PyQt6 not available", 
                time.time() - start_time
            )
            all_passed = False
        
        return all_passed
    
    def validate_uv_installation(self) -> bool:
        """Validate uv package manager installation"""
        logger.info("=== Validating uv Installation ===")
        
        start_time = time.time()
        exit_code, stdout, stderr = self.run_command("uv --version", check=False)
        
        if exit_code == 0:
            version = stdout.strip()
            self.add_test_result(
                "uv Installation", True, 
                f"uv {version}", 
                time.time() - start_time
            )
            
            # Test uv functionality
            start_time = time.time()
            exit_code, stdout, stderr = self.run_command("uv python list", check=False)
            
            if exit_code == 0:
                self.add_test_result(
                    "uv Functionality", True, 
                    "uv python command working", 
                    time.time() - start_time
                )
                return True
            else:
                self.add_test_result(
                    "uv Functionality", False, 
                    "uv python command failed", 
                    time.time() - start_time
                )
                return False
        else:
            self.add_test_result(
                "uv Installation", False, 
                "uv not installed or not working", 
                time.time() - start_time
            )
            return False
    
    def validate_package_installation(self) -> bool:
        """Validate Mako package installation"""
        logger.info("=== Validating Package Installation ===")
        
        # Create temporary installation directory
        self.temp_dir = tempfile.mkdtemp(prefix="mako_test_")
        self.install_dir = os.path.join(self.temp_dir, "mako_install")
        os.makedirs(self.install_dir)
        
        logger.info(f"Using temporary directory: {self.temp_dir}")
        
        try:
            # Create virtual environment and install packages using uv
            start_time = time.time()
            
            # Create a minimal pyproject.toml for the test environment
            test_pyproject = os.path.join(self.install_dir, "pyproject.toml")
            with open(test_pyproject, 'w') as f:
                f.write("""[project]
name = "mako-test"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "PyYAML>=6.0",
    "sounddevice>=0.4.6",
    "librosa>=0.10.0",
    "PyQt6>=6.5.0",
]
""")
            
            # Initialize uv project
            exit_code, stdout, stderr = self.run_command(
                f"cd {self.install_dir} && uv init --no-readme --python 3.11"
            )
            
            if exit_code != 0:
                self.add_test_result(
                    "Virtual Environment", False, 
                    "Failed to initialize uv project", 
                    time.time() - start_time
                )
                return False
            
            # Install PyTorch using uv
            if self.gpu_enabled:
                torch_command = f"cd {self.install_dir} && uv add torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118"
            else:
                torch_command = f"cd {self.install_dir} && uv add torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu"
            
            exit_code, stdout, stderr = self.run_command(torch_command, timeout=600)
            
            if exit_code == 0:
                self.add_test_result(
                    "PyTorch Installation", True, 
                    f"PyTorch installed ({'GPU' if self.gpu_enabled else 'CPU'} version)", 
                    time.time() - start_time
                )
            else:
                self.add_test_result(
                    "PyTorch Installation", False, 
                    "Failed to install PyTorch", 
                    time.time() - start_time
                )
                return False
            
            # Install Mako package using uv
            start_time = time.time()
            if self.wheel_path and os.path.exists(self.wheel_path):
                install_command = f"cd {self.install_dir} && uv add {os.path.abspath(self.wheel_path)}"
                package_source = f"wheel: {self.wheel_path}"
            else:
                # Install from current directory if available
                if os.path.exists("pyproject.toml"):
                    install_command = f"cd {self.install_dir} && uv add {os.getcwd()}"
                    package_source = "source directory"
                else:
                    # Try to install from PyPI (if published)
                    install_command = f"cd {self.install_dir} && uv add mako"
                    package_source = "PyPI"
            
            exit_code, stdout, stderr = self.run_command(install_command, timeout=600)
            
            if exit_code == 0:
                self.add_test_result(
                    "Mako Installation", True, 
                    f"Mako installed from {package_source}", 
                    time.time() - start_time
                )
            else:
                self.add_test_result(
                    "Mako Installation", False, 
                    f"Failed to install Mako from {package_source}", 
                    time.time() - start_time
                )
                return False
            
            # Set up Python path for uv run
            venv_python = f"cd {self.install_dir} && uv run python"
            
            # Test basic imports
            start_time = time.time()
            test_imports = [
                "import torch; print(f'PyTorch: {torch.__version__}')",
                "import transformers; print(f'Transformers: {transformers.__version__}')",
                "import PyQt6.QtWidgets; print('PyQt6: OK')",
                "import sounddevice; print('SoundDevice: OK')",
                "import librosa; print('Librosa: OK')",
            ]
            
            for import_test in test_imports:
                exit_code, stdout, stderr = self.run_command(
                    f"{venv_python} -c \"{import_test}\"", 
                    check=False
                )
                
                if exit_code != 0:
                    self.add_test_result(
                        "Package Imports", False, 
                        f"Import failed: {import_test}", 
                        time.time() - start_time
                    )
                    return False
            
            self.add_test_result(
                "Package Imports", True, 
                "All required packages imported successfully", 
                time.time() - start_time
            )
            
            # Test Mako module import
            start_time = time.time()
            exit_code, stdout, stderr = self.run_command(
                f"cd {os.getcwd()} && {venv_python} -c \"import src.main; print('Mako module import: OK')\"", 
                check=False
            )
            
            if exit_code == 0:
                self.add_test_result(
                    "Mako Module Import", True, 
                    "Mako module imported successfully", 
                    time.time() - start_time
                )
            else:
                self.add_test_result(
                    "Mako Module Import", False, 
                    f"Failed to import Mako module: {stderr}", 
                    time.time() - start_time
                )
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Package installation validation failed: {e}")
            return False
    
    def validate_configuration(self) -> bool:
        """Validate configuration system"""
        logger.info("=== Validating Configuration ===")
        
        try:
            venv_python = f"cd {self.install_dir} && uv run python"
            
            # Test configuration loading
            start_time = time.time()
            config_test = """
import sys
sys.path.insert(0, '.')
from src.config.manager import ConfigurationManager

try:
    config_manager = ConfigurationManager()
    print('Configuration manager created successfully')
    
    # Test basic configuration access
    config = config_manager.get_config()
    print(f'Configuration loaded with {len(config.__dict__)} sections')
    
    # Test configuration validation
    config_manager.validate_config()
    print('Configuration validation passed')
    
except Exception as e:
    print(f'Configuration test failed: {e}')
    sys.exit(1)
"""
            
            # Write test script
            test_script = os.path.join(self.temp_dir, "config_test.py")
            with open(test_script, 'w') as f:
                f.write(config_test)
            
            exit_code, stdout, stderr = self.run_command(
                f"cd {os.getcwd()} && {venv_python} {test_script}", 
                check=False
            )
            
            if exit_code == 0:
                self.add_test_result(
                    "Configuration System", True, 
                    "Configuration system working", 
                    time.time() - start_time
                )
                return True
            else:
                self.add_test_result(
                    "Configuration System", False, 
                    f"Configuration system failed: {stderr}", 
                    time.time() - start_time
                )
                return False
                
        except Exception as e:
            logger.error(f"Configuration validation failed: {e}")
            return False
    
    def validate_audio_system(self) -> bool:
        """Validate audio system functionality"""
        logger.info("=== Validating Audio System ===")
        
        try:
            # Check audio devices
            start_time = time.time()
            exit_code, stdout, stderr = self.run_command("aplay -l", check=False)
            
            if exit_code == 0 and "card" in stdout:
                device_count = stdout.count("card")
                self.add_test_result(
                    "Audio Devices", True, 
                    f"{device_count} audio device(s) detected", 
                    time.time() - start_time
                )
            else:
                self.add_test_result(
                    "Audio Devices", False, 
                    "No audio devices detected", 
                    time.time() - start_time
                )
                return False
            
            # Check PulseAudio
            start_time = time.time()
            exit_code, stdout, stderr = self.run_command("pulseaudio --check", check=False)
            
            if exit_code == 0:
                self.add_test_result(
                    "PulseAudio", True, 
                    "PulseAudio running", 
                    time.time() - start_time
                )
            else:
                # Try to start PulseAudio
                self.run_command("pulseaudio --start", check=False)
                time.sleep(2)
                
                exit_code, stdout, stderr = self.run_command("pulseaudio --check", check=False)
                if exit_code == 0:
                    self.add_test_result(
                        "PulseAudio", True, 
                        "PulseAudio started successfully", 
                        time.time() - start_time
                    )
                else:
                    self.add_test_result(
                        "PulseAudio", False, 
                        "PulseAudio not working", 
                        time.time() - start_time
                    )
                    return False
            
            # Test audio capture capability
            start_time = time.time()
            venv_python = f"cd {self.install_dir} && uv run python"
            
            audio_test = """
import sounddevice as sd
import numpy as np

try:
    # List audio devices
    devices = sd.query_devices()
    print(f'Found {len(devices)} audio devices')
    
    # Test recording capability
    sample_rate = 16000
    duration = 0.1  # 100ms test
    
    # Record a short sample
    audio_data = sd.rec(int(duration * sample_rate), samplerate=sample_rate, channels=1)
    sd.wait()
    
    print(f'Audio recording test successful: {audio_data.shape}')
    
except Exception as e:
    print(f'Audio test failed: {e}')
    import sys
    sys.exit(1)
"""
            
            test_script = os.path.join(self.temp_dir, "audio_test.py")
            with open(test_script, 'w') as f:
                f.write(audio_test)
            
            exit_code, stdout, stderr = self.run_command(
                f"{venv_python} {test_script}", 
                check=False,
                timeout=30
            )
            
            if exit_code == 0:
                self.add_test_result(
                    "Audio Capture", True, 
                    "Audio capture working", 
                    time.time() - start_time
                )
            else:
                self.add_test_result(
                    "Audio Capture", False, 
                    f"Audio capture failed: {stderr}", 
                    time.time() - start_time
                )
                # Don't return False here as audio might not be available in CI
            
            return True
            
        except Exception as e:
            logger.error(f"Audio system validation failed: {e}")
            return False
    
    def validate_model_system(self) -> bool:
        """Validate model loading and management system"""
        logger.info("=== Validating Model System ===")
        
        try:
            venv_python = f"cd {self.install_dir} && uv run python"
            
            # Test model manager
            start_time = time.time()
            model_test = """
import sys
sys.path.insert(0, '.')
from src.models.manager import ModelManager
from src.config.manager import ConfigurationManager

try:
    config_manager = ConfigurationManager()
    config = config_manager.get_config()
    
    model_manager = ModelManager(config)
    print('Model manager created successfully')
    
    # Test model cache directory creation
    cache_dir = model_manager.cache_dir
    print(f'Model cache directory: {cache_dir}')
    
    # Test model registry
    registry = model_manager.get_model_registry()
    print(f'Model registry loaded with {len(registry)} entries')
    
except Exception as e:
    print(f'Model system test failed: {e}')
    sys.exit(1)
"""
            
            test_script = os.path.join(self.temp_dir, "model_test.py")
            with open(test_script, 'w') as f:
                f.write(model_test)
            
            exit_code, stdout, stderr = self.run_command(
                f"cd {os.getcwd()} && {venv_python} {test_script}", 
                check=False
            )
            
            if exit_code == 0:
                self.add_test_result(
                    "Model System", True, 
                    "Model management system working", 
                    time.time() - start_time
                )
            else:
                self.add_test_result(
                    "Model System", False, 
                    f"Model system failed: {stderr}", 
                    time.time() - start_time
                )
                return False
            
            # Test GPU availability for models if enabled
            if self.gpu_enabled:
                start_time = time.time()
                gpu_test = """
import torch
import sys

try:
    if torch.cuda.is_available():
        device_count = torch.cuda.device_count()
        device_name = torch.cuda.get_device_name(0)
        print(f'CUDA available: {device_count} device(s)')
        print(f'Primary device: {device_name}')
        
        # Test GPU memory
        torch.cuda.empty_cache()
        memory_allocated = torch.cuda.memory_allocated(0)
        memory_cached = torch.cuda.memory_reserved(0)
        print(f'GPU memory - Allocated: {memory_allocated}, Cached: {memory_cached}')
        
    else:
        print('CUDA not available')
        sys.exit(1)
        
except Exception as e:
    print(f'GPU test failed: {e}')
    sys.exit(1)
"""
                
                test_script = os.path.join(self.temp_dir, "gpu_test.py")
                with open(test_script, 'w') as f:
                    f.write(gpu_test)
                
                exit_code, stdout, stderr = self.run_command(
                    f"{venv_python} {test_script}", 
                    check=False
                )
                
                if exit_code == 0:
                    self.add_test_result(
                        "GPU Support", True, 
                        "GPU support working for models", 
                        time.time() - start_time
                    )
                else:
                    self.add_test_result(
                        "GPU Support", False, 
                        f"GPU support failed: {stderr}", 
                        time.time() - start_time
                    )
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Model system validation failed: {e}")
            return False
    
    def validate_gui_system(self) -> bool:
        """Validate GUI system (basic test without display)"""
        logger.info("=== Validating GUI System ===")
        
        try:
            venv_python = f"cd {self.install_dir} && uv run python"
            
            # Test GUI imports and basic functionality
            start_time = time.time()
            gui_test = """
import sys
import os

# Set up headless mode
os.environ['QT_QPA_PLATFORM'] = 'offscreen'

try:
    from PyQt6.QtWidgets import QApplication, QMainWindow, QLabel
    from PyQt6.QtCore import QTimer
    
    # Create application
    app = QApplication(sys.argv)
    
    # Test basic widget creation
    window = QMainWindow()
    label = QLabel("Test")
    window.setCentralWidget(label)
    
    print('GUI components created successfully')
    
    # Test application event loop (briefly)
    timer = QTimer()
    timer.timeout.connect(app.quit)
    timer.start(100)  # Quit after 100ms
    
    app.exec()
    print('GUI event loop test completed')
    
except Exception as e:
    print(f'GUI test failed: {e}')
    sys.exit(1)
"""
            
            test_script = os.path.join(self.temp_dir, "gui_test.py")
            with open(test_script, 'w') as f:
                f.write(gui_test)
            
            exit_code, stdout, stderr = self.run_command(
                f"{venv_python} {test_script}", 
                check=False,
                timeout=30
            )
            
            if exit_code == 0:
                self.add_test_result(
                    "GUI System", True, 
                    "GUI system working (headless mode)", 
                    time.time() - start_time
                )
                return True
            else:
                self.add_test_result(
                    "GUI System", False, 
                    f"GUI system failed: {stderr}", 
                    time.time() - start_time
                )
                return False
                
        except Exception as e:
            logger.error(f"GUI system validation failed: {e}")
            return False
    
    def validate_integration(self) -> bool:
        """Validate end-to-end integration"""
        logger.info("=== Validating Integration ===")
        
        try:
            venv_python = f"cd {self.install_dir} && uv run python"
            
            # Test application startup (dry run)
            start_time = time.time()
            integration_test = """
import sys
import os
sys.path.insert(0, '.')

# Set up headless mode
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ['MAKO_HEADLESS'] = '1'

try:
    from src.config.manager import ConfigurationManager
    from src.models.manager import ModelManager
    from src.audio.processor import AudioProcessor
    from src.asr.manager import ASRManager
    from src.mt.manager import MTManager
    
    print('All core modules imported successfully')
    
    # Test configuration
    config_manager = ConfigurationManager()
    config = config_manager.get_config()
    print('Configuration loaded')
    
    # Test model manager
    model_manager = ModelManager(config)
    print('Model manager initialized')
    
    # Test audio processor (without actual audio)
    audio_processor = AudioProcessor(config)
    print('Audio processor initialized')
    
    # Test ASR manager
    asr_manager = ASRManager(config, model_manager)
    print('ASR manager initialized')
    
    # Test MT manager
    mt_manager = MTManager(config, model_manager)
    print('MT manager initialized')
    
    print('Integration test completed successfully')
    
except Exception as e:
    print(f'Integration test failed: {e}')
    import traceback
    traceback.print_exc()
    sys.exit(1)
"""
            
            test_script = os.path.join(self.temp_dir, "integration_test.py")
            with open(test_script, 'w') as f:
                f.write(integration_test)
            
            exit_code, stdout, stderr = self.run_command(
                f"cd {os.getcwd()} && {venv_python} {test_script}", 
                check=False,
                timeout=60
            )
            
            if exit_code == 0:
                self.add_test_result(
                    "Integration Test", True, 
                    "Core integration working", 
                    time.time() - start_time
                )
                return True
            else:
                self.add_test_result(
                    "Integration Test", False, 
                    f"Integration test failed: {stderr}", 
                    time.time() - start_time
                )
                return False
                
        except Exception as e:
            logger.error(f"Integration validation failed: {e}")
            return False
    
    def cleanup(self):
        """Clean up temporary files"""
        if self.temp_dir and os.path.exists(self.temp_dir):
            try:
                import shutil
                shutil.rmtree(self.temp_dir)
                logger.info(f"Cleaned up temporary directory: {self.temp_dir}")
            except Exception as e:
                logger.warning(f"Failed to clean up temporary directory: {e}")
    
    def generate_report(self) -> Dict:
        """Generate validation report"""
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results if result['passed'])
        failed_tests = total_tests - passed_tests
        
        report = {
            'validation_date': datetime.now().isoformat(),
            'system_info': {
                'platform': platform.platform(),
                'python_version': sys.version,
                'gpu_enabled': self.gpu_enabled,
                'wheel_path': self.wheel_path
            },
            'summary': {
                'total_tests': total_tests,
                'passed_tests': passed_tests,
                'failed_tests': failed_tests,
                'success_rate': (passed_tests / total_tests * 100) if total_tests > 0 else 0
            },
            'test_results': self.test_results
        }
        
        return report
    
    def run_validation(self) -> bool:
        """Run complete validation suite"""
        logger.info("Starting Mako Production Deployment Validation")
        logger.info("=" * 60)
        
        try:
            # Run validation steps
            steps = [
                ("System Requirements", self.validate_system_requirements),
                ("System Dependencies", self.validate_system_dependencies),
                ("uv Installation", self.validate_uv_installation),
                ("Package Installation", self.validate_package_installation),
                ("Configuration", self.validate_configuration),
                ("Audio System", self.validate_audio_system),
                ("Model System", self.validate_model_system),
                ("GUI System", self.validate_gui_system),
                ("Integration", self.validate_integration),
            ]
            
            overall_success = True
            
            for step_name, step_function in steps:
                logger.info(f"\n--- {step_name} ---")
                try:
                    success = step_function()
                    if not success:
                        overall_success = False
                        logger.error(f"{step_name} validation failed")
                except Exception as e:
                    logger.error(f"{step_name} validation error: {e}")
                    overall_success = False
            
            # Generate and save report
            report = self.generate_report()
            
            report_file = "production_deployment_validation_report.json"
            with open(report_file, 'w') as f:
                json.dump(report, f, indent=2)
            
            logger.info(f"\nValidation report saved to: {report_file}")
            
            # Print summary
            logger.info("\n" + "=" * 60)
            logger.info("VALIDATION SUMMARY")
            logger.info("=" * 60)
            logger.info(f"Total tests: {report['summary']['total_tests']}")
            logger.info(f"Passed: {report['summary']['passed_tests']}")
            logger.info(f"Failed: {report['summary']['failed_tests']}")
            logger.info(f"Success rate: {report['summary']['success_rate']:.1f}%")
            
            if overall_success:
                logger.info("\n🎉 All validations passed! Production deployment is ready.")
            else:
                logger.error("\n❌ Some validations failed. Please check the issues above.")
            
            return overall_success
            
        except Exception as e:
            logger.error(f"Validation suite failed: {e}")
            return False
        finally:
            self.cleanup()

def main():
    """Main function"""
    parser = argparse.ArgumentParser(
        description="Validate Mako production deployment package"
    )
    parser.add_argument(
        "--wheel", 
        help="Path to wheel file to test"
    )
    parser.add_argument(
        "--gpu", 
        action="store_true", 
        help="Enable GPU testing"
    )
    parser.add_argument(
        "--verbose", 
        action="store_true", 
        help="Enable verbose logging"
    )
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Create validator
    validator = ProductionValidator(
        wheel_path=args.wheel,
        gpu_enabled=args.gpu
    )
    
    # Run validation
    success = validator.run_validation()
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()