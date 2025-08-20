"""
Unit tests for Quick Start Environment Setup Manager

Tests environment setup functionality with mocked file system operations.
"""

import pytest
import os
import tempfile
import shutil
from unittest.mock import Mock, patch, MagicMock, call
from pathlib import Path

from scripts.quick_start.environment_setup import (
    EnvironmentSetup,
    EnvironmentInfo,
    DirectoryStructure,
    EnvironmentSetupError,
    setup_mako_environment,
    create_mako_directories,
    verify_mako_environment
)
from scripts.quick_start.system_detector import SystemInfo, OSInfo, HardwareInfo, ResourceInfo, DependencyStatus
from scripts.quick_start.dependency_installer import InstallationProgress


@pytest.fixture
def mock_system_info():
    """Create mock system info"""
    return SystemInfo(
        os_info=OSInfo(
            platform="linux",
            distribution="ubuntu",
            version="22.04",
            package_manager="apt",
            architecture="x86_64"
        ),
        hardware_info=HardwareInfo(
            cpu_cores=4,
            cpu_frequency_mhz=2400.0,
            memory_gb=8.0,
            gpu_available=False,
            gpu_memory_gb=None,
            gpu_vendor=None,
            storage_gb=100.0,
            architecture="x86_64"
        ),
        resource_info=ResourceInfo(
            recommended_mode="standard",
            max_memory_usage_gb=3.2,
            enable_gpu=False,
            model_cache_size_gb=2.0,
            concurrent_processing=True,
            performance_tier="medium"
        ),
        dependency_status=DependencyStatus(
            python_version="3.11.5",
            python_compatible=True,
            uv_available=True,
            git_available=True,
            audio_system_available=True,
            gui_system_available=True,
            missing_system_packages=[]
        )
    )


@pytest.fixture
def mock_progress_callback():
    """Create mock progress callback"""
    return Mock()


@pytest.fixture
def temp_install_dir():
    """Create temporary installation directory"""
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    shutil.rmtree(temp_dir, ignore_errors=True)


class TestDirectoryStructure:
    """Test DirectoryStructure class"""
    
    def test_directory_structure_creation(self):
        """Test directory structure creation"""
        install_dir = "/test/install"
        structure = DirectoryStructure(
            install_dir=install_dir,
            venv_dir=f"{install_dir}/venv",
            config_dir=f"{install_dir}/config",
            cache_dir=f"{install_dir}/cache",
            log_dir=f"{install_dir}/logs",
            models_dir=f"{install_dir}/cache/models",
            temp_dir=f"{install_dir}/temp"
        )
        
        assert structure.install_dir == install_dir
        assert structure.venv_dir == f"{install_dir}/venv"
        assert structure.config_dir == f"{install_dir}/config"
        assert structure.cache_dir == f"{install_dir}/cache"
        assert structure.log_dir == f"{install_dir}/logs"
        assert structure.models_dir == f"{install_dir}/cache/models"
        assert structure.temp_dir == f"{install_dir}/temp"
    
    def test_get_all_paths(self):
        """Test getting all directory paths"""
        install_dir = "/test/install"
        structure = DirectoryStructure(
            install_dir=install_dir,
            venv_dir=f"{install_dir}/venv",
            config_dir=f"{install_dir}/config",
            cache_dir=f"{install_dir}/cache",
            log_dir=f"{install_dir}/logs",
            models_dir=f"{install_dir}/cache/models",
            temp_dir=f"{install_dir}/temp"
        )
        
        paths = structure.get_all_paths()
        assert len(paths) == 7
        assert install_dir in paths
        assert f"{install_dir}/venv" in paths
        assert f"{install_dir}/config" in paths


class TestEnvironmentSetup:
    """Test EnvironmentSetup class"""
    
    def test_init(self, mock_system_info, mock_progress_callback):
        """Test EnvironmentSetup initialization"""
        env_setup = EnvironmentSetup(mock_system_info, mock_progress_callback)
        
        assert env_setup.system_info == mock_system_info
        assert env_setup.progress_callback == mock_progress_callback
        assert env_setup.installer is not None
    
    @patch('scripts.quick_start.environment_setup.os.makedirs')
    @patch('scripts.quick_start.environment_setup.os.chmod')
    def test_create_directory_structure_success(self, mock_chmod, mock_makedirs, mock_system_info):
        """Test successful directory structure creation"""
        env_setup = EnvironmentSetup(mock_system_info)
        install_path = "/test/install"
        
        structure = env_setup._create_directory_structure(install_path)
        
        assert structure.install_dir == install_path
        assert structure.venv_dir == f"{install_path}/venv"
        assert structure.config_dir == f"{install_path}/config"
        
        # Check that makedirs was called for all directories
        assert mock_makedirs.call_count >= 7  # Main directories + subdirectories
        
        # Check that chmod was called (Linux system)
        assert mock_chmod.call_count >= 7
    
    @patch('scripts.quick_start.environment_setup.os.makedirs')
    def test_create_directory_structure_failure(self, mock_makedirs, mock_system_info):
        """Test directory structure creation failure"""
        mock_makedirs.side_effect = OSError("Permission denied")
        
        env_setup = EnvironmentSetup(mock_system_info)
        
        with pytest.raises(EnvironmentSetupError, match="Failed to create directory"):
            env_setup._create_directory_structure("/test/install")
    
    @patch('scripts.quick_start.environment_setup.shutil.which')
    @patch('scripts.quick_start.environment_setup.os.path.exists')
    @patch('scripts.quick_start.environment_setup.subprocess.run')
    def test_create_virtual_environment_success(self, mock_run, mock_exists, mock_which, mock_system_info):
        """Test successful virtual environment creation"""
        mock_which.return_value = "/usr/bin/uv"
        mock_exists.return_value = True
        mock_run.return_value = Mock(returncode=0, stdout="Python 3.11.5")
        
        env_setup = EnvironmentSetup(mock_system_info)
        env_setup.installer = Mock()
        env_setup.installer.create_venv.return_value = True
        
        result = env_setup._create_virtual_environment("/test/venv", "3.11")
        
        assert result["success"] is True
        assert result["venv_path"] == "/test/venv"
        assert "/test/venv/bin/python" in result["python_executable"]
        assert "Python 3.11.5" in result["python_version"]
    
    @patch('scripts.quick_start.environment_setup.shutil.which')
    def test_create_virtual_environment_no_uv(self, mock_which, mock_system_info):
        """Test virtual environment creation when uv is not available"""
        mock_which.return_value = None
        
        env_setup = EnvironmentSetup(mock_system_info)
        env_setup.installer = Mock()
        env_setup.installer.install_uv.return_value = False
        
        with pytest.raises(EnvironmentSetupError, match="Failed to install uv"):
            env_setup._create_virtual_environment("/test/venv", "3.11")
    
    @patch('scripts.quick_start.environment_setup.shutil.which')
    def test_create_virtual_environment_creation_failure(self, mock_which, mock_system_info):
        """Test virtual environment creation failure"""
        mock_which.return_value = "/usr/bin/uv"
        
        env_setup = EnvironmentSetup(mock_system_info)
        env_setup.installer = Mock()
        env_setup.installer.create_venv.return_value = False
        
        with pytest.raises(EnvironmentSetupError, match="Failed to create virtual environment"):
            env_setup._create_virtual_environment("/test/venv", "3.11")
    
    @patch('scripts.quick_start.environment_setup.os.makedirs')
    def test_setup_environment_variables(self, mock_makedirs, mock_system_info):
        """Test environment variables setup"""
        env_setup = EnvironmentSetup(mock_system_info)
        
        structure = DirectoryStructure(
            install_dir="/test/install",
            venv_dir="/test/install/venv",
            config_dir="/test/install/config",
            cache_dir="/test/install/cache",
            log_dir="/test/install/logs",
            models_dir="/test/install/cache/models",
            temp_dir="/test/install/temp"
        )
        
        env_vars = env_setup._setup_environment_variables(structure)
        
        assert env_vars["MAKO_INSTALL_DIR"] == "/test/install"
        assert env_vars["MAKO_CONFIG_DIR"] == "/test/install/config"
        assert env_vars["MAKO_CACHE_DIR"] == "/test/install/cache"
        assert env_vars["VIRTUAL_ENV"] == "/test/install/venv"
        assert env_vars["HF_HOME"] == "/test/install/cache/huggingface"
        assert env_vars["OMP_NUM_THREADS"] == "4"  # min(4, cpu_cores)
    
    def test_setup_environment_variables_gpu(self, mock_system_info):
        """Test environment variables setup with GPU"""
        # Modify system info to have GPU
        mock_system_info.hardware_info.gpu_available = True
        
        env_setup = EnvironmentSetup(mock_system_info)
        
        structure = DirectoryStructure(
            install_dir="/test/install",
            venv_dir="/test/install/venv",
            config_dir="/test/install/config",
            cache_dir="/test/install/cache",
            log_dir="/test/install/logs",
            models_dir="/test/install/cache/models",
            temp_dir="/test/install/temp"
        )
        
        env_vars = env_setup._setup_environment_variables(structure)
        
        assert env_vars["CUDA_CACHE_PATH"] == "/test/install/cache/cuda"
    
    @patch('scripts.quick_start.environment_setup.os.path.exists')
    @patch('scripts.quick_start.environment_setup.os.path.isdir')
    @patch('scripts.quick_start.environment_setup.subprocess.run')
    def test_verify_environment_success(self, mock_run, mock_isdir, mock_exists, mock_system_info):
        """Test successful environment verification"""
        mock_exists.return_value = True
        mock_isdir.return_value = True
        mock_run.return_value = Mock(returncode=0, stdout="Python 3.11.5")
        
        env_setup = EnvironmentSetup(mock_system_info)
        
        structure = DirectoryStructure(
            install_dir="/test/install",
            venv_dir="/test/install/venv",
            config_dir="/test/install/config",
            cache_dir="/test/install/cache",
            log_dir="/test/install/logs",
            models_dir="/test/install/cache/models",
            temp_dir="/test/install/temp"
        )
        
        with patch('builtins.open', create=True) as mock_open:
            mock_open.return_value.__enter__.return_value.write = Mock()
            with patch('scripts.quick_start.environment_setup.os.remove'):
                result = env_setup._verify_environment(structure, "/test/install/venv/bin/python")
        
        assert result is True
    
    @patch('scripts.quick_start.environment_setup.os.path.exists')
    def test_verify_environment_missing_directory(self, mock_exists, mock_system_info):
        """Test environment verification with missing directory"""
        mock_exists.return_value = False
        
        env_setup = EnvironmentSetup(mock_system_info)
        
        structure = DirectoryStructure(
            install_dir="/test/install",
            venv_dir="/test/install/venv",
            config_dir="/test/install/config",
            cache_dir="/test/install/cache",
            log_dir="/test/install/logs",
            models_dir="/test/install/cache/models",
            temp_dir="/test/install/temp"
        )
        
        result = env_setup._verify_environment(structure, "/test/install/venv/bin/python")
        
        assert result is False
    
    @patch('scripts.quick_start.environment_setup.os.path.exists')
    @patch('scripts.quick_start.environment_setup.os.path.isdir')
    @patch('scripts.quick_start.environment_setup.subprocess.run')
    def test_verify_environment_python_failure(self, mock_run, mock_isdir, mock_exists, mock_system_info):
        """Test environment verification with Python test failure"""
        mock_exists.return_value = True
        mock_isdir.return_value = True
        mock_run.return_value = Mock(returncode=1, stdout="")
        
        env_setup = EnvironmentSetup(mock_system_info)
        
        structure = DirectoryStructure(
            install_dir="/test/install",
            venv_dir="/test/install/venv",
            config_dir="/test/install/config",
            cache_dir="/test/install/cache",
            log_dir="/test/install/logs",
            models_dir="/test/install/cache/models",
            temp_dir="/test/install/temp"
        )
        
        result = env_setup._verify_environment(structure, "/test/install/venv/bin/python")
        
        assert result is False
    
    def test_report_progress(self, mock_system_info, mock_progress_callback):
        """Test progress reporting"""
        env_setup = EnvironmentSetup(mock_system_info, mock_progress_callback)
        
        env_setup._report_progress("Test step", 2, 5)
        
        mock_progress_callback.assert_called_once()
        call_args = mock_progress_callback.call_args[0][0]
        assert call_args.current_step == "Test step"
        assert call_args.completed_steps == 2
        assert call_args.total_steps == 5
        assert call_args.progress_percent == 40.0
    
    @patch('scripts.quick_start.environment_setup.shutil.rmtree')
    @patch('scripts.quick_start.environment_setup.os.path.exists')
    def test_cleanup_failed_setup_success(self, mock_exists, mock_rmtree, mock_system_info):
        """Test successful cleanup of failed setup"""
        mock_exists.return_value = True
        
        env_setup = EnvironmentSetup(mock_system_info)
        result = env_setup.cleanup_failed_setup("/test/install")
        
        assert result is True
        mock_rmtree.assert_called_once_with("/test/install")
    
    @patch('scripts.quick_start.environment_setup.shutil.rmtree')
    @patch('scripts.quick_start.environment_setup.os.path.exists')
    def test_cleanup_failed_setup_failure(self, mock_exists, mock_rmtree, mock_system_info):
        """Test cleanup failure"""
        mock_exists.return_value = True
        mock_rmtree.side_effect = OSError("Permission denied")
        
        env_setup = EnvironmentSetup(mock_system_info)
        result = env_setup.cleanup_failed_setup("/test/install")
        
        assert result is False


class TestEnvironmentSetupIntegration:
    """Integration tests for environment setup"""
    
    @patch('scripts.quick_start.environment_setup.EnvironmentSetup._create_directory_structure')
    @patch('scripts.quick_start.environment_setup.EnvironmentSetup._create_virtual_environment')
    @patch('scripts.quick_start.environment_setup.EnvironmentSetup._setup_environment_variables')
    @patch('scripts.quick_start.environment_setup.EnvironmentSetup._verify_environment')
    def test_setup_environment_success(self, mock_verify, mock_env_vars, mock_venv, mock_dirs, 
                                     mock_system_info, mock_progress_callback):
        """Test successful complete environment setup"""
        # Setup mocks
        mock_structure = DirectoryStructure(
            install_dir="/test/install",
            venv_dir="/test/install/venv",
            config_dir="/test/install/config",
            cache_dir="/test/install/cache",
            log_dir="/test/install/logs",
            models_dir="/test/install/cache/models",
            temp_dir="/test/install/temp"
        )
        mock_dirs.return_value = mock_structure
        mock_venv.return_value = {"python_executable": "/test/install/venv/bin/python"}
        mock_env_vars.return_value = {"MAKO_INSTALL_DIR": "/test/install"}
        mock_verify.return_value = True
        
        env_setup = EnvironmentSetup(mock_system_info, mock_progress_callback)
        result = env_setup.setup_environment("/test/install")
        
        assert result.success is True
        assert result.install_path == "/test/install"
        assert result.venv_path == "/test/install/venv"
        assert result.python_executable == "/test/install/venv/bin/python"
        assert result.error_message is None
        
        # Verify progress reporting (should be called at least 5 times)
        assert mock_progress_callback.call_count >= 5
    
    @patch('scripts.quick_start.environment_setup.EnvironmentSetup._create_directory_structure')
    def test_setup_environment_failure(self, mock_dirs, mock_system_info):
        """Test environment setup failure"""
        mock_dirs.side_effect = EnvironmentSetupError("Directory creation failed")
        
        env_setup = EnvironmentSetup(mock_system_info)
        result = env_setup.setup_environment("/test/install")
        
        assert result.success is False
        assert "Directory creation failed" in result.error_message
        assert result.install_path == "/test/install"


class TestConvenienceFunctions:
    """Test convenience functions"""
    
    @patch('scripts.quick_start.environment_setup.EnvironmentSetup')
    def test_setup_mako_environment(self, mock_env_setup_class, mock_system_info, mock_progress_callback):
        """Test setup_mako_environment convenience function"""
        mock_env_setup = Mock()
        mock_env_setup.setup_environment.return_value = EnvironmentInfo(
            install_path="/test/install",
            venv_path="/test/install/venv",
            config_path="/test/install/config",
            cache_path="/test/install/cache",
            log_path="/test/install/logs",
            python_executable="/test/install/venv/bin/python",
            environment_variables={}
        )
        mock_env_setup_class.return_value = mock_env_setup
        
        result = setup_mako_environment("/test/install", mock_system_info, "3.11", mock_progress_callback)
        
        mock_env_setup_class.assert_called_once_with(mock_system_info, mock_progress_callback)
        mock_env_setup.setup_environment.assert_called_once_with("/test/install", "3.11")
        assert result.install_path == "/test/install"
    
    @patch('scripts.quick_start.environment_setup.EnvironmentSetup')
    def test_create_mako_directories(self, mock_env_setup_class, mock_system_info):
        """Test create_mako_directories convenience function"""
        mock_env_setup = Mock()
        mock_structure = DirectoryStructure(
            install_dir="/test/install",
            venv_dir="/test/install/venv",
            config_dir="/test/install/config",
            cache_dir="/test/install/cache",
            log_dir="/test/install/logs",
            models_dir="/test/install/cache/models",
            temp_dir="/test/install/temp"
        )
        mock_env_setup.create_directory_structure.return_value = mock_structure
        mock_env_setup_class.return_value = mock_env_setup
        
        result = create_mako_directories("/test/install", mock_system_info)
        
        mock_env_setup_class.assert_called_once_with(mock_system_info)
        mock_env_setup.create_directory_structure.assert_called_once_with("/test/install")
        assert result.install_dir == "/test/install"
    
    @patch('scripts.quick_start.environment_setup.EnvironmentSetup')
    def test_verify_mako_environment(self, mock_env_setup_class, mock_system_info):
        """Test verify_mako_environment convenience function"""
        mock_env_setup = Mock()
        mock_env_setup.verify_environment.return_value = True
        mock_env_setup_class.return_value = mock_env_setup
        
        result = verify_mako_environment("/test/install", mock_system_info)
        
        mock_env_setup_class.assert_called_once_with(mock_system_info)
        mock_env_setup.verify_environment.assert_called_once()
        assert result is True
    
    @patch('scripts.quick_start.environment_setup.EnvironmentSetup')
    def test_verify_mako_environment_exception(self, mock_env_setup_class, mock_system_info):
        """Test verify_mako_environment with exception"""
        mock_env_setup_class.side_effect = Exception("Test error")
        
        result = verify_mako_environment("/test/install", mock_system_info)
        
        assert result is False


class TestWindowsSupport:
    """Test Windows-specific functionality"""
    
    def test_windows_python_executable_path(self):
        """Test Windows Python executable path"""
        windows_system_info = SystemInfo(
            os_info=OSInfo(
                platform="windows",
                distribution="windows",
                version="10",
                package_manager="none",
                architecture="x86_64"
            ),
            hardware_info=HardwareInfo(
                cpu_cores=4,
                cpu_frequency_mhz=2400.0,
                memory_gb=8.0,
                gpu_available=False,
                gpu_memory_gb=None,
                gpu_vendor=None,
                storage_gb=100.0,
                architecture="x86_64"
            ),
            resource_info=ResourceInfo(
                recommended_mode="standard",
                max_memory_usage_gb=3.2,
                enable_gpu=False,
                model_cache_size_gb=2.0,
                concurrent_processing=True,
                performance_tier="medium"
            ),
            dependency_status=DependencyStatus(
                python_version="3.11.5",
                python_compatible=True,
                uv_available=True,
                git_available=True,
                audio_system_available=True,
                gui_system_available=True,
                missing_system_packages=[]
            )
        )
        
        with patch('scripts.quick_start.environment_setup.create_installer') as mock_create_installer:
            mock_installer = Mock()
            mock_create_installer.return_value = mock_installer
            env_setup = EnvironmentSetup(windows_system_info)
            
            with patch('scripts.quick_start.environment_setup.shutil.which', return_value="C:\\uv.exe"):
                with patch('scripts.quick_start.environment_setup.os.path.exists', return_value=True):
                    with patch('scripts.quick_start.environment_setup.subprocess.run') as mock_run:
                        mock_run.return_value = Mock(returncode=0, stdout="Python 3.11.5")
                        
                        env_setup.installer = Mock()
                        env_setup.installer.create_venv.return_value = True
                        
                        result = env_setup._create_virtual_environment("C:\\test\\venv", "3.11")
                        
                        assert "Scripts" in result["python_executable"]
                        assert "python.exe" in result["python_executable"]
                        assert "Scripts" in result["pip_executable"]
                        assert "pip.exe" in result["pip_executable"]


if __name__ == "__main__":
    pytest.main([__file__])