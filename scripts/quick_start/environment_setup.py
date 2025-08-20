"""
Environment Setup Manager for Quick Start Deployment

Handles virtual environment creation, directory structure setup, and environment
variable configuration for Mako quick start installations.
"""

import os
import shutil
import subprocess
from dataclasses import dataclass
from typing import Dict, List, Optional, Callable, Any
from pathlib import Path

from .system_detector import SystemInfo
from .dependency_installer import DependencyInstaller, create_installer, InstallationError, InstallationProgress


@dataclass
class EnvironmentInfo:
    """Information about the created environment"""
    install_path: str
    venv_path: str
    config_path: str
    cache_path: str
    log_path: str
    python_executable: str
    environment_variables: Dict[str, str]
    success: bool = True
    error_message: Optional[str] = None


@dataclass
class DirectoryStructure:
    """Directory structure for Mako installation"""
    install_dir: str
    venv_dir: str
    config_dir: str
    cache_dir: str
    log_dir: str
    models_dir: str
    temp_dir: str
    
    def get_all_paths(self) -> List[str]:
        """Get all directory paths"""
        return [
            self.install_dir,
            self.venv_dir,
            self.config_dir,
            self.cache_dir,
            self.log_dir,
            self.models_dir,
            self.temp_dir
        ]


class EnvironmentSetupError(Exception):
    """Exception raised during environment setup"""
    pass


class EnvironmentSetup:
    """Manages virtual environment creation and directory structure setup"""
    
    def __init__(self, 
                 system_info: SystemInfo,
                 progress_callback: Optional[Callable[[InstallationProgress], None]] = None):
        self.system_info = system_info
        self.progress_callback = progress_callback
        self.installer = create_installer(system_info, progress_callback)
    
    def setup_environment(self, 
                         install_path: str,
                         python_version: str = "3.11") -> EnvironmentInfo:
        """Setup complete environment for Mako installation"""
        try:
            self._report_progress("Setting up environment", 0, 5)
            
            # Create directory structure
            directory_structure = self._create_directory_structure(install_path)
            self._report_progress("Directory structure created", 1, 5)
            
            # Create virtual environment
            venv_info = self._create_virtual_environment(
                directory_structure.venv_dir, 
                python_version
            )
            self._report_progress("Virtual environment created", 2, 5)
            
            # Setup environment variables
            env_vars = self._setup_environment_variables(directory_structure)
            self._report_progress("Environment variables configured", 3, 5)
            
            # Verify environment
            if not self._verify_environment(directory_structure, venv_info["python_executable"]):
                raise EnvironmentSetupError("Environment verification failed")
            self._report_progress("Environment verified", 4, 5)
            
            # Create environment info
            env_info = EnvironmentInfo(
                install_path=install_path,
                venv_path=directory_structure.venv_dir,
                config_path=directory_structure.config_dir,
                cache_path=directory_structure.cache_dir,
                log_path=directory_structure.log_dir,
                python_executable=venv_info["python_executable"],
                environment_variables=env_vars,
                success=True
            )
            
            self._report_progress("Environment setup completed", 5, 5)
            return env_info
            
        except Exception as e:
            error_msg = f"Environment setup failed: {str(e)}"
            return EnvironmentInfo(
                install_path=install_path,
                venv_path="",
                config_path="",
                cache_path="",
                log_path="",
                python_executable="",
                environment_variables={},
                success=False,
                error_message=error_msg
            )
    
    def create_directory_structure(self, install_path: str) -> DirectoryStructure:
        """Create directory structure for Mako installation"""
        return self._create_directory_structure(install_path)
    
    def create_virtual_environment(self, 
                                 venv_path: str,
                                 python_version: str = "3.11") -> Dict[str, Any]:
        """Create virtual environment using uv"""
        return self._create_virtual_environment(venv_path, python_version)
    
    def setup_environment_variables(self, directory_structure: DirectoryStructure) -> Dict[str, str]:
        """Setup environment variables for Mako"""
        return self._setup_environment_variables(directory_structure)
    
    def verify_environment(self, 
                          directory_structure: DirectoryStructure,
                          python_executable: str) -> bool:
        """Verify environment setup"""
        return self._verify_environment(directory_structure, python_executable)
    
    def cleanup_failed_setup(self, install_path: str) -> bool:
        """Cleanup failed environment setup"""
        try:
            if os.path.exists(install_path):
                shutil.rmtree(install_path)
            return True
        except Exception:
            return False
    
    def _create_directory_structure(self, install_path: str) -> DirectoryStructure:
        """Create directory structure for Mako installation"""
        install_path = os.path.abspath(install_path)
        
        directory_structure = DirectoryStructure(
            install_dir=install_path,
            venv_dir=os.path.join(install_path, "venv"),
            config_dir=os.path.join(install_path, "config"),
            cache_dir=os.path.join(install_path, "cache"),
            log_dir=os.path.join(install_path, "logs"),
            models_dir=os.path.join(install_path, "cache", "models"),
            temp_dir=os.path.join(install_path, "temp")
        )
        
        # Create all directories
        for directory in directory_structure.get_all_paths():
            try:
                os.makedirs(directory, exist_ok=True)
                
                # Set appropriate permissions
                if self.system_info.os_info.platform != "windows":
                    os.chmod(directory, 0o755)
                    
            except Exception as e:
                raise EnvironmentSetupError(f"Failed to create directory {directory}: {str(e)}")
        
        # Create subdirectories
        subdirs = [
            os.path.join(directory_structure.cache_dir, "asr"),
            os.path.join(directory_structure.cache_dir, "mt"),
            os.path.join(directory_structure.cache_dir, "audio"),
            os.path.join(directory_structure.config_dir, "examples"),
            os.path.join(directory_structure.log_dir, "archive")
        ]
        
        for subdir in subdirs:
            try:
                os.makedirs(subdir, exist_ok=True)
                if self.system_info.os_info.platform != "windows":
                    os.chmod(subdir, 0o755)
            except Exception as e:
                raise EnvironmentSetupError(f"Failed to create subdirectory {subdir}: {str(e)}")
        
        return directory_structure
    
    def _create_virtual_environment(self, 
                                  venv_path: str,
                                  python_version: str) -> Dict[str, Any]:
        """Create virtual environment using uv"""
        try:
            # Ensure uv is available
            if not shutil.which("uv"):
                if not self.installer.install_uv():
                    raise EnvironmentSetupError("Failed to install uv package manager")
            
            # Create virtual environment
            if not self.installer.create_venv(venv_path, python_version):
                raise EnvironmentSetupError("Failed to create virtual environment")
            
            # Determine Python executable path
            if self.system_info.os_info.platform == "windows":
                python_executable = os.path.join(venv_path, "Scripts", "python.exe")
                pip_executable = os.path.join(venv_path, "Scripts", "pip.exe")
            else:
                python_executable = os.path.join(venv_path, "bin", "python")
                pip_executable = os.path.join(venv_path, "bin", "pip")
            
            # Verify Python executable exists
            if not os.path.exists(python_executable):
                raise EnvironmentSetupError(f"Python executable not found at {python_executable}")
            
            # Test Python executable
            try:
                result = subprocess.run(
                    [python_executable, "--version"],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                if result.returncode != 0:
                    raise EnvironmentSetupError("Python executable test failed")
                
                python_version_output = result.stdout.strip()
                
            except subprocess.TimeoutExpired:
                raise EnvironmentSetupError("Python executable test timed out")
            except Exception as e:
                raise EnvironmentSetupError(f"Python executable test failed: {str(e)}")
            
            return {
                "venv_path": venv_path,
                "python_executable": python_executable,
                "pip_executable": pip_executable,
                "python_version": python_version_output,
                "success": True
            }
            
        except Exception as e:
            raise EnvironmentSetupError(f"Virtual environment creation failed: {str(e)}")
    
    def _setup_environment_variables(self, directory_structure: DirectoryStructure) -> Dict[str, str]:
        """Setup environment variables for Mako"""
        env_vars = {
            # Mako-specific paths
            "MAKO_INSTALL_DIR": directory_structure.install_dir,
            "MAKO_CONFIG_DIR": directory_structure.config_dir,
            "MAKO_CACHE_DIR": directory_structure.cache_dir,
            "MAKO_LOG_DIR": directory_structure.log_dir,
            "MAKO_MODELS_DIR": directory_structure.models_dir,
            "MAKO_TEMP_DIR": directory_structure.temp_dir,
            
            # Python environment
            "VIRTUAL_ENV": directory_structure.venv_dir,
            
            # Cache directories for various libraries
            "HF_HOME": os.path.join(directory_structure.cache_dir, "huggingface"),
            "TORCH_HOME": os.path.join(directory_structure.cache_dir, "torch"),
            "TRANSFORMERS_CACHE": os.path.join(directory_structure.cache_dir, "transformers"),
            
            # Audio settings
            "PULSE_RUNTIME_PATH": os.path.join(directory_structure.temp_dir, "pulse"),
            
            # Performance settings
            "OMP_NUM_THREADS": str(min(4, self.system_info.hardware_info.cpu_cores)),
            "MKL_NUM_THREADS": str(min(4, self.system_info.hardware_info.cpu_cores)),
            
            # GPU settings (if available)
            "CUDA_CACHE_PATH": os.path.join(directory_structure.cache_dir, "cuda") if self.system_info.hardware_info.gpu_available else "",
        }
        
        # Platform-specific environment variables
        if self.system_info.os_info.platform == "linux":
            env_vars.update({
                "LD_LIBRARY_PATH": f"{directory_structure.venv_dir}/lib:$LD_LIBRARY_PATH",
                "PKG_CONFIG_PATH": f"{directory_structure.venv_dir}/lib/pkgconfig:$PKG_CONFIG_PATH",
            })
        elif self.system_info.os_info.platform == "darwin":
            env_vars.update({
                "DYLD_LIBRARY_PATH": f"{directory_structure.venv_dir}/lib:$DYLD_LIBRARY_PATH",
            })
        
        # Create cache directories for environment variables
        cache_dirs = [
            env_vars["HF_HOME"],
            env_vars["TORCH_HOME"],
            env_vars["TRANSFORMERS_CACHE"],
        ]
        
        if env_vars["CUDA_CACHE_PATH"]:
            cache_dirs.append(env_vars["CUDA_CACHE_PATH"])
        
        for cache_dir in cache_dirs:
            if cache_dir:
                try:
                    os.makedirs(cache_dir, exist_ok=True)
                except Exception:
                    # Non-critical, continue
                    pass
        
        # Write environment file for easy sourcing
        env_file_path = os.path.join(directory_structure.install_dir, "mako_env.sh")
        try:
            with open(env_file_path, 'w') as f:
                f.write("#!/bin/bash\n")
                f.write("# Mako Environment Variables\n\n")
                
                for key, value in env_vars.items():
                    if value:  # Skip empty values
                        f.write(f'export {key}="{value}"\n')
                
                # Add virtual environment activation
                if self.system_info.os_info.platform != "windows":
                    f.write(f'\nsource "{directory_structure.venv_dir}/bin/activate"\n')
                else:
                    f.write(f'\n"{directory_structure.venv_dir}\\Scripts\\activate.bat"\n')
            
            # Make executable on Unix systems
            if self.system_info.os_info.platform != "windows":
                os.chmod(env_file_path, 0o755)
                
        except Exception:
            # Non-critical, continue
            pass
        
        return env_vars
    
    def _verify_environment(self, 
                           directory_structure: DirectoryStructure,
                           python_executable: str) -> bool:
        """Verify environment setup"""
        try:
            # Check all directories exist
            for directory in directory_structure.get_all_paths():
                if not os.path.exists(directory):
                    return False
                if not os.path.isdir(directory):
                    return False
            
            # Check Python executable
            if not os.path.exists(python_executable):
                return False
            
            # Test Python executable
            result = subprocess.run(
                [python_executable, "-c", "import sys; print(sys.version)"],
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode != 0:
                return False
            
            # Check Python version
            version_output = result.stdout.strip()
            if not ("3.11" in version_output or "3.12" in version_output):
                return False
            
            # Test pip availability
            pip_executable = python_executable.replace("python", "pip")
            if self.system_info.os_info.platform == "windows":
                pip_executable = pip_executable.replace("python.exe", "pip.exe")
            
            if os.path.exists(pip_executable):
                result = subprocess.run(
                    [pip_executable, "--version"],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                if result.returncode != 0:
                    return False
            
            # Check write permissions
            test_file = os.path.join(directory_structure.temp_dir, "test_write.txt")
            try:
                with open(test_file, 'w') as f:
                    f.write("test")
                os.remove(test_file)
            except Exception:
                return False
            
            return True
            
        except Exception:
            return False
    
    def _report_progress(self, step: str, completed: int, total: int):
        """Report progress to callback if available"""
        if self.progress_callback:
            progress = InstallationProgress(
                current_step=step,
                completed_steps=completed,
                total_steps=total,
                progress_percent=(completed / total * 100) if total > 0 else 0.0
            )
            self.progress_callback(progress)


# Convenience functions
def setup_mako_environment(
    install_path: str,
    system_info: SystemInfo,
    python_version: str = "3.11",
    progress_callback: Optional[Callable[[InstallationProgress], None]] = None
) -> EnvironmentInfo:
    """Setup complete Mako environment"""
    env_setup = EnvironmentSetup(system_info, progress_callback)
    return env_setup.setup_environment(install_path, python_version)


def create_mako_directories(install_path: str, system_info: SystemInfo) -> DirectoryStructure:
    """Create Mako directory structure"""
    env_setup = EnvironmentSetup(system_info)
    return env_setup.create_directory_structure(install_path)


def verify_mako_environment(
    install_path: str,
    system_info: SystemInfo
) -> bool:
    """Verify Mako environment setup"""
    try:
        env_setup = EnvironmentSetup(system_info)
        directory_structure = DirectoryStructure(
            install_dir=install_path,
            venv_dir=os.path.join(install_path, "venv"),
            config_dir=os.path.join(install_path, "config"),
            cache_dir=os.path.join(install_path, "cache"),
            log_dir=os.path.join(install_path, "logs"),
            models_dir=os.path.join(install_path, "cache", "models"),
            temp_dir=os.path.join(install_path, "temp")
        )
        
        python_executable = os.path.join(directory_structure.venv_dir, "bin", "python")
        if system_info.os_info.platform == "windows":
            python_executable = os.path.join(directory_structure.venv_dir, "Scripts", "python.exe")
        
        return env_setup.verify_environment(directory_structure, python_executable)
        
    except Exception:
        return False