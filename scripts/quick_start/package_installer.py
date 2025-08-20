"""
Package Installation System for Quick Start Deployment

Handles installation of Python packages including PyTorch backend selection,
core Mako packages, and dependency resolution.
"""

import subprocess
import shutil
import platform
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Callable, Any, Tuple
from pathlib import Path

from .system_detector import SystemInfo, HardwareInfo
from .dependency_installer import DependencyInstaller, create_installer, InstallationProgress, InstallationError


@dataclass
class PackageSpec:
    """Specification for a package to install"""
    name: str
    version: Optional[str] = None
    extras: List[str] = field(default_factory=list)
    source: Optional[str] = None  # pip, conda, git, etc.
    conditions: Dict[str, Any] = field(default_factory=dict)  # Installation conditions
    
    def to_pip_spec(self) -> str:
        """Convert to pip install specification"""
        spec = self.name
        if self.extras:
            spec += f"[{','.join(self.extras)}]"
        if self.version:
            spec += f"=={self.version}"
        return spec


@dataclass
class PackageSet:
    """Set of packages for a specific purpose"""
    name: str
    description: str
    packages: List[PackageSpec]
    dependencies: List[str] = field(default_factory=list)  # Other package sets this depends on
    conditions: Dict[str, Any] = field(default_factory=dict)  # Installation conditions


@dataclass
class InstallationResult:
    """Result of package installation"""
    success: bool
    installed_packages: List[str]
    failed_packages: List[str]
    skipped_packages: List[str]
    error_messages: List[str]
    installation_time: float


class PackageInstallationError(Exception):
    """Exception raised during package installation"""
    pass


class PackageInstaller:
    """Handles installation of Python packages for Mako"""
    
    def __init__(self, 
                 system_info: SystemInfo,
                 venv_path: str,
                 progress_callback: Optional[Callable[[InstallationProgress], None]] = None):
        self.system_info = system_info
        self.venv_path = venv_path
        self.progress_callback = progress_callback
        self.dependency_installer = create_installer(system_info, progress_callback)
        
        # Package sets
        self.package_sets = self._initialize_package_sets()
        
        # Python executable in venv
        if platform.system().lower() == "windows":
            self.python_executable = str(Path(venv_path) / "Scripts" / "python.exe")
            self.pip_executable = str(Path(venv_path) / "Scripts" / "pip.exe")
        else:
            self.python_executable = str(Path(venv_path) / "bin" / "python")
            self.pip_executable = str(Path(venv_path) / "bin" / "pip")
    
    def install_packages(self, 
                        package_sets: List[str],
                        pytorch_backend: str = "auto") -> InstallationResult:
        """Install specified package sets"""
        try:
            self._report_progress("Starting package installation", 0, 5)
            
            # Resolve package sets and dependencies
            resolved_sets = self._resolve_package_sets(package_sets)
            self._report_progress("Package sets resolved", 1, 5)
            
            # Install PyTorch first if needed
            pytorch_result = self._install_pytorch(pytorch_backend)
            if not pytorch_result.success:
                return pytorch_result
            self._report_progress("PyTorch installed", 2, 5)
            
            # Install core packages
            core_result = self._install_package_sets(resolved_sets)
            self._report_progress("Core packages installed", 3, 5)
            
            # Verify installation
            verification_result = self._verify_installation(resolved_sets)
            self._report_progress("Installation verified", 4, 5)
            
            # Combine results
            final_result = InstallationResult(
                success=pytorch_result.success and core_result.success and verification_result,
                installed_packages=pytorch_result.installed_packages + core_result.installed_packages,
                failed_packages=pytorch_result.failed_packages + core_result.failed_packages,
                skipped_packages=pytorch_result.skipped_packages + core_result.skipped_packages,
                error_messages=pytorch_result.error_messages + core_result.error_messages,
                installation_time=pytorch_result.installation_time + core_result.installation_time
            )
            
            self._report_progress("Package installation completed", 5, 5)
            return final_result
            
        except Exception as e:
            return InstallationResult(
                success=False,
                installed_packages=[],
                failed_packages=[],
                skipped_packages=[],
                error_messages=[str(e)],
                installation_time=0.0
            )
    
    def get_available_package_sets(self) -> List[PackageSet]:
        """Get list of available package sets"""
        return list(self.package_sets.values())
    
    def get_recommended_package_sets(self) -> List[str]:
        """Get recommended package sets based on system info"""
        recommended = ["core", "audio"]
        
        # Add GUI if GUI system is available
        if self.system_info.dependency_status.gui_system_available:
            recommended.append("gui")
        
        # Add performance packages for high-end systems
        if self.system_info.resource_info.performance_tier == "high":
            recommended.append("performance")
        
        # Add development packages for development mode
        # This could be determined by environment or user choice
        
        return recommended
    
    def _initialize_package_sets(self) -> Dict[str, PackageSet]:
        """Initialize package sets"""
        sets = {}
        
        # Core packages
        sets["core"] = PackageSet(
            name="core",
            description="Core Mako functionality",
            packages=[
                PackageSpec("numpy", ">=1.21.0"),
                PackageSpec("scipy", ">=1.7.0"),
                PackageSpec("librosa", ">=0.9.0"),
                PackageSpec("soundfile", ">=0.10.0"),
                PackageSpec("psutil", ">=5.8.0"),
                PackageSpec("pyyaml", ">=6.0"),
                PackageSpec("requests", ">=2.25.0"),
                PackageSpec("tqdm", ">=4.60.0"),
            ]
        )
        
        # Audio processing packages
        sets["audio"] = PackageSet(
            name="audio",
            description="Audio processing and capture",
            packages=[
                PackageSpec("pyaudio", ">=0.2.11"),
                PackageSpec("webrtcvad", ">=2.0.10"),
                PackageSpec("noisereduce", ">=2.0.0"),
            ],
            dependencies=["core"]
        )
        
        # GUI packages
        sets["gui"] = PackageSet(
            name="gui",
            description="GUI interface",
            packages=[
                PackageSpec("PyQt6", ">=6.4.0"),
                PackageSpec("matplotlib", ">=3.5.0"),
            ],
            dependencies=["core"],
            conditions={"gui_available": True}
        )
        
        # ASR packages
        sets["asr"] = PackageSet(
            name="asr",
            description="Automatic Speech Recognition",
            packages=[
                PackageSpec("transformers", ">=4.20.0"),
                PackageSpec("datasets", ">=2.0.0"),
                PackageSpec("tokenizers", ">=0.12.0"),
                PackageSpec("faster-whisper", ">=0.6.0"),
            ],
            dependencies=["core", "audio"]
        )
        
        # Machine Translation packages
        sets["mt"] = PackageSet(
            name="mt",
            description="Machine Translation",
            packages=[
                PackageSpec("transformers", ">=4.20.0"),  # Shared with ASR
                PackageSpec("sentencepiece", ">=0.1.96"),
                PackageSpec("sacremoses", ">=0.0.53"),
            ],
            dependencies=["core"]
        )
        
        # Performance optimization packages
        sets["performance"] = PackageSet(
            name="performance",
            description="Performance optimization",
            packages=[
                PackageSpec("accelerate", ">=0.20.0"),
                PackageSpec("optimum", ">=1.8.0"),
            ],
            dependencies=["core"],
            conditions={"performance_tier": ["medium", "high"]}
        )
        
        # Development packages
        sets["development"] = PackageSet(
            name="development",
            description="Development and debugging tools",
            packages=[
                PackageSpec("pytest", ">=7.0.0"),
                PackageSpec("pytest-asyncio", ">=0.21.0"),
                PackageSpec("black", ">=22.0.0"),
                PackageSpec("flake8", ">=4.0.0"),
                PackageSpec("mypy", ">=0.950"),
            ],
            dependencies=["core"]
        )
        
        return sets
    
    def _resolve_package_sets(self, requested_sets: List[str]) -> List[PackageSet]:
        """Resolve package sets including dependencies"""
        resolved = []
        processed = set()
        
        def resolve_set(set_name: str):
            if set_name in processed or set_name not in self.package_sets:
                return
            
            package_set = self.package_sets[set_name]
            
            # Check conditions
            if not self._check_conditions(package_set.conditions):
                return
            
            # Resolve dependencies first
            for dep in package_set.dependencies:
                resolve_set(dep)
            
            # Add this set
            if set_name not in processed:
                resolved.append(package_set)
                processed.add(set_name)
        
        # Resolve all requested sets
        for set_name in requested_sets:
            resolve_set(set_name)
        
        return resolved
    
    def _check_conditions(self, conditions: Dict[str, Any]) -> bool:
        """Check if conditions are met for package installation"""
        if not conditions:
            return True
        
        for key, value in conditions.items():
            if key == "gui_available":
                if value and not self.system_info.dependency_status.gui_system_available:
                    return False
            elif key == "performance_tier":
                if isinstance(value, list):
                    if self.system_info.resource_info.performance_tier not in value:
                        return False
                else:
                    if self.system_info.resource_info.performance_tier != value:
                        return False
            elif key == "gpu_available":
                if value and not self.system_info.hardware_info.gpu_available:
                    return False
            elif key == "min_memory_gb":
                if self.system_info.hardware_info.memory_gb < value:
                    return False
        
        return True
    
    def _install_pytorch(self, backend: str = "auto") -> InstallationResult:
        """Install PyTorch with appropriate backend"""
        import time
        start_time = time.time()
        
        try:
            # Determine backend
            if backend == "auto":
                if (self.system_info.hardware_info.gpu_available and 
                    self.system_info.hardware_info.gpu_vendor == "nvidia"):
                    backend = "cuda"
                else:
                    backend = "cpu"
            
            # Get PyTorch packages
            pytorch_packages = self._get_pytorch_packages(backend)
            
            # Install PyTorch
            cmd = [self.pip_executable, "install"] + pytorch_packages
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=1800  # 30 minutes timeout
            )
            
            duration = time.time() - start_time
            
            if result.returncode == 0:
                return InstallationResult(
                    success=True,
                    installed_packages=pytorch_packages,
                    failed_packages=[],
                    skipped_packages=[],
                    error_messages=[],
                    installation_time=duration
                )
            else:
                return InstallationResult(
                    success=False,
                    installed_packages=[],
                    failed_packages=pytorch_packages,
                    skipped_packages=[],
                    error_messages=[f"PyTorch installation failed: {result.stderr}"],
                    installation_time=duration
                )
                
        except subprocess.TimeoutExpired:
            return InstallationResult(
                success=False,
                installed_packages=[],
                failed_packages=["torch", "torchaudio"],
                skipped_packages=[],
                error_messages=["PyTorch installation timed out"],
                installation_time=time.time() - start_time
            )
        except Exception as e:
            return InstallationResult(
                success=False,
                installed_packages=[],
                failed_packages=["torch", "torchaudio"],
                skipped_packages=[],
                error_messages=[f"PyTorch installation error: {str(e)}"],
                installation_time=time.time() - start_time
            )
    
    def _get_pytorch_packages(self, backend: str) -> List[str]:
        """Get PyTorch package specifications for backend"""
        if backend == "cuda":
            # CUDA version - use latest stable
            return [
                "torch>=2.0.0",
                "torchaudio>=2.0.0",
                "--index-url", "https://download.pytorch.org/whl/cu118"
            ]
        else:
            # CPU version
            return [
                "torch>=2.0.0",
                "torchaudio>=2.0.0",
                "--index-url", "https://download.pytorch.org/whl/cpu"
            ]
    
    def _install_package_sets(self, package_sets: List[PackageSet]) -> InstallationResult:
        """Install resolved package sets"""
        import time
        start_time = time.time()
        
        installed_packages = []
        failed_packages = []
        skipped_packages = []
        error_messages = []
        
        try:
            # Collect all packages, avoiding duplicates
            all_packages = {}
            for package_set in package_sets:
                for package in package_set.packages:
                    # Check package conditions
                    if not self._check_conditions(package.conditions):
                        skipped_packages.append(package.name)
                        continue
                    
                    # Use latest version if multiple versions specified
                    if package.name not in all_packages:
                        all_packages[package.name] = package
                    else:
                        # Keep the one with more specific version
                        existing = all_packages[package.name]
                        if package.version and not existing.version:
                            all_packages[package.name] = package
            
            # Install packages in batches
            package_specs = [pkg.to_pip_spec() for pkg in all_packages.values()]
            
            if package_specs:
                cmd = [self.pip_executable, "install"] + package_specs
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=1800  # 30 minutes timeout
                )
                
                if result.returncode == 0:
                    installed_packages.extend([pkg.name for pkg in all_packages.values()])
                else:
                    failed_packages.extend([pkg.name for pkg in all_packages.values()])
                    error_messages.append(f"Package installation failed: {result.stderr}")
            
            duration = time.time() - start_time
            
            return InstallationResult(
                success=len(failed_packages) == 0,
                installed_packages=installed_packages,
                failed_packages=failed_packages,
                skipped_packages=skipped_packages,
                error_messages=error_messages,
                installation_time=duration
            )
            
        except Exception as e:
            return InstallationResult(
                success=False,
                installed_packages=installed_packages,
                failed_packages=failed_packages + [pkg.name for pkg in all_packages.values()],
                skipped_packages=skipped_packages,
                error_messages=error_messages + [f"Package installation error: {str(e)}"],
                installation_time=time.time() - start_time
            )
    
    def _verify_installation(self, package_sets: List[PackageSet]) -> bool:
        """Verify that packages were installed correctly"""
        try:
            # Test Python executable
            result = subprocess.run(
                [self.python_executable, "-c", "import sys; print(sys.version)"],
                capture_output=True,
                text=True,
                timeout=30
            )
            if result.returncode != 0:
                return False
            
            # Test core imports
            test_imports = [
                "import numpy",
                "import torch",
                "import torchaudio",
            ]
            
            # Add conditional imports
            for package_set in package_sets:
                if package_set.name == "gui":
                    test_imports.append("import PyQt6")
                elif package_set.name == "audio":
                    test_imports.append("import pyaudio")
                elif package_set.name == "asr":
                    test_imports.append("import transformers")
            
            # Test imports
            for import_stmt in test_imports:
                result = subprocess.run(
                    [self.python_executable, "-c", import_stmt],
                    capture_output=True,
                    text=True,
                    timeout=30
                )
                if result.returncode != 0:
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
def install_mako_packages(
    system_info: SystemInfo,
    venv_path: str,
    package_sets: Optional[List[str]] = None,
    pytorch_backend: str = "auto",
    progress_callback: Optional[Callable[[InstallationProgress], None]] = None
) -> InstallationResult:
    """Install Mako packages"""
    installer = PackageInstaller(system_info, venv_path, progress_callback)
    
    if package_sets is None:
        package_sets = installer.get_recommended_package_sets()
    
    return installer.install_packages(package_sets, pytorch_backend)


def get_pytorch_backend_recommendation(system_info: SystemInfo) -> str:
    """Get recommended PyTorch backend"""
    if (system_info.hardware_info.gpu_available and 
        system_info.hardware_info.gpu_vendor == "nvidia" and
        system_info.hardware_info.gpu_memory_gb and 
        system_info.hardware_info.gpu_memory_gb >= 4.0):
        return "cuda"
    else:
        return "cpu"


def verify_mako_installation(
    system_info: SystemInfo,
    venv_path: str
) -> bool:
    """Verify Mako installation"""
    installer = PackageInstaller(system_info, venv_path)
    # Create dummy package sets for verification
    core_set = installer.package_sets["core"]
    return installer._verify_installation([core_set])