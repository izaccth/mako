# Specialized Configuration Examples

This directory contains configuration examples for specialized use cases and environments.

## Available Configurations

### cpu-only.yaml
- **Purpose**: CPU-only processing configuration
- **Features**: 
  - No GPU dependencies
  - Optimized for CPU processing
  - Lower memory usage
  - Compatible with any hardware
- **Use Case**: Systems without GPU or when GPU is unavailable

### monitoring-disabled.yaml
- **Purpose**: Configuration with monitoring disabled
- **Features**: 
  - All monitoring features disabled
  - Reduced overhead
  - Minimal resource usage
  - Simplified logging
- **Use Case**: Environments where monitoring is not needed or causes issues

## Usage

```bash
# For CPU-only systems
cp docs/examples/specialized/cpu-only.yaml ~/.config/interpretation/config.yaml

# For systems where monitoring should be disabled
cp docs/examples/specialized/monitoring-disabled.yaml ~/.config/interpretation/config.yaml
```

## When to Use

### CPU-Only Configuration
- Systems without NVIDIA GPU
- Docker containers without GPU access
- Development on non-GPU hardware
- Fallback configuration for GPU failures

### Monitoring-Disabled Configuration
- Minimal resource usage requirements
- Systems with monitoring conflicts
- Simplified debugging scenarios
- Performance testing without monitoring overhead

## Performance Considerations

- **CPU-Only**: Expect slower processing times compared to GPU configurations
- **No Monitoring**: Reduced visibility into system performance and health
- **Memory Usage**: Both configurations use less memory than full GPU configurations

---

## Related Documentation

- **[Configuration Reference](../../deployment/configuration.md)** - Complete configuration options
- **[Installation Guide](../../deployment/installation.md)** - Setup instructions
- **[Development Examples](../development/)** - Development configuration examples
- **[Production Examples](../production/)** - Production configuration examples
- **[Navigation Guide](../../NAVIGATION.md)** - Find any documentation quickly

**Last Updated**: 2025-01-16 | **Maintained By**: Mako Development Team