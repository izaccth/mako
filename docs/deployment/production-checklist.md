# Production Deployment Checklist

This checklist ensures a successful production deployment of Mako. Follow each step carefully and verify completion before proceeding to the next.

## Pre-Deployment Preparation

### System Requirements Verification

- [ ] **Operating System**: Ubuntu 24.04 LTS or Ubuntu 22.04+ confirmed
- [ ] **Hardware Requirements**:
  - [ ] CPU: Intel i7 gen 10+ or AMD Ryzen 7 3700X+ (minimum i5/Ryzen 5)
  - [ ] RAM: 32GB recommended (minimum 16GB)
  - [ ] Storage: 100GB+ SSD with high IOPS (minimum 50GB)
  - [ ] GPU: NVIDIA RTX 3070+ with 8GB+ VRAM (optional but recommended)
- [ ] **Network**: Broadband internet for initial model download
- [ ] **Audio**: Professional USB microphone and audio interface

### Environment Preparation

- [ ] **System Updates**: All system packages updated to latest versions
  ```bash
  sudo apt update && sudo apt upgrade -y
  ```
- [ ] **User Account**: Dedicated service account created (if system-wide installation)
  ```bash
  sudo useradd -r -s /bin/false -d /opt/mako mako
  sudo usermod -a -G audio mako
  ```
- [ ] **Directory Structure**: Required directories created with proper permissions
  ```bash
  sudo mkdir -p /opt/mako /etc/mako /var/cache/mako /var/log/mako /var/lib/mako
  sudo chown -R mako:mako /opt/mako /var/cache/mako /var/log/mako /var/lib/mako
  ```
- [ ] **Firewall Configuration**: Firewall rules configured (if applicable)
- [ ] **Security Hardening**: Basic security measures implemented

## Installation Phase

### System Dependencies

- [ ] **Audio System Dependencies**:
  ```bash
  sudo apt install -y pulseaudio pulseaudio-utils alsa-utils portaudio19-dev \
                      libasound2-dev libpulse-dev
  ```
- [ ] **GUI Dependencies**:
  ```bash
  sudo apt install -y python3-pyqt6 python3-pyqt6.qtmultimedia \
                      python3-pyqt6.qtcore python3-pyqt6.qtgui python3-pyqt6.qtwidgets
  ```
- [ ] **Build Tools**:
  ```bash
  sudo apt install -y build-essential git curl wget pkg-config \
                      libffi-dev libssl-dev libbz2-dev libreadline-dev \
                      libsqlite3-dev libncurses5-dev libncursesw5-dev \
                      xz-utils tk-dev libxml2-dev libxmlsec1-dev liblzma-dev
  ```
- [ ] **CUDA Support** (if GPU enabled):
  ```bash
  sudo apt install -y nvidia-cuda-toolkit
  nvidia-smi  # Verify GPU detection
  nvcc --version  # Verify CUDA installation
  ```

### Package Manager Installation

- [ ] **uv Installation**:
  ```bash
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.cargo/bin:$PATH"
  uv --version  # Verify installation
  ```
- [ ] **Python 3.11 Installation**:
  ```bash
  uv python install 3.11
  uv python list | grep 3.11  # Verify installation
  ```

### Mako Installation

- [ ] **Production Package Installation**:
  ```bash
  # Download production installer
  wget https://github.com/your-repo/mako/releases/latest/download/install_production.sh
  chmod +x install_production.sh
  
  # Install with appropriate options
  sudo ./install_production.sh --system --gpu --service
  ```
- [ ] **Installation Verification**:
  ```bash
  mako --version
  mako --health-check
  systemctl status mako  # If installed as service
  ```

### Model Setup

- [ ] **Model Download**:
  ```bash
  # Automatic model download during installation
  # Or manual download:
  python -m mako.scripts.setup_models --cache-dir /var/cache/mako/models --gpu --validate
  ```
- [ ] **Model Verification**:
  ```bash
  mako --validate-models
  mako --list-models
  ls -la /var/cache/mako/models/  # Check model files
  ```
- [ ] **Model Performance Test**:
  ```bash
  mako --benchmark-models --duration 60
  ```

## Configuration Phase

### Production Configuration

- [ ] **Main Configuration File** (`/etc/mako/config.yaml`):
  ```yaml
  system:
    max_memory_usage_gb: 24  # Adjust based on available RAM
    max_gpu_temperature: 75
    processing_timeout_ms: 2000
    enable_logging: true
    log_level: "INFO"
    model_cache_size: 3
  
  audio:
    sample_rate: 16000
    buffer_size: 4096
    channels: 1
    device_id: null  # Auto-detect
    noise_reduction: true
    auto_gain_control: true
  
  asr:
    primary_model: "pythaiASR"
    fallback_models: ["thonburian_whisper", "faster_whisper"]
    device_preference: "cuda"  # or "cpu"
    confidence_threshold: 0.7
    max_processing_time_ms: 1500
  
  mt:
    primary_model: "marianmt_opus"
    fallback_models: ["m2m_100", "nllb_200"]
    device_preference: "cuda"  # or "cpu"
    confidence_threshold: 0.8
    max_processing_time_ms: 500
  
  paths:
    model_cache: "/var/cache/mako/models"
    log_dir: "/var/log/mako"
    data_dir: "/var/lib/mako"
  ```

- [ ] **Environment Variables** (in service file or `/etc/environment`):
  ```bash
  MAKO_CONFIG_DIR=/etc/mako
  MAKO_CACHE_DIR=/var/cache/mako
  MAKO_LOG_DIR=/var/log/mako
  MAKO_DATA_DIR=/var/lib/mako
  CUDA_VISIBLE_DEVICES=0  # If GPU enabled
  OMP_NUM_THREADS=8
  MKL_NUM_THREADS=8
  ```

### Service Configuration

- [ ] **Systemd Service File** (`/etc/systemd/system/mako.service`):
  ```ini
  [Unit]
  Description=Mako - Real-time Offline Interpretation System
  After=network.target sound.target graphical-session.target
  Wants=graphical-session.target
  
  [Service]
  Type=simple
  User=mako
  Group=mako
  WorkingDirectory=/opt/mako
  Environment=HOME=/home/mako
  Environment=XDG_RUNTIME_DIR=/run/user/1001
  Environment=DISPLAY=:0
  Environment=MAKO_CONFIG_DIR=/etc/mako
  Environment=MAKO_CACHE_DIR=/var/cache/mako
  Environment=MAKO_LOG_DIR=/var/log/mako
  Environment=MAKO_DATA_DIR=/var/lib/mako
  Environment=CUDA_VISIBLE_DEVICES=0
  ExecStart=/opt/mako/mako-launcher.sh --headless
  Restart=on-failure
  RestartSec=10
  StandardOutput=journal
  StandardError=journal
  TimeoutStartSec=120
  TimeoutStopSec=30
  
  [Install]
  WantedBy=graphical-session.target
  ```

- [ ] **Service Registration**:
  ```bash
  sudo systemctl daemon-reload
  sudo systemctl enable mako
  ```

### Log Management

- [ ] **Log Rotation Configuration** (`/etc/logrotate.d/mako`):
  ```
  /var/log/mako/*.log {
      daily
      missingok
      rotate 30
      compress
      delaycompress
      notifempty
      create 644 mako mako
      postrotate
          systemctl reload mako > /dev/null 2>&1 || true
      endscript
  }
  ```

## Testing Phase

### Basic Functionality Tests

- [ ] **Service Start Test**:
  ```bash
  sudo systemctl start mako
  sudo systemctl status mako
  journalctl -u mako --no-pager -n 20
  ```

- [ ] **Audio System Test**:
  ```bash
  # Test audio devices
  aplay -l
  arecord -l
  
  # Test PulseAudio
  pulseaudio --check
  pactl list sources short
  
  # Test microphone
  arecord -d 5 test.wav && aplay test.wav
  ```

- [ ] **Model Loading Test**:
  ```bash
  mako --test-models
  mako --validate-models
  ```

- [ ] **GPU Acceleration Test** (if applicable):
  ```bash
  nvidia-smi
  mako --test-gpu
  python3 -c "import torch; print(torch.cuda.is_available(), torch.cuda.device_count())"
  ```

### Performance Tests

- [ ] **Latency Test**:
  ```bash
  mako --benchmark --test-latency --duration 300
  ```

- [ ] **Memory Usage Test**:
  ```bash
  # Monitor memory usage during operation
  watch -n 1 'free -h && ps aux --sort=-%mem | grep mako'
  ```

- [ ] **GPU Performance Test** (if applicable):
  ```bash
  # Monitor GPU usage
  nvidia-smi -l 1
  
  # Test GPU memory usage
  mako --benchmark --test-gpu-memory
  ```

- [ ] **Continuous Operation Test**:
  ```bash
  # Run for extended period (30+ minutes)
  mako --stress-test --duration 1800
  ```

### Integration Tests

- [ ] **End-to-End Processing Test**:
  ```bash
  # Test complete pipeline with sample audio
  mako --test-pipeline --input sample_thai.wav --output results.json
  mako --test-pipeline --input sample_english.wav --output results.json
  ```

- [ ] **Model Fallback Test**:
  ```bash
  # Test model switching and fallback
  mako --test-fallback
  ```

- [ ] **Error Recovery Test**:
  ```bash
  # Test error handling and recovery
  mako --test-error-recovery
  ```

## Security Configuration

### Access Control

- [ ] **File Permissions**:
  ```bash
  # Verify correct permissions
  ls -la /opt/mako /etc/mako /var/cache/mako /var/log/mako /var/lib/mako
  
  # Fix if necessary
  sudo chown -R mako:mako /opt/mako /var/cache/mako /var/log/mako /var/lib/mako
  sudo chmod 755 /opt/mako
  sudo chmod 644 /etc/mako/config.yaml
  ```

- [ ] **Service User Security**:
  ```bash
  # Verify service user configuration
  id mako
  groups mako
  
  # Ensure no shell access
  sudo usermod -s /bin/false mako
  ```

### Network Security

- [ ] **Firewall Configuration** (if applicable):
  ```bash
  sudo ufw status
  # Configure rules as needed for your environment
  ```

- [ ] **Port Security**: Verify no unnecessary ports are exposed
  ```bash
  netstat -tlnp | grep mako
  ```

### AppArmor/SELinux (Optional)

- [ ] **Security Profile**: Configure AppArmor or SELinux profile if required
- [ ] **Profile Testing**: Verify profile doesn't interfere with operation

## Monitoring Setup

### System Monitoring

- [ ] **Resource Monitoring**:
  ```bash
  # Set up monitoring for CPU, memory, GPU usage
  # Configure alerts for resource thresholds
  ```

- [ ] **Log Monitoring**:
  ```bash
  # Set up log monitoring and alerting
  tail -f /var/log/mako/application.log
  journalctl -u mako -f
  ```

- [ ] **Performance Monitoring**:
  ```bash
  # Set up performance metrics collection
  mako --enable-metrics-export
  ```

### Health Checks

- [ ] **Automated Health Checks**:
  ```bash
  # Set up periodic health checks
  echo "*/5 * * * * mako --health-check >> /var/log/mako/health.log 2>&1" | sudo crontab -u mako -
  ```

- [ ] **Service Monitoring**:
  ```bash
  # Monitor service status
  systemctl is-active mako
  systemctl is-enabled mako
  ```

## Backup and Recovery

### Backup Setup

- [ ] **Configuration Backup**:
  ```bash
  # Set up automated configuration backup
  tar -czf /backup/mako-config-$(date +%Y%m%d).tar.gz /etc/mako/
  ```

- [ ] **Data Backup**:
  ```bash
  # Set up data backup (if applicable)
  tar -czf /backup/mako-data-$(date +%Y%m%d).tar.gz /var/lib/mako/
  ```

- [ ] **Model Backup** (optional):
  ```bash
  # Backup models (can be re-downloaded)
  tar -czf /backup/mako-models-$(date +%Y%m%d).tar.gz /var/cache/mako/models/
  ```

### Recovery Testing

- [ ] **Configuration Recovery Test**:
  ```bash
  # Test configuration restore process
  sudo systemctl stop mako
  # Restore from backup
  sudo tar -xzf /backup/mako-config-latest.tar.gz -C /
  sudo systemctl start mako
  ```

- [ ] **Service Recovery Test**:
  ```bash
  # Test service restart and recovery
  sudo systemctl stop mako
  sleep 10
  sudo systemctl start mako
  sudo systemctl status mako
  ```

## Documentation and Handover

### Documentation

- [ ] **Deployment Documentation**: Complete deployment documentation created
- [ ] **Configuration Documentation**: All configuration options documented
- [ ] **Troubleshooting Guide**: Common issues and solutions documented
- [ ] **Maintenance Procedures**: Regular maintenance tasks documented

### Training and Handover

- [ ] **Administrator Training**: System administrators trained on Mako operation
- [ ] **User Training**: End users trained on Mako usage
- [ ] **Support Procedures**: Support escalation procedures established
- [ ] **Contact Information**: Support contact information documented

## Go-Live Checklist

### Final Verification

- [ ] **All Tests Passed**: All functionality and performance tests completed successfully
- [ ] **Configuration Verified**: Production configuration reviewed and approved
- [ ] **Security Approved**: Security configuration reviewed and approved
- [ ] **Monitoring Active**: All monitoring and alerting systems active
- [ ] **Backup Verified**: Backup and recovery procedures tested and verified

### Go-Live Activities

- [ ] **Service Start**:
  ```bash
  sudo systemctl start mako
  sudo systemctl status mako
  ```

- [ ] **Initial Monitoring**: Monitor system for first 30 minutes of operation
- [ ] **User Notification**: Notify users that system is available
- [ ] **Support Readiness**: Ensure support team is ready for any issues

### Post-Deployment

- [ ] **Performance Monitoring**: Monitor performance for first 24 hours
- [ ] **User Feedback**: Collect initial user feedback
- [ ] **Issue Tracking**: Track and resolve any initial issues
- [ ] **Documentation Updates**: Update documentation based on deployment experience

## Rollback Plan

### Rollback Triggers

- [ ] **Rollback Criteria Defined**: Clear criteria for when to rollback
- [ ] **Rollback Procedure Documented**: Step-by-step rollback procedure
- [ ] **Rollback Testing**: Rollback procedure tested in non-production environment

### Rollback Steps

- [ ] **Service Stop**:
  ```bash
  sudo systemctl stop mako
  sudo systemctl disable mako
  ```

- [ ] **Configuration Restore**: Restore previous configuration from backup
- [ ] **Service Cleanup**: Remove Mako service and files if necessary
- [ ] **Verification**: Verify system is restored to previous state

## Sign-off

### Technical Sign-off

- [ ] **System Administrator**: _________________________ Date: _________
- [ ] **Security Officer**: _________________________ Date: _________
- [ ] **Operations Manager**: _________________________ Date: _________

### Business Sign-off

- [ ] **Project Manager**: _________________________ Date: _________
- [ ] **Business Owner**: _________________________ Date: _________

---

**Deployment Date**: _______________  
**Deployed By**: _______________  
**Version**: 1.0.0  
**Environment**: Production

**Notes**:
_Use this space for any additional notes or observations during deployment_

---

This checklist should be completed in order and all items verified before proceeding to production use. Keep this document as a record of the deployment process.