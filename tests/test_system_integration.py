"""System integration tests for complete application functionality."""

import pytest
import asyncio
import time
import tempfile
import json
from pathlib import Path
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from datetime import datetime

from src.app_orchestrator import ApplicationOrchestrator, application_context
from src.processing_pipeline import ProcessingPipeline, PipelineConfig
from src.audio.data_models import AudioChunk, ASRResult, TranslationResult
from src.config.schemas import ApplicationConfig


@pytest.mark.integration
class TestCompleteSystemIntegration:
    """Test complete system integration scenarios."""
    
    @pytest.fixture
    def temp_config_file(self):
        """Create temporary configuration file for testing."""
        config_data = {
            "asr": {
                "primary_model": "pythaiASR",
                "fallback_models": ["thonburian_whisper", "faster_whisper"],
                "device_preference": "cpu",
                "confidence_threshold": 0.7,
                "max_processing_time_ms": 1500
            },
            "mt": {
                "primary_model": "marianmt_opus",
                "fallback_models": ["m2m_100", "nllb_200"],
                "device_preference": "cpu",
                "confidence_threshold": 0.8,
                "max_processing_time_ms": 500
            },
            "audio": {
                "sample_rate": 16000,
                "buffer_size": 4096,
                "channels": 1,
                "device_id": None,
                "noise_reduction": True,
                "auto_gain_control": True
            },
            "models": {
                "max_memory_usage_gb": 8,
                "model_cache_size": 3,
                "enable_gpu": False
            },
            "monitoring": {
                "enable_logging": True,
                "log_level": "INFO",
                "enable_metrics": True
            }
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(config_data, f, indent=2)
            temp_path = Path(f.name)
        
        yield temp_path
        
        # Cleanup
        if temp_path.exists():
            temp_path.unlink()
    
    @pytest.fixture
    def complete_mock_system(self):
        """Create complete mock system for integration testing."""
        # Mock configuration manager
        mock_config_manager = Mock()
        mock_config = Mock(spec=ApplicationConfig)
        mock_config.asr = Mock()
        mock_config.mt = Mock()
        mock_config.audio = Mock()
        mock_config.models = Mock()
        mock_config.monitoring = Mock()
        mock_config.validate.return_value = []
        mock_config_manager.config = mock_config
        mock_config_manager.add_config_watcher = Mock()
        mock_config_manager.save_config = Mock(return_value=True)
        
        # Mock all system components
        mocks = {}
        
        # Error recovery manager
        mocks['error_recovery'] = Mock()
        
        # Monitoring manager
        mocks['monitoring'] = AsyncMock()
        mocks['monitoring'].start = AsyncMock()
        mocks['monitoring'].shutdown = AsyncMock()
        mocks['monitoring'].get_system_health.return_value = True
        mocks['monitoring'].add_alert_callback = Mock()
        mocks['monitoring'].collect_metrics = AsyncMock()
        mocks['monitoring'].get_memory_usage.return_value = 0.6
        
        # Model manager
        mocks['model'] = AsyncMock()
        mocks['model'].initialize = AsyncMock(return_value=True)
        mocks['model'].shutdown = AsyncMock()
        mocks['model'].health_check = AsyncMock(return_value=True)
        mocks['model'].optimize_cache = AsyncMock()
        mocks['model'].check_model_health = AsyncMock()
        mocks['model'].cleanup_unused_models = AsyncMock()
        
        # Audio processor
        mocks['audio'] = AsyncMock()
        mocks['audio'].initialize = AsyncMock(return_value=True)
        mocks['audio'].shutdown = AsyncMock()
        mocks['audio'].health_check = AsyncMock(return_value=True)
        mocks['audio'].start_capture = Mock(return_value=True)
        mocks['audio'].stop_capture = Mock()
        mocks['audio'].optimize_buffers = AsyncMock()
        mocks['audio'].cleanup_buffers = AsyncMock()
        mocks['audio'].get_audio_chunk = Mock(return_value=None)
        
        # ASR manager
        mocks['asr'] = AsyncMock()
        mocks['asr'].initialize = AsyncMock(return_value=True)
        mocks['asr'].shutdown = AsyncMock()
        mocks['asr'].health_check = AsyncMock(return_value=True)
        mocks['asr'].set_source_language = AsyncMock(return_value=True)
        mocks['asr'].get_primary_backend = AsyncMock()
        
        # ASR backend
        mocks['asr_backend'] = Mock()
        mocks['asr_backend'].is_model_loaded.return_value = True
        mocks['asr_backend'].get_supported_languages.return_value = ["th", "en"]
        mocks['asr_backend'].get_health_status.return_value = {"status": "healthy"}
        mocks['asr_backend'].transcribe.return_value = ASRResult(
            text="สวัสดีครับ",
            confidence=0.95,
            language="th",
            processing_time_ms=800,
            model_used="pythaiASR",
            alternatives=[],
            timestamp=datetime.now()
        )
        mocks['asr'].get_primary_backend.return_value = mocks['asr_backend']
        
        # MT manager
        mocks['mt'] = AsyncMock()
        mocks['mt'].initialize = AsyncMock(return_value=True)
        mocks['mt'].shutdown = AsyncMock()
        mocks['mt'].health_check = AsyncMock(return_value=True)
        mocks['mt'].set_language_pair = AsyncMock(return_value=True)
        mocks['mt'].get_primary_backend = AsyncMock()
        
        # MT backend
        mocks['mt_backend'] = Mock()
        mocks['mt_backend'].is_model_loaded.return_value = True
        mocks['mt_backend'].get_supported_pairs.return_value = [("th", "en"), ("en", "th")]
        mocks['mt_backend'].get_health_status.return_value = {"status": "healthy"}
        mocks['mt_backend'].translate_from_asr.return_value = TranslationResult(
            source_text="สวัสดีครับ",
            target_text="Hello sir",
            source_lang="th",
            target_lang="en",
            confidence=0.92,
            processing_time_ms=300,
            model_used="marianmt_opus",
            alternatives=[],
            timestamp=datetime.now()
        )
        mocks['mt'].get_primary_backend.return_value = mocks['mt_backend']
        
        # GUI application
        mocks['gui'] = Mock()
        mocks['gui'].setup_application = Mock()
        mocks['gui'].create_main_window = Mock()
        mocks['gui'].main_window = Mock()
        mocks['gui'].main_window.start_listening = Mock()
        mocks['gui'].main_window.stop_listening = Mock()
        mocks['gui'].main_window.language_changed = Mock()
        mocks['gui'].main_window.settings_requested = Mock()
        mocks['gui'].run = Mock(return_value=0)
        
        return {
            'config_manager': mock_config_manager,
            'mocks': mocks
        }
    
    @pytest.mark.asyncio
    async def test_application_startup_and_shutdown_sequence(
        self, 
        temp_config_file, 
        complete_mock_system
    ):
        """Test complete application startup and shutdown sequence."""
        config_manager = complete_mock_system['config_manager']
        mocks = complete_mock_system['mocks']
        
        with patch('src.app_orchestrator.get_config_manager', return_value=config_manager):
            # Patch all component classes
            with patch('src.app_orchestrator.ErrorRecoveryManager', return_value=mocks['error_recovery']), \
                 patch('src.app_orchestrator.MonitoringManager', return_value=mocks['monitoring']), \
                 patch('src.app_orchestrator.ModelManager', return_value=mocks['model']), \
                 patch('src.app_orchestrator.AudioProcessor', return_value=mocks['audio']), \
                 patch('src.app_orchestrator.ASRManager', return_value=mocks['asr']), \
                 patch('src.app_orchestrator.MTManager', return_value=mocks['mt']), \
                 patch('src.app_orchestrator.InterpretationApp', return_value=mocks['gui']):
                
                # Mock threading for GUI
                with patch('threading.Thread') as mock_thread:
                    mock_thread_instance = Mock()
                    mock_thread.return_value = mock_thread_instance
                    mock_thread_instance.is_alive.return_value = False
                    mock_thread_instance.start = Mock()
                    mock_thread_instance.join = Mock()
                    
                    # Test startup sequence
                    orchestrator = ApplicationOrchestrator(temp_config_file)
                    
                    startup_start = time.time()
                    init_result = await orchestrator.initialize()
                    startup_time = time.time() - startup_start
                    
                    # Verify startup success and timing
                    assert init_result is True
                    assert orchestrator.state.startup_complete is True
                    assert startup_time < 15.0  # Should start within 15 seconds
                    
                    # Verify initialization sequence
                    mocks['monitoring'].start.assert_called_once()
                    mocks['model'].initialize.assert_called_once()
                    mocks['audio'].initialize.assert_called_once()
                    mocks['asr'].initialize.assert_called_once()
                    mocks['mt'].initialize.assert_called_once()
                    
                    # Verify GUI setup
                    mocks['gui'].setup_application.assert_called_once()
                    mocks['gui'].create_main_window.assert_called_once()
                    
                    # Verify health checks were performed
                    mocks['model'].health_check.assert_called_once()
                    mocks['asr'].health_check.assert_called_once()
                    mocks['mt'].health_check.assert_called_once()
                    mocks['audio'].health_check.assert_called_once()
                    
                    # Test shutdown sequence
                    shutdown_start = time.time()
                    await orchestrator.shutdown()
                    shutdown_time = time.time() - shutdown_start
                    
                    # Verify shutdown success and timing
                    assert orchestrator.state.shutdown_requested is True
                    assert orchestrator.state.is_running is False
                    assert shutdown_time < 10.0  # Should shutdown within 10 seconds
                    
                    # Verify shutdown sequence
                    mocks['audio'].shutdown.assert_called_once()
                    mocks['asr'].shutdown.assert_called_once()
                    mocks['mt'].shutdown.assert_called_once()
                    mocks['model'].shutdown.assert_called_once()
                    mocks['monitoring'].shutdown.assert_called_once()
                    
                    # Verify configuration was saved
                    config_manager.save_config.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_end_to_end_translation_workflow(self, complete_mock_system):
        """Test complete end-to-end translation workflow."""
        config_manager = complete_mock_system['config_manager']
        mocks = complete_mock_system['mocks']
        
        with patch('src.app_orchestrator.get_config_manager', return_value=config_manager):
            with patch('src.app_orchestrator.ErrorRecoveryManager', return_value=mocks['error_recovery']), \
                 patch('src.app_orchestrator.MonitoringManager', return_value=mocks['monitoring']), \
                 patch('src.app_orchestrator.ModelManager', return_value=mocks['model']), \
                 patch('src.app_orchestrator.AudioProcessor', return_value=mocks['audio']), \
                 patch('src.app_orchestrator.ASRManager', return_value=mocks['asr']), \
                 patch('src.app_orchestrator.MTManager', return_value=mocks['mt']), \
                 patch('src.app_orchestrator.InterpretationApp', return_value=mocks['gui']):
                
                with patch('threading.Thread') as mock_thread:
                    mock_thread_instance = Mock()
                    mock_thread.return_value = mock_thread_instance
                    mock_thread_instance.is_alive.return_value = False
                    
                    orchestrator = ApplicationOrchestrator()
                    await orchestrator.initialize()
                    
                    # Test complete workflow
                    # 1. Start listening
                    listen_result = await orchestrator.start_listening()
                    assert listen_result is True
                    assert orchestrator.state.is_listening is True
                    
                    # Verify audio capture started
                    mocks['audio'].start_capture.assert_called_once()
                    
                    # 2. Simulate processing pipeline operation
                    pipeline = orchestrator.processing_pipeline
                    assert pipeline is not None
                    
                    # Create test audio chunk
                    audio_chunk = AudioChunk(
                        data=np.random.rand(1600).astype(np.float32),
                        sample_rate=16000,
                        timestamp=datetime.now().timestamp(),
                        duration_ms=100,
                        is_speech=True,
                        audio_level=0.7
                    )
                    
                    # Process through pipeline
                    results = []
                    pipeline.add_result_callback(lambda result: results.append(result))
                    
                    await pipeline._process_audio_chunk(audio_chunk)
                    
                    # Verify processing occurred
                    assert len(results) == 1
                    result = results[0]
                    assert result.success is True
                    assert result.asr_result is not None
                    assert result.translation_result is not None
                    assert result.asr_result.text == "สวัสดีครับ"
                    assert result.translation_result.target_text == "Hello sir"
                    
                    # Verify ASR and MT were called
                    mocks['asr_backend'].transcribe.assert_called_once()
                    mocks['mt_backend'].translate_from_asr.assert_called_once()
                    
                    # 3. Change language pair
                    lang_result = await orchestrator.change_language_pair("en", "th")
                    assert lang_result is True
                    assert orchestrator.state.current_language_pair == ("en", "th")
                    
                    # Verify language change was propagated
                    mocks['asr'].set_source_language.assert_called_with("en")
                    mocks['mt'].set_language_pair.assert_called_with("en", "th")
                    
                    # 4. Stop listening
                    stop_result = await orchestrator.stop_listening()
                    assert stop_result is True
                    assert orchestrator.state.is_listening is False
                    
                    # Verify audio capture stopped
                    mocks['audio'].stop_capture.assert_called_once()
                    
                    await orchestrator.shutdown()
    
    @pytest.mark.asyncio
    async def test_configuration_management_and_updates(self, temp_config_file, complete_mock_system):
        """Test configuration management and runtime updates."""
        config_manager = complete_mock_system['config_manager']
        mocks = complete_mock_system['mocks']
        
        # Track configuration changes
        config_changes = []
        
        def mock_config_watcher(config_path, changes):
            config_changes.append((config_path, changes))
        
        config_manager.add_config_watcher.side_effect = lambda callback: callback
        
        with patch('src.app_orchestrator.get_config_manager', return_value=config_manager):
            with patch('src.app_orchestrator.ErrorRecoveryManager', return_value=mocks['error_recovery']), \
                 patch('src.app_orchestrator.MonitoringManager', return_value=mocks['monitoring']), \
                 patch('src.app_orchestrator.ModelManager', return_value=mocks['model']), \
                 patch('src.app_orchestrator.AudioProcessor', return_value=mocks['audio']), \
                 patch('src.app_orchestrator.ASRManager', return_value=mocks['asr']), \
                 patch('src.app_orchestrator.MTManager', return_value=mocks['mt']), \
                 patch('src.app_orchestrator.InterpretationApp', return_value=mocks['gui']):
                
                with patch('threading.Thread') as mock_thread:
                    mock_thread_instance = Mock()
                    mock_thread.return_value = mock_thread_instance
                    mock_thread_instance.is_alive.return_value = False
                    
                    orchestrator = ApplicationOrchestrator(temp_config_file)
                    await orchestrator.initialize()
                    
                    # Verify configuration watcher was set up
                    config_manager.add_config_watcher.assert_called_once()
                    
                    # Test configuration validation
                    validation_errors = config_manager.config.validate()
                    assert validation_errors == []
                    
                    # Test configuration summary
                    summary = config_manager.get_config_summary()
                    assert summary is not None
                    
                    # Simulate configuration change
                    new_config_data = {
                        "asr": {"confidence_threshold": 0.8},
                        "mt": {"confidence_threshold": 0.9}
                    }
                    
                    # Simulate configuration update callback
                    if hasattr(orchestrator, '_on_config_changed'):
                        await orchestrator._on_config_changed(new_config_data)
                    
                    await orchestrator.shutdown()
                    
                    # Verify configuration was saved on shutdown
                    config_manager.save_config.assert_called()
    
    @pytest.mark.asyncio
    async def test_error_handling_and_recovery_integration(self, complete_mock_system):
        """Test integrated error handling and recovery across all components."""
        config_manager = complete_mock_system['config_manager']
        mocks = complete_mock_system['mocks']
        
        # Introduce controlled failures
        failure_scenarios = []
        
        # ASR failure scenario
        def asr_with_failure(audio_chunk):
            if len(failure_scenarios) == 0:
                failure_scenarios.append("asr_failure")
                raise Exception("Simulated ASR failure")
            return ASRResult(
                text="สวัสดีครับ",
                confidence=0.95,
                language="th",
                processing_time_ms=800,
                model_used="pythaiASR",
                alternatives=[],
                timestamp=datetime.now()
            )
        
        mocks['asr_backend'].transcribe.side_effect = asr_with_failure
        
        # MT failure scenario
        def mt_with_failure(asr_result):
            if len(failure_scenarios) == 1:
                failure_scenarios.append("mt_failure")
                raise Exception("Simulated MT failure")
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
        
        mocks['mt_backend'].translate_from_asr.side_effect = mt_with_failure
        
        with patch('src.app_orchestrator.get_config_manager', return_value=config_manager):
            with patch('src.app_orchestrator.ErrorRecoveryManager', return_value=mocks['error_recovery']), \
                 patch('src.app_orchestrator.MonitoringManager', return_value=mocks['monitoring']), \
                 patch('src.app_orchestrator.ModelManager', return_value=mocks['model']), \
                 patch('src.app_orchestrator.AudioProcessor', return_value=mocks['audio']), \
                 patch('src.app_orchestrator.ASRManager', return_value=mocks['asr']), \
                 patch('src.app_orchestrator.MTManager', return_value=mocks['mt']), \
                 patch('src.app_orchestrator.InterpretationApp', return_value=mocks['gui']):
                
                with patch('threading.Thread') as mock_thread:
                    mock_thread_instance = Mock()
                    mock_thread.return_value = mock_thread_instance
                    mock_thread_instance.is_alive.return_value = False
                    
                    orchestrator = ApplicationOrchestrator()
                    await orchestrator.initialize()
                    
                    pipeline = orchestrator.processing_pipeline
                    results = []
                    errors = []
                    
                    pipeline.add_result_callback(lambda result: results.append(result))
                    pipeline.add_error_callback(lambda error_type, error: errors.append((error_type, error)))
                    
                    # Process chunks that will trigger failures
                    for i in range(3):
                        audio_chunk = AudioChunk(
                            data=np.random.rand(1600).astype(np.float32),
                            sample_rate=16000,
                            timestamp=datetime.now().timestamp(),
                            duration_ms=100,
                            is_speech=True,
                            audio_level=0.7
                        )
                        
                        await pipeline._process_audio_chunk(audio_chunk)
                    
                    # Verify error handling
                    assert len(results) == 3
                    
                    # First result should fail due to ASR error
                    assert results[0].success is False
                    assert "ASR failure" in results[0].error_message
                    
                    # Second result should fail due to MT error
                    assert results[1].success is False
                    assert "MT failure" in results[1].error_message
                    
                    # Third result should succeed (no more failures)
                    assert results[2].success is True
                    assert results[2].asr_result is not None
                    assert results[2].translation_result is not None
                    
                    # Verify error recovery was attempted
                    assert len(failure_scenarios) == 2
                    
                    await orchestrator.shutdown()
    
    @pytest.mark.asyncio
    async def test_performance_monitoring_integration(self, complete_mock_system):
        """Test integrated performance monitoring across all components."""
        config_manager = complete_mock_system['config_manager']
        mocks = complete_mock_system['mocks']
        
        # Track performance metrics
        metrics_collected = []
        
        def mock_collect_metrics():
            metrics_collected.append({
                "timestamp": datetime.now(),
                "cpu_usage": 45.5,
                "memory_usage": 62.3,
                "gpu_usage": 0.0,  # CPU-only test
                "active_models": ["pythaiASR", "marianmt_opus"]
            })
        
        mocks['monitoring'].collect_metrics.side_effect = mock_collect_metrics
        
        # Track system alerts
        alerts_received = []
        
        def mock_add_alert_callback(callback):
            def trigger_alert(alert_type, message):
                alerts_received.append((alert_type, message))
                callback(alert_type, message)
            return trigger_alert
        
        mocks['monitoring'].add_alert_callback.side_effect = mock_add_alert_callback
        
        with patch('src.app_orchestrator.get_config_manager', return_value=config_manager):
            with patch('src.app_orchestrator.ErrorRecoveryManager', return_value=mocks['error_recovery']), \
                 patch('src.app_orchestrator.MonitoringManager', return_value=mocks['monitoring']), \
                 patch('src.app_orchestrator.ModelManager', return_value=mocks['model']), \
                 patch('src.app_orchestrator.AudioProcessor', return_value=mocks['audio']), \
                 patch('src.app_orchestrator.ASRManager', return_value=mocks['asr']), \
                 patch('src.app_orchestrator.MTManager', return_value=mocks['mt']), \
                 patch('src.app_orchestrator.InterpretationApp', return_value=mocks['gui']):
                
                with patch('threading.Thread') as mock_thread:
                    mock_thread_instance = Mock()
                    mock_thread.return_value = mock_thread_instance
                    mock_thread_instance.is_alive.return_value = False
                    
                    orchestrator = ApplicationOrchestrator()
                    await orchestrator.initialize()
                    
                    # Start background monitoring
                    orchestrator.state.is_running = True
                    
                    # Simulate monitoring task
                    monitoring_task = asyncio.create_task(orchestrator._monitoring_task())
                    
                    # Let monitoring run briefly
                    await asyncio.sleep(0.1)
                    
                    # Cancel monitoring task
                    monitoring_task.cancel()
                    try:
                        await monitoring_task
                    except asyncio.CancelledError:
                        pass
                    
                    # Verify monitoring was active
                    mocks['monitoring'].collect_metrics.assert_called()
                    assert len(metrics_collected) > 0
                    
                    # Test performance optimization
                    await orchestrator._optimize_performance()
                    
                    # Verify optimization methods were called
                    mocks['model'].optimize_cache.assert_called_once()
                    mocks['audio'].optimize_buffers.assert_called_once()
                    
                    # Test memory cleanup trigger
                    mocks['monitoring'].get_memory_usage.return_value = 0.9  # High memory usage
                    
                    await orchestrator._optimize_performance()
                    
                    # Verify cleanup was triggered
                    mocks['model'].cleanup_unused_models.assert_called_once()
                    mocks['audio'].cleanup_buffers.assert_called_once()
                    
                    await orchestrator.shutdown()
    
    @pytest.mark.asyncio
    async def test_application_context_manager(self, complete_mock_system):
        """Test application context manager for proper resource management."""
        config_manager = complete_mock_system['config_manager']
        mocks = complete_mock_system['mocks']
        
        with patch('src.app_orchestrator.get_config_manager', return_value=config_manager):
            with patch('src.app_orchestrator.ErrorRecoveryManager', return_value=mocks['error_recovery']), \
                 patch('src.app_orchestrator.MonitoringManager', return_value=mocks['monitoring']), \
                 patch('src.app_orchestrator.ModelManager', return_value=mocks['model']), \
                 patch('src.app_orchestrator.AudioProcessor', return_value=mocks['audio']), \
                 patch('src.app_orchestrator.ASRManager', return_value=mocks['asr']), \
                 patch('src.app_orchestrator.MTManager', return_value=mocks['mt']), \
                 patch('src.app_orchestrator.InterpretationApp', return_value=mocks['gui']):
                
                with patch('threading.Thread') as mock_thread:
                    mock_thread_instance = Mock()
                    mock_thread.return_value = mock_thread_instance
                    mock_thread_instance.is_alive.return_value = False
                    
                    # Test successful context usage
                    async with application_context() as orchestrator:
                        assert orchestrator is not None
                        assert orchestrator.state.startup_complete is True
                        
                        # Verify initialization occurred
                        mocks['monitoring'].start.assert_called_once()
                        mocks['model'].initialize.assert_called_once()
                        
                        # Test operations within context
                        listen_result = await orchestrator.start_listening()
                        assert listen_result is True
                        
                        stop_result = await orchestrator.stop_listening()
                        assert stop_result is True
                    
                    # Verify cleanup occurred after context exit
                    mocks['audio'].shutdown.assert_called_once()
                    mocks['asr'].shutdown.assert_called_once()
                    mocks['mt'].shutdown.assert_called_once()
                    mocks['model'].shutdown.assert_called_once()
                    mocks['monitoring'].shutdown.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_multi_language_pair_support(self, complete_mock_system):
        """Test support for multiple language pairs and switching."""
        config_manager = complete_mock_system['config_manager']
        mocks = complete_mock_system['mocks']
        
        # Setup multi-language support
        mocks['asr_backend'].get_supported_languages.return_value = ["th", "en", "zh", "ja"]
        mocks['mt_backend'].get_supported_pairs.return_value = [
            ("th", "en"), ("en", "th"),
            ("zh", "en"), ("en", "zh"),
            ("ja", "en"), ("en", "ja")
        ]
        
        # Track language changes
        language_changes = []
        
        def track_asr_language_change(language):
            language_changes.append(("asr", language))
            return True
        
        def track_mt_language_change(source, target):
            language_changes.append(("mt", source, target))
            return True
        
        mocks['asr'].set_source_language.side_effect = track_asr_language_change
        mocks['mt'].set_language_pair.side_effect = track_mt_language_change
        
        with patch('src.app_orchestrator.get_config_manager', return_value=config_manager):
            with patch('src.app_orchestrator.ErrorRecoveryManager', return_value=mocks['error_recovery']), \
                 patch('src.app_orchestrator.MonitoringManager', return_value=mocks['monitoring']), \
                 patch('src.app_orchestrator.ModelManager', return_value=mocks['model']), \
                 patch('src.app_orchestrator.AudioProcessor', return_value=mocks['audio']), \
                 patch('src.app_orchestrator.ASRManager', return_value=mocks['asr']), \
                 patch('src.app_orchestrator.MTManager', return_value=mocks['mt']), \
                 patch('src.app_orchestrator.InterpretationApp', return_value=mocks['gui']):
                
                with patch('threading.Thread') as mock_thread:
                    mock_thread_instance = Mock()
                    mock_thread.return_value = mock_thread_instance
                    mock_thread_instance.is_alive.return_value = False
                    
                    orchestrator = ApplicationOrchestrator()
                    await orchestrator.initialize()
                    
                    # Test language pair changes
                    language_pairs_to_test = [
                        ("en", "th"),
                        ("zh", "en"),
                        ("ja", "en"),
                        ("th", "en")  # Back to original
                    ]
                    
                    for source, target in language_pairs_to_test:
                        result = await orchestrator.change_language_pair(source, target)
                        assert result is True
                        assert orchestrator.state.current_language_pair == (source, target)
                    
                    # Verify all language changes were tracked
                    assert len(language_changes) == len(language_pairs_to_test) * 2  # ASR + MT changes
                    
                    # Verify language changes were propagated correctly
                    for i, (source, target) in enumerate(language_pairs_to_test):
                        asr_change = language_changes[i * 2]
                        mt_change = language_changes[i * 2 + 1]
                        
                        assert asr_change == ("asr", source)
                        assert mt_change == ("mt", source, target)
                    
                    await orchestrator.shutdown()


@pytest.mark.integration
class TestSystemReliabilityAndRecovery:
    """Test system reliability and recovery mechanisms."""
    
    @pytest.mark.asyncio
    async def test_graceful_degradation_under_component_failures(self):
        """Test graceful degradation when components fail."""
        # This test would verify that the system continues to operate
        # even when some components fail, by using fallback mechanisms
        pass
    
    @pytest.mark.asyncio
    async def test_automatic_recovery_from_transient_failures(self):
        """Test automatic recovery from transient failures."""
        # This test would verify that the system can recover automatically
        # from temporary failures without user intervention
        pass
    
    @pytest.mark.asyncio
    async def test_data_consistency_during_failures(self):
        """Test that data remains consistent during failures."""
        # This test would verify that partial processing doesn't leave
        # the system in an inconsistent state
        pass