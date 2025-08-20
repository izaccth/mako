"""Tests for resource monitor functionality."""

import pytest
import threading
import time
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta

from src.models.resource_monitor import (
    ResourceMonitor, ResourceLevel, ResourceThresholds, ResourceMetrics
)


@pytest.mark.unit
class TestResourceMonitor:
    """Test cases for ResourceMonitor."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.thresholds = ResourceThresholds(
            cpu_high_percent=80.0,
            cpu_critical_percent=90.0,
            memory_high_percent=80.0,
            memory_critical_percent=90.0,
            gpu_temperature_high=70.0,
            gpu_temperature_critical=80.0
        )
        
        self.monitor = ResourceMonitor(
            thresholds=self.thresholds,
            monitoring_interval=0.1  # Fast interval for testing
        )
    
    def teardown_method(self):
        """Clean up test fixtures."""
        if hasattr(self.monitor, 'stop_monitoring'):
            self.monitor.stop_monitoring()
    
    @patch('src.models.resource_monitor.psutil')
    def test_get_current_metrics_cpu_only(self, mock_psutil):
        """Test getting current metrics without GPU."""
        # Mock psutil responses
        mock_memory = Mock()
        mock_memory.percent = 65.0
        mock_memory.available = 8 * 1024 * 1024 * 1024  # 8GB
        
        mock_psutil.virtual_memory.return_value = mock_memory
        mock_psutil.cpu_percent.return_value = 45.0
        
        # Mock disk usage
        mock_disk = Mock()
        mock_disk.used = 500 * 1024 * 1024 * 1024  # 500GB
        mock_disk.total = 1000 * 1024 * 1024 * 1024  # 1TB
        mock_psutil.disk_usage.return_value = mock_disk
        
        # Test without GPU
        with patch.object(self.monitor, '_gpu_available', False):
            metrics = self.monitor.get_current_metrics()
        
        assert metrics.cpu_usage_percent == 45.0
        assert metrics.memory_usage_percent == 65.0
        assert metrics.memory_available_mb == 8 * 1024
        assert metrics.gpu_usage_percent == 0.0
        assert metrics.gpu_temperature == 0.0
        assert metrics.disk_usage_percent == 50.0
    
    @patch('src.models.resource_monitor.GPUtil')
    @patch('src.models.resource_monitor.psutil')
    def test_get_current_metrics_with_gpu(self, mock_psutil, mock_gputil):
        """Test getting current metrics with GPU."""
        # Mock psutil responses
        mock_memory = Mock()
        mock_memory.percent = 65.0
        mock_memory.available = 8 * 1024 * 1024 * 1024
        
        mock_psutil.virtual_memory.return_value = mock_memory
        mock_psutil.cpu_percent.return_value = 45.0
        
        mock_disk = Mock()
        mock_disk.used = 500 * 1024 * 1024 * 1024
        mock_disk.total = 1000 * 1024 * 1024 * 1024
        mock_psutil.disk_usage.return_value = mock_disk
        
        # Mock GPU info
        mock_gpu = Mock()
        mock_gpu.load = 0.75  # 75% usage
        mock_gpu.memoryUsed = 6144
        mock_gpu.memoryTotal = 8192
        mock_gpu.temperature = 65.0
        
        mock_gputil.getGPUs.return_value = [mock_gpu]
        
        # Test with GPU
        with patch.object(self.monitor, '_gpu_available', True):
            metrics = self.monitor.get_current_metrics()
        
        assert metrics.cpu_usage_percent == 45.0
        assert metrics.memory_usage_percent == 65.0
        assert metrics.gpu_usage_percent == 75.0
        assert metrics.gpu_memory_usage_percent == 75.0
        assert metrics.gpu_temperature == 65.0
    
    def test_get_resource_level(self):
        """Test resource level determination."""
        # CPU levels
        assert self.monitor.get_resource_level("cpu", 50.0) == ResourceLevel.LOW
        assert self.monitor.get_resource_level("cpu", 60.0) == ResourceLevel.NORMAL
        assert self.monitor.get_resource_level("cpu", 85.0) == ResourceLevel.HIGH
        assert self.monitor.get_resource_level("cpu", 95.0) == ResourceLevel.CRITICAL
        
        # Memory levels
        assert self.monitor.get_resource_level("memory", 60.0) == ResourceLevel.NORMAL
        assert self.monitor.get_resource_level("memory", 85.0) == ResourceLevel.HIGH
        assert self.monitor.get_resource_level("memory", 95.0) == ResourceLevel.CRITICAL
        
        # GPU temperature levels
        assert self.monitor.get_resource_level("gpu_temperature", 60.0) == ResourceLevel.NORMAL
        assert self.monitor.get_resource_level("gpu_temperature", 75.0) == ResourceLevel.HIGH
        assert self.monitor.get_resource_level("gpu_temperature", 85.0) == ResourceLevel.CRITICAL
    
    @patch('src.models.resource_monitor.psutil')
    def test_monitoring_loop(self, mock_psutil):
        """Test monitoring loop functionality."""
        # Mock psutil responses
        mock_memory = Mock()
        mock_memory.percent = 65.0
        mock_memory.available = 8 * 1024 * 1024 * 1024
        
        mock_psutil.virtual_memory.return_value = mock_memory
        mock_psutil.cpu_percent.return_value = 45.0
        
        mock_disk = Mock()
        mock_disk.used = 500 * 1024 * 1024 * 1024
        mock_disk.total = 1000 * 1024 * 1024 * 1024
        mock_psutil.disk_usage.return_value = mock_disk
        
        # Start monitoring
        self.monitor.start_monitoring()
        
        # Wait for some metrics to be collected
        time.sleep(0.3)
        
        # Stop monitoring
        self.monitor.stop_monitoring()
        
        # Check that metrics were collected
        history = self.monitor.get_metrics_history(1)  # 1 minute
        assert len(history) > 0
        
        # Verify metrics structure
        for metrics in history:
            assert isinstance(metrics, ResourceMetrics)
            assert metrics.cpu_usage_percent >= 0
            assert metrics.memory_usage_percent >= 0
    
    def test_alert_callbacks(self):
        """Test alert callback functionality."""
        callback_calls = []
        
        def test_callback(alert_type: str, level: ResourceLevel, metrics: ResourceMetrics):
            callback_calls.append((alert_type, level, metrics))
        
        self.monitor.add_alert_callback(test_callback)
        
        # Create high CPU metrics to trigger alert
        high_cpu_metrics = ResourceMetrics(
            timestamp=datetime.now(),
            cpu_usage_percent=85.0,  # Above high threshold
            memory_usage_percent=50.0,
            memory_available_mb=8192.0
        )
        
        # Simulate alert check
        self.monitor._check_alerts(high_cpu_metrics)
        
        # Verify callback was called
        assert len(callback_calls) == 1
        assert callback_calls[0][0] == "cpu"
        assert callback_calls[0][1] == ResourceLevel.HIGH
    
    def test_get_metrics_history(self):
        """Test metrics history retrieval."""
        # Add some test metrics
        now = datetime.now()
        test_metrics = [
            ResourceMetrics(
                timestamp=now - timedelta(minutes=5),
                cpu_usage_percent=50.0,
                memory_usage_percent=60.0,
                memory_available_mb=8192.0
            ),
            ResourceMetrics(
                timestamp=now - timedelta(minutes=2),
                cpu_usage_percent=60.0,
                memory_usage_percent=70.0,
                memory_available_mb=7168.0
            ),
            ResourceMetrics(
                timestamp=now,
                cpu_usage_percent=70.0,
                memory_usage_percent=80.0,
                memory_available_mb=6144.0
            )
        ]
        
        # Add to history
        with self.monitor._lock:
            self.monitor._metrics_history.extend(test_metrics)
        
        # Test getting history for different durations
        history_10min = self.monitor.get_metrics_history(10)
        assert len(history_10min) == 3
        
        history_3min = self.monitor.get_metrics_history(3)
        assert len(history_3min) == 2
        
        history_1min = self.monitor.get_metrics_history(1)
        assert len(history_1min) == 1
    
    def test_get_average_metrics(self):
        """Test average metrics calculation."""
        # Add test metrics
        now = datetime.now()
        test_metrics = [
            ResourceMetrics(
                timestamp=now - timedelta(minutes=2),
                cpu_usage_percent=40.0,
                memory_usage_percent=50.0,
                memory_available_mb=8192.0,
                gpu_usage_percent=30.0,
                gpu_temperature=60.0
            ),
            ResourceMetrics(
                timestamp=now - timedelta(minutes=1),
                cpu_usage_percent=60.0,
                memory_usage_percent=70.0,
                memory_available_mb=6144.0,
                gpu_usage_percent=50.0,
                gpu_temperature=70.0
            )
        ]
        
        with self.monitor._lock:
            self.monitor._metrics_history.extend(test_metrics)
        
        # Get average
        avg_metrics = self.monitor.get_average_metrics(5)
        
        assert avg_metrics is not None
        assert avg_metrics.cpu_usage_percent == 50.0  # (40 + 60) / 2
        assert avg_metrics.memory_usage_percent == 60.0  # (50 + 70) / 2
        assert avg_metrics.gpu_usage_percent == 40.0  # (30 + 50) / 2
        assert avg_metrics.gpu_temperature == 65.0  # (60 + 70) / 2
    
    def test_get_peak_metrics(self):
        """Test peak metrics calculation."""
        # Add test metrics
        now = datetime.now()
        test_metrics = [
            ResourceMetrics(
                timestamp=now - timedelta(minutes=2),
                cpu_usage_percent=40.0,
                memory_usage_percent=50.0,
                memory_available_mb=8192.0,
                gpu_usage_percent=30.0,
                gpu_temperature=60.0
            ),
            ResourceMetrics(
                timestamp=now - timedelta(minutes=1),
                cpu_usage_percent=80.0,  # Peak CPU
                memory_usage_percent=90.0,  # Peak memory
                memory_available_mb=4096.0,  # Min available
                gpu_usage_percent=70.0,  # Peak GPU
                gpu_temperature=75.0  # Peak temperature
            )
        ]
        
        with self.monitor._lock:
            self.monitor._metrics_history.extend(test_metrics)
        
        # Get peak metrics
        peak_metrics = self.monitor.get_peak_metrics(5)
        
        assert peak_metrics is not None
        assert peak_metrics.cpu_usage_percent == 80.0
        assert peak_metrics.memory_usage_percent == 90.0
        assert peak_metrics.memory_available_mb == 4096.0
        assert peak_metrics.gpu_usage_percent == 70.0
        assert peak_metrics.gpu_temperature == 75.0
    
    def test_is_system_under_stress(self):
        """Test system stress detection."""
        # Mock normal conditions
        with patch.object(self.monitor, 'get_current_metrics') as mock_get_metrics:
            mock_get_metrics.return_value = ResourceMetrics(
                timestamp=datetime.now(),
                cpu_usage_percent=50.0,
                memory_usage_percent=60.0,
                memory_available_mb=8192.0,
                gpu_temperature=65.0
            )
            
            assert not self.monitor.is_system_under_stress()
        
        # Mock high CPU stress
        with patch.object(self.monitor, 'get_current_metrics') as mock_get_metrics:
            mock_get_metrics.return_value = ResourceMetrics(
                timestamp=datetime.now(),
                cpu_usage_percent=85.0,  # High CPU
                memory_usage_percent=60.0,
                memory_available_mb=8192.0,
                gpu_temperature=65.0
            )
            
            assert self.monitor.is_system_under_stress()
        
        # Mock high memory stress
        with patch.object(self.monitor, 'get_current_metrics') as mock_get_metrics:
            mock_get_metrics.return_value = ResourceMetrics(
                timestamp=datetime.now(),
                cpu_usage_percent=50.0,
                memory_usage_percent=85.0,  # High memory
                memory_available_mb=2048.0,
                gpu_temperature=65.0
            )
            
            assert self.monitor.is_system_under_stress()
    
    def test_get_resource_recommendations(self):
        """Test resource optimization recommendations."""
        # Mock critical CPU usage
        with patch.object(self.monitor, 'get_current_metrics') as mock_get_metrics:
            mock_get_metrics.return_value = ResourceMetrics(
                timestamp=datetime.now(),
                cpu_usage_percent=95.0,  # Critical CPU
                memory_usage_percent=60.0,
                memory_available_mb=8192.0,
                gpu_temperature=65.0
            )
            
            recommendations = self.monitor.get_resource_recommendations()
            assert len(recommendations) > 0
            assert any("Critical CPU usage" in rec for rec in recommendations)
        
        # Mock critical memory usage
        with patch.object(self.monitor, 'get_current_metrics') as mock_get_metrics:
            mock_get_metrics.return_value = ResourceMetrics(
                timestamp=datetime.now(),
                cpu_usage_percent=50.0,
                memory_usage_percent=95.0,  # Critical memory
                memory_available_mb=1024.0,
                gpu_temperature=65.0
            )
            
            recommendations = self.monitor.get_resource_recommendations()
            assert len(recommendations) > 0
            assert any("Critical memory usage" in rec for rec in recommendations)
    
    def test_update_thresholds(self):
        """Test updating resource thresholds."""
        new_thresholds = ResourceThresholds(
            cpu_high_percent=75.0,
            cpu_critical_percent=85.0,
            memory_high_percent=75.0,
            memory_critical_percent=85.0
        )
        
        self.monitor.update_thresholds(new_thresholds)
        
        assert self.monitor._thresholds.cpu_high_percent == 75.0
        assert self.monitor._thresholds.cpu_critical_percent == 85.0
        
        # Test that new thresholds are used
        assert self.monitor.get_resource_level("cpu", 80.0) == ResourceLevel.HIGH
        assert self.monitor.get_resource_level("cpu", 90.0) == ResourceLevel.CRITICAL
    
    def test_get_statistics(self):
        """Test getting monitoring statistics."""
        # Add some test metrics
        now = datetime.now()
        test_metrics = [
            ResourceMetrics(
                timestamp=now - timedelta(minutes=5),
                cpu_usage_percent=50.0,
                memory_usage_percent=60.0,
                memory_available_mb=8192.0
            ),
            ResourceMetrics(
                timestamp=now,
                cpu_usage_percent=70.0,
                memory_usage_percent=80.0,
                memory_available_mb=6144.0
            )
        ]
        
        with self.monitor._lock:
            self.monitor._metrics_history.extend(test_metrics)
        
        stats = self.monitor.get_statistics()
        
        assert stats["history_count"] == 2
        assert stats["monitoring_duration_minutes"] == 5.0
        assert "latest_metrics" in stats
        assert stats["latest_metrics"]["cpu_usage_percent"] == 70.0
        assert "gpu_available" in stats
        assert "alert_callbacks_count" in stats
    
    def test_thread_safety(self):
        """Test thread safety of monitoring operations."""
        def add_callback_worker():
            for i in range(10):
                callback = Mock()
                self.monitor.add_alert_callback(callback)
                time.sleep(0.01)
        
        def remove_callback_worker():
            for i in range(5):
                if self.monitor._alert_callbacks:
                    callback = self.monitor._alert_callbacks[0]
                    self.monitor.remove_alert_callback(callback)
                time.sleep(0.01)
        
        # Run multiple threads concurrently
        threads = []
        for _ in range(3):
            thread = threading.Thread(target=add_callback_worker)
            threads.append(thread)
            thread.start()
        
        for _ in range(2):
            thread = threading.Thread(target=remove_callback_worker)
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        # Verify no crashes occurred and callbacks exist
        assert len(self.monitor._alert_callbacks) > 0