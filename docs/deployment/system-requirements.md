# Mako System Requirements

Comprehensive system requirements and compatibility information for Mako installation and operation.

## Table of Contents

1. [Hardware Requirements](#hardware-requirements)
2. [Software Requirements](#software-requirements)
3. [Network Requirements](#network-requirements)
4. [Storage Requirements](#storage-requirements)
5. [Performance Considerations](#performance-considerations)
6. [Compatibility Matrix](#compatibility-matrix)
7. [Deployment Scenarios](#deployment-scenarios)

## Hardware Requirements

### Minimum Requirements

**For basic functionality and testing:**

- **CPU**: Intel i5-8400 / AMD Ryzen 5 2600 or equivalent
  - 4+ cores, 2.8GHz+ base clock
  - x86_64 architecture required
- **RAM**: 8GB system memory
  - 6GB available for Mako operation
  - DDR4-2400 or faster recommended
- **Storage**: 10GB free disk space
  - SSD recommended for model storage
  - Additional space for logs and cache
- **Audio**: Integrated audio with microphone input
  - 16-bit, 16kHz minimum sample rate support
- **Network**: Internet connection for initial setup only

### Recommended Requirements

**For optimal performance and quality:**

- **CPU**: Intel i7-10700K / AMD Ryzen 7 3700X or better
  - 8+ cores, 3.6GHz+ base clock
  - AVX2 instruction set support
- **RAM**: 32GB system memory
  - 12GB allocated for Mako operation
  - DDR4-3200 or faster
- **GPU**: NVIDIA RTX 3070 / RTX 4060 or equivalent
  - 8GB+ VRAM
  - CUDA Compute Capability 7.5+
  - CUDA 11.8+ driver support
- **Storage**: 20GB+ NVMe SSD
  - High-speed storage for model caching
  - Separate drive for logs recommended
- **Audio**: Professional USB microphone
  - 24-bit, 48kHz sample rate support
  - Low-latency audio interface preferred

### High-Performance Requirements

**For production environments and maximum quality:**

- **CPU**: Intel i9-12900K / AMD Ryzen 9 5900X or better
  - 12+ cores, 4.0GHz+ base clock
  - Latest instruction set support
- **RAM**: 64GB system memory
  - 24GB allocated for Mako operation
  - ECC memory for critical applications
- **GPU**: NVIDIA RTX 4080 / RTX 4090 or better
  - 16GB+ VRAM
  - Multiple GPU support for scaling
- **Storage**: 50GB+ NVMe SSD (PCIe 4.0)
  - Dedicated high-speed storage
  - RAID configuration for redundancy
- **Audio**: Professional audio interface
  - Multiple input channels
  - Hardware-based noise reduction

## Software Requirements

### Operating System

**Primary Support:**
- **Ubuntu 24.04 LTS** (recommended)
  - Full testing and optimization
  - Long-term support until 2029
  - Native package availability

**Secondary Support:**
- **Ubuntu 22.04 LTS**
  - Tested compatibility
  - Some manual dependency installation may be required
- **Ubuntu 20.04 LTS**
  - Limited support
  - Manual Python 3.11 installation required

**Experimental Support:**
- **Debian 12 (Bookworm)**
  - Community-tested
  - Manual dependency management
- **Other Linux distributions**
  - May work with manual setup
  - Not officially supported

### Python Environment

- **Python**: 3.11+ (managed via uv)
  - Python 3.12 supported
  - Python 3.10 minimum (limited support)
- **Package Manager**: uv (installed automatically)
  - Modern Python package management
  - Virtual environment handling
  - Lock file support for reproducibility

### System Dependencies

**Audio System:**
- **PulseAudio**: 15.0+ with ALSA backend
- **ALSA**: Advanced Linux Sound Architecture
- **PortAudio**: 19.6+ for cross-platform audio

**GUI Framework:**
- **PyQt6**: 6.4+ for desktop interface
- **Qt6 Multimedia**: Audio/video support
- **X11/Wayland**: Display server support

**Development Tools:**
- **GCC**: 9.0+ for compilation
- **Git**: Version control
- **curl/wget**: Download utilities

### GPU Support (Optional)

**NVIDIA CUDA:**
- **CUDA Toolkit**: 11.8+ (12.0+ recommended)
- **cuDNN**: 8.6+ for deep learning acceleration
- **NVIDIA Driver**: 520+ (latest recommended)

**AMD ROCm (Experimental):**
- **ROCm**: 5.4+ for AMD GPU support
- Limited model compatibility
- Community support only

## Network Requirements

### Initial Setup

**Internet Connection Required:**
- **Bandwidth**: 10 Mbps+ for model downloads
- **Data Usage**: 5-10GB for complete model set
- **Protocols**: HTTPS (443), HTTP (80)
- **DNS**: Reliable DNS resolution

**Firewall Configuration:**
- **Outbound HTTPS**: huggingface.co, github.com
- **Outbound HTTP**: Package repositories
- **No inbound connections required**

### Runtime Operation

**Offline Operation:**
- **No internet required** after initial setup
- All processing done locally
- Models cached on local storage

**Optional Network Features:**
- **Remote monitoring**: Custom monitoring endpoints
- **Model updates**: Periodic model synchronization
- **Team collaboration**: Shared model repositories

## Storage Requirements

### Model Storage

**Essential Models (Minimum):**
- **faster_whisper_base**: 244MB
- **marianmt_th_en**: 300MB
- **marianmt_en_th**: 300MB
- **Total**: ~1GB

**Recommended Models:**
- **pythaiASR**: 1.2GB
- **faster_whisper_small**: 769MB
- **m2m100_418M**: 1.6GB
- **Total**: ~4GB

**Complete Model Set:**
- **All available models**: ~8GB
- **Future model updates**: +2GB buffer
- **Total**: ~10GB

### Application Storage

**Installation:**
- **Application files**: 500MB
- **Python dependencies**: 2GB
- **System dependencies**: 1GB
- **Total**: ~3.5GB

**Runtime Data:**
- **Configuration files**: 10MB
- **Log files**: 100MB (configurable)
- **Cache data**: 500MB
- **Temporary files**: 200MB
- **Total**: ~800MB

### Storage Performance

**Recommended Storage Types:**
1. **NVMe SSD**: Best performance for model loading
2. **SATA SSD**: Good performance, cost-effective
3. **High-speed HDD**: Minimum acceptable (7200 RPM)

**Storage Layout:**
```
/opt/mako/                    # Application (SSD preferred)
~/.cache/interpretation_models/  # Models (SSD required)
~/.config/interpretation/     # Configuration (any storage)
/var/log/interpretation/      # Logs (any storage)
```

## Performance Considerations

### CPU Performance

**Single-threaded Performance:**
- Important for real-time audio processing
- Higher clock speeds preferred over core count
- Modern architecture (2018+) recommended

**Multi-threaded Performance:**
- ASR and MT can utilize multiple cores
- 4+ cores minimum, 8+ cores recommended
- Hyperthreading provides modest benefits

**Instruction Set Support:**
- **AVX2**: Significant performance improvement
- **AVX-512**: Additional benefits on supported CPUs
- **FMA**: Fused multiply-add acceleration

### Memory Performance

**Memory Bandwidth:**
- Higher bandwidth improves model loading
- DDR4-3200+ recommended
- Dual-channel configuration preferred

**Memory Latency:**
- Lower latency improves responsiveness
- Quality memory modules recommended
- XMP/DOCP profiles should be enabled

### GPU Performance

**CUDA Cores:**
- More cores improve parallel processing
- Modern architectures more efficient
- RTX 30/40 series recommended

**Memory Bandwidth:**
- High bandwidth crucial for large models
- GDDR6/6X preferred over GDDR5
- Memory bus width affects performance

**Tensor Cores (RTX series):**
- Significant acceleration for AI workloads
- Mixed precision training benefits
- Available on RTX 20/30/40 series

## Compatibility Matrix

### Operating System Compatibility

| OS Version | Support Level | Notes |
|------------|---------------|-------|
| Ubuntu 24.04 LTS | ✅ Full | Recommended, fully tested |
| Ubuntu 22.04 LTS | ✅ Full | Well supported |
| Ubuntu 20.04 LTS | ⚠️ Limited | Manual Python 3.11 setup |
| Debian 12 | ⚠️ Experimental | Community tested |
| Other Linux | ❌ Unsupported | May work with manual setup |

### Hardware Compatibility

| Component | Minimum | Recommended | Notes |
|-----------|---------|-------------|-------|
| CPU Cores | 4 | 8+ | More cores improve parallel processing |
| CPU Clock | 2.8GHz | 3.6GHz+ | Higher clocks improve real-time performance |
| System RAM | 8GB | 32GB | More RAM enables better model caching |
| GPU VRAM | N/A | 8GB+ | GPU acceleration optional but recommended |
| Storage | HDD | NVMe SSD | SSD significantly improves model loading |

### Model Compatibility

| Model Type | CPU Support | GPU Support | Memory Usage |
|------------|-------------|-------------|--------------|
| pythaiASR | ✅ Yes | ✅ Yes | 1.5GB RAM / 1.2GB VRAM |
| faster_whisper_base | ✅ Yes | ✅ Yes | 800MB RAM / 400MB VRAM |
| marianmt_th_en | ✅ Yes | ✅ Yes | 600MB RAM / 300MB VRAM |
| m2m100_418M | ✅ Yes | ✅ Yes | 2GB RAM / 1.6GB VRAM |

## Deployment Scenarios

### Development Environment

**Typical Setup:**
- Ubuntu 24.04 LTS desktop
- 16GB RAM, modern CPU
- Integrated or entry-level GPU
- Local SSD storage

**Configuration:**
```yaml
system:
  max_memory_usage_gb: 8
  thread_pool_size: 4
asr:
  device_preference: "cpu"
  primary_model: "faster_whisper_base"
```

### Production Server

**Typical Setup:**
- Ubuntu 24.04 LTS server
- 32GB+ RAM, high-performance CPU
- NVIDIA RTX 3070+ GPU
- NVMe SSD storage

**Configuration:**
```yaml
system:
  max_memory_usage_gb: 16
  thread_pool_size: 8
  enable_mixed_precision: true
asr:
  device_preference: "cuda"
  primary_model: "pythaiASR"
```

### Edge Device

**Typical Setup:**
- Compact form factor
- 16GB RAM, efficient CPU
- No dedicated GPU
- eMMC/SSD storage

**Configuration:**
```yaml
system:
  max_memory_usage_gb: 6
  thread_pool_size: 2
asr:
  device_preference: "cpu"
  primary_model: "faster_whisper_base"
model:
  max_cache_size_gb: 4
```

### High-Performance Workstation

**Typical Setup:**
- Ubuntu 24.04 LTS workstation
- 64GB+ RAM, flagship CPU
- Multiple high-end GPUs
- NVMe RAID storage

**Configuration:**
```yaml
system:
  max_memory_usage_gb: 32
  thread_pool_size: 16
  enable_mixed_precision: true
asr:
  device_preference: "cuda"
  primary_model: "pythaiASR"
model:
  max_cache_size_gb: 20
  preload_models: ["pythaiASR", "marianmt_th_en", "m2m100_418M"]
```

---

---

## Related Documentation

- **[Installation Guide](installation.md)** - Complete setup instructions
- **[Configuration Reference](configuration.md)** - All configuration options
- **[Production Checklist](production-checklist.md)** - Production deployment guide
- **[User Manual](../user/user-manual.md)** - Complete usage guide
- **[Navigation Guide](../NAVIGATION.md)** - Find any documentation quickly

**Last Updated**: 2025-01-16 | **Maintained By**: Mako Development Team