# Documentation Maintenance Guidelines

This document provides guidelines for maintaining and updating Mako documentation to ensure consistency, accuracy, and usability.

## Table of Contents

1. [Overview](#overview)
2. [Documentation Standards](#documentation-standards)
3. [File Organization](#file-organization)
4. [Cross-Reference Management](#cross-reference-management)
5. [Update Procedures](#update-procedures)
6. [Validation and Testing](#validation-and-testing)
7. [Review Schedule](#review-schedule)
8. [Common Tasks](#common-tasks)

## Overview

Mako documentation follows a structured approach to ensure:
- **Consistency**: Uniform formatting and style across all documents
- **Accuracy**: Up-to-date information that matches current system behavior
- **Usability**: Clear navigation and logical organization
- **Maintainability**: Easy to update and extend

### Documentation Categories

- **User Documentation** (`docs/user/`): End-user guides and troubleshooting
- **Deployment Documentation** (`docs/deployment/`): Installation and configuration
- **Developer Documentation** (`docs/developer/`): Development setup and guidelines
- **Configuration Examples** (`docs/examples/`): Ready-to-use configuration templates

## Documentation Standards

### File Naming Conventions

- Use lowercase with hyphens: `system-requirements.md`
- Be descriptive and specific: `production-checklist.md` not `checklist.md`
- Use consistent naming patterns within categories
- Avoid abbreviations unless widely understood

### Document Structure

#### Required Elements
1. **Title**: Clear H1 heading describing the document purpose
2. **Table of Contents**: For documents longer than 500 words
3. **Introduction**: Brief overview of document scope and purpose
4. **Main Content**: Organized with logical heading hierarchy
5. **Navigation Footer**: Links to related documents (for major documents)

#### Heading Hierarchy
```markdown
# Document Title (H1 - only one per document)
## Major Section (H2)
### Subsection (H3)
#### Detail Section (H4 - use sparingly)
```

#### Code Examples
- Use proper syntax highlighting: ```bash, ```python, ```yaml
- Include complete, working examples
- Add comments for complex configurations
- Test all code examples before publishing

### Writing Style

- **Clear and Concise**: Use simple, direct language
- **Action-Oriented**: Start instructions with action verbs
- **Consistent Terminology**: Use the same terms throughout all documentation
- **User-Focused**: Write from the user's perspective and needs

### Cross-Reference Standards

#### Link Formatting
- Use relative paths from current document location
- Link to specific sections: `` `[Section Name](document.md#section-name)` ``
- Use descriptive link text: `[Installation Guide](deployment/installation.md)`
- Avoid generic text like "click here" or "see here"

#### Link Testing
- Test all links after updates using: `python scripts/link_checker.py`
- Verify anchors work correctly
- Check external links periodically

## File Organization

### Directory Structure
```
docs/
├── README.md                    # Main documentation index
├── NAVIGATION.md               # Complete navigation guide
├── MAINTENANCE.md              # This maintenance guide
├── user/                       # User-facing documentation
├── deployment/                 # Deployment and installation
├── developer/                  # Developer documentation
└── examples/                   # Configuration examples
```

### File Placement Rules

1. **User Documentation**: Guides for end users of the system
2. **Deployment Documentation**: Installation, configuration, system administration
3. **Developer Documentation**: Development setup, contributing, architecture
4. **Examples**: Configuration templates and sample files

### Naming Consistency

- Installation guides: `installation.md`
- Configuration references: `configuration.md`
- User manuals: `user-manual.md`
- Troubleshooting guides: `troubleshooting.md`
- Setup guides: `setup.md`

## Cross-Reference Management

### Internal Links

#### From Root Directory
```
[User Manual](docs/user/user-manual.md)
[Installation Guide](docs/deployment/installation.md)
```

#### From docs/ Directory
```markdown
[User Manual](user/user-manual.md)
[Installation Guide](deployment/installation.md)
```

#### From Subdirectories
```
# From docs/user/ to docs/deployment/
[Installation Guide](../deployment/installation.md)

# From docs/user/ to root
[Main README](../../README.md)
```

### External Links
- Use full URLs for external resources
- Check external links quarterly
- Provide context for external links

### Navigation Consistency

#### Standard Navigation Sections
All major documents should include:
- Link to main documentation index
- Links to related documents in same category
- Link to navigation guide for complex topics

#### Footer Navigation Template
```
---

## Related Documentation
- **[User Manual](../user/user-manual.md)** - Complete usage guide
- **[Installation Guide](../deployment/installation.md)** - Setup instructions
- **[Navigation Guide](NAVIGATION.md)** - Find any documentation

**Last Updated**: YYYY-MM-DD | **Maintained By**: Mako Development Team
```

## Update Procedures

### Before Making Changes

1. **Review Current State**: Read existing documentation thoroughly
2. **Check Dependencies**: Identify documents that reference the content you're changing
3. **Plan Updates**: List all files that need updates
4. **Create Backup**: Use git to track changes

### Making Updates

1. **Update Content**: Make necessary changes to primary document
2. **Update Cross-References**: Fix any broken or outdated links
3. **Update Navigation**: Modify navigation files if structure changes
4. **Update Examples**: Ensure configuration examples remain valid
5. **Update Timestamps**: Update "Last Updated" dates

### After Making Changes

1. **Validate Links**: Run link checker to verify all references work
2. **Test Examples**: Verify configuration examples and code snippets
3. **Review Navigation**: Ensure users can find updated content
4. **Update Index**: Modify main documentation index if needed

### Change Documentation

For significant updates, document changes in:
- Git commit messages with clear descriptions
- Update notes in relevant documents
- Change log if maintaining one

## Validation and Testing

### Automated Validation

#### Link Checking
```bash
# Check all documentation links
python scripts/link_checker.py

# Check specific directory
python scripts/link_checker.py --path docs/user/
```

#### Documentation Completeness
```bash
# Verify documentation completeness
python scripts/doc_completeness_checker.py

# Generate completeness report
python scripts/doc_completeness_checker.py --report
```

#### Configuration Validation
```bash
# Validate configuration examples
python scripts/config_validator.py docs/examples/

# Test setup instructions
python scripts/test_setup_instructions.py
```

### Manual Validation

#### Content Review Checklist
- [ ] All links work correctly
- [ ] Code examples are tested and functional
- [ ] Cross-references are accurate and up-to-date
- [ ] Navigation is logical and complete
- [ ] Writing is clear and consistent
- [ ] Examples match current system behavior

#### User Experience Testing
- [ ] New users can follow quick start guide
- [ ] Installation instructions work on clean system
- [ ] Configuration examples produce expected results
- [ ] Troubleshooting guides resolve common issues

## Review Schedule

### Regular Reviews

#### Monthly Reviews
- Check external links for availability
- Verify configuration examples still work
- Review user feedback and issues
- Update any outdated screenshots or examples

#### Quarterly Reviews
- Comprehensive link checking
- Review and update system requirements
- Validate all setup and installation procedures
- Update version-specific information

#### Annual Reviews
- Complete documentation structure review
- Major reorganization if needed
- Update maintenance procedures
- Review and update style guidelines

### Triggered Reviews

Update documentation when:
- New features are added
- Configuration options change
- System requirements change
- Installation procedures change
- User interface changes significantly

## Common Tasks

### Adding New Documentation

1. **Determine Category**: Choose appropriate directory (user/deployment/developer)
2. **Follow Naming Convention**: Use consistent file naming
3. **Create Document Structure**: Include required elements (title, TOC, etc.)
4. **Add Cross-References**: Link from relevant existing documents
5. **Update Navigation**: Add to main index and navigation guide
6. **Validate**: Test all links and examples

### Updating Existing Documentation

1. **Identify Impact**: List all documents that reference the content
2. **Update Primary Document**: Make necessary changes
3. **Update References**: Fix cross-references in other documents
4. **Test Changes**: Validate links and examples
5. **Update Timestamps**: Modify "Last Updated" dates

### Reorganizing Documentation

1. **Plan Structure**: Design new organization
2. **Create Migration Plan**: Map old paths to new paths
3. **Update All References**: Fix all cross-references
4. **Update Navigation**: Modify navigation guides
5. **Test Thoroughly**: Validate all links work
6. **Document Changes**: Note reorganization in relevant places

### Deprecating Documentation

1. **Identify Dependencies**: Find all references to deprecated content
2. **Create Replacement**: Ensure alternative documentation exists
3. **Update References**: Point to new documentation
4. **Add Deprecation Notice**: Mark old content as deprecated
5. **Archive Safely**: Move to appropriate archive location
6. **Update Navigation**: Remove from active navigation

## Tools and Scripts

### Available Tools

- **Link Checker**: `scripts/link_checker.py` - Validates all documentation links
- **Completeness Checker**: `scripts/doc_completeness_checker.py` - Ensures documentation completeness
- **Config Validator**: `scripts/config_validator.py` - Validates configuration examples
- **Setup Tester**: `scripts/test_setup_instructions.py` - Tests installation procedures

### Usage Examples

```bash
# Comprehensive documentation validation
./scripts/validate_docs.sh

# Check specific documentation section
python scripts/link_checker.py --path docs/user/

# Validate configuration examples
python scripts/config_validator.py docs/examples/production/

# Test installation instructions
python scripts/test_setup_instructions.py --config docs/examples/development/
```

## Best Practices

### Writing Guidelines

1. **Start with User Needs**: Write from the user's perspective
2. **Use Active Voice**: "Run the command" not "The command should be run"
3. **Be Specific**: Provide exact commands and file paths
4. **Include Context**: Explain why steps are necessary
5. **Test Everything**: Verify all instructions work as written

### Maintenance Guidelines

1. **Regular Updates**: Keep documentation current with code changes
2. **User Feedback**: Monitor issues and user questions for documentation gaps
3. **Consistency**: Maintain uniform style and structure
4. **Accessibility**: Ensure documentation is easy to navigate and understand
5. **Version Control**: Use git effectively to track documentation changes

### Quality Assurance

1. **Peer Review**: Have others review significant documentation changes
2. **User Testing**: Test documentation with actual users when possible
3. **Automated Validation**: Use available tools to catch common issues
4. **Continuous Improvement**: Regularly assess and improve documentation quality

---

## Related Documentation

- **[Navigation Guide](NAVIGATION.md)** - Complete documentation navigation
- **[Documentation Index](README.md)** - Main documentation overview
- **[Development Setup](developer/setup.md)** - Developer environment setup

**Last Updated**: 2025-01-16 | **Maintained By**: Mako Development Team | **Next Review**: 2025-02-16