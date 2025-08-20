# Development Configuration Examples

This directory contains configuration examples optimized for development environments.

## Available Configurations

### development.yaml
- **Purpose**: Standard development configuration
- **Features**: 
  - CPU-only processing (no GPU required)
  - Debug logging enabled
  - Reduced memory usage
  - Fast startup times
- **Use Case**: Local development and testing

## Usage

```bash
# Copy to your configuration location
cp docs/examples/development/development.yaml ~/.config/interpretation/config.yaml

# Or use project-local configuration
cp docs/examples/development/development.yaml config/config.yaml
```

## Customization

You can modify these examples to suit your specific development needs:
- Adjust logging levels
- Change model paths
- Modify performance settings
- Enable/disable specific features

---

## Related Documentation

- **[Configuration Reference](../../deployment/configuration.md)** - Complete configuration options
- **[Installation Guide](../../deployment/installation.md)** - Setup instructions
- **[Development Setup](../../developer/setup.md)** - Developer environment setup
- **[Production Examples](../production/)** - Production configuration examples
- **[Navigation Guide](../../NAVIGATION.md)** - Find any documentation quickly

**Last Updated**: 2025-01-16 | **Maintained By**: Mako Development Team