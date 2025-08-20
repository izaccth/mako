"""
DEPRECATED: This setup.py file is deprecated in favor of pyproject.toml

This setup.py file has been replaced by pyproject.toml as part of the migration to uv.
Please use the following commands instead:
  - To install the project: uv sync
  - To install in development mode: uv sync --dev
  - To build the project: uv build

This file is kept temporarily for rollback purposes and will be removed in a future version.
All project configuration should now be done through pyproject.toml

Setup script for the real-time offline interpretation system.
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read README file
readme_file = Path(__file__).parent / "README.md"
long_description = readme_file.read_text(encoding="utf-8") if readme_file.exists() else ""

# Read requirements
requirements_file = Path(__file__).parent / "requirements.txt"
requirements = []
if requirements_file.exists():
    with open(requirements_file, 'r', encoding='utf-8') as f:
        requirements = [
            line.strip() for line in f 
            if line.strip() and not line.startswith('#')
        ]

setup(
    name="mako",
    version="0.1.0",
    author="izaccth",
    author_email="izaccth@users.noreply.github.com",
    description="A real-time offline interpretation system for Thai-English language pairs",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/izaccth/mako",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Operating System :: POSIX :: Linux",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Multimedia :: Sound/Audio :: Speech",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "Topic :: Text Processing :: Linguistic",
    ],
    python_requires=">=3.9",
    install_requires=requirements,
    extras_require={
        "dev": [
            "pytest>=7.4.0",
            "pytest-cov>=4.1.0",
            "black>=23.0.0",
            "flake8>=6.0.0",
            "mypy>=1.4.0",
        ],
        "gpu": [
            "torch[cuda]>=2.0.0",
            "onnxruntime-gpu>=1.15.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "interpretation=src.main:main",
        ],
    },
    include_package_data=True,
    package_data={
        "src": ["config/*.json", "config/*.yaml"],
    },
    zip_safe=False,
)