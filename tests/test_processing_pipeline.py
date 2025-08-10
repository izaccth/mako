"""Tests for the end-to-end processing pipeline."""

import pytest
import asyncio
import numpy as np
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime

from src.processing_pipeline import (
    ProcessingPipeline, PipelineConfig, PipelineMetrics, ProcessingResult,
    processing_pipeline_context
)
from src.audio.data_models import AudioChunk, ASRResult, TranslationResult


class TestPipelineConfig:
    """Test pipeline configuration."""
    
    def test_default_config(self):
        """Test default configuration values."""
        config = PipelineConfig()
        
        assert config.max_concurrent_processing == 3
        assert config.audio_chunk_timeout_ms == 5000
        assert config.asr_timeout_ms == 2000
        assert config.mt_timeout_ms == 1000
        assert config.min_confidence_threshold == 0.5
        assert config.enable_batch_processing is False
        assert config.batch_size == 5
        assert config.enable_result_caching is True
        assert config.cache_size == 100
        assert config.retry_attempts == 2
    
    def test_custom_config(self):
        """Test custom configuration values."""
        config = PipelineConfig(
            max_concurrent_processing=5,
            asr_timeout_ms=3000,
            min_confidence_threshold=0.7,
            enable_batch_processing=True
        )
        
        assert config.max_concurrent_processing == 5
        assert config.asr_timeout_ms == 3000
        assert config.min_confidence_threshold == 0.7
        assert config.enable_batch_processing is True


class TestPipelineMetrics:
    """Test pipeline metrics."""
    
    def test_initial_metrics(self):
        """Test initial metrics values."""
        metrics = PipelineMetrics()
        
        assert metrics.total_audio_chunks == 0
        assert metrics.total_asr_requests == 0
        assert metrics.total_mt_requests == 0
        assert metrics.total_translations == 0
        assert metrics.successful_translations == 0
        assert metrics.failed_translations == 0
        assert metrics.average_latency_ms == 0.0
        assert metrics.current_throughput == 0.0
        assert metrics.error_rate == 0.0


class TestProcessingResult:
    """Test processing result data structure."""
    
    def test_successful_result(self):
        """Test successful processing result."""
        audio_chunk = AudioChunk(
            data=np.array([0.1, 0.2, 0.3]),
            sample_rate=16000,
            timestamp=1.0,
            duration_ms=100,
            is_speech=True,
            audio_level=0.5
        )
        
        asr_result = ASRResult(
            text="สวัสดี",
            confidence=0.95,
            language="th",
            processing_time_ms=800,
            model_used="test_asr"
        )
        
        translation_result = TranslationResult(
            source_text="สวัสดี",
            target_text="Hello",
            source_lang="th",
            target_lang="en",
            confidence=0.92,
            processing_time_ms=300,
            model_used="test_mt"
        )
        
        result = ProcessingResult(
            session_id="test-session",
            audio_chunk=audio_chunk,
            asr_result=asr_result,
            translation_result=translation_result,
            total_processing_time_ms=1100,
            success=True
        )
        
        assert result.session_id == "test-session"
        assert result.success is True
        assert result.error_message is None
        assert result.total_processing_time_ms == 1100
    
    def test_failed_result(self):
        """Test failed processing result."""
        audio_chunk = AudioChunk(
            data=np.array([0.1, 0.2, 0.3]),
            sample_rate=16000,
            timestamp=1.0,
            duration_ms=100,
            is_speech=True,
            audio_level=0.5
        )
        
        result = ProcessingResult(
            session_id="test-session",
            audio_chunk=audio_chunk,
            asr_result=None,
            translation_result=None,
            total_processing_time_ms=500,
            success=False,
            error_message="ASR failed"
        )
        
        assert result.success is False
        assert result.error_message == "ASR failed"
        assert result.asr_result is None
        assert result.translation_result is None


class TestProcessingPipeline:
    """Test processing pipeline functionality."""
    
    @pytest.fixture
    def mock_audio_processor(self):
        """Create mock audio processor."""
        processor = Mock()
        processor.start_capture.return_value = True
        processor.stop_capture.return_value = None
        processor.get_audio_chunk.return_value = None
        processor.get_health_status.return_value = {"status": "healthy"}
        return processor
    
    @pytest.fixture
    def mock_asr_backend(self):
        """Create mock ASR backend."""
        backend = Mock()
        backend.is_model_loaded.return_value = True
        backend.get_supported_languages.return_value = ["th", "en"]
        backend.get_health_status.return_value = {"status": "healthy"}
        
        # Mock transcribe method
        asr_result = ASRResult(
            text="สวัสดี",
            confidence=0.95,
            language="th",
            processing_time_ms=800,
            model_used="mock_asr"
        )
        backend.transcribe.return_value = asr_result
        backend.transcribe_batch.return_value = [asr_result]
        
        return backend
    
    @pytest.fixture
    def mock_mt_backend(self):
        """Create mock MT backend."""
        backend = Mock()
        backend.is_model_loaded.return_value = True
        backend.get_supported_pairs.return_value = [("th", "en"), ("en", "th")]
        backend.get_health_status.return_value = {"status": "healthy"}
        
        # Mock translate method
        translation_result = TranslationResult(
            source_text="สวัสดี",
            target_text="Hello",
            source_lang="th",
            target_lang="en",
            confidence=0.92,
            processing_time_ms=300,
            model_used="mock_mt"
        )
        backend.translate_from_asr.return_value = translation_result
        backend.translate_batch.return_value = [translation_result]
        
        return backend
    
    @pytest.fixture
    def pipeline_config(self):
        """Create test pipeline configuration."""
        return PipelineConfig(
            max_concurrent_processing=2,
            audio_chunk_timeout_ms=1000,
            asr_timeout_ms=1000,
            mt_timeout_ms=500,
            min_confidence_threshold=0.5,
            enable_batch_processing=False,
            enable_result_caching=True,
            retry_attempts=1
        )
    
    @pytest.fixture
    def pipeline(self, mock_audio_processor, mock_asr_backend, mock_mt_backend, pipeline_config):
        """Create processing pipeline instance."""
        return ProcessingPipeline(
            audio_processor=mock_audio_processor,
            asr_backend=mock_asr_backend,
            mt_backend=mock_mt_backend,
            config=pipeline_config
        )
    
    def test_pipeline_initialization(self, pipeline):
        """Test pipeline initialization."""
        assert pipeline.audio_processor is not None
        assert pipeline.asr_backend is not None
        assert pipeline.mt_backend is not None
        assert pipeline.config is not None
        assert pipeline.is_running is False
        assert pipeline.is_processing is False
        assert len(pipeline.result_callbacks) == 0
        assert len(pipeline.processing_tasks) == 0
    
    @pytest.mark.asyncio
    async def test_validate_components_success(self, pipeline):
        """Test successful component validation."""
        result = await pipeline._validate_components()
        assert result is True
    
    @pytest.mark.asyncio
    async def test_validate_components_missing_audio(self, pipeline):
        """Test component validation with missing audio processor."""
        pipeline.audio_processor = None
        result = await pipeline._validate_components()
        assert result is False
    
    @pytest.mark.asyncio
    async def test_validate_components_asr_not_loaded(self, pipeline):
        """Test component validation with ASR not loaded."""
        pipeline.asr_backend.is_model_loaded.return_value = False
        result = await pipeline._validate_components()
        assert result is False
    
    @pytest.mark.asyncio
    async def test_validate_components_mt_not_loaded(self, pipeline):
        """Test component validation with MT not loaded."""
        pipeline.mt_backend.is_model_loaded.return_value = False
        result = await pipeline._validate_components()
        assert result is False
    
    @pytest.mark.asyncio
    async def test_start_pipeline_success(self, pipeline):
        """Test successful pipeline start."""
        result = await pipeline.start()
        
        assert result is True
        assert pipeline.is_running is True
        assert pipeline.current_session is not None
        assert len(pipeline.processing_tasks) > 0
        
        # Cleanup
        await pipeline.stop()
    
    @pytest.mark.asyncio
    async def test_start_pipeline_audio_failure(self, pipeline):
        """Test pipeline start with audio capture failure."""
        pipeline.audio_processor.start_capture.return_value = False
        
        result = await pipeline.start()
        
        assert result is False
        assert pipeline.is_running is False
    
    @pytest.mark.asyncio
    async def test_start_pipeline_already_running(self, pipeline):
        """Test starting pipeline when already running."""
        await pipeline.start()
        
        # Try to start again
        result = await pipeline.start()
        
        assert result is True  # Should return True but not restart
        
        # Cleanup
        await pipeline.stop()
    
    @pytest.mark.asyncio
    async def test_stop_pipeline(self, pipeline):
        """Test pipeline stop."""
        await pipeline.start()
        assert pipeline.is_running is True
        
        await pipeline.stop()
        
        assert pipeline.is_running is False
        assert pipeline.is_processing is False
        assert pipeline.current_session is None
    
    @pytest.mark.asyncio
    async def test_stop_pipeline_not_running(self, pipeline):
        """Test stopping pipeline when not running."""
        assert pipeline.is_running is False
        
        # Should not raise exception
        await pipeline.stop()
        
        assert pipeline.is_running is False
    
    @pytest.mark.asyncio
    async def test_process_audio_chunk_success(self, pipeline):
        """Test successful audio chunk processing."""
        audio_chunk = AudioChunk(
            data=np.array([0.1, 0.2, 0.3]),
            sample_rate=16000,
            timestamp=1.0,
            duration_ms=100,
            is_speech=True,
            audio_level=0.5
        )
        
        # Setup result callback to capture result
        results = []
        pipeline.add_result_callback(lambda result: results.append(result))
        
        await pipeline._process_audio_chunk(audio_chunk)
        
        assert len(results) == 1
        result = results[0]
        assert result.success is True
        assert result.asr_result is not None
        assert result.translation_result is not None
        assert result.asr_result.text == "สวัสดี"
        assert result.translation_result.target_text == "Hello"
    
    @pytest.mark.asyncio
    async def test_process_audio_chunk_low_confidence(self, pipeline):
        """Test audio chunk processing with low ASR confidence."""
        # Setup low confidence ASR result
        low_confidence_result = ASRResult(
            text="unclear",
            confidence=0.3,  # Below threshold
            language="th",
            processing_time_ms=800,
            model_used="mock_asr"
        )
        pipeline.asr_backend.transcribe.return_value = low_confidence_result
        
        audio_chunk = AudioChunk(
            data=np.array([0.1, 0.2, 0.3]),
            sample_rate=16000,
            timestamp=1.0,
            duration_ms=100,
            is_speech=True,
            audio_level=0.5
        )
        
        results = []
        pipeline.add_result_callback(lambda result: results.append(result))
        
        await pipeline._process_audio_chunk(audio_chunk)
        
        assert len(results) == 1
        result = results[0]
        assert result.success is False
        assert "confidence too low" in result.error_message.lower()
    
    @pytest.mark.asyncio
    async def test_process_audio_chunk_asr_failure(self, pipeline):
        """Test audio chunk processing with ASR failure."""
        pipeline.asr_backend.transcribe.side_effect = Exception("ASR failed")
        
        audio_chunk = AudioChunk(
            data=np.array([0.1, 0.2, 0.3]),
            sample_rate=16000,
            timestamp=1.0,
            duration_ms=100,
            is_speech=True,
            audio_level=0.5
        )
        
        results = []
        pipeline.add_result_callback(lambda result: results.append(result))
        
        await pipeline._process_audio_chunk(audio_chunk)
        
        assert len(results) == 1
        result = results[0]
        assert result.success is False
        assert "ASR failed" in result.error_message
    
    @pytest.mark.asyncio
    async def test_perform_asr_success(self, pipeline):
        """Test successful ASR processing."""
        audio_chunk = AudioChunk(
            data=np.array([0.1, 0.2, 0.3]),
            sample_rate=16000,
            timestamp=1.0,
            duration_ms=100,
            is_speech=True,
            audio_level=0.5
        )
        
        result = await pipeline._perform_asr(audio_chunk)
        
        assert result is not None
        assert result.text == "สวัสดี"
        assert result.confidence == 0.95
        assert pipeline.metrics.total_asr_requests == 1
    
    @pytest.mark.asyncio
    async def test_perform_asr_timeout(self, pipeline):
        """Test ASR processing timeout."""
        # Mock ASR to take too long
        async def slow_asr(audio_chunk):
            await asyncio.sleep(2.0)  # Longer than timeout
            return pipeline.asr_backend.transcribe(audio_chunk)
        
        with patch.object(pipeline, '_asr_with_timeout', side_effect=slow_asr):
            audio_chunk = AudioChunk(
                data=np.array([0.1, 0.2, 0.3]),
                sample_rate=16000,
                timestamp=1.0,
                duration_ms=100,
                is_speech=True,
                audio_level=0.5
            )
            
            result = await pipeline._perform_asr(audio_chunk)
            
            assert result is None
    
    @pytest.mark.asyncio
    async def test_perform_mt_success(self, pipeline):
        """Test successful MT processing."""
        asr_result = ASRResult(
            text="สวัสดี",
            confidence=0.95,
            language="th",
            processing_time_ms=800,
            model_used="mock_asr"
        )
        
        result = await pipeline._perform_mt(asr_result)
        
        assert result is not None
        assert result.source_text == "สวัสดี"
        assert result.target_text == "Hello"
        assert pipeline.metrics.total_mt_requests == 1
    
    @pytest.mark.asyncio
    async def test_perform_mt_timeout(self, pipeline):
        """Test MT processing timeout."""
        # Mock MT to take too long
        async def slow_mt(asr_result):
            await asyncio.sleep(1.0)  # Longer than timeout
            return pipeline.mt_backend.translate_from_asr(asr_result)
        
        with patch.object(pipeline, '_mt_with_timeout', side_effect=slow_mt):
            asr_result = ASRResult(
                text="สวัสดี",
                confidence=0.95,
                language="th",
                processing_time_ms=800,
                model_used="mock_asr"
            )
            
            result = await pipeline._perform_mt(asr_result)
            
            assert result is None
    
    def test_add_remove_callbacks(self, pipeline):
        """Test adding and removing callbacks."""
        def result_callback(result):
            pass
        
        def error_callback(error_type, error):
            pass
        
        def metrics_callback(metrics):
            pass
        
        # Add callbacks
        pipeline.add_result_callback(result_callback)
        pipeline.add_error_callback(error_callback)
        pipeline.add_metrics_callback(metrics_callback)
        
        assert len(pipeline.result_callbacks) == 1
        assert len(pipeline.error_callbacks) == 1
        assert len(pipeline.metrics_callbacks) == 1
        
        # Remove callback
        pipeline.remove_result_callback(result_callback)
        assert len(pipeline.result_callbacks) == 0
    
    def test_metrics_tracking(self, pipeline):
        """Test metrics tracking functionality."""
        # Update processing times
        pipeline._update_processing_times(100.0)
        pipeline._update_processing_times(200.0)
        pipeline._update_processing_times(150.0)
        
        assert len(pipeline.processing_times) == 3
        assert pipeline.metrics.average_latency_ms == 150.0
        
        # Update ASR latency
        pipeline._update_asr_latency(800)
        assert pipeline.metrics.average_asr_latency_ms == 800.0
        
        pipeline._update_asr_latency(1000)
        # Should be weighted average: 800 * 0.9 + 1000 * 0.1 = 820
        assert pipeline.metrics.average_asr_latency_ms == 820.0
        
        # Update MT latency
        pipeline._update_mt_latency(300)
        assert pipeline.metrics.average_mt_latency_ms == 300.0
    
    def test_result_caching(self, pipeline):
        """Test result caching functionality."""
        result = ProcessingResult(
            session_id="test-session",
            audio_chunk=Mock(),
            asr_result=Mock(),
            translation_result=Mock(),
            total_processing_time_ms=1000,
            success=True
        )
        
        # Cache result
        pipeline.result_cache["test-session"] = result
        
        # Retrieve cached result
        cached_result = pipeline.get_cached_result("test-session")
        assert cached_result is not None
        assert cached_result.session_id == "test-session"
        
        # Test cache miss
        missing_result = pipeline.get_cached_result("nonexistent")
        assert missing_result is None
        
        # Clear cache
        pipeline.clear_cache()
        assert len(pipeline.result_cache) == 0
    
    @pytest.mark.asyncio
    async def test_health_check(self, pipeline):
        """Test pipeline health check."""
        health = await pipeline.health_check()
        
        assert "is_running" in health
        assert "is_processing" in health
        assert "audio_processor" in health
        assert "asr_backend" in health
        assert "mt_backend" in health
        assert "metrics" in health
        assert "cache_size" in health
        assert "active_tasks" in health
        
        # Check metrics structure
        metrics = health["metrics"]
        assert "total_translations" in metrics
        assert "success_rate" in metrics
        assert "average_latency_ms" in metrics
        assert "current_throughput" in metrics
        assert "error_rate" in metrics


class TestProcessingPipelineContext:
    """Test processing pipeline context manager."""
    
    @pytest.mark.asyncio
    async def test_pipeline_context_success(self):
        """Test successful pipeline context usage."""
        mock_audio = Mock()
        mock_audio.start_capture.return_value = True
        mock_audio.stop_capture.return_value = None
        mock_audio.get_health_status.return_value = {"status": "healthy"}
        
        mock_asr = Mock()
        mock_asr.is_model_loaded.return_value = True
        mock_asr.get_supported_languages.return_value = ["th"]
        mock_asr.get_health_status.return_value = {"status": "healthy"}
        
        mock_mt = Mock()
        mock_mt.is_model_loaded.return_value = True
        mock_mt.get_supported_pairs.return_value = [("th", "en")]
        mock_mt.get_health_status.return_value = {"status": "healthy"}
        
        async with processing_pipeline_context(mock_audio, mock_asr, mock_mt) as pipeline:
            assert pipeline is not None
            assert pipeline.is_running is True
        
        # Pipeline should be stopped after context exit
        assert pipeline.is_running is False
    
    @pytest.mark.asyncio
    async def test_pipeline_context_start_failure(self):
        """Test pipeline context with start failure."""
        mock_audio = Mock()
        mock_audio.start_capture.return_value = False  # Simulate failure
        
        mock_asr = Mock()
        mock_asr.is_model_loaded.return_value = True
        mock_asr.get_supported_languages.return_value = ["th"]
        
        mock_mt = Mock()
        mock_mt.is_model_loaded.return_value = True
        mock_mt.get_supported_pairs.return_value = [("th", "en")]
        
        with pytest.raises(RuntimeError, match="Failed to start processing pipeline"):
            async with processing_pipeline_context(mock_audio, mock_asr, mock_mt) as pipeline:
                pass


class TestIntegrationScenarios:
    """Integration test scenarios for the processing pipeline."""
    
    @pytest.mark.asyncio
    async def test_end_to_end_processing_flow(self):
        """Test complete end-to-end processing flow."""
        # Setup mock components
        mock_audio = Mock()
        mock_audio.start_capture.return_value = True
        mock_audio.stop_capture.return_value = None
        mock_audio.get_health_status.return_value = {"status": "healthy"}
        
        # Create realistic audio chunk
        audio_chunk = AudioChunk(
            data=np.random.rand(1600).astype(np.float32),  # 100ms at 16kHz
            sample_rate=16000,
            timestamp=datetime.now().timestamp(),
            duration_ms=100,
            is_speech=True,
            audio_level=0.7
        )
        mock_audio.get_audio_chunk.return_value = audio_chunk
        
        # Setup ASR backend
        mock_asr = Mock()
        mock_asr.is_model_loaded.return_value = True
        mock_asr.get_supported_languages.return_value = ["th", "en"]
        mock_asr.get_health_status.return_value = {"status": "healthy"}
        
        asr_result = ASRResult(
            text="สวัสดีครับ",
            confidence=0.92,
            language="th",
            processing_time_ms=850,
            model_used="pythaiASR",
            alternatives=["สวัสดีค่ะ", "สวัสดี"]
        )
        mock_asr.transcribe.return_value = asr_result
        
        # Setup MT backend
        mock_mt = Mock()
        mock_mt.is_model_loaded.return_value = True
        mock_mt.get_supported_pairs.return_value = [("th", "en"), ("en", "th")]
        mock_mt.get_health_status.return_value = {"status": "healthy"}
        
        translation_result = TranslationResult(
            source_text="สวัสดีครับ",
            target_text="Hello sir",
            source_lang="th",
            target_lang="en",
            confidence=0.89,
            processing_time_ms=320,
            model_used="marianmt_opus",
            alternatives=["Hello", "Hi sir"]
        )
        mock_mt.translate_from_asr.return_value = translation_result
        
        # Create pipeline with test configuration
        config = PipelineConfig(
            max_concurrent_processing=1,
            audio_chunk_timeout_ms=1000,
            asr_timeout_ms=2000,
            mt_timeout_ms=1000,
            min_confidence_threshold=0.7,
            enable_batch_processing=False,
            enable_result_caching=True,
            retry_attempts=1
        )
        
        pipeline = ProcessingPipeline(
            audio_processor=mock_audio,
            asr_backend=mock_asr,
            mt_backend=mock_mt,
            config=config
        )
        
        # Setup result collection
        results = []
        pipeline.add_result_callback(lambda result: results.append(result))
        
        # Process the audio chunk
        await pipeline._process_audio_chunk(audio_chunk)
        
        # Verify results
        assert len(results) == 1
        result = results[0]
        
        assert result.success is True
        assert result.error_message is None
        assert result.asr_result.text == "สวัสดีครับ"
        assert result.asr_result.confidence == 0.92
        assert result.translation_result.target_text == "Hello sir"
        assert result.translation_result.confidence == 0.89
        assert result.total_processing_time_ms > 0
        
        # Verify component interactions
        mock_asr.transcribe.assert_called_once_with(audio_chunk)
        mock_mt.translate_from_asr.assert_called_once_with(asr_result)
        
        # Verify metrics were updated
        assert pipeline.metrics.total_asr_requests == 1
        assert pipeline.metrics.total_mt_requests == 1
        assert pipeline.metrics.successful_translations == 1
        assert pipeline.metrics.failed_translations == 0
    
    @pytest.mark.asyncio
    async def test_error_recovery_and_retry_logic(self):
        """Test error recovery and retry logic."""
        # Setup components with intermittent failures
        mock_audio = Mock()
        mock_audio.start_capture.return_value = True
        mock_audio.get_health_status.return_value = {"status": "healthy"}
        
        mock_asr = Mock()
        mock_asr.is_model_loaded.return_value = True
        mock_asr.get_supported_languages.return_value = ["th"]
        mock_asr.get_health_status.return_value = {"status": "healthy"}
        
        # First call fails, second succeeds
        mock_asr.transcribe.side_effect = [
            Exception("Temporary ASR failure"),
            ASRResult(
                text="สวัสดี",
                confidence=0.9,
                language="th",
                processing_time_ms=800,
                model_used="pythaiASR"
            )
        ]
        
        mock_mt = Mock()
        mock_mt.is_model_loaded.return_value = True
        mock_mt.get_supported_pairs.return_value = [("th", "en")]
        mock_mt.get_health_status.return_value = {"status": "healthy"}
        mock_mt.translate_from_asr.return_value = TranslationResult(
            source_text="สวัสดี",
            target_text="Hello",
            source_lang="th",
            target_lang="en",
            confidence=0.85,
            processing_time_ms=300,
            model_used="marianmt"
        )
        
        # Configure with retry
        config = PipelineConfig(retry_attempts=2, retry_delay_ms=10)
        
        pipeline = ProcessingPipeline(
            audio_processor=mock_audio,
            asr_backend=mock_asr,
            mt_backend=mock_mt,
            config=config
        )
        
        audio_chunk = AudioChunk(
            data=np.array([0.1, 0.2]),
            sample_rate=16000,
            timestamp=1.0,
            duration_ms=100,
            is_speech=True,
            audio_level=0.5
        )
        
        # Should succeed on retry
        result = await pipeline._perform_asr(audio_chunk)
        
        assert result is not None
        assert result.text == "สวัสดี"
        assert mock_asr.transcribe.call_count == 2  # First failed, second succeeded