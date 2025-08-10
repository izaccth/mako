"""Performance benchmarks and stress tests for the interpretation system."""

import pytest
import asyncio
import time
import numpy as np
import psutil
import threading
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
from typing import List, Dict, Any

from src.processing_pipeline import ProcessingPipeline, PipelineConfig
from src.app_orchestrator import ApplicationOrchestrator
from src.audio.data_models import AudioChunk, ASRResult, TranslationResult


@pytest.mark.performance
class TestLatencyBenchmarks:
    """Test latency requirements and performance benchmarks."""
    
    @pytest.fixture
    def performance_config(self):
        """Configuration optimized for performance testing."""
        return PipelineConfig(
            max_concurrent_processing=5,
            audio_chunk_timeout_ms=1000,
            asr_timeout_ms=1500,
            mt_timeout_ms=500,
            min_confidence_threshold=0.5,
            enable_batch_processing=False,
            enable_result_caching=True,
            cache_size=200,
            retry_attempts=1  # Minimal retries for performance testing
        )
    
    @pytest.fixture
    def fast_mock_components(self):
        """Mock components optimized for speed testing."""
        # Mock audio processor
        audio_processor = Mock()
        audio_processor.start_capture.return_value = True
        audio_processor.stop_capture.return_value = None
        audio_processor.get_health_status.return_value = {"status": "healthy"}
        
        # Mock ASR backend with controlled timing
        asr_backend = Mock()
        asr_backend.is_model_loaded.return_value = True
        asr_backend.get_supported_languages.return_value = ["th", "en"]
        asr_backend.get_health_status.return_value = {"status": "healthy"}
        
        def fast_asr_transcribe(audio_chunk):
            # Simulate fast ASR (target: 800ms)
            time.sleep(0.8)
            return ASRResult(
                text="สวัสดีครับ",
                confidence=0.95,
                language="th",
                processing_time_ms=800,
                model_used="pythaiASR",
                alternatives=[],
                timestamp=datetime.now()
            )
        
        asr_backend.transcribe.side_effect = fast_asr_transcribe
        
        # Mock MT backend with controlled timing
        mt_backend = Mock()
        mt_backend.is_model_loaded.return_value = True
        mt_backend.get_supported_pairs.return_value = [("th", "en"), ("en", "th")]
        mt_backend.get_health_status.return_value = {"status": "healthy"}
        
        def fast_mt_translate(asr_result):
            # Simulate fast MT (target: 300ms)
            time.sleep(0.3)
            return TranslationResult(
                source_text=asr_result.text,
                target_text="Hello sir",
                source_lang="th",
                target_lang="en",
                confidence=0.92,
                processing_time_ms=300,
                model_used="marianmt_opus",
                alternatives=[],
                timestamp=datetime.now()
            )
        
        mt_backend.translate_from_asr.side_effect = fast_mt_translate
        
        return {
            "audio_processor": audio_processor,
            "asr_backend": asr_backend,
            "mt_backend": mt_backend
        }
    
    @pytest.mark.asyncio
    async def test_end_to_end_latency_requirement(self, performance_config, fast_mock_components):
        """Test that end-to-end latency meets requirement (<2000ms)."""
        pipeline = ProcessingPipeline(
            audio_processor=fast_mock_components["audio_processor"],
            asr_backend=fast_mock_components["asr_backend"],
            mt_backend=fast_mock_components["mt_backend"],
            config=performance_config
        )
        
        results = []
        pipeline.add_result_callback(lambda result: results.append(result))
        
        # Test multiple chunks to get reliable measurements
        num_tests = 50
        latencies = []
        
        for i in range(num_tests):
            audio_chunk = AudioChunk(
                data=np.random.rand(1600).astype(np.float32),
                sample_rate=16000,
                timestamp=datetime.now().timestamp(),
                duration_ms=100,
                is_speech=True,
                audio_level=0.6
            )
            
            start_time = time.time()
            await pipeline._process_audio_chunk(audio_chunk)
            end_time = time.time()
            
            latency_ms = (end_time - start_time) * 1000
            latencies.append(latency_ms)
        
        # Analyze latency statistics
        avg_latency = np.mean(latencies)
        p95_latency = np.percentile(latencies, 95)
        p99_latency = np.percentile(latencies, 99)
        max_latency = np.max(latencies)
        
        print(f"Latency Statistics:")
        print(f"  Average: {avg_latency:.1f}ms")
        print(f"  95th percentile: {p95_latency:.1f}ms")
        print(f"  99th percentile: {p99_latency:.1f}ms")
        print(f"  Maximum: {max_latency:.1f}ms")
        
        # Verify requirements
        assert avg_latency < 2000, f"Average latency too high: {avg_latency:.1f}ms"
        assert p95_latency < 2500, f"95th percentile latency too high: {p95_latency:.1f}ms"
        assert p99_latency < 3000, f"99th percentile latency too high: {p99_latency:.1f}ms"
        
        # Verify all processing was successful
        successful_results = [r for r in results if r.success]
        success_rate = len(successful_results) / len(results)
        assert success_rate >= 0.95, f"Success rate too low: {success_rate}"
    
    @pytest.mark.asyncio
    async def test_asr_latency_requirement(self, fast_mock_components):
        """Test that ASR latency meets requirement (<1500ms)."""
        asr_backend = fast_mock_components["asr_backend"]
        
        # Test ASR latency directly
        num_tests = 30
        asr_latencies = []
        
        for i in range(num_tests):
            audio_chunk = AudioChunk(
                data=np.random.rand(1600).astype(np.float32),
                sample_rate=16000,
                timestamp=datetime.now().timestamp(),
                duration_ms=100,
                is_speech=True,
                audio_level=0.6
            )
            
            start_time = time.time()
            result = asr_backend.transcribe(audio_chunk)
            end_time = time.time()
            
            latency_ms = (end_time - start_time) * 1000
            asr_latencies.append(latency_ms)
            
            assert result is not None
            assert result.text.strip() != ""
        
        avg_asr_latency = np.mean(asr_latencies)
        max_asr_latency = np.max(asr_latencies)
        
        print(f"ASR Latency Statistics:")
        print(f"  Average: {avg_asr_latency:.1f}ms")
        print(f"  Maximum: {max_asr_latency:.1f}ms")
        
        assert avg_asr_latency < 1500, f"Average ASR latency too high: {avg_asr_latency:.1f}ms"
        assert max_asr_latency < 2000, f"Maximum ASR latency too high: {max_asr_latency:.1f}ms"
    
    @pytest.mark.asyncio
    async def test_mt_latency_requirement(self, fast_mock_components):
        """Test that MT latency meets requirement (<500ms)."""
        mt_backend = fast_mock_components["mt_backend"]
        
        # Test MT latency directly
        num_tests = 30
        mt_latencies = []
        
        for i in range(num_tests):
            asr_result = ASRResult(
                text="สวัสดีครับ",
                confidence=0.95,
                language="th",
                processing_time_ms=800,
                model_used="test_asr",
                alternatives=[],
                timestamp=datetime.now()
            )
            
            start_time = time.time()
            result = mt_backend.translate_from_asr(asr_result)
            end_time = time.time()
            
            latency_ms = (end_time - start_time) * 1000
            mt_latencies.append(latency_ms)
            
            assert result is not None
            assert result.target_text.strip() != ""
        
        avg_mt_latency = np.mean(mt_latencies)
        max_mt_latency = np.max(mt_latencies)
        
        print(f"MT Latency Statistics:")
        print(f"  Average: {avg_mt_latency:.1f}ms")
        print(f"  Maximum: {max_mt_latency:.1f}ms")
        
        assert avg_mt_latency < 500, f"Average MT latency too high: {avg_mt_latency:.1f}ms"
        assert max_mt_latency < 800, f"Maximum MT latency too high: {max_mt_latency:.1f}ms"
    
    @pytest.mark.asyncio
    async def test_throughput_under_concurrent_load(self, performance_config, fast_mock_components):
        """Test system throughput under concurrent processing load."""
        pipeline = ProcessingPipeline(
            audio_processor=fast_mock_components["audio_processor"],
            asr_backend=fast_mock_components["asr_backend"],
            mt_backend=fast_mock_components["mt_backend"],
            config=performance_config
        )
        
        results = []
        pipeline.add_result_callback(lambda result: results.append(result))
        
        # Test concurrent processing
        num_concurrent = 20
        num_batches = 5
        
        total_start_time = time.time()
        
        for batch in range(num_batches):
            tasks = []
            batch_start_time = time.time()
            
            for i in range(num_concurrent):
                audio_chunk = AudioChunk(
                    data=np.random.rand(1600).astype(np.float32),
                    sample_rate=16000,
                    timestamp=datetime.now().timestamp(),
                    duration_ms=100,
                    is_speech=True,
                    audio_level=0.6
                )
                
                task = asyncio.create_task(pipeline._process_audio_chunk(audio_chunk))
                tasks.append(task)
            
            await asyncio.gather(*tasks)
            
            batch_time = time.time() - batch_start_time
            batch_throughput = num_concurrent / batch_time
            
            print(f"Batch {batch + 1} throughput: {batch_throughput:.2f} translations/second")
            
            # Each batch should process faster than sequential processing
            expected_sequential_time = num_concurrent * 1.1  # ~1.1s per translation
            assert batch_time < expected_sequential_time * 0.4, f"Batch {batch + 1} too slow: {batch_time:.2f}s"
        
        total_time = time.time() - total_start_time
        total_translations = num_concurrent * num_batches
        overall_throughput = total_translations / total_time
        
        print(f"Overall throughput: {overall_throughput:.2f} translations/second")
        print(f"Total translations: {total_translations}")
        print(f"Total time: {total_time:.2f}s")
        
        # Verify throughput meets minimum requirement
        assert overall_throughput >= 5.0, f"Overall throughput too low: {overall_throughput:.2f} translations/second"
        
        # Verify all translations were successful
        successful_results = [r for r in results if r.success]
        success_rate = len(successful_results) / len(results)
        assert success_rate >= 0.95, f"Success rate under load too low: {success_rate}"


@pytest.mark.stress
class TestResourceUsageAndStress:
    """Test resource usage limits and stress scenarios."""
    
    @pytest.fixture
    def resource_monitoring_config(self):
        """Configuration for resource monitoring tests."""
        return PipelineConfig(
            max_concurrent_processing=10,
            audio_chunk_timeout_ms=2000,
            asr_timeout_ms=2000,
            mt_timeout_ms=1000,
            min_confidence_threshold=0.3,
            enable_batch_processing=True,
            batch_size=5,
            enable_result_caching=True,
            cache_size=500,
            retry_attempts=2
        )
    
    @pytest.fixture
    def variable_load_components(self):
        """Mock components with variable processing times to simulate load."""
        audio_processor = Mock()
        audio_processor.start_capture.return_value = True
        audio_processor.stop_capture.return_value = None
        audio_processor.get_health_status.return_value = {"status": "healthy"}
        
        # ASR with variable timing
        asr_backend = Mock()
        asr_backend.is_model_loaded.return_value = True
        asr_backend.get_supported_languages.return_value = ["th", "en"]
        asr_backend.get_health_status.return_value = {"status": "healthy"}
        
        def variable_asr_transcribe(audio_chunk):
            # Variable processing time (500-1500ms)
            processing_time = 0.5 + np.random.uniform(0, 1.0)
            time.sleep(processing_time)
            
            return ASRResult(
                text="สวัสดีครับ",
                confidence=0.8 + np.random.uniform(-0.2, 0.15),
                language="th",
                processing_time_ms=int(processing_time * 1000),
                model_used="pythaiASR",
                alternatives=[],
                timestamp=datetime.now()
            )
        
        asr_backend.transcribe.side_effect = variable_asr_transcribe
        
        # MT with variable timing
        mt_backend = Mock()
        mt_backend.is_model_loaded.return_value = True
        mt_backend.get_supported_pairs.return_value = [("th", "en"), ("en", "th")]
        mt_backend.get_health_status.return_value = {"status": "healthy"}
        
        def variable_mt_translate(asr_result):
            # Variable processing time (200-800ms)
            processing_time = 0.2 + np.random.uniform(0, 0.6)
            time.sleep(processing_time)
            
            return TranslationResult(
                source_text=asr_result.text,
                target_text="Hello sir",
                source_lang="th",
                target_lang="en",
                confidence=0.85 + np.random.uniform(-0.1, 0.1),
                processing_time_ms=int(processing_time * 1000),
                model_used="marianmt_opus",
                alternatives=[],
                timestamp=datetime.now()
            )
        
        mt_backend.translate_from_asr.side_effect = variable_mt_translate
        
        return {
            "audio_processor": audio_processor,
            "asr_backend": asr_backend,
            "mt_backend": mt_backend
        }
    
    def get_memory_usage_mb(self):
        """Get current memory usage in MB."""
        process = psutil.Process()
        return process.memory_info().rss / 1024 / 1024
    
    def get_cpu_usage_percent(self):
        """Get current CPU usage percentage."""
        return psutil.cpu_percent(interval=0.1)
    
    @pytest.mark.asyncio
    async def test_memory_usage_under_continuous_load(
        self, 
        resource_monitoring_config, 
        variable_load_components
    ):
        """Test memory usage stays within limits under continuous load."""
        pipeline = ProcessingPipeline(
            audio_processor=variable_load_components["audio_processor"],
            asr_backend=variable_load_components["asr_backend"],
            mt_backend=variable_load_components["mt_backend"],
            config=resource_monitoring_config
        )
        
        results = []
        pipeline.add_result_callback(lambda result: results.append(result))
        
        # Monitor memory usage
        memory_samples = []
        initial_memory = self.get_memory_usage_mb()
        
        # Run continuous processing for 30 seconds
        test_duration = 30.0
        start_time = time.time()
        
        # Create processing tasks
        processing_tasks = []
        
        async def continuous_processing():
            chunk_count = 0
            while time.time() - start_time < test_duration:
                audio_chunk = AudioChunk(
                    data=np.random.rand(1600).astype(np.float32),
                    sample_rate=16000,
                    timestamp=datetime.now().timestamp(),
                    duration_ms=100,
                    is_speech=True,
                    audio_level=0.6
                )
                
                # Don't await to maintain continuous load
                task = asyncio.create_task(pipeline._process_audio_chunk(audio_chunk))
                processing_tasks.append(task)
                chunk_count += 1
                
                # Sample memory every 100 chunks
                if chunk_count % 100 == 0:
                    current_memory = self.get_memory_usage_mb()
                    memory_samples.append(current_memory)
                    print(f"Memory usage after {chunk_count} chunks: {current_memory:.1f} MB")
                
                await asyncio.sleep(0.01)  # Small delay to prevent overwhelming
        
        # Start continuous processing
        await continuous_processing()
        
        # Wait for remaining tasks to complete
        if processing_tasks:
            await asyncio.gather(*processing_tasks, return_exceptions=True)
        
        final_memory = self.get_memory_usage_mb()
        memory_increase = final_memory - initial_memory
        max_memory = max(memory_samples) if memory_samples else final_memory
        
        print(f"Memory Usage Analysis:")
        print(f"  Initial: {initial_memory:.1f} MB")
        print(f"  Final: {final_memory:.1f} MB")
        print(f"  Maximum: {max_memory:.1f} MB")
        print(f"  Increase: {memory_increase:.1f} MB")
        print(f"  Total chunks processed: {len(processing_tasks)}")
        
        # Verify memory usage requirements
        # Memory increase should be reasonable (< 500MB for continuous processing)
        assert memory_increase < 500, f"Memory increase too high: {memory_increase:.1f} MB"
        
        # Maximum memory should not exceed system limits (assume 12GB limit)
        assert max_memory < 12000, f"Maximum memory usage too high: {max_memory:.1f} MB"
        
        # Verify processing was successful
        successful_results = [r for r in results if r.success]
        if results:
            success_rate = len(successful_results) / len(results)
            assert success_rate >= 0.8, f"Success rate under continuous load too low: {success_rate}"
    
    @pytest.mark.asyncio
    async def test_cpu_usage_under_high_concurrency(
        self, 
        resource_monitoring_config, 
        variable_load_components
    ):
        """Test CPU usage stays within limits under high concurrency."""
        # Increase concurrency for CPU stress test
        stress_config = resource_monitoring_config
        stress_config.max_concurrent_processing = 20
        
        pipeline = ProcessingPipeline(
            audio_processor=variable_load_components["audio_processor"],
            asr_backend=variable_load_components["asr_backend"],
            mt_backend=variable_load_components["mt_backend"],
            config=stress_config
        )
        
        results = []
        pipeline.add_result_callback(lambda result: results.append(result))
        
        # Monitor CPU usage
        cpu_samples = []
        
        # Create high concurrency load
        num_concurrent_batches = 10
        batch_size = 50
        
        for batch in range(num_concurrent_batches):
            batch_start_time = time.time()
            initial_cpu = self.get_cpu_usage_percent()
            
            # Create concurrent tasks
            tasks = []
            for i in range(batch_size):
                audio_chunk = AudioChunk(
                    data=np.random.rand(1600).astype(np.float32),
                    sample_rate=16000,
                    timestamp=datetime.now().timestamp(),
                    duration_ms=100,
                    is_speech=True,
                    audio_level=0.6
                )
                
                task = asyncio.create_task(pipeline._process_audio_chunk(audio_chunk))
                tasks.append(task)
            
            # Wait for batch completion
            await asyncio.gather(*tasks, return_exceptions=True)
            
            batch_time = time.time() - batch_start_time
            final_cpu = self.get_cpu_usage_percent()
            cpu_samples.append(final_cpu)
            
            print(f"Batch {batch + 1}: {batch_time:.2f}s, CPU: {final_cpu:.1f}%")
        
        avg_cpu = np.mean(cpu_samples)
        max_cpu = np.max(cpu_samples)
        
        print(f"CPU Usage Analysis:")
        print(f"  Average: {avg_cpu:.1f}%")
        print(f"  Maximum: {max_cpu:.1f}%")
        print(f"  Total batches: {num_concurrent_batches}")
        print(f"  Total chunks: {num_concurrent_batches * batch_size}")
        
        # Verify CPU usage requirements
        # Average CPU should be reasonable (< 80% for sustained load)
        assert avg_cpu < 80, f"Average CPU usage too high: {avg_cpu:.1f}%"
        
        # Maximum CPU can spike but shouldn't stay at 100%
        assert max_cpu < 95, f"Maximum CPU usage too high: {max_cpu:.1f}%"
        
        # Verify processing was successful under high CPU load
        successful_results = [r for r in results if r.success]
        if results:
            success_rate = len(successful_results) / len(results)
            assert success_rate >= 0.75, f"Success rate under high CPU load too low: {success_rate}"
    
    @pytest.mark.asyncio
    async def test_system_stability_under_extended_operation(
        self, 
        resource_monitoring_config, 
        variable_load_components
    ):
        """Test system stability during extended operation (5+ minutes)."""
        pipeline = ProcessingPipeline(
            audio_processor=variable_load_components["audio_processor"],
            asr_backend=variable_load_components["asr_backend"],
            mt_backend=variable_load_components["mt_backend"],
            config=resource_monitoring_config
        )
        
        results = []
        errors = []
        pipeline.add_result_callback(lambda result: results.append(result))
        pipeline.add_error_callback(lambda error_type, error: errors.append((error_type, error)))
        
        # Extended operation test (5 minutes)
        test_duration = 300.0  # 5 minutes
        start_time = time.time()
        
        # Track metrics over time
        metrics_samples = []
        memory_samples = []
        
        chunk_count = 0
        
        while time.time() - start_time < test_duration:
            # Process chunks in small batches
            batch_tasks = []
            
            for _ in range(5):  # Process 5 chunks per batch
                audio_chunk = AudioChunk(
                    data=np.random.rand(1600).astype(np.float32),
                    sample_rate=16000,
                    timestamp=datetime.now().timestamp(),
                    duration_ms=100,
                    is_speech=True,
                    audio_level=0.6
                )
                
                task = asyncio.create_task(pipeline._process_audio_chunk(audio_chunk))
                batch_tasks.append(task)
                chunk_count += 1
            
            # Wait for batch completion
            await asyncio.gather(*batch_tasks, return_exceptions=True)
            
            # Sample metrics every 30 seconds
            elapsed_time = time.time() - start_time
            if chunk_count % 150 == 0:  # Approximately every 30 seconds
                current_memory = self.get_memory_usage_mb()
                memory_samples.append((elapsed_time, current_memory))
                
                # Calculate current success rate
                current_successful = len([r for r in results if r.success])
                current_success_rate = current_successful / len(results) if results else 0
                
                metrics_samples.append({
                    "elapsed_time": elapsed_time,
                    "total_chunks": chunk_count,
                    "total_results": len(results),
                    "success_rate": current_success_rate,
                    "memory_mb": current_memory,
                    "error_count": len(errors)
                })
                
                print(f"Extended test progress: {elapsed_time:.0f}s, "
                      f"chunks: {chunk_count}, "
                      f"success rate: {current_success_rate:.3f}, "
                      f"memory: {current_memory:.1f} MB")
            
            # Small delay between batches
            await asyncio.sleep(0.1)
        
        total_time = time.time() - start_time
        
        # Analyze stability metrics
        final_success_rate = len([r for r in results if r.success]) / len(results) if results else 0
        
        # Check memory stability (no significant leaks)
        if len(memory_samples) >= 2:
            initial_memory = memory_samples[0][1]
            final_memory = memory_samples[-1][1]
            memory_growth_rate = (final_memory - initial_memory) / total_time  # MB per second
        else:
            memory_growth_rate = 0
        
        print(f"Extended Operation Analysis:")
        print(f"  Duration: {total_time:.1f}s")
        print(f"  Total chunks processed: {chunk_count}")
        print(f"  Total results: {len(results)}")
        print(f"  Final success rate: {final_success_rate:.3f}")
        print(f"  Total errors: {len(errors)}")
        print(f"  Memory growth rate: {memory_growth_rate:.2f} MB/s")
        
        # Verify stability requirements
        assert final_success_rate >= 0.8, f"Final success rate too low: {final_success_rate}"
        assert memory_growth_rate < 1.0, f"Memory growth rate too high: {memory_growth_rate:.2f} MB/s"
        assert len(errors) < chunk_count * 0.1, f"Too many errors: {len(errors)}"
        
        # Verify consistent performance over time
        if len(metrics_samples) >= 3:
            early_success_rate = metrics_samples[1]["success_rate"]
            late_success_rate = metrics_samples[-1]["success_rate"]
            success_rate_degradation = early_success_rate - late_success_rate
            
            assert success_rate_degradation < 0.1, f"Success rate degraded too much: {success_rate_degradation:.3f}"
    
    @pytest.mark.asyncio
    async def test_error_recovery_under_stress(
        self, 
        resource_monitoring_config, 
        variable_load_components
    ):
        """Test error recovery mechanisms under stress conditions."""
        # Modify components to introduce controlled failures
        asr_backend = variable_load_components["asr_backend"]
        mt_backend = variable_load_components["mt_backend"]
        
        # Introduce failures in 10% of requests
        failure_rate = 0.1
        call_counts = {"asr": 0, "mt": 0}
        
        original_asr = asr_backend.transcribe.side_effect
        original_mt = mt_backend.translate_from_asr.side_effect
        
        def asr_with_failures(audio_chunk):
            call_counts["asr"] += 1
            if np.random.random() < failure_rate:
                raise Exception(f"Simulated ASR failure #{call_counts['asr']}")
            return original_asr(audio_chunk)
        
        def mt_with_failures(asr_result):
            call_counts["mt"] += 1
            if np.random.random() < failure_rate:
                raise Exception(f"Simulated MT failure #{call_counts['mt']}")
            return original_mt(asr_result)
        
        asr_backend.transcribe.side_effect = asr_with_failures
        mt_backend.translate_from_asr.side_effect = mt_with_failures
        
        # Increase retry attempts for stress test
        stress_config = resource_monitoring_config
        stress_config.retry_attempts = 3
        
        pipeline = ProcessingPipeline(
            audio_processor=variable_load_components["audio_processor"],
            asr_backend=asr_backend,
            mt_backend=mt_backend,
            config=stress_config
        )
        
        results = []
        errors = []
        pipeline.add_result_callback(lambda result: results.append(result))
        pipeline.add_error_callback(lambda error_type, error: errors.append((error_type, error)))
        
        # Process many chunks with failures
        num_chunks = 200
        
        tasks = []
        for i in range(num_chunks):
            audio_chunk = AudioChunk(
                data=np.random.rand(1600).astype(np.float32),
                sample_rate=16000,
                timestamp=datetime.now().timestamp(),
                duration_ms=100,
                is_speech=True,
                audio_level=0.6
            )
            
            task = asyncio.create_task(pipeline._process_audio_chunk(audio_chunk))
            tasks.append(task)
        
        # Process in batches to avoid overwhelming the system
        batch_size = 20
        for i in range(0, len(tasks), batch_size):
            batch = tasks[i:i + batch_size]
            await asyncio.gather(*batch, return_exceptions=True)
        
        # Analyze error recovery
        successful_results = [r for r in results if r.success]
        failed_results = [r for r in results if not r.success]
        
        success_rate = len(successful_results) / len(results) if results else 0
        
        print(f"Error Recovery Analysis:")
        print(f"  Total chunks: {num_chunks}")
        print(f"  Successful results: {len(successful_results)}")
        print(f"  Failed results: {len(failed_results)}")
        print(f"  Success rate: {success_rate:.3f}")
        print(f"  ASR calls: {call_counts['asr']}")
        print(f"  MT calls: {call_counts['mt']}")
        print(f"  Total errors captured: {len(errors)}")
        
        # Verify error recovery effectiveness
        # With 10% failure rate and 3 retries, success rate should be high
        expected_success_rate = (1 - failure_rate ** (stress_config.retry_attempts + 1)) ** 2  # Both ASR and MT must succeed
        
        assert success_rate >= expected_success_rate * 0.8, f"Success rate too low with retries: {success_rate:.3f}"
        
        # Verify retry mechanism was used (more calls than chunks)
        assert call_counts["asr"] > num_chunks, "ASR retry mechanism not working"
        assert call_counts["mt"] > len(successful_results), "MT retry mechanism not working"
        
        # Verify system remained stable despite errors
        assert len(results) == num_chunks, "Not all chunks were processed"