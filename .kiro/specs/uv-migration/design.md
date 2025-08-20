# Design Document

## Overview

This design outlines the migration strategy from traditional Python dependency management to uv for the real-time offline interpretation system. The migration will modernize the Python project structure using pyproject.toml, leverage uv's fast dependency resolution, and maintain backward compatibility during the transition.

## Architecture

### Current Architecture
- **Dependency Management**: requirements.txt + pip
- **Virtual Environment**: venv module
- **Project Metadata**: setup.py
- **Development Setup**: setup_dev_env.sh script using traditional tools

### Target Architecture
- **Dependency Management**: pyproject.toml + uv
- **Virtual Environment**: uv-managed environments
- **Project Metadata**: pyproject.toml (PEP 621 compliant)
- **Development Setup**: Updated script using uv commands

### Migration Strategy
1. **Parallel Approach**: Keep existing files during migration for rollback capability
2. **Incremental Testing**: Validate each component before removing old files
3. **Documentation Updates**: Update all references to new workflow

## Components and Interfaces

### 1. Project Configuration (pyproject.toml)

**Purpose**: Replace setup.py and requirements.txt with a single, modern configuration file.

**Structure**:
```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "mako"
version = "0.1.0"
description = "A real-time offline interpretation system"
dependencies = [
    # Core dependencies from requirements.txt
]

[project.optional-dependencies]
dev = [
    # Development dependencies
]
gpu = [
    # GPU-specific dependencies
]

[tool.uv]
dev-dependencies = [
    # Development-only dependencies
]
```

### 2. UV Environment Management

**Purpose**: Replace venv-based environment management with uv's integrated approach.

**Key Features**:
- Automatic virtual environment creation and management
- Lock file generation for reproducible builds
- Fast dependency resolution and installation
- Integrated tool execution

### 3. Development Script Migration

**Purpose**: Update setup_dev_env.sh to use uv instead of traditional tools.

**New Workflow**:
1. Install uv if not present
2. Run `uv sync` to create environment and install dependencies
3. Verify installation with `uv run` commands
4. Update system dependency installation (unchanged)

### 4. Command Interface Updates

**Purpose**: Provide equivalent commands for all current workflows.

**Command Mappings**:
- `python -m pytest` → `uv run pytest`
- `pip install -r requirements.txt` → `uv sync`
- `source venv/bin/activate && python` → `uv run python`
- `pip install -e .` → `uv sync --dev`

## Data Models

### Configuration Schema

The pyproject.toml will follow PEP 621 standards with uv-specific extensions:

```toml
[project]
# Standard PEP 621 fields
name = "string"
version = "string"
description = "string"
authors = [{name = "string", email = "string"}]
dependencies = ["string", ...]
optional-dependencies = {group = ["string", ...]}

[tool.uv]
# UV-specific configuration
dev-dependencies = ["string", ...]
```

### Lock File Structure

UV generates uv.lock files containing:
- Exact dependency versions
- Dependency resolution metadata
- Platform-specific information
- Hash verification data

## Error Handling

### Migration Errors
- **Missing uv**: Script will install uv automatically or provide installation instructions
- **Dependency Conflicts**: Leverage uv's superior conflict resolution and provide clear error messages
- **Platform Issues**: Maintain platform-specific dependency handling

### Rollback Strategy
- Keep original files (requirements.txt, setup.py) until migration is verified
- Provide rollback instructions in case of issues
- Test migration on development environment before production

### Validation Steps
1. Verify all dependencies install correctly
2. Ensure all tests pass with new environment
3. Validate application startup and core functionality
4. Check development tools (linting, formatting) work correctly

## Testing Strategy

### Pre-Migration Testing
1. Document current environment state
2. Run full test suite with existing setup
3. Record dependency versions and environment details

### Migration Testing
1. **Unit Tests**: Ensure all existing tests pass with uv environment
2. **Integration Tests**: Verify application functionality remains unchanged
3. **Development Workflow Tests**: Test all development commands work correctly
4. **Environment Recreation Tests**: Test clean environment setup on fresh system

### Post-Migration Validation
1. **Performance Testing**: Verify dependency installation speed improvements
2. **Reproducibility Testing**: Ensure lock files create identical environments
3. **Documentation Testing**: Verify setup instructions work for new users

### Test Automation
- Create test script that validates both old and new setups
- Implement CI/CD pipeline updates to use uv
- Add regression tests for migration-specific functionality

## Implementation Phases

### Phase 1: Core Migration
- Create pyproject.toml
- Generate initial uv.lock
- Update development script

### Phase 2: Workflow Integration
- Update all development commands
- Test development workflow
- Update documentation

### Phase 3: Cleanup and Optimization
- Remove deprecated files
- Optimize uv configuration
- Final testing and validation

## Benefits

### Performance Improvements
- Significantly faster dependency resolution (10-100x faster than pip)
- Parallel dependency installation
- Better caching mechanisms

### Developer Experience
- Single command environment setup (`uv sync`)
- Integrated tool execution (`uv run`)
- Better error messages and conflict resolution
- Automatic virtual environment management

### Reliability
- Lock files ensure reproducible builds
- Better dependency conflict detection
- More robust environment isolation