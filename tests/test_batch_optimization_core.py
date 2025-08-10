"""Core tests for batch processing optimization logic."""

import pytest
import time
from unittest.mock import Mock, patch
from typing import List


class TestBatchOptimizationCore:
    """Test core batch optimization logic without external dependencies."""
    
    @pytest.fixture
    def sample_texts(self) -> List[str]:
        """Create sample texts for testing."""
        return [
            "สวัสดีครับ",
            "ขอบคุณมากครับ", 
            "ยินดีที่ได้รู้จัก",
            "วันนี้อากาศดีมาก",
            "ผมชื่อจอห์น",
            "คุณสบายดีไหม",
            "ขอโทษครับ",
            "ไม่เป็นไรครับ",
            "แล้วพบกันใหม่",
            "ราตรีสวัสดิ์"
        ]
    
    def test_batch_size_calculation_logic(self):
        """Test batch size calculation logic."""
        def calculate_optimal_batch_size(total_items: int, 
                                        memory_usage_percent: float,
                                        device_type: str = "cpu") -> int:
            """Calculate optimal batch size based on resources."""
            # Base batch sizes
            base_sizes = {
                "cpu": 4,
                "cuda": 8
            }
            
            base_size = base_sizes.get(device_type, 4)
            
            # Adjust based on memory usage
            if memory_usage_percent > 80:
                base_size = max(1, base_size // 2)
            elif memory_usage_percent < 50:
                base_size = min(16, base_size * 2)
            
            # Don't exceed total items
            return min(base_size, total_items)
        
        # Test with different memory conditions
        assert calculate_optimal_batch_size(10, 30, "cpu") == 8  # Low memory usage -> larger batch
        assert calculate_optimal_batch_size(10, 85, "cpu") == 2  # High memory usage -> smaller batch
        assert calculate_optimal_batch_size(10, 60, "cuda") == 8  # Normal usage, CUDA
        assert calculate_optimal_batch_size(2, 30, "cpu") == 2   # Limited by total items
    
    def test_batch_processing_simulation(self, sample_texts):
        """Test batch processing performance simulation."""
        def simulate_individual_processing(texts: List[str]) -> float:
            """Simulate individual text processing."""
            total_time = 0.0
            for text in texts:
                # Simulate processing time: 10ms base + 5ms per character
                processing_time = 0.01 + len(text) * 0.005
                total_time += processing_time
            return total_time
        
        def simulate_batch_processing(texts: List[str], batch_size: int = 4) -> float:
            """Simulate batch processing with optimization."""
            total_time = 0.0
            
            for i in range(0, len(texts), batch_size):
                batch = texts[i:i + batch_size]
                
                # Batch processing has setup overhead but better efficiency
                batch_overhead = 0.02  # 20ms setup per batch
                
                # Processing time is based on longest text in batch (parallel processing)
                max_text_length = max(len(text) for text in batch)
                batch_processing_time = 0.008 + max_text_length * 0.003  # More efficient per character
                
                total_time += batch_overhead + batch_processing_time
            
            return total_time
        
        # Test with different batch sizes
        individual_time = simulate_individual_processing(sample_texts)
        batch_time_2 = simulate_batch_processing(sample_texts, batch_size=2)
        batch_time_4 = simulate_batch_processing(sample_texts, batch_size=4)
        batch_time_8 = simulate_batch_processing(sample_texts, batch_size=8)
        
        print(f"Individual processing: {individual_time:.3f}s")
        print(f"Batch size 2: {batch_time_2:.3f}s (speedup: {individual_time/batch_time_2:.2f}x)")
        print(f"Batch size 4: {batch_time_4:.3f}s (speedup: {individual_time/batch_time_4:.2f}x)")
        print(f"Batch size 8: {batch_time_8:.3f}s (speedup: {individual_time/batch_time_8:.2f}x)")
        
        # Batch processing should be faster
        assert batch_time_4 < individual_time
        assert batch_time_8 < individual_time
        
        # Optimal batch size should be somewhere in the middle for this dataset
        assert batch_time_4 < batch_time_2  # Larger batches should be more efficient
    
    def test_adaptive_batch_sizing(self):
        """Test adaptive batch sizing based on performance feedback."""
        class SimpleBatchOptimizer:
            def __init__(self):
                self.performance_history = []
                self.current_batch_size = 4
            
            def record_performance(self, batch_size: int, processing_time: float, success_count: int):
                """Record performance metrics."""
                throughput = success_count / processing_time if processing_time > 0 else 0
                self.performance_history.append({
                    'batch_size': batch_size,
                    'processing_time': processing_time,
                    'throughput': throughput,
                    'success_rate': success_count / batch_size if batch_size > 0 else 0
                })
            
            def get_optimal_batch_size(self) -> int:
                """Get optimal batch size based on history."""
                if len(self.performance_history) < 3:
                    return self.current_batch_size
                
                # Find batch size with best throughput and good success rate
                best_throughput = 0
                best_batch_size = self.current_batch_size
                
                for record in self.performance_history[-10:]:  # Last 10 records
                    if record['success_rate'] >= 0.9:  # At least 90% success
                        if record['throughput'] > best_throughput:
                            best_throughput = record['throughput']
                            best_batch_size = record['batch_size']
                
                # Smooth adaptation
                adaptation_rate = 0.3
                new_size = int(self.current_batch_size * (1 - adaptation_rate) + 
                              best_batch_size * adaptation_rate)
                
                self.current_batch_size = max(1, min(16, new_size))
                return self.current_batch_size
        
        optimizer = SimpleBatchOptimizer()
        
        # Simulate performance data showing batch_size=8 is optimal
        performance_data = [
            (2, 1.0, 2),   # batch_size=2, time=1.0s, success=2 (throughput=2.0)
            (4, 1.5, 4),   # batch_size=4, time=1.5s, success=4 (throughput=2.67)
            (8, 2.0, 8),   # batch_size=8, time=2.0s, success=8 (throughput=4.0) <- best
            (16, 5.0, 16), # batch_size=16, time=5.0s, success=16 (throughput=3.2)
        ]
        
        for batch_size, time_s, success in performance_data:
            optimizer.record_performance(batch_size, time_s, success)
        
        # Optimizer should learn that batch_size=8 is optimal
        optimal_size = optimizer.get_optimal_batch_size()
        
        # Should move towards the optimal size (8)
        # The adaptation is gradual, so it might not reach 8 immediately
        assert 4 <= optimal_size <= 10  # Should be moving towards 8
        
        # Test with more data points
        optimizer.record_performance(8, 1.8, 8)  # Confirm batch_size=8 is good
        optimal_size = optimizer.get_optimal_batch_size()
        
        # Should continue moving towards 8 (gradual adaptation)
        assert 5 <= optimal_size <= 9  # Allow for gradual convergence
    
    def test_memory_aware_batch_adjustment(self):
        """Test batch size adjustment based on memory constraints."""
        def adjust_batch_size_for_memory(base_batch_size: int, 
                                        memory_usage_percent: float,
                                        gpu_memory_usage_percent: float = 0) -> int:
            """Adjust batch size based on memory usage."""
            adjusted_size = base_batch_size
            
            # Adjust for system memory
            if memory_usage_percent > 85:
                adjusted_size = max(1, adjusted_size // 4)  # Aggressive reduction
            elif memory_usage_percent > 75:
                adjusted_size = max(1, adjusted_size // 2)  # Moderate reduction
            elif memory_usage_percent < 40:
                adjusted_size = min(32, adjusted_size * 2)  # Increase if plenty of memory
            
            # Adjust for GPU memory if applicable
            if gpu_memory_usage_percent > 80:
                adjusted_size = max(1, adjusted_size // 2)
            
            return adjusted_size
        
        # Test different memory scenarios
        base_size = 8
        
        # Low memory usage - should increase batch size
        low_mem_size = adjust_batch_size_for_memory(base_size, 30, 0)
        assert low_mem_size > base_size
        
        # High memory usage - should decrease batch size
        high_mem_size = adjust_batch_size_for_memory(base_size, 90, 0)
        assert high_mem_size < base_size
        
        # High GPU memory usage - should decrease batch size
        high_gpu_size = adjust_batch_size_for_memory(base_size, 50, 85)
        assert high_gpu_size < base_size
        
        # Critical memory - should use minimum batch size
        critical_size = adjust_batch_size_for_memory(base_size, 95, 0)
        assert critical_size <= 2  # Should be very small (8//4 = 2)
    
    def test_batch_processing_error_handling(self):
        """Test error handling in batch processing."""
        def process_batch_with_fallback(texts: List[str], batch_size: int) -> List[str]:
            """Process batch with fallback to individual processing on error."""
            results = []
            
            try:
                # Simulate batch processing that might fail
                if batch_size > 10:  # Simulate failure for large batches
                    raise RuntimeError("Batch too large")
                
                # Simulate successful batch processing
                for i in range(0, len(texts), batch_size):
                    batch = texts[i:i + batch_size]
                    # Process batch
                    batch_results = [f"processed_{text}" for text in batch]
                    results.extend(batch_results)
                
            except Exception as e:
                print(f"Batch processing failed: {e}, falling back to individual processing")
                # Fallback to individual processing
                results = [f"individual_{text}" for text in texts]
            
            return results
        
        sample_texts = ["text1", "text2", "text3", "text4"]
        
        # Test successful batch processing
        results = process_batch_with_fallback(sample_texts, batch_size=2)
        assert len(results) == len(sample_texts)
        assert all("processed_" in result for result in results)
        
        # Test fallback on error
        results = process_batch_with_fallback(sample_texts, batch_size=15)  # Will trigger error
        assert len(results) == len(sample_texts)
        assert all("individual_" in result for result in results)
    
    def test_throughput_calculation(self):
        """Test throughput calculation for performance monitoring."""
        def calculate_throughput(items_processed: int, processing_time_ms: float) -> float:
            """Calculate throughput in items per second."""
            if processing_time_ms <= 0:
                return 0.0
            return (items_processed / processing_time_ms) * 1000  # Convert to per second
        
        # Test throughput calculations
        assert calculate_throughput(10, 1000) == 10.0  # 10 items in 1 second = 10 items/sec
        assert calculate_throughput(8, 500) == 16.0    # 8 items in 0.5 seconds = 16 items/sec
        assert calculate_throughput(0, 1000) == 0.0    # No items processed
        assert calculate_throughput(10, 0) == 0.0      # No time elapsed
    
    def test_batch_efficiency_metrics(self):
        """Test batch efficiency metrics calculation."""
        def calculate_batch_efficiency(individual_time: float, batch_time: float) -> dict:
            """Calculate batch processing efficiency metrics."""
            if individual_time <= 0 or batch_time <= 0:
                return {"speedup": 1.0, "efficiency": 0.0}
            
            speedup = individual_time / batch_time
            efficiency = (speedup - 1.0) * 100  # Percentage improvement
            
            return {
                "speedup": speedup,
                "efficiency": efficiency,
                "time_saved": individual_time - batch_time
            }
        
        # Test efficiency calculations
        metrics = calculate_batch_efficiency(10.0, 5.0)
        assert metrics["speedup"] == 2.0
        assert metrics["efficiency"] == 100.0  # 100% improvement
        assert metrics["time_saved"] == 5.0
        
        metrics = calculate_batch_efficiency(10.0, 8.0)
        assert metrics["speedup"] == 1.25
        assert metrics["efficiency"] == 25.0  # 25% improvement
        
        # Test edge cases
        metrics = calculate_batch_efficiency(0, 5.0)
        assert metrics["speedup"] == 1.0
        assert metrics["efficiency"] == 0.0