"""Qt dependency validation system for platform compatibility.

This module provides utilities for detecting and validating Qt platform dependencies,
including xcb-cursor libraries, Wayland support, and system package availability.
"""

import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
import logging
import shutil

from src.gui.platform_models import DependencyStatus


logger = logging.getLogger(__name__)


@dataclass
class LibraryCheck:
    """Result of a library availability check."""
    name: str
    available: bool
    path: Optional[str] = None
    version: Optional[str] = None
    error: Optional[str] = None


@dataclass
class PackageCheck:
    """Result of a system package check."""
    name: str
    installed: bool
    version: Optional[str] = None
    manager: Optional[str] = None  # apt, yum, dnf, pacman, etc.


class QtDependencyValidator:
    """Validates Qt platform dependencies and system packages."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self._package_managers = self._detect_package_managers()
        self._qt_lib_paths = self._get_qt_library_paths()
    
    def validate_all_dependencies(self) -> DependencyStatus:
        """Validate all Qt platform dependencies.
        
        Returns:
            DependencyStatus with comprehensive dependency information
        """
        self.logger.info("Starting comprehensive Qt dependency validation")
        
        # Check core Qt libraries
        xcb_status = self.check_xcb_dependencies()
        wayland_status = self.check_wayland_dependencies()
        x11_status = self.check_x11_dependencies()
        
        # Detect missing packages
        missing_packages = self._identify_missing_packages(
            xcb_status, wayland_status, x11_status
        )
        
        # Generate installation commands
        installation_commands = self._generate_installation_commands(missing_packages)
        
        return DependencyStatus(
            xcb_cursor_available=xcb_status.get('xcb-cursor', LibraryCheck('xcb-cursor', False)).available,
            wayland_available=wayland_status.get('wayland-client', LibraryCheck('wayland-client', False)).available,
            x11_available=x11_status.get('X11', LibraryCheck('X11', False)).available,
            missing_packages=missing_packages,
            installation_commands=installation_commands
        )
    
    def check_xcb_dependencies(self) -> Dict[str, LibraryCheck]:
        """Check XCB-related library dependencies.
        
        Returns:
            Dictionary mapping library names to LibraryCheck results
        """
        xcb_libraries = [
            'xcb',
            'xcb-cursor',
            'xcb-xinerama',
            'xcb-randr',
            'xcb-render',
            'xcb-shape',
            'xcb-sync',
            'xcb-xfixes',
            'xcb-icccm',
            'xcb-image',
            'xcb-keysyms',
            'xcb-util'
        ]
        
        results = {}
        for lib_name in xcb_libraries:
            results[lib_name] = self._check_library_availability(lib_name)
        
        self.logger.info(f"XCB dependency check completed: {len([r for r in results.values() if r.available])}/{len(results)} available")
        return results
    
    def check_wayland_dependencies(self) -> Dict[str, LibraryCheck]:
        """Check Wayland-related library dependencies.
        
        Returns:
            Dictionary mapping library names to LibraryCheck results
        """
        wayland_libraries = [
            'wayland-client',
            'wayland-cursor',
            'wayland-egl',
            'xkbcommon'
        ]
        
        results = {}
        for lib_name in wayland_libraries:
            results[lib_name] = self._check_library_availability(lib_name)
        
        self.logger.info(f"Wayland dependency check completed: {len([r for r in results.values() if r.available])}/{len(results)} available")
        return results
    
    def check_x11_dependencies(self) -> Dict[str, LibraryCheck]:
        """Check X11-related library dependencies.
        
        Returns:
            Dictionary mapping library names to LibraryCheck results
        """
        x11_libraries = [
            'X11',
            'Xext',
            'Xrender',
            'Xrandr',
            'Xinerama',
            'Xcursor',
            'Xfixes',
            'Xi',
            'Xtst'
        ]
        
        results = {}
        for lib_name in x11_libraries:
            results[lib_name] = self._check_library_availability(lib_name)
        
        self.logger.info(f"X11 dependency check completed: {len([r for r in results.values() if r.available])}/{len(results)} available")
        return results
    
    def check_system_packages(self, package_names: List[str]) -> Dict[str, PackageCheck]:
        """Check if system packages are installed.
        
        Args:
            package_names: List of package names to check
            
        Returns:
            Dictionary mapping package names to PackageCheck results
        """
        results = {}
        
        for package_name in package_names:
            results[package_name] = self._check_package_installed(package_name)
        
        return results
    
    def get_qt_platform_plugins(self) -> List[str]:
        """Get list of available Qt platform plugins.
        
        Returns:
            List of available platform plugin names
        """
        plugins = []
        
        # Check Qt plugin directories
        for qt_path in self._qt_lib_paths:
            plugin_dir = Path(qt_path) / "plugins" / "platforms"
            if plugin_dir.exists():
                for plugin_file in plugin_dir.glob("libq*.so"):
                    plugin_name = plugin_file.stem.replace("libq", "").replace("platform", "")
                    if plugin_name not in plugins:
                        plugins.append(plugin_name)
        
        # Also check QT_PLUGIN_PATH environment variable
        qt_plugin_path = os.environ.get('QT_PLUGIN_PATH', '')
        if qt_plugin_path:
            for path in qt_plugin_path.split(':'):
                plugin_dir = Path(path) / "platforms"
                if plugin_dir.exists():
                    for plugin_file in plugin_dir.glob("libq*.so"):
                        plugin_name = plugin_file.stem.replace("libq", "").replace("platform", "")
                        if plugin_name not in plugins:
                            plugins.append(plugin_name)
        
        self.logger.info(f"Found Qt platform plugins: {plugins}")
        return plugins
    
    def _check_library_availability(self, lib_name: str) -> LibraryCheck:
        """Check if a library is available on the system.
        
        Args:
            lib_name: Name of the library to check
            
        Returns:
            LibraryCheck with availability information
        """
        try:
            # Try pkg-config first
            result = subprocess.run(
                ['pkg-config', '--exists', lib_name],
                capture_output=True,
                timeout=5
            )
            
            if result.returncode == 0:
                # Get library path and version
                path_result = subprocess.run(
                    ['pkg-config', '--libs', lib_name],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                version_result = subprocess.run(
                    ['pkg-config', '--modversion', lib_name],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                
                return LibraryCheck(
                    name=lib_name,
                    available=True,
                    path=path_result.stdout.strip() if path_result.returncode == 0 else None,
                    version=version_result.stdout.strip() if version_result.returncode == 0 else None
                )
        
        except (subprocess.TimeoutExpired, FileNotFoundError) as e:
            self.logger.debug(f"pkg-config check failed for {lib_name}: {e}")
        
        # Fallback: try to find library files directly
        lib_found = self._find_library_file(lib_name)
        if lib_found:
            return LibraryCheck(
                name=lib_name,
                available=True,
                path=str(lib_found)
            )
        
        return LibraryCheck(
            name=lib_name,
            available=False,
            error=f"Library {lib_name} not found via pkg-config or direct search"
        )
    
    def _find_library_file(self, lib_name: str) -> Optional[Path]:
        """Find library file in standard system locations.
        
        Args:
            lib_name: Name of the library to find
            
        Returns:
            Path to library file if found, None otherwise
        """
        # Standard library search paths
        search_paths = [
            '/usr/lib',
            '/usr/lib64',
            '/usr/local/lib',
            '/usr/local/lib64',
            '/lib',
            '/lib64'
        ]
        
        # Add paths from LD_LIBRARY_PATH
        ld_library_path = os.environ.get('LD_LIBRARY_PATH', '')
        if ld_library_path:
            search_paths.extend(ld_library_path.split(':'))
        
        # Common library filename patterns
        patterns = [
            f'lib{lib_name}.so*',
            f'{lib_name}.so*',
            f'lib{lib_name}*.so*'
        ]
        
        for search_path in search_paths:
            path_obj = Path(search_path)
            if not path_obj.exists():
                continue
                
            for pattern in patterns:
                matches = list(path_obj.glob(pattern))
                if matches:
                    return matches[0]  # Return first match
        
        return None
    
    def _check_package_installed(self, package_name: str) -> PackageCheck:
        """Check if a system package is installed.
        
        Args:
            package_name: Name of the package to check
            
        Returns:
            PackageCheck with installation status
        """
        for manager, cmd_template in self._package_managers.items():
            try:
                if manager == 'dpkg':
                    # Debian/Ubuntu
                    result = subprocess.run(
                        ['dpkg', '-l', package_name],
                        capture_output=True,
                        text=True,
                        timeout=10
                    )
                    if result.returncode == 0 and 'ii' in result.stdout:
                        # Extract version from dpkg output
                        lines = result.stdout.strip().split('\n')
                        for line in lines:
                            if package_name in line and line.startswith('ii'):
                                parts = line.split()
                                version = parts[2] if len(parts) > 2 else None
                                return PackageCheck(
                                    name=package_name,
                                    installed=True,
                                    version=version,
                                    manager=manager
                                )
                
                elif manager == 'rpm':
                    # Red Hat/CentOS/Fedora
                    result = subprocess.run(
                        ['rpm', '-q', package_name],
                        capture_output=True,
                        text=True,
                        timeout=10
                    )
                    if result.returncode == 0:
                        version = result.stdout.strip().replace(f'{package_name}-', '')
                        return PackageCheck(
                            name=package_name,
                            installed=True,
                            version=version,
                            manager=manager
                        )
                
                elif manager == 'pacman':
                    # Arch Linux
                    result = subprocess.run(
                        ['pacman', '-Q', package_name],
                        capture_output=True,
                        text=True,
                        timeout=10
                    )
                    if result.returncode == 0:
                        parts = result.stdout.strip().split()
                        version = parts[1] if len(parts) > 1 else None
                        return PackageCheck(
                            name=package_name,
                            installed=True,
                            version=version,
                            manager=manager
                        )
            
            except (subprocess.TimeoutExpired, FileNotFoundError):
                continue
        
        return PackageCheck(
            name=package_name,
            installed=False,
            manager=None
        )
    
    def _detect_package_managers(self) -> Dict[str, str]:
        """Detect available package managers on the system.
        
        Returns:
            Dictionary mapping manager names to command templates
        """
        managers = {}
        
        # Check for common package managers
        if shutil.which('dpkg'):
            managers['dpkg'] = 'apt-get install {package}'
        if shutil.which('rpm'):
            if shutil.which('dnf'):
                managers['rpm'] = 'dnf install {package}'
            elif shutil.which('yum'):
                managers['rpm'] = 'yum install {package}'
        if shutil.which('pacman'):
            managers['pacman'] = 'pacman -S {package}'
        if shutil.which('zypper'):
            managers['zypper'] = 'zypper install {package}'
        
        return managers
    
    def _get_qt_library_paths(self) -> List[str]:
        """Get Qt library search paths.
        
        Returns:
            List of paths where Qt libraries might be located
        """
        paths = []
        
        # Check QT_LIBRARY_PATH environment variable
        qt_lib_path = os.environ.get('QT_LIBRARY_PATH', '')
        if qt_lib_path:
            paths.extend(qt_lib_path.split(':'))
        
        # Standard Qt installation paths
        standard_paths = [
            '/usr/lib/qt6',
            '/usr/lib/qt5',
            '/usr/local/lib/qt6',
            '/usr/local/lib/qt5',
            '/opt/qt6',
            '/opt/qt5'
        ]
        
        for path in standard_paths:
            if Path(path).exists():
                paths.append(path)
        
        # Try to find Qt via qmake
        try:
            result = subprocess.run(
                ['qmake', '-query', 'QT_INSTALL_LIBS'],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                qt_path = result.stdout.strip()
                if qt_path and Path(qt_path).exists():
                    paths.append(qt_path)
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass
        
        return list(set(paths))  # Remove duplicates
    
    def _identify_missing_packages(
        self,
        xcb_status: Dict[str, LibraryCheck],
        wayland_status: Dict[str, LibraryCheck],
        x11_status: Dict[str, LibraryCheck]
    ) -> List[str]:
        """Identify missing system packages based on library checks.
        
        Args:
            xcb_status: XCB library check results
            wayland_status: Wayland library check results
            x11_status: X11 library check results
            
        Returns:
            List of missing package names
        """
        missing_packages = []
        
        # Map libraries to common package names
        package_mapping = {
            # XCB packages
            'xcb': ['libxcb1-dev', 'libxcb-devel', 'libxcb'],
            'xcb-cursor': ['libxcb-cursor-dev', 'libxcb-cursor-devel', 'libxcb-cursor0'],
            'xcb-xinerama': ['libxcb-xinerama-dev', 'libxcb-xinerama-devel', 'libxcb-xinerama0'],
            'xcb-randr': ['libxcb-randr-dev', 'libxcb-randr-devel', 'libxcb-randr0'],
            'xcb-render': ['libxcb-render-dev', 'libxcb-render-devel', 'libxcb-render0'],
            'xcb-shape': ['libxcb-shape-dev', 'libxcb-shape-devel', 'libxcb-shape0'],
            'xcb-sync': ['libxcb-sync-dev', 'libxcb-sync-devel', 'libxcb-sync1'],
            'xcb-xfixes': ['libxcb-xfixes-dev', 'libxcb-xfixes-devel', 'libxcb-xfixes0'],
            'xcb-icccm': ['libxcb-icccm-dev', 'libxcb-icccm-devel', 'libxcb-icccm4'],
            'xcb-image': ['libxcb-image-dev', 'libxcb-image-devel', 'libxcb-image0'],
            'xcb-keysyms': ['libxcb-keysyms-dev', 'libxcb-keysyms-devel', 'libxcb-keysyms1'],
            'xcb-util': ['libxcb-util-dev', 'libxcb-util-devel', 'libxcb-util1'],
            
            # Wayland packages
            'wayland-client': ['libwayland-dev', 'wayland-devel', 'libwayland-client0'],
            'wayland-cursor': ['libwayland-dev', 'wayland-devel', 'libwayland-cursor0'],
            'wayland-egl': ['libwayland-egl-dev', 'wayland-devel', 'libwayland-egl1'],
            'xkbcommon': ['libxkbcommon-dev', 'libxkbcommon-devel', 'libxkbcommon0'],
            
            # X11 packages
            'X11': ['libx11-dev', 'libX11-devel', 'libx11-6'],
            'Xext': ['libxext-dev', 'libXext-devel', 'libxext6'],
            'Xrender': ['libxrender-dev', 'libXrender-devel', 'libxrender1'],
            'Xrandr': ['libxrandr-dev', 'libXrandr-devel', 'libxrandr2'],
            'Xinerama': ['libxinerama-dev', 'libXinerama-devel', 'libxinerama1'],
            'Xcursor': ['libxcursor-dev', 'libXcursor-devel', 'libxcursor1'],
            'Xfixes': ['libxfixes-dev', 'libXfixes-devel', 'libxfixes3'],
            'Xi': ['libxi-dev', 'libXi-devel', 'libxi6'],
            'Xtst': ['libxtst-dev', 'libXtst-devel', 'libxtst6']
        }
        
        # Check each library status
        all_checks = {**xcb_status, **wayland_status, **x11_status}
        
        for lib_name, check_result in all_checks.items():
            if not check_result.available and lib_name in package_mapping:
                # Add the first package name (usually Debian/Ubuntu format)
                package_name = package_mapping[lib_name][0]
                if package_name not in missing_packages:
                    missing_packages.append(package_name)
        
        return missing_packages
    
    def _generate_installation_commands(self, missing_packages: List[str]) -> Dict[str, str]:
        """Generate installation commands for missing packages.
        
        Args:
            missing_packages: List of missing package names
            
        Returns:
            Dictionary mapping distribution types to installation commands
        """
        if not missing_packages:
            return {}
        
        commands = {}
        
        # Convert Debian package names to other distributions
        debian_packages = missing_packages
        
        # Generate commands for different package managers
        if debian_packages:
            commands['debian'] = f"sudo apt-get update && sudo apt-get install {' '.join(debian_packages)}"
            
            # Convert to Red Hat package names
            redhat_packages = []
            for pkg in debian_packages:
                # Simple conversion rules
                if pkg.endswith('-dev'):
                    redhat_pkg = pkg.replace('-dev', '-devel')
                elif 'lib' in pkg and pkg.endswith('0'):
                    redhat_pkg = pkg[:-1] + '-devel'
                else:
                    redhat_pkg = pkg
                redhat_packages.append(redhat_pkg)
            
            commands['redhat'] = f"sudo dnf install {' '.join(redhat_packages)}"
            commands['centos'] = f"sudo yum install {' '.join(redhat_packages)}"
            
            # Arch Linux packages (simplified conversion)
            arch_packages = []
            for pkg in debian_packages:
                if pkg.startswith('lib') and pkg.endswith('-dev'):
                    arch_pkg = pkg.replace('-dev', '')
                else:
                    arch_pkg = pkg
                arch_packages.append(arch_pkg)
            
            commands['arch'] = f"sudo pacman -S {' '.join(arch_packages)}"
        
        return commands