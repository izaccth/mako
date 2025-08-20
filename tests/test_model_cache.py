"""Tests for model cache functionality."""

import pytest
import threading
import time
from datetime import datetime, timedelta
from unittest.mock import Mock, MagicMock

from src.models.cache import ModelCache
from src.models.data_models import ModelMetadata, ModelType, DeviceType


@pytest.mark.unit
class TestModelCache:
    """Test cases for ModelCache."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.cache = ModelCache(max_memory_mb=1024, max_entries=5)
        
        # Create mock model metadata
        self.metadata1 = ModelMetadata(
            name="test_model_1",
            model_type=ModelType.ASR,
            version="1.0",
            size_mb=100.0,
            supported_languages=["th", "en"],
            device_requirements=[DeviceType.CPU, DeviceType.CUDA],
            model_path="/path/to/model1"
        )
        
        self.metadata2 = ModelMetadata(
            name="test_model_2",
            model_type=ModelType.MT,
            version="1.0",
            size_mb=200.0,
            supported_languages=["th", "en"],
            device_requirements=[DeviceType.CPU],
            model_path="/path/to/model2"
        )
        
        # Create mock model instances
        self.model1 = Mock()
        self.model1.unload_model = Mock()
        
        self.model2 = Mock()
        self.model2.unload_model = Mock()
    
    def test_cache_initialization(self):
        """Test cache initialization."""
        assert self.cache.get_memory_usage() == 0
        assert self.cache.get_entry_count() == 0
        assert self.cache.list_models() == []
    
    def test_put_and_get_model(self):
        """Test putting and getting models from cache."""
        # Put model in cache
        success = self.cache.put("model1", self.model1, self.metadata1, DeviceType.CPU, 100.0)
        assert success is True
        
        # Get model from cache
        entry = self.cache.get("model1")
        assert entry is not None
        assert entry.model_instance == self.model1
        assert entry.metadata == self.metadata1
        assert entry.device == DeviceType.CPU
        assert entry.memory_usage_mb == 100.0
        
        # Check cache statistics
        assert self.cache.get_memory_usage() == 100.0
        assert self.cache.get_entry_count() == 1
        assert "model1" in self.cache.list_models()
    
    def test_cache_miss(self):
        """Test cache miss scenario."""
        entry = self.cache.get("nonexistent_model")
        assert entry is None
        
        stats = self.cache.get_stats()
        assert stats.miss_rate == 1.0
        assert stats.hit_rate == 0.0
    
    def test_cache_hit_updates_access(self):
        """Test that cache hits update access statistics."""
        # Put model in cache
        self.cache.put("model1", self.model1, self.metadata1, DeviceType.CPU, 100.0)
        
        # Get model multiple times
        entry1 = self.cache.get("model1")
        initial_access_count = entry1.access_count
        initial_access_time = entry1.last_accessed
        
        time.sleep(0.01)  # Small delay to ensure timestamp difference
        
        entry2 = self.cache.get("model1")
        assert entry2.access_count == initial_access_count + 1
        assert entry2.last_accessed > initial_access_time
    
    def test_lru_eviction(self):
        """Test LRU eviction when cache is full."""
        # Fill cache to capacity
        models = []
        for i in range(5):  # max_entries = 5
            model = Mock()
            model.unload_model = Mock()
            metadata = ModelMetadata(
                name=f"model_{i}",
                model_type=ModelType.ASR,
                version="1.0",
                size_mb=100.0,
                supported_languages=["en"],
                device_requirements=[DeviceType.CPU],
                model_path=f"/path/to/model{i}"
            )
            models.append((model, metadata))
            self.cache.put(f"model_{i}", model, metadata, DeviceType.CPU, 100.0)
        
        assert self.cache.get_entry_count() == 5
        
        # Access model_1 to make it more recently used
        self.cache.get("model_1")
        
        # Add one more model to trigger eviction
        new_model = Mock()
        new_model.unload_model = Mock()
        new_metadata = ModelMetadata(
            name="new_model",
            model_type=ModelType.ASR,
            version="1.0",
            size_mb=100.0,
            supported_languages=["en"],
            device_requirements=[DeviceType.CPU],
            model_path="/path/to/new_model"
        )
        
        success = self.cache.put("new_model", new_model, new_metadata, DeviceType.CPU, 100.0)
        assert success is True
        
        # Check that least recently used model was evicted (model_0)
        assert self.cache.get("model_0") is None
        assert self.cache.get("model_1") is not None  # Should still be there
        assert self.cache.get("new_model") is not None
        
        # Check that unload_model was called on evicted model
        models[0][0].unload_model.assert_called_once()
    
    def test_memory_based_eviction(self):
        """Test eviction based on memory limits."""
        cache = ModelCache(max_memory_mb=300, max_entries=10)
        
        # Add models that fit within memory limit
        model1 = Mock()
        model1.unload_model = Mock()
        cache.put("model1", model1, self.metadata1, DeviceType.CPU, 100.0)
        
        model2 = Mock()
        model2.unload_model = Mock()
        cache.put("model2", model2, self.metadata2, DeviceType.CPU, 150.0)
        
        # Total so far: 250MB (within 300MB limit)
        assert cache.get_memory_usage() == 250.0
        
        # This should trigger eviction of model1 (LRU) to fit model3
        model3 = Mock()
        model3.unload_model = Mock()
        metadata3 = ModelMetadata(
            name="model3",
            model_type=ModelType.ASR,
            version="1.0",
            size_mb=100.0,  # Reduced size to test precise eviction
            supported_languages=["en"],
            device_requirements=[DeviceType.CPU],
            model_path="/path/to/model3"
        )
        
        success = cache.put("model3", model3, metadata3, DeviceType.CPU, 100.0)
        assert success is True
        
        # Check eviction occurred - model1 should be evicted, model2 and model3 should remain
        assert cache.get("model1") is None
        assert cache.get("model2") is not None
        assert cache.get("model3") is not None
        assert cache.get_memory_usage() == 250.0  # 150 + 100
        
        model1.unload_model.assert_called_once()
    
    def test_remove_model(self):
        """Test removing models from cache."""
        # Add model to cache
        self.cache.put("model1", self.model1, self.metadata1, DeviceType.CPU, 100.0)
        assert self.cache.get("model1") is not None
        
        # Remove model
        removed_entry = self.cache.remove("model1")
        assert removed_entry is not None
        assert removed_entry.model_instance == self.model1
        
        # Check model is no longer in cache
        assert self.cache.get("model1") is None
        assert self.cache.get_entry_count() == 0
        assert self.cache.get_memory_usage() == 0
    
    def test_clear_cache(self):
        """Test clearing all cache entries."""
        # Add multiple models
        self.cache.put("model1", self.model1, self.metadata1, DeviceType.CPU, 100.0)
        self.cache.put("model2", self.model2, self.metadata2, DeviceType.CPU, 200.0)
        
        assert self.cache.get_entry_count() == 2
        
        # Clear cache
        self.cache.clear()
        
        assert self.cache.get_entry_count() == 0
        assert self.cache.get_memory_usage() == 0
        assert self.cache.list_models() == []
    
    def test_cleanup_expired(self):
        """Test cleanup of expired entries."""
        # Add model to cache
        self.cache.put("model1", self.model1, self.metadata1, DeviceType.CPU, 100.0)
        
        # Manually set last_accessed to old time
        entry = self.cache.get("model1")
        entry.last_accessed = datetime.now() - timedelta(hours=25)
        
        # Cleanup expired entries (max_age_hours=24)
        removed_count = self.cache.cleanup_expired(max_age_hours=24)
        
        assert removed_count == 1
        assert self.cache.get("model1") is None
        self.model1.unload_model.assert_called_once()
    
    def test_update_memory_limits(self):
        """Test updating cache memory limits."""
        # Add models to cache
        self.cache.put("model1", self.model1, self.metadata1, DeviceType.CPU, 100.0)
        self.cache.put("model2", self.model2, self.metadata2, DeviceType.CPU, 200.0)
        
        assert self.cache.get_entry_count() == 2
        
        # Reduce memory limit to force eviction - need to be more aggressive
        self.cache.update_memory_limits(max_memory_mb=120, max_entries=5)
        
        # Should evict models to fit within memory limit
        # With 100MB + 200MB = 300MB total, and limit of 120MB, both models need to be evicted
        # since neither individual model fits in 120MB limit with the other
        assert self.cache.get_entry_count() <= 1
        assert self.cache.get_memory_usage() <= 120
    
    def test_cache_stats(self):
        """Test cache statistics calculation."""
        # Add model and access it
        self.cache.put("model1", self.model1, self.metadata1, DeviceType.CPU, 100.0)
        self.cache.get("model1")  # Hit
        self.cache.get("nonexistent")  # Miss
        
        stats = self.cache.get_stats()
        
        assert stats.total_entries == 1
        assert stats.total_memory_usage_mb == 100.0
        assert stats.hit_rate == 0.5  # 1 hit out of 2 requests
        assert stats.miss_rate == 0.5  # 1 miss out of 2 requests
        assert stats.load_count == 1
        assert stats.eviction_count == 0
    
    def test_thread_safety(self):
        """Test thread safety of cache operations."""
        def worker(thread_id):
            for i in range(10):
                model = Mock()
                model.unload_model = Mock()
                metadata = ModelMetadata(
                    name=f"model_{thread_id}_{i}",
                    model_type=ModelType.ASR,
                    version="1.0",
                    size_mb=10.0,
                    supported_languages=["en"],
                    device_requirements=[DeviceType.CPU],
                    model_path=f"/path/to/model_{thread_id}_{i}"
                )
                
                self.cache.put(f"model_{thread_id}_{i}", model, metadata, DeviceType.CPU, 10.0)
                entry = self.cache.get(f"model_{thread_id}_{i}")
                assert entry is not None
        
        # Run multiple threads concurrently
        threads = []
        for i in range(5):
            thread = threading.Thread(target=worker, args=(i,))
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        # Verify cache is in consistent state
        assert self.cache.get_entry_count() <= 5  # Due to eviction
        stats = self.cache.get_stats()
        assert stats.load_count > 0