# Configuration Templates and Examples

This directory contains configuration templates and examples for Mako.

## Templates

### `config.yaml.template`
Complete YAML configuration template with all available options and their default values. Copy this file to `~/.config/interpretation/config.yaml` and customize as needed.

### `config.json.template`
Complete JSON configuration template with all available options and their default values. Copy this file to `~/.config/interpretation/config.json` and customize as needed.

## Example Configurations

### `examples/development.yaml`
Configuration optimized for development:
- Debug logging enabled
- CPU-only processing to avoid GPU conflicts
- Smaller buffers and cache sizes
- More frequent monitoring collection
- Local log directories

### `examples/production.yaml`
Configuration optimized for production deployment:
- GPU acceleration enabled
- Higher confidence thresholds
- System-wide cache and log directories
- Less verbose logging
- Optimized performance settings

### `examples/cpu-only.yaml`
Configuration for systems without GPU:
- All processing forced to CPU
- Optimized model selection for CPU performance
- Reduced resource usage
- Longer processing timeouts

### `examples/monitoring-disabled.yaml`
Configuration with monitoring completely disabled:
- All monitoring features turned off
- Minimal monitoring configuration values
- Useful for troubleshooting monitoring issues

## Configuration Locations

Mako looks for configuration files in the following order:

1. `./config/config.yaml` (local to project)
2. `./config/config.json` (local to project)
3. `~/.config/interpretation/config.yaml` (user-specific)
4. `~/.config/interpretation/config.json` (user-specific)
5. `/etc/interpretation/config.yaml` (system-wide)
6. `/etc/interpretation/config.json` (system-wide)

If no configuration file is found, default values are used.

## Monitoring Configuration

The monitoring section controls performance and system monitoring:

```yaml
monitoring:
  enabled: true                          # Enable/disable monitoring
  log_dir: null                         # Custom log directory (null = default)
  collection_interval_seconds: 5.0      # How often to collect metrics
  max_metrics_in_memory: 10000          # Maximum metrics to keep in memory
  enable_performance_monitoring: true    # Monitor performance metrics
  enable_system_monitoring: true        # Monitor system resources
  enable_health_monitoring: true        # Monitor component health
  auto_export_interval_hours: 1         # How often to export metrics
  max_log_files: 10                     # Maximum log files to retain
```

### Monitoring Options

- **enabled**: Master switch for all monitoring functionality
- **log_dir**: Directory for monitoring logs (default: `~/.cache/interpretation_logs`)
- **collection_interval_seconds**: How frequently to collect system metrics (must be > 0)
- **max_metrics_in_memory**: Maximum number of performance metrics to keep in memory (must be > 0)
- **enable_performance_monitoring**: Enable collection of performance metrics (processing times, etc.)
- **enable_system_monitoring**: Enable collection of system resource metrics (CPU, memory, GPU)
- **enable_health_monitoring**: Enable monitoring of component health status
- **auto_export_interval_hours**: How often to automatically export metrics to files (must be > 0)
- **max_log_files**: Maximum number of log files to retain before rotation (must be > 0)

### Monitoring Validation

The monitoring configuration is validated on startup:
- All numeric values must be positive
- Log directory path format is validated if provided
- Invalid configurations will prevent application startup with clear error messages

## Usage Examples

### Copy and customize a template:
```bash
# Copy YAML template
cp config/config.yaml.template ~/.config/interpretation/config.yaml

# Copy JSON template
cp config/config.json.template ~/.config/interpretation/config.json
```

### Use an example configuration:
```bash
# Use development configuration
cp config/examples/development.yaml ~/.config/interpretation/config.yaml

# Use production configuration
cp config/examples/production.yaml ~/.config/interpretation/config.yaml
```

### Validate configuration:
```bash
# Check configuration validity
uv run python -m src.main --config-check

# Reset to default configuration
uv run python -m src.main --reset-config
```

## Configuration Sections

- **audio**: Audio capture and processing settings
- **asr**: Automatic Speech Recognition model settings
- **mt**: Machine Translation model settings
- **gui**: User interface settings
- **system**: System resource management
- **logging**: Application logging configuration
- **model**: Model management and caching
- **language**: Language processing settings
- **monitoring**: Performance and system monitoring (NEW)

For detailed information about each configuration section, see the comments in the template files.