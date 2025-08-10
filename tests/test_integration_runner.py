"""Integration and performance test runner with comprehensive reporting."""

import pytest
import time
import sys
import json
import psutil
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any
from dataclasses import dataclass, asdict


@dataclass
class TestResult:
    """Test result data structure."""
    test_name: str
    status: str  # passed, failed, skipped
    duration: float
    error_message: str = None
    performance_metrics: Dict[str, Any] = None


@dataclass
class TestSuite:
    """Test suite results."""
    name: str
    total_tests: int
    passed: int
    failed: int
    skipped: int
    duration: float
    results: List[TestResult]


@dataclass
class SystemMetrics:
    """System performance metrics during testing."""
    initial_memory_mb: float
    peak_memory_mb: float
    final_memory_mb: float
    average_cpu_percent: float
    peak_cpu_percent: float
    test_duration: float


class IntegrationTestRunner:
    """Comprehensive integration and performance test runner."""
    
    def __init__(self):
        self.start_time = None
        self.system_metrics = None
        self.test_suites: List[TestSuite] = []
        self.memory_samples = []
        self.cpu_samples = []
    
    def run_integration_tests(self) -> Dict[str, Any]:
        """Run all integration tests with comprehensive reporting."""
        print("=" * 80)
        print("INTEGRATION AND PERFORMANCE TEST SUITE")
        print("=" * 80)
        
        self.start_time = time.time()
        initial_memory = self._get_memory_usage()
        
        # Test suites to run
        test_suites = [
            {
                "name": "End-to-End Integration Tests",
                "module": "tests.test_integration_end_to_end",
                "markers": ["integration"]
            },
            {
                "name": "Performance Benchmarks",
                "module": "tests.test_performance_benchmarks",
                "markers": ["performance"]
            },
            {
                "name": "System Integration Tests",
                "module": "tests.test_system_integration",
                "markers": ["integration"]
            },
            {
                "name": "Stress Tests",
                "module": "tests.test_performance_benchmarks",
                "markers": ["stress"]
            }
        ]
        
        overall_results = {
            "start_time": datetime.now().isoformat(),
            "test_suites": [],
            "summary": {},
            "system_metrics": {},
            "recommendations": []
        }
        
        for suite_config in test_suites:
            print(f"\n{'=' * 60}")
            print(f"Running: {suite_config['name']}")
            print(f"{'=' * 60}")
            
            suite_result = self._run_test_suite(suite_config)
            self.test_suites.append(suite_result)
            overall_results["test_suites"].append(asdict(suite_result))
            
            self._print_suite_summary(suite_result)
        
        # Calculate overall metrics
        total_duration = time.time() - self.start_time
        final_memory = self._get_memory_usage()
        
        self.system_metrics = SystemMetrics(
            initial_memory_mb=initial_memory,
            peak_memory_mb=max(self.memory_samples) if self.memory_samples else initial_memory,
            final_memory_mb=final_memory,
            average_cpu_percent=sum(self.cpu_samples) / len(self.cpu_samples) if self.cpu_samples else 0,
            peak_cpu_percent=max(self.cpu_samples) if self.cpu_samples else 0,
            test_duration=total_duration
        )
        
        # Generate comprehensive report
        overall_results["system_metrics"] = asdict(self.system_metrics)
        overall_results["summary"] = self._generate_summary()
        overall_results["recommendations"] = self._generate_recommendations()
        overall_results["end_time"] = datetime.now().isoformat()
        overall_results["total_duration"] = total_duration
        
        self._print_final_report(overall_results)
        self._save_report(overall_results)
        
        return overall_results
    
    def _run_test_suite(self, suite_config: Dict[str, Any]) -> TestSuite:
        """Run a specific test suite."""
        start_time = time.time()
        
        # Build pytest command
        cmd_args = [
            suite_config["module"],
            "-v",
            "--tb=short",
            "--durations=10"
        ]
        
        # Add markers
        if suite_config.get("markers"):
            for marker in suite_config["markers"]:
                cmd_args.extend(["-m", marker])
        
        # Add performance-specific options
        if "performance" in suite_config.get("markers", []):
            cmd_args.extend([
                "--benchmark-only",
                "--benchmark-sort=mean"
            ])
        
        # Capture system metrics during test execution
        initial_memory = self._get_memory_usage()
        initial_cpu = self._get_cpu_usage()
        
        # Run tests
        try:
            exit_code = pytest.main(cmd_args)
            status = "passed" if exit_code == 0 else "failed"
        except Exception as e:
            print(f"Error running test suite: {e}")
            status = "failed"
            exit_code = 1
        
        # Capture final metrics
        final_memory = self._get_memory_usage()
        final_cpu = self._get_cpu_usage()
        
        self.memory_samples.extend([initial_memory, final_memory])
        self.cpu_samples.extend([initial_cpu, final_cpu])
        
        duration = time.time() - start_time
        
        # Parse results (simplified - in real implementation would parse pytest output)
        suite_result = TestSuite(
            name=suite_config["name"],
            total_tests=0,  # Would be parsed from pytest output
            passed=0,
            failed=0,
            skipped=0,
            duration=duration,
            results=[]
        )
        
        return suite_result
    
    def _get_memory_usage(self) -> float:
        """Get current memory usage in MB."""
        try:
            process = psutil.Process()
            return process.memory_info().rss / 1024 / 1024
        except:
            return 0.0
    
    def _get_cpu_usage(self) -> float:
        """Get current CPU usage percentage."""
        try:
            return psutil.cpu_percent(interval=0.1)
        except:
            return 0.0
    
    def _generate_summary(self) -> Dict[str, Any]:
        """Generate overall test summary."""
        total_tests = sum(suite.total_tests for suite in self.test_suites)
        total_passed = sum(suite.passed for suite in self.test_suites)
        total_failed = sum(suite.failed for suite in self.test_suites)
        total_skipped = sum(suite.skipped for suite in self.test_suites)
        total_duration = sum(suite.duration for suite in self.test_suites)
        
        return {
            "total_tests": total_tests,
            "total_passed": total_passed,
            "total_failed": total_failed,
            "total_skipped": total_skipped,
            "success_rate": total_passed / total_tests if total_tests > 0 else 0,
            "total_duration": total_duration,
            "average_test_duration": total_duration / total_tests if total_tests > 0 else 0
        }
    
    def _generate_recommendations(self) -> List[str]:
        """Generate recommendations based on test results."""
        recommendations = []
        
        if not self.system_metrics:
            return recommendations
        
        # Memory recommendations
        memory_increase = self.system_metrics.final_memory_mb - self.system_metrics.initial_memory_mb
        if memory_increase > 100:
            recommendations.append(
                f"High memory usage increase detected ({memory_increase:.1f} MB). "
                "Consider optimizing memory management or increasing available RAM."
            )
        
        if self.system_metrics.peak_memory_mb > 8000:  # 8GB
            recommendations.append(
                f"Peak memory usage was high ({self.system_metrics.peak_memory_mb:.1f} MB). "
                "Monitor memory usage in production environments."
            )
        
        # CPU recommendations
        if self.system_metrics.peak_cpu_percent > 90:
            recommendations.append(
                f"High CPU usage detected ({self.system_metrics.peak_cpu_percent:.1f}%). "
                "Consider optimizing processing algorithms or scaling hardware."
            )
        
        # Performance recommendations
        if self.system_metrics.test_duration > 600:  # 10 minutes
            recommendations.append(
                f"Test suite took {self.system_metrics.test_duration:.1f} seconds. "
                "Consider parallelizing tests or optimizing test setup."
            )
        
        # Test failure recommendations
        summary = self._generate_summary()
        if summary["success_rate"] < 0.95:
            recommendations.append(
                f"Test success rate is {summary['success_rate']:.1%}. "
                "Review failed tests and improve system reliability."
            )
        
        return recommendations
    
    def _print_suite_summary(self, suite: TestSuite):
        """Print summary for a test suite."""
        print(f"\nSuite: {suite.name}")
        print(f"Duration: {suite.duration:.2f}s")
        print(f"Tests: {suite.total_tests} total, {suite.passed} passed, "
              f"{suite.failed} failed, {suite.skipped} skipped")
        
        if suite.total_tests > 0:
            success_rate = suite.passed / suite.total_tests
            print(f"Success Rate: {success_rate:.1%}")
    
    def _print_final_report(self, results: Dict[str, Any]):
        """Print comprehensive final report."""
        print("\n" + "=" * 80)
        print("FINAL TEST REPORT")
        print("=" * 80)
        
        summary = results["summary"]
        metrics = results["system_metrics"]
        
        print(f"\nOVERALL SUMMARY:")
        print(f"  Total Tests: {summary['total_tests']}")
        print(f"  Passed: {summary['total_passed']}")
        print(f"  Failed: {summary['total_failed']}")
        print(f"  Skipped: {summary['total_skipped']}")
        print(f"  Success Rate: {summary['success_rate']:.1%}")
        print(f"  Total Duration: {summary['total_duration']:.2f}s")
        
        print(f"\nSYSTEM PERFORMANCE:")
        print(f"  Initial Memory: {metrics['initial_memory_mb']:.1f} MB")
        print(f"  Peak Memory: {metrics['peak_memory_mb']:.1f} MB")
        print(f"  Final Memory: {metrics['final_memory_mb']:.1f} MB")
        print(f"  Memory Increase: {metrics['final_memory_mb'] - metrics['initial_memory_mb']:.1f} MB")
        print(f"  Average CPU: {metrics['average_cpu_percent']:.1f}%")
        print(f"  Peak CPU: {metrics['peak_cpu_percent']:.1f}%")
        
        if results["recommendations"]:
            print(f"\nRECOMMENDATIONS:")
            for i, rec in enumerate(results["recommendations"], 1):
                print(f"  {i}. {rec}")
        
        print("\n" + "=" * 80)
    
    def _save_report(self, results: Dict[str, Any]):
        """Save detailed report to file."""
        report_file = Path("test_results") / f"integration_test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        report_file.parent.mkdir(exist_ok=True)
        
        with open(report_file, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        
        print(f"\nDetailed report saved to: {report_file}")


def run_integration_tests():
    """Main entry point for running integration tests."""
    runner = IntegrationTestRunner()
    results = runner.run_integration_tests()
    
    # Return appropriate exit code
    summary = results["summary"]
    if summary["total_failed"] > 0:
        return 1
    elif summary["total_tests"] == 0:
        print("Warning: No tests were run")
        return 2
    else:
        return 0


if __name__ == "__main__":
    exit_code = run_integration_tests()
    sys.exit(exit_code)