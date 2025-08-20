"""Tests for model manager functionality."""

import pytest
import threading
import time
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path

from src.models.manager import ModelManager
from src.models.data_models import ModelType, DeviceType, LoadRequest, ModelStatus, ModelMetadata
from src.config.schemas import SystemConfig, ModelConfig


@pytest.mark.unit
class TestModelManager:
    """Test cases for ModelManager."""
    
    def setup_method(self):
        """Set up test fixtures."""
        # Create test configurations
        self.system_config = SystemConfig(
            max_memory_usage_gb=12,
            max_gpu_temperature=75,
            model_cache_size_gb=8,
            enable_gpu_acceleration=True
        )
        
        self.model_config = ModelConfig(
            auto_download_models=True,
            verify_model_integrity=True,
            enable_model_updates=True
        )
        
        # Mock the components to avoid actual initialization
        with patch('src.models.manager.ModelCache') as mock_cache_class, \
             patch('src.models.manager.ModelLoader') as mock_loader_class, \
             patch('src.models.manager.ResourceAllocator') as mock_allocator_class, \
             patch('threading.Thread') as mock_thread_class:
            
            # Set up mocks
            self.mock_cache = Mock()
            self.mock_loader = Mock()
            self.mock_allocator = Mock()
            self.mock_thread = Mock()
            
            mock_cache_class.return_value = self.mock_cache
            mock_loader_class.return_value = self.mock_loader
            mock_allocator_class.return_value = self.mock_allocator
            mock_thread_class.return_value = self.mock_thread
            
            # Create manager instance
            self.manager = ModelManager(self.system_config, self.model_config)
    
    def teardown_method(self):
        """Clean up test fixtures."""
        if hasattr(self.manager, 'shutdown'):
            # Mock the list_models to return empty list for shutdown
            self.mock_cache.list_models.return_value = []
            self.manager.shutdown()
    
    def test_initialization(self):
        """Test manager initialization."""
        assert self.manager._system_config == self.system_config
        assert self.manager._model_config == self.model_config
        assert self.manager._cache == self.mock_cache
        assert self.manager._loader == self.mock_loader
        assert self.manager._allocator == self.mock_allocator
    
    def test_load_model_from_cache(self):
        """Test loading model that's already cached."""
        # Set up mock cached entry
        mock_model_instance = Mock()
        mock_cache_entry = Mock()
        mock_cache_entry.model_instance = mock_model_instance
        
        self.mock_cache.get.return_value = mock_cache_entry
        
        # Create load request
        request = LoadRequest(
            model_name="test_model",
            model_type=ModelType.ASR,
            device_preference=DeviceType.CPU,
            force_reload=False
        )
        
        # Load model
        result = self.manager.load_model(request)
        
        assert result == mock_model_instance
        self.mock_cache.get.assert_called_once_with("asr:test_model")
    
    def test_load_model_not_cached(self):
        """Test loading model that's not cached."""
        # Set up mocks
        self.mock_cache.get.return_value = None  # Not cached
        
        # Mock metadata
        mock_metadata = ModelMetadata(
            name="test_model",
            model_type=ModelType.ASR,
            version="1.0",
            size_mb=500.0,
            supported_languages=["en"],
            device_requirements=[DeviceType.CPU],
            model_path=Path("/path/to/model")
        )
        self.mock_loader.get_model_metadata.return_value = mock_metadata
        self.mock_loader.is_model_available.return_value = True
        
        # Mock allocation
        mock_allocation = Mock()
        mock_allocation.device = DeviceType.CPU
        mock_allocation.allocation_id = "alloc_123"
        self.mock_allocator.allocate_resources.return_value = mock_allocation
        
        # Mock model loading
        mock_model_instance = Mock()
        with patch.object(self.manager, '_load_model_instance', return_value=mock_model_instance):
            self.mock_cache.put.return_value = True
            
            # Create load request
            request = LoadRequest(
                model_name="test_model",
                model_type=ModelType.ASR,
                device_preference=DeviceType.CPU
            )
            
            # Load model
            result = self.manager.load_model(request)
        
        assert result == mock_model_instance
        self.mock_loader.get_model_metadata.assert_called_once_with("test_model", ModelType.ASR)
        self.mock_allocator.allocate_resources.assert_called_once()
        self.mock_cache.put.assert_called_once()
    
    def test_load_model_metadata_not_found(self):
        """Test loading model with missing metadata."""
        self.mock_cache.get.return_value = None
        self.mock_loader.get_model_metadata.return_value = None
        
        request = LoadRequest(
            model_name="nonexistent_model",
            model_type=ModelType.ASR
        )
        
        result = self.manager.load_model(request)
        
        assert result is None
        assert self.manager.get_model_status("nonexistent_model", ModelType.ASR) == ModelStatus.ERROR
    
    def test_load_model_not_available_auto_download(self):
        """Test loading unavailable model with auto-download enabled."""
        self.mock_cache.get.return_value = None
        
        # Mock metadata
        mock_metadata = ModelMetadata(
            name="test_model",
            model_type=ModelType.ASR,
            version="1.0",
            size_mb=500.0,
            supported_languages=["en"],
            device_requirements=[DeviceType.CPU],
            model_path=Path("/path/to/model")
        )
        self.mock_loader.get_model_metadata.return_value = mock_metadata
        self.mock_loader.is_model_available.return_value = False
        self.mock_loader.download_model.return_value = True
        
        # Mock successful allocation and loading
        mock_allocation = Mock()
        mock_allocation.device = DeviceType.CPU
        mock_allocation.allocation_id = "alloc_123"
        self.mock_allocator.allocate_resources.return_value = mock_allocation
        
        mock_model_instance = Mock()
        with patch.object(self.manager, '_load_model_instance', return_value=mock_model_instance):
            self.mock_cache.put.return_value = True
            
            request = LoadRequest(
                model_name="test_model",
                model_type=ModelType.ASR
            )
            
            result = self.manager.load_model(request)
        
        assert result == mock_model_instance
        self.mock_loader.download_model.assert_called_once_with("test_model", ModelType.ASR)
    
    def test_load_model_allocation_failure(self):
        """Test loading model with resource allocation failure."""
        self.mock_cache.get.return_value = None
        
        mock_metadata = ModelMetadata(
            name="test_model",
            model_type=ModelType.ASR,
            version="1.0",
            size_mb=500.0,
            supported_languages=["en"],
            device_requirements=[DeviceType.CPU],
            model_path=Path("/path/to/model")
        )
        self.mock_loader.get_model_metadata.return_value = mock_metadata
        self.mock_loader.is_model_available.return_value = True
        self.mock_allocator.allocate_resources.return_value = None  # Allocation failed
        
        request = LoadRequest(
            model_name="test_model",
            model_type=ModelType.ASR
        )
        
        result = self.manager.load_model(request)
        
        assert result is None
        assert self.manager.get_model_status("test_model", ModelType.ASR) == ModelStatus.ERROR
    
    def test_unload_model(self):
        """Test unloading a model."""
        # Mock cached entry
        mock_model_instance = Mock()
        mock_model_instance.unload_model = Mock()
        mock_cache_entry = Mock()
        mock_cache_entry.model_instance = mock_model_instance
        
        self.mock_cache.remove.return_value = mock_cache_entry
        
        # Mock allocation
        mock_allocation = Mock()
        mock_allocation.allocation_id = "alloc_123"
        self.manager._allocations["asr:test_model"] = mock_allocation
        
        # Unload model
        success = self.manager.unload_model("test_model", ModelType.ASR)
        
        assert success is True
        self.mock_cache.remove.assert_called_once_with("asr:test_model")
        mock_model_instance.unload_model.assert_called_once()
        self.mock_allocator.deallocate_resources.assert_called_once_with("alloc_123")
        assert self.manager.get_model_status("test_model", ModelType.ASR) == ModelStatus.NOT_LOADED
    
    def test_get_model(self):
        """Test getting a loaded model."""
        mock_model_instance = Mock()
        mock_cache_entry = Mock()
        mock_cache_entry.model_instance = mock_model_instance
        
        self.mock_cache.get.return_value = mock_cache_entry
        
        result = self.manager.get_model("test_model", ModelType.ASR)
        
        assert result == mock_model_instance
        self.mock_cache.get.assert_called_once_with("asr:test_model")
    
    def test_get_model_not_loaded(self):
        """Test getting a model that's not loaded."""
        self.mock_cache.get.return_value = None
        
        result = self.manager.get_model("test_model", ModelType.ASR)
        
        assert result is None
    
    def test_get_model_status(self):
        """Test getting model status."""
        # Set status manually
        self.manager._model_status["asr:test_model"] = ModelStatus.LOADED
        
        status = self.manager.get_model_status("test_model", ModelType.ASR)
        assert status == ModelStatus.LOADED
        
        # Test default status for unknown model
        status = self.manager.get_model_status("unknown_model", ModelType.ASR)
        assert status == ModelStatus.NOT_LOADED
    
    def test_list_loaded_models(self):
        """Test listing loaded models."""
        expected_models = ["asr:model1", "mt:model2"]
        self.mock_cache.list_models.return_value = expected_models
        
        result = self.manager.list_loaded_models()
        
        assert result == expected_models
        self.mock_cache.list_models.assert_called_once()
    
    def test_list_available_models(self):
        """Test listing available models."""
        expected_models = [Mock(), Mock()]
        self.mock_loader.list_available_models.return_value = expected_models
        
        result = self.manager.list_available_models(ModelType.ASR)
        
        assert result == expected_models
        self.mock_loader.list_available_models.assert_called_once_with(ModelType.ASR)
    
    def test_register_model(self):
        """Test registering a model."""
        mock_metadata = Mock()
        self.mock_loader.register_model.return_value = True
        
        result = self.manager.register_model(mock_metadata)
        
        assert result is True
        self.mock_loader.register_model.assert_called_once_with(mock_metadata)
    
    def test_download_model(self):
        """Test downloading a model."""
        progress_callback = Mock()
        self.mock_loader.download_model.return_value = True
        
        result = self.manager.download_model("test_model", ModelType.ASR, progress_callback)
        
        assert result is True
        self.mock_loader.download_model.assert_called_once_with("test_model", ModelType.ASR, progress_callback)
    
    def test_validate_model(self):
        """Test validating a model."""
        self.mock_loader.validate_model.return_value = True
        
        result = self.manager.validate_model("test_model", ModelType.ASR)
        
        assert result is True
        self.mock_loader.validate_model.assert_called_once_with("test_model", ModelType.ASR)
    
    def test_get_resource_info(self):
        """Test getting resource information."""
        expected_info = Mock()
        self.mock_allocator.get_resource_info.return_value = expected_info
        
        result = self.manager.get_resource_info()
        
        assert result == expected_info
        self.mock_allocator.get_resource_info.assert_called_once()
    
    def test_get_cache_stats(self):
        """Test getting cache statistics."""
        expected_stats = Mock()
        self.mock_cache.get_stats.return_value = expected_stats
        
        result = self.manager.get_cache_stats()
        
        assert result == expected_stats
        self.mock_cache.get_stats.assert_called_once()
    
    def test_should_throttle(self):
        """Test throttling check."""
        self.mock_allocator.should_throttle.return_value = True
        
        result = self.manager.should_throttle()
        
        assert result is True
        # Note: may be called multiple times due to background monitoring
        assert self.mock_allocator.should_throttle.call_count >= 1
    
    def test_cleanup_cache(self):
        """Test cache cleanup."""
        self.mock_cache.cleanup_expired.return_value = 3
        
        result = self.manager.cleanup_cache(max_age_hours=12)
        
        assert result == 3
        # Check that it was called with the right parameter (may be called multiple times)
        assert any(call[0][0] == 12 for call in self.mock_cache.cleanup_expired.call_args_list)
    
    def test_update_config(self):
        """Test updating configuration."""
        new_system_config = SystemConfig(
            model_cache_size_gb=16,
            max_gpu_temperature=80
        )
        new_model_config = ModelConfig(
            auto_download_models=False
        )
        
        self.manager.update_config(new_system_config, new_model_config)
        
        assert self.manager._system_config == new_system_config
        assert self.manager._model_config == new_model_config
        
        # Check that components were updated
        self.mock_cache.update_memory_limits.assert_called_once()
        self.mock_allocator.update_limits.assert_called_once()
    
    def test_force_reload(self):
        """Test force reloading a model."""
        # Set up mocks for successful reload
        self.mock_cache.get.return_value = None  # Force cache miss
        
        mock_metadata = ModelMetadata(
            name="test_model",
            model_type=ModelType.ASR,
            version="1.0",
            size_mb=500.0,
            supported_languages=["en"],
            device_requirements=[DeviceType.CPU],
            model_path=Path("/path/to/model")
        )
        self.mock_loader.get_model_metadata.return_value = mock_metadata
        self.mock_loader.is_model_available.return_value = True
        
        mock_allocation = Mock()
        mock_allocation.device = DeviceType.CPU
        mock_allocation.allocation_id = "alloc_123"
        self.mock_allocator.allocate_resources.return_value = mock_allocation
        
        mock_model_instance = Mock()
        with patch.object(self.manager, '_load_model_instance', return_value=mock_model_instance):
            self.mock_cache.put.return_value = True
            
            request = LoadRequest(
                model_name="test_model",
                model_type=ModelType.ASR,
                force_reload=True
            )
            
            result = self.manager.load_model(request)
        
        assert result == mock_model_instance
        # Should not check cache when force_reload=True
        self.mock_cache.get.assert_not_called()
    
    def test_concurrent_load_requests(self):
        """Test handling concurrent load requests for the same model."""
        # This test would be more complex in a real scenario
        # For now, just test that the manager can handle multiple requests
        
        def load_model_worker():
            request = LoadRequest(
                model_name="concurrent_model",
                model_type=ModelType.ASR
            )
            return self.manager.load_model(request)
        
        # Set up mocks for failure to avoid complex setup
        self.mock_cache.get.return_value = None
        self.mock_loader.get_model_metadata.return_value = None
        
        # Run multiple threads
        threads = []
        for _ in range(3):
            thread = threading.Thread(target=load_model_worker)
            threads.append(thread)
            thread.start()
        
        # Wait for completion
        for thread in threads:
            thread.join()
        
        # All should fail due to missing metadata, but no crashes
        assert self.manager.get_model_status("concurrent_model", ModelType.ASR) == ModelStatus.ERROR