# Mako Documentation Navigation

This document provides a comprehensive navigation guide for all Mako documentation. Use this as your starting point to find the information you need.

## Quick Navigation

### 🚀 Getting Started
- **[Quick Start Guide](../README.md#quick-start)** - Get Mako running in 5 minutes
- **[Installation Guide](deployment/installation.md)** - Complete setup instructions
- **[System Requirements](deployment/system-requirements.md)** - Hardware and software requirements
- **[User Manual](user/user-manual.md)** - Comprehensive usage guide

### 📋 Documentation Categories

#### 👤 User Documentation
For end users who want to use Mako for interpretation:
- **[User Manual](user/user-manual.md)** - Complete usage guide with examples
- **[Troubleshooting Guide](user/troubleshooting.md)** - Common issues and solutions

#### 🚀 Deployment Documentation
For system administrators and deployment teams:
- **[Installation Guide](deployment/installation.md)** - Complete setup instructions
- **[Configuration Reference](deployment/configuration.md)** - All configuration options
- **[System Requirements](deployment/system-requirements.md)** - Hardware and software requirements
- **[Production Checklist](deployment/production-checklist.md)** - Production deployment guide
- **[Deployment Guide](deployment/deployment.md)** - Advanced deployment scenarios

#### 👨‍💻 Developer Documentation
For developers contributing to or extending Mako:
- **[Development Setup](developer/setup.md)** - Development environment setup
- **[Model Distribution Guide](developer/model-distribution.md)** - Team model management
- **[Deprecated Files](developer/deprecated-files.md)** - Legacy file information
- **[Cleanup Summary](developer/cleanup-summary.md)** - Recent cleanup activities

#### ⚙️ Configuration Examples
Ready-to-use configuration templates:
- **[Development Configurations](examples/development/)** - Development and testing setups
- **[Production Configurations](examples/production/)** - Production-ready configurations
- **[Specialized Configurations](examples/specialized/)** - Special use cases (CPU-only, monitoring-disabled)

## Documentation by Use Case

### 🆕 New Users
1. Start with [Quick Start Guide](../README.md#quick-start)
2. Review [System Requirements](deployment/system-requirements.md)
3. Follow [Installation Guide](deployment/installation.md)
4. Read [User Manual](user/user-manual.md)
5. Keep [Troubleshooting Guide](user/troubleshooting.md) handy

### 🏢 Production Deployment
1. Review [System Requirements](deployment/system-requirements.md)
2. Follow [Installation Guide](deployment/installation.md)
3. Use [Production Configuration](examples/production/)
4. Complete [Production Checklist](deployment/production-checklist.md)
5. Set up monitoring per [Deployment Guide](deployment/deployment.md)

### 👨‍💻 Development Setup
1. Follow [Development Setup](developer/setup.md)
2. Use [Development Configuration](examples/development/)
3. Review [Model Distribution Guide](developer/model-distribution.md)
4. Check [Deprecated Files](developer/deprecated-files.md) for legacy info

### 🔧 Configuration Management
1. Start with [Configuration Reference](deployment/configuration.md)
2. Choose appropriate [Configuration Examples](examples/)
3. Validate using [Installation Guide](deployment/installation.md#validation-and-testing)
4. Troubleshoot with [Troubleshooting Guide](user/troubleshooting.md)

## Documentation Maintenance

### For Contributors
- **[Documentation Guidelines](#documentation-guidelines)** - Standards for documentation
- **[Cross-Reference Standards](#cross-reference-standards)** - Link formatting rules
- **[Update Procedures](#update-procedures)** - How to maintain documentation

### Recent Changes
- **[Cleanup Summary](developer/cleanup-summary.md)** - Recent documentation reorganization
- **[Deprecated Files](developer/deprecated-files.md)** - Files that have been moved or removed

## Documentation Guidelines

### Structure Standards
All documentation follows this structure:
- Clear title and purpose statement
- Table of contents for documents >500 words
- Consistent heading hierarchy (H1 for title, H2 for major sections)
- Code examples with proper syntax highlighting
- Cross-references using relative paths

### Cross-Reference Standards
- Use relative paths from the current document location
- Link to specific sections using anchors: `` `[Section Name](document.md#section-name)` ``
- Always test links after updates
- Use descriptive link text, not "click here" or "see here"

### Update Procedures
1. Update content in the appropriate category directory
2. Update cross-references in affected documents
3. Update this navigation file if structure changes
4. Test all links using the link checker: `python scripts/link_checker.py`
5. Validate documentation completeness: `python scripts/doc_completeness_checker.py`

## File Organization

```
docs/
├── README.md                    # Main documentation index
├── NAVIGATION.md               # This navigation guide
├── user/                       # User-facing documentation
│   ├── user-manual.md         # Complete usage guide
│   └── troubleshooting.md     # Common issues and solutions
├── deployment/                 # Deployment and installation
│   ├── installation.md        # Complete setup instructions
│   ├── configuration.md       # Configuration reference
│   ├── system-requirements.md # Hardware/software requirements
│   ├── production-checklist.md # Production deployment guide
│   └── deployment.md          # Advanced deployment scenarios
├── developer/                  # Developer documentation
│   ├── setup.md              # Development environment setup
│   ├── model-distribution.md  # Team model management
│   ├── deprecated-files.md    # Legacy file information
│   └── cleanup-summary.md     # Recent cleanup activities
└── examples/                   # Configuration examples
    ├── development/           # Development configurations
    ├── production/           # Production configurations
    └── specialized/          # Special use case configurations
```

## External Resources

### Project Resources
- **[GitHub Repository](https://github.com/izaccth/mako)** - Source code and issues
- **[GitHub Repository](https://github.com/izaccth/mako)** - Source code, license, and contributing guidelines

### Related Documentation
- **[Python uv Documentation](https://docs.astral.sh/uv/)** - Package manager used by Mako
- **[PyQt6 Documentation](https://doc.qt.io/qtforpython-6/)** - GUI framework documentation
- **[Ubuntu 24.04 LTS](https://ubuntu.com/download/desktop)** - Recommended operating system

---

**Last Updated**: 2025-01-16  
**Maintained By**: Mako Development Team  
**Next Review**: 2025-02-16