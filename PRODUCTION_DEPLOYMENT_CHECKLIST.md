# Production Deployment Checklist

This checklist ensures a successful production deployment of the Real-time Thai-English Interpretation System on Ubuntu 24.04.

## Pre-Deployment Requirements

### System Requirements
- [ ] **Operating System**: Ubuntu 24.04 LTS (recommended)
- [ ] **CPU**: Intel i7 gen 10 or equivalent (8+ cores recommended)
- [ ] **Memory**: 32GB RAM (minimum 16GB)
- [ ] **Storage**: 20GB+ free disk space
- [ ] **GPU**: NVIDIA RTX 3070 or equivalent (optional but recommended)
- [ ] **Network**: Internet connection for initial setup (system runs offline after setup)

### System Dependencies
- [ ] **Python 3.11+**: Verify with `python3 --version`
- [ ] **uv Package Manager**: Install with `curl -LsSf https://astral.sh/uv/install.sh | sh`
- [ ] **Audio System**: PulseAudio and ALSA libraries
  ```bash
  sudo apt update
  sudo apt install pulseaudio pulseaudio-utils alsa-utils portaudio19-dev
  ```
- [ ] **GUI Dependencies**: PyQt6 system packages
  ```bash
  sudo apt install python3-pyqt6 python3-pyqt6.qtmultimedia
  ```
- [ ] **CUDA Support** (if using GPU):
  ```bash
  sudo apt install nvidia-cuda-toolkit
  ```

## Installation Steps

### 1. Environment Setup
- [ ] Clone the repository:
  ```bash
  git clone <repository-url>
  cd realtime-interpretation
  ```
- [ ] Set up Python environment:
  ```bash
  uv python install 3.11
  uv venv
  uv sync
  ```
- [ ] Verify installation:
  ```bash
  uv run python --version
  ```

### 2. Dependency Installation
- [ ] Install core dependencies:
  ```bash
  uv add torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
  uv add transformers accelerate faster-whisper
  uv add PyQt6 sounddevice librosa psutil GPUtil
  ```
- [ ] Install development dependencies:
  ```bash
  uv add --dev pytest black flake8 mypy
  ```
- [ ] Verify dependencies:
  ```bash
  uv run python -c "import torch; print(f'PyTorch: {torch.__version__}')"
  uv run python -c "import transformers; print(f'Transformers: {transformers.__version__}')"
  ```

### 3. Model Setup
- [ ] Run model setup script:
  ```bash
  uv run python scripts/setup_models.py
  ```
- [ ] Verify model downloads:
  ```bash
  ls -la ~/.cache/interpretation_models/
  ```
- [ ] Test model loading:
  ```bash
  uv run python -c "from transformers import AutoTokenizer; print('Models accessible')"
  ```

### 4. Audio System Configuration
- [ ] Test audio input devices:
  ```bash
  uv run python -c "import sounddevice as sd; print(sd.query_devices())"
  ```
- [ ] Configure default audio device if needed
- [ ] Test microphone input:
  ```bash
  arecord -l  # List audio devices
  arecord -d 5 test.wav  # Test recording
  ```

### 5. GPU Setup (Optional)
- [ ] Verify NVIDIA driver:
  ```bash
  nvidia-smi
  ```
- [ ] Test CUDA availability:
  ```bash
  uv run python -c "import torch; print(f'CUDA available: {torch.cuda.is_available()}')"
  ```
- [ ] Check GPU memory:
  ```bash
  uv run python -c "import torch; print(f'GPU memory: {torch.cuda.get_device_properties(0).total_memory / 1e9:.1f}GB')" 
  ```

## Validation and Testing

### 1. Run Deployment Validation
- [ ] Execute validation script:
  ```bash
  uv run python scripts/validate_production_deployment.py --verbose
  ```
- [ ] Address any failed validations
- [ ] Generate validation report:
  ```bash
  uv run python scripts/validate_production_deployment.py --output validation_report.json --format json
  ```

### 2. System Testing
- [ ] Test application startup:
  ```bash
  uv run python -m src.main
  ```
- [ ] Test audio capture functionality
- [ ] Test ASR processing with sample audio
- [ ] Test MT processing with sample text
- [ ] Test GUI responsiveness and controls
- [ ] Test language switching functionality
- [ ] Test settings dialog and configuration

### 3. Performance Testing
- [ ] Monitor resource usage during operation:
  ```bash
  htop  # Monitor CPU and memory
  nvidia-smi -l 1  # Monitor GPU (if available)
  ```
- [ ] Test processing latency (should be < 2 seconds total)
- [ ] Test continuous operation (30+ minutes)
- [ ] Verify memory stability (no memory leaks)
- [ ] Test error recovery and fallback mechanisms

## Production Configuration

### 1. Configuration Files
- [ ] Review and customize `src/config/schemas.py`
- [ ] Set appropriate confidence thresholds
- [ ] Configure model preferences
- [ ] Set resource limits and timeouts
- [ ] Configure logging levels for production

### 2. Security Settings
- [ ] Review file permissions
- [ ] Remove any debug or development settings
- [ ] Ensure no sensitive data in configuration files
- [ ] Set up appropriate user permissions

### 3. Monitoring Setup
- [ ] Configure system monitoring
- [ ] Set up log rotation
- [ ] Configure resource usage alerts
- [ ] Set up error reporting

## Deployment Verification

### 1. Functional Testing
- [ ] **Audio Input**: Verify microphone detection and audio capture
- [ ] **ASR Processing**: Test Thai speech recognition accuracy
- [ ] **MT Processing**: Test Thai-English translation quality
- [ ] **GUI Functionality**: Test all interface controls and features
- [ ] **Language Switching**: Verify bidirectional translation
- [ ] **Error Handling**: Test recovery from various error conditions

### 2. Performance Verification
- [ ] **Latency**: Total processing time < 2 seconds
- [ ] **Memory Usage**: Stable memory consumption < 12GB
- [ ] **CPU Usage**: Average CPU usage < 80% during operation
- [ ] **GPU Usage**: Efficient GPU utilization (if available)
- [ ] **Thermal Management**: GPU temperature < 75°C under load

### 3. Reliability Testing
- [ ] **Continuous Operation**: Run for 1+ hours without issues
- [ ] **Model Switching**: Test fallback mechanisms
- [ ] **Resource Recovery**: Test memory cleanup and optimization
- [ ] **Error Recovery**: Test recovery from component failures
- [ ] **Graceful Shutdown**: Verify clean application termination

## Post-Deployment

### 1. Documentation
- [ ] Document final configuration settings
- [ ] Create user guide for operators
- [ ] Document troubleshooting procedures
- [ ] Record performance baselines

### 2. Backup and Recovery
- [ ] Backup configuration files
- [ ] Document model locations and versions
- [ ] Create system restore procedures
- [ ] Test backup restoration process

### 3. Maintenance Plan
- [ ] Schedule regular system updates
- [ ] Plan model updates and retraining
- [ ] Set up performance monitoring
- [ ] Create maintenance schedules

## Troubleshooting Guide

### Common Issues and Solutions

#### Installation Issues
- **uv not found**: Install with `curl -LsSf https://astral.sh/uv/install.sh | sh` and restart shell
- **Python version mismatch**: Use `uv python install 3.11` to install correct version
- **Permission errors**: Check file permissions and user access rights

#### Audio Issues
- **No audio devices**: Check PulseAudio with `pulseaudio --check`
- **Microphone not working**: Test with `arecord -l` and configure default device
- **Audio quality poor**: Adjust microphone sensitivity and noise reduction settings

#### Model Issues
- **Models not downloading**: Check internet connection and disk space
- **Model loading fails**: Verify CUDA installation and GPU memory availability
- **Poor accuracy**: Check model versions and consider alternative models

#### Performance Issues
- **High latency**: Check CPU/GPU usage and consider model optimization
- **Memory leaks**: Monitor memory usage and restart if necessary
- **GPU overheating**: Improve cooling or reduce processing load

#### GUI Issues
- **Application won't start**: Check PyQt6 installation and display settings
- **Interface unresponsive**: Check for blocking operations in main thread
- **Display issues**: Verify font installation for Thai text rendering

### Support Contacts
- Technical Issues: [Technical Support Contact]
- Model Updates: [Model Team Contact]
- System Administration: [Admin Contact]

## Validation Checklist Summary

Run the following command to verify all requirements:

```bash
uv run python scripts/validate_production_deployment.py --verbose --output deployment_report.txt
```

**Deployment is ready when:**
- [ ] All validation checks pass
- [ ] System meets performance requirements
- [ ] All functionality tests pass
- [ ] Documentation is complete
- [ ] Monitoring is configured
- [ ] Backup procedures are in place

**Final Sign-off:**
- [ ] Technical Lead Approval: _________________ Date: _________
- [ ] System Administrator Approval: __________ Date: _________
- [ ] Project Manager Approval: ______________ Date: _________