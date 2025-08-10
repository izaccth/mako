"""Monitoring and metrics collection infrastructure."""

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
import psutil
import GPUtil

from .logging_config import get_logger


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


class PerformanceMonitor:
    """Monitors and collects performance metrics."""
    
    def __init__(self, max_metrics: int = 10000):
        """
        Initialize performance monitor.
        
        Args:
            max_metrics: Maximum number of metrics to keep in memory
        """
        self.logger = get_logger(__name__)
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
        """
        Record a performance metric.
        
        Args:
            operation: Name of the operation
            duration_ms: Duration in milliseconds
            component: Component that performed the operation
            success: Whether the operation was successful
            **metadata: Additional metadata
        """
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
        
        # Log the metric
        self.logger.debug(f"Performance: {component}.{operation} took {duration_ms:.2f}ms")
    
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
        """
        Context manager to measure operation duration.
        
        Args:
            operation: Operation name
            component: Component name
            **metadata: Additional metadata
        """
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
        
        self.logger.info(f"Exported {len(self.metrics)} metrics to {filepath}")


class SystemMonitor:
    """Monitors system resource usage."""
    
    def __init__(self, collection_interval: float = 5.0):
        """
        Initialize system monitor.
        
        Args:
            collection_interval: Interval between collections in seconds
        """
        self.logger = get_logger(__name__)
        self.collection_interval = collection_interval
        self.metrics: deque = deque(maxlen=1000)  # Keep last 1000 measurements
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
        self.logger.info("System monitoring started")
    
    def stop(self) -> None:
        """Stop system monitoring."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=5.0)
        self.logger.info("System monitoring stopped")
    
    def _collect_metrics(self) -> None:
        """Collect system metrics in background thread."""
        while self._running:
            try:
                # CPU and memory
                cpu_percent = psutil.cpu_percent(interval=1)
                memory = psutil.virtual_memory()
                disk = psutil.disk_usage('/')
                
                # GPU metrics (if available)
                gpu_utilization = 0
                gpu_memory_used = 0
                gpu_temperature = 0
                
                try:
                    gpus = GPUtil.getGPUs()
                    if gpus:
                        gpu = gpus[0]  # Use first GPU
                        gpu_utilization = gpu.load * 100
                        gpu_memory_used = gpu.memoryUsed / 1024  # Convert to GB
                        gpu_temperature = gpu.temperature
                except Exception:
                    pass  # GPU monitoring is optional
                
                metric = SystemMetrics(
                    timestamp=datetime.now(),
                    cpu_percent=cpu_percent,
                    memory_percent=memory.percent,
                    memory_used_gb=memory.used / (1024**3),
                    memory_available_gb=memory.available / (1024**3),
                    gpu_utilization=gpu_utilization,
                    gpu_memory_used_gb=gpu_memory_used,
                    gpu_temperature=gpu_temperature,
                    disk_usage_percent=disk.percent
                )
                
                with self._lock:
                    self.metrics.append(metric)
                
                time.sleep(self.collection_interval)
                
            except Exception as e:
                self.logger.error(f"Error collecting system metrics: {e}")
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


class ComponentHealthMonitor:
    """Monitors health status of system components."""
    
    def __init__(self):
        """Initialize component health monitor."""
        self.logger = get_logger(__name__)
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
                self.logger.info(f"Registered component for health monitoring: {component}")
    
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
                
                # Update status based on error frequency
                if health.error_count >= 10:
                    health.status = "unhealthy"
                elif health.error_count >= 3:
                    health.status = "degraded"
                
                self.logger.warning(f"Component {component} error: {error}")
    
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


class DebugToolkit:
    """Debugging tools for troubleshooting."""
    
    def __init__(self, performance_monitor: PerformanceMonitor,
                 system_monitor: SystemMonitor,
                 health_monitor: ComponentHealthMonitor):
        """
        Initialize debug toolkit.
        
        Args:
            performance_monitor: Performance monitor instance
            system_monitor: System monitor instance
            health_monitor: Health monitor instance
        """
        self.logger = get_logger(__name__)
        self.perf_monitor = performance_monitor
        self.sys_monitor = system_monitor
        self.health_monitor = health_monitor
    
    def generate_health_report(self) -> Dict[str, Any]:
        """Generate comprehensive health report."""
        report = {
            'timestamp': datetime.now().isoformat(),
            'system_metrics': None,
            'component_health': {},
            'performance_stats': {},
            'issues': []
        }
        
        # System metrics
        current_metrics = self.sys_monitor.get_current_metrics()
        if current_metrics:
            report['system_metrics'] = current_metrics.to_dict()
            
            # Check for system issues
            if current_metrics.cpu_percent > 90:
                report['issues'].append("High CPU usage detected")
            if current_metrics.memory_percent > 90:
                report['issues'].append("High memory usage detected")
            if current_metrics.gpu_temperature > 80:
                report['issues'].append("High GPU temperature detected")
        
        # Component health
        all_health = self.health_monitor.get_all_health()
        report['component_health'] = {name: health.to_dict() 
                                    for name, health in all_health.items()}
        
        # Performance stats
        report['performance_stats'] = self.perf_monitor.get_all_stats()
        
        # Check for unhealthy components
        unhealthy = self.health_monitor.get_unhealthy_components()
        if unhealthy:
            report['issues'].extend([f"Component {comp} is unhealthy" for comp in unhealthy])
        
        return report
    
    def diagnose_performance_issues(self, component: str = None) -> List[str]:
        """Diagnose performance issues."""
        issues = []
        
        if component:
            stats = self.perf_monitor.get_component_stats(component)
            if stats['error_count'] > 0:
                error_rate = stats['error_count'] / stats['total_operations']
                if error_rate > 0.1:  # More than 10% error rate
                    issues.append(f"{component}: High error rate ({error_rate:.1%})")
            
            if stats['avg_duration_ms'] > 2000:  # More than 2 seconds average
                issues.append(f"{component}: Slow average response time ({stats['avg_duration_ms']:.0f}ms)")
        else:
            # Check all components
            all_stats = self.perf_monitor.get_all_stats()
            for comp, stats in all_stats.items():
                if stats['total_operations'] > 0:
                    error_rate = stats['error_count'] / stats['total_operations']
                    if error_rate > 0.1:
                        issues.append(f"{comp}: High error rate ({error_rate:.1%})")
                    
                    if stats['avg_duration_ms'] > 2000:
                        issues.append(f"{comp}: Slow response time ({stats['avg_duration_ms']:.0f}ms)")
        
        return issues
    
    def export_debug_data(self, filepath: Path) -> None:
        """Export comprehensive debug data."""
        debug_data = {
            'health_report': self.generate_health_report(),
            'recent_metrics': [m.to_dict() for m in self.perf_monitor.get_recent_metrics(30)],
            'system_metrics': [m.to_dict() for m in self.sys_monitor.get_recent_metrics(30)],
            'performance_issues': self.diagnose_performance_issues(),
            'export_timestamp': datetime.now().isoformat()
        }
        
        with open(filepath, 'w') as f:
            json.dump(debug_data, f, indent=2)
        
        self.logger.info(f"Exported debug data to {filepath}")


class MonitoringManager:
    """Central manager for all monitoring components."""
    
    def __init__(self, log_dir: Optional[Path] = None):
        """
        Initialize monitoring manager.
        
        Args:
            log_dir: Directory for log and metric files
        """
        self.logger = get_logger(__name__)
        self.log_dir = log_dir or Path.home() / ".cache" / "interpretation_logs"
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize monitors
        self.performance_monitor = PerformanceMonitor()
        self.system_monitor = SystemMonitor()
        self.health_monitor = ComponentHealthMonitor()
        self.debug_toolkit = DebugToolkit(
            self.performance_monitor,
            self.system_monitor,
            self.health_monitor
        )
        
        # Auto-export timer
        self._export_timer: Optional[threading.Timer] = None
    
    def start(self) -> None:
        """Start all monitoring components."""
        self.system_monitor.start()
        self._schedule_export()
        self.logger.info("Monitoring manager started")
    
    def stop(self) -> None:
        """Stop all monitoring components."""
        self.system_monitor.stop()
        if self._export_timer:
            self._export_timer.cancel()
        self.logger.info("Monitoring manager stopped")
    
    def _schedule_export(self) -> None:
        """Schedule periodic export of metrics."""
        def export_metrics():
            try:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                metrics_file = self.log_dir / f"metrics_{timestamp}.json"
                self.performance_monitor.export_metrics(metrics_file)
                
                debug_file = self.log_dir / f"debug_{timestamp}.json"
                self.debug_toolkit.export_debug_data(debug_file)
                
                # Schedule next export (every hour)
                self._export_timer = threading.Timer(3600, export_metrics)
                self._export_timer.start()
            except Exception as e:
                self.logger.error(f"Error during scheduled export: {e}")
        
        # Start first export in 1 hour
        self._export_timer = threading.Timer(3600, export_metrics)
        self._export_timer.start()
    
    def register_component(self, component: str) -> None:
        """Register a component for monitoring."""
        self.health_monitor.register_component(component)
    
    def record_performance(self, operation: str, duration_ms: float, 
                         component: str, success: bool = True, **metadata) -> None:
        """Record performance metric."""
        self.performance_monitor.record_metric(operation, duration_ms, component, success, **metadata)
        
        # Update health status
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


# Global monitoring manager
_monitoring_manager: Optional[MonitoringManager] = None


def get_monitoring_manager() -> MonitoringManager:
    """Get the global monitoring manager."""
    global _monitoring_manager
    if _monitoring_manager is None:
        _monitoring_manager = MonitoringManager()
    return _monitoring_manager


def setup_monitoring(log_dir: Optional[Path] = None) -> MonitoringManager:
    """
    Setup global monitoring.
    
    Args:
        log_dir: Directory for log files
        
    Returns:
        Monitoring manager instance
    """
    global _monitoring_manager
    _monitoring_manager = MonitoringManager(log_dir)
    return _monitoring_manager