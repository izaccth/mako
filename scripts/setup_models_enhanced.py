#!/usr/bin/env python3
"""
Enhanced Model Download and Setup with Multiple Storage Backends
Supports cloud storage, shared network drives, and peer-to-peer sharing
"""

import os
import sys
import json
import hashlib
import argparse
import boto3
import requests
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from tqdm import tqdm
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@dataclass
class StorageBackend:
    """Storage backend configuration"""
    name: str
    type: str  # 's3', 'gcs', 'http', 'smb', 'local'
    config: Dict
    priority: int = 1

@dataclass
class ModelInfo:
    """Enhanced model information with multiple storage sources"""
    name: str
    type: str
    model_id: str
    size_mb: int
    description: str
    supported_languages: List[str]
    requirements: List[str]
    sha256_hash: Optional[str] = None
    storage_backends: List[StorageBackend] = None
    local_path: Optional[str] = None

class EnhancedModelDownloader:
    """Enhanced model downloader with multiple storage backends"""
    
    def __init__(self, cache_dir: str = None):
        self.cache_dir = Path(cache_dir or os.path.expanduser("~/.cache/interpretation_models"))
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories
        (self.cache_dir / "asr").mkdir(exist_ok=True)
        (self.cache_dir / "mt").mkdir(exist_ok=True)
        (self.cache_dir / "config").mkdir(exist_ok=True)
        
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': 'mako-interpretation/1.0.0'})
        
        # Initialize storage backends
        self.storage_backends = self._init_storage_backends()
    
    def _init_storage_backends(self) -> Dict[str, any]:
        """Initialize available storage backends"""
        backends = {}
        
        # AWS S3 Backend
        try:
            backends['s3'] = boto3.client('s3')
            logger.info("AWS S3 backend initialized")
        except Exception as e:
            logger.debug(f"S3 backend not available: {e}")
        
        # Add other backends as needed
        return backends
    
    def download_from_s3(self, bucket: str, key: str, destination: Path) -> bool:
        """Download model from S3"""
        try:
            if 's3' not in self.storage_backends:
                return False
            
            s3_client = self.storage_backends['s3']
            
            # Get object info for progress bar
            response = s3_client.head_object(Bucket=bucket, Key=key)
            total_size = response['ContentLength']
            
            logger.info(f"Downloading s3://{bucket}/{key} to {destination}")
            
            destination.parent.mkdir(parents=True, exist_ok=True)
            
            with open(destination, 'wb') as f, tqdm(
                desc=destination.name,
                total=total_size,
                unit='B',
                unit_scale=True,
                unit_divisor=1024,
            ) as pbar:
                def callback(chunk):
                    f.write(chunk)
                    pbar.update(len(chunk))
                
                s3_client.download_fileobj(bucket, key, f, Callback=callback)
            
            logger.info(f"Successfully downloaded from S3: {destination}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to download from S3: {e}")
            if destination.exists():
                destination.unlink()
            return False
    
    def download_from_http(self, url: str, destination: Path, expected_hash: str = None) -> bool:
        """Download model from HTTP URL with resume support"""
        try:
            # Check if partial file exists
            resume_pos = 0
            if destination.exists():
                resume_pos = destination.stat().st_size
                logger.info(f"Resuming download from position {resume_pos}")
            
            headers = {}
            if resume_pos > 0:
                headers['Range'] = f'bytes={resume_pos}-'
            
            response = self.session.get(url, headers=headers, stream=True)
            response.raise_for_status()
            
            total_size = int(response.headers.get('content-length', 0))
            if 'content-range' in response.headers:
                total_size = int(response.headers['content-range'].split('/')[-1])
            
            logger.info(f"Downloading {url} to {destination}")
            
            destination.parent.mkdir(parents=True, exist_ok=True)
            
            hash_sha256 = hashlib.sha256()
            
            # If resuming, read existing data for hash calculation
            if resume_pos > 0:
                with open(destination, 'rb') as f:
                    while True:
                        chunk = f.read(8192)
                        if not chunk:
                            break
                        hash_sha256.update(chunk)
            
            mode = 'ab' if resume_pos > 0 else 'wb'
            with open(destination, mode) as f, tqdm(
                desc=destination.name,
                total=total_size,
                initial=resume_pos,
                unit='B',
                unit_scale=True,
                unit_divisor=1024,
            ) as pbar:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        hash_sha256.update(chunk)
                        pbar.update(len(chunk))
            
            # Verify hash if provided
            if expected_hash:
                actual_hash = hash_sha256.hexdigest()
                if actual_hash != expected_hash:
                    logger.error(f"Hash mismatch for {destination}")
                    destination.unlink()
                    return False
                logger.info(f"Hash verification passed for {destination}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to download from HTTP: {e}")
            if destination.exists():
                destination.unlink()
            return False
    
    def download_model(self, model_info: ModelInfo) -> bool:
        """Download model using the best available backend"""
        if not model_info.storage_backends:
            logger.error(f"No storage backends configured for {model_info.name}")
            return False
        
        # Sort backends by priority
        sorted_backends = sorted(model_info.storage_backends, key=lambda x: x.priority)
        
        for backend in sorted_backends:
            logger.info(f"Trying {backend.name} backend for {model_info.name}")
            
            model_path = self.cache_dir / model_info.type / model_info.name
            
            success = False
            if backend.type == 's3':
                success = self.download_from_s3(
                    backend.config['bucket'],
                    backend.config['key'],
                    model_path / f"{model_info.name}.tar.gz"
                )
                if success:
                    # Extract tar.gz
                    import tarfile
                    with tarfile.open(model_path / f"{model_info.name}.tar.gz", 'r:gz') as tar:
                        tar.extractall(model_path)
                    (model_path / f"{model_info.name}.tar.gz").unlink()
            
            elif backend.type == 'http':
                success = self.download_from_http(
                    backend.config['url'],
                    model_path / f"{model_info.name}.tar.gz",
                    model_info.sha256_hash
                )
                if success:
                    # Extract tar.gz
                    import tarfile
                    with tarfile.open(model_path / f"{model_info.name}.tar.gz", 'r:gz') as tar:
                        tar.extractall(model_path)
                    (model_path / f"{model_info.name}.tar.gz").unlink()
            
            elif backend.type == 'huggingface':
                try:
                    from huggingface_hub import snapshot_download
                    snapshot_download(
                        repo_id=model_info.model_id,
                        local_dir=model_path,
                        local_dir_use_symlinks=False,
                        resume_download=True
                    )
                    success = True
                except Exception as e:
                    logger.error(f"Hugging Face download failed: {e}")
            
            if success:
                model_info.local_path = str(model_path)
                logger.info(f"Successfully downloaded {model_info.name} using {backend.name}")
                return True
            else:
                logger.warning(f"Failed to download using {backend.name}, trying next backend")
        
        logger.error(f"All download attempts failed for {model_info.name}")
        return False

def get_enhanced_models() -> List[ModelInfo]:
    """Get enhanced model list with multiple storage backends"""
    return [
        ModelInfo(
            name="pythaiASR",
            type="asr",
            model_id="pythainlp/wav2vec2-large-xlsr-53-th",
            size_mb=1200,
            description="Thai ASR model based on Wav2Vec2",
            supported_languages=["th"],
            requirements=["transformers", "torch"],
            storage_backends=[
                StorageBackend(
                    name="AWS S3",
                    type="s3",
                    config={"bucket": "mako-interpretation-models", "key": "asr/pythaiASR.tar.gz"},
                    priority=1
                ),
                StorageBackend(
                    name="Hugging Face Hub",
                    type="huggingface",
                    config={},
                    priority=2
                ),
                StorageBackend(
                    name="Direct HTTP",
                    type="http",
                    config={"url": "https://cdn.example.com/models/pythaiASR.tar.gz"},
                    priority=3
                )
            ]
        ),
        # Add other models with similar backend configurations...
    ]

def create_team_sync_script():
    """Create a script for team model synchronization"""
    sync_script = '''#!/bin/bash
# Team Model Synchronization Script
# Usage: ./sync_models.sh [dev2|dev3|...]

set -e

DEVELOPER=${1:-dev2}
MODEL_SHARE_URL="https://your-cdn.com/models"
LOCAL_CACHE="$HOME/.cache/interpretation_models"

echo "🔄 Syncing models for developer: $DEVELOPER"

# Create sync manifest
cat > /tmp/model_sync.json << EOF
{
  "developer": "$DEVELOPER",
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "models": [
    {
      "name": "pythaiASR",
      "version": "v1.0",
      "url": "$MODEL_SHARE_URL/asr/pythaiASR-v1.0.tar.gz",
      "sha256": "abc123...",
      "size_mb": 1200
    },
    {
      "name": "marianmt_th_en",
      "version": "v1.0", 
      "url": "$MODEL_SHARE_URL/mt/marianmt_th_en-v1.0.tar.gz",
      "sha256": "def456...",
      "size_mb": 300
    }
  ]
}
EOF

# Download models based on manifest
python3 scripts/setup_models_enhanced.py --sync-manifest /tmp/model_sync.json

echo "✅ Model sync complete for $DEVELOPER"
'''
    
    with open('scripts/sync_models.sh', 'w') as f:
        f.write(sync_script)
    
    os.chmod('scripts/sync_models.sh', 0o755)
    logger.info("Created team sync script: scripts/sync_models.sh")

def main():
    parser = argparse.ArgumentParser(description="Enhanced Model Setup with Multiple Storage Backends")
    parser.add_argument("--sync-manifest", help="Sync models from manifest file")
    parser.add_argument("--create-sync-script", action="store_true", help="Create team sync script")
    parser.add_argument("--backend", choices=['s3', 'http', 'huggingface'], help="Preferred backend")
    
    args = parser.parse_args()
    
    if args.create_sync_script:
        create_team_sync_script()
        return 0
    
    downloader = EnhancedModelDownloader()
    
    if args.sync_manifest:
        with open(args.sync_manifest, 'r') as f:
            manifest = json.load(f)
        
        for model_data in manifest['models']:
            # Create ModelInfo from manifest
            model_info = ModelInfo(
                name=model_data['name'],
                type=model_data.get('type', 'asr'),
                model_id=model_data.get('model_id', ''),
                size_mb=model_data['size_mb'],
                description=model_data.get('description', ''),
                supported_languages=model_data.get('languages', []),
                requirements=model_data.get('requirements', []),
                sha256_hash=model_data.get('sha256'),
                storage_backends=[
                    StorageBackend(
                        name="HTTP",
                        type="http",
                        config={"url": model_data['url']},
                        priority=1
                    )
                ]
            )
            
            if downloader.download_model(model_info):
                logger.info(f"✅ {model_info.name} synced successfully")
            else:
                logger.error(f"❌ Failed to sync {model_info.name}")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())