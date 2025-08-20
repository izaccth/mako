"""
System Detection Module for Quick Start Deployment

Detects system capabilities, hardware, and requirements for optimal Mako configuration.
"""

import platform
import subprocess
import shutil
import psutil
import os
from dataclasses import dataclass
from typing import Optional, List, Dict, Any
from pathlib import Path


@dataclass
class OSInfo:
    """Operating system information"""
    platform: str  # linux, darwin, windows
    distribution: str  # ubuntu, debian, fedora, etc.
    version: str
    package_manager: str  # apt, yum, brew, etc.
    architecture: str  # x86_64, arm64, etc.


@dataclass
class HardwareInfo:
    """Hardware capabilities information"""
    cpu_cores: int
    cpu_frequency_mhz: float
    memory_gb: float
    gpu_available: bool
    gpu_memory_gb: Optional[float]
    gpu_vendor: Optional[str]  # nvidia, amd, intel
    storage_gb: float
    architecture: str


@dataclass
class ResourceInfo:
    """Resource assessment and recommendations"""
    recommended_mode: str  # minimal, standard, performance
    max_memory_usage_gb: float
    enable_gpu: bool
    model_cache_size_gb: float
    concurrent_processing: bool
    performance_tier: str  # low, medium, high


@dataclass
class DependencyStatus:
    """Status of required dependencies"""
    python_version: Optional[str]
    python_compatible: bool
    uv_available: bool
    git_available: bool
    audio_system_available: bool
    gui_system_available: bool
    missing_system_packages: List[str]


@dataclass
class SystemInfo:
    """Complete system information"""
    os_info: OSInfo
    hardware_info: HardwareInfo
    resource_info: ResourceInfo
    dependency_status: DependencyStatus


class SystemDetector:
    """Detects system capabilities and requirements for Mako installation"""
    
    def __init__(self):
        self._gpu_info_cache: Optional[Dict[str, Any]] = None
    
    def detect_system(self) -> SystemInfo:
        """Detect complete system information"""
        os_info = self.detect_os()
        hardware_info = self.detect_hardware()
        dependency_status = self.check_dependencies()
        resource_info = self.assess_resources(hardware_info, dependency_status)
        
        return SystemInfo(
            os_info=os_info,
            hardware_info=hardware_info,
            resource_info=resource_info,
            dependency_status=dependency_status
        )
    
    def detect_os(self) -> OSInfo:
        """Detect operating system information"""
        system = platform.system().lower()
        architecture = platform.machine().lower()
        
        if system == "linux":
            distribution, version = self._detect_linux_distribution()
            package_manager = self._detect_package_manager(distribution)
        elif system == "darwin":
            distribution = "macos"
            version = platform.mac_ver()[0]
            package_manager = "brew" if shutil.which("brew") else "none"
        elif system == "windows":
            distribution = "windows"
            version = platform.win32_ver()[0]
            package_manager = "none"
        else:
            distribution = "unknown"
            version = "unknown"
            package_manager = "none"
        
        return OSInfo(
            platform=system,
            distribution=distribution,
            version=version,
            package_manager=package_manager,
            architecture=architecture
        )
    
    def detect_hardware(self) -> HardwareInfo:
        """Detect hardware capabilities"""
        # CPU information
        cpu_cores = psutil.cpu_count(logical=False) or psutil.cpu_count()
        cpu_freq = psutil.cpu_freq()
        cpu_frequency_mhz = cpu_freq.current if cpu_freq else 0.0
        
        # Memory information
        memory = psutil.virtual_memory()
        memory_gb = memory.total / (1024**3)
        
        # Storage information
        disk = psutil.disk_usage('/')
        storage_gb = disk.total / (1024**3)
        
        # GPU information
        gpu_info = self._detect_gpu()
        
        return HardwareInfo(
            cpu_cores=cpu_cores,
            cpu_frequency_mhz=cpu_frequency_mhz,
            memory_gb=memory_gb,
            gpu_available=gpu_info["available"],
            gpu_memory_gb=gpu_info["memory_gb"],
            gpu_vendor=gpu_info["vendor"],
            storage_gb=storage_gb,
            architecture=platform.machine().lower()
        )
    
    def assess_resources(self, hardware_info: HardwareInfo, dependency_status: DependencyStatus) -> ResourceInfo:
        """Assess system resources and provide recommendations"""
        # Determine performance tier based on hardware
        if hardware_info.memory_gb >= 16 and hardware_info.cpu_cores >= 8:
            performance_tier = "high"
            recommended_mode = "performance"
            max_memory_usage_gb = min(8.0, hardware_info.memory_gb * 0.5)
            model_cache_size_gb = 4.0
            concurrent_processing = True
        elif hardware_info.memory_gb >= 8 and hardware_info.cpu_cores >= 4:
            performance_tier = "medium"
            recommended_mode = "standard"
            max_memory_usage_gb = min(4.0, hardware_info.memory_gb * 0.4)
            model_cache_size_gb = 2.0
            concurrent_processing = True
        else:
            performance_tier = "low"
            recommended_mode = "minimal"
            max_memory_usage_gb = min(2.0, hardware_info.memory_gb * 0.3)
            model_cache_size_gb = 1.0
            concurrent_processing = False
        
        # GPU recommendations
        enable_gpu = (
            hardware_info.gpu_available and 
            hardware_info.gpu_vendor == "nvidia" and
            hardware_info.gpu_memory_gb and hardware_info.gpu_memory_gb >= 2.0
        )
        
        return ResourceInfo(
            recommended_mode=recommended_mode,
            max_memory_usage_gb=max_memory_usage_gb,
            enable_gpu=enable_gpu,
            model_cache_size_gb=model_cache_size_gb,
            concurrent_processing=concurrent_processing,
            performance_tier=performance_tier
        )
    
    def check_dependencies(self) -> DependencyStatus:
        """Check status of required dependencies"""
        # Python version check
        python_version = f"{platform.python_version()}"
        python_compatible = self._check_python_compatibility()
        
        # Tool availability
        uv_available = shutil.which("uv") is not None
        git_available = shutil.which("git") is not None
        
        # System capabilities
        audio_system_available = self._check_audio_system()
        gui_system_available = self._check_gui_system()
        
        # Missing system packages
        missing_packages = self._check_system_packages()
        
        return DependencyStatus(
            python_version=python_version,
            python_compatible=python_compatible,
            uv_available=uv_available,
            git_available=git_available,
            audio_system_available=audio_system_available,
            gui_system_available=gui_system_available,
            missing_system_packages=missing_packages
        )
    
    def _detect_linux_distribution(self) -> tuple[str, str]:
        """Detect Linux distribution and version"""
        try:
            # Try /etc/os-release first (most modern systems)
            if os.path.exists("/etc/os-release"):
                with open("/etc/os-release", "r") as f:
                    lines = f.readlines()
                
                info = {}
                for line in lines:
                    if "=" in line:
                        key, value = line.strip().split("=", 1)
                        info[key] = value.strip('"')
                
                distribution = info.get("ID", "unknown").lower()
                version = info.get("VERSION_ID", "unknown").strip('"')
                return distribution, version
            
            # Fallback to platform.dist() equivalent
            try:
                result = subprocess.run(
                    ["lsb_release", "-si"], 
                    capture_output=True, 
                    text=True, 
                    timeout=5
                )
                if result.returncode == 0:
                    distribution = result.stdout.strip().lower()
                    
                    result = subprocess.run(
                        ["lsb_release", "-sr"], 
                        capture_output=True, 
                        text=True, 
                        timeout=5
                    )
                    version = result.stdout.strip() if result.returncode == 0 else "unknown"
                    return distribution, version
            except (subprocess.TimeoutExpired, FileNotFoundError):
                pass
            
            return "linux", "unknown"
            
        except Exception:
            return "linux", "unknown"
    
    def _detect_package_manager(self, distribution: str) -> str:
        """Detect available package manager"""
        if distribution in ["ubuntu", "debian", "mint"]:
            return "apt" if shutil.which("apt") else "apt-get"
        elif distribution in ["fedora", "rhel", "centos"]:
            if shutil.which("dnf"):
                return "dnf"
            elif shutil.which("yum"):
                return "yum"
        elif distribution in ["arch", "manjaro"]:
            return "pacman" if shutil.which("pacman") else "none"
        elif distribution in ["opensuse", "suse"]:
            return "zypper" if shutil.which("zypper") else "none"
        
        return "none"
    
    def _detect_gpu(self) -> Dict[str, Any]:
        """Detect GPU information"""
        if self._gpu_info_cache is not None:
            return self._gpu_info_cache
        
        gpu_info = {
            "available": False,
            "memory_gb": None,
            "vendor": None
        }
        
        try:
            # Try nvidia-smi first
            result = subprocess.run(
                ["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                memory_mb = int(result.stdout.strip())
                gpu_info = {
                    "available": True,
                    "memory_gb": memory_mb / 1024,
                    "vendor": "nvidia"
                }
        except (subprocess.TimeoutExpired, FileNotFoundError, ValueError):
            pass
        
        # Try AMD GPU detection
        if not gpu_info["available"]:
            try:
                result = subprocess.run(
                    ["rocm-smi", "--showmeminfo", "vram"],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                if result.returncode == 0 and "Total VRAM" in result.stdout:
                    gpu_info["available"] = True
                    gpu_info["vendor"] = "amd"
                    # Parse memory from output if possible
            except (subprocess.TimeoutExpired, FileNotFoundError):
                pass
        
        # Try Intel GPU detection
        if not gpu_info["available"]:
            try:
                # Check for Intel GPU in lspci
                result = subprocess.run(
                    ["lspci", "-nn"],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                if result.returncode == 0 and "Intel" in result.stdout and "VGA" in result.stdout:
                    gpu_info["available"] = True
                    gpu_info["vendor"] = "intel"
            except (subprocess.TimeoutExpired, FileNotFoundError):
                pass
        
        self._gpu_info_cache = gpu_info
        return gpu_info
    
    def _check_python_compatibility(self) -> bool:
        """Check if Python version is compatible"""
        version_info = platform.python_version_tuple()
        major, minor = int(version_info[0]), int(version_info[1])
        return major == 3 and minor >= 11
    
    def _check_audio_system(self) -> bool:
        """Check if audio system is available"""
        try:
            import pyaudio
            # Try to initialize PyAudio
            p = pyaudio.PyAudio()
            device_count = p.get_device_count()
            p.terminate()
            return device_count > 0
        except ImportError:
            # PyAudio not installed, check system level
            if platform.system().lower() == "linux":
                # Check for ALSA or PulseAudio
                return (
                    os.path.exists("/proc/asound/cards") or
                    shutil.which("pulseaudio") is not None or
                    shutil.which("pipewire") is not None
                )
            elif platform.system().lower() == "darwin":
                # macOS has built-in audio
                return True
            elif platform.system().lower() == "windows":
                # Windows has built-in audio
                return True
        except Exception:
            pass
        
        return False
    
    def _check_gui_system(self) -> bool:
        """Check if GUI system is available"""
        if platform.system().lower() == "linux":
            # Check for X11 or Wayland
            return (
                os.environ.get("DISPLAY") is not None or
                os.environ.get("WAYLAND_DISPLAY") is not None or
                os.environ.get("XDG_SESSION_TYPE") in ["x11", "wayland"]
            )
        elif platform.system().lower() in ["darwin", "windows"]:
            # macOS and Windows have built-in GUI
            return True
        
        return False
    
    def _check_system_packages(self) -> List[str]:
        """Check for missing system packages"""
        missing_packages = []
        
        system = platform.system().lower()
        
        if system == "linux":
            # Check for essential packages
            essential_commands = {
                "gcc": ["build-essential", "gcc"],
                "make": ["build-essential", "make"],
                "pkg-config": ["pkg-config", "pkgconf"],
                "python3-dev": ["python3-dev", "python3-devel"],
            }
            
            for command, packages in essential_commands.items():
                if not shutil.which(command) and not any(self._check_package_installed(pkg) for pkg in packages):
                    missing_packages.extend(packages[:1])  # Add first package name
        
        return missing_packages
    
    def _check_package_installed(self, package_name: str) -> bool:
        """Check if a system package is installed"""
        try:
            system = platform.system().lower()
            
            if system == "linux":
                # Try dpkg first (Debian/Ubuntu)
                result = subprocess.run(
                    ["dpkg", "-l", package_name],
                    capture_output=True,
                    timeout=5
                )
                if result.returncode == 0:
                    return True
                
                # Try rpm (RedHat/Fedora)
                result = subprocess.run(
                    ["rpm", "-q", package_name],
                    capture_output=True,
                    timeout=5
                )
                if result.returncode == 0:
                    return True
                
                # Try pacman (Arch)
                result = subprocess.run(
                    ["pacman", "-Q", package_name],
                    capture_output=True,
                    timeout=5
                )
                if result.returncode == 0:
                    return True
            
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass
        
        return False