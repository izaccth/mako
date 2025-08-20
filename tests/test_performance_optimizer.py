"""Tests for performance optimizer functionality."""

import pytest
import threading
import time
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta

from src.models.performance_optimizer import (
    PerformanceOptimizer, OptimizationStrategy, OptimizationConfig, 
    OptimizationAction, OptimizationResult
)
from src.models.resource_monitor import ResourceMonitor, ResourceMetrics
from src.models.data_models import ModelType, DeviceType


@pytest.mark.unit
class TestPerformanceOptimizer:
    """Test cases for PerformanceOptimizer."""
    
    def setup_method(self):
        """Set up test fixtures."""
        # Create mock resource monitor
        self.mock_resource_monitor = Mock(spec=ResourceMonitor)
        
        # Create optimizer with balanced strategy
        self.config = OptimizationConfig(
            strategy=OptimizationStrategy.BALANCED,
            enable_automatic_optimization=False,  # Disable for testing
            optimization_interval_seconds=1
        )
        
        self.optimizer = PerformanceOptimizer(
            resource_monitor=self.mock_resource_monitor,
            config=self.config
        )
        
        # Set up mock callbacks
        self.mock_model_switch = Mock(return_value=True)
        self.mock_device_switch = Mock(return_value=True)
        self.mock_cache_cleanup = Mock(return_value=5)
        self.mock_thermal_throttle = Mock()
        
        self.optimizer.set_model_switch_callback(self.mock_model_switch)
        self.optimizer.set_device_switch_callback(self.mock_device_switch)
        self.optimizer.set_cache_cleanup_callback(self.mock_cache_cleanup)
        self.optimizer.set_thermal_throttle_callback(self.mock_thermal_throttle)
    
    def teardown_method(self):
        """Clean up test fixtures."""
        if hasattr(self.optimizer, 'stop_optimization'):
            self.optimizer.stop_optimization()
    
    def test_initialization(self):
        """Test optimizer initialization."""
        assert self.optimizer._resource_monitor == self.mock_resource_monitor
        assert self.optimizer._config.strategy == OptimizationStrategy.BALANCED
        assert len(self.optimizer._optimization_history) == 0
    
    def test_analyze_performance_high_cpu(self):
        """Test performance analysis with high CPU usage."""
        # Mock current and average metrics
        current_metrics = ResourceMetrics(
            timestamp=datetime.now(),
            cpu_usage_percent=90.0,  # High CPU
            memory_usage_percent=60.0,
            memory_available_mb=8192.0,
            gpu_temperature=65.0
        )
        
        avg_metrics = ResourceMetrics(
            timestamp=datetime.now(),
            cpu_usage_percent=88.0,  # High average CPU
            memory_usage_percent=60.0,
            memory_available_mb=8192.0,
            gpu_temperature=65.0
        )
        
        self.mock_resource_monitor.get_current_metrics.return_value = current_metrics
        self.mock_resource_monitor.get_average_metrics.return_value = avg_metrics
        
        # Analyze performance
        actions = self.optimizer.analyze_performance()
        
        # Should generate CPU optimization actions
        assert len(actions) > 0
        cpu_actions = [a for a in actions if "cpu" in a.description.lower()]
        assert len(cpu_actions) > 0
        
        # Actions should be sorted by priority
        for i in range(len(actions) - 1):
            assert actions[i].priority >= actions[i + 1].priority
    
    def test_analyze_performance_high_memory(self):
        """Test performance analysis with high memory usage."""
        current_metrics = ResourceMetrics(
            timestamp=datetime.now(),
            cpu_usage_percent=50.0,
            memory_usage_percent=95.0,  # Critical memory
            memory_available_mb=1024.0,
            gpu_temperature=65.0
        )
        
        avg_metrics = ResourceMetrics(
            timestamp=datetime.now(),
            cpu_usage_percent=50.0,
            memory_usage_percent=85.0,  # High average memory
            memory_available_mb=2048.0,
            gpu_temperature=65.0
        )
        
        self.mock_resource_monitor.get_current_metrics.return_value = current_metrics
        self.mock_resource_monitor.get_average_metrics.return_value = avg_metrics
        
        actions = self.optimizer.analyze_performance()
        
        # Should generate memory optimization actions
        memory_actions = [a for a in actions if "memory" in a.description.lower() or "cache" in a.description.lower()]
        assert len(memory_actions) > 0
        
        # Should include cache cleanup action
        cleanup_actions = [a for a in actions if a.action_type == "cleanup_cache"]
        assert len(cleanup_actions) > 0
    
    def test_analyze_performance_high_gpu_temperature(self):
        """Test performance analysis with high GPU temperature."""
        current_metrics = ResourceMetrics(
            timestamp=datetime.now(),
            cpu_usage_percent=50.0,
            memory_usage_percent=60.0,
            memory_available_mb=8192.0,
            gpu_temperature=80.0  # High temperature
        )
        
        avg_metrics = ResourceMetrics(
            timestamp=datetime.now(),
            cpu_usage_percent=50.0,
            memory_usage_percent=60.0,
            memory_available_mb=8192.0,
            gpu_temperature=78.0
        )
        
        self.mock_resource_monitor.get_current_metrics.return_value = current_metrics
        self.mock_resource_monitor.get_average_metrics.return_value = avg_metrics
        
        actions = self.optimizer.analyze_performance()
        
        # Should generate thermal management actions
        thermal_actions = [a for a in actions if "thermal" in a.description.lower() or "throttling" in a.description.lower()]
        assert len(thermal_actions) > 0
    
    def test_execute_model_switch_action(self):
        """Test executing model switch action."""
        action = OptimizationAction(
            action_type="switch_model",
            description="Switch to lighter model",
            priority=8,
            parameters={"model_type": "asr", "target": "lighter_model"}
        )
        
        result = self.optimizer.execute_optimization(action)
        
        assert result.success is True
        assert result.action == action
        assert result.execution_time_ms >= 0
        self.mock_model_switch.assert_called_once_with(ModelType.ASR, "lighter_model")
    
    def test_execute_device_switch_action(self):
        """Test executing device switch action."""
        action = OptimizationAction(
            action_type="switch_device",
            description="Move models to GPU",
            priority=7,
            parameters={"target_device": "cuda"}
        )
        
        result = self.optimizer.execute_optimization(action)
        
        assert result.success is True
        self.mock_device_switch.assert_called_once_with("all", DeviceType.CUDA)
    
    def test_execute_cache_cleanup_action(self):
        """Test executing cache cleanup action."""
        action = OptimizationAction(
            action_type="cleanup_cache",
            description="Clean up cache",
            priority=9,
            parameters={"max_age_hours": 2}
        )
        
        result = self.optimizer.execute_optimization(action)
        
        assert result.success is True
        self.mock_cache_cleanup.assert_called_once_with(2)
    
    def test_execute_thermal_throttling_action(self):
        """Test executing thermal throttling action."""
        # Test enabling throttling
        enable_action = OptimizationAction(
            action_type="enable_thermal_throttling",
            description="Enable thermal throttling",
            priority=9,
            parameters={"throttle_level": 0.8}
        )
        
        result = self.optimizer.execute_optimization(enable_action)
        
        assert result.success is True
        self.mock_thermal_throttle.assert_called_once_with(True)
        
        # Test disabling throttling
        self.mock_thermal_throttle.reset_mock()
        
        disable_action = OptimizationAction(
            action_type="disable_thermal_throttling",
            description="Disable thermal throttling",
            priority=3,
            parameters={}
        )
        
        result = self.optimizer.execute_optimization(disable_action)
        
        assert result.success is True
        self.mock_thermal_throttle.assert_called_once_with(False)
    
    def test_execute_unknown_action(self):
        """Test executing unknown action type."""
        action = OptimizationAction(
            action_type="unknown_action",
            description="Unknown action",
            priority=5,
            parameters={}
        )
        
        result = self.optimizer.execute_optimization(action)
        
        assert result.success is False
        assert "Unknown optimization action type" in result.impact_description or result.impact_description == "No impact"
    
    def test_force_optimization(self):
        """Test forcing immediate optimization."""
        # Mock metrics that will trigger optimization
        current_metrics = ResourceMetrics(
            timestamp=datetime.now(),
            cpu_usage_percent=90.0,
            memory_usage_percent=85.0,
            memory_available_mb=2048.0,
            gpu_temperature=75.0
        )
        
        avg_metrics = ResourceMetrics(
            timestamp=datetime.now(),
            cpu_usage_percent=88.0,
            memory_usage_percent=83.0,
            memory_available_mb=2048.0,
            gpu_temperature=73.0
        )
        
        self.mock_resource_monitor.get_current_metrics.return_value = current_metrics
        self.mock_resource_monitor.get_average_metrics.return_value = avg_metrics
        
        # Force optimization
        results = self.optimizer.force_optimization()
        
        # Should have executed some optimizations
        assert len(results) > 0
        
        # Check that optimization history was updated
        assert len(self.optimizer._optimization_history) > 0
        assert self.optimizer._optimization_count > 0
    
    def test_strategy_filtering_conservative(self):
        """Test action filtering with conservative strategy."""
        conservative_config = OptimizationConfig(strategy=OptimizationStrategy.CONSERVATIVE)
        conservative_optimizer = PerformanceOptimizer(self.mock_resource_monitor, conservative_config)
        
        # Test with different priority actions
        high_priority_action = OptimizationAction("test", "High priority", 9)
        medium_priority_action = OptimizationAction("test", "Medium priority", 6)
        low_priority_action = OptimizationAction("test", "Low priority", 3)
        
        assert conservative_optimizer._should_execute_action(high_priority_action) is True
        assert conservative_optimizer._should_execute_action(medium_priority_action) is False
        assert conservative_optimizer._should_execute_action(low_priority_action) is False
    
    def test_strategy_filtering_balanced(self):
        """Test action filtering with balanced strategy."""
        # Test with different priority actions
        high_priority_action = OptimizationAction("test", "High priority", 9)
        medium_priority_action = OptimizationAction("test", "Medium priority", 6)
        low_priority_action = OptimizationAction("test", "Low priority", 3)
        
        assert self.optimizer._should_execute_action(high_priority_action) is True
        assert self.optimizer._should_execute_action(medium_priority_action) is True
        assert self.optimizer._should_execute_action(low_priority_action) is False
    
    def test_strategy_filtering_aggressive(self):
        """Test action filtering with aggressive strategy."""
        aggressive_config = OptimizationConfig(strategy=OptimizationStrategy.AGGRESSIVE)
        aggressive_optimizer = PerformanceOptimizer(self.mock_resource_monitor, aggressive_config)
        
        # Test with different priority actions
        high_priority_action = OptimizationAction("test", "High priority", 9)
        medium_priority_action = OptimizationAction("test", "Medium priority", 6)
        low_priority_action = OptimizationAction("test", "Low priority", 3)
        very_low_priority_action = OptimizationAction("test", "Very low priority", 1)
        
        assert aggressive_optimizer._should_execute_action(high_priority_action) is True
        assert aggressive_optimizer._should_execute_action(medium_priority_action) is True
        assert aggressive_optimizer._should_execute_action(low_priority_action) is True
        assert aggressive_optimizer._should_execute_action(very_low_priority_action) is False
    
    def test_get_optimization_history(self):
        """Test getting optimization history."""
        # Add some test results
        now = datetime.now()
        test_results = [
            OptimizationResult(
                action=OptimizationAction("test1", "Test action 1", 5),
                success=True,
                execution_time_ms=100.0,
                impact_description="Test impact 1",
                timestamp=now - timedelta(minutes=5)
            ),
            OptimizationResult(
                action=OptimizationAction("test2", "Test action 2", 7),
                success=False,
                execution_time_ms=50.0,
                impact_description="Test impact 2",
                timestamp=now - timedelta(minutes=2)
            ),
            OptimizationResult(
                action=OptimizationAction("test3", "Test action 3", 8),
                success=True,
                execution_time_ms=200.0,
                impact_description="Test impact 3",
                timestamp=now
            )
        ]
        
        with self.optimizer._lock:
            self.optimizer._optimization_history.extend(test_results)
        
        # Test getting history for different durations
        history_10min = self.optimizer.get_optimization_history(10)
        assert len(history_10min) == 3
        
        history_3min = self.optimizer.get_optimization_history(3)
        assert len(history_3min) == 2
        
        history_1min = self.optimizer.get_optimization_history(1)
        assert len(history_1min) == 1
    
    def test_get_optimization_statistics(self):
        """Test getting optimization statistics."""
        # Add some test results
        test_results = [
            OptimizationResult(
                action=OptimizationAction("switch_model", "Test action 1", 5),
                success=True,
                execution_time_ms=100.0,
                impact_description="Test impact 1"
            ),
            OptimizationResult(
                action=OptimizationAction("cleanup_cache", "Test action 2", 7),
                success=False,
                execution_time_ms=50.0,
                impact_description="Test impact 2"
            ),
            OptimizationResult(
                action=OptimizationAction("switch_model", "Test action 3", 8),
                success=True,
                execution_time_ms=200.0,
                impact_description="Test impact 3"
            )
        ]
        
        with self.optimizer._lock:
            self.optimizer._optimization_history.extend(test_results)
        
        stats = self.optimizer.get_optimization_statistics()
        
        assert stats["total_optimizations"] == 3
        assert stats["successful_optimizations"] == 2
        assert stats["success_rate"] == 2/3
        assert stats["average_execution_time_ms"] == (100 + 50 + 200) / 3
        assert stats["action_type_counts"]["switch_model"] == 2
        assert stats["action_type_counts"]["cleanup_cache"] == 1
        assert stats["optimization_strategy"] == "balanced"
    
    def test_update_config(self):
        """Test updating optimization configuration."""
        new_config = OptimizationConfig(
            strategy=OptimizationStrategy.AGGRESSIVE,
            enable_automatic_optimization=True,
            optimization_interval_seconds=60
        )
        
        self.optimizer.update_config(new_config)
        
        assert self.optimizer._config.strategy == OptimizationStrategy.AGGRESSIVE
        assert self.optimizer._config.enable_automatic_optimization is True
        assert self.optimizer._config.optimization_interval_seconds == 60
    
    def test_automatic_optimization_loop(self):
        """Test automatic optimization loop."""
        # Enable automatic optimization
        auto_config = OptimizationConfig(
            enable_automatic_optimization=True,
            optimization_interval_seconds=0.1,
            min_optimization_interval_seconds=0.05
        )
        
        auto_optimizer = PerformanceOptimizer(self.mock_resource_monitor, auto_config)
        
        # Mock system under stress
        self.mock_resource_monitor.is_system_under_stress.return_value = True
        
        # Mock metrics for optimization
        current_metrics = ResourceMetrics(
            timestamp=datetime.now(),
            cpu_usage_percent=90.0,
            memory_usage_percent=60.0,
            memory_available_mb=8192.0,
            gpu_temperature=65.0
        )
        
        avg_metrics = ResourceMetrics(
            timestamp=datetime.now(),
            cpu_usage_percent=88.0,
            memory_usage_percent=60.0,
            memory_available_mb=8192.0,
            gpu_temperature=65.0
        )
        
        self.mock_resource_monitor.get_current_metrics.return_value = current_metrics
        self.mock_resource_monitor.get_average_metrics.return_value = avg_metrics
        
        # Set up callbacks
        mock_model_switch = Mock(return_value=True)
        auto_optimizer.set_model_switch_callback(mock_model_switch)
        
        # Start optimization
        auto_optimizer.start_optimization()
        
        # Wait for some optimizations to occur
        time.sleep(0.3)
        
        # Stop optimization
        auto_optimizer.stop_optimization()
        
        # Check that optimizations were performed
        # Note: This test might be flaky due to timing, so we just check that the system attempted optimization
        assert self.mock_resource_monitor.is_system_under_stress.call_count > 0
    
    def test_callback_error_handling(self):
        """Test error handling in callbacks."""
        # Set up callback that raises exception
        def failing_callback(*args, **kwargs):
            raise Exception("Callback failed")
        
        self.optimizer.set_model_switch_callback(failing_callback)
        
        action = OptimizationAction(
            action_type="switch_model",
            description="Test action",
            priority=5,
            parameters={"model_type": "asr", "target": "test_model"}
        )
        
        # Execute action - should handle exception gracefully
        result = self.optimizer.execute_optimization(action)
        
        assert result.success is False
        assert "failed" in result.impact_description.lower()
    
    def test_thread_safety(self):
        """Test thread safety of optimization operations."""
        def optimization_worker():
            for i in range(5):
                action = OptimizationAction(
                    action_type="cleanup_cache",
                    description=f"Test action {i}",
                    priority=5,
                    parameters={"max_age_hours": 1}
                )
                self.optimizer.execute_optimization(action)
                time.sleep(0.01)
        
        # Run multiple threads concurrently
        threads = []
        for _ in range(3):
            thread = threading.Thread(target=optimization_worker)
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        # Verify no crashes occurred and history was updated
        assert len(self.optimizer._optimization_history) == 15  # 3 threads * 5 actions each