"""Mock monitoring module for testing when psutil/GPUtil are not available."""

import json
import time
import threading
from collections import defaultdict, deque
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable, Union
from contextlib import contextmanager
import logging
from unittest.mock import Mock


@dataclass
class PerformanceMetric:
    """Performance metric data structure."""
    operation: str
    duration_ms: float
    timestamp: datetime
    component: str
    success: bool
    metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        data = asdict(self)
        data['timestamp'] = self.timestamp.isoformat()
        return data


@dataclass
class SystemMetrics:
    """System resource metrics."""
    timestamp: datetime
    cpu_percent: float
    memory_percent: float
    memory_used_gb: float
    memory_available_gb: float
    gpu_utilization: float
    gpu_memory_used_gb: float
    gpu_temperature: float
    disk_usage_percent: float
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        data = asdict(self)
        data['timestamp'] = self.timestamp.isoformat()
        return data


@dataclass
class ComponentHealth:
    """Component health status."""
    component: str
    status: str  # healthy, degraded, unhealthy
    last_error: Optional[str]
    error_count: int
    last_success: Optional[datetime]
    uptime_seconds: float
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        data = asdict(self)
        if data['last_success']:
            data['last_success'] = data['last_success'].isoformat()
        return data


class MockPerformanceMonitor:
    """Mock performance monitor for testing."""
    
    def __init__(self, max_metrics: int = 10000):
        self.max_metrics = max_metrics
        self.metrics: deque = deque(maxlen=max_metrics)
        self.component_stats: Dict[str, Dict[str, Any]] = defaultdict(lambda: {
            'total_operations': 0,
            'total_duration_ms': 0,
            'success_count': 0,
            'error_count': 0,
            'avg_duration_ms': 0,
            'min_duration_ms': float('inf'),
            'max_duration_ms': 0
        })
        self._lock = threading.Lock()
    
    def record_metric(self, operation: str, duration_ms: float, component: str,
                     success: bool = True, **metadata) -> None:
        """Record a performance metric."""
        metric = PerformanceMetric(
            operation=operation,
            duration_ms=duration_ms,
            timestamp=datetime.now(),
            component=component,
            success=success,
            metadata=metadata
        )
        
        with self._lock:
            self.metrics.append(metric)
            self._update_component_stats(component, duration_ms, success)
    
    def _update_component_stats(self, component: str, duration_ms: float, success: bool) -> None:
        """Update component statistics."""
        stats = self.component_stats[component]
        stats['total_operations'] += 1
        stats['total_duration_ms'] += duration_ms
        
        if success:
            stats['success_count'] += 1
        else:
            stats['error_count'] += 1
        
        stats['avg_duration_ms'] = stats['total_duration_ms'] / stats['total_operations']
        stats['min_duration_ms'] = min(stats['min_duration_ms'], duration_ms)
        stats['max_duration_ms'] = max(stats['max_duration_ms'], duration_ms)
    
    @contextmanager
    def measure_operation(self, operation: str, component: str, **metadata):
        """Context manager to measure operation duration."""
        start_time = time.perf_counter()
        success = True
        try:
            yield
        except Exception as e:
            success = False
            metadata['error'] = str(e)
            raise
        finally:
            duration_ms = (time.perf_counter() - start_time) * 1000
            self.record_metric(operation, duration_ms, component, success, **metadata)
    
    def get_component_stats(self, component: str) -> Dict[str, Any]:
        """Get statistics for a specific component."""
        with self._lock:
            return dict(self.component_stats[component])
    
    def get_all_stats(self) -> Dict[str, Dict[str, Any]]:
        """Get statistics for all components."""
        with self._lock:
            return {comp: dict(stats) for comp, stats in self.component_stats.items()}
    
    def get_recent_metrics(self, minutes: int = 5) -> List[PerformanceMetric]:
        """Get metrics from the last N minutes."""
        cutoff = datetime.now() - timedelta(minutes=minutes)
        with self._lock:
            return [m for m in self.metrics if m.timestamp >= cutoff]
    
    def export_metrics(self, filepath: Path) -> None:
        """Export metrics to JSON file."""
        with self._lock:
            data = {
                'metrics': [m.to_dict() for m in self.metrics],
                'component_stats': dict(self.component_stats),
                'export_timestamp': datetime.now().isoformat()
            }
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)


class MockSystemMonitor:
    """Mock system monitor for testing."""
    
    def __init__(self, collection_interval: float = 5.0):
        self.collection_interval = collection_interval
        self.metrics: deque = deque(maxlen=1000)
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
    
    def start(self) -> None:
        """Start system monitoring."""
        if self._running:
            return
        
        self._running = True
        self._thread = threading.Thread(target=self._collect_metrics, daemon=True)
        self._thread.start()
    
    def stop(self) -> None:
        """Stop system monitoring."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=5.0)
    
    def _collect_metrics(self) -> None:
        """Collect mock system metrics."""
        while self._running:
            try:
                # Generate mock metrics
                metric = SystemMetrics(
                    timestamp=datetime.now(),
                    cpu_percent=45.0,
                    memory_percent=60.0,
                    memory_used_gb=8.0,
                    memory_available_gb=4.0,
                    gpu_utilization=70.0,
                    gpu_memory_used_gb=2.0,
                    gpu_temperature=65.0,
                    disk_usage_percent=50.0
                )
                
                with self._lock:
                    self.metrics.append(metric)
                
                time.sleep(self.collection_interval)
                
            except Exception:
                time.sleep(self.collection_interval)
    
    def get_current_metrics(self) -> Optional[SystemMetrics]:
        """Get the most recent system metrics."""
        with self._lock:
            return self.metrics[-1] if self.metrics else None
    
    def get_recent_metrics(self, minutes: int = 5) -> List[SystemMetrics]:
        """Get system metrics from the last N minutes."""
        cutoff = datetime.now() - timedelta(minutes=minutes)
        with self._lock:
            return [m for m in self.metrics if m.timestamp >= cutoff]
    
    def get_average_metrics(self, minutes: int = 5) -> Optional[Dict[str, float]]:
        """Get average metrics over the last N minutes."""
        recent = self.get_recent_metrics(minutes)
        if not recent:
            return None
        
        return {
            'cpu_percent': sum(m.cpu_percent for m in recent) / len(recent),
            'memory_percent': sum(m.memory_percent for m in recent) / len(recent),
            'gpu_utilization': sum(m.gpu_utilization for m in recent) / len(recent),
            'gpu_temperature': sum(m.gpu_temperature for m in recent) / len(recent)
        }


class MockComponentHealthMonitor:
    """Mock component health monitor for testing."""
    
    def __init__(self):
        self.components: Dict[str, ComponentHealth] = {}
        self._lock = threading.Lock()
    
    def register_component(self, component: str) -> None:
        """Register a component for health monitoring."""
        with self._lock:
            if component not in self.components:
                self.components[component] = ComponentHealth(
                    component=component,
                    status="healthy",
                    last_error=None,
                    error_count=0,
                    last_success=datetime.now(),
                    uptime_seconds=0
                )
    
    def record_success(self, component: str) -> None:
        """Record successful operation for a component."""
        with self._lock:
            if component in self.components:
                health = self.components[component]
                health.last_success = datetime.now()
                health.status = "healthy"
    
    def record_error(self, component: str, error: str) -> None:
        """Record error for a component."""
        with self._lock:
            if component in self.components:
                health = self.components[component]
                health.last_error = error
                health.error_count += 1
                
                if health.error_count >= 10:
                    health.status = "unhealthy"
                elif health.error_count >= 3:
                    health.status = "degraded"
    
    def get_component_health(self, component: str) -> Optional[ComponentHealth]:
        """Get health status for a specific component."""
        with self._lock:
            return self.components.get(component)
    
    def get_all_health(self) -> Dict[str, ComponentHealth]:
        """Get health status for all components."""
        with self._lock:
            return dict(self.components)
    
    def get_unhealthy_components(self) -> List[str]:
        """Get list of unhealthy components."""
        with self._lock:
            return [name for name, health in self.components.items() 
                   if health.status in ["degraded", "unhealthy"]]


class MockDebugToolkit:
    """Mock debug toolkit for testing."""
    
    def __init__(self, performance_monitor, system_monitor, health_monitor):
        self.perf_monitor = performance_monitor
        self.sys_monitor = system_monitor
        self.health_monitor = health_monitor
    
    def generate_health_report(self) -> Dict[str, Any]:
        """Generate mock health report."""
        return {
            'timestamp': datetime.now().isoformat(),
            'system_metrics': {
                'cpu_percent': 45.0,
                'memory_percent': 60.0,
                'gpu_utilization': 70.0,
                'gpu_temperature': 65.0
            },
            'component_health': {},
            'performance_stats': {},
            'issues': []
        }
    
    def diagnose_performance_issues(self, component: str = None) -> List[str]:
        """Diagnose performance issues."""
        return []
    
    def export_debug_data(self, filepath: Path) -> None:
        """Export mock debug data."""
        debug_data = {
            'health_report': self.generate_health_report(),
            'recent_metrics': [],
            'system_metrics': [],
            'performance_issues': [],
            'export_timestamp': datetime.now().isoformat()
        }
        
        with open(filepath, 'w') as f:
            json.dump(debug_data, f, indent=2)


class MockMonitoringManager:
    """Mock monitoring manager for testing."""
    
    def __init__(self, log_dir: Optional[Path] = None):
        self.log_dir = log_dir or Path.home() / ".cache" / "interpretation_logs"
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        self.performance_monitor = MockPerformanceMonitor()
        self.system_monitor = MockSystemMonitor()
        self.health_monitor = MockComponentHealthMonitor()
        self.debug_toolkit = MockDebugToolkit(
            self.performance_monitor,
            self.system_monitor,
            self.health_monitor
        )
        
        self._export_timer: Optional[threading.Timer] = None
    
    def start(self) -> None:
        """Start all monitoring components."""
        self.system_monitor.start()
        self._schedule_export()
    
    def stop(self) -> None:
        """Stop all monitoring components."""
        self.system_monitor.stop()
        if self._export_timer:
            self._export_timer.cancel()
    
    def _schedule_export(self) -> None:
        """Schedule periodic export of metrics."""
        def export_metrics():
            try:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                metrics_file = self.log_dir / f"metrics_{timestamp}.json"
                self.performance_monitor.export_metrics(metrics_file)
                
                debug_file = self.log_dir / f"debug_{timestamp}.json"
                self.debug_toolkit.export_debug_data(debug_file)
                
                self._export_timer = threading.Timer(3600, export_metrics)
                self._export_timer.start()
            except Exception:
                pass
        
        self._export_timer = threading.Timer(3600, export_metrics)
        self._export_timer.start()
    
    def register_component(self, component: str) -> None:
        """Register a component for monitoring."""
        self.health_monitor.register_component(component)
    
    def record_performance(self, operation: str, duration_ms: float, 
                         component: str, success: bool = True, **metadata) -> None:
        """Record performance metric."""
        self.performance_monitor.record_metric(operation, duration_ms, component, success, **metadata)
        
        if success:
            self.health_monitor.record_success(component)
        else:
            error_msg = metadata.get('error', 'Unknown error')
            self.health_monitor.record_error(component, error_msg)
    
    @contextmanager
    def measure_operation(self, operation: str, component: str, **metadata):
        """Context manager to measure and record operation."""
        with self.performance_monitor.measure_operation(operation, component, **metadata):
            yield
    
    def get_health_report(self) -> Dict[str, Any]:
        """Get comprehensive health report."""
        return self.debug_toolkit.generate_health_report()


# Mock functions to replace the real monitoring module
def get_monitoring_manager() -> MockMonitoringManager:
    """Get mock monitoring manager."""
    global _mock_monitoring_manager
    if '_mock_monitoring_manager' not in globals():
        _mock_monitoring_manager = MockMonitoringManager()
    return _mock_monitoring_manager


def setup_monitoring(log_dir: Optional[Path] = None) -> MockMonitoringManager:
    """Setup mock monitoring."""
    global _mock_monitoring_manager
    _mock_monitoring_manager = MockMonitoringManager(log_dir)
    return _mock_monitoring_manager