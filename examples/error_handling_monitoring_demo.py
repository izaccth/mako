#!/usr/bin/env python3
"""
Demo script showing error handling and monitoring integration.

This script demonstrates how the error handling and monitoring systems
work together to provide comprehensive system observability.
"""

import time
import random
from pathlib import Path
from contextlib import contextmanager

# Import our error handling and monitoring systems
from src.config.error_handling import (
    ErrorRecoveryManager,
    ModelLoadingError,
    AudioInputError,
    ProcessingTimeoutError,
    get_error_manager
)
from src.config.monitoring import (
    MonitoringManager,
    get_monitoring_manager
)
from src.config.logging_config import setup_logging, get_logger


class DemoComponent:
    """Demo component that simulates ASR/MT operations with errors."""
    
    def __init__(self, name: str, error_rate: float = 0.1):
        """
        Initialize demo component.
        
        Args:
            name: Component name
            error_rate: Probability of errors (0.0 to 1.0)
        """
        self.name = name
        self.error_rate = error_rate
        self.logger = get_logger(f"demo.{name}")
        self.monitoring = get_monitoring_manager()
        self.error_manager = get_error_manager()
        
        # Register with monitoring
        self.monitoring.register_component(name)
    
    def process_operation(self, operation: str, data: str) -> str:
        """
        Simulate processing operation with potential errors.
        
        Args:
            operation: Operation name
            data: Input data
            
        Returns:
            Processed result
            
        Raises:
            Various errors based on simulation
        """
        # Use monitoring context manager to measure performance
        with self.monitoring.measure_operation(operation, self.name, input_size=len(data)):
            # Simulate processing time
            processing_time = random.uniform(0.1, 2.0)
            time.sleep(processing_time)
            
            # Simulate errors
            if random.random() < self.error_rate:
                error_type = random.choice(['model', 'audio', 'timeout'])
                
                if error_type == 'model':
                    raise ModelLoadingError(f"Failed to load model for {operation}", model_name="demo_model")
                elif error_type == 'audio':
                    raise AudioInputError(f"Audio input failed during {operation}", device_id="demo_device")
                else:
                    raise ProcessingTimeoutError(
                        f"Operation {operation} timed out",
                        timeout_ms=1000,
                        actual_ms=int(processing_time * 1000)
                    )
            
            # Successful processing
            result = f"Processed '{data}' via {operation}"
            self.logger.info(f"Successfully completed {operation}")
            return result
    
    def safe_process_operation(self, operation: str, data: str) -> str:
        """
        Process operation with error handling.
        
        Args:
            operation: Operation name
            data: Input data
            
        Returns:
            Processed result or fallback result
        """
        try:
            return self.process_operation(operation, data)
        except Exception as e:
            # Use error manager to handle the error
            recovery_result = self.error_manager.handle_error(e, self.name, 
                                                            operation=operation, 
                                                            input_data=data)
            
            if recovery_result:
                self.logger.info(f"Error recovery successful for {operation}")
                return f"Recovered result for '{data}'"
            else:
                self.logger.warning(f"Error recovery failed for {operation}, using fallback")
                return f"Fallback result for '{data}'"


def run_demo():
    """Run the error handling and monitoring demo."""
    print("🚀 Starting Error Handling and Monitoring Demo")
    print("=" * 60)
    
    # Setup logging and monitoring
    log_dir = Path("demo_logs")
    setup_logging(log_dir=log_dir, log_level="INFO", structured_logging=True)
    monitoring = get_monitoring_manager()
    monitoring.start()
    
    logger = get_logger("demo")
    logger.info("Demo started")
    
    # Create demo components
    asr_component = DemoComponent("asr_backend", error_rate=0.2)
    mt_component = DemoComponent("mt_backend", error_rate=0.15)
    
    # Simulate operations
    test_data = [
        "Hello world",
        "How are you today?",
        "This is a test message",
        "Error handling demo",
        "Monitoring system test"
    ]
    
    print("\n📊 Running operations with error handling...")
    
    for i, data in enumerate(test_data, 1):
        print(f"\n--- Operation {i}: Processing '{data}' ---")
        
        # ASR processing
        try:
            asr_result = asr_component.safe_process_operation("transcribe", data)
            print(f"✅ ASR: {asr_result}")
        except Exception as e:
            print(f"❌ ASR failed: {e}")
        
        # MT processing
        try:
            mt_result = mt_component.safe_process_operation("translate", data)
            print(f"✅ MT: {mt_result}")
        except Exception as e:
            print(f"❌ MT failed: {e}")
        
        # Small delay between operations
        time.sleep(0.1)
    
    # Generate health report
    print("\n📈 Generating Health Report...")
    health_report = monitoring.get_health_report()
    
    print(f"\n🏥 System Health Summary:")
    print(f"Timestamp: {health_report['timestamp']}")
    
    # Component health
    print(f"\n🔧 Component Health:")
    for comp_name, health in health_report['component_health'].items():
        status_emoji = {"healthy": "✅", "degraded": "⚠️", "unhealthy": "❌"}.get(health['status'], "❓")
        print(f"  {status_emoji} {comp_name}: {health['status']} (errors: {health['error_count']})")
    
    # Performance stats
    print(f"\n⚡ Performance Statistics:")
    for comp_name, stats in health_report['performance_stats'].items():
        if stats['total_operations'] > 0:
            success_rate = (stats['success_count'] / stats['total_operations']) * 100
            print(f"  📊 {comp_name}:")
            print(f"    - Operations: {stats['total_operations']}")
            print(f"    - Success rate: {success_rate:.1f}%")
            print(f"    - Avg duration: {stats['avg_duration_ms']:.1f}ms")
    
    # Issues
    if health_report['issues']:
        print(f"\n⚠️  Issues Detected:")
        for issue in health_report['issues']:
            print(f"  - {issue}")
    else:
        print(f"\n✅ No issues detected")
    
    # Error statistics
    error_manager = get_error_manager()
    error_stats = error_manager.get_error_statistics()
    
    if error_stats:
        print(f"\n🚨 Error Statistics:")
        print(f"  Total errors: {error_stats['total_errors']}")
        print(f"  Recent errors (1h): {error_stats['recent_errors']}")
        
        if error_stats['by_category']:
            print(f"  By category:")
            for category, count in error_stats['by_category'].items():
                print(f"    - {category}: {count}")
    
    # Export debug data
    debug_file = log_dir / "demo_debug_export.json"
    monitoring.debug_toolkit.export_debug_data(debug_file)
    print(f"\n💾 Debug data exported to: {debug_file}")
    
    # Cleanup
    monitoring.stop()
    logger.info("Demo completed")
    
    print(f"\n🎉 Demo completed! Check logs in: {log_dir}")
    print("=" * 60)


if __name__ == "__main__":
    run_demo()