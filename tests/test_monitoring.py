"""Tests for monitoring infrastructure."""

import pytest
import json
import time
import threading
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta
from pathlib import Path
import tempfile

from src.config.monitoring import (
    PerformanceMetric,
    SystemMetrics,
    ComponentHealth,
    PerformanceMonitor,
    SystemMonitor,
    ComponentHealthMonitor,
    DebugToolkit,
    MonitoringManager,
    get_monitoring_manager,
    setup_monitoring
)


class TestPerformanceMetric:
    """Test PerformanceMetric dataclass."""
    
    def test_performance_metric_creation(self):
        """Test creating performance metric."""
        timestamp = datetime.now()
        metric = PerformanceMetric(
            operation="test_operation",
            duration_ms=100.5,
            timestamp=timestamp,
            component="test_component",
            success=True,
            metadata={"key": "value"}
        )
        
        assert metric.operation == "test_operation"
        assert metric.duration_ms == 100.5
        assert metric.timestamp == timestamp
        assert metric.component == "test_component"
        assert metric.success is True
        assert metric.metadata == {"key": "value"}
    
    def test_performance_metric_to_dict(self):
        """Test converting performance metric to dictionary."""
        timestamp = datetime.now()
        metric = PerformanceMetric(
            operation="test_op",
            duration_ms=50.0,
            timestamp=timestamp,
            component="test_comp",
            success=False,
            metadata={"error": "test error"}
        )
        
        data = metric.to_dict()
        assert data["operation"] == "test_op"
        assert data["duration_ms"] == 50.0
        assert data["timestamp"] == timestamp.isoformat()
        assert data["component"] == "test_comp"
        assert data["success"] is False
        assert data["metadata"] == {"error": "test error"}


class TestSystemMetrics:
    """Test SystemMetrics dataclass."""
    
    def test_system_metrics_creation(self):
        """Test creating system metrics."""
        timestamp = datetime.now()
        metrics = SystemMetrics(
            timestamp=timestamp,
            cpu_percent=50.0,
            memory_percent=60.0,
            memory_used_gb=8.0,
            memory_available_gb=24.0,
            gpu_utilization=75.0,
            gpu_memory_used_gb=4.0,
            gpu_temperature=65.0,
            disk_usage_percent=45.0
        )
        
        assert metrics.cpu_percent == 50.0
        assert metrics.memory_percent == 60.0
        assert metrics.gpu_utilization == 75.0
    
    def test_system_metrics_to_dict(self):
        """Test converting system metrics to dictionary."""
        timestamp = datetime.now()
        metrics = SystemMetrics(
            timestamp=timestamp,
            cpu_percent=25.0,
            memory_percent=30.0,
            memory_used_gb=4.0,
            memory_available_gb=28.0,
            gpu_utilization=0.0,
            gpu_memory_used_gb=0.0,
            gpu_temperature=0.0,
            disk_usage_percent=20.0
        )
        
        data = metrics.to_dict()
        assert data["timestamp"] == timestamp.isoformat()
        assert data["cpu_percent"] == 25.0
        assert data["memory_percent"] == 30.0


class TestComponentHealth:
    """Test ComponentHealth dataclass."""
    
    def test_component_health_creation(self):
        """Test creating component health."""
        timestamp = datetime.now()
        health = ComponentHealth(
            component="test_component",
            status="healthy",
            last_error=None,
            error_count=0,
            last_success=timestamp,
            uptime_seconds=3600.0
        )
        
        assert health.component == "test_component"
        assert health.status == "healthy"
        assert health.error_count == 0
        assert health.last_success == timestamp
    
    def test_component_health_to_dict(self):
        """Test converting component health to dictionary."""
        timestamp = datetime.now()
        health = ComponentHealth(
            component="test_comp",
            status="degraded",
            last_error="Test error",
            error_count=3,
            last_success=timestamp,
            uptime_seconds=1800.0
        )
        
        data = health.to_dict()
        assert data["component"] == "test_comp"
        assert data["status"] == "degraded"
        assert data["last_error"] == "Test error"
        assert data["error_count"] == 3
        assert data["last_success"] == timestamp.isoformat()


class TestPerformanceMonitor:
    """Test PerformanceMonitor."""
    
    @pytest.fixture
    def perf_monitor(self):
        """Create performance monitor for testing."""
        return PerformanceMonitor(max_metrics=100)
    
    def test_performance_monitor_initialization(self, perf_monitor):
        """Test performance monitor initialization."""
        assert perf_monitor.max_metrics == 100
        assert len(perf_monitor.metrics) == 0
        assert len(perf_monitor.component_stats) == 0
    
    def test_record_metric(self, perf_monitor):
        """Test recording performance metric."""
        perf_monitor.record_metric(
            operation="test_op",
            duration_ms=100.0,
            component="test_comp",
            success=True,
            extra_data="test"
        )
        
        assert len(perf_monitor.metrics) == 1
        metric = perf_monitor.metrics[0]
        assert metric.operation == "test_op"
        assert metric.duration_ms == 100.0
        assert metric.component == "test_comp"
        assert metric.success is True
        assert metric.metadata["extra_data"] == "test"
        
        # Check component stats
        stats = perf_monitor.component_stats["test_comp"]
        assert stats["total_operations"] == 1
        assert stats["success_count"] == 1
        assert stats["error_count"] == 0
        assert stats["avg_duration_ms"] == 100.0
    
    def test_record_multiple_metrics(self, perf_monitor):
        """Test recording multiple metrics."""
        perf_monitor.record_metric("op1", 50.0, "comp1", True)
        perf_monitor.record_metric("op2", 150.0, "comp1", False)
        perf_monitor.record_metric("op3", 75.0, "comp2", True)
        
        assert len(perf_monitor.metrics) == 3
        
        # Check comp1 stats
        stats1 = perf_monitor.component_stats["comp1"]
        assert stats1["total_operations"] == 2
        assert stats1["success_count"] == 1
        assert stats1["error_count"] == 1
        assert stats1["avg_duration_ms"] == 100.0  # (50 + 150) / 2
        
        # Check comp2 stats
        stats2 = perf_monitor.component_stats["comp2"]
        assert stats2["total_operations"] == 1
        assert stats2["success_count"] == 1
        assert stats2["error_count"] == 0
    
    def test_measure_operation_context_manager(self, perf_monitor):
        """Test measure_operation context manager."""
        with perf_monitor.measure_operation("test_op", "test_comp", extra="data"):
            time.sleep(0.01)  # Small delay
        
        assert len(perf_monitor.metrics) == 1
        metric = perf_monitor.metrics[0]
        assert metric.operation == "test_op"
        assert metric.component == "test_comp"
        assert metric.success is True
        assert metric.duration_ms > 0
        assert metric.metadata["extra"] == "data"
    
    def test_measure_operation_with_exception(self, perf_monitor):
        """Test measure_operation with exception."""
        with pytest.raises(ValueError):
            with perf_monitor.measure_operation("test_op", "test_comp"):
                raise ValueError("Test error")
        
        assert len(perf_monitor.metrics) == 1
        metric = perf_monitor.metrics[0]
        assert metric.success is False
        assert "error" in metric.metadata
        assert "Test error" in metric.metadata["error"]
    
    def test_get_component_stats(self, perf_monitor):
        """Test getting component statistics."""
        perf_monitor.record_metric("op1", 100.0, "comp1", True)
        perf_monitor.record_metric("op2", 200.0, "comp1", False)
        
        stats = perf_monitor.get_component_stats("comp1")
        assert stats["total_operations"] == 2
        assert stats["avg_duration_ms"] == 150.0
        assert stats["min_duration_ms"] == 100.0
        assert stats["max_duration_ms"] == 200.0
    
    def test_get_recent_metrics(self, perf_monitor):
        """Test getting recent metrics."""
        # Add old metric
        old_time = datetime.now() - timedelta(minutes=10)
        old_metric = PerformanceMetric("old_op", 100.0, old_time, "comp", True, {})
        perf_monitor.metrics.append(old_metric)
        
        # Add recent metric
        perf_monitor.record_metric("recent_op", 50.0, "comp", True)
        
        recent = perf_monitor.get_recent_metrics(minutes=5)
        assert len(recent) == 1
        assert recent[0].operation == "recent_op"
    
    def test_export_metrics(self, perf_monitor):
        """Test exporting metrics to file."""
        perf_monitor.record_metric("test_op", 100.0, "test_comp", True)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            filepath = Path(f.name)
        
        try:
            perf_monitor.export_metrics(filepath)
            
            with open(filepath, 'r') as f:
                data = json.load(f)
            
            assert "metrics" in data
            assert "component_stats" in data
            assert "export_timestamp" in data
            assert len(data["metrics"]) == 1
            assert data["metrics"][0]["operation"] == "test_op"
        finally:
            filepath.unlink()


class TestSystemMonitor:
    """Test SystemMonitor."""
    
    @pytest.fixture
    def sys_monitor(self):
        """Create system monitor for testing."""
        return SystemMonitor(collection_interval=0.1)
    
    def test_system_monitor_initialization(self, sys_monitor):
        """Test system monitor initialization."""
        assert sys_monitor.collection_interval == 0.1
        assert len(sys_monitor.metrics) == 0
        assert sys_monitor._running is False
    
    @patch('src.config.monitoring.psutil.cpu_percent')
    @patch('src.config.monitoring.psutil.virtual_memory')
    @patch('src.config.monitoring.psutil.disk_usage')
    @patch('src.config.monitoring.GPUtil.getGPUs')
    def test_collect_metrics(self, mock_gpus, mock_disk, mock_memory, mock_cpu, sys_monitor):
        """Test metrics collection."""
        # Mock system metrics
        mock_cpu.return_value = 50.0
        mock_memory.return_value = Mock(percent=60.0, used=8*1024**3, available=24*1024**3)
        mock_disk.return_value = Mock(percent=45.0)
        
        # Mock GPU
        mock_gpu = Mock()
        mock_gpu.load = 0.75
        mock_gpu.memoryUsed = 4096  # MB
        mock_gpu.temperature = 65
        mock_gpus.return_value = [mock_gpu]
        
        # Start monitoring briefly
        sys_monitor.start()
        time.sleep(0.2)  # Let it collect at least one metric
        sys_monitor.stop()
        
        assert len(sys_monitor.metrics) > 0
        metric = sys_monitor.metrics[-1]
        assert metric.cpu_percent == 50.0
        assert metric.memory_percent == 60.0
        assert metric.gpu_utilization == 75.0
        assert metric.gpu_memory_used_gb == 4.0
        assert metric.gpu_temperature == 65
    
    def test_get_current_metrics(self, sys_monitor):
        """Test getting current metrics."""
        # No metrics initially
        assert sys_monitor.get_current_metrics() is None
        
        # Add a metric
        metric = SystemMetrics(
            timestamp=datetime.now(),
            cpu_percent=25.0,
            memory_percent=30.0,
            memory_used_gb=4.0,
            memory_available_gb=28.0,
            gpu_utilization=0.0,
            gpu_memory_used_gb=0.0,
            gpu_temperature=0.0,
            disk_usage_percent=20.0
        )
        sys_monitor.metrics.append(metric)
        
        current = sys_monitor.get_current_metrics()
        assert current == metric
    
    def test_get_average_metrics(self, sys_monitor):
        """Test getting average metrics."""
        # Add test metrics
        for i in range(3):
            metric = SystemMetrics(
                timestamp=datetime.now(),
                cpu_percent=float(i * 10),
                memory_percent=float(i * 5),
                memory_used_gb=float(i),
                memory_available_gb=32.0,
                gpu_utilization=float(i * 20),
                gpu_memory_used_gb=0.0,
                gpu_temperature=float(60 + i),
                disk_usage_percent=20.0
            )
            sys_monitor.metrics.append(metric)
        
        avg = sys_monitor.get_average_metrics(minutes=10)
        assert avg["cpu_percent"] == 10.0  # (0 + 10 + 20) / 3
        assert avg["memory_percent"] == 5.0  # (0 + 5 + 10) / 3
        assert avg["gpu_utilization"] == 20.0  # (0 + 20 + 40) / 3
        assert avg["gpu_temperature"] == 61.0  # (60 + 61 + 62) / 3


class TestComponentHealthMonitor:
    """Test ComponentHealthMonitor."""
    
    @pytest.fixture
    def health_monitor(self):
        """Create health monitor for testing."""
        return ComponentHealthMonitor()
    
    def test_register_component(self, health_monitor):
        """Test registering component."""
        health_monitor.register_component("test_component")
        
        assert "test_component" in health_monitor.components
        health = health_monitor.components["test_component"]
        assert health.component == "test_component"
        assert health.status == "healthy"
        assert health.error_count == 0
    
    def test_record_success(self, health_monitor):
        """Test recording successful operation."""
        health_monitor.register_component("test_comp")
        health_monitor.record_success("test_comp")
        
        health = health_monitor.components["test_comp"]
        assert health.status == "healthy"
        assert health.last_success is not None
    
    def test_record_error(self, health_monitor):
        """Test recording error."""
        health_monitor.register_component("test_comp")
        health_monitor.record_error("test_comp", "Test error")
        
        health = health_monitor.components["test_comp"]
        assert health.last_error == "Test error"
        assert health.error_count == 1
        assert health.status == "healthy"  # Still healthy with 1 error
    
    def test_component_status_degradation(self, health_monitor):
        """Test component status changes with errors."""
        health_monitor.register_component("test_comp")
        
        # Add 3 errors - should become degraded
        for i in range(3):
            health_monitor.record_error("test_comp", f"Error {i}")
        
        health = health_monitor.components["test_comp"]
        assert health.status == "degraded"
        assert health.error_count == 3
        
        # Add more errors - should become unhealthy
        for i in range(7):
            health_monitor.record_error("test_comp", f"Error {i+3}")
        
        health = health_monitor.components["test_comp"]
        assert health.status == "unhealthy"
        assert health.error_count == 10
    
    def test_get_unhealthy_components(self, health_monitor):
        """Test getting unhealthy components."""
        health_monitor.register_component("healthy_comp")
        health_monitor.register_component("degraded_comp")
        health_monitor.register_component("unhealthy_comp")
        
        # Make one degraded
        for i in range(3):
            health_monitor.record_error("degraded_comp", f"Error {i}")
        
        # Make one unhealthy
        for i in range(10):
            health_monitor.record_error("unhealthy_comp", f"Error {i}")
        
        unhealthy = health_monitor.get_unhealthy_components()
        assert "healthy_comp" not in unhealthy
        assert "degraded_comp" in unhealthy
        assert "unhealthy_comp" in unhealthy


class TestDebugToolkit:
    """Test DebugToolkit."""
    
    @pytest.fixture
    def debug_toolkit(self):
        """Create debug toolkit for testing."""
        perf_monitor = PerformanceMonitor()
        sys_monitor = SystemMonitor()
        health_monitor = ComponentHealthMonitor()
        return DebugToolkit(perf_monitor, sys_monitor, health_monitor)
    
    def test_generate_health_report(self, debug_toolkit):
        """Test generating health report."""
        # Add some test data
        debug_toolkit.perf_monitor.record_metric("test_op", 100.0, "test_comp", True)
        debug_toolkit.health_monitor.register_component("test_comp")
        
        report = debug_toolkit.generate_health_report()
        
        assert "timestamp" in report
        assert "system_metrics" in report
        assert "component_health" in report
        assert "performance_stats" in report
        assert "issues" in report
        assert isinstance(report["issues"], list)
    
    def test_diagnose_performance_issues(self, debug_toolkit):
        """Test diagnosing performance issues."""
        # Add component with high error rate
        for i in range(10):
            success = i < 5  # 50% error rate
            debug_toolkit.perf_monitor.record_metric("test_op", 100.0, "error_comp", success)
        
        # Add component with slow response
        debug_toolkit.perf_monitor.record_metric("slow_op", 3000.0, "slow_comp", True)
        
        issues = debug_toolkit.diagnose_performance_issues()
        
        assert len(issues) >= 1
        assert any("error rate" in issue.lower() for issue in issues)
        assert any("slow response" in issue.lower() for issue in issues)
    
    def test_export_debug_data(self, debug_toolkit):
        """Test exporting debug data."""
        debug_toolkit.perf_monitor.record_metric("test_op", 100.0, "test_comp", True)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            filepath = Path(f.name)
        
        try:
            debug_toolkit.export_debug_data(filepath)
            
            with open(filepath, 'r') as f:
                data = json.load(f)
            
            assert "health_report" in data
            assert "recent_metrics" in data
            assert "system_metrics" in data
            assert "performance_issues" in data
            assert "export_timestamp" in data
        finally:
            filepath.unlink()


class TestMonitoringManager:
    """Test MonitoringManager."""
    
    @pytest.fixture
    def monitoring_manager(self):
        """Create monitoring manager for testing."""
        with tempfile.TemporaryDirectory() as temp_dir:
            return MonitoringManager(log_dir=Path(temp_dir))
    
    def test_monitoring_manager_initialization(self, monitoring_manager):
        """Test monitoring manager initialization."""
        assert monitoring_manager.performance_monitor is not None
        assert monitoring_manager.system_monitor is not None
        assert monitoring_manager.health_monitor is not None
        assert monitoring_manager.debug_toolkit is not None
    
    def test_register_component(self, monitoring_manager):
        """Test registering component."""
        monitoring_manager.register_component("test_component")
        
        health = monitoring_manager.health_monitor.get_component_health("test_component")
        assert health is not None
        assert health.component == "test_component"
    
    def test_record_performance(self, monitoring_manager):
        """Test recording performance."""
        monitoring_manager.register_component("test_comp")
        monitoring_manager.record_performance("test_op", 100.0, "test_comp", True, extra="data")
        
        # Check performance monitor
        assert len(monitoring_manager.performance_monitor.metrics) == 1
        metric = monitoring_manager.performance_monitor.metrics[0]
        assert metric.operation == "test_op"
        assert metric.metadata["extra"] == "data"
        
        # Check health monitor
        health = monitoring_manager.health_monitor.get_component_health("test_comp")
        assert health.last_success is not None
    
    def test_measure_operation_context_manager(self, monitoring_manager):
        """Test measure_operation context manager."""
        monitoring_manager.register_component("test_comp")
        
        with monitoring_manager.measure_operation("test_op", "test_comp", extra="data"):
            time.sleep(0.01)
        
        assert len(monitoring_manager.performance_monitor.metrics) == 1
        metric = monitoring_manager.performance_monitor.metrics[0]
        assert metric.operation == "test_op"
        assert metric.success is True
    
    def test_get_health_report(self, monitoring_manager):
        """Test getting health report."""
        monitoring_manager.register_component("test_comp")
        monitoring_manager.record_performance("test_op", 100.0, "test_comp", True)
        
        report = monitoring_manager.get_health_report()
        
        assert "timestamp" in report
        assert "component_health" in report
        assert "performance_stats" in report
        assert "test_comp" in report["component_health"]


class TestGlobalMonitoringManager:
    """Test global monitoring manager functions."""
    
    def test_get_monitoring_manager_singleton(self):
        """Test that get_monitoring_manager returns singleton."""
        manager1 = get_monitoring_manager()
        manager2 = get_monitoring_manager()
        assert manager1 is manager2
    
    def test_setup_monitoring(self):
        """Test setup_monitoring function."""
        with tempfile.TemporaryDirectory() as temp_dir:
            manager = setup_monitoring(log_dir=Path(temp_dir))
            assert manager is not None
            assert manager.log_dir == Path(temp_dir)


class TestMonitoringIntegration:
    """Test monitoring system integration."""
    
    def test_end_to_end_monitoring(self):
        """Test complete monitoring workflow."""
        with tempfile.TemporaryDirectory() as temp_dir:
            manager = MonitoringManager(log_dir=Path(temp_dir))
            
            # Register components
            manager.register_component("asr_backend")
            manager.register_component("mt_backend")
            
            # Record some operations
            manager.record_performance("transcribe", 800.0, "asr_backend", True, model="whisper")
            manager.record_performance("translate", 300.0, "mt_backend", True, model="marian")
            manager.record_performance("transcribe", 1200.0, "asr_backend", False, error="timeout")
            
            # Get health report
            report = manager.get_health_report()
            
            assert "asr_backend" in report["component_health"]
            assert "mt_backend" in report["component_health"]
            assert report["component_health"]["asr_backend"]["error_count"] == 1
            assert report["component_health"]["mt_backend"]["error_count"] == 0
            
            # Check performance stats
            asr_stats = manager.performance_monitor.get_component_stats("asr_backend")
            assert asr_stats["total_operations"] == 2
            assert asr_stats["success_count"] == 1
            assert asr_stats["error_count"] == 1
            
            mt_stats = manager.performance_monitor.get_component_stats("mt_backend")
            assert mt_stats["total_operations"] == 1
            assert mt_stats["success_count"] == 1
            assert mt_stats["error_count"] == 0