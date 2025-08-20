"""Tests for resource allocator functionality."""

import pytest
from unittest.mock import Mock, patch, MagicMock

from src.models.allocator import ResourceAllocator, AllocationRequest
from src.models.data_models import ModelType, DeviceType


@pytest.mark.unit
class TestResourceAllocator:
    """Test cases for ResourceAllocator."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.allocator = ResourceAllocator(
            max_gpu_memory_mb=6144,
            max_cpu_memory_mb=8192,
            max_gpu_temperature=75.0
        )
    
    @patch('src.models.allocator.psutil')
    def test_get_resource_info_cpu_only(self, mock_psutil):
        """Test getting resource info without GPU."""
        # Mock psutil responses
        mock_memory = Mock()
        mock_memory.total = 32 * 1024 * 1024 * 1024  # 32GB
        mock_memory.available = 16 * 1024 * 1024 * 1024  # 16GB
        mock_memory.used = 16 * 1024 * 1024 * 1024  # 16GB
        
        mock_psutil.virtual_memory.return_value = mock_memory
        mock_psutil.cpu_percent.return_value = 25.0
        
        # Test without GPU
        with patch.object(self.allocator, '_gpu_available', False):
            resource_info = self.allocator.get_resource_info()
        
        assert resource_info.total_memory_mb == 32 * 1024
        assert resource_info.available_memory_mb == 16 * 1024
        assert resource_info.used_memory_mb == 16 * 1024
        assert resource_info.cpu_usage_percent == 25.0
        assert resource_info.gpu_available is False
    
    @patch('src.models.allocator.GPUtil')
    @patch('src.models.allocator.psutil')
    def test_get_resource_info_with_gpu(self, mock_psutil, mock_gputil):
        """Test getting resource info with GPU."""
        # Mock psutil responses
        mock_memory = Mock()
        mock_memory.total = 32 * 1024 * 1024 * 1024
        mock_memory.available = 16 * 1024 * 1024 * 1024
        mock_memory.used = 16 * 1024 * 1024 * 1024
        
        mock_psutil.virtual_memory.return_value = mock_memory
        mock_psutil.cpu_percent.return_value = 25.0
        
        # Mock GPU info
        mock_gpu = Mock()
        mock_gpu.memoryTotal = 8192
        mock_gpu.memoryUsed = 2048
        mock_gpu.memoryFree = 6144
        mock_gpu.temperature = 65.0
        
        mock_gputil.getGPUs.return_value = [mock_gpu]
        
        # Test with GPU
        with patch.object(self.allocator, '_gpu_available', True):
            resource_info = self.allocator.get_resource_info()
        
        assert resource_info.gpu_available is True
        assert resource_info.gpu_memory_total_mb == 8192
        assert resource_info.gpu_memory_used_mb == 2048
        assert resource_info.gpu_memory_available_mb == 6144
        assert resource_info.gpu_temperature == 65.0
    
    def test_allocate_resources_cpu(self):
        """Test allocating resources for CPU."""
        request = AllocationRequest(
            model_name="test_model",
            model_type=ModelType.ASR,
            estimated_memory_mb=1024.0,
            device_preference=DeviceType.CPU,
            priority=1
        )
        
        with patch.object(self.allocator, 'get_resource_info') as mock_get_info:
            mock_info = Mock()
            mock_info.available_memory_mb = 16 * 1024  # 16GB available
            mock_info.cpu_usage_percent = 50.0
            mock_get_info.return_value = mock_info
            
            allocation = self.allocator.allocate_resources(request)
        
        assert allocation is not None
        assert allocation.device == DeviceType.CPU
        assert allocation.allocated_memory_mb == 1024.0
        assert "test_model" in allocation.allocation_id
    
    def test_allocate_resources_cuda_available(self):
        """Test allocating resources for CUDA when available."""
        request = AllocationRequest(
            model_name="test_model",
            model_type=ModelType.ASR,
            estimated_memory_mb=2048.0,
            device_preference=DeviceType.CUDA,
            priority=1
        )
        
        with patch.object(self.allocator, '_gpu_available', True), \
             patch.object(self.allocator, 'get_resource_info') as mock_get_info, \
             patch.object(self.allocator, 'is_gpu_overheating', return_value=False):
            
            mock_info = Mock()
            mock_info.gpu_memory_available_mb = 6144
            mock_get_info.return_value = mock_info
            
            allocation = self.allocator.allocate_resources(request)
        
        assert allocation is not None
        assert allocation.device == DeviceType.CUDA
        assert allocation.allocated_memory_mb == 2048.0
    
    def test_allocate_resources_cuda_fallback_to_cpu(self):
        """Test fallback to CPU when CUDA is not available."""
        request = AllocationRequest(
            model_name="test_model",
            model_type=ModelType.ASR,
            estimated_memory_mb=1024.0,
            device_preference=DeviceType.CUDA,
            priority=1
        )
        
        with patch.object(self.allocator, '_gpu_available', False), \
             patch.object(self.allocator, 'get_resource_info') as mock_get_info:
            
            mock_info = Mock()
            mock_info.available_memory_mb = 16 * 1024
            mock_info.cpu_usage_percent = 50.0
            mock_get_info.return_value = mock_info
            
            allocation = self.allocator.allocate_resources(request)
        
        assert allocation is not None
        assert allocation.device == DeviceType.CPU  # Fallback to CPU
    
    def test_allocate_resources_insufficient_memory(self):
        """Test allocation failure due to insufficient memory."""
        request = AllocationRequest(
            model_name="large_model",
            model_type=ModelType.MT,
            estimated_memory_mb=10240.0,  # 10GB - more than available
            device_preference=DeviceType.CPU,
            priority=1
        )
        
        with patch.object(self.allocator, 'get_resource_info') as mock_get_info:
            mock_info = Mock()
            mock_info.available_memory_mb = 8192  # 8GB available
            mock_info.cpu_usage_percent = 50.0
            mock_get_info.return_value = mock_info
            
            allocation = self.allocator.allocate_resources(request)
        
        assert allocation is None
    
    def test_deallocate_resources(self):
        """Test deallocating resources."""
        # First allocate resources
        request = AllocationRequest(
            model_name="test_model",
            model_type=ModelType.ASR,
            estimated_memory_mb=1024.0,
            device_preference=DeviceType.CPU
        )
        
        with patch.object(self.allocator, 'get_resource_info') as mock_get_info:
            mock_info = Mock()
            mock_info.available_memory_mb = 16 * 1024
            mock_info.cpu_usage_percent = 50.0
            mock_get_info.return_value = mock_info
            
            allocation = self.allocator.allocate_resources(request)
        
        assert allocation is not None
        allocation_id = allocation.allocation_id
        
        # Check allocation exists
        allocations = self.allocator.get_allocations()
        assert len(allocations) == 1
        
        # Deallocate
        success = self.allocator.deallocate_resources(allocation_id)
        assert success is True
        
        # Check allocation is removed
        allocations = self.allocator.get_allocations()
        assert len(allocations) == 0
    
    def test_deallocate_nonexistent_allocation(self):
        """Test deallocating non-existent allocation."""
        success = self.allocator.deallocate_resources("nonexistent_id")
        assert success is False
    
    def test_get_available_memory_cpu(self):
        """Test getting available CPU memory."""
        with patch.object(self.allocator, 'get_resource_info') as mock_get_info:
            mock_info = Mock()
            mock_info.available_memory_mb = 16 * 1024  # 16GB
            mock_get_info.return_value = mock_info
            
            available = self.allocator.get_available_memory(DeviceType.CPU)
        
        # Should be min of configured limit and 80% of available system memory
        expected = min(8192, 16 * 1024 * 0.8)  # 8192MB limit
        assert available == expected
    
    def test_get_available_memory_cuda(self):
        """Test getting available CUDA memory."""
        with patch.object(self.allocator, '_gpu_available', True), \
             patch.object(self.allocator, 'get_resource_info') as mock_get_info:
            
            mock_info = Mock()
            mock_info.gpu_memory_available_mb = 8192
            mock_get_info.return_value = mock_info
            
            available = self.allocator.get_available_memory(DeviceType.CUDA)
        
        # Should be min of configured limit and available GPU memory
        expected = min(6144, 8192)  # 6144MB limit
        assert available == expected
    
    def test_get_available_memory_cuda_not_available(self):
        """Test getting CUDA memory when GPU not available."""
        with patch.object(self.allocator, '_gpu_available', False):
            available = self.allocator.get_available_memory(DeviceType.CUDA)
        
        assert available == 0.0
    
    @patch('src.models.allocator.GPUtil')
    def test_is_gpu_overheating(self, mock_gputil):
        """Test GPU overheating detection."""
        mock_gpu = Mock()
        mock_gpu.temperature = 80.0  # Above 75°C limit
        mock_gputil.getGPUs.return_value = [mock_gpu]
        
        with patch.object(self.allocator, '_gpu_available', True):
            is_overheating = self.allocator.is_gpu_overheating()
        
        assert is_overheating is True
    
    @patch('src.models.allocator.GPUtil')
    def test_is_gpu_not_overheating(self, mock_gputil):
        """Test GPU not overheating."""
        mock_gpu = Mock()
        mock_gpu.temperature = 65.0  # Below 75°C limit
        mock_gputil.getGPUs.return_value = [mock_gpu]
        
        with patch.object(self.allocator, '_gpu_available', True):
            is_overheating = self.allocator.is_gpu_overheating()
        
        assert is_overheating is False
    
    def test_should_throttle_high_cpu(self):
        """Test throttling due to high CPU usage."""
        with patch.object(self.allocator, 'get_resource_info') as mock_get_info:
            mock_info = Mock()
            mock_info.cpu_usage_percent = 95.0  # High CPU usage
            mock_info.available_memory_mb = 8192
            mock_get_info.return_value = mock_info
            
            with patch.object(self.allocator, 'is_gpu_overheating', return_value=False):
                should_throttle = self.allocator.should_throttle()
        
        assert should_throttle is True
    
    def test_should_throttle_low_memory(self):
        """Test throttling due to low memory."""
        with patch.object(self.allocator, 'get_resource_info') as mock_get_info:
            mock_info = Mock()
            mock_info.cpu_usage_percent = 50.0
            mock_info.available_memory_mb = 512  # Low memory (< 1GB)
            mock_get_info.return_value = mock_info
            
            with patch.object(self.allocator, 'is_gpu_overheating', return_value=False):
                should_throttle = self.allocator.should_throttle()
        
        assert should_throttle is True
    
    def test_should_throttle_gpu_overheating(self):
        """Test throttling due to GPU overheating."""
        with patch.object(self.allocator, 'get_resource_info') as mock_get_info:
            mock_info = Mock()
            mock_info.cpu_usage_percent = 50.0
            mock_info.available_memory_mb = 8192
            mock_get_info.return_value = mock_info
            
            with patch.object(self.allocator, 'is_gpu_overheating', return_value=True):
                should_throttle = self.allocator.should_throttle()
        
        assert should_throttle is True
    
    def test_should_not_throttle_normal_conditions(self):
        """Test no throttling under normal conditions."""
        with patch.object(self.allocator, 'get_resource_info') as mock_get_info:
            mock_info = Mock()
            mock_info.cpu_usage_percent = 50.0
            mock_info.available_memory_mb = 8192
            mock_get_info.return_value = mock_info
            
            with patch.object(self.allocator, 'is_gpu_overheating', return_value=False):
                should_throttle = self.allocator.should_throttle()
        
        assert should_throttle is False
    
    def test_update_limits(self):
        """Test updating resource limits."""
        # Update GPU memory limit
        self.allocator.update_limits(max_gpu_memory_mb=4096)
        assert self.allocator._max_gpu_memory_mb == 4096
        
        # Update CPU memory limit
        self.allocator.update_limits(max_cpu_memory_mb=16384)
        assert self.allocator._max_cpu_memory_mb == 16384
        
        # Update GPU temperature limit
        self.allocator.update_limits(max_gpu_temperature=80.0)
        assert self.allocator._max_gpu_temperature == 80.0
    
    def test_auto_device_selection_prefers_gpu(self):
        """Test auto device selection prefers GPU when available."""
        request = AllocationRequest(
            model_name="test_model",
            model_type=ModelType.ASR,
            estimated_memory_mb=1024.0,
            device_preference=DeviceType.AUTO
        )
        
        with patch.object(self.allocator, '_gpu_available', True), \
             patch.object(self.allocator, 'is_gpu_overheating', return_value=False), \
             patch.object(self.allocator, 'get_available_memory') as mock_get_memory:
            
            # Mock sufficient memory on both devices
            mock_get_memory.side_effect = lambda device: 4096.0 if device == DeviceType.CUDA else 8192.0
            
            allocation = self.allocator.allocate_resources(request)
        
        assert allocation is not None
        assert allocation.device == DeviceType.CUDA  # Should prefer GPU
    
    def test_auto_device_selection_falls_back_to_cpu(self):
        """Test auto device selection falls back to CPU when GPU unavailable."""
        request = AllocationRequest(
            model_name="test_model",
            model_type=ModelType.ASR,
            estimated_memory_mb=1024.0,
            device_preference=DeviceType.AUTO
        )
        
        with patch.object(self.allocator, '_gpu_available', True), \
             patch.object(self.allocator, 'is_gpu_overheating', return_value=False), \
             patch.object(self.allocator, 'get_available_memory') as mock_get_memory:
            
            # Mock insufficient GPU memory but sufficient CPU memory
            def mock_memory(device):
                if device == DeviceType.CUDA:
                    return 512.0  # Insufficient
                else:
                    return 8192.0  # Sufficient
            
            mock_get_memory.side_effect = mock_memory
            
            allocation = self.allocator.allocate_resources(request)
        
        assert allocation is not None
        assert allocation.device == DeviceType.CPU  # Should fall back to CPU