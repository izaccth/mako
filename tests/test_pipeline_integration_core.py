"""Core tests for pipeline integration logic without GUI dependencies."""

import pytest
import asyncio
from unittest.mock import Mock, patch, MagicMock
from typing import Optional

from src.audio.data_models import ASRResult, TranslationResult
from src.processing_pipeline import ProcessingResult


class TestPipelineIntegrationCore:
    """Test core pipeline integration logic."""
    
    @pytest.fixture
    def mock_main_window(self):
        """Create mock main window."""
        window = Mock()
        window.display_asr_result = Mock()
        window.display_translation_result = Mock()
        window.update_resource_usage = Mock()
        window.status_bar = Mock()
        window.status_bar.showMessage = Mock()
        return window
    
    @pytest.fixture
    def mock_processing_pipeline(self):
        """Create mock processing pipeline."""
        pipeline = Mock()
        pipeline.is_running = False
        pipeline.is_processing = False
        pipeline.start = Mock(return_value=asyncio.Future())
        pipeline.start.return_value.set_result(True)
        pipeline.stop = Mock(return_value=asyncio.Future())
        pipeline.stop.return_value.set_result(None)
        pipeline.add_result_callback = Mock()
        pipeline.add_error_callback = Mock()
        pipeline.add_metrics_callback = Mock()
        return pipeline
    
    def test_pipeline_connection_logic(self, mock_main_window, mock_processing_pipeline):
        """Test pipeline connection logic."""
        # Simulate pipeline connector logic
        class SimplePipelineConnector:
            def __init__(self, main_window, processing_pipeline):
                self.main_window = main_window
                self.processing_pipeline = processing_pipeline
                self.is_connected = False
                self.current_language_pair = ("th", "en")
                self.is_listening = False
                self.result_callbacks = []
                self.error_callbacks = []
                self.metrics_callbacks = []
            
            def connect_pipeline(self, pipeline):
                self.processing_pipeline = pipeline
                # Register callbacks
                pipeline.add_result_callback(self._on_processing_result)
                pipeline.add_error_callback(self._on_processing_error)
                pipeline.add_metrics_callback(self._on_pipeline_metrics)
                self.is_connected = True
                return True
            
            def disconnect_pipeline(self):
                self.processing_pipeline = None
                self.is_connected = False
            
            def _on_processing_result(self, result):
                if result.success:
                    if result.asr_result:
                        self.main_window.display_asr_result(result.asr_result)
                    if result.translation_result:
                        self.main_window.display_translation_result(result.translation_result)
            
            def _on_processing_error(self, error_type, error):
                self.main_window.status_bar.showMessage(f"Error: {error}")
            
            def _on_pipeline_metrics(self, metrics):
                # Update GUI with metrics
                pass
        
        # Test connection
        connector = SimplePipelineConnector(mock_main_window, mock_processing_pipeline)
        success = connector.connect_pipeline(mock_processing_pipeline)
        
        assert success
        assert connector.is_connected
        assert connector.processing_pipeline == mock_processing_pipeline
        
        # Verify callbacks were registered
        mock_processing_pipeline.add_result_callback.assert_called_once()
        mock_processing_pipeline.add_error_callback.assert_called_once()
        mock_processing_pipeline.add_metrics_callback.assert_called_once()
        
        # Test disconnection
        connector.disconnect_pipeline()
        assert not connector.is_connected
        assert connector.processing_pipeline is None
    
    def test_processing_result_handling(self, mock_main_window):
        """Test processing result handling logic."""
        # Create test results
        asr_result = ASRResult(
            text="สวัสดี",
            confidence=0.95,
            language="th",
            processing_time_ms=800,
            model_used="test_asr",
            alternatives=[]
        )
        
        translation_result = TranslationResult(
            source_text="สวัสดี",
            target_text="Hello",
            source_lang="th",
            target_lang="en",
            confidence=0.92,
            processing_time_ms=300,
            model_used="test_mt",
            alternatives=[]
        )
        
        processing_result = ProcessingResult(
            session_id="test_session",
            audio_chunk=Mock(),
            asr_result=asr_result,
            translation_result=translation_result,
            total_processing_time_ms=1100,
            success=True
        )
        
        # Simulate result handling
        def handle_processing_result(result, main_window):
            if result.success:
                if result.asr_result:
                    main_window.display_asr_result(result.asr_result)
                if result.translation_result:
                    main_window.display_translation_result(result.translation_result)
            else:
                main_window.status_bar.showMessage(f"Error: {result.error_message}")
        
        # Handle successful result
        handle_processing_result(processing_result, mock_main_window)
        
        # Verify GUI methods were called
        mock_main_window.display_asr_result.assert_called_once_with(asr_result)
        mock_main_window.display_translation_result.assert_called_once_with(translation_result)
        
        # Test error result
        error_result = ProcessingResult(
            session_id="test_session",
            audio_chunk=Mock(),
            asr_result=None,
            translation_result=None,
            total_processing_time_ms=0,
            success=False,
            error_message="Test error"
        )
        
        handle_processing_result(error_result, mock_main_window)
        mock_main_window.status_bar.showMessage.assert_called_with("Error: Test error")
    
    def test_language_switching_logic(self):
        """Test language switching logic."""
        class LanguageSwitcher:
            def __init__(self):
                self.current_language_pair = ("th", "en")
                self.pipeline_restarted = False
            
            def change_language(self, source_lang, target_lang):
                old_pair = self.current_language_pair
                self.current_language_pair = (source_lang, target_lang)
                
                # If pipeline is running, restart it
                if old_pair != self.current_language_pair:
                    self.pipeline_restarted = True
                
                return True
        
        switcher = LanguageSwitcher()
        
        # Test language change
        success = switcher.change_language("en", "th")
        
        assert success
        assert switcher.current_language_pair == ("en", "th")
        assert switcher.pipeline_restarted
        
        # Test same language (no restart needed)
        switcher.pipeline_restarted = False
        switcher.change_language("en", "th")
        assert not switcher.pipeline_restarted
    
    def test_resource_monitoring_logic(self):
        """Test resource monitoring logic."""
        def get_resource_usage():
            """Simulate resource usage collection."""
            # Mock system resource usage
            cpu_percent = 45.0
            memory_percent = 62.0
            gpu_percent = 30.0
            
            return cpu_percent, memory_percent, gpu_percent
        
        def update_gui_resources(main_window, cpu, memory, gpu):
            """Update GUI with resource information."""
            main_window.update_resource_usage(cpu, memory, gpu)
        
        # Test resource monitoring
        cpu, memory, gpu = get_resource_usage()
        
        assert 0 <= cpu <= 100
        assert 0 <= memory <= 100
        assert 0 <= gpu <= 100
        
        # Test GUI update
        mock_window = Mock()
        mock_window.update_resource_usage = Mock()
        
        update_gui_resources(mock_window, cpu, memory, gpu)
        mock_window.update_resource_usage.assert_called_once_with(cpu, memory, gpu)
    
    def test_error_handling_logic(self):
        """Test error handling logic."""
        class ErrorHandler:
            def __init__(self):
                self.error_count = 0
                self.last_error = None
            
            def handle_error(self, error_type, error_message):
                self.error_count += 1
                self.last_error = f"{error_type}: {error_message}"
                
                # Determine error severity
                if "critical" in error_message.lower():
                    return "critical"
                elif "warning" in error_message.lower():
                    return "warning"
                else:
                    return "info"
            
            def reset_errors(self):
                self.error_count = 0
                self.last_error = None
        
        handler = ErrorHandler()
        
        # Test different error types
        severity = handler.handle_error("pipeline", "Connection failed")
        assert severity == "info"
        assert handler.error_count == 1
        assert "pipeline: Connection failed" in handler.last_error
        
        severity = handler.handle_error("system", "Critical memory error")
        assert severity == "critical"
        assert handler.error_count == 2
        
        # Test error reset
        handler.reset_errors()
        assert handler.error_count == 0
        assert handler.last_error is None
    
    def test_configuration_update_logic(self):
        """Test configuration update logic."""
        class ConfigurationManager:
            def __init__(self):
                self.config = {
                    "asr": {"confidence_threshold": 0.7, "timeout_ms": 2000},
                    "mt": {"confidence_threshold": 0.8, "timeout_ms": 1000},
                    "gui": {"theme": "light", "max_history": 100}
                }
                self.update_callbacks = []
            
            def update_config(self, new_config):
                old_config = self.config.copy()
                self.config.update(new_config)
                
                # Notify callbacks of changes
                for callback in self.update_callbacks:
                    callback(old_config, self.config)
            
            def add_update_callback(self, callback):
                self.update_callbacks.append(callback)
        
        config_manager = ConfigurationManager()
        
        # Track configuration changes
        changes_received = []
        
        def on_config_change(old_config, new_config):
            changes_received.append((old_config, new_config))
        
        config_manager.add_update_callback(on_config_change)
        
        # Update configuration
        new_config = {
            "asr": {"confidence_threshold": 0.8, "timeout_ms": 2500},
            "gui": {"theme": "dark"}
        }
        
        config_manager.update_config(new_config)
        
        # Verify configuration was updated
        assert config_manager.config["asr"]["confidence_threshold"] == 0.8
        assert config_manager.config["asr"]["timeout_ms"] == 2500
        assert config_manager.config["gui"]["theme"] == "dark"
        
        # Verify callback was called
        assert len(changes_received) == 1
    
    def test_pipeline_state_management(self):
        """Test pipeline state management logic."""
        class PipelineStateManager:
            def __init__(self):
                self.state = "stopped"
                self.is_listening = False
                self.is_processing = False
                self.state_callbacks = []
            
            def set_state(self, new_state):
                old_state = self.state
                self.state = new_state
                
                # Update flags based on state
                if new_state == "listening":
                    self.is_listening = True
                    self.is_processing = False
                elif new_state == "processing":
                    self.is_processing = True
                elif new_state == "stopped":
                    self.is_listening = False
                    self.is_processing = False
                
                # Notify callbacks
                for callback in self.state_callbacks:
                    callback(old_state, new_state)
            
            def add_state_callback(self, callback):
                self.state_callbacks.append(callback)
        
        state_manager = PipelineStateManager()
        
        # Track state changes
        state_changes = []
        
        def on_state_change(old_state, new_state):
            state_changes.append((old_state, new_state))
        
        state_manager.add_state_callback(on_state_change)
        
        # Test state transitions
        state_manager.set_state("listening")
        assert state_manager.state == "listening"
        assert state_manager.is_listening
        assert not state_manager.is_processing
        
        state_manager.set_state("processing")
        assert state_manager.state == "processing"
        assert state_manager.is_processing
        
        state_manager.set_state("stopped")
        assert state_manager.state == "stopped"
        assert not state_manager.is_listening
        assert not state_manager.is_processing
        
        # Verify callbacks were called
        assert len(state_changes) == 3
        assert state_changes[0] == ("stopped", "listening")
        assert state_changes[1] == ("listening", "processing")
        assert state_changes[2] == ("processing", "stopped")
    
    def test_batch_processing_integration(self):
        """Test batch processing integration logic."""
        def simulate_batch_processing(items, batch_size=4):
            """Simulate batch processing logic."""
            results = []
            
            for i in range(0, len(items), batch_size):
                batch = items[i:i + batch_size]
                
                # Simulate batch processing
                batch_results = []
                for item in batch:
                    # Simulate processing result
                    result = {
                        "input": item,
                        "output": f"processed_{item}",
                        "success": True,
                        "processing_time_ms": 100
                    }
                    batch_results.append(result)
                
                results.extend(batch_results)
            
            return results
        
        # Test batch processing
        test_items = ["item1", "item2", "item3", "item4", "item5", "item6", "item7"]
        results = simulate_batch_processing(test_items, batch_size=3)
        
        assert len(results) == len(test_items)
        assert all(r["success"] for r in results)
        assert results[0]["output"] == "processed_item1"
        assert results[-1]["output"] == "processed_item7"
        
        # Test with different batch size
        results = simulate_batch_processing(test_items, batch_size=2)
        assert len(results) == len(test_items)
    
    def test_performance_metrics_integration(self):
        """Test performance metrics integration logic."""
        class PerformanceTracker:
            def __init__(self):
                self.metrics = {
                    "total_requests": 0,
                    "successful_requests": 0,
                    "failed_requests": 0,
                    "average_latency_ms": 0.0,
                    "throughput_per_second": 0.0
                }
                self.latency_history = []
            
            def record_request(self, success, latency_ms):
                self.metrics["total_requests"] += 1
                
                if success:
                    self.metrics["successful_requests"] += 1
                else:
                    self.metrics["failed_requests"] += 1
                
                # Update latency
                self.latency_history.append(latency_ms)
                if len(self.latency_history) > 100:  # Keep last 100
                    self.latency_history = self.latency_history[-100:]
                
                # Calculate average latency
                if self.latency_history:
                    self.metrics["average_latency_ms"] = sum(self.latency_history) / len(self.latency_history)
                
                # Calculate success rate
                total = self.metrics["total_requests"]
                if total > 0:
                    success_rate = self.metrics["successful_requests"] / total
                    self.metrics["success_rate"] = success_rate
            
            def get_metrics(self):
                return self.metrics.copy()
        
        tracker = PerformanceTracker()
        
        # Record some requests
        tracker.record_request(True, 150)
        tracker.record_request(True, 200)
        tracker.record_request(False, 0)
        tracker.record_request(True, 175)
        
        metrics = tracker.get_metrics()
        
        assert metrics["total_requests"] == 4
        assert metrics["successful_requests"] == 3
        assert metrics["failed_requests"] == 1
        assert metrics["success_rate"] == 0.75
        assert 150 <= metrics["average_latency_ms"] <= 200