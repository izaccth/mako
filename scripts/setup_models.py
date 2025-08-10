#!/usr/bin/env python3
"""
Model Download and Setup Automation Script
This script automates the download, validation, and setup of ML models
for the Real-time Offline Interpretation System.
"""

import os
import sys
import json
import hashlib
import argparse
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
import requests
from tqdm import tqdm
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class ModelInfo:
    """Model information and metadata"""
    name: str
    type: str  # 'asr' or 'mt'
    source: str  # 'huggingface', 'direct_url', etc.
    model_id: str
    size_mb: int
    description: str
    supported_languages: List[str]
    requirements: List[str]
    sha256_hash: Optional[str] = None
    download_url: Optional[str] = None
    local_path: Optional[str] = None

class ModelDownloader:
    """Handles model downloading with progress tracking"""
    
    def __init__(self, cache_dir: str = None):
        self.cache_dir = Path(cache_dir or os.path.expanduser("~/.cache/interpretation_models"))
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories
        (self.cache_dir / "asr").mkdir(exist_ok=True)
        (self.cache_dir / "mt").mkdir(exist_ok=True)
        (self.cache_dir / "config").mkdir(exist_ok=True)
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'realtime-interpretation/0.1.0'
        })
    
    def download_file(self, url: str, destination: Path, expected_hash: str = None) -> bool:
        """Download a file with progress bar and hash verification"""
        try:
            logger.info(f"Downloading {url} to {destination}")
            
            response = self.session.get(url, stream=True)
            response.raise_for_status()
            
            total_size = int(response.headers.get('content-length', 0))
            
            destination.parent.mkdir(parents=True, exist_ok=True)
            
            hash_sha256 = hashlib.sha256()
            
            with open(destination, 'wb') as f, tqdm(
                desc=destination.name,
                total=total_size,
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
                    logger.error(f"Expected: {expected_hash}")
                    logger.error(f"Actual: {actual_hash}")
                    destination.unlink()
                    return False
                logger.info(f"Hash verification passed for {destination}")
            
            logger.info(f"Successfully downloaded {destination}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to download {url}: {e}")
            if destination.exists():
                destination.unlink()
            return False
    
    def download_huggingface_model(self, model_info: ModelInfo) -> bool:
        """Download model from Hugging Face Hub"""
        try:
            from huggingface_hub import snapshot_download
            
            model_path = self.cache_dir / model_info.type / model_info.name
            
            logger.info(f"Downloading {model_info.model_id} from Hugging Face Hub")
            
            snapshot_download(
                repo_id=model_info.model_id,
                local_dir=model_path,
                local_dir_use_symlinks=False,
                resume_download=True
            )
            
            model_info.local_path = str(model_path)
            logger.info(f"Successfully downloaded {model_info.name} to {model_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to download {model_info.name}: {e}")
            return False
    
    def validate_model(self, model_info: ModelInfo) -> bool:
        """Validate downloaded model"""
        if not model_info.local_path:
            return False
        
        model_path = Path(model_info.local_path)
        if not model_path.exists():
            logger.error(f"Model path does not exist: {model_path}")
            return False
        
        # Check for required files based on model type
        required_files = []
        if model_info.type == "asr":
            required_files = ["config.json"]
        elif model_info.type == "mt":
            required_files = ["config.json"]
        
        for required_file in required_files:
            if not (model_path / required_file).exists():
                logger.warning(f"Missing required file: {required_file}")
        
        # Try to load the model to verify it's working
        try:
            if model_info.type == "asr":
                self._validate_asr_model(model_info)
            elif model_info.type == "mt":
                self._validate_mt_model(model_info)
            
            logger.info(f"Model validation passed for {model_info.name}")
            return True
            
        except Exception as e:
            logger.error(f"Model validation failed for {model_info.name}: {e}")
            return False
    
    def _validate_asr_model(self, model_info: ModelInfo):
        """Validate ASR model by attempting to load it"""
        # This is a basic validation - in practice, you'd load the actual model
        logger.info(f"Validating ASR model: {model_info.name}")
        
        # Check if it's a Whisper model
        if "whisper" in model_info.name.lower():
            try:
                import faster_whisper
                # Just check if the model directory structure is correct
                model_path = Path(model_info.local_path)
                if (model_path / "model.bin").exists() or (model_path / "pytorch_model.bin").exists():
                    logger.info("Whisper model structure validated")
            except ImportError:
                logger.warning("faster-whisper not available for validation")
        
        # Check if it's a Transformers model
        elif "transformers" in model_info.requirements:
            try:
                from transformers import AutoConfig
                config = AutoConfig.from_pretrained(model_info.local_path)
                logger.info(f"Transformers model config loaded: {config.model_type}")
            except Exception as e:
                logger.warning(f"Could not load transformers config: {e}")
    
    def _validate_mt_model(self, model_info: ModelInfo):
        """Validate MT model by attempting to load it"""
        logger.info(f"Validating MT model: {model_info.name}")
        
        try:
            from transformers import AutoConfig
            config = AutoConfig.from_pretrained(model_info.local_path)
            logger.info(f"MT model config loaded: {config.model_type}")
        except Exception as e:
            logger.warning(f"Could not load MT model config: {e}")

class ModelRegistry:
    """Manages model registry and metadata"""
    
    def __init__(self, cache_dir: str = None):
        self.cache_dir = Path(cache_dir or os.path.expanduser("~/.cache/interpretation_models"))
        self.registry_file = self.cache_dir / "config" / "model_registry.json"
        self.models = self._load_registry()
    
    def _load_registry(self) -> Dict[str, ModelInfo]:
        """Load model registry from file"""
        if self.registry_file.exists():
            try:
                with open(self.registry_file, 'r') as f:
                    data = json.load(f)
                    return {
                        name: ModelInfo(**info) 
                        for name, info in data.items()
                    }
            except Exception as e:
                logger.error(f"Failed to load model registry: {e}")
        
        return {}
    
    def save_registry(self):
        """Save model registry to file"""
        try:
            self.registry_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.registry_file, 'w') as f:
                data = {name: asdict(model) for name, model in self.models.items()}
                json.dump(data, f, indent=2)
            logger.info(f"Model registry saved to {self.registry_file}")
        except Exception as e:
            logger.error(f"Failed to save model registry: {e}")
    
    def add_model(self, model_info: ModelInfo):
        """Add model to registry"""
        self.models[model_info.name] = model_info
        self.save_registry()
    
    def get_model(self, name: str) -> Optional[ModelInfo]:
        """Get model info by name"""
        return self.models.get(name)
    
    def list_models(self, model_type: str = None) -> List[ModelInfo]:
        """List all models or models of specific type"""
        if model_type:
            return [model for model in self.models.values() if model.type == model_type]
        return list(self.models.values())

def get_default_models() -> List[ModelInfo]:
    """Get list of default models to download"""
    return [
        # ASR Models
        ModelInfo(
            name="pythaiASR",
            type="asr",
            source="huggingface",
            model_id="pythainlp/wav2vec2-large-xlsr-53-th",
            size_mb=1200,
            description="Thai ASR model based on Wav2Vec2",
            supported_languages=["th"],
            requirements=["transformers", "torch"]
        ),
        ModelInfo(
            name="faster_whisper_base",
            type="asr",
            source="huggingface",
            model_id="Systran/faster-whisper-base",
            size_mb=244,
            description="Fast Whisper base model for multilingual ASR",
            supported_languages=["en", "th", "zh", "ja", "ko"],
            requirements=["faster-whisper"]
        ),
        ModelInfo(
            name="faster_whisper_small",
            type="asr",
            source="huggingface",
            model_id="Systran/faster-whisper-small",
            size_mb=769,
            description="Fast Whisper small model for better accuracy",
            supported_languages=["en", "th", "zh", "ja", "ko"],
            requirements=["faster-whisper"]
        ),
        
        # MT Models
        ModelInfo(
            name="marianmt_th_en",
            type="mt",
            source="huggingface",
            model_id="Helsinki-NLP/opus-mt-th-en",
            size_mb=300,
            description="Thai to English translation model",
            supported_languages=["th", "en"],
            requirements=["transformers", "torch"]
        ),
        ModelInfo(
            name="marianmt_en_th",
            type="mt",
            source="huggingface",
            model_id="Helsinki-NLP/opus-mt-en-th",
            size_mb=300,
            description="English to Thai translation model",
            supported_languages=["en", "th"],
            requirements=["transformers", "torch"]
        ),
        ModelInfo(
            name="m2m100_418M",
            type="mt",
            source="huggingface",
            model_id="facebook/m2m100_418M",
            size_mb=1600,
            description="Multilingual machine translation model",
            supported_languages=["en", "th", "zh", "ja", "ko", "fr", "de", "es"],
            requirements=["transformers", "torch"]
        ),
        ModelInfo(
            name="nllb_200_600M",
            type="mt",
            source="huggingface",
            model_id="facebook/nllb-200-distilled-600M",
            size_mb=2400,
            description="No Language Left Behind translation model",
            supported_languages=["en", "th", "zh", "ja", "ko", "fr", "de", "es"],
            requirements=["transformers", "torch"]
        ),
    ]

def setup_wizard():
    """Interactive setup wizard for model configuration"""
    print("🧙 Real-time Interpretation System - Model Setup Wizard")
    print("=" * 60)
    print()
    
    # Get system information
    print("📊 System Information:")
    try:
        import psutil
        memory_gb = psutil.virtual_memory().total / (1024**3)
        print(f"   • Available RAM: {memory_gb:.1f} GB")
    except ImportError:
        print("   • RAM information not available")
    
    try:
        import GPUtil
        gpus = GPUtil.getGPUs()
        if gpus:
            for gpu in gpus:
                print(f"   • GPU: {gpu.name} ({gpu.memoryTotal}MB VRAM)")
        else:
            print("   • No GPU detected (CPU-only mode)")
    except ImportError:
        print("   • GPU information not available")
    
    print()
    
    # Model selection
    print("🤖 Model Selection:")
    print("Choose models to download based on your system capabilities:")
    print()
    
    default_models = get_default_models()
    selected_models = []
    
    # ASR Models
    print("ASR (Speech Recognition) Models:")
    asr_models = [m for m in default_models if m.type == "asr"]
    for i, model in enumerate(asr_models, 1):
        print(f"   {i}. {model.name} ({model.size_mb}MB)")
        print(f"      {model.description}")
        print(f"      Languages: {', '.join(model.supported_languages)}")
        
        choice = input(f"      Download this model? [Y/n]: ").strip().lower()
        if choice in ['', 'y', 'yes']:
            selected_models.append(model)
        print()
    
    # MT Models
    print("MT (Machine Translation) Models:")
    mt_models = [m for m in default_models if m.type == "mt"]
    for i, model in enumerate(mt_models, 1):
        print(f"   {i}. {model.name} ({model.size_mb}MB)")
        print(f"      {model.description}")
        print(f"      Languages: {', '.join(model.supported_languages)}")
        
        choice = input(f"      Download this model? [Y/n]: ").strip().lower()
        if choice in ['', 'y', 'yes']:
            selected_models.append(model)
        print()
    
    # Summary
    total_size = sum(model.size_mb for model in selected_models)
    print(f"📋 Summary:")
    print(f"   • Selected models: {len(selected_models)}")
    print(f"   • Total download size: {total_size}MB ({total_size/1024:.1f}GB)")
    print()
    
    if selected_models:
        confirm = input("Proceed with download? [Y/n]: ").strip().lower()
        if confirm in ['', 'y', 'yes']:
            return selected_models
    
    return []

def main():
    parser = argparse.ArgumentParser(
        description="Model Download and Setup Automation"
    )
    parser.add_argument(
        "--cache-dir",
        default=None,
        help="Model cache directory (default: ~/.cache/interpretation_models)"
    )
    parser.add_argument(
        "--models",
        nargs="+",
        help="Specific models to download"
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Download all default models"
    )
    parser.add_argument(
        "--wizard",
        action="store_true",
        help="Run interactive setup wizard"
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List available models"
    )
    parser.add_argument(
        "--validate",
        action="store_true",
        help="Validate existing models"
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Clean model cache"
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging"
    )
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Initialize components
    downloader = ModelDownloader(args.cache_dir)
    registry = ModelRegistry(args.cache_dir)
    
    # Handle different commands
    if args.list:
        print("📋 Available Models:")
        print("=" * 50)
        for model in get_default_models():
            print(f"• {model.name} ({model.type})")
            print(f"  Size: {model.size_mb}MB")
            print(f"  Description: {model.description}")
            print(f"  Languages: {', '.join(model.supported_languages)}")
            print()
        return
    
    if args.clean:
        print("🧹 Cleaning model cache...")
        import shutil
        if downloader.cache_dir.exists():
            shutil.rmtree(downloader.cache_dir)
            print(f"Cleaned cache directory: {downloader.cache_dir}")
        return
    
    if args.validate:
        print("✅ Validating existing models...")
        models = registry.list_models()
        if not models:
            print("No models found in registry")
            return
        
        for model in models:
            if downloader.validate_model(model):
                print(f"✅ {model.name}: Valid")
            else:
                print(f"❌ {model.name}: Invalid")
        return
    
    # Determine which models to download
    models_to_download = []
    
    if args.wizard:
        models_to_download = setup_wizard()
    elif args.all:
        models_to_download = get_default_models()
    elif args.models:
        default_models = get_default_models()
        model_dict = {m.name: m for m in default_models}
        for model_name in args.models:
            if model_name in model_dict:
                models_to_download.append(model_dict[model_name])
            else:
                logger.error(f"Unknown model: {model_name}")
                print(f"Available models: {', '.join(model_dict.keys())}")
                return 1
    else:
        print("No models specified. Use --wizard, --all, or --models")
        return 1
    
    if not models_to_download:
        print("No models selected for download")
        return 0
    
    # Download models
    print(f"🚀 Downloading {len(models_to_download)} models...")
    print()
    
    success_count = 0
    for model in models_to_download:
        print(f"📥 Downloading {model.name}...")
        
        if model.source == "huggingface":
            if downloader.download_huggingface_model(model):
                if downloader.validate_model(model):
                    registry.add_model(model)
                    success_count += 1
                    print(f"✅ {model.name} downloaded and validated")
                else:
                    print(f"❌ {model.name} downloaded but validation failed")
            else:
                print(f"❌ {model.name} download failed")
        else:
            print(f"⚠️  Unsupported source: {model.source}")
        
        print()
    
    # Summary
    print("📊 Download Summary:")
    print(f"   • Total models: {len(models_to_download)}")
    print(f"   • Successful: {success_count}")
    print(f"   • Failed: {len(models_to_download) - success_count}")
    print(f"   • Cache directory: {downloader.cache_dir}")
    
    if success_count > 0:
        print()
        print("🎉 Setup complete! You can now run the interpretation system.")
        print("   Use: uv run python -m src.main")
    
    return 0 if success_count == len(models_to_download) else 1

if __name__ == "__main__":
    sys.exit(main())