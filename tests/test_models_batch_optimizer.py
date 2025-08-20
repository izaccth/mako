"""Tests for batch optimizer module."""

import pytest
import time
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock
from dataclasses import dataclass
from typing import Dict, Any

from src.models.batch_optimizer import (
    BatchOptimizer,
    BatchOptimizationConfig,
    BatchPerformanceMetrics,
    ModelType,
    DeviceType
)
from src.models.resource_monitor import ResourceMonitor, ResourceMetrics


@pytest.mark.unit
class TestBatchOptimizationConfig:
    """Test BatchOptimizationConfig dataclass."""
    
    def test_default_config(self):
        """Test default configuration values."""
        config = BatchOptimizationConfig()
        
        assert config.min_batch_size == 1
        assert config.max_batch_size == 32
        assert config.target_memory_usage_percent == 70.0
        assert config.target_gpu_memory_usage_percent == 75.0
        assert config.performance_history_size == 50
        assert config.adaptation_rate == 0.1
        assert config.enable_dynamic_adjustment is True
    
    def test_custom_config(self):
        """Test custom configuration values."""
        config = BatchOptimizationConfig(
            min_batch_size=2,
            max_batch_size=64,
            target_memory_usage_percent=80.0,
            enable_dynamic_adjustment=False
        )
        
        assert config.min_batch_size == 2
        assert config.max_batch_size == 64
        assert config.target_memory_usage_percent == 80.0
        assert config.enable_dynamic_adjustment is False


@pytest.mark.unit
class TestBatchPerformanceMetrics:
    """Test BatchPerformanceMetrics dataclass."""
    
    def test_metrics_creation(self):
        """Test creating performance metrics."""
        metrics = BatchPerformanceMetrics(
            batch_size=8,
            processing_time_ms=150.5,
            memory_usage_mb=512.0,
            gpu_memory_usage_mb=1024.0,
            throughput_items_per_second=53.2,
            success_rate=0.95,
            timestamp=time.time()
        )
        
        assert metrics.batch_size == 8
        assert metrics.processing_time_ms == 150.5
        assert metrics.memory_usage_mb == 512.0
        assert metrics.gpu_memory_usage_mb == 1024.0
        assert metrics.throughput_items_per_second == 53.2
        assert metrics.success_rate == 0.95
        assert isinstance(metrics.timestamp, float)


@pytest.mark.unit
class TestBatchOptimizer:
    """Test BatchOptimizer class."""
    
    @pytest.fixture
    def mock_resource_monitor(self):
        """Create mock resource monitor."""
        monitor = Mock(spec=ResourceMonitor)
        metrics = ResourceMetrics(
            timestamp=datetime.now(),
            cpu_usage_percent=50.0,
            memory_usage_percent=60.0,
            memory_available_mb=8192.0,
            gpu_usage_percent=40.0,
            gpu_memory_usage_percent=30.0,
            gpu_temperature=65.0
        )
        monitor.get_current_metrics.return_value = metrics
        return monitor
    
    @pytest.fixture
    def optimizer_config(self):
        """Create test configuration."""
        return BatchOptimizationConfig(
            min_batch_size=1,
            max_batch_size=16,
            enable_dynamic_adjustment=True
        )
    
    @pytest.fixture
    def batch_optimizer(self, mock_resource_monitor, optimizer_config):
        """Create BatchOptimizer instance."""
        return BatchOptimizer(
            resource_monitor=mock_resource_monitor,
            config=optimizer_config
        )
    
    def test_initialization(self, batch_optimizer):
        """Test BatchOptimizer initialization."""
        assert batch_optimizer._resource_monitor is not None
        assert batch_optimizer._config is not None
        assert isinstance(batch_optimizer._performance_history, dict)
        assert isinstance(batch_optimizer._optimal_batch_sizes, dict)
        assert isinstance(batch_optimizer._device_capabilities, dict)
    
    def test_initialization_without_monitor(self):
        """Test initialization without resource monitor."""
        optimizer = BatchOptimizer()
        assert optimizer._resource_monitor is None
        assert optimizer._config is not None
    
    @patch('src.models.batch_optimizer.psutil')
    def test_get_optimal_batch_size_new_key(self, mock_psutil, batch_optimizer):
        """Test getting optimal batch size for new model/device combination."""
        mock_psutil.cpu_count.return_value = 8
        mock_psutil.virtual_memory.return_value.total = 16 * 1024**3  # 16GB
        
        batch_size = batch_optimizer.get_optimal_batch_size(
            ModelType.ASR,
            DeviceType.CPU,
            total_items=100
        )
        
        assert isinstance(batch_size, int)
        assert 1 <= batch_size <= 16  # Within config bounds
        assert batch_size <= 100  # Not more than total items
    
    def test_get_optimal_batch_size_cached(self, batch_optimizer):
        """Test getting cached optimal batch size."""
        # Set a cached value
        key = "asr_cpu"
        batch_optimizer._optimal_batch_sizes[key] = 8
        
        batch_size = batch_optimizer.get_optimal_batch_size(
            ModelType.ASR,
            DeviceType.CPU,
            total_items=100
        )
        
        assert batch_size == 8
    
    def test_get_optimal_batch_size_limited_by_total(self, batch_optimizer):
        """Test batch size limited by total items."""
        # Set a cached value larger than total items
        key = "asr_cpu"
        batch_optimizer._optimal_batch_sizes[key] = 50
        
        batch_size = batch_optimizer.get_optimal_batch_size(
            ModelType.ASR,
            DeviceType.CPU,
            total_items=10
        )
        
        assert batch_size == 10  # Limited by total_items
    
    @patch('src.models.batch_optimizer.psutil')
    def test_record_batch_performance(self, mock_psutil, batch_optimizer):
        """Test recording batch performance metrics."""
        mock_psutil.virtual_memory.return_value.total = 16 * 1024**3
        
        batch_optimizer.record_batch_performance(
            ModelType.ASR,
            DeviceType.CPU,
            batch_size=4,
            processing_time_ms=200.0,
            success_count=4
        )
        
        key = "asr_cpu"
        assert key in batch_optimizer._performance_history
        assert len(batch_optimizer._performance_history[key]) == 1
        
        metrics = batch_optimizer._performance_history[key][0]
        assert metrics.batch_size == 4
        assert metrics.processing_time_ms == 200.0
        assert metrics.success_rate == 1.0  # 4/4
        assert metrics.throughput_items_per_second == 20.0  # 4 items / 0.2 seconds
    
    def test_record_batch_performance_history_limit(self, batch_optimizer):
        """Test performance history size limit."""
        # Set small history size for testing
        batch_optimizer._config.performance_history_size = 3
        
        # Record more metrics than the limit
        for i in range(5):
            batch_optimizer.record_batch_performance(
                ModelType.ASR,
                DeviceType.CPU,
                batch_size=2,
                processing_time_ms=100.0,
                success_count=2
            )
        
        key = "asr_cpu"
        assert len(batch_optimizer._performance_history[key]) == 3  # Limited to config size
    
    def test_get_performance_statistics_no_data(self, batch_optimizer):
        """Test getting statistics when no performance data exists."""
        stats = batch_optimizer.get_performance_statistics(
            ModelType.ASR,
            DeviceType.CPU
        )
        
        assert "error" in stats
        assert stats["error"] == "No performance data available"
    
    def test_get_performance_statistics_with_data(self, batch_optimizer):
        """Test getting performance statistics with data."""
        # Record some performance data
        batch_optimizer.record_batch_performance(
            ModelType.ASR,
            DeviceType.CPU,
            batch_size=4,
            processing_time_ms=200.0,
            success_count=4
        )
        batch_optimizer.record_batch_performance(
            ModelType.ASR,
            DeviceType.CPU,
            batch_size=8,
            processing_time_ms=300.0,
            success_count=8
        )
        
        stats = batch_optimizer.get_performance_statistics(
            ModelType.ASR,
            DeviceType.CPU
        )
        
        assert "total_batches" in stats
        assert stats["total_batches"] == 2
        assert "batch_size_range" in stats
        assert stats["batch_size_range"]["min"] == 4
        assert stats["batch_size_range"]["max"] == 8
        assert "processing_time_ms" in stats
        assert "throughput_items_per_second" in stats
        assert "success_rate" in stats
    
    def test_reset_optimization_data_all(self, batch_optimizer):
        """Test resetting all optimization data."""
        # Add some data first
        batch_optimizer._performance_history["test"] = []
        batch_optimizer._optimal_batch_sizes["test"] = 4
        
        batch_optimizer.reset_optimization_data()
        
        assert len(batch_optimizer._performance_history) == 0
        assert len(batch_optimizer._optimal_batch_sizes) == 0
        assert len(batch_optimizer._last_optimization_time) == 0
    
    def test_reset_optimization_data_specific(self, batch_optimizer):
        """Test resetting specific optimization data."""
        # Add data for multiple keys
        batch_optimizer._performance_history["asr_cpu"] = []
        batch_optimizer._performance_history["mt_gpu"] = []
        batch_optimizer._optimal_batch_sizes["asr_cpu"] = 4
        batch_optimizer._optimal_batch_sizes["mt_gpu"] = 8
        
        batch_optimizer.reset_optimization_data(
            ModelType.ASR,
            DeviceType.CPU
        )
        
        assert "asr_cpu" not in batch_optimizer._performance_history
        assert "mt_gpu" in batch_optimizer._performance_history
        assert "asr_cpu" not in batch_optimizer._optimal_batch_sizes
        assert "mt_gpu" in batch_optimizer._optimal_batch_sizes
    
    def test_get_cache_key(self, batch_optimizer):
        """Test cache key generation."""
        key1 = batch_optimizer._get_cache_key(ModelType.ASR, DeviceType.CPU, None)
        assert key1 == "asr_cpu"
        
        key2 = batch_optimizer._get_cache_key(ModelType.MT, DeviceType.CUDA, "model_name")
        assert key2 == "mt_cuda_model_name"
        
        key3 = batch_optimizer._get_cache_key(None, None, None)
        assert key3 == "default"
    
    @patch('src.models.batch_optimizer.psutil')
    def test_calculate_initial_batch_size_cpu(self, mock_psutil, batch_optimizer):
        """Test calculating initial batch size for CPU."""
        mock_psutil.cpu_count.return_value = 8
        mock_psutil.virtual_memory.return_value.total = 16 * 1024**3
        
        batch_size = batch_optimizer._calculate_initial_batch_size(
            ModelType.ASR,
            DeviceType.CPU,
            total_items=100
        )
        
        assert isinstance(batch_size, int)
        assert 1 <= batch_size <= 16  # Within bounds
    
    def test_calculate_initial_batch_size_cuda(self, batch_optimizer):
        """Test calculating initial batch size for CUDA."""
        # Test CUDA batch size calculation without torch dependency
        # This should fall back to base size when torch is not available
        batch_size = batch_optimizer._calculate_initial_batch_size(
            ModelType.ASR,
            DeviceType.CUDA,
            total_items=100
        )
        
        assert isinstance(batch_size, int)
        assert 1 <= batch_size <= 16  # Within bounds
        
        batch_size = batch_optimizer._calculate_initial_batch_size(
            ModelType.ASR,
            DeviceType.CUDA,
            total_items=100
        )
        
        assert isinstance(batch_size, int)
        assert 1 <= batch_size <= 16  # Within bounds
    
    def test_update_optimal_batch_size_insufficient_data(self, batch_optimizer):
        """Test updating optimal batch size with insufficient data."""
        key = "asr_cpu"
        batch_optimizer._performance_history[key] = [
            BatchPerformanceMetrics(4, 200.0, 512.0, 0.0, 20.0, 1.0, time.time())
        ]  # Only 1 data point, need at least 3
        
        original_optimal = batch_optimizer._optimal_batch_sizes.get(key, 4)
        batch_optimizer._update_optimal_batch_size(key)
        
        # Should not change with insufficient data
        assert batch_optimizer._optimal_batch_sizes.get(key, 4) == original_optimal
    
    def test_update_optimal_batch_size_with_data(self, batch_optimizer):
        """Test updating optimal batch size with sufficient data."""
        key = "asr_cpu"
        current_time = time.time()
        
        # Add performance history with different batch sizes
        batch_optimizer._performance_history[key] = [
            BatchPerformanceMetrics(2, 100.0, 256.0, 0.0, 20.0, 0.95, current_time),
            BatchPerformanceMetrics(4, 150.0, 512.0, 0.0, 26.7, 1.0, current_time),
            BatchPerformanceMetrics(8, 250.0, 1024.0, 0.0, 32.0, 0.9, current_time),
        ]
        
        batch_optimizer._optimal_batch_sizes[key] = 4  # Current optimal
        batch_optimizer._update_optimal_batch_size(key)
        
        # Should update based on best throughput with acceptable success rate
        assert key in batch_optimizer._last_optimization_time
    
    @patch('src.models.batch_optimizer.psutil')
    @patch('src.models.batch_optimizer.TORCH_AVAILABLE', False)
    def test_detect_device_capabilities(self, mock_psutil, batch_optimizer):
        """Test device capability detection."""
        mock_psutil.cpu_count.return_value = 8
        mock_psutil.virtual_memory.return_value.total = 16 * 1024**3
        
        capabilities = batch_optimizer._detect_device_capabilities()
        
        assert capabilities["cpu_cores"] == 8
        assert capabilities["memory_gb"] == 16.0
        # GPU should not be available when torch is not installed
        assert capabilities["gpu_available"] is False
        assert capabilities["gpu_memory_gb"] == 0
    
    @patch('src.models.batch_optimizer.TORCH_AVAILABLE', False)
    def test_get_gpu_memory_total(self, batch_optimizer):
        """Test getting total GPU memory."""
        # Test GPU memory detection without torch dependency
        # Should return 0 when torch is not available
        
        gpu_memory = batch_optimizer._get_gpu_memory_total()
        
        # Should return 0 when torch is not available
        assert gpu_memory == 0.0
    
    @patch('src.models.batch_optimizer.TORCH_AVAILABLE', False)
    def test_get_gpu_memory_total_no_torch(self, batch_optimizer):
        """Test getting GPU memory when torch is not available."""
        gpu_memory = batch_optimizer._get_gpu_memory_total()
        assert gpu_memory == 0.0


@pytest.mark.integration
class TestBatchOptimizerIntegration:
    """Integration tests for BatchOptimizer."""
    
    def test_full_optimization_cycle(self):
        """Test complete optimization cycle."""
        config = BatchOptimizationConfig(
            min_batch_size=1,
            max_batch_size=8,
            enable_dynamic_adjustment=True,
            performance_history_size=10
        )
        
        optimizer = BatchOptimizer(config=config)
        
        # Get initial batch size
        initial_size = optimizer.get_optimal_batch_size(
            ModelType.ASR,
            DeviceType.CPU,
            total_items=50
        )
        
        assert 1 <= initial_size <= 8
        
        # Record some performance data
        for i in range(5):
            optimizer.record_batch_performance(
                ModelType.ASR,
                DeviceType.CPU,
                batch_size=initial_size,
                processing_time_ms=100.0 + i * 10,
                success_count=initial_size
            )
        
        # Get statistics
        stats = optimizer.get_performance_statistics(
            ModelType.ASR,
            DeviceType.CPU
        )
        
        assert stats["total_batches"] == 5
        assert "optimal_batch_size" in stats
        assert stats["success_rate"]["avg"] == 1.0
    
    def test_multiple_model_types(self):
        """Test optimization for multiple model types."""
        optimizer = BatchOptimizer()
        
        # Test different model/device combinations
        combinations = [
            (ModelType.ASR, DeviceType.CPU),
            (ModelType.ASR, DeviceType.CUDA),
            (ModelType.MT, DeviceType.CPU),
            (ModelType.MT, DeviceType.CUDA),
        ]
        
        for model_type, device_type in combinations:
            batch_size = optimizer.get_optimal_batch_size(
                model_type,
                device_type,
                total_items=100
            )
            
            assert isinstance(batch_size, int)
            assert batch_size > 0
            
            # Record performance
            optimizer.record_batch_performance(
                model_type,
                device_type,
                batch_size=batch_size,
                processing_time_ms=150.0,
                success_count=batch_size
            )
        
        # Verify separate tracking
        assert len(optimizer._performance_history) == 4
        assert len(optimizer._optimal_batch_sizes) == 4