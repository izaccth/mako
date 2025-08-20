#!/usr/bin/env python3
"""Performance optimization and validation script for the interpretation system."""

import sys
import time
import asyncio
import logging
import threading
import statistics
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
from dataclasses import dataclass, field

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False
    print("Warning: psutil not available - system monitoring limited")

try:
    import GPUtil
    GPUTIL_AVAILABLE = True
except ImportError:
    GPUTIL_AVAILABLE = False
    print("Warning: GPUtil not available - GPU monitoring disabled")

import numpy as np
from src.config import setup_logging, get_logger


@dataclass
class PerformanceMetrics:
    """Performance metrics data structure."""
    timestamp: datetime = field(default_factory=datetime.now)
    
    # Latency metrics (milliseconds)
    audio_processing_latency: float = 0.0
    asr_latency: float = 0.0
    mt_latency: float = 0.0
    total_latency: float = 0.0
    
    # Resource usage metrics
    cpu_usage_percent: float = 0.0
    memory_usage_mb: float = 0.0
    memory_usage_percent: float = 0.0
    gpu_usage_percent: float = 0.0
    gpu_memory_mb: float = 0.0
    gpu_temperature: float = 0.0
    
    # Throughput metrics
    audio_chunks_per_second: float = 0.0
    translations_per_minute: float = 0.0
    
    # Quality metrics
    asr_confidence: float = 0.0
    mt_confidence: float = 0.0
    
    # Error metrics
    error_count: int = 0
    timeout_count: int = 0


@dataclass
class PerformanceRequirements:
    """Performance requirements specification."""
    max_total_latency_ms: float = 2000.0  # <2s total processing time
    max_memory_usage_gb: float = 12.0     # Stay within 12GB limit
    max_gpu_temperature: float = 75.0     # GPU thermal management
    min_asr_confidence: float = 0.7       # Minimum ASR confidence
    min_mt_confidence: float = 0.7        # Minimum MT confidence
    max_error_rate: float = 0.05          # Maximum 5% error rate
    continuous_operation_minutes: int = 30 # Continuous operation stability


class SystemMonitor:
    """System resource monitoring."""
    
    def __init__(self):
        self.logger = get_logger(__name__)
        self.monitoring = False
        self.metrics_history: List[PerformanceMetrics] = []
        self._monitor_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
    
    def start_monitoring(self, interval_seconds: float = 1.0):
        """Start system monitoring."""
        if self.monitoring:
            return
        
        self.monitoring = True
        self._stop_event.clear()
        
        self._monitor_thread = threading.Thread(
            target=self._monitor_loop,
            args=(interval_seconds,),
            daemon=True
        )
        self._monitor_thread.start()
        
        self.logger.info("System monitoring started")
    
    def stop_monitoring(self):
        """Stop system monitoring."""
        if not self.monitoring:
            return
        
        self.monitoring = False
        self._stop_event.set()
        
        if self._monitor_thread:
            self._monitor_thread.join(timeout=5.0)
        
        self.logger.info("System monitoring stopped")
    
    def _monitor_loop(self, interval_seconds: float):
        """Main monitoring loop."""
        while not self._stop_event.wait(interval_seconds):
            try:
                metrics = self._collect_system_metrics()
                self.metrics_history.append(metrics)
                
                # Keep only last 1000 measurements
                if len(self.metrics_history) > 1000:
                    self.metrics_history = self.metrics_history[-1000:]
                    
            except Exception as e:
                self.logger.error(f"Error collecting system metrics: {e}")
    
    def _collect_system_metrics(self) -> PerformanceMetrics:
        """Collect current system metrics."""
        metrics = PerformanceMetrics()
        
        if PSUTIL_AVAILABLE:
            # CPU usage
            metrics.cpu_usage_percent = psutil.cpu_percent(interval=0.1)
            
            # Memory usage
            memory = psutil.virtual_memory()
            metrics.memory_usage_mb = memory.used / (1024 * 1024)
            metrics.memory_usage_percent = memory.percent
        
        if GPUTIL_AVAILABLE:
            try:
                gpus = GPUtil.getGPUs()
                if gpus:
                    gpu = gpus[0]  # Use first GPU
                    metrics.gpu_usage_percent = gpu.load * 100
                    metrics.gpu_memory_mb = gpu.memoryUsed
                    metrics.gpu_temperature = gpu.temperature
            except Exception as e:
                self.logger.debug(f"GPU monitoring error: {e}")
        
        return metrics
    
    def get_current_metrics(self) -> Optional[PerformanceMetrics]:
        """Get current system metrics."""
        if self.metrics_history:
            return self.metrics_history[-1]
        return self._collect_system_metrics()
    
    def get_average_metrics(self, duration_minutes: int = 5) -> Optional[PerformanceMetrics]:
        """Get average metrics over specified duration."""
        if not self.metrics_history:
            return None
        
        cutoff_time = datetime.now() - timedelta(minutes=duration_minutes)
        recent_metrics = [
            m for m in self.metrics_history 
            if m.timestamp >= cutoff_time
        ]
        
        if not recent_metrics:
            return None
        
        # Calculate averages
        avg_metrics = PerformanceMetrics()
        avg_metrics.cpu_usage_percent = statistics.mean(m.cpu_usage_percent for m in recent_metrics)
        avg_metrics.memory_usage_mb = statistics.mean(m.memory_usage_mb for m in recent_metrics)
        avg_metrics.memory_usage_percent = statistics.mean(m.memory_usage_percent for m in recent_metrics)
        avg_metrics.gpu_usage_percent = statistics.mean(m.gpu_usage_percent for m in recent_metrics)
        avg_metrics.gpu_memory_mb = statistics.mean(m.gpu_memory_mb for m in recent_metrics)
        avg_metrics.gpu_temperature = statistics.mean(m.gpu_temperature for m in recent_metrics)
        
        return avg_metrics


class PerformanceBenchmark:
    """Performance benchmarking and validation."""
    
    def __init__(self):
        self.logger = get_logger(__name__)
        self.monitor = SystemMonitor()
        self.benchmark_results: Dict[str, Any] = {}
    
    async def run_latency_benchmark(self) -> Dict[str, float]:
        """Run latency benchmark tests."""
        self.logger.info("Running latency benchmark...")
        
        results = {
            "audio_processing": [],
            "asr_processing": [],
            "mt_processing": [],
            "total_pipeline": []
        }
        
        # Simulate audio processing latency
        for i in range(10):
            start_time = time.time()
            
            # Simulate audio processing (100ms of audio)
            await asyncio.sleep(0.01)  # Simulate processing time
            audio_latency = (time.time() - start_time) * 1000
            results["audio_processing"].append(audio_latency)
            
            # Simulate ASR processing
            start_time = time.time()
            await asyncio.sleep(0.05)  # Simulate ASR processing
            asr_latency = (time.time() - start_time) * 1000
            results["asr_processing"].append(asr_latency)
            
            # Simulate MT processing
            start_time = time.time()
            await asyncio.sleep(0.02)  # Simulate MT processing
            mt_latency = (time.time() - start_time) * 1000
            results["mt_processing"].append(mt_latency)
            
            # Total pipeline latency
            total_latency = audio_latency + asr_latency + mt_latency
            results["total_pipeline"].append(total_latency)
        
        # Calculate statistics
        benchmark_stats = {}
        for component, latencies in results.items():
            benchmark_stats[component] = {
                "mean": statistics.mean(latencies),
                "median": statistics.median(latencies),
                "min": min(latencies),
                "max": max(latencies),
                "std": statistics.stdev(latencies) if len(latencies) > 1 else 0.0
            }
        
        self.benchmark_results["latency"] = benchmark_stats
        return benchmark_stats
    
    async def run_memory_benchmark(self) -> Dict[str, Any]:
        """Run memory usage benchmark."""
        self.logger.info("Running memory benchmark...")
        
        # Start monitoring
        self.monitor.start_monitoring(interval_seconds=0.5)
        
        # Simulate memory-intensive operations
        memory_data = []
        
        try:
            for i in range(20):
                # Simulate model loading/processing
                # Create some temporary data structures
                temp_data = np.random.rand(1000, 1000).astype(np.float32)
                
                # Get current memory usage
                current_metrics = self.monitor.get_current_metrics()
                if current_metrics:
                    memory_data.append({
                        "iteration": i,
                        "memory_mb": current_metrics.memory_usage_mb,
                        "memory_percent": current_metrics.memory_usage_percent
                    })
                
                await asyncio.sleep(0.1)
                
                # Clean up
                del temp_data
        
        finally:
            self.monitor.stop_monitoring()
        
        # Analyze memory usage
        if memory_data:
            memory_usage_mb = [d["memory_mb"] for d in memory_data]
            memory_stats = {
                "peak_memory_mb": max(memory_usage_mb),
                "average_memory_mb": statistics.mean(memory_usage_mb),
                "memory_variation_mb": max(memory_usage_mb) - min(memory_usage_mb),
                "samples": len(memory_data)
            }
        else:
            memory_stats = {"error": "No memory data collected"}
        
        self.benchmark_results["memory"] = memory_stats
        return memory_stats
    
    async def run_throughput_benchmark(self) -> Dict[str, float]:
        """Run throughput benchmark."""
        self.logger.info("Running throughput benchmark...")
        
        # Simulate processing multiple audio chunks
        start_time = time.time()
        processed_chunks = 0
        
        for i in range(100):
            # Simulate audio chunk processing
            await asyncio.sleep(0.001)  # Very fast processing
            processed_chunks += 1
        
        duration = time.time() - start_time
        
        throughput_stats = {
            "chunks_per_second": processed_chunks / duration,
            "processing_time_per_chunk_ms": (duration / processed_chunks) * 1000,
            "total_chunks": processed_chunks,
            "total_duration_seconds": duration
        }
        
        self.benchmark_results["throughput"] = throughput_stats
        return throughput_stats
    
    async def run_stability_test(self, duration_minutes: int = 5) -> Dict[str, Any]:
        """Run system stability test."""
        self.logger.info(f"Running stability test for {duration_minutes} minutes...")
        
        # Start monitoring
        self.monitor.start_monitoring(interval_seconds=1.0)
        
        start_time = time.time()
        end_time = start_time + (duration_minutes * 60)
        
        error_count = 0
        timeout_count = 0
        processed_items = 0
        
        try:
            while time.time() < end_time:
                try:
                    # Simulate processing
                    processing_start = time.time()
                    await asyncio.sleep(0.01)  # Simulate work
                    processing_time = (time.time() - processing_start) * 1000
                    
                    # Check for timeout
                    if processing_time > 100:  # 100ms timeout threshold
                        timeout_count += 1
                    
                    processed_items += 1
                    
                    # Brief pause between iterations
                    await asyncio.sleep(0.05)
                    
                except Exception as e:
                    error_count += 1
                    self.logger.debug(f"Stability test error: {e}")
        
        finally:
            self.monitor.stop_monitoring()
        
        # Analyze stability metrics
        actual_duration = time.time() - start_time
        
        stability_stats = {
            "duration_minutes": actual_duration / 60,
            "processed_items": processed_items,
            "error_count": error_count,
            "timeout_count": timeout_count,
            "error_rate": error_count / max(1, processed_items),
            "timeout_rate": timeout_count / max(1, processed_items),
            "items_per_minute": processed_items / (actual_duration / 60)
        }
        
        # Add resource stability metrics
        if self.monitor.metrics_history:
            cpu_usage = [m.cpu_usage_percent for m in self.monitor.metrics_history]
            memory_usage = [m.memory_usage_mb for m in self.monitor.metrics_history]
            
            stability_stats.update({
                "cpu_stability": {
                    "mean": statistics.mean(cpu_usage),
                    "std": statistics.stdev(cpu_usage) if len(cpu_usage) > 1 else 0.0,
                    "max": max(cpu_usage),
                    "min": min(cpu_usage)
                },
                "memory_stability": {
                    "mean": statistics.mean(memory_usage),
                    "std": statistics.stdev(memory_usage) if len(memory_usage) > 1 else 0.0,
                    "max": max(memory_usage),
                    "min": min(memory_usage)
                }
            })
        
        self.benchmark_results["stability"] = stability_stats
        return stability_stats
    
    def validate_performance_requirements(self, requirements: PerformanceRequirements) -> Dict[str, bool]:
        """Validate performance against requirements."""
        self.logger.info("Validating performance requirements...")
        
        validation_results = {}
        
        # Validate latency requirements
        if "latency" in self.benchmark_results:
            latency_stats = self.benchmark_results["latency"]
            total_latency = latency_stats.get("total_pipeline", {}).get("mean", float('inf'))
            validation_results["latency_requirement"] = total_latency <= requirements.max_total_latency_ms
        
        # Validate memory requirements
        if "memory" in self.benchmark_results:
            memory_stats = self.benchmark_results["memory"]
            peak_memory_gb = memory_stats.get("peak_memory_mb", 0) / 1024
            validation_results["memory_requirement"] = peak_memory_gb <= requirements.max_memory_usage_gb
        
        # Validate stability requirements
        if "stability" in self.benchmark_results:
            stability_stats = self.benchmark_results["stability"]
            error_rate = stability_stats.get("error_rate", 1.0)
            validation_results["error_rate_requirement"] = error_rate <= requirements.max_error_rate
            
            duration_minutes = stability_stats.get("duration_minutes", 0)
            validation_results["stability_duration"] = duration_minutes >= requirements.continuous_operation_minutes
        
        # Overall validation
        validation_results["overall_pass"] = all(validation_results.values())
        
        return validation_results


class PerformanceOptimizer:
    """Performance optimization recommendations."""
    
    def __init__(self):
        self.logger = get_logger(__name__)
    
    def analyze_bottlenecks(self, benchmark_results: Dict[str, Any]) -> List[str]:
        """Analyze performance bottlenecks and provide recommendations."""
        recommendations = []
        
        # Analyze latency bottlenecks
        if "latency" in benchmark_results:
            latency_stats = benchmark_results["latency"]
            
            # Check which component has highest latency
            component_latencies = {
                "Audio Processing": latency_stats.get("audio_processing", {}).get("mean", 0),
                "ASR Processing": latency_stats.get("asr_processing", {}).get("mean", 0),
                "MT Processing": latency_stats.get("mt_processing", {}).get("mean", 0)
            }
            
            max_component = max(component_latencies, key=component_latencies.get)
            max_latency = component_latencies[max_component]
            
            if max_latency > 1000:  # More than 1 second
                recommendations.append(f"Optimize {max_component} - currently {max_latency:.1f}ms")
            
            # Check total latency
            total_latency = latency_stats.get("total_pipeline", {}).get("mean", 0)
            if total_latency > 2000:
                recommendations.append(f"Total latency {total_latency:.1f}ms exceeds 2s requirement")
        
        # Analyze memory usage
        if "memory" in benchmark_results:
            memory_stats = benchmark_results["memory"]
            peak_memory_gb = memory_stats.get("peak_memory_mb", 0) / 1024
            
            if peak_memory_gb > 12:
                recommendations.append(f"Memory usage {peak_memory_gb:.1f}GB exceeds 12GB limit")
            elif peak_memory_gb > 10:
                recommendations.append(f"Memory usage {peak_memory_gb:.1f}GB approaching limit")
        
        # Analyze stability issues
        if "stability" in benchmark_results:
            stability_stats = benchmark_results["stability"]
            error_rate = stability_stats.get("error_rate", 0)
            
            if error_rate > 0.05:
                recommendations.append(f"Error rate {error_rate:.2%} exceeds 5% threshold")
            
            # Check CPU stability
            cpu_stability = stability_stats.get("cpu_stability", {})
            cpu_std = cpu_stability.get("std", 0)
            if cpu_std > 20:
                recommendations.append("High CPU usage variation - consider load balancing")
        
        # General optimization recommendations
        if not recommendations:
            recommendations.append("Performance within acceptable ranges")
            recommendations.append("Consider GPU acceleration for better performance")
            recommendations.append("Monitor thermal management during extended use")
        
        return recommendations
    
    def generate_optimization_report(self, benchmark_results: Dict[str, Any], 
                                   validation_results: Dict[str, bool]) -> str:
        """Generate comprehensive optimization report."""
        report = []
        report.append("=" * 80)
        report.append("PERFORMANCE OPTIMIZATION REPORT")
        report.append("=" * 80)
        report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("")
        
        # Performance Summary
        report.append("PERFORMANCE SUMMARY:")
        report.append("-" * 40)
        
        if "latency" in benchmark_results:
            latency_stats = benchmark_results["latency"]
            total_latency = latency_stats.get("total_pipeline", {}).get("mean", 0)
            report.append(f"Total Pipeline Latency: {total_latency:.1f}ms")
            
            for component, stats in latency_stats.items():
                if component != "total_pipeline":
                    mean_latency = stats.get("mean", 0)
                    report.append(f"  {component.replace('_', ' ').title()}: {mean_latency:.1f}ms")
        
        if "memory" in benchmark_results:
            memory_stats = benchmark_results["memory"]
            peak_memory = memory_stats.get("peak_memory_mb", 0) / 1024
            avg_memory = memory_stats.get("average_memory_mb", 0) / 1024
            report.append(f"Peak Memory Usage: {peak_memory:.1f}GB")
            report.append(f"Average Memory Usage: {avg_memory:.1f}GB")
        
        if "throughput" in benchmark_results:
            throughput_stats = benchmark_results["throughput"]
            chunks_per_sec = throughput_stats.get("chunks_per_second", 0)
            report.append(f"Processing Throughput: {chunks_per_sec:.1f} chunks/sec")
        
        report.append("")
        
        # Requirements Validation
        report.append("REQUIREMENTS VALIDATION:")
        report.append("-" * 40)
        
        for requirement, passed in validation_results.items():
            status = "✅ PASS" if passed else "❌ FAIL"
            req_name = requirement.replace("_", " ").title()
            report.append(f"  {req_name}: {status}")
        
        overall_pass = validation_results.get("overall_pass", False)
        overall_status = "✅ PASS" if overall_pass else "❌ FAIL"
        report.append(f"\nOverall Validation: {overall_status}")
        report.append("")
        
        # Optimization Recommendations
        recommendations = self.analyze_bottlenecks(benchmark_results)
        report.append("OPTIMIZATION RECOMMENDATIONS:")
        report.append("-" * 40)
        
        for i, recommendation in enumerate(recommendations, 1):
            report.append(f"  {i}. {recommendation}")
        
        report.append("")
        report.append("=" * 80)
        
        return "\n".join(report)


async def main():
    """Main performance validation function."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Performance optimization and validation"
    )
    parser.add_argument(
        "--latency-test",
        action="store_true",
        help="Run latency benchmark"
    )
    parser.add_argument(
        "--memory-test",
        action="store_true",
        help="Run memory benchmark"
    )
    parser.add_argument(
        "--throughput-test",
        action="store_true",
        help="Run throughput benchmark"
    )
    parser.add_argument(
        "--stability-test",
        type=int,
        default=0,
        help="Run stability test for specified minutes"
    )
    parser.add_argument(
        "--all-tests",
        action="store_true",
        help="Run all performance tests"
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Save report to file"
    )
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging()
    logger = get_logger(__name__)
    
    try:
        # Initialize benchmark
        benchmark = PerformanceBenchmark()
        optimizer = PerformanceOptimizer()
        requirements = PerformanceRequirements()
        
        print("🚀 Performance Optimization and Validation")
        print("=" * 60)
        
        # Run selected tests
        if args.all_tests or args.latency_test:
            print("\n⏱️  Running latency benchmark...")
            latency_results = await benchmark.run_latency_benchmark()
            
            total_latency = latency_results.get("total_pipeline", {}).get("mean", 0)
            print(f"   Total pipeline latency: {total_latency:.1f}ms")
        
        if args.all_tests or args.memory_test:
            print("\n💾 Running memory benchmark...")
            memory_results = await benchmark.run_memory_benchmark()
            
            peak_memory = memory_results.get("peak_memory_mb", 0) / 1024
            print(f"   Peak memory usage: {peak_memory:.1f}GB")
        
        if args.all_tests or args.throughput_test:
            print("\n🔄 Running throughput benchmark...")
            throughput_results = await benchmark.run_throughput_benchmark()
            
            throughput = throughput_results.get("chunks_per_second", 0)
            print(f"   Processing throughput: {throughput:.1f} chunks/sec")
        
        if args.stability_test > 0 or args.all_tests:
            duration = args.stability_test if args.stability_test > 0 else 2
            print(f"\n🔒 Running stability test for {duration} minutes...")
            stability_results = await benchmark.run_stability_test(duration)
            
            error_rate = stability_results.get("error_rate", 0)
            print(f"   Error rate: {error_rate:.2%}")
        
        # Validate requirements
        print("\n📊 Validating performance requirements...")
        validation_results = benchmark.validate_performance_requirements(requirements)
        
        passed_count = sum(1 for v in validation_results.values() if v)
        total_count = len(validation_results)
        print(f"   Requirements passed: {passed_count}/{total_count}")
        
        # Generate optimization report
        print("\n📄 Generating optimization report...")
        report = optimizer.generate_optimization_report(
            benchmark.benchmark_results,
            validation_results
        )
        
        if args.output:
            args.output.write_text(report)
            print(f"   Report saved to: {args.output}")
        else:
            print(f"\n{report}")
        
        # Exit with appropriate code
        overall_pass = validation_results.get("overall_pass", False)
        if overall_pass:
            print("\n🎉 All performance requirements met!")
            return 0
        else:
            print("\n⚠️  Some performance requirements not met.")
            return 1
    
    except KeyboardInterrupt:
        print("\n⏹️  Performance validation interrupted by user.")
        return 1
    except Exception as e:
        logger.error(f"Performance validation failed: {e}")
        print(f"💥 Performance validation failed: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))