# Model Distribution Guide for Team Development

## Overview

This guide outlines best practices for distributing large ML models across the development team, specifically for dev2 and additional team members.

## Storage Architecture

```
Cloud Storage (Primary)
├── AWS S3 / Google Cloud Storage
│   ├── models/
│   │   ├── asr/
│   │   │   ├── pythaiASR-v1.0.tar.gz (1.2GB)
│   │   │   ├── faster_whisper_base-v1.0.tar.gz (244MB)
│   │   │   └── faster_whisper_small-v1.0.tar.gz (769MB)
│   │   ├── mt/
│   │   │   ├── marianmt_th_en-v1.0.tar.gz (300MB)
│   │   │   ├── marianmt_en_th-v1.0.tar.gz (300MB)
│   │   │   ├── m2m100_418M-v1.0.tar.gz (1.6GB)
│   │   │   └── nllb_200_600M-v1.0.tar.gz (2.4GB)
│   │   └── manifests/
│   │       ├── dev2-models.json
│   │       ├── production-models.json
│   │       └── minimal-models.json
│   └── checksums/
│       └── model-hashes.json

Local Cache (Secondary)
├── ~/.cache/interpretation_models/
│   ├── asr/
│   ├── mt/
│   ├── config/
│   │   ├── model_registry.json
│   │   └── sync_status.json
│   └── temp/
```

## Setup Instructions for Dev2

### 1. Initial Repository Setup

```bash
# Clone the repository
git clone https://github.com/izaccth/mako.git
cd mako

# Install system dependencies
./scripts/install.sh

# Set up development environment
./setup_dev_env.sh
```

### 2. Configure Storage Access

#### Option A: AWS S3 (Recommended for Production)

```bash
# Install AWS CLI
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
unzip awscliv2.zip
sudo ./aws/install

# Configure AWS credentials
aws configure
# AWS Access Key ID: [your-access-key]
# AWS Secret Access Key: [your-secret-key]
# Default region name: us-west-2
# Default output format: json

# Test S3 access
aws s3 ls s3://mako-interpretation-models/
```

#### Option B: Google Cloud Storage

```bash
# Install Google Cloud SDK
curl https://sdk.cloud.google.com | bash
exec -l $SHELL

# Authenticate
gcloud auth login
gcloud config set project your-project-id

# Test GCS access
gsutil ls gs://mako-models/
```

#### Option C: Shared Network Drive

```bash
# Mount shared drive (adjust for your network setup)
sudo mkdir /mnt/shared-models
sudo mount -t cifs //your-server/shared-models /mnt/shared-models \
    -o username=dev2,password=your-password,uid=$(id -u),gid=$(id -g)

# Add to fstab for automatic mounting
echo "//your-server/shared-models /mnt/shared-models cifs username=dev2,password=your-password,uid=$(id -u),gid=$(id -g),auto 0 0" | sudo tee -a /etc/fstab
```

### 3. Model Download and Setup

#### Quick Start (Essential Models Only)

```bash
# Download minimal model set for development
./scripts/setup_models.sh download --models faster_whisper_base marianmt_th_en marianmt_en_th

# Verify installation
./scripts/test_installation.sh
```

#### Full Setup (All Models)

```bash
# Download all models using enhanced script
python3 scripts/setup_models_enhanced.py --backend s3

# Or use the original wizard
./scripts/setup_models.sh wizard
```

#### Team Sync Setup

```bash
# Create team sync script
python3 scripts/setup_models_enhanced.py --create-sync-script

# Sync models for dev2
./scripts/sync_models.sh dev2
```

## Model Management Workflows

### 1. Daily Development Workflow

```bash
# Morning sync - check for model updates
./scripts/sync_models.sh dev2

# Validate models before starting work
./scripts/setup_models.sh validate

# Start development
uv run python -m src.main
```

### 2. Model Update Workflow

When models are updated by the team:

```bash
# Check for updates
./scripts/setup_models.sh list --remote

# Update specific model
./scripts/setup_models.sh download --models pythaiASR --force-update

# Validate updated model
./scripts/setup_models.sh validate --models pythaiASR

# Commit model registry changes
git add ~/.cache/interpretation_models/config/model_registry.json
git commit -m "Update model registry for pythaiASR v1.1"
```

### 3. New Team Member Onboarding

```bash
# Create onboarding script
cat > scripts/onboard_developer.sh << 'EOF'
#!/bin/bash
set -e

DEVELOPER_NAME=${1:-new-dev}
echo "🚀 Onboarding developer: $DEVELOPER_NAME"

# 1. Clone repository
if [ ! -d "mako" ]; then
    git clone https://github.com/izaccth/mako.git
    cd mako
fi

# 2. Install dependencies
./scripts/install.sh

# 3. Set up development environment
./setup_dev_env.sh

# 4. Download essential models
./scripts/setup_models.sh download --models faster_whisper_base marianmt_th_en

# 5. Test installation
./scripts/test_installation.sh

# 6. Create developer-specific config
mkdir -p ~/.config/interpretation
cat > ~/.config/interpretation/config.yaml << YAML
developer:
  name: "$DEVELOPER_NAME"
  model_preference: "lightweight"
  cache_size_gb: 10

system:
  max_memory_usage_gb: 8
  enable_logging: true
  log_level: "INFO"
YAML

echo "✅ Onboarding complete for $DEVELOPER_NAME"
echo "Next steps:"
echo "  1. Run: uv run python -m src.main"
echo "  2. Test with sample audio"
echo "  3. Join team chat for questions"
EOF

chmod +x scripts/onboard_developer.sh
```

## Storage Backend Configuration

### 1. AWS S3 Configuration

```json
{
  "storage_backends": {
    "s3_primary": {
      "type": "s3",
      "bucket": "mako-interpretation-models",
      "region": "us-west-2",
      "prefix": "models/",
      "cdn_url": "https://d1234567890.cloudfront.net",
      "priority": 1
    }
  }
}
```

### 2. HTTP CDN Configuration

```json
{
  "storage_backends": {
    "cdn_primary": {
      "type": "http",
      "base_url": "https://cdn.mako-ai.com/models/",
      "supports_resume": true,
      "priority": 1
    },
    "github_releases": {
      "type": "http", 
      "base_url": "https://github.com/izaccth/mako/releases/download/models-v1.0/",
      "supports_resume": false,
      "priority": 2
    }
  }
}
```

### 3. Peer-to-Peer Configuration

```json
{
  "storage_backends": {
    "team_share": {
      "type": "smb",
      "server": "//team-nas/models",
      "mount_point": "/mnt/team-models",
      "credentials_file": "~/.config/interpretation/smb_credentials",
      "priority": 1
    }
  }
}
```

## Security Best Practices

### 1. Access Control

```bash
# Create IAM policy for S3 access (AWS)
cat > model-access-policy.json << 'EOF'
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "s3:GetObject",
                "s3:ListBucket"
            ],
            "Resource": [
                "arn:aws:s3:::mako-interpretation-models",
                "arn:aws:s3:::mako-interpretation-models/*"
            ]
        }
    ]
}
EOF

# Create IAM user for dev2
aws iam create-user --user-name mako-dev2
aws iam put-user-policy --user-name mako-dev2 --policy-name ModelAccess --policy-document file://model-access-policy.json
aws iam create-access-key --user-name mako-dev2
```

### 2. Credential Management

```bash
# Store credentials securely
mkdir -p ~/.config/interpretation
chmod 700 ~/.config/interpretation

# AWS credentials
cat > ~/.config/interpretation/aws_credentials << 'EOF'
[default]
aws_access_key_id = YOUR_ACCESS_KEY
aws_secret_access_key = YOUR_SECRET_KEY
region = us-west-2
EOF
chmod 600 ~/.config/interpretation/aws_credentials

# SMB credentials
cat > ~/.config/interpretation/smb_credentials << 'EOF'
username=dev2
password=your_secure_password
domain=your_domain
EOF
chmod 600 ~/.config/interpretation/smb_credentials
```

## Monitoring and Maintenance

### 1. Storage Usage Monitoring

```bash
# Create monitoring script
cat > scripts/monitor_storage.sh << 'EOF'
#!/bin/bash

echo "📊 Storage Usage Report"
echo "======================"

# Local cache usage
echo "Local Cache:"
du -sh ~/.cache/interpretation_models/
echo ""

# S3 usage (if configured)
if command -v aws &> /dev/null; then
    echo "S3 Storage:"
    aws s3 ls s3://mako-interpretation-models/ --recursive --human-readable --summarize
    echo ""
fi

# Disk space
echo "Available Disk Space:"
df -h ~/.cache/
echo ""

# Model validation status
echo "Model Validation Status:"
./scripts/setup_models.sh validate 2>/dev/null | grep -E "(✅|❌)"
EOF

chmod +x scripts/monitor_storage.sh
```

### 2. Automated Cleanup

```bash
# Create cleanup script
cat > scripts/cleanup_models.sh << 'EOF'
#!/bin/bash

echo "🧹 Cleaning up model cache..."

# Remove temporary files
find ~/.cache/interpretation_models/temp -type f -mtime +7 -delete 2>/dev/null || true

# Remove incomplete downloads
find ~/.cache/interpretation_models -name "*.tmp" -delete 2>/dev/null || true

# Clean old model versions (keep latest 2)
for model_dir in ~/.cache/interpretation_models/*/; do
    if [ -d "$model_dir" ]; then
        ls -t "$model_dir" | tail -n +3 | xargs -I {} rm -rf "$model_dir/{}" 2>/dev/null || true
    fi
done

echo "✅ Cleanup complete"
EOF

chmod +x scripts/cleanup_models.sh
```

## Troubleshooting

### Common Issues and Solutions

#### 1. Download Failures

```bash
# Check network connectivity
ping -c 3 s3.amazonaws.com
ping -c 3 huggingface.co

# Check credentials
aws sts get-caller-identity

# Retry with verbose logging
./scripts/setup_models.sh download --models pythaiASR --verbose
```

#### 2. Storage Space Issues

```bash
# Check available space
df -h ~/.cache/

# Clean up old models
./scripts/cleanup_models.sh

# Use external storage
export MODEL_CACHE_DIR="/mnt/external/models"
./scripts/setup_models.sh wizard --cache-dir "$MODEL_CACHE_DIR"
```

#### 3. Permission Issues

```bash
# Fix cache directory permissions
sudo chown -R $(whoami):$(whoami) ~/.cache/interpretation_models/

# Fix mount permissions
sudo mount -o remount,uid=$(id -u),gid=$(id -g) /mnt/shared-models
```

## Performance Optimization

### 1. Parallel Downloads

```bash
# Download multiple models in parallel
./scripts/setup_models.sh download --models pythaiASR &
./scripts/setup_models.sh download --models marianmt_th_en &
./scripts/setup_models.sh download --models faster_whisper_base &
wait

echo "All downloads complete"
```

### 2. CDN Optimization

```bash
# Use regional CDN endpoints
export CDN_REGION="us-west-2"
export MODEL_CDN_URL="https://d1234567890.cloudfront.net"

# Enable compression
export ENABLE_COMPRESSION=true
```

### 3. Caching Strategy

```bash
# Configure intelligent caching
cat > ~/.config/interpretation/cache_config.yaml << 'EOF'
cache:
  max_size_gb: 50
  cleanup_threshold: 0.8
  keep_recent_models: 3
  auto_cleanup: true
  
models:
  preload_on_startup: ["faster_whisper_base", "marianmt_th_en"]
  lazy_load: ["pythaiASR", "m2m100_418M"]
EOF
```

This comprehensive guide provides dev2 and your team with multiple storage options, best practices, and automated tools for efficient model distribution and management.