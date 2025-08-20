# Deprecated Configuration Files

This document lists the configuration files that have been deprecated as part of the migration to uv.

## Deprecated Files

### requirements.txt
- **Status**: Deprecated
- **Replacement**: pyproject.toml
- **Reason**: Replaced by modern pyproject.toml configuration
- **Migration**: All dependencies have been moved to pyproject.toml
- **Removal**: Will be removed in a future version after migration is fully validated

### setup.py
- **Status**: Deprecated  
- **Replacement**: pyproject.toml
- **Reason**: Replaced by modern pyproject.toml configuration
- **Migration**: All project metadata and configuration moved to pyproject.toml
- **Removal**: Will be removed in a future version after migration is fully validated

## Why These Files Are Kept

These files are temporarily kept for:
1. **Rollback Support**: In case migration issues require reverting to traditional dependency management
2. **Validation**: To compare old vs new dependency management
3. **Documentation**: To reference original configuration during transition

## Migration Commands

Instead of using the deprecated files, use these uv commands:

| Old Command | New Command |
|-------------|-------------|
| `pip install -r requirements.txt` | `uv sync` |
| `pip install -e .` | `uv sync --dev` |
| `python setup.py install` | `uv sync` |
| `python setup.py develop` | `uv sync --dev` |

## When Will These Files Be Removed?

These files will be removed when:
1. Migration has been fully validated in production
2. All team members are comfortable with uv workflow
3. No rollback scenarios are anticipated
4. All documentation has been updated

## Action Required

- **Developers**: Use uv commands instead of traditional tools
- **CI/CD**: Update pipelines to use uv commands
- **Documentation**: Reference pyproject.toml instead of deprecated files