#!/usr/bin/env python3
"""
Validation script for Real-time Offline Interpretation System setup
This script validates that the project structure and dependencies are correctly configured
"""

import sys
import os
import importlib.util
from pathlib import Path

def check_python_version():
    """Check if Python version meets requirements"""
    print("🐍 Checking Python version...")
    version = sys.version_info
    if version.major == 3 and version.minor >= 11:
        print(f"   ✅ Python {version.major}.{version.minor}.{version.micro} - OK")
        return True
    else:
        print(f"   ❌ Python {version.major}.{version.minor}.{version.micro} - Requires Python 3.11+")
        return False

def check_project_structure():
    """Check if project structure is correct"""
    print("📁 Checking project structure...")
    
    required_files = [
        "pyproject.toml",
        ".python-version",
        "setup_dev_env.sh",
        "setup_production.sh",
        "QUICKSTART.md",
        "README.md"
    ]
    
    required_dirs = [
        "src",
        "src/audio",
        "src/asr", 
        "src/mt",
        "src/models",
        "src/config",
        "src/gui",
        "tests"
    ]
    
    required_init_files = [
        "src/__init__.py",
        "src/audio/__init__.py",
        "src/asr/__init__.py",
        "src/mt/__init__.py", 
        "src/models/__init__.py",
        "src/config/__init__.py",
        "src/gui/__init__.py"
    ]
    
    all_good = True
    
    # Check files
    for file_path in required_files:
        if Path(file_path).exists():
            print(f"   ✅ {file_path}")
        else:
            print(f"   ❌ {file_path} - Missing")
            all_good = False
    
    # Check directories
    for dir_path in required_dirs:
        if Path(dir_path).is_dir():
            print(f"   ✅ {dir_path}/")
        else:
            print(f"   ❌ {dir_path}/ - Missing")
            all_good = False
    
    # Check __init__.py files
    for init_file in required_init_files:
        if Path(init_file).exists():
            print(f"   ✅ {init_file}")
        else:
            print(f"   ❌ {init_file} - Missing")
            all_good = False
    
    return all_good

def check_pyproject_toml():
    """Check if pyproject.toml is properly configured"""
    print("⚙️  Checking pyproject.toml configuration...")
    
    try:
        import tomllib
    except ImportError:
        try:
            import tomli as tomllib
        except ImportError:
            print("   ❌ Cannot read TOML files - install tomli")
            return False
    
    try:
        with open("pyproject.toml", "rb") as f:
            config = tomllib.load(f)
        
        # Check project metadata
        project = config.get("project", {})
        if project.get("name") == "realtime-offline-interpretation":
            print("   ✅ Project name configured")
        else:
            print("   ❌ Project name not configured correctly")
            return False
        
        # Check Python version requirement
        requires_python = project.get("requires-python", "")
        if ">=3.11" in requires_python:
            print("   ✅ Python version requirement (>=3.11)")
        else:
            print("   ❌ Python version requirement not set to >=3.11")
            return False
        
        # Check dependencies
        dependencies = project.get("dependencies", [])
        required_deps = ["torch", "transformers", "PyQt6", "sounddevice"]
        
        for dep in required_deps:
            if any(dep in d for d in dependencies):
                print(f"   ✅ {dep} dependency")
            else:
                print(f"   ❌ {dep} dependency missing")
                return False
        
        # Check uv configuration
        uv_config = config.get("tool", {}).get("uv", {})
        if "dev-dependencies" in uv_config:
            print("   ✅ uv dev-dependencies configured")
        else:
            print("   ❌ uv dev-dependencies not configured")
            return False
        
        return True
        
    except Exception as e:
        print(f"   ❌ Error reading pyproject.toml: {e}")
        return False

def check_python_version_file():
    """Check .python-version file"""
    print("🔢 Checking .python-version file...")
    
    if Path(".python-version").exists():
        with open(".python-version", "r") as f:
            version = f.read().strip()
        if version == "3.11":
            print("   ✅ .python-version set to 3.11")
            return True
        else:
            print(f"   ❌ .python-version set to {version}, should be 3.11")
            return False
    else:
        print("   ❌ .python-version file missing")
        return False

def check_setup_scripts():
    """Check setup scripts are executable"""
    print("🔧 Checking setup scripts...")
    
    scripts = ["setup_dev_env.sh", "setup_production.sh"]
    all_good = True
    
    for script in scripts:
        if Path(script).exists():
            if os.access(script, os.X_OK):
                print(f"   ✅ {script} - executable")
            else:
                print(f"   ❌ {script} - not executable")
                all_good = False
        else:
            print(f"   ❌ {script} - missing")
            all_good = False
    
    return all_good

def main():
    """Run all validation checks"""
    print("🚀 Validating Real-time Offline Interpretation System Setup")
    print("=" * 60)
    
    checks = [
        check_python_version,
        check_project_structure,
        check_pyproject_toml,
        check_python_version_file,
        check_setup_scripts
    ]
    
    results = []
    for check in checks:
        try:
            result = check()
            results.append(result)
            print()
        except Exception as e:
            print(f"   ❌ Error during check: {e}")
            results.append(False)
            print()
    
    # Summary
    print("📊 Validation Summary")
    print("-" * 20)
    
    if all(results):
        print("🎉 All checks passed! Project setup is correct.")
        print("\nNext steps:")
        print("1. Run: ./setup_dev_env.sh")
        print("2. Or manually: uv sync")
        print("3. Test: uv run python -m src.main --help")
        return 0
    else:
        failed_count = len([r for r in results if not r])
        print(f"❌ {failed_count} check(s) failed. Please fix the issues above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())