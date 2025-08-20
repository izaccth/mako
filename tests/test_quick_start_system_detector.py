"""
Unit tests for Quick Start System Detector
"""

import pytest
import platform
from unittest.mock import Mock, patch, mock_open, MagicMock
from scripts.quick_start.system_detector import (
    SystemDetector, OSInfo, HardwareInfo, ResourceInfo, 
    DependencyStatus, SystemInfo
)


class TestSystemDetector:
    """Test cases for SystemDetector class"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.detector = SystemDetector()
    
    def test_detect_system_integration(self):
        """Test complete system detection integration"""
        system_info = self.detector.detect_system()
        
        assert isinstance(system_info, SystemInfo)
        assert isinstance(system_info.os_info, OSInfo)
        assert isinstance(system_info.hardware_info, HardwareInfo)
        assert isinstance(system_info.resource_info, ResourceInfo)
        assert isinstance(system_info.dependency_status, DependencyStatus)
    
    @patch('platform.system')
    @patch('platform.machine')
    def test_detect_os_linux_ubuntu(self, mock_machine, mock_system):
        """Test OS detection for Ubuntu Linux"""
        mock_system.return_value = "Linux"
        mock_machine.return_value = "x86_64"
        
        os_release_content = '''ID=ubuntu
VERSION_ID="22.04"
NAME="Ubuntu"
'''
        
        with patch('os.path.exists', return_value=True), \
             patch('builtins.open', mock_open(read_data=os_release_content)), \
             patch('shutil.which', return_value="/usr/bin/apt"):
            
            os_info = self.detector.detect_os()
            
            assert os_info.platform == "linux"
            assert os_info.distribution == "ubuntu"
            assert os_info.version == "22.04"
            assert os_info.package_manager == "apt"
            assert os_info.architecture == "x86_64"
    
    @patch('platform.system')
    @patch('platform.machine')
    @patch('platform.mac_ver')
    def test_detect_os_macos(self, mock_mac_ver, mock_machine, mock_system):
        """Test OS detection for macOS"""
        mock_system.return_value = "Darwin"
        mock_machine.return_value = "arm64"
        mock_mac_ver.return_value = ("13.0", "", "")
        
        with patch('shutil.which', return_value="/opt/homebrew/bin/brew"):
            os_info = self.detector.detect_os()
            
            assert os_info.platform == "darwin"
            assert os_info.distribution == "macos"
            assert os_info.version == "13.0"
            assert os_info.package_manager == "brew"
            assert os_info.architecture == "arm64"
    
    @patch('psutil.cpu_count')
    @patch('psutil.cpu_freq')
    @patch('psutil.virtual_memory')
    @patch('psutil.disk_usage')
    def test_detect_hardware(self, mock_disk, mock_memory, mock_cpu_freq, mock_cpu_count):
        """Test hardware detection"""
        # Mock CPU info
        mock_cpu_count.return_value = 8
        mock_cpu_freq.return_value = Mock(current=3200.0)
        
        # Mock memory info (16GB)
        mock_memory.return_value = Mock(total=16 * 1024**3)
        
        # Mock disk info (500GB)
        mock_disk.return_value = Mock(total=500 * 1024**3)
        
        with patch.object(self.detector, '_detect_gpu', return_value={
            "available": True,
            "memory_gb": 8.0,
            "vendor": "nvidia"
        }), patch('platform.machine', return_value="x86_64"):
            
            hardware_info = self.detector.detect_hardware()
            
            assert hardware_info.cpu_cores == 8
            assert hardware_info.cpu_frequency_mhz == 3200.0
            assert hardware_info.memory_gb == 16.0
            assert hardware_info.gpu_available is True
            assert hardware_info.gpu_memory_gb == 8.0
            assert hardware_info.gpu_vendor == "nvidia"
            assert hardware_info.storage_gb == 500.0
            assert hardware_info.architecture == "x86_64"
    
    def test_assess_resources_high_performance(self):
        """Test resource assessment for high-performance system"""
        hardware_info = HardwareInfo(
            cpu_cores=16,
            cpu_frequency_mhz=3600.0,
            memory_gb=32.0,
            gpu_available=True,
            gpu_memory_gb=12.0,
            gpu_vendor="nvidia",
            storage_gb=1000.0,
            architecture="x86_64"
        )
        
        dependency_status = DependencyStatus(
            python_version="3.11.0",
            python_compatible=True,
            uv_available=True,
            git_available=True,
            audio_system_available=True,
            gui_system_available=True,
            missing_system_packages=[]
        )
        
        resource_info = self.detector.assess_resources(hardware_info, dependency_status)
        
        assert resource_info.recommended_mode == "performance"
        assert resource_info.performance_tier == "high"
        assert resource_info.enable_gpu is True
        assert resource_info.concurrent_processing is True
        assert resource_info.max_memory_usage_gb <= 16.0
        assert resource_info.model_cache_size_gb == 4.0
    
    def test_assess_resources_minimal_system(self):
        """Test resource assessment for minimal system"""
        hardware_info = HardwareInfo(
            cpu_cores=2,
            cpu_frequency_mhz=2000.0,
            memory_gb=4.0,
            gpu_available=False,
            gpu_memory_gb=None,
            gpu_vendor=None,
            storage_gb=128.0,
            architecture="x86_64"
        )
        
        dependency_status = DependencyStatus(
            python_version="3.11.0",
            python_compatible=True,
            uv_available=False,
            git_available=True,
            audio_system_available=True,
            gui_system_available=True,
            missing_system_packages=["build-essential"]
        )
        
        resource_info = self.detector.assess_resources(hardware_info, dependency_status)
        
        assert resource_info.recommended_mode == "minimal"
        assert resource_info.performance_tier == "low"
        assert resource_info.enable_gpu is False
        assert resource_info.concurrent_processing is False
        assert resource_info.max_memory_usage_gb <= 2.0
        assert resource_info.model_cache_size_gb == 1.0
    
    @patch('platform.python_version_tuple')
    def test_check_python_compatibility(self, mock_version_tuple):
        """Test Python version compatibility check"""
        # Test compatible version
        mock_version_tuple.return_value = ("3", "11", "0")
        assert self.detector._check_python_compatibility() is True
        
        # Test newer compatible version
        mock_version_tuple.return_value = ("3", "12", "1")
        assert self.detector._check_python_compatibility() is True
        
        # Test incompatible version
        mock_version_tuple.return_value = ("3", "10", "0")
        assert self.detector._check_python_compatibility() is False
        
        # Test very old version
        mock_version_tuple.return_value = ("3", "8", "0")
        assert self.detector._check_python_compatibility() is False
    
    @patch('subprocess.run')
    def test_detect_gpu_nvidia(self, mock_run):
        """Test NVIDIA GPU detection"""
        # Mock successful nvidia-smi output
        mock_run.return_value = Mock(
            returncode=0,
            stdout="8192\n"  # 8GB in MB
        )
        
        gpu_info = self.detector._detect_gpu()
        
        assert gpu_info["available"] is True
        assert gpu_info["memory_gb"] == 8.0
        assert gpu_info["vendor"] == "nvidia"
        
        # Verify caching
        gpu_info_cached = self.detector._detect_gpu()
        assert gpu_info_cached == gpu_info
    
    @patch('subprocess.run')
    def test_detect_gpu_no_gpu(self, mock_run):
        """Test GPU detection when no GPU is available"""
        # Mock failed nvidia-smi
        mock_run.side_effect = [
            Mock(returncode=1),  # nvidia-smi fails
            Mock(returncode=1),  # rocm-smi fails
            Mock(returncode=1)   # lspci fails
        ]
        
        gpu_info = self.detector._detect_gpu()
        
        assert gpu_info["available"] is False
        assert gpu_info["memory_gb"] is None
        assert gpu_info["vendor"] is None
    
    @patch('platform.system')
    @patch('os.environ.get')
    def test_check_gui_system_linux_x11(self, mock_env_get, mock_system):
        """Test GUI system detection on Linux with X11"""
        mock_system.return_value = "Linux"
        mock_env_get.side_effect = lambda key, default=None: {
            "DISPLAY": ":0",
            "WAYLAND_DISPLAY": None,
            "XDG_SESSION_TYPE": None
        }.get(key, default)
        
        assert self.detector._check_gui_system() is True
    
    @patch('platform.system')
    @patch('os.environ.get')
    def test_check_gui_system_linux_wayland(self, mock_env_get, mock_system):
        """Test GUI system detection on Linux with Wayland"""
        mock_system.return_value = "Linux"
        mock_env_get.side_effect = lambda key, default=None: {
            "DISPLAY": None,
            "WAYLAND_DISPLAY": "wayland-0",
            "XDG_SESSION_TYPE": "wayland"
        }.get(key, default)
        
        assert self.detector._check_gui_system() is True
    
    @patch('platform.system')
    def test_check_gui_system_macos(self, mock_system):
        """Test GUI system detection on macOS"""
        mock_system.return_value = "Darwin"
        assert self.detector._check_gui_system() is True
    
    @patch('platform.system')
    @patch('os.environ.get')
    def test_check_gui_system_no_gui(self, mock_env_get, mock_system):
        """Test GUI system detection when no GUI is available"""
        mock_system.return_value = "Linux"
        mock_env_get.return_value = None
        
        assert self.detector._check_gui_system() is False
    
    @patch('platform.system')
    @patch('os.path.exists')
    @patch('shutil.which')
    def test_check_audio_system_linux(self, mock_which, mock_exists, mock_system):
        """Test audio system detection on Linux"""
        mock_system.return_value = "Linux"
        mock_exists.return_value = True  # /proc/asound/cards exists
        
        assert self.detector._check_audio_system() is True
        
        # Test with PulseAudio
        mock_exists.return_value = False
        mock_which.side_effect = lambda cmd: "/usr/bin/pulseaudio" if cmd == "pulseaudio" else None
        
        assert self.detector._check_audio_system() is True
    
    def test_detect_linux_distribution_os_release(self):
        """Test Linux distribution detection using /etc/os-release"""
        os_release_content = '''NAME="Ubuntu"
VERSION="22.04.1 LTS (Jammy Jellyfish)"
ID=ubuntu
ID_LIKE=debian
PRETTY_NAME="Ubuntu 22.04.1 LTS"
VERSION_ID="22.04"
'''
        
        with patch('os.path.exists', return_value=True), \
             patch('builtins.open', mock_open(read_data=os_release_content)):
            
            distribution, version = self.detector._detect_linux_distribution()
            
            assert distribution == "ubuntu"
            assert version == "22.04"
    
    @patch('subprocess.run')
    def test_detect_linux_distribution_lsb_release(self, mock_run):
        """Test Linux distribution detection using lsb_release"""
        with patch('os.path.exists', return_value=False):
            # Mock lsb_release commands
            mock_run.side_effect = [
                Mock(returncode=0, stdout="Ubuntu\n"),  # lsb_release -si
                Mock(returncode=0, stdout="22.04\n")    # lsb_release -sr
            ]
            
            distribution, version = self.detector._detect_linux_distribution()
            
            assert distribution == "ubuntu"
            assert version == "22.04"
    
    def test_detect_package_manager(self):
        """Test package manager detection"""
        # Test Ubuntu/Debian
        with patch('shutil.which', return_value="/usr/bin/apt"):
            assert self.detector._detect_package_manager("ubuntu") == "apt"
        
        # Test Fedora with dnf
        with patch('shutil.which', side_effect=lambda cmd: "/usr/bin/dnf" if cmd == "dnf" else None):
            assert self.detector._detect_package_manager("fedora") == "dnf"
        
        # Test Fedora with yum fallback
        with patch('shutil.which', side_effect=lambda cmd: "/usr/bin/yum" if cmd == "yum" else None):
            assert self.detector._detect_package_manager("fedora") == "yum"
        
        # Test Arch
        with patch('shutil.which', side_effect=lambda cmd: "/usr/bin/pacman" if cmd == "pacman" else None):
            assert self.detector._detect_package_manager("arch") == "pacman"
        
        # Test unknown distribution
        with patch('shutil.which', return_value=None):
            assert self.detector._detect_package_manager("unknown") == "none"
    
    @patch('shutil.which')
    @patch.object(SystemDetector, '_check_package_installed')
    def test_check_system_packages(self, mock_check_installed, mock_which):
        """Test system package checking"""
        with patch('platform.system', return_value="Linux"):
            # Mock missing gcc but build-essential not installed
            mock_which.side_effect = lambda cmd: None if cmd == "gcc" else "/usr/bin/" + cmd
            mock_check_installed.return_value = False
            
            missing = self.detector._check_system_packages()
            
            assert "build-essential" in missing
    
    @patch('subprocess.run')
    def test_check_package_installed_dpkg(self, mock_run):
        """Test package installation check using dpkg"""
        with patch('platform.system', return_value="Linux"):
            # Mock successful dpkg query
            mock_run.return_value = Mock(returncode=0)
            
            assert self.detector._check_package_installed("python3-dev") is True
            
            # Mock failed dpkg query
            mock_run.return_value = Mock(returncode=1)
            
            assert self.detector._check_package_installed("nonexistent-package") is False


@pytest.mark.integration
class TestSystemDetectorIntegration:
    """Integration tests for SystemDetector"""
    
    def test_real_system_detection(self):
        """Test system detection on real system (integration test)"""
        detector = SystemDetector()
        system_info = detector.detect_system()
        
        # Basic sanity checks
        assert system_info.os_info.platform in ["linux", "darwin", "windows"]
        assert system_info.hardware_info.cpu_cores > 0
        assert system_info.hardware_info.memory_gb > 0
        assert system_info.hardware_info.storage_gb > 0
        assert system_info.resource_info.recommended_mode in ["minimal", "standard", "performance"]
        assert isinstance(system_info.dependency_status.python_compatible, bool)
    
    def test_resource_recommendations_consistency(self):
        """Test that resource recommendations are consistent"""
        detector = SystemDetector()
        system_info = detector.detect_system()
        
        resource_info = system_info.resource_info
        hardware_info = system_info.hardware_info
        
        # Memory usage should not exceed available memory
        assert resource_info.max_memory_usage_gb <= hardware_info.memory_gb
        
        # Cache size should be reasonable
        assert resource_info.model_cache_size_gb <= resource_info.max_memory_usage_gb
        
        # GPU should only be enabled if available and suitable
        if resource_info.enable_gpu:
            assert hardware_info.gpu_available is True
            assert hardware_info.gpu_vendor == "nvidia"  # Currently only NVIDIA supported