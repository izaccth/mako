#!/usr/bin/env python3
"""Automated model download and setup script for the interpretation system."""

import sys
import json
import logging
import asyncio
import argparse
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

try:
    from src.models.loader import ModelLoader
    from src.models.data_models import ModelMetadata, ModelType, DeviceType
    from src.config import setup_logging, get_logger
except ImportError as e:
    print(f"Error importing modules: {e}")
    print("Please ensure you're running from the project root directory")
    sys.exit(1)


class ModelSetupWizard:
    """Automated model setup wizard with progress tracking."""
    
    # Default model configurations
    DEFAULT_MODELS = {
        "asr": [
            {
                "name": "pythaiASR-wav2vec2",
                "model_type": "asr",
                "version": "1.0.0",
                "size_mb": 500,
                "supported_languages": ["th"],
                "device_requirements": ["cpu", "cuda"],
                "download_url": "hf://airesearch/wav2vec2-large-xlsr-53-th",
                "description": "PyThaiASR model based on wav2vec2 for Thai speech recognition",
                "priority": 1
            },
            {
                "name": "thonburian-whisper-medium",
                "model_type": "asr",
                "version": "1.0.0",
                "size_mb": 1500,
                "supported_languages": ["th", "en"],
                "device_requirements": ["cpu", "cuda"],
                "download_url": "hf://biodatlab/whisper-th-medium-combined",
                "description": "Thonburian Whisper model optimized for Thai",
                "priority": 2
            },
            {
                "name": "faster-whisper-base",
                "model_type": "asr",
                "version": "1.0.0",
                "size_mb": 244,
                "supported_languages": ["th", "en", "multi"],
                "device_requirements": ["cpu", "cuda"],
                "download_url": "hf://guillaumekln/faster-whisper-base",
                "description": "Faster Whisper base model with CTranslate2 optimization",
                "priority": 3
            }
        ],
        "mt": [
            {
                "name": "marianmt-opus-th-en",
                "model_type": "mt",
                "version": "1.0.0",
                "size_mb": 300,
                "supported_languages": ["th", "en"],
                "device_requirements": ["cpu", "cuda"],
                "download_url": "hf://Helsinki-NLP/opus-mt-th-en",
                "description": "MarianMT OPUS model for Thai to English translation",
                "priority": 1
            },
            {
                "name": "marianmt-opus-en-th",
                "model_type": "mt",
                "version": "1.0.0",
                "size_mb": 300,
                "supported_languages": ["en", "th"],
                "device_requirements": ["cpu", "cuda"],
                "download_url": "hf://Helsinki-NLP/opus-mt-en-th",
                "description": "MarianMT OPUS model for English to Thai translation",
                "priority": 1
            },
            {
                "name": "m2m100-418m",
                "model_type": "mt",
                "version": "1.0.0",
                "size_mb": 1600,
                "supported_languages": ["th", "en", "multi"],
                "device_requirements": ["cpu", "cuda"],
                "download_url": "hf://facebook/m2m100_418M",
                "description": "Facebook M2M-100 418M multilingual translation model",
                "priority": 2
            },
            {
                "name": "nllb-200-600m",
                "model_type": "mt",
                "version": "1.0.0",
                "size_mb": 2400,
                "supported_languages": ["th", "en", "multi"],
                "device_requirements": ["cpu", "cuda"],
                "download_url": "hf://facebook/nllb-200-600M",
                "description": "Meta NLLB-200 600M model with comprehensive language support",
                "priority": 3
            }
        ]
    }
    
    def __init__(self, cache_dir: Optional[Path] = None, verify_checksums: bool = True):
        """Initialize the model setup wizard."""
        self.logger = get_logger(__name__)
        
        # Setup cache directory
        if cache_dir is None:
            cache_dir = Path.home() / ".cache" / "interpretation_models"
        
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize model loader
        self.model_loader = ModelLoader(
            cache_dir=self.cache_dir,
            verify_checksums=verify_checksums
        )
        
        # Setup progress tracking
        self.setup_progress = {
            "total_models": 0,
            "downloaded_models": 0,
            "failed_models": 0,
            "current_model": None,
            "start_time": None,
            "estimated_total_size_mb": 0,
            "downloaded_size_mb": 0
        }
        
        self.logger.info(f"Model setup wizard initialized with cache: {cache_dir}")
    
    def check_system_requirements(self) -> Dict[str, bool]:
        """Check system requirements for model setup."""
        requirements = {
            "python_version": sys.version_info >= (3, 8),
            "disk_space": self._check_disk_space(),
            "internet_connection": self._check_internet_connection(),
            "dependencies": self._check_dependencies()
        }
        
        self.logger.info(f"System requirements check: {requirements}")
        return requirements
    
    def _check_disk_space(self, required_gb: float = 10.0) -> bool:
        """Check if sufficient disk space is available."""
        try:
            import shutil
            total, used, free = shutil.disk_usage(self.cache_dir)
            free_gb = free / (1024**3)
            return free_gb >= required_gb
        except Exception:
            return False
    
    def _check_internet_connection(self) -> bool:
        """Check internet connectivity."""
        try:
            import urllib.request
            urllib.request.urlopen('https://huggingface.co', timeout=5)
            return True
        except Exception:
            return False
    
    def _check_dependencies(self) -> bool:
        """Check if required dependencies are available."""
        required_modules = ['requests', 'huggingface_hub', 'torch', 'transformers']
        missing = []
        
        for module in required_modules:
            try:
                __import__(module)
            except ImportError:
                missing.append(module)
        
        if missing:
            self.logger.warning(f"Missing dependencies: {missing}")
            return False
        
        return True
    
    def list_available_models(self) -> Dict[str, List[Dict]]:
        """List all available models for download."""
        return self.DEFAULT_MODELS
    
    def estimate_download_size(self, model_selection: Dict[str, List[str]]) -> float:
        """Estimate total download size in MB."""
        total_size = 0.0
        
        for model_type, model_names in model_selection.items():
            for model_config in self.DEFAULT_MODELS.get(model_type, []):
                if model_config["name"] in model_names:
                    total_size += model_config["size_mb"]
        
        return total_size
    
    def create_setup_plan(self, model_selection: Dict[str, List[str]]) -> Dict:
        """Create a detailed setup plan."""
        plan = {
            "models_to_download": [],
            "total_size_mb": 0,
            "estimated_time_minutes": 0,
            "download_order": []
        }
        
        # Collect models by priority
        all_models = []
        for model_type, model_names in model_selection.items():
            for model_config in self.DEFAULT_MODELS.get(model_type, []):
                if model_config["name"] in model_names:
                    model_config["model_type_enum"] = model_type
                    all_models.append(model_config)
        
        # Sort by priority (lower number = higher priority)
        all_models.sort(key=lambda x: x["priority"])
        
        for model_config in all_models:
            plan["models_to_download"].append(model_config)
            plan["total_size_mb"] += model_config["size_mb"]
            plan["download_order"].append(model_config["name"])
        
        # Estimate download time (assuming 10 MB/s average)
        plan["estimated_time_minutes"] = max(1, plan["total_size_mb"] / (10 * 60))
        
        return plan
    
    async def setup_models(self, model_selection: Dict[str, List[str]], 
                          progress_callback: Optional[callable] = None) -> bool:
        """Setup selected models with progress tracking."""
        self.logger.info("Starting automated model setup...")
        
        # Create setup plan
        plan = self.create_setup_plan(model_selection)
        
        # Initialize progress tracking
        self.setup_progress.update({
            "total_models": len(plan["models_to_download"]),
            "downloaded_models": 0,
            "failed_models": 0,
            "start_time": datetime.now(),
            "estimated_total_size_mb": plan["total_size_mb"],
            "downloaded_size_mb": 0
        })
        
        self.logger.info(f"Setup plan: {len(plan['models_to_download'])} models, "
                        f"{plan['total_size_mb']:.1f} MB total")
        
        success = True
        
        for i, model_config in enumerate(plan["models_to_download"]):
            self.setup_progress["current_model"] = model_config["name"]
            
            if progress_callback:
                progress_callback(self.setup_progress)
            
            self.logger.info(f"Setting up model {i+1}/{len(plan['models_to_download'])}: "
                           f"{model_config['name']}")
            
            try:
                # Register model metadata
                metadata = self._create_model_metadata(model_config)
                self.model_loader.register_model(metadata)
                
                # Check if model already exists
                if self.model_loader.is_model_available(
                    model_config["name"], 
                    ModelType(model_config["model_type"])
                ):
                    self.logger.info(f"Model {model_config['name']} already available")
                    self.setup_progress["downloaded_models"] += 1
                    self.setup_progress["downloaded_size_mb"] += model_config["size_mb"]
                    continue
                
                # Download model
                download_success = await self._download_model_with_progress(
                    model_config, progress_callback
                )
                
                if download_success:
                    self.setup_progress["downloaded_models"] += 1
                    self.setup_progress["downloaded_size_mb"] += model_config["size_mb"]
                    self.logger.info(f"Successfully setup model: {model_config['name']}")
                else:
                    self.setup_progress["failed_models"] += 1
                    self.logger.error(f"Failed to setup model: {model_config['name']}")
                    success = False
                
            except Exception as e:
                self.setup_progress["failed_models"] += 1
                self.logger.error(f"Error setting up model {model_config['name']}: {e}")
                success = False
        
        # Final progress update
        self.setup_progress["current_model"] = None
        if progress_callback:
            progress_callback(self.setup_progress)
        
        # Log summary
        duration = (datetime.now() - self.setup_progress["start_time"]).total_seconds()
        self.logger.info(f"Model setup completed in {duration:.1f}s: "
                        f"{self.setup_progress['downloaded_models']} successful, "
                        f"{self.setup_progress['failed_models']} failed")
        
        return success
    
    def _create_model_metadata(self, model_config: Dict) -> ModelMetadata:
        """Create ModelMetadata from configuration."""
        model_type = ModelType(model_config["model_type"])
        
        # Determine model path
        model_path = (self.cache_dir / model_config["model_type"] / 
                     model_config["name"])
        
        return ModelMetadata(
            name=model_config["name"],
            model_type=model_type,
            version=model_config["version"],
            size_mb=model_config["size_mb"],
            supported_languages=model_config["supported_languages"],
            device_requirements=[DeviceType(d) for d in model_config["device_requirements"]],
            model_path=model_path,
            config_path=None,
            checksum=model_config.get("checksum"),
            download_url=model_config["download_url"],
            description=model_config["description"],
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
    
    async def _download_model_with_progress(self, model_config: Dict, 
                                          progress_callback: Optional[callable] = None) -> bool:
        """Download a model with progress tracking."""
        try:
            def download_progress(current: int, total: int):
                if progress_callback:
                    # Update progress with download info
                    progress = self.setup_progress.copy()
                    progress["current_download_mb"] = current / (1024 * 1024)
                    progress["current_total_mb"] = total / (1024 * 1024)
                    progress_callback(progress)
            
            # Run download in thread pool to avoid blocking
            import asyncio
            loop = asyncio.get_event_loop()
            
            success = await loop.run_in_executor(
                None,
                self.model_loader.download_model,
                model_config["name"],
                ModelType(model_config["model_type"]),
                download_progress
            )
            
            if success:
                # Validate downloaded model
                return self.model_loader.validate_model(
                    model_config["name"],
                    ModelType(model_config["model_type"])
                )
            
            return False
            
        except Exception as e:
            self.logger.error(f"Download error for {model_config['name']}: {e}")
            return False
    
    def get_setup_status(self) -> Dict:
        """Get current setup status."""
        return self.setup_progress.copy()
    
    def validate_installation(self) -> Dict[str, bool]:
        """Validate the complete model installation."""
        validation_results = {}
        
        # Check each model type
        for model_type in ["asr", "mt"]:
            models = self.model_loader.list_available_models(ModelType(model_type))
            validation_results[f"{model_type}_models_available"] = len(models) > 0
            
            for model in models:
                model_key = f"{model_type}_{model.name}_valid"
                validation_results[model_key] = self.model_loader.validate_model(
                    model.name, model.model_type
                )
        
        # Overall validation
        validation_results["installation_complete"] = all(
            validation_results.values()
        )
        
        return validation_results
    
    def create_installation_report(self) -> str:
        """Create a detailed installation report."""
        report = []
        report.append("=" * 60)
        report.append("MODEL INSTALLATION REPORT")
        report.append("=" * 60)
        report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"Cache Directory: {self.cache_dir}")
        report.append("")
        
        # System requirements
        requirements = self.check_system_requirements()
        report.append("SYSTEM REQUIREMENTS:")
        for req, status in requirements.items():
            status_str = "✅ PASS" if status else "❌ FAIL"
            report.append(f"  {req}: {status_str}")
        report.append("")
        
        # Model status
        for model_type in ["asr", "mt"]:
            models = self.model_loader.list_available_models(ModelType(model_type))
            report.append(f"{model_type.upper()} MODELS ({len(models)} available):")
            
            for model in models:
                is_valid = self.model_loader.validate_model(model.name, model.model_type)
                status_str = "✅ VALID" if is_valid else "❌ INVALID"
                report.append(f"  {model.name}: {status_str}")
                report.append(f"    Version: {model.version}")
                report.append(f"    Size: {model.size_mb} MB")
                report.append(f"    Languages: {', '.join(model.supported_languages)}")
                report.append(f"    Path: {model.model_path}")
            report.append("")
        
        # Setup progress
        if self.setup_progress["start_time"]:
            report.append("SETUP STATISTICS:")
            report.append(f"  Total Models: {self.setup_progress['total_models']}")
            report.append(f"  Downloaded: {self.setup_progress['downloaded_models']}")
            report.append(f"  Failed: {self.setup_progress['failed_models']}")
            report.append(f"  Total Size: {self.setup_progress['estimated_total_size_mb']:.1f} MB")
            
            if self.setup_progress["start_time"]:
                duration = (datetime.now() - self.setup_progress["start_time"]).total_seconds()
                report.append(f"  Setup Time: {duration:.1f} seconds")
        
        report.append("=" * 60)
        
        return "\n".join(report)


def interactive_setup():
    """Interactive model setup wizard."""
    print("🚀 Real-time Interpretation System - Model Setup Wizard")
    print("=" * 60)
    
    # Initialize wizard
    wizard = ModelSetupWizard()
    
    # Check system requirements
    print("\n📋 Checking system requirements...")
    requirements = wizard.check_system_requirements()
    
    for req, status in requirements.items():
        status_str = "✅" if status else "❌"
        print(f"  {req}: {status_str}")
    
    if not all(requirements.values()):
        print("\n⚠️  Some system requirements are not met.")
        print("Please install missing dependencies and ensure sufficient disk space.")
        return False
    
    # Show available models
    print("\n📦 Available models:")
    available_models = wizard.list_available_models()
    
    for model_type, models in available_models.items():
        print(f"\n{model_type.upper()} Models:")
        for i, model in enumerate(models, 1):
            print(f"  {i}. {model['name']} ({model['size_mb']} MB)")
            print(f"     {model['description']}")
    
    # Get user selection
    print("\n🎯 Model selection:")
    print("1. Install all models (recommended)")
    print("2. Install minimal set (fastest)")
    print("3. Custom selection")
    
    choice = input("\nEnter your choice (1-3): ").strip()
    
    if choice == "1":
        # All models
        model_selection = {
            "asr": [m["name"] for m in available_models["asr"]],
            "mt": [m["name"] for m in available_models["mt"]]
        }
    elif choice == "2":
        # Minimal set (highest priority models)
        model_selection = {
            "asr": [available_models["asr"][0]["name"]],  # First ASR model
            "mt": [available_models["mt"][0]["name"], available_models["mt"][1]["name"]]  # First two MT models
        }
    elif choice == "3":
        # Custom selection
        model_selection = {"asr": [], "mt": []}
        
        for model_type, models in available_models.items():
            print(f"\nSelect {model_type.upper()} models (enter numbers separated by commas):")
            for i, model in enumerate(models, 1):
                print(f"  {i}. {model['name']}")
            
            selection = input(f"Enter {model_type.upper()} model numbers: ").strip()
            if selection:
                try:
                    indices = [int(x.strip()) - 1 for x in selection.split(",")]
                    model_selection[model_type] = [
                        models[i]["name"] for i in indices if 0 <= i < len(models)
                    ]
                except ValueError:
                    print("Invalid selection, skipping...")
    else:
        print("Invalid choice, exiting...")
        return False
    
    # Show setup plan
    plan = wizard.create_setup_plan(model_selection)
    print(f"\n📋 Setup plan:")
    print(f"  Models to download: {len(plan['models_to_download'])}")
    print(f"  Total size: {plan['total_size_mb']:.1f} MB")
    print(f"  Estimated time: {plan['estimated_time_minutes']:.1f} minutes")
    
    # Confirm setup
    confirm = input("\nProceed with setup? (y/N): ").strip().lower()
    if confirm != 'y':
        print("Setup cancelled.")
        return False
    
    # Progress callback
    def progress_callback(progress):
        current = progress["downloaded_models"]
        total = progress["total_models"]
        current_model = progress.get("current_model", "")
        
        if current_model:
            print(f"\r📥 [{current}/{total}] Downloading {current_model}...", end="", flush=True)
        else:
            print(f"\r✅ Setup complete: {current}/{total} models", flush=True)
    
    # Run setup
    print("\n🔄 Starting model setup...")
    try:
        success = asyncio.run(wizard.setup_models(model_selection, progress_callback))
        
        if success:
            print("\n🎉 Model setup completed successfully!")
            
            # Generate report
            report = wizard.create_installation_report()
            report_path = Path("model_installation_report.txt")
            report_path.write_text(report)
            print(f"📄 Installation report saved to: {report_path}")
            
            return True
        else:
            print("\n❌ Model setup completed with errors.")
            return False
            
    except KeyboardInterrupt:
        print("\n⏹️  Setup interrupted by user.")
        return False
    except Exception as e:
        print(f"\n💥 Setup failed: {e}")
        return False


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Automated model setup for real-time interpretation system"
    )
    parser.add_argument(
        "--interactive", "-i",
        action="store_true",
        help="Run interactive setup wizard"
    )
    parser.add_argument(
        "--cache-dir",
        type=Path,
        help="Model cache directory"
    )
    parser.add_argument(
        "--all-models",
        action="store_true",
        help="Download all available models"
    )
    parser.add_argument(
        "--minimal",
        action="store_true",
        help="Download minimal model set"
    )
    parser.add_argument(
        "--validate",
        action="store_true",
        help="Validate existing installation"
    )
    parser.add_argument(
        "--report",
        action="store_true",
        help="Generate installation report"
    )
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging()
    
    try:
        if args.interactive:
            success = interactive_setup()
            sys.exit(0 if success else 1)
        
        # Initialize wizard
        wizard = ModelSetupWizard(cache_dir=args.cache_dir)
        
        if args.validate:
            print("🔍 Validating installation...")
            validation = wizard.validate_installation()
            
            for key, status in validation.items():
                status_str = "✅" if status else "❌"
                print(f"  {key}: {status_str}")
            
            if validation.get("installation_complete", False):
                print("✅ Installation validation passed!")
                sys.exit(0)
            else:
                print("❌ Installation validation failed!")
                sys.exit(1)
        
        if args.report:
            print("📄 Generating installation report...")
            report = wizard.create_installation_report()
            print(report)
            sys.exit(0)
        
        # Automated setup
        available_models = wizard.list_available_models()
        
        if args.all_models:
            model_selection = {
                "asr": [m["name"] for m in available_models["asr"]],
                "mt": [m["name"] for m in available_models["mt"]]
            }
        elif args.minimal:
            model_selection = {
                "asr": [available_models["asr"][0]["name"]],
                "mt": [available_models["mt"][0]["name"], available_models["mt"][1]["name"]]
            }
        else:
            print("Please specify --interactive, --all-models, --minimal, --validate, or --report")
            sys.exit(1)
        
        print("🔄 Starting automated model setup...")
        success = asyncio.run(wizard.setup_models(model_selection))
        
        if success:
            print("🎉 Model setup completed successfully!")
            sys.exit(0)
        else:
            print("❌ Model setup failed!")
            sys.exit(1)
    
    except KeyboardInterrupt:
        print("\n⏹️  Setup interrupted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"💥 Setup failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()