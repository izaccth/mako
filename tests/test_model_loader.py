"""Tests for model loader functionality."""

import pytest
import json
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch, mock_open
from datetime import datetime

from src.models.loader import ModelLoader
from src.models.data_models import ModelMetadata, ModelType, DeviceType


@pytest.mark.unit
class TestModelLoader:
    """Test cases for ModelLoader."""
    
    def setup_method(self):
        """Set up test fixtures."""
        # Create temporary directory for testing
        self.temp_dir = Path(tempfile.mkdtemp())
        self.loader = ModelLoader(cache_dir=self.temp_dir, verify_checksums=True)
        
        # Create test model metadata
        self.test_metadata = ModelMetadata(
            name="test_asr_model",
            model_type=ModelType.ASR,
            version="1.0.0",
            size_mb=500.0,
            supported_languages=["th", "en"],
            device_requirements=[DeviceType.CPU, DeviceType.CUDA],
            model_path=self.temp_dir / "asr" / "test_asr_model" / "model.bin",
            checksum="abc123def456",
            download_url="https://example.com/model.bin",
            description="Test ASR model"
        )
    
    def teardown_method(self):
        """Clean up test fixtures."""
        if self.temp_dir.exists():
            shutil.rmtree(self.temp_dir)
    
    def test_initialization(self):
        """Test loader initialization."""
        # Check that cache directories were created
        assert (self.temp_dir / "asr").exists()
        assert (self.temp_dir / "mt").exists()
        assert (self.temp_dir / "config").exists()
        
        # Check registry file path
        registry_path = self.temp_dir / "config" / "model_registry.json"
        assert self.loader._registry_path == registry_path
    
    def test_register_model(self):
        """Test registering a model."""
        success = self.loader.register_model(self.test_metadata)
        assert success is True
        
        # Check that model was added to registry
        model_key = f"{self.test_metadata.model_type.value}:{self.test_metadata.name}"
        assert model_key in self.loader._model_registry
        
        # Verify registry data
        registry_data = self.loader._model_registry[model_key]
        assert registry_data["name"] == self.test_metadata.name
        assert registry_data["model_type"] == self.test_metadata.model_type.value
        assert registry_data["version"] == self.test_metadata.version
        assert registry_data["size_mb"] == self.test_metadata.size_mb
    
    def test_get_model_metadata(self):
        """Test getting model metadata."""
        # Register model first
        self.loader.register_model(self.test_metadata)
        
        # Get metadata
        retrieved_metadata = self.loader.get_model_metadata("test_asr_model", ModelType.ASR)
        
        assert retrieved_metadata is not None
        assert retrieved_metadata.name == self.test_metadata.name
        assert retrieved_metadata.model_type == self.test_metadata.model_type
        assert retrieved_metadata.version == self.test_metadata.version
        assert retrieved_metadata.size_mb == self.test_metadata.size_mb
    
    def test_get_model_metadata_not_found(self):
        """Test getting metadata for non-existent model."""
        metadata = self.loader.get_model_metadata("nonexistent_model", ModelType.ASR)
        assert metadata is None
    
    def test_list_available_models(self):
        """Test listing available models."""
        # Register multiple models
        asr_metadata = self.test_metadata
        mt_metadata = ModelMetadata(
            name="test_mt_model",
            model_type=ModelType.MT,
            version="1.0.0",
            size_mb=300.0,
            supported_languages=["th", "en"],
            device_requirements=[DeviceType.CPU],
            model_path=self.temp_dir / "mt" / "test_mt_model" / "model.bin"
        )
        
        self.loader.register_model(asr_metadata)
        self.loader.register_model(mt_metadata)
        
        # List all models
        all_models = self.loader.list_available_models()
        assert len(all_models) == 2
        
        # List ASR models only
        asr_models = self.loader.list_available_models(ModelType.ASR)
        assert len(asr_models) == 1
        assert asr_models[0].name == "test_asr_model"
        
        # List MT models only
        mt_models = self.loader.list_available_models(ModelType.MT)
        assert len(mt_models) == 1
        assert mt_models[0].name == "test_mt_model"
    
    def test_is_model_available_file_exists(self):
        """Test checking model availability when file exists."""
        # Register model
        self.loader.register_model(self.test_metadata)
        
        # Create model file
        self.test_metadata.model_path.parent.mkdir(parents=True, exist_ok=True)
        self.test_metadata.model_path.write_text("fake model data")
        
        # Mock checksum verification to pass
        with patch.object(self.loader, '_verify_file_checksum', return_value=True):
            is_available = self.loader.is_model_available("test_asr_model", ModelType.ASR)
        
        assert is_available is True
    
    def test_is_model_available_file_missing(self):
        """Test checking model availability when file is missing."""
        # Register model but don't create file
        self.loader.register_model(self.test_metadata)
        
        is_available = self.loader.is_model_available("test_asr_model", ModelType.ASR)
        assert is_available is False
    
    def test_is_model_available_checksum_fail(self):
        """Test model availability with checksum verification failure."""
        # Register model
        self.loader.register_model(self.test_metadata)
        
        # Create model file
        self.test_metadata.model_path.parent.mkdir(parents=True, exist_ok=True)
        self.test_metadata.model_path.write_text("fake model data")
        
        # Mock checksum verification to fail
        with patch.object(self.loader, '_verify_file_checksum', return_value=False):
            is_available = self.loader.is_model_available("test_asr_model", ModelType.ASR)
        
        assert is_available is False
    
    def test_download_http_model_not_available(self):
        """Test downloading model when requests is not available."""
        # Register model with HTTP URL
        self.test_metadata.download_url = "https://example.com/model.bin"
        self.loader.register_model(self.test_metadata)
        
        # Test with requests not available (default state)
        success = self.loader.download_model("test_asr_model", ModelType.ASR)
        assert success is False
    
    def test_download_model_no_url(self):
        """Test downloading model without download URL."""
        # Register model without download URL
        metadata_no_url = ModelMetadata(
            name="test_model_no_url",
            model_type=ModelType.ASR,
            version="1.0.0",
            size_mb=100.0,
            supported_languages=["en"],
            device_requirements=[DeviceType.CPU],
            model_path=self.temp_dir / "asr" / "test_model_no_url" / "model.bin"
        )
        self.loader.register_model(metadata_no_url)
        
        success = self.loader.download_model("test_model_no_url", ModelType.ASR)
        assert success is False
    
    def test_validate_model_success(self):
        """Test successful model validation."""
        # Register model
        self.loader.register_model(self.test_metadata)
        
        # Create model file and directory structure
        model_dir = self.test_metadata.model_path.parent
        model_dir.mkdir(parents=True, exist_ok=True)
        self.test_metadata.model_path.write_text("fake model data")
        
        # Create config file (common for ASR models)
        (model_dir / "config.json").write_text('{"model_type": "asr"}')
        
        # Mock checksum verification
        with patch.object(self.loader, '_verify_file_checksum', return_value=True):
            is_valid = self.loader.validate_model("test_asr_model", ModelType.ASR)
        
        assert is_valid is True
    
    def test_validate_model_file_missing(self):
        """Test model validation with missing file."""
        # Register model but don't create file
        self.loader.register_model(self.test_metadata)
        
        is_valid = self.loader.validate_model("test_asr_model", ModelType.ASR)
        assert is_valid is False
    
    def test_remove_model(self):
        """Test removing a model."""
        # Register model
        self.loader.register_model(self.test_metadata)
        
        # Create model file
        self.test_metadata.model_path.parent.mkdir(parents=True, exist_ok=True)
        self.test_metadata.model_path.write_text("fake model data")
        
        # Remove model
        success = self.loader.remove_model("test_asr_model", ModelType.ASR)
        assert success is True
        
        # Check file was removed
        assert not self.test_metadata.model_path.exists()
        
        # Check model was removed from registry
        metadata = self.loader.get_model_metadata("test_asr_model", ModelType.ASR)
        assert metadata is None
    
    def test_get_cache_size(self):
        """Test getting cache size."""
        # Create some files in cache
        test_file1 = self.temp_dir / "asr" / "test_file1.bin"
        test_file1.parent.mkdir(parents=True, exist_ok=True)
        test_file1.write_text("x" * 1024)  # 1KB file
        
        test_file2 = self.temp_dir / "mt" / "test_file2.bin"
        test_file2.parent.mkdir(parents=True, exist_ok=True)
        test_file2.write_text("x" * 2048)  # 2KB file
        
        cache_size_mb = self.loader.get_cache_size()
        expected_size_mb = (1024 + 2048) / (1024 * 1024)  # Convert to MB
        
        assert abs(cache_size_mb - expected_size_mb) < 0.01  # Allow small floating point differences
    
    def test_cleanup_cache(self):
        """Test cache cleanup."""
        # Create old file
        old_file = self.temp_dir / "asr" / "old_model.bin"
        old_file.parent.mkdir(parents=True, exist_ok=True)
        old_file.write_text("old model data")
        
        # Set file modification time to old
        import os
        old_timestamp = datetime.now().timestamp() - (31 * 24 * 3600)  # 31 days ago
        os.utime(old_file, (old_timestamp, old_timestamp))
        
        # Create new file
        new_file = self.temp_dir / "asr" / "new_model.bin"
        new_file.write_text("new model data")
        
        # Cleanup files older than 30 days
        removed_count = self.loader.cleanup_cache(max_age_days=30)
        
        assert removed_count == 1
        assert not old_file.exists()
        assert new_file.exists()
    
    def test_verify_file_checksum_success(self):
        """Test successful checksum verification."""
        # Create test file
        test_file = self.temp_dir / "test_file.bin"
        test_content = b"test content for checksum"
        test_file.write_bytes(test_content)
        
        # Calculate expected checksum
        import hashlib
        expected_checksum = hashlib.sha256(test_content).hexdigest()
        
        # Verify checksum
        is_valid = self.loader._verify_file_checksum(test_file, expected_checksum)
        assert is_valid is True
    
    def test_verify_file_checksum_failure(self):
        """Test checksum verification failure."""
        # Create test file
        test_file = self.temp_dir / "test_file.bin"
        test_file.write_bytes(b"test content")
        
        # Use wrong checksum
        wrong_checksum = "wrong_checksum_value"
        
        # Verify checksum
        is_valid = self.loader._verify_file_checksum(test_file, wrong_checksum)
        assert is_valid is False
    
    def test_registry_persistence(self):
        """Test that registry is persisted to file."""
        # Register model
        self.loader.register_model(self.test_metadata)
        
        # Check registry file exists
        registry_file = self.temp_dir / "config" / "model_registry.json"
        assert registry_file.exists()
        
        # Load registry from file and verify content
        with open(registry_file, 'r') as f:
            registry_data = json.load(f)
        
        model_key = f"{self.test_metadata.model_type.value}:{self.test_metadata.name}"
        assert model_key in registry_data
        assert registry_data[model_key]["name"] == self.test_metadata.name
    
    def test_registry_loading_on_init(self):
        """Test loading existing registry on initialization."""
        # Create registry file manually
        registry_file = self.temp_dir / "config" / "model_registry.json"
        registry_data = {
            "asr:existing_model": {
                "name": "existing_model",
                "model_type": "asr",
                "version": "1.0.0",
                "size_mb": 100.0,
                "supported_languages": ["en"],
                "device_requirements": ["cpu"],
                "model_path": str(self.temp_dir / "asr" / "existing_model" / "model.bin"),
                "config_path": None,
                "checksum": None,
                "download_url": None,
                "description": None,
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat()
            }
        }
        
        with open(registry_file, 'w') as f:
            json.dump(registry_data, f)
        
        # Create new loader instance
        new_loader = ModelLoader(cache_dir=self.temp_dir)
        
        # Check that existing model was loaded
        metadata = new_loader.get_model_metadata("existing_model", ModelType.ASR)
        assert metadata is not None
        assert metadata.name == "existing_model"