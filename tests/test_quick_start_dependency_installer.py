"""
Unit tests for Quick Start Dependency Installer
"""

import pytest
import os
import time
from unittest.mock import Mock, patch, MagicMock, call
from scripts.quick_start.dependency_installer import (
    DependencyInstaller, UbuntuInstaller, MacOSInstaller,
    InstallationResult, InstallationProgress, InstallationError,
    create_installer, install_essential_dependencies, create_mako_environment
)
from scripts.quick_start.system_detector import OSInfo, SystemInfo, HardwareInfo, ResourceInfo, DependencyStatus


class TestInstallationResult:
    """Test InstallationResult dataclass"""
    
    def test_installation_result_creation(self):
        """Test InstallationResult creation"""
        result = InstallationResult(
            success=True,
            command="test command",
            stdout="output",
            stderr="",
            return_code=0,
            duration_seconds=1.5
        )
        
        assert result.success is True
        assert result.command == "test command"
        assert result.stdout == "output"
        assert result.stderr == ""
        assert result.return_code == 0
        assert result.duration_seconds == 1.5
        assert result.error_message is None


class TestInstallationProgress:
    """Test InstallationProgress dataclass"""
    
    def test_installation_progress_creation(self):
        """Test InstallationProgress creation"""
        progress = InstallationProgress(
            current_step="Installing packages",
            completed_steps=2,
            total_steps=5,
            current_package="numpy",
            progress_percent=40.0
        )
        
        assert progress.current_step == "Installing packages"
        assert progress.completed_steps == 2
        assert progress.total_steps == 5
        assert progress.current_package == "numpy"
        assert progress.progress_percent == 40.0


class MockDependencyInstaller(DependencyInstaller):
    """Mock implementation for testing abstract base class"""
    
    def get_system_packages(self) -> list:
        return ["mock-package"]
    
    def install_system_packages(self, packages: list) -> bool:
        return True
    
    def update_package_cache(self) -> bool:
        return True


class TestDependencyInstaller:
    """Test DependencyInstaller abstract base class"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.os_info = OSInfo(
            platform="linux",
            distribution="ubuntu",
            version="22.04",
            package_manager="apt",
            architecture="x86_64"
        )
        self.progress_callback = Mock()
        self.installer = MockDependencyInstaller(self.os_info, self.progress_callback)
    
    @patch('subprocess.run')
    def test_run_command_success(self, mock_run):
        """Test successful command execution"""
        mock_process = Mock()
        mock_process.returncode = 0
        mock_process.stdout = "success output"
        mock_process.stderr = ""
        mock_run.return_value = mock_process
        
        result = self.installer._run_command(["echo", "test"])
        
        assert result.success is True
        assert result.command == "echo test"
        assert result.stdout == "success output"
        assert result.stderr == ""
        assert result.return_code == 0
        assert result.duration_seconds > 0
    
    @patch('subprocess.run')
    def test_run_command_failure_with_retry(self, mock_run):
        """Test command failure with retry logic"""
        # First two attempts fail, third succeeds
        mock_run.side_effect = [
            Mock(returncode=1, stdout="", stderr="error 1"),
            Mock(returncode=1, stdout="", stderr="error 2"),
            Mock(returncode=0, stdout="success", stderr="")
        ]
        
        with patch('time.sleep'):  # Speed up test
            result = self.installer._run_command(["test", "command"])
        
        assert result.success is True
        assert result.stdout == "success"
        assert mock_run.call_count == 3
    
    @patch('subprocess.run')
    def test_run_command_max_retries_exceeded(self, mock_run):
        """Test command failure after max retries"""
        mock_run.return_value = Mock(returncode=1, stdout="", stderr="persistent error")
        
        with patch('time.sleep'):  # Speed up test
            result = self.installer._run_command(["failing", "command"])
        
        assert result.success is False
        assert result.stderr == "persistent error"
        assert mock_run.call_count == 3  # Default retry count
    
    @patch('subprocess.run')
    def test_run_command_timeout(self, mock_run):
        """Test command timeout handling"""
        import subprocess
        mock_run.side_effect = subprocess.TimeoutExpired("test", 1)
        
        with patch('time.sleep'):  # Speed up test
            result = self.installer._run_command(["slow", "command"], timeout=1)
        
        assert result.success is False
        assert "timed out" in result.stderr.lower()
        assert result.return_code == -1
    
    def test_report_progress(self):
        """Test progress reporting"""
        self.installer._report_progress("Test step", 2, 5, "test-package")
        
        self.progress_callback.assert_called_once()
        call_args = self.progress_callback.call_args[0][0]
        
        assert call_args.current_step == "Test step"
        assert call_args.completed_steps == 2
        assert call_args.total_steps == 5
        assert call_args.current_package == "test-package"
        assert call_args.progress_percent == 40.0
    
    @patch('shutil.which')
    @patch.object(MockDependencyInstaller, '_run_command')
    def test_install_uv_already_installed(self, mock_run_command, mock_which):
        """Test uv installation when already installed"""
        mock_which.return_value = "/usr/bin/uv"
        
        result = self.installer.install_uv()
        
        assert result is True
        mock_run_command.assert_not_called()
        self.progress_callback.assert_called_once()
    
    @patch('shutil.which')
    @patch.object(MockDependencyInstaller, '_run_command')
    @patch('os.path.exists')
    @patch('os.environ')
    def test_install_uv_success(self, mock_environ, mock_exists, mock_run_command, mock_which):
        """Test successful uv installation"""
        # First call returns None (not installed), second returns path (installed)
        mock_which.side_effect = [None, "/home/user/.cargo/bin/uv"]
        mock_run_command.return_value = Mock(success=True)
        mock_exists.return_value = True
        mock_environ.get.return_value = "/usr/bin"
        
        result = self.installer.install_uv()
        
        assert result is True
        mock_run_command.assert_called_once()
    
    @patch('shutil.which')
    @patch.object(MockDependencyInstaller, '_run_command')
    def test_setup_python_success(self, mock_run_command, mock_which):
        """Test successful Python setup"""
        mock_which.return_value = "/usr/bin/uv"
        mock_run_command.return_value = Mock(success=True)
        
        result = self.installer.setup_python("3.11")
        
        assert result is True
        mock_run_command.assert_called_with(["uv", "python", "install", "3.11"])
    
    @patch('shutil.which')
    @patch.object(MockDependencyInstaller, '_run_command')
    def test_setup_python_fallback_version(self, mock_run_command, mock_which):
        """Test Python setup with version fallback"""
        mock_which.return_value = "/usr/bin/uv"
        # First call fails, second succeeds
        mock_run_command.side_effect = [
            Mock(success=False),  # 3.11.5 fails
            Mock(success=True)    # 3.11 succeeds
        ]
        
        result = self.installer.setup_python("3.11.5")
        
        assert result is True
        assert mock_run_command.call_count == 2
        mock_run_command.assert_has_calls([
            call(["uv", "python", "install", "3.11.5"]),
            call(["uv", "python", "install", "3.11"])
        ])
    
    @patch('shutil.which')
    @patch.object(MockDependencyInstaller, '_run_command')
    @patch('os.path.exists')
    def test_create_venv_success(self, mock_exists, mock_run_command, mock_which):
        """Test successful virtual environment creation"""
        mock_which.return_value = "/usr/bin/uv"
        mock_run_command.return_value = Mock(success=True)
        mock_exists.return_value = True
        
        result = self.installer.create_venv("/test/venv", "3.11")
        
        assert result is True
        mock_run_command.assert_called_with(["uv", "venv", "/test/venv", "--python", "3.11"])
    
    @patch('shutil.which')
    @patch.object(MockDependencyInstaller, '_run_command')
    def test_install_packages_success(self, mock_run_command, mock_which):
        """Test successful package installation"""
        mock_which.return_value = "/usr/bin/uv"
        mock_run_command.return_value = Mock(success=True)
        
        packages = ["numpy", "scipy", "torch", "transformers", "pyqt6", "pyaudio"]
        result = self.installer.install_packages(packages, "/test/venv")
        
        assert result is True
        # Should be called twice (batch size is 5)
        assert mock_run_command.call_count == 2
    
    @patch('shutil.which')
    @patch.object(MockDependencyInstaller, '_run_command')
    @patch.object(MockDependencyInstaller, '_verify_system_packages')
    def test_verify_installation_success(self, mock_verify_system, mock_run_command, mock_which):
        """Test successful installation verification"""
        mock_which.return_value = "/usr/bin/uv"
        mock_run_command.return_value = Mock(success=True)
        mock_verify_system.return_value = True
        
        result = self.installer.verify_installation()
        
        assert result is True
    
    def test_get_installation_log(self):
        """Test installation log retrieval"""
        # Add some mock results
        result1 = InstallationResult(True, "cmd1", "out1", "", 0, 1.0)
        result2 = InstallationResult(False, "cmd2", "", "err2", 1, 2.0)
        
        self.installer._installation_log = [result1, result2]
        
        log = self.installer.get_installation_log()
        
        assert len(log) == 2
        assert log[0] == result1
        assert log[1] == result2
        # Ensure it's a copy
        assert log is not self.installer._installation_log


class TestUbuntuInstaller:
    """Test UbuntuInstaller class"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.os_info = OSInfo(
            platform="linux",
            distribution="ubuntu",
            version="22.04",
            package_manager="apt",
            architecture="x86_64"
        )
        self.installer = UbuntuInstaller(self.os_info)
    
    def test_get_system_packages(self):
        """Test system packages list for Ubuntu"""
        packages = self.installer.get_system_packages()
        
        assert isinstance(packages, list)
        assert len(packages) > 0
        assert "build-essential" in packages
        assert "python3-dev" in packages
        assert "libasound2-dev" in packages
        assert "portaudio19-dev" in packages
    
    @patch.object(UbuntuInstaller, 'update_package_cache')
    @patch.object(UbuntuInstaller, '_run_command')
    def test_install_system_packages_success(self, mock_run_command, mock_update_cache):
        """Test successful system package installation"""
        mock_update_cache.return_value = True
        mock_run_command.return_value = Mock(success=True)
        
        packages = ["build-essential", "python3-dev"]
        result = self.installer.install_system_packages(packages)
        
        assert result is True
        mock_update_cache.assert_called_once()
        mock_run_command.assert_called_with(
            ["sudo", "apt", "install", "-y", "build-essential", "python3-dev"],
            timeout=600
        )
    
    @patch.object(UbuntuInstaller, '_run_command')
    def test_update_package_cache_success(self, mock_run_command):
        """Test successful package cache update"""
        mock_run_command.return_value = Mock(success=True)
        
        result = self.installer.update_package_cache()
        
        assert result is True
        mock_run_command.assert_called_with(["sudo", "apt", "update"], timeout=300)
    
    @patch.object(UbuntuInstaller, '_run_command')
    def test_verify_system_packages(self, mock_run_command):
        """Test system package verification"""
        mock_run_command.return_value = Mock(success=True)
        
        result = self.installer._verify_system_packages()
        
        assert result is True
        # Should check all required packages
        assert mock_run_command.call_count == len(self.installer.get_system_packages())


class TestMacOSInstaller:
    """Test MacOSInstaller class"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.os_info = OSInfo(
            platform="darwin",
            distribution="macos",
            version="13.0",
            package_manager="brew",
            architecture="arm64"
        )
        self.installer = MacOSInstaller(self.os_info)
    
    def test_get_system_packages(self):
        """Test system packages list for macOS"""
        packages = self.installer.get_system_packages()
        
        assert isinstance(packages, list)
        assert len(packages) > 0
        assert "python@3.11" in packages
        assert "portaudio" in packages
        assert "pkg-config" in packages
    
    @patch('shutil.which')
    @patch.object(MacOSInstaller, 'update_package_cache')
    @patch.object(MacOSInstaller, '_run_command')
    def test_install_system_packages_with_brew(self, mock_run_command, mock_update_cache, mock_which):
        """Test system package installation with existing Homebrew"""
        mock_which.return_value = "/opt/homebrew/bin/brew"
        mock_update_cache.return_value = True
        mock_run_command.return_value = Mock(success=True)
        
        packages = ["python@3.11", "portaudio"]
        result = self.installer.install_system_packages(packages)
        
        assert result is True
        mock_update_cache.assert_called_once()
        mock_run_command.assert_called_with(
            ["brew", "install", "python@3.11", "portaudio"],
            timeout=600
        )
    
    @patch('shutil.which')
    @patch.object(MacOSInstaller, '_install_homebrew')
    @patch.object(MacOSInstaller, 'update_package_cache')
    @patch.object(MacOSInstaller, '_run_command')
    def test_install_system_packages_install_brew_first(self, mock_run_command, mock_update_cache, mock_install_brew, mock_which):
        """Test system package installation with Homebrew installation"""
        mock_which.return_value = None  # Homebrew not installed
        mock_install_brew.return_value = True
        mock_update_cache.return_value = True
        mock_run_command.return_value = Mock(success=True)
        
        packages = ["python@3.11"]
        result = self.installer.install_system_packages(packages)
        
        assert result is True
        mock_install_brew.assert_called_once()
    
    @patch.object(MacOSInstaller, '_run_command')
    def test_update_package_cache_success(self, mock_run_command):
        """Test successful Homebrew update"""
        mock_run_command.return_value = Mock(success=True)
        
        result = self.installer.update_package_cache()
        
        assert result is True
        mock_run_command.assert_called_with(["brew", "update"], timeout=300)
    
    @patch.object(MacOSInstaller, '_run_command')
    @patch('os.path.exists')
    @patch('os.environ')
    def test_install_homebrew_success(self, mock_environ, mock_exists, mock_run_command):
        """Test successful Homebrew installation"""
        mock_run_command.return_value = Mock(success=True)
        mock_exists.return_value = True
        mock_environ.get.return_value = "/usr/bin"
        
        result = self.installer._install_homebrew()
        
        assert result is True
        mock_run_command.assert_called_once()
    
    @patch('shutil.which')
    @patch.object(MacOSInstaller, '_run_command')
    def test_verify_system_packages(self, mock_run_command, mock_which):
        """Test system package verification"""
        mock_which.return_value = "/opt/homebrew/bin/brew"
        mock_run_command.return_value = Mock(success=True)
        
        result = self.installer._verify_system_packages()
        
        assert result is True
        # Should check all required packages
        assert mock_run_command.call_count == len(self.installer.get_system_packages())


class TestFactoryFunctions:
    """Test factory and convenience functions"""
    
    def test_create_installer_ubuntu(self):
        """Test installer creation for Ubuntu"""
        system_info = Mock()
        system_info.os_info = OSInfo(
            platform="linux",
            distribution="ubuntu",
            version="22.04",
            package_manager="apt",
            architecture="x86_64"
        )
        
        installer = create_installer(system_info)
        
        assert isinstance(installer, UbuntuInstaller)
    
    def test_create_installer_macos(self):
        """Test installer creation for macOS"""
        system_info = Mock()
        system_info.os_info = OSInfo(
            platform="darwin",
            distribution="macos",
            version="13.0",
            package_manager="brew",
            architecture="arm64"
        )
        
        installer = create_installer(system_info)
        
        assert isinstance(installer, MacOSInstaller)
    
    def test_create_installer_unsupported(self):
        """Test installer creation for unsupported platform"""
        system_info = Mock()
        system_info.os_info = OSInfo(
            platform="windows",
            distribution="windows",
            version="11",
            package_manager="none",
            architecture="x86_64"
        )
        
        with pytest.raises(InstallationError, match="Unsupported platform"):
            create_installer(system_info)
    
    @patch('scripts.quick_start.dependency_installer.create_installer')
    def test_install_essential_dependencies_success(self, mock_create_installer):
        """Test successful essential dependencies installation"""
        mock_installer = Mock()
        mock_installer.get_system_packages.return_value = ["build-essential"]
        mock_installer.install_system_packages.return_value = True
        mock_installer.install_uv.return_value = True
        mock_installer.setup_python.return_value = True
        mock_installer.verify_installation.return_value = True
        mock_create_installer.return_value = mock_installer
        
        system_info = Mock()
        result = install_essential_dependencies(system_info)
        
        assert result is True
        mock_installer.install_system_packages.assert_called_once()
        mock_installer.install_uv.assert_called_once()
        mock_installer.setup_python.assert_called_once_with("3.11")
        mock_installer.verify_installation.assert_called_once()
    
    @patch('scripts.quick_start.dependency_installer.create_installer')
    @patch('os.path.join')
    def test_create_mako_environment_success(self, mock_path_join, mock_create_installer):
        """Test successful Mako environment creation"""
        mock_installer = Mock()
        mock_installer.create_venv.return_value = True
        mock_installer.install_packages.return_value = True
        mock_create_installer.return_value = mock_installer
        mock_path_join.return_value = "/test/install/venv"
        
        system_info = Mock()
        result = create_mako_environment("/test/install", system_info)
        
        assert result is True
        mock_installer.create_venv.assert_called_once_with("/test/install/venv", "3.11")
        mock_installer.install_packages.assert_called_once()
        
        # Check that core packages are included
        call_args = mock_installer.install_packages.call_args
        packages = call_args[0][0]
        assert "torch" in packages
        assert "pyqt6" in packages
        assert "pyaudio" in packages


@pytest.mark.integration
class TestDependencyInstallerIntegration:
    """Integration tests for dependency installer"""
    
    def test_ubuntu_installer_package_list_valid(self):
        """Test that Ubuntu installer package list is valid"""
        os_info = OSInfo(
            platform="linux",
            distribution="ubuntu",
            version="22.04",
            package_manager="apt",
            architecture="x86_64"
        )
        installer = UbuntuInstaller(os_info)
        
        packages = installer.get_system_packages()
        
        # Basic validation
        assert isinstance(packages, list)
        assert len(packages) > 0
        assert all(isinstance(pkg, str) for pkg in packages)
        assert all(len(pkg) > 0 for pkg in packages)
    
    def test_macos_installer_package_list_valid(self):
        """Test that macOS installer package list is valid"""
        os_info = OSInfo(
            platform="darwin",
            distribution="macos",
            version="13.0",
            package_manager="brew",
            architecture="arm64"
        )
        installer = MacOSInstaller(os_info)
        
        packages = installer.get_system_packages()
        
        # Basic validation
        assert isinstance(packages, list)
        assert len(packages) > 0
        assert all(isinstance(pkg, str) for pkg in packages)
        assert all(len(pkg) > 0 for pkg in packages)