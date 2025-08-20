"""
Dependency Installer Framework for Quick Start Deployment

Handles installation of system dependencies, Python environment setup,
and package management across different platforms.
"""

import subprocess
import shutil
import os
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Dict, Optional, Callable, Any
from pathlib import Path

from .system_detector import OSInfo, SystemInfo


@dataclass
class InstallationResult:
    """Result of a dependency installation operation"""
    success: bool
    command: str
    stdout: str
    stderr: str
    return_code: int
    duration_seconds: float
    error_message: Optional[str] = None


@dataclass
class InstallationProgress:
    """Progress information for installation operations"""
    current_step: str
    completed_steps: int
    total_steps: int
    current_package: Optional[str] = None
    progress_percent: float = 0.0


class InstallationError(Exception):
    """Exception raised during dependency installation"""
    
    def __init__(self, message: str, result: Optional[InstallationResult] = None):
        super().__init__(message)
        self.result = result


class DependencyInstaller(ABC):
    """Abstract base class for dependency installers"""
    
    def __init__(self, os_info: OSInfo, progress_callback: Optional[Callable[[InstallationProgress], None]] = None):
        self.os_info = os_info
        self.progress_callback = progress_callback
        self._installation_log: List[InstallationResult] = []
        self._retry_count = 3
        self._retry_delay = 2.0
    
    @abstractmethod
    def get_system_packages(self) -> List[str]:
        """Get list of required system packages"""
        pass
    
    @abstractmethod
    def install_system_packages(self, packages: List[str]) -> bool:
        """Install system packages"""
        pass
    
    @abstractmethod
    def update_package_cache(self) -> bool:
        """Update package manager cache"""
        pass
    
    def install_uv(self) -> bool:
        """Install uv package manager"""
        if shutil.which("uv"):
            self._report_progress("uv already installed", 0, 1)
            return True
        
        self._report_progress("Installing uv package manager", 0, 1)
        
        try:
            # Use the official uv installer
            result = self._run_command([
                "curl", "-LsSf", "https://astral.sh/uv/install.sh"
            ], pipe_to_shell=True)
            
            if result.success:
                # Verify installation
                if shutil.which("uv"):
                    self._report_progress("uv installation completed", 1, 1)
                    return True
                else:
                    # Try adding to PATH
                    uv_path = os.path.expanduser("~/.cargo/bin/uv")
                    if os.path.exists(uv_path):
                        os.environ["PATH"] = f"{os.path.dirname(uv_path)}:{os.environ.get('PATH', '')}"
                        self._report_progress("uv installation completed", 1, 1)
                        return True
            
            raise InstallationError("Failed to install uv", result)
            
        except Exception as e:
            raise InstallationError(f"Error installing uv: {str(e)}")
    
    def setup_python(self, version: str = "3.11") -> bool:
        """Setup Python environment using uv"""
        self._report_progress(f"Setting up Python {version}", 0, 2)
        
        try:
            # Check if uv is available
            if not shutil.which("uv"):
                raise InstallationError("uv is not available for Python setup")
            
            # Install Python version if not available
            result = self._run_command(["uv", "python", "install", version])
            if not result.success:
                # Try without patch version
                major_minor = ".".join(version.split(".")[:2])
                result = self._run_command(["uv", "python", "install", major_minor])
                if not result.success:
                    raise InstallationError(f"Failed to install Python {version}", result)
            
            self._report_progress(f"Python {version} setup completed", 2, 2)
            return True
            
        except Exception as e:
            raise InstallationError(f"Error setting up Python: {str(e)}")
    
    def create_venv(self, path: str, python_version: str = "3.11") -> bool:
        """Create virtual environment using uv"""
        self._report_progress(f"Creating virtual environment at {path}", 0, 1)
        
        try:
            if not shutil.which("uv"):
                raise InstallationError("uv is not available for virtual environment creation")
            
            # Create virtual environment
            result = self._run_command([
                "uv", "venv", path, "--python", python_version
            ])
            
            if not result.success:
                raise InstallationError(f"Failed to create virtual environment", result)
            
            # Verify virtual environment
            venv_python = os.path.join(path, "bin", "python")
            if os.name == "nt":  # Windows
                venv_python = os.path.join(path, "Scripts", "python.exe")
            
            if not os.path.exists(venv_python):
                raise InstallationError("Virtual environment creation failed - python executable not found")
            
            self._report_progress("Virtual environment created successfully", 1, 1)
            return True
            
        except Exception as e:
            raise InstallationError(f"Error creating virtual environment: {str(e)}")
    
    def install_packages(self, requirements: List[str], venv_path: Optional[str] = None) -> bool:
        """Install Python packages using uv"""
        if not requirements:
            return True
        
        self._report_progress(f"Installing {len(requirements)} Python packages", 0, len(requirements))
        
        try:
            if not shutil.which("uv"):
                raise InstallationError("uv is not available for package installation")
            
            # Prepare command
            cmd = ["uv", "pip", "install"]
            if venv_path:
                cmd.extend(["--python", os.path.join(venv_path, "bin", "python")])
            
            # Install packages in batches to show progress
            batch_size = 5
            for i in range(0, len(requirements), batch_size):
                batch = requirements[i:i + batch_size]
                batch_cmd = cmd + batch
                
                self._report_progress(
                    f"Installing packages: {', '.join(batch)}", 
                    i, 
                    len(requirements),
                    current_package=batch[0] if batch else None
                )
                
                result = self._run_command(batch_cmd)
                if not result.success:
                    raise InstallationError(f"Failed to install packages: {', '.join(batch)}", result)
            
            self._report_progress("Package installation completed", len(requirements), len(requirements))
            return True
            
        except Exception as e:
            raise InstallationError(f"Error installing packages: {str(e)}")
    
    def verify_installation(self) -> bool:
        """Verify that installation was successful"""
        self._report_progress("Verifying installation", 0, 3)
        
        try:
            # Check uv
            if not shutil.which("uv"):
                return False
            
            self._report_progress("uv verified", 1, 3)
            
            # Check Python
            result = self._run_command(["uv", "python", "--version"])
            if not result.success:
                return False
            
            self._report_progress("Python verified", 2, 3)
            
            # Check system packages (platform-specific)
            if not self._verify_system_packages():
                return False
            
            self._report_progress("Installation verification completed", 3, 3)
            return True
            
        except Exception:
            return False
    
    def get_installation_log(self) -> List[InstallationResult]:
        """Get log of all installation operations"""
        return self._installation_log.copy()
    
    def _run_command(
        self, 
        command: List[str], 
        timeout: int = 300,
        pipe_to_shell: bool = False
    ) -> InstallationResult:
        """Run a command with retry logic and logging"""
        start_time = time.time()
        
        for attempt in range(self._retry_count):
            try:
                if pipe_to_shell and len(command) == 1:
                    # Special case for piped commands like curl | sh
                    process = subprocess.run(
                        command[0],
                        shell=True,
                        capture_output=True,
                        text=True,
                        timeout=timeout
                    )
                else:
                    process = subprocess.run(
                        command,
                        capture_output=True,
                        text=True,
                        timeout=timeout
                    )
                
                duration = time.time() - start_time
                
                result = InstallationResult(
                    success=process.returncode == 0,
                    command=" ".join(command),
                    stdout=process.stdout,
                    stderr=process.stderr,
                    return_code=process.returncode,
                    duration_seconds=duration
                )
                
                if not result.success and attempt < self._retry_count - 1:
                    # Retry after delay
                    time.sleep(self._retry_delay * (attempt + 1))
                    continue
                
                self._installation_log.append(result)
                return result
                
            except subprocess.TimeoutExpired:
                if attempt < self._retry_count - 1:
                    time.sleep(self._retry_delay * (attempt + 1))
                    continue
                
                duration = time.time() - start_time
                result = InstallationResult(
                    success=False,
                    command=" ".join(command),
                    stdout="",
                    stderr="Command timed out",
                    return_code=-1,
                    duration_seconds=duration,
                    error_message="Command timed out"
                )
                self._installation_log.append(result)
                return result
            
            except Exception as e:
                if attempt < self._retry_count - 1:
                    time.sleep(self._retry_delay * (attempt + 1))
                    continue
                
                duration = time.time() - start_time
                result = InstallationResult(
                    success=False,
                    command=" ".join(command),
                    stdout="",
                    stderr=str(e),
                    return_code=-1,
                    duration_seconds=duration,
                    error_message=str(e)
                )
                self._installation_log.append(result)
                return result
        
        # Should not reach here, but just in case
        duration = time.time() - start_time
        result = InstallationResult(
            success=False,
            command=" ".join(command),
            stdout="",
            stderr="Max retries exceeded",
            return_code=-1,
            duration_seconds=duration,
            error_message="Max retries exceeded"
        )
        self._installation_log.append(result)
        return result
    
    def _report_progress(
        self, 
        step: str, 
        completed: int, 
        total: int, 
        current_package: Optional[str] = None
    ):
        """Report progress to callback if available"""
        if self.progress_callback:
            progress = InstallationProgress(
                current_step=step,
                completed_steps=completed,
                total_steps=total,
                current_package=current_package,
                progress_percent=(completed / total * 100) if total > 0 else 0.0
            )
            self.progress_callback(progress)
    
    def _verify_system_packages(self) -> bool:
        """Verify system packages are installed (platform-specific)"""
        return True  # Override in subclasses


class UbuntuInstaller(DependencyInstaller):
    """Dependency installer for Ubuntu/Debian systems"""
    
    def get_system_packages(self) -> List[str]:
        """Get required system packages for Ubuntu"""
        return [
            "build-essential",
            "python3-dev",
            "python3-pip",
            "pkg-config",
            "libffi-dev",
            "libssl-dev",
            "libasound2-dev",
            "portaudio19-dev",
            "libpulse-dev",
            "curl",
            "git",
            "wget"
        ]
    
    def install_system_packages(self, packages: List[str]) -> bool:
        """Install system packages using apt"""
        if not packages:
            return True
        
        self._report_progress("Installing system packages", 0, len(packages) + 1)
        
        try:
            # Update package cache first
            if not self.update_package_cache():
                raise InstallationError("Failed to update package cache")
            
            self._report_progress("Package cache updated", 1, len(packages) + 1)
            
            # Install packages
            cmd = ["sudo", "apt", "install", "-y"] + packages
            result = self._run_command(cmd, timeout=600)  # Longer timeout for package installation
            
            if not result.success:
                raise InstallationError(f"Failed to install system packages", result)
            
            self._report_progress("System packages installed", len(packages) + 1, len(packages) + 1)
            return True
            
        except Exception as e:
            raise InstallationError(f"Error installing system packages: {str(e)}")
    
    def update_package_cache(self) -> bool:
        """Update apt package cache"""
        self._report_progress("Updating package cache", 0, 1)
        
        try:
            result = self._run_command(["sudo", "apt", "update"], timeout=300)
            if not result.success:
                raise InstallationError("Failed to update package cache", result)
            
            self._report_progress("Package cache updated", 1, 1)
            return True
            
        except Exception as e:
            raise InstallationError(f"Error updating package cache: {str(e)}")
    
    def _verify_system_packages(self) -> bool:
        """Verify system packages are installed"""
        required_packages = self.get_system_packages()
        
        for package in required_packages:
            result = self._run_command(["dpkg", "-l", package])
            if not result.success:
                return False
        
        return True


class MacOSInstaller(DependencyInstaller):
    """Dependency installer for macOS systems"""
    
    def get_system_packages(self) -> List[str]:
        """Get required system packages for macOS"""
        return [
            "python@3.11",
            "portaudio",
            "pkg-config",
            "git",
            "curl",
            "wget"
        ]
    
    def install_system_packages(self, packages: List[str]) -> bool:
        """Install system packages using Homebrew"""
        if not packages:
            return True
        
        self._report_progress("Installing system packages", 0, len(packages) + 1)
        
        try:
            # Check if Homebrew is installed
            if not shutil.which("brew"):
                if not self._install_homebrew():
                    raise InstallationError("Failed to install Homebrew")
            
            # Update Homebrew
            if not self.update_package_cache():
                raise InstallationError("Failed to update Homebrew")
            
            self._report_progress("Homebrew updated", 1, len(packages) + 1)
            
            # Install packages
            cmd = ["brew", "install"] + packages
            result = self._run_command(cmd, timeout=600)
            
            if not result.success:
                raise InstallationError(f"Failed to install system packages", result)
            
            self._report_progress("System packages installed", len(packages) + 1, len(packages) + 1)
            return True
            
        except Exception as e:
            raise InstallationError(f"Error installing system packages: {str(e)}")
    
    def update_package_cache(self) -> bool:
        """Update Homebrew"""
        self._report_progress("Updating Homebrew", 0, 1)
        
        try:
            result = self._run_command(["brew", "update"], timeout=300)
            if not result.success:
                raise InstallationError("Failed to update Homebrew", result)
            
            self._report_progress("Homebrew updated", 1, 1)
            return True
            
        except Exception as e:
            raise InstallationError(f"Error updating Homebrew: {str(e)}")
    
    def _install_homebrew(self) -> bool:
        """Install Homebrew if not present"""
        self._report_progress("Installing Homebrew", 0, 1)
        
        try:
            # Use official Homebrew installer
            install_script = '/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'
            result = self._run_command([install_script], pipe_to_shell=True)
            
            if not result.success:
                raise InstallationError("Failed to install Homebrew", result)
            
            # Add Homebrew to PATH
            homebrew_paths = [
                "/opt/homebrew/bin",  # Apple Silicon
                "/usr/local/bin"      # Intel
            ]
            
            for path in homebrew_paths:
                if os.path.exists(os.path.join(path, "brew")):
                    os.environ["PATH"] = f"{path}:{os.environ.get('PATH', '')}"
                    break
            
            self._report_progress("Homebrew installed", 1, 1)
            return True
            
        except Exception as e:
            raise InstallationError(f"Error installing Homebrew: {str(e)}")
    
    def _verify_system_packages(self) -> bool:
        """Verify system packages are installed"""
        if not shutil.which("brew"):
            return False
        
        required_packages = self.get_system_packages()
        
        for package in required_packages:
            result = self._run_command(["brew", "list", package])
            if not result.success:
                return False
        
        return True


def create_installer(system_info: SystemInfo, progress_callback: Optional[Callable[[InstallationProgress], None]] = None) -> DependencyInstaller:
    """Factory function to create appropriate installer for the system"""
    os_info = system_info.os_info
    
    if os_info.platform == "linux":
        if os_info.distribution in ["ubuntu", "debian", "mint"]:
            return UbuntuInstaller(os_info, progress_callback)
        else:
            # For other Linux distributions, try Ubuntu installer as fallback
            # This could be extended with more specific installers
            return UbuntuInstaller(os_info, progress_callback)
    elif os_info.platform == "darwin":
        return MacOSInstaller(os_info, progress_callback)
    else:
        raise InstallationError(f"Unsupported platform: {os_info.platform}")


# Convenience functions for common installation tasks
def install_essential_dependencies(
    system_info: SystemInfo, 
    progress_callback: Optional[Callable[[InstallationProgress], None]] = None
) -> bool:
    """Install essential dependencies for Mako"""
    installer = create_installer(system_info, progress_callback)
    
    try:
        # Install system packages
        system_packages = installer.get_system_packages()
        if not installer.install_system_packages(system_packages):
            return False
        
        # Install uv
        if not installer.install_uv():
            return False
        
        # Setup Python
        if not installer.setup_python("3.11"):
            return False
        
        # Verify installation
        return installer.verify_installation()
        
    except InstallationError:
        return False


def create_mako_environment(
    install_path: str,
    system_info: SystemInfo,
    progress_callback: Optional[Callable[[InstallationProgress], None]] = None
) -> bool:
    """Create Mako virtual environment and install core packages"""
    installer = create_installer(system_info, progress_callback)
    
    try:
        # Create virtual environment
        venv_path = os.path.join(install_path, "venv")
        if not installer.create_venv(venv_path, "3.11"):
            return False
        
        # Install core Mako packages
        core_packages = [
            "torch",
            "torchaudio", 
            "transformers",
            "pyqt6",
            "pyaudio",
            "numpy",
            "scipy",
            "librosa",
            "soundfile",
            "psutil"
        ]
        
        if not installer.install_packages(core_packages, venv_path):
            return False
        
        return True
        
    except InstallationError:
        return False