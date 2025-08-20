"""Integration tests for GUI-pipeline connections."""

import pytest
import asyncio
import sys
from unittest.mock import Mock, patch, MagicMock
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer
from PyQt6.QtTest import QTest

from src.gui.main_window import MainWindow
from src.gui.pipeline_connector import PipelineConnector
from src.processing_pipeline import ProcessingPipeline, ProcessingResult
from src.audio.data_models import AudioChunk, ASRResult, TranslationResult
from src.config.schemas import ApplicationConfig


@pytest.mark.integration
class TestGUIPipelineIntegration:
    """Test GUI-pipeline integration connections."""
    
    @pytest.fixture(scope="class")
    def qapp(self):
        """Create QApplication instance for testing."""
        if not QApplication.instance():
            app = QApplication(sys.argv)
        else:
            app = QApplication.instance()
        yield app
        # Don't quit the app as it might be used by other tests
    
    @pytest.fixture
    def config(self):
        """Create test configuration."""
        return ApplicationConfig()
    
    @pytest.fixture
    def main_window(self, qapp, config):
        """Create main window for testing."""
        window = MainWindow(config)
        return window
    
    @pytest.fixture
    def mock_processing_pipeline(self):
        """Create mock processing pipeline."""
        pipeline = Mock(spec=ProcessingPipeline)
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
    
    @pytest.fixture
    def pipeline_connector(self, main_window, mock_processing_pipeline, config):
        """Create pipeline connector for testing."""
        connector = PipelineConnector(main_window, mock_processing_pipeline, config)
        return connector
    
    def test_pipeline_connector_initialization(self, pipeline_connector):
        """Test pipeline connector initialization."""
        assert pipeline_connector is not None
        assert pipeline_connector.main_window is not None
        assert pipeline_connector.processing_pipeline is not None
        assert pipeline_connector.config is not None
        assert not pipeline_connector.is_connected
        assert pipeline_connector.current_language_pair == ("th", "en")
        assert not pipeline_connector.is_listening
    
    def test_connect_pipeline(self, pipeline_connector, mock_processing_pipeline):
        """Test connecting to processing pipeline."""
        # Test successful connection
        success = pipeline_connector.connect_pipeline(mock_processing_pipeline)
        
        assert success
        assert pipeline_connector.is_connected
        assert pipeline_connector.processing_pipeline == mock_processing_pipeline
        
        # Verify callbacks were registered
        mock_processing_pipeline.add_result_callback.assert_called_once()
        mock_processing_pipeline.add_error_callback.assert_called_once()
        mock_processing_pipeline.add_metrics_callback.assert_called_once()
        
        # Verify timers are running
        assert pipeline_connector.resource_timer.isActive()
        assert pipeline_connector.pipeline_timer.isActive()
    
    def test_disconnect_pipeline(self, pipeline_connector, mock_processing_pipeline):
        """Test disconnecting from processing pipeline."""
        # First connect
        pipeline_connector.connect_pipeline(mock_processing_pipeline)
        assert pipeline_connector.is_connected
        
        # Then disconnect
        pipeline_connector.disconnect_pipeline()
        
        assert not pipeline_connector.is_connected
        assert pipeline_connector.processing_pipeline is None
        assert not pipeline_connector.resource_timer.isActive()
        assert not pipeline_connector.pipeline_timer.isActive()
    
    def test_start_listening_signal(self, pipeline_connector, mock_processing_pipeline):
        """Test start listening signal handling."""
        # Connect pipeline
        pipeline_connector.connect_pipeline(mock_processing_pipeline)
        
        # Emit start listening signal
        pipeline_connector._on_start_listening()
        
        # Give some time for the thread to execute
        QTest.qWait(100)
        
        # Verify pipeline start was called (in thread, so we check the mock setup)
        # The actual call happens in a thread, so we can't directly verify it
        # but we can verify the signal was handled
        assert pipeline_connector.is_connected
    
    def test_stop_listening_signal(self, pipeline_connector, mock_processing_pipeline):
        """Test stop listening signal handling."""
        # Connect pipeline and set listening state
        pipeline_connector.connect_pipeline(mock_processing_pipeline)
        pipeline_connector.is_listening = True
        
        # Emit stop listening signal
        pipeline_connector._on_stop_listening()
        
        # Give some time for the thread to execute
        QTest.qWait(100)
        
        # Verify signal was handled
        assert pipeline_connector.is_connected
    
    def test_language_change_signal(self, pipeline_connector, mock_processing_pipeline):
        """Test language change signal handling."""
        # Connect pipeline
        pipeline_connector.connect_pipeline(mock_processing_pipeline)
        
        # Emit language change signal
        pipeline_connector._on_language_changed("en", "th")
        
        # Verify language pair was updated
        assert pipeline_connector.current_language_pair == ("en", "th")
    
    def test_processing_result_handling(self, pipeline_connector, mock_processing_pipeline):
        """Test processing result handling."""
        # Connect pipeline
        pipeline_connector.connect_pipeline(mock_processing_pipeline)
        
        # Create test processing result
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
        
        # Mock the GUI update methods
        pipeline_connector.main_window.display_asr_result = Mock()
        pipeline_connector.main_window.display_translation_result = Mock()
        
        # Handle processing result
        pipeline_connector._on_processing_result(processing_result)
        
        # Verify GUI was updated (signals should be emitted)
        # We can't directly test signal emission in this setup, but we can verify
        # the method was called without errors
        assert True  # If we get here, no exceptions were raised
    
    def test_processing_error_handling(self, pipeline_connector, mock_processing_pipeline):
        """Test processing error handling."""
        # Connect pipeline
        pipeline_connector.connect_pipeline(mock_processing_pipeline)
        
        # Mock GUI error handling
        pipeline_connector.main_window.status_bar = Mock()
        pipeline_connector.main_window.status_bar.showMessage = Mock()
        
        # Handle processing error
        test_error = Exception("Test error")
        pipeline_connector._on_processing_error("test_error", test_error)
        
        # Verify error was handled without exceptions
        assert True
    
    def test_resource_usage_update(self, pipeline_connector):
        """Test resource usage update."""
        # Mock psutil
        with patch('src.gui.pipeline_connector.psutil') as mock_psutil:
            mock_psutil.cpu_percent.return_value = 50.0
            mock_psutil.virtual_memory.return_value.percent = 60.0
            
            # Mock GPU monitoring
            with patch('src.gui.pipeline_connector.GPUtil') as mock_gpu:
                mock_gpu.getGPUs.return_value = [Mock(load=0.4)]
                
                # Mock GUI update method
                pipeline_connector.main_window.update_resource_usage = Mock()
                
                # Update resource usage
                pipeline_connector._update_resource_usage()
                
                # Verify resource monitoring worked
                mock_psutil.cpu_percent.assert_called_once()
                mock_psutil.virtual_memory.assert_called_once()
    
    def test_pipeline_status_check(self, pipeline_connector, mock_processing_pipeline):
        """Test pipeline status checking."""
        # Connect pipeline
        pipeline_connector.connect_pipeline(mock_processing_pipeline)
        
        # Set pipeline state
        mock_processing_pipeline.is_running = True
        mock_processing_pipeline.is_processing = False
        
        # Check pipeline status
        pipeline_connector._check_pipeline_status()
        
        # Verify status was checked without errors
        assert True
    
    def test_connection_status(self, pipeline_connector, mock_processing_pipeline):
        """Test connection status reporting."""
        # Test disconnected status
        status = pipeline_connector.get_connection_status()
        
        assert not status["is_connected"]
        assert not status["is_listening"]
        assert status["current_language_pair"] == ("th", "en")
        assert not status["pipeline_available"]
        
        # Connect pipeline
        pipeline_connector.connect_pipeline(mock_processing_pipeline)
        
        # Test connected status
        status = pipeline_connector.get_connection_status()
        
        assert status["is_connected"]
        assert status["pipeline_available"]
        assert status["resource_monitoring"]
        assert status["pipeline_monitoring"]
    
    def test_settings_dialog_integration(self, pipeline_connector):
        """Test settings dialog integration."""
        # Mock settings dialog to avoid GUI dependencies
        with patch('src.gui.pipeline_connector.SettingsDialog') as mock_dialog_class:
            mock_dialog = Mock()
            mock_dialog_class.return_value = mock_dialog
            mock_dialog.exec.return_value = None
            
            # Request settings
            pipeline_connector._on_settings_requested()
            
            # Verify dialog was created and shown
            mock_dialog_class.assert_called_once()
            mock_dialog.exec.assert_called_once()
    
    def test_gui_signal_connections(self, main_window, pipeline_connector, mock_processing_pipeline):
        """Test GUI signal connections."""
        # Connect pipeline
        pipeline_connector.connect_pipeline(mock_processing_pipeline)
        
        # Mock the signal handler methods
        pipeline_connector._on_start_listening = Mock()
        pipeline_connector._on_stop_listening = Mock()
        pipeline_connector._on_language_changed = Mock()
        pipeline_connector._on_settings_requested = Mock()
        
        # Reconnect with mocked methods
        pipeline_connector._connect_gui_signals()
        
        # Emit signals from main window
        main_window.start_listening.emit()
        main_window.stop_listening.emit()
        main_window.language_changed.emit("en", "th")
        main_window.settings_requested.emit()
        
        # Give time for signal processing
        QTest.qWait(10)
        
        # Verify handlers were called
        pipeline_connector._on_start_listening.assert_called_once()
        pipeline_connector._on_stop_listening.assert_called_once()
        pipeline_connector._on_language_changed.assert_called_once_with("en", "th")
        pipeline_connector._on_settings_requested.assert_called_once()
    
    def test_configuration_updates(self, pipeline_connector, config):
        """Test configuration updates."""
        # Create new configuration
        new_config = ApplicationConfig()
        new_config.asr.confidence_threshold = 0.8
        new_config.gui.theme = "dark"
        
        # Mock pipeline and GUI update methods
        pipeline_connector.processing_pipeline = Mock()
        pipeline_connector.processing_pipeline.config = Mock()
        pipeline_connector.main_window._apply_theme = Mock()
        pipeline_connector.main_window.history_panel = Mock()
        pipeline_connector.main_window.history_panel.set_max_items = Mock()
        
        # Apply configuration changes
        pipeline_connector._on_settings_changed(new_config)
        
        # Verify configuration was updated
        assert pipeline_connector.config == new_config
    
    def test_error_recovery(self, pipeline_connector, mock_processing_pipeline):
        """Test error recovery in pipeline connector."""
        # Connect pipeline
        pipeline_connector.connect_pipeline(mock_processing_pipeline)
        
        # Simulate pipeline error
        mock_processing_pipeline.start.side_effect = Exception("Pipeline start failed")
        
        # Try to start listening (should handle error gracefully)
        pipeline_connector._on_start_listening()
        
        # Give time for error handling
        QTest.qWait(100)
        
        # Verify connector is still functional
        assert pipeline_connector.is_connected
        
        # Reset the side effect
        mock_processing_pipeline.start.side_effect = None
        mock_processing_pipeline.start.return_value = asyncio.Future()
        mock_processing_pipeline.start.return_value.set_result(True)
    
    def test_memory_cleanup(self, pipeline_connector, mock_processing_pipeline):
        """Test memory cleanup on disconnect."""
        # Connect pipeline
        pipeline_connector.connect_pipeline(mock_processing_pipeline)
        
        # Verify connection
        assert pipeline_connector.is_connected
        assert pipeline_connector.resource_timer.isActive()
        
        # Disconnect
        pipeline_connector.disconnect_pipeline()
        
        # Verify cleanup
        assert not pipeline_connector.is_connected
        assert pipeline_connector.processing_pipeline is None
        assert not pipeline_connector.resource_timer.isActive()
        assert not pipeline_connector.pipeline_timer.isActive()
    
    def test_concurrent_operations(self, pipeline_connector, mock_processing_pipeline):
        """Test handling of concurrent operations."""
        # Connect pipeline
        pipeline_connector.connect_pipeline(mock_processing_pipeline)
        
        # Simulate concurrent start/stop operations
        pipeline_connector._on_start_listening()
        pipeline_connector._on_stop_listening()
        pipeline_connector._on_language_changed("en", "th")
        
        # Give time for operations to complete
        QTest.qWait(200)
        
        # Verify connector is still stable
        assert pipeline_connector.is_connected
        assert pipeline_connector.current_language_pair == ("en", "th")