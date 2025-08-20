"""Unit tests for Qt dependency validation system."""

import os
import subprocess
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import pytest

from src.gui.dependency_validator import (
    QtDependencyValidator,
    LibraryCheck,
    PackageCheck
)
from src.gui.platform_models import DependencyStatus


class TestQtDependencyValidator:
    """Test cases for QtDependencyValidator."""
    
    @pytest.fixture
    def validator(self):
        """Create a QtDependencyValidator instance for testing."""
        return QtDependencyValidator()
    
    @pytest.fixture
    def mock_subprocess_success(self):
        """Mock successful subprocess calls."""
        mock_result = Mock()
        mock_result.returncode = 0
        mock_result.stdout = "mock output"
        return mock_result
    
    @pytest.fixture
    def mock_subprocess_failure(self):
        """Mock failed subprocess calls."""
        mock_result = Mock()
        mock_result.returncode = 1
        mock_result.stdout = ""
        mock_result.stderr = "not found"
        return mock_result

    @pytest.mark.unit
    def test_init_detects_package_managers(self, validator):
        """Test that validator detects available package managers."""
        assert isinstance(validator._package_managers, dict)
        # Should have at least one package manager on most systems
        # In test environment, this might be empty, which is fine
    
    @pytest.mark.unit
    def test_init_gets_qt_library_paths(self, validator):
        """Test that validator gets Qt library paths."""
        assert isinstance(validator._qt_lib_paths, list)
        # Paths list can be empty in test environment
    
    @pytest.mark.unit
    @patch('subprocess.run')
    def test_check_library_availability_with_pkg_config_success(
        self, mock_run, validator, mock_subprocess_success
    ):
        """Test successful library check via pkg-config."""
        # Mock pkg-config responses
        mock_run.side_effect = [
            mock_subprocess_success,  # --exists check
            Mock(returncode=0, stdout="-L/usr/lib -lxcb"),  # --libs
            Mock(returncode=0, stdout="1.14")  # --modversion
        ]
        
        result = validator._check_library_availability('xcb')
        
        assert isinstance(result, LibraryCheck)
        assert result.name == 'xcb'
        assert result.available is True
        assert result.path == "-L/usr/lib -lxcb"
        assert result.version == "1.14"
        assert result.error is None
    
    @pytest.mark.unit
    @patch('subprocess.run')
    def test_check_library_availability_with_pkg_config_failure(
        self, mock_run, validator, mock_subprocess_failure
    ):
        """Test library check failure via pkg-config."""
        mock_run.return_value = mock_subprocess_failure
        
        with patch.object(validator, '_find_library_file', return_value=None):
            result = validator._check_library_availability('nonexistent-lib')
        
        assert isinstance(result, LibraryCheck)
        assert result.name == 'nonexistent-lib'
        assert result.available is False
        assert result.error is not None
    
    @pytest.mark.unit
    @patch('subprocess.run')
    def test_check_library_availability_fallback_to_file_search(
        self, mock_run, validator, mock_subprocess_failure
    ):
        """Test fallback to direct file search when pkg-config fails."""
        mock_run.return_value = mock_subprocess_failure
        mock_path = Path('/usr/lib/libxcb.so.1')
        
        with patch.object(validator, '_find_library_file', return_value=mock_path):
            result = validator._check_library_availability('xcb')
        
        assert result.available is True
        assert result.path == str(mock_path)
    
    @pytest.mark.unit
    @patch('pathlib.Path.exists')
    @patch('pathlib.Path.glob')
    def test_find_library_file_success(self, mock_glob, mock_exists, validator):
        """Test successful library file finding."""
        mock_exists.return_value = True
        mock_glob.return_value = [Path('/usr/lib/libxcb.so.1')]
        
        result = validator._find_library_file('xcb')
        
        assert result == Path('/usr/lib/libxcb.so.1')
    
    @pytest.mark.unit
    @patch('pathlib.Path.exists')
    def test_find_library_file_not_found(self, mock_exists, validator):
        """Test library file not found."""
        mock_exists.return_value = False
        
        result = validator._find_library_file('nonexistent')
        
        assert result is None
    
    @pytest.mark.unit
    @patch('subprocess.run')
    def test_check_package_installed_dpkg_success(self, mock_run, validator):
        """Test successful package check with dpkg."""
        mock_run.return_value = Mock(
            returncode=0,
            stdout="ii  libxcb1-dev  1.14-3ubuntu3  amd64  X C Binding"
        )
        
        with patch('shutil.which', return_value='/usr/bin/dpkg'):
            validator._package_managers = {'dpkg': 'apt-get install {package}'}
            result = validator._check_package_installed('libxcb1-dev')
        
        assert isinstance(result, PackageCheck)
        assert result.name == 'libxcb1-dev'
        assert result.installed is True
        assert result.version == '1.14-3ubuntu3'
        assert result.manager == 'dpkg'
    
    @pytest.mark.unit
    @patch('subprocess.run')
    def test_check_package_installed_rpm_success(self, mock_run, validator):
        """Test successful package check with rpm."""
        mock_run.return_value = Mock(
            returncode=0,
            stdout="libxcb-devel-1.14-1.fc35.x86_64"
        )
        
        with patch('shutil.which', return_value='/usr/bin/rpm'):
            validator._package_managers = {'rpm': 'dnf install {package}'}
            result = validator._check_package_installed('libxcb-devel')
        
        assert result.installed is True
        assert result.version == '1.14-1.fc35.x86_64'
        assert result.manager == 'rpm'
    
    @pytest.mark.unit
    @patch('subprocess.run')
    def test_check_package_installed_pacman_success(self, mock_run, validator):
        """Test successful package check with pacman."""
        mock_run.return_value = Mock(
            returncode=0,
            stdout="libxcb 1.14-1"
        )
        
        with patch('shutil.which', return_value='/usr/bin/pacman'):
            validator._package_managers = {'pacman': 'pacman -S {package}'}
            result = validator._check_package_installed('libxcb')
        
        assert result.installed is True
        assert result.version == '1.14-1'
        assert result.manager == 'pacman'
    
    @pytest.mark.unit
    @patch('subprocess.run')
    def test_check_package_installed_not_found(self, mock_run, validator):
        """Test package not found."""
        mock_run.return_value = Mock(returncode=1, stdout="", stderr="not found")
        
        result = validator._check_package_installed('nonexistent-package')
        
        assert result.installed is False
        assert result.manager is None
    
    @pytest.mark.unit
    def test_check_xcb_dependencies(self, validator):
        """Test XCB dependencies check."""
        with patch.object(validator, '_check_library_availability') as mock_check:
            mock_check.return_value = LibraryCheck('xcb', True)
            
            result = validator.check_xcb_dependencies()
        
        assert isinstance(result, dict)
        assert 'xcb' in result
        assert 'xcb-cursor' in result
        assert 'xcb-xinerama' in result
        # Should check all expected XCB libraries
        expected_libs = [
            'xcb', 'xcb-cursor', 'xcb-xinerama', 'xcb-randr',
            'xcb-render', 'xcb-shape', 'xcb-sync', 'xcb-xfixes',
            'xcb-icccm', 'xcb-image', 'xcb-keysyms', 'xcb-util'
        ]
        for lib in expected_libs:
            assert lib in result
    
    @pytest.mark.unit
    def test_check_wayland_dependencies(self, validator):
        """Test Wayland dependencies check."""
        with patch.object(validator, '_check_library_availability') as mock_check:
            mock_check.return_value = LibraryCheck('wayland-client', True)
            
            result = validator.check_wayland_dependencies()
        
        assert isinstance(result, dict)
        expected_libs = ['wayland-client', 'wayland-cursor', 'wayland-egl', 'xkbcommon']
        for lib in expected_libs:
            assert lib in result
    
    @pytest.mark.unit
    def test_check_x11_dependencies(self, validator):
        """Test X11 dependencies check."""
        with patch.object(validator, '_check_library_availability') as mock_check:
            mock_check.return_value = LibraryCheck('X11', True)
            
            result = validator.check_x11_dependencies()
        
        assert isinstance(result, dict)
        expected_libs = [
            'X11', 'Xext', 'Xrender', 'Xrandr', 'Xinerama',
            'Xcursor', 'Xfixes', 'Xi', 'Xtst'
        ]
        for lib in expected_libs:
            assert lib in result
    
    @pytest.mark.unit
    def test_check_system_packages(self, validator):
        """Test system packages check."""
        packages = ['libxcb1-dev', 'libwayland-dev']
        
        with patch.object(validator, '_check_package_installed') as mock_check:
            mock_check.return_value = PackageCheck('test-package', True)
            
            result = validator.check_system_packages(packages)
        
        assert isinstance(result, dict)
        assert len(result) == len(packages)
        for package in packages:
            assert package in result
    
    @pytest.mark.unit
    @patch('pathlib.Path.exists')
    @patch('pathlib.Path.glob')
    def test_get_qt_platform_plugins(self, mock_glob, mock_exists, validator):
        """Test Qt platform plugins detection."""
        mock_exists.return_value = True
        mock_glob.return_value = [
            Path('/usr/lib/qt6/plugins/platforms/libqxcb.so'),
            Path('/usr/lib/qt6/plugins/platforms/libqwayland.so')
        ]
        
        validator._qt_lib_paths = ['/usr/lib/qt6']
        
        result = validator.get_qt_platform_plugins()
        
        assert isinstance(result, list)
        assert 'xcb' in result
        assert 'wayland' in result
    
    @pytest.mark.unit
    @patch('shutil.which')
    def test_detect_package_managers(self, mock_which, validator):
        """Test package manager detection."""
        # Test with dpkg available
        mock_which.side_effect = lambda cmd: '/usr/bin/dpkg' if cmd == 'dpkg' else None
        
        managers = validator._detect_package_managers()
        
        assert 'dpkg' in managers
        assert managers['dpkg'] == 'apt-get install {package}'
    
    @pytest.mark.unit
    @patch('subprocess.run')
    @patch('pathlib.Path.exists')
    def test_get_qt_library_paths(self, mock_exists, mock_run, validator):
        """Test Qt library paths detection."""
        mock_exists.return_value = True
        mock_run.return_value = Mock(returncode=0, stdout='/usr/lib/qt6')
        
        paths = validator._get_qt_library_paths()
        
        assert isinstance(paths, list)
        # Should include standard paths that exist
        assert any('/usr/lib/qt' in path for path in paths)
    
    @pytest.mark.unit
    def test_identify_missing_packages(self, validator):
        """Test missing packages identification."""
        xcb_status = {
            'xcb': LibraryCheck('xcb', True),
            'xcb-cursor': LibraryCheck('xcb-cursor', False)
        }
        wayland_status = {
            'wayland-client': LibraryCheck('wayland-client', False)
        }
        x11_status = {
            'X11': LibraryCheck('X11', True)
        }
        
        missing = validator._identify_missing_packages(
            xcb_status, wayland_status, x11_status
        )
        
        assert isinstance(missing, list)
        assert 'libxcb-cursor-dev' in missing
        assert 'libwayland-dev' in missing
    
    @pytest.mark.unit
    def test_generate_installation_commands(self, validator):
        """Test installation commands generation."""
        missing_packages = ['libxcb-cursor-dev', 'libwayland-dev']
        
        commands = validator._generate_installation_commands(missing_packages)
        
        assert isinstance(commands, dict)
        assert 'debian' in commands
        assert 'redhat' in commands
        assert 'arch' in commands
        assert 'sudo apt-get' in commands['debian']
        assert 'sudo dnf' in commands['redhat']
        assert 'sudo pacman' in commands['arch']
    
    @pytest.mark.unit
    def test_generate_installation_commands_empty_packages(self, validator):
        """Test installation commands with no missing packages."""
        commands = validator._generate_installation_commands([])
        
        assert commands == {}
    
    @pytest.mark.unit
    def test_validate_all_dependencies_integration(self, validator):
        """Test complete dependency validation integration."""
        # Mock all the dependency checks
        with patch.object(validator, 'check_xcb_dependencies') as mock_xcb, \
             patch.object(validator, 'check_wayland_dependencies') as mock_wayland, \
             patch.object(validator, 'check_x11_dependencies') as mock_x11, \
             patch.object(validator, '_identify_missing_packages') as mock_missing, \
             patch.object(validator, '_generate_installation_commands') as mock_commands:
            
            # Setup mock returns
            mock_xcb.return_value = {'xcb-cursor': LibraryCheck('xcb-cursor', True)}
            mock_wayland.return_value = {'wayland-client': LibraryCheck('wayland-client', True)}
            mock_x11.return_value = {'X11': LibraryCheck('X11', True)}
            mock_missing.return_value = []
            mock_commands.return_value = {}
            
            result = validator.validate_all_dependencies()
        
        assert isinstance(result, DependencyStatus)
        assert result.xcb_cursor_available is True
        assert result.wayland_available is True
        assert result.x11_available is True
        assert result.missing_packages == []
        assert result.installation_commands == {}


class TestLibraryCheck:
    """Test cases for LibraryCheck dataclass."""
    
    @pytest.mark.unit
    def test_library_check_creation(self):
        """Test LibraryCheck creation with all fields."""
        check = LibraryCheck(
            name='xcb',
            available=True,
            path='/usr/lib/libxcb.so',
            version='1.14',
            error=None
        )
        
        assert check.name == 'xcb'
        assert check.available is True
        assert check.path == '/usr/lib/libxcb.so'
        assert check.version == '1.14'
        assert check.error is None
    
    @pytest.mark.unit
    def test_library_check_minimal(self):
        """Test LibraryCheck creation with minimal fields."""
        check = LibraryCheck(name='test', available=False)
        
        assert check.name == 'test'
        assert check.available is False
        assert check.path is None
        assert check.version is None
        assert check.error is None


class TestPackageCheck:
    """Test cases for PackageCheck dataclass."""
    
    @pytest.mark.unit
    def test_package_check_creation(self):
        """Test PackageCheck creation with all fields."""
        check = PackageCheck(
            name='libxcb-dev',
            installed=True,
            version='1.14-3',
            manager='dpkg'
        )
        
        assert check.name == 'libxcb-dev'
        assert check.installed is True
        assert check.version == '1.14-3'
        assert check.manager == 'dpkg'
    
    @pytest.mark.unit
    def test_package_check_minimal(self):
        """Test PackageCheck creation with minimal fields."""
        check = PackageCheck(name='test', installed=False)
        
        assert check.name == 'test'
        assert check.installed is False
        assert check.version is None
        assert check.manager is None


class TestMockedSystemStates:
    """Test dependency validator with various mocked system states."""
    
    @pytest.fixture
    def validator(self):
        """Create validator for mocked system tests."""
        return QtDependencyValidator()
    
    @pytest.mark.unit
    def test_ubuntu_system_state(self, validator):
        """Test validation on mocked Ubuntu system."""
        with patch('shutil.which') as mock_which, \
             patch('subprocess.run') as mock_run:
            
            # Mock Ubuntu system with dpkg
            mock_which.side_effect = lambda cmd: '/usr/bin/dpkg' if cmd == 'dpkg' else None
            
            # Mock successful pkg-config for some libraries
            def mock_subprocess(*args, **kwargs):
                if 'pkg-config' in args[0] and '--exists' in args[0]:
                    if 'xcb' in args[0][-1]:
                        return Mock(returncode=0)
                    else:
                        return Mock(returncode=1)
                elif 'dpkg' in args[0]:
                    return Mock(returncode=0, stdout="ii  libxcb1-dev  1.14-3  amd64")
                return Mock(returncode=1)
            
            mock_run.side_effect = mock_subprocess
            
            result = validator.validate_all_dependencies()
            
            assert isinstance(result, DependencyStatus)
            # Should detect some XCB availability
    
    @pytest.mark.unit
    def test_fedora_system_state(self, validator):
        """Test validation on mocked Fedora system."""
        with patch('shutil.which') as mock_which, \
             patch('subprocess.run') as mock_run:
            
            # Mock Fedora system with rpm and dnf
            def mock_which_cmd(cmd):
                if cmd in ['rpm', 'dnf']:
                    return f'/usr/bin/{cmd}'
                return None
            
            mock_which.side_effect = mock_which_cmd
            
            # Mock rpm package queries
            def mock_subprocess(*args, **kwargs):
                if 'rpm' in args[0] and '-q' in args[0]:
                    return Mock(returncode=0, stdout="libxcb-devel-1.14-1.fc35")
                return Mock(returncode=1)
            
            mock_run.side_effect = mock_subprocess
            
            # Reinitialize to pick up new package managers
            validator._package_managers = validator._detect_package_managers()
            
            result = validator.check_system_packages(['libxcb-devel'])
            
            assert 'libxcb-devel' in result
            assert result['libxcb-devel'].installed is True
    
    @pytest.mark.unit
    def test_arch_system_state(self, validator):
        """Test validation on mocked Arch Linux system."""
        with patch('shutil.which') as mock_which, \
             patch('subprocess.run') as mock_run:
            
            # Mock Arch system with pacman
            mock_which.side_effect = lambda cmd: '/usr/bin/pacman' if cmd == 'pacman' else None
            
            # Mock pacman package queries
            def mock_subprocess(*args, **kwargs):
                if 'pacman' in args[0] and '-Q' in args[0]:
                    return Mock(returncode=0, stdout="libxcb 1.14-1")
                return Mock(returncode=1)
            
            mock_run.side_effect = mock_subprocess
            
            validator._package_managers = validator._detect_package_managers()
            
            result = validator.check_system_packages(['libxcb'])
            
            assert 'libxcb' in result
            assert result['libxcb'].installed is True
    
    @pytest.mark.unit
    def test_minimal_system_state(self, validator):
        """Test validation on system with minimal dependencies."""
        with patch('shutil.which', return_value=None), \
             patch('subprocess.run') as mock_run, \
             patch.object(validator, '_find_library_file', return_value=None):
            
            # Mock all subprocess calls to fail
            mock_run.return_value = Mock(returncode=1, stdout="", stderr="not found")
            
            result = validator.validate_all_dependencies()
            
            assert isinstance(result, DependencyStatus)
            assert result.xcb_cursor_available is False
            assert result.wayland_available is False
            assert result.x11_available is False
            assert len(result.missing_packages) > 0
    
    @pytest.mark.unit
    def test_fully_equipped_system_state(self, validator):
        """Test validation on system with all dependencies available."""
        with patch('subprocess.run') as mock_run, \
             patch.object(validator, '_find_library_file') as mock_find:
            
            # Mock all pkg-config calls to succeed
            def mock_subprocess(*args, **kwargs):
                if 'pkg-config' in args[0] and '--exists' in args[0]:
                    return Mock(returncode=0)
                elif 'pkg-config' in args[0] and '--libs' in args[0]:
                    return Mock(returncode=0, stdout="-L/usr/lib -ltest")
                elif 'pkg-config' in args[0] and '--modversion' in args[0]:
                    return Mock(returncode=0, stdout="1.0.0")
                return Mock(returncode=0)
            
            mock_run.side_effect = mock_subprocess
            mock_find.return_value = Path('/usr/lib/libtest.so')
            
            result = validator.validate_all_dependencies()
            
            assert isinstance(result, DependencyStatus)
            assert result.xcb_cursor_available is True
            assert result.wayland_available is True
            assert result.x11_available is True
            assert len(result.missing_packages) == 0