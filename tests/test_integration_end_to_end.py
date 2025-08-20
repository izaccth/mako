"""Integration tests for end-to-end processing workflows."""

import pytest
import asyncio
import numpy as np
import time
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime, timedelta
from pathlib import Path

from src.processing_pipeline import ProcessingPipeline, PipelineConfig, ProcessingResult
from src.app_orchestrator import ApplicationOrchestrator, ApplicationState
from src.audio.data_models import AudioChunk, ASRResult, TranslationResult
from src.config.schemas import ApplicationConfig


@pytest.mark.integration
class TestEndToEndProcessingWorkflow:
    """Test complete end-to-end processing workflows."""
    
    @pytest.fixture
    async def realistic_audio_data(self):
        """Generate realistic audio data for testing."""
        # Generate 5 seconds of audio with speech-like characteristics
        sample_rate = 16000
        duration = 5.0
        samples = int(sample_rate * duration)
        
        # Create speech-like audio with varying amplitude and frequency
        t = np.linspace(0, duration, samples, False)
        
        # Base frequency modulation (simulating speech formants)
        f1 = 200 + 100 * np.sin(2 * np.pi * 2 * t)  # First formant
        f2 = 800 + 200 * np.sin(2 * np.pi * 1.5 * t)  # Second formant
        
        # Generate speech-like signal
        signal = (
            0.3 * np.sin(2 * np.pi * f1 * t) +
            0.2 * np.sin(2 * np.pi * f2 * t) +
            0.1 * np.random.normal(0, 1, samples)  # Add noise
        )
        
        # Apply envelope to simulate speech segments
        envelope = np.ones_like(signal)
        for i in range(0, samples, sample_rate):  # 1-second segments
            if i // sample_rate % 2 == 0:  # Alternate speech/silence
                start = i
                end = min(i + sample_rate // 2, samples)
                envelope[start:end] *= np.linspace(0, 1, end - start)
                envelope[end:min(i + sample_rate, samples)] *= np.linspace(1, 0, min(i + sample_rate, samples) - end)
        
        return (signal * envelope).astype(np.float32)
    
    @pytest.fixture
    def mock_components_with_realistic_behavior(self):
        """Create mock components with realistic behavior and timing."""
        # Mock audio processor
        audio_processor = Mock()
        audio_processor.start_capture.return_value = True
        audio_processor.stop_capture.return_value = None
        audio_processor.get_health_status.return_value = {"status": "healthy"}
        
        # Mock ASR backend with realistic processing times
        asr_backend = Mock()
        asr_backend.is_model_loaded.return_value = True
        asr_backend.get_supported_languages.return_value = ["th", "en"]
        asr_backend.get_health_status.return_value = {"status": "healthy"}
        
        def realistic_asr_transcribe(audio_chunk):
            # Simulate realistic ASR processing time (800-1200ms)
            time.sleep(0.8 + np.random.uniform(0, 0.4))
            
            # Simulate different confidence levels based on audio quality
            confidence = 0.85 + np.random.uniform(-0.15, 0.1)
            confidence = max(0.3, min(0.98, confidence))
            
            # Generate realistic Thai text based on audio characteristics
            thai_texts = [
                "สวัสดีครับ", "ขอบคุณมากครับ", "ยินดีที่ได้รู้จัค",
                "วันนี้อากาศดีมาก", "ผมชื่อสมชาย", "คุณสบายดีไหม"
            ]
            
            return ASRResult(
                text=np.random.choice(thai_texts),
                confidence=confidence,
                language="th",
                processing_time_ms=int(800 + np.random.uniform(0, 400)),
                model_used="pythaiASR",
                alternatives=[],
                timestamp=datetime.now()
            )
        
        asr_backend.transcribe.side_effect = realistic_asr_transcribe
        
        # Mock MT backend with realistic processing times
        mt_backend = Mock()
        mt_backend.is_model_loaded.return_value = True
        mt_backend.get_supported_pairs.return_value = [("th", "en"), ("en", "th")]
        mt_backend.get_health_status.return_value = {"status": "healthy"}
        
        def realistic_mt_translate(asr_result):
            # Simulate realistic MT processing time (200-500ms)
            time.sleep(0.2 + np.random.uniform(0, 0.3))
            
            # Translation mapping
            translations = {
                "สวัสดีครับ": "Hello sir",
                "ขอบคุณมากครับ": "Thank you very much sir",
                "ยินดีที่ได้รู้จัค": "Nice to meet you",
                "วันนี้อากาศดีมาก": "The weather is very good today",
                "ผมชื่อสมชาย": "My name is Somchai",
                "คุณสบายดีไหม": "How are you?"
            }
            
            target_text = translations.get(asr_result.text, "Hello")
            confidence = 0.88 + np.random.uniform(-0.1, 0.1)
            
            return TranslationResult(
                source_text=asr_result.text,
                target_text=target_text,
                source_lang="th",
                target_lang="en",
                confidence=confidence,
                processing_time_ms=int(200 + np.random.uniform(0, 300)),
                model_used="marianmt_opus",
                alternatives=[],
                timestamp=datetime.now()
            )
        
        mt_backend.translate_from_asr.side_effect = realistic_mt_translate
        
        return {
            "audio_processor": audio_processor,
            "asr_backend": asr_backend,
            "mt_backend": mt_backend
        }
    
    @pytest.mark.asyncio
    async def test_complete_speech_to_translation_workflow(
        self, 
        realistic_audio_data, 
        mock_components_with_realistic_behavior
    ):
        """Test complete speech-to-translation workflow with realistic timing."""
        # Setup pipeline with realistic configuration
        config = PipelineConfig(
            max_concurrent_processing=2,
            audio_chunk_timeout_ms=1000,
            asr_timeout_ms=2000,
            mt_timeout_ms=1000,
            min_confidence_threshold=0.6,
            enable_batch_processing=False,
            enable_result_caching=True,
            retry_attempts=1
        )
        
        pipeline = ProcessingPipeline(
            audio_processor=mock_components_with_realistic_behavior["audio_processor"],
            asr_backend=mock_components_with_realistic_behavior["asr_backend"],
            mt_backend=mock_components_with_realistic_behavior["mt_backend"],
            config=config
        )
        
        # Collect results
        results = []
        pipeline.add_result_callback(lambda result: results.append(result))
        
        # Process multiple audio chunks
        chunk_size = 1600  # 100ms at 16kHz
        num_chunks = 10
        
        processing_times = []
        
        for i in range(num_chunks):
            start_idx = i * chunk_size
            end_idx = min(start_idx + chunk_size, len(realistic_audio_data))
            
            if end_idx <= start_idx:
                break
            
            audio_chunk = AudioChunk(
                data=realistic_audio_data[start_idx:end_idx],
                sample_rate=16000,
                timestamp=datetime.now().timestamp(),
                duration_ms=int((end_idx - start_idx) / 16000 * 1000),
                is_speech=True,
                audio_level=np.random.uniform(0.4, 0.8)
            )
            
            # Measure processing time
            start_time = time.time()
            await pipeline._process_audio_chunk(audio_chunk)
            processing_time = (time.time() - start_time) * 1000
            processing_times.append(processing_time)
        
        # Verify results
        assert len(results) == num_chunks
        
        successful_results = [r for r in results if r.success]
        failed_results = [r for r in results if not r.success]
        
        # Should have mostly successful results
        success_rate = len(successful_results) / len(results)
        assert success_rate >= 0.7, f"Success rate too low: {success_rate}"
        
        # Verify processing times are within acceptable range
        avg_processing_time = np.mean(processing_times)
        assert avg_processing_time < 2000, f"Average processing time too high: {avg_processing_time}ms"
        
        # Verify result structure
        for result in successful_results:
            assert result.asr_result is not None
            assert result.translation_result is not None
            assert result.asr_result.text.strip() != ""
            assert result.translation_result.target_text.strip() != ""
            assert result.asr_result.confidence >= 0.3
            assert result.translation_result.confidence >= 0.3
            assert result.total_processing_time_ms > 0
        
        # Verify pipeline metrics
        assert pipeline.metrics.total_translations == num_chunks
        assert pipeline.metrics.successful_translations == len(successful_results)
        assert pipeline.metrics.failed_translations == len(failed_results)
        assert pipeline.metrics.average_latency_ms > 0
    
    @pytest.mark.asyncio
    async def test_continuous_processing_with_model_switching(
        self, 
        mock_components_with_realistic_behavior
    ):
        """Test continuous processing with model switching scenarios."""
        config = PipelineConfig(
            max_concurrent_processing=3,
            asr_timeout_ms=1500,
            mt_timeout_ms=800,
            min_confidence_threshold=0.5,
            retry_attempts=2
        )
        
        # Setup components with model switching behavior
        asr_backend = mock_components_with_realistic_behavior["asr_backend"]
        mt_backend = mock_components_with_realistic_behavior["mt_backend"]
        
        # Simulate model switching after 5 requests
        call_count = {"asr": 0, "mt": 0}
        original_asr_transcribe = asr_backend.transcribe.side_effect
        original_mt_translate = mt_backend.translate_from_asr.side_effect
        
        def asr_with_switching(audio_chunk):
            call_count["asr"] += 1
            if call_count["asr"] == 5:
                # Simulate model switch delay
                time.sleep(0.5)
            return original_asr_transcribe(audio_chunk)
        
        def mt_with_switching(asr_result):
            call_count["mt"] += 1
            if call_count["mt"] == 5:
                # Simulate model switch delay
                time.sleep(0.3)
            return original_mt_translate(asr_result)
        
        asr_backend.transcribe.side_effect = asr_with_switching
        mt_backend.translate_from_asr.side_effect = mt_with_switching
        
        pipeline = ProcessingPipeline(
            audio_processor=mock_components_with_realistic_behavior["audio_processor"],
            asr_backend=asr_backend,
            mt_backend=mt_backend,
            config=config
        )
        
        results = []
        pipeline.add_result_callback(lambda result: results.append(result))
        
        # Process 10 chunks to trigger model switching
        for i in range(10):
            audio_chunk = AudioChunk(
                data=np.random.rand(1600).astype(np.float32),
                sample_rate=16000,
                timestamp=datetime.now().timestamp(),
                duration_ms=100,
                is_speech=True,
                audio_level=0.6
            )
            
            await pipeline._process_audio_chunk(audio_chunk)
        
        # Verify all chunks were processed despite model switching
        assert len(results) == 10
        
        # Verify that model switching didn't cause failures
        successful_results = [r for r in results if r.success]
        assert len(successful_results) >= 8  # Allow for some failures during switching
        
        # Verify processing times increased during model switching
        processing_times = [r.total_processing_time_ms for r in results if r.success]
        
        # The 5th result should have higher processing time due to model switch
        if len(processing_times) >= 5:
            switch_time = processing_times[4]  # 5th result (0-indexed)
            avg_normal_time = np.mean([processing_times[i] for i in range(len(processing_times)) if i != 4])
            
            # Model switch should add noticeable delay
            assert switch_time > avg_normal_time * 1.2
    
    @pytest.mark.asyncio
    async def test_error_recovery_and_fallback_mechanisms(
        self, 
        mock_components_with_realistic_behavior
    ):
        """Test error recovery and fallback mechanisms."""
        config = PipelineConfig(
            max_concurrent_processing=2,
            asr_timeout_ms=1000,
            mt_timeout_ms=500,
            min_confidence_threshold=0.5,
            retry_attempts=3,
            retry_delay_ms=50
        )
        
        # Setup components with intermittent failures
        asr_backend = mock_components_with_realistic_behavior["asr_backend"]
        mt_backend = mock_components_with_realistic_behavior["mt_backend"]
        
        # Simulate failures on specific calls
        failure_pattern = {"asr": [2, 6], "mt": [3, 7]}  # Fail on these call numbers
        call_count = {"asr": 0, "mt": 0}
        
        original_asr_transcribe = asr_backend.transcribe.side_effect
        original_mt_translate = mt_backend.translate_from_asr.side_effect
        
        def asr_with_failures(audio_chunk):
            call_count["asr"] += 1
            if call_count["asr"] in failure_pattern["asr"]:
                raise Exception(f"Simulated ASR failure #{call_count['asr']}")
            return original_asr_transcribe(audio_chunk)
        
        def mt_with_failures(asr_result):
            call_count["mt"] += 1
            if call_count["mt"] in failure_pattern["mt"]:
                raise Exception(f"Simulated MT failure #{call_count['mt']}")
            return original_mt_translate(asr_result)
        
        asr_backend.transcribe.side_effect = asr_with_failures
        mt_backend.translate_from_asr.side_effect = mt_with_failures
        
        pipeline = ProcessingPipeline(
            audio_processor=mock_components_with_realistic_behavior["audio_processor"],
            asr_backend=asr_backend,
            mt_backend=mt_backend,
            config=config
        )
        
        results = []
        errors = []
        pipeline.add_result_callback(lambda result: results.append(result))
        pipeline.add_error_callback(lambda error_type, error: errors.append((error_type, error)))
        
        # Process chunks that will trigger failures
        for i in range(10):
            audio_chunk = AudioChunk(
                data=np.random.rand(1600).astype(np.float32),
                sample_rate=16000,
                timestamp=datetime.now().timestamp(),
                duration_ms=100,
                is_speech=True,
                audio_level=0.6
            )
            
            await pipeline._process_audio_chunk(audio_chunk)
        
        # Verify results
        assert len(results) == 10
        
        # Check that some failures occurred but were handled
        failed_results = [r for r in results if not r.success]
        successful_results = [r for r in results if r.success]
        
        # Should have some failures but also recoveries
        assert len(failed_results) > 0, "Expected some failures to test recovery"
        assert len(successful_results) > 0, "Expected some successes after recovery"
        
        # Verify error messages contain failure information
        for result in failed_results:
            assert result.error_message is not None
            assert "failure" in result.error_message.lower() or "failed" in result.error_message.lower()
        
        # Verify retry mechanism was used (should see multiple ASR/MT calls due to retries)
        assert call_count["asr"] > 10  # More calls than chunks due to retries
    
    @pytest.mark.asyncio
    async def test_concurrent_processing_under_load(
        self, 
        mock_components_with_realistic_behavior
    ):
        """Test concurrent processing under high load."""
        config = PipelineConfig(
            max_concurrent_processing=5,
            audio_chunk_timeout_ms=2000,
            asr_timeout_ms=1500,
            mt_timeout_ms=800,
            min_confidence_threshold=0.4,
            enable_result_caching=True,
            cache_size=50
        )
        
        pipeline = ProcessingPipeline(
            audio_processor=mock_components_with_realistic_behavior["audio_processor"],
            asr_backend=mock_components_with_realistic_behavior["asr_backend"],
            mt_backend=mock_components_with_realistic_behavior["mt_backend"],
            config=config
        )
        
        results = []
        pipeline.add_result_callback(lambda result: results.append(result))
        
        # Create many concurrent processing tasks
        num_concurrent_chunks = 20
        tasks = []
        
        start_time = time.time()
        
        for i in range(num_concurrent_chunks):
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
        
        # Wait for all tasks to complete
        await asyncio.gather(*tasks, return_exceptions=True)
        
        total_time = time.time() - start_time
        
        # Verify results
        assert len(results) == num_concurrent_chunks
        
        # Verify concurrent processing improved throughput
        # With 5 concurrent workers, should be faster than sequential processing
        expected_sequential_time = num_concurrent_chunks * 1.0  # ~1 second per chunk
        assert total_time < expected_sequential_time * 0.6, f"Concurrent processing not efficient: {total_time}s"
        
        # Verify success rate under load
        successful_results = [r for r in results if r.success]
        success_rate = len(successful_results) / len(results)
        assert success_rate >= 0.8, f"Success rate under load too low: {success_rate}"
        
        # Verify cache was used effectively
        assert len(pipeline.result_cache) > 0
        assert len(pipeline.result_cache) <= config.cache_size
        
        # Verify metrics were updated correctly
        assert pipeline.metrics.total_translations == num_concurrent_chunks
        assert pipeline.metrics.successful_translations == len(successful_results)
        assert pipeline.metrics.average_latency_ms > 0


@pytest.mark.integration
class TestApplicationOrchestrator:
    """Integration tests for application orchestrator."""
    
    @pytest.fixture
    def mock_config(self):
        """Create mock application configuration."""
        config = Mock(spec=ApplicationConfig)
        config.asr = Mock()
        config.mt = Mock()
        config.audio = Mock()
        config.model = Mock()  # Fixed: should be 'model' not 'models'
        config.monitoring = Mock()
        config.monitoring.enabled = True
        config.monitoring.log_dir = "/tmp/test_logs"
        config.validate.return_value = []
        return config
    
    @pytest.fixture
    def mock_config_manager(self, mock_config):
        """Create mock configuration manager."""
        config_manager = Mock()
        config_manager.config = mock_config
        config_manager.add_config_watcher = Mock()
        config_manager.save_config = Mock(return_value=True)
        config_manager.get_config_summary.return_value = {"test": "config"}
        return config_manager
    
    @pytest.mark.asyncio
    async def test_complete_application_lifecycle(self, mock_config_manager):
        """Test complete application lifecycle from initialization to shutdown."""
        with patch('src.app_orchestrator.get_config_manager', return_value=mock_config_manager):
            # Mock all component classes
            with patch('src.app_orchestrator.ErrorRecoveryManager') as mock_error_mgr, \
                 patch('src.app_orchestrator.MonitoringManager') as mock_monitoring, \
                 patch('src.app_orchestrator.ModelManager') as mock_model, \
                 patch('src.app_orchestrator.AudioProcessor') as mock_audio, \
                 patch('src.app_orchestrator.ASRManager') as mock_asr, \
                 patch('src.app_orchestrator.MTManager') as mock_mt, \
                 patch('src.app_orchestrator.InterpretationApp') as mock_gui:
                
                # Setup monitoring mock
                mock_monitoring_instance = AsyncMock()
                mock_monitoring_instance.initialize = AsyncMock(return_value=True)
                mock_monitoring_instance.health_check = AsyncMock(return_value=True)
                mock_monitoring_instance.shutdown = AsyncMock()
                mock_monitoring.return_value = mock_monitoring_instance
                
                # Setup model manager mock
                mock_model_instance = AsyncMock()
                mock_model_instance.initialize = AsyncMock(return_value=True)
                mock_model_instance.health_check = AsyncMock(return_value=True)
                mock_model_instance.shutdown = AsyncMock()
                mock_model.return_value = mock_model_instance
                
                # Setup audio processor mock
                mock_audio_instance = AsyncMock()
                mock_audio_instance.initialize = AsyncMock(return_value=True)
                mock_audio_instance.health_check = AsyncMock(return_value=True)
                mock_audio_instance.shutdown = AsyncMock()
                mock_audio.return_value = mock_audio_instance
                
                # Setup ASR manager mock with proper backend methods
                mock_asr_instance = AsyncMock()
                mock_asr_instance.initialize = AsyncMock(return_value=True)
                mock_asr_instance.health_check = AsyncMock(return_value=True)
                mock_asr_instance.shutdown = AsyncMock()
                mock_asr_instance.set_source_language = AsyncMock()
                
                # Create a separate mock backend for ASR
                mock_asr_backend = Mock()
                mock_asr_backend.get_supported_languages = Mock(return_value=["th", "en"])
                mock_asr_backend.is_model_loaded = Mock(return_value=True)
                
                # Make the manager return the backend
                mock_asr_instance.get_primary_backend = AsyncMock(return_value=mock_asr_backend)
                mock_asr_instance.current_backend = mock_asr_backend
                mock_asr.return_value = mock_asr_instance
                
                # Setup MT manager mock with proper backend methods
                mock_mt_instance = AsyncMock()
                mock_mt_instance.initialize = AsyncMock(return_value=True)
                mock_mt_instance.health_check = AsyncMock(return_value=True)
                mock_mt_instance.shutdown = AsyncMock()
                mock_mt_instance.set_language_pair = AsyncMock()
                
                # Create a separate mock backend for MT
                mock_mt_backend = Mock()
                mock_mt_backend.get_supported_pairs = Mock(return_value=[("th", "en"), ("en", "th")])
                mock_mt_backend.is_model_loaded = Mock(return_value=True)
                
                # Make the manager return the backend
                mock_mt_instance.get_primary_backend = AsyncMock(return_value=mock_mt_backend)
                mock_mt_instance.current_backend = mock_mt_backend
                mock_mt.return_value = mock_mt_instance
                
                # Setup monitoring manager specific methods
                mock_monitoring_instance.start = AsyncMock()
                mock_monitoring_instance.get_system_health = Mock(return_value=True)
                mock_monitoring_instance.add_alert_callback = Mock()
                mock_monitoring_instance.get_memory_usage = Mock(return_value=0.5)
                
                # Setup model manager specific methods
                mock_model_instance.optimize_cache = AsyncMock()
                mock_model_instance.check_model_health = AsyncMock()
                mock_model_instance.cleanup_unused_models = AsyncMock()
                
                # Setup audio processor specific methods
                mock_audio_instance.start_capture = Mock(return_value=True)
                mock_audio_instance.stop_capture = Mock()
                mock_audio_instance.optimize_buffers = AsyncMock()
                mock_audio_instance.cleanup_buffers = AsyncMock()
                
                # Setup GUI mock
                mock_gui_instance = Mock()
                mock_gui_instance.setup_application = Mock()
                mock_gui_instance.create_main_window = Mock()
                mock_gui_instance.main_window = Mock()
                mock_gui_instance.main_window.start_listening = Mock()
                mock_gui_instance.main_window.stop_listening = Mock()
                mock_gui_instance.main_window.language_changed = Mock()
                mock_gui_instance.main_window.settings_requested = Mock()
                mock_gui_instance.run = Mock(return_value=0)
                mock_gui.return_value = mock_gui_instance
                
                # Mock threading for GUI
                with patch('threading.Thread') as mock_thread:
                    mock_thread_instance = Mock()
                    mock_thread.return_value = mock_thread_instance
                    mock_thread_instance.is_alive.return_value = False
                    mock_thread_instance.start = Mock()
                    mock_thread_instance.join = Mock()
                    
                    # Test complete lifecycle
                    orchestrator = ApplicationOrchestrator()
                    
                    # Test initialization
                    start_time = time.time()
                    init_result = await orchestrator.initialize()
                    init_time = time.time() - start_time
                    
                    assert init_result is True
                    assert orchestrator.state.startup_complete is True
                    assert init_time < 10.0  # Should initialize within 10 seconds
                    
                    # Verify all components were initialized
                    mock_monitoring_instance.start.assert_called_once()
                    mock_model_instance.initialize.assert_called_once()
                    mock_audio_instance.initialize.assert_called_once()
                    mock_asr.return_value.initialize.assert_called_once()
                    mock_mt.return_value.initialize.assert_called_once()
                    
                    # Test operations
                    listen_result = await orchestrator.start_listening()
                    assert listen_result is True
                    assert orchestrator.state.is_listening is True
                    
                    # Test language pair change
                    lang_result = await orchestrator.change_language_pair("en", "th")
                    assert lang_result is True
                    assert orchestrator.state.current_language_pair == ("en", "th")
                    
                    # Test stop listening
                    stop_result = await orchestrator.stop_listening()
                    assert stop_result is True
                    assert orchestrator.state.is_listening is False
                    
                    # Test shutdown
                    shutdown_start = time.time()
                    await orchestrator.shutdown()
                    shutdown_time = time.time() - shutdown_start
                    
                    assert orchestrator.state.shutdown_requested is True
                    assert orchestrator.state.is_running is False
                    assert shutdown_time < 5.0  # Should shutdown within 5 seconds
                    
                    # Verify all components were shut down
                    mock_audio_instance.shutdown.assert_called_once()
                    mock_asr.return_value.shutdown.assert_called_once()
                    mock_mt.return_value.shutdown.assert_called_once()
                    mock_model_instance.shutdown.assert_called_once()
                    mock_monitoring_instance.shutdown.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_application_performance_under_stress(self, mock_config_manager):
        """Test application performance under stress conditions."""
        with patch('src.app_orchestrator.get_config_manager', return_value=mock_config_manager):
            # Mock components with realistic delays
            with patch('src.app_orchestrator.ErrorRecoveryManager'), \
                 patch('src.app_orchestrator.MonitoringManager') as mock_monitoring, \
                 patch('src.app_orchestrator.ModelManager') as mock_model, \
                 patch('src.app_orchestrator.AudioProcessor') as mock_audio, \
                 patch('src.app_orchestrator.ASRManager') as mock_asr, \
                 patch('src.app_orchestrator.MTManager') as mock_mt, \
                 patch('src.app_orchestrator.InterpretationApp') as mock_gui:
                
                # Setup components with delays to simulate real behavior
                async def delayed_init():
                    await asyncio.sleep(0.1)  # Simulate initialization time
                    return True
                
                async def delayed_health_check():
                    await asyncio.sleep(0.05)  # Simulate health check time
                    return True
                
                # Setup monitoring mock
                mock_monitoring_instance = AsyncMock()
                mock_monitoring_instance.initialize = delayed_init
                mock_monitoring_instance.health_check = delayed_health_check
                mock_monitoring_instance.shutdown = AsyncMock()
                mock_monitoring.return_value = mock_monitoring_instance
                
                # Setup model manager mock
                mock_model_instance = AsyncMock()
                mock_model_instance.initialize = delayed_init
                mock_model_instance.health_check = delayed_health_check
                mock_model_instance.shutdown = AsyncMock()
                mock_model.return_value = mock_model_instance
                
                # Setup audio processor mock
                mock_audio_instance = AsyncMock()
                mock_audio_instance.initialize = delayed_init
                mock_audio_instance.health_check = delayed_health_check
                mock_audio_instance.shutdown = AsyncMock()
                mock_audio.return_value = mock_audio_instance
                
                # Setup ASR manager mock with proper backend methods
                mock_asr_instance = AsyncMock()
                mock_asr_instance.initialize = delayed_init
                mock_asr_instance.health_check = delayed_health_check
                mock_asr_instance.shutdown = AsyncMock()
                
                # Create a separate mock backend for ASR
                mock_asr_backend = Mock()
                mock_asr_backend.get_supported_languages = Mock(return_value=["th", "en"])
                mock_asr_backend.is_model_loaded = Mock(return_value=True)
                
                # Make the manager return the backend
                mock_asr_instance.get_primary_backend = AsyncMock(return_value=mock_asr_backend)
                mock_asr_instance.current_backend = mock_asr_backend
                mock_asr.return_value = mock_asr_instance
                
                # Setup MT manager mock with proper backend methods
                mock_mt_instance = AsyncMock()
                mock_mt_instance.initialize = delayed_init
                mock_mt_instance.health_check = delayed_health_check
                mock_mt_instance.shutdown = AsyncMock()
                
                # Create a separate mock backend for MT
                mock_mt_backend = Mock()
                mock_mt_backend.get_supported_pairs = Mock(return_value=[("th", "en"), ("en", "th")])
                mock_mt_backend.is_model_loaded = Mock(return_value=True)
                
                # Make the manager return the backend
                mock_mt_instance.get_primary_backend = AsyncMock(return_value=mock_mt_backend)
                mock_mt_instance.current_backend = mock_mt_backend
                mock_mt.return_value = mock_mt_instance
                
                # Setup monitoring with stress indicators
                mock_monitoring_instance.start = AsyncMock()
                mock_monitoring_instance.get_system_health = Mock(return_value=True)
                mock_monitoring_instance.add_alert_callback = Mock()
                mock_monitoring_instance.collect_metrics = AsyncMock()
                
                # Simulate high memory usage to trigger optimization
                memory_usage_values = [0.9, 0.85, 0.9, 0.7, 0.6, 0.5]  # Start high to trigger cleanup
                memory_call_count = {"count": 0}
                
                def get_memory_usage():
                    value = memory_usage_values[memory_call_count["count"] % len(memory_usage_values)]
                    memory_call_count["count"] += 1
                    return value
                
                mock_monitoring_instance.get_memory_usage = Mock(side_effect=get_memory_usage)
                
                # Setup model manager with optimization methods
                mock_model_instance.optimize_cache = AsyncMock()
                mock_model_instance.check_model_health = AsyncMock()
                mock_model_instance.cleanup_unused_models = AsyncMock()
                
                # Setup audio processor
                mock_audio_instance.start_capture = Mock(return_value=True)
                mock_audio_instance.stop_capture = Mock()
                mock_audio_instance.optimize_buffers = AsyncMock()
                mock_audio_instance.cleanup_buffers = AsyncMock()
                
                # Setup GUI mock
                mock_gui_instance = Mock()
                mock_gui_instance.setup_application = Mock()
                mock_gui_instance.create_main_window = Mock()
                mock_gui_instance.main_window = Mock()
                mock_gui_instance.main_window.start_listening = Mock()
                mock_gui_instance.main_window.stop_listening = Mock()
                mock_gui_instance.main_window.language_changed = Mock()
                mock_gui_instance.main_window.settings_requested = Mock()
                mock_gui.return_value = mock_gui_instance
                
                # Mock threading
                with patch('threading.Thread') as mock_thread:
                    mock_thread_instance = Mock()
                    mock_thread.return_value = mock_thread_instance
                    mock_thread_instance.is_alive.return_value = False
                    
                    orchestrator = ApplicationOrchestrator()
                    
                    # Initialize and start background tasks
                    await orchestrator.initialize()
                    
                    # Simulate running background tasks for a short period
                    orchestrator.state.is_running = True
                    
                    # Start background tasks
                    tasks = []
                    
                    # Monitoring task
                    task = asyncio.create_task(orchestrator._monitoring_task())
                    tasks.append(task)
                    
                    # Model health task
                    task = asyncio.create_task(orchestrator._model_health_task())
                    tasks.append(task)
                    
                    # Performance optimization task
                    task = asyncio.create_task(orchestrator._performance_optimization_task())
                    tasks.append(task)
                    
                    # Let tasks run for a short period to trigger initial optimization
                    await asyncio.sleep(0.1)
                    
                    # Manually trigger performance optimization to ensure it runs
                    await orchestrator._optimize_performance()
                    
                    # Let tasks run a bit more
                    await asyncio.sleep(0.1)
                    
                    # Cancel tasks
                    for task in tasks:
                        task.cancel()
                    
                    await asyncio.gather(*tasks, return_exceptions=True)
                    
                    # Verify optimization was triggered due to high memory usage
                    mock_model_instance.optimize_cache.assert_called()
                    mock_audio_instance.optimize_buffers.assert_called()
                    
                    # Verify cleanup was triggered for high memory usage (should be called due to 0.9 memory usage)
                    mock_model_instance.cleanup_unused_models.assert_called()
                    mock_audio_instance.cleanup_buffers.assert_called()
                    
                    # Verify health checks were performed
                    mock_model_instance.check_model_health.assert_called()
                    
                    # Shutdown
                    await orchestrator.shutdown()
    
    @pytest.mark.asyncio
    async def test_application_error_recovery_scenarios(self, mock_config_manager):
        """Test application error recovery in various failure scenarios."""
        with patch('src.app_orchestrator.get_config_manager', return_value=mock_config_manager):
            # Test scenario 1: Component initialization failure
            with patch('src.app_orchestrator.ErrorRecoveryManager'), \
                 patch('src.app_orchestrator.MonitoringManager') as mock_monitoring, \
                 patch('src.app_orchestrator.ModelManager', side_effect=Exception("Model init failed")):
                
                mock_monitoring_instance = AsyncMock()
                mock_monitoring_instance.start = AsyncMock()
                mock_monitoring.return_value = mock_monitoring_instance
                
                orchestrator = ApplicationOrchestrator()
                
                # Should handle initialization failure gracefully
                init_result = await orchestrator._initialize_infrastructure()
                assert init_result is False
                assert orchestrator.state.startup_complete is False
            
            # Test scenario 2: Audio processor failure during operation
            with patch('src.app_orchestrator.ErrorRecoveryManager'), \
                 patch('src.app_orchestrator.MonitoringManager') as mock_monitoring, \
                 patch('src.app_orchestrator.ModelManager') as mock_model, \
                 patch('src.app_orchestrator.AudioProcessor') as mock_audio, \
                 patch('src.app_orchestrator.ASRManager') as mock_asr, \
                 patch('src.app_orchestrator.MTManager') as mock_mt, \
                 patch('src.app_orchestrator.InterpretationApp') as mock_gui:
                
                # Setup successful initialization
                for mock_class in [mock_monitoring, mock_model, mock_audio, mock_asr, mock_mt]:
                    mock_instance = AsyncMock()
                    mock_instance.initialize = AsyncMock(return_value=True)
                    mock_instance.health_check = AsyncMock(return_value=True)
                    mock_instance.shutdown = AsyncMock()
                    mock_instance.get_primary_backend = AsyncMock(return_value=Mock())
                    mock_class.return_value = mock_instance
                
                # Setup audio processor to fail during operation
                mock_audio_instance = mock_audio.return_value
                mock_audio_instance.start_capture = Mock(return_value=False)  # Fail to start
                
                # Setup other required mocks
                mock_monitoring_instance = mock_monitoring.return_value
                mock_monitoring_instance.start = AsyncMock()
                mock_monitoring_instance.get_system_health.return_value = True
                mock_monitoring_instance.add_alert_callback = Mock()
                
                mock_gui_instance = Mock()
                mock_gui_instance.setup_application = Mock()
                mock_gui_instance.create_main_window = Mock()
                mock_gui_instance.main_window = Mock()
                mock_gui_instance.main_window.start_listening = Mock()
                mock_gui_instance.main_window.stop_listening = Mock()
                mock_gui_instance.main_window.language_changed = Mock()
                mock_gui_instance.main_window.settings_requested = Mock()
                mock_gui.return_value = mock_gui_instance
                
                with patch('threading.Thread') as mock_thread:
                    mock_thread_instance = Mock()
                    mock_thread.return_value = mock_thread_instance
                    mock_thread_instance.is_alive.return_value = False
                    
                    orchestrator = ApplicationOrchestrator()
                    await orchestrator.initialize()
                    
                    # Should handle audio processor failure gracefully
                    listen_result = await orchestrator.start_listening()
                    assert listen_result is False
                    assert orchestrator.state.is_listening is False
                    
                    # Application should still be functional for other operations
                    lang_result = await orchestrator.change_language_pair("en", "th")
                    assert lang_result is True  # Should succeed even with audio failure
                    
                    await orchestrator.shutdown()