"""Unit tests for GUI main window components."""

import pytest
import sys
import os
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

# Set up headless environment for GUI testing
os.environ['QT_QPA_PLATFORM'] = 'offscreen'

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest

from src.gui.main_window import MainWindow, LanguageToggle, TextDisplayPanel
from src.gui.audio_visualization import AudioVisualizationPanel
from src.gui.status_indicators import ProcessingStatusPanel, PerformanceMetricsWidget, ProcessingState
from src.config.schemas import ApplicationConfig, GuiConfig
from src.audio.data_models import ASRResult, TranslationResult


@pytest.fixture(scope="session")
def qapp():
    """Create QApplication instance for testing."""
    if not QApplication.instance():
        app = QApplication(sys.argv)
    else:
        app = QApplication.instance()
    yield app
    # Don't quit the app as it might be used by other tests


@pytest.fixture
def config():
    """Create test configuration."""
    return ApplicationConfig(
        gui=GuiConfig(
            window_width=800,
            window_height=600,
            theme="light",
            font_size=12
        )
    )


@pytest.fixture
def main_window(qapp, config):
    """Create MainWindow instance for testing."""
    window = MainWindow(config)
    yield window
    window.close()


@pytest.fixture
def language_toggle(qapp):
    """Create LanguageToggle instance for testing."""
    widget = LanguageToggle()
    yield widget
    widget.close()


@pytest.fixture
def text_display_panel(qapp):
    """Create TextDisplayPanel instance for testing."""
    panel = TextDisplayPanel("Test Panel", is_source=True)
    yield panel
    panel.close()


class TestLanguageToggle:
    """Test cases for LanguageToggle widget."""
    
    def test_initialization(self, language_toggle):
        """Test LanguageToggle initialization."""
        assert language_toggle.source_lang == "th"
        assert language_toggle.target_lang == "en"
        assert language_toggle.source_label.text() == "ไทย"
        assert language_toggle.target_label.text() == "English"
    
    def test_get_language_pair(self, language_toggle):
        """Test getting language pair."""
        source, target = language_toggle.get_language_pair()
        assert source == "th"
        assert target == "en"
    
    def test_set_language_pair(self, language_toggle):
        """Test setting language pair programmatically."""
        language_toggle.set_language_pair("en", "th")
        
        assert language_toggle.source_lang == "en"
        assert language_toggle.target_lang == "th"
        assert language_toggle.source_label.text() == "English"
        assert language_toggle.target_label.text() == "ไทย"
    
    def test_toggle_languages(self, language_toggle):
        """Test language toggle functionality."""
        # Mock signal emission
        signal_mock = Mock()
        language_toggle.language_changed.connect(signal_mock)
        
        # Initial state: th -> en
        assert language_toggle.source_lang == "th"
        assert language_toggle.target_lang == "en"
        
        # Click toggle button
        QTest.mouseClick(language_toggle.toggle_button, Qt.MouseButton.LeftButton)
        
        # Check state after toggle: en -> th
        assert language_toggle.source_lang == "en"
        assert language_toggle.target_lang == "th"
        assert language_toggle.source_label.text() == "English"
        assert language_toggle.target_label.text() == "ไทย"
        
        # Check signal emission
        signal_mock.assert_called_once_with("en", "th")
    
    def test_toggle_languages_twice(self, language_toggle):
        """Test toggling languages twice returns to original state."""
        # Initial state
        original_source = language_toggle.source_lang
        original_target = language_toggle.target_lang
        
        # Toggle twice
        QTest.mouseClick(language_toggle.toggle_button, Qt.MouseButton.LeftButton)
        QTest.mouseClick(language_toggle.toggle_button, Qt.MouseButton.LeftButton)
        
        # Should be back to original state
        assert language_toggle.source_lang == original_source
        assert language_toggle.target_lang == original_target


class TestTextDisplayPanel:
    """Test cases for TextDisplayPanel widget."""
    
    def test_initialization(self, text_display_panel):
        """Test TextDisplayPanel initialization."""
        assert text_display_panel.title == "Test Panel"
        assert text_display_panel.is_source is True
        assert text_display_panel.text_display.isReadOnly() is True
        assert text_display_panel.text_display.toPlainText() == ""
    
    def test_set_text_basic(self, text_display_panel):
        """Test setting basic text."""
        test_text = "Hello, world!"
        text_display_panel.set_text(test_text)
        
        assert text_display_panel.get_text() == test_text
        assert text_display_panel.info_label.text() == ""
    
    def test_set_text_with_metadata(self, text_display_panel):
        """Test setting text with metadata."""
        test_text = "สวัสดีครับ"
        confidence = 0.95
        processing_time = 800
        model = "pythaiASR"
        
        text_display_panel.set_text(
            test_text,
            confidence=confidence,
            processing_time=processing_time,
            model=model
        )
        
        assert text_display_panel.get_text() == test_text
        info_text = text_display_panel.info_label.text()
        assert "Confidence: 0.95" in info_text
        assert "Time: 800ms" in info_text
        assert "Model: pythaiASR" in info_text
    
    def test_clear_text(self, text_display_panel):
        """Test clearing text."""
        text_display_panel.set_text("Test text", confidence=0.8)
        assert text_display_panel.get_text() != ""
        assert text_display_panel.info_label.text() != ""
        
        text_display_panel.clear_text()
        assert text_display_panel.get_text() == ""
        assert text_display_panel.info_label.text() == ""
    
    def test_update_title(self, text_display_panel):
        """Test updating panel title."""
        new_title = "Updated Title"
        text_display_panel.update_title(new_title)
        assert text_display_panel.title == new_title
    
    def test_thai_font_configuration(self, qapp):
        """Test Thai font configuration for Thai panels."""
        thai_panel = TextDisplayPanel("ไทย", is_source=True)
        font = thai_panel.text_display.font()
        
        # Should use a font that supports Thai characters
        assert font.family() in ["Noto Sans Thai", "Arial Unicode MS"] or \
               font.styleHint() == font.StyleHint.SansSerif
        
        thai_panel.close()


class TestMainWindow:
    """Test cases for MainWindow."""
    
    def test_initialization(self, main_window):
        """Test MainWindow initialization."""
        assert main_window.windowTitle() == "Real-time Thai-English Interpretation"
        assert main_window.is_listening is False
        assert main_window.config is not None
        assert main_window.language_toggle is not None
        assert main_window.source_panel is not None
        assert main_window.target_panel is not None
        assert main_window.audio_visualization is not None
        assert main_window.status_panel is not None
        assert main_window.metrics_widget is not None
    
    def test_window_size(self, main_window):
        """Test window size configuration."""
        size = main_window.size()
        assert size.width() == main_window.config.gui.window_width
        assert size.height() == main_window.config.gui.window_height
    
    def test_language_pair_methods(self, main_window):
        """Test language pair getter and setter."""
        # Test initial state
        source, target = main_window.get_language_pair()
        assert source == "th"
        assert target == "en"
        
        # Test setting new pair
        main_window.set_language_pair("en", "th")
        source, target = main_window.get_language_pair()
        assert source == "en"
        assert target == "th"
    
    def test_start_stop_listening(self, main_window):
        """Test start/stop listening functionality."""
        # Mock signals
        start_signal_mock = Mock()
        stop_signal_mock = Mock()
        main_window.start_listening.connect(start_signal_mock)
        main_window.stop_listening.connect(stop_signal_mock)
        
        # Initial state
        assert main_window.is_listening is False
        assert "Start Listening" in main_window.start_stop_button.text()
        
        # Click to start listening
        QTest.mouseClick(main_window.start_stop_button, Qt.MouseButton.LeftButton)
        
        assert main_window.is_listening is True
        assert "Stop Listening" in main_window.start_stop_button.text()
        start_signal_mock.assert_called_once()
        
        # Click to stop listening
        QTest.mouseClick(main_window.start_stop_button, Qt.MouseButton.LeftButton)
        
        assert main_window.is_listening is False
        assert "Start Listening" in main_window.start_stop_button.text()
        stop_signal_mock.assert_called_once()
    
    def test_display_asr_result(self, main_window):
        """Test displaying ASR result."""
        asr_result = ASRResult(
            text="สวัสดีครับ",
            confidence=0.95,
            language="th",
            processing_time_ms=800,
            model_used="pythaiASR",
            alternatives=[],
            timestamp=datetime.now()
        )
        
        main_window.display_asr_result(asr_result)
        
        assert main_window.source_panel.get_text() == "สวัสดีครับ"
        info_text = main_window.source_panel.info_label.text()
        assert "Confidence: 0.95" in info_text
        assert "Time: 800ms" in info_text
        assert "Model: pythaiASR" in info_text
        
        # Check status indicators are updated
        assert main_window.status_panel.asr_indicator.get_state() == ProcessingState.COMPLETED
        assert main_window.status_panel.mt_indicator.get_state() == ProcessingState.PROCESSING_MT
        
        # Check metrics are updated
        assert main_window.metrics_widget.metrics["asr_time"] == 800
        assert main_window.metrics_widget.metrics["asr_confidence"] == 0.95
    
    def test_display_translation_result(self, main_window):
        """Test displaying translation result."""
        translation_result = TranslationResult(
            source_text="สวัสดีครับ",
            target_text="Hello",
            source_lang="th",
            target_lang="en",
            confidence=0.92,
            processing_time_ms=300,
            model_used="marianmt_opus",
            alternatives=[],
            timestamp=datetime.now()
        )
        
        main_window.display_translation_result(translation_result)
        
        assert main_window.target_panel.get_text() == "Hello"
        info_text = main_window.target_panel.info_label.text()
        assert "Confidence: 0.92" in info_text
        assert "Time: 300ms" in info_text
        assert "Model: marianmt_opus" in info_text
        
        # Check status indicators are updated
        assert main_window.status_panel.mt_indicator.get_state() == ProcessingState.COMPLETED
        
        # Check metrics are updated
        assert main_window.metrics_widget.metrics["mt_time"] == 300
        assert main_window.metrics_widget.metrics["mt_confidence"] == 0.92
    
    def test_update_resource_usage(self, main_window):
        """Test updating resource usage display."""
        main_window.update_resource_usage(45.5, 67.2, 23.8)
        
        resource_text = main_window.resource_label.text()
        assert "CPU: 45.5%" in resource_text
        assert "RAM: 67.2%" in resource_text
        assert "GPU: 23.8%" in resource_text
    
    def test_language_change_signal(self, main_window):
        """Test language change signal emission."""
        signal_mock = Mock()
        main_window.language_changed.connect(signal_mock)
        
        # Trigger language change through toggle
        QTest.mouseClick(main_window.language_toggle.toggle_button, Qt.MouseButton.LeftButton)
        
        signal_mock.assert_called_once_with("en", "th")
    
    def test_settings_button_signal(self, main_window):
        """Test settings button signal emission."""
        signal_mock = Mock()
        main_window.settings_requested.connect(signal_mock)
        
        QTest.mouseClick(main_window.settings_button, Qt.MouseButton.LeftButton)
        
        signal_mock.assert_called_once()
    
    def test_status_updates(self, main_window):
        """Test status indicator updates."""
        # Test initial status
        assert "Ready" in main_window.status_indicator.text()
        
        # Test custom status update
        main_window._update_status("Processing...", "#f39c12")
        assert "Processing..." in main_window.status_indicator.text()
        
        # Check status bar message
        assert "Status: Processing..." in main_window.status_bar.currentMessage()
    
    def test_error_and_info_dialogs(self, main_window):
        """Test error and info dialog methods."""
        with patch('src.gui.main_window.QMessageBox') as mock_msgbox:
            # Test error dialog
            main_window.show_error("Error Title", "Error message")
            mock_msgbox.critical.assert_called_once_with(
                main_window, "Error Title", "Error message"
            )
            
            # Test info dialog
            main_window.show_info("Info Title", "Info message")
            mock_msgbox.information.assert_called_once_with(
                main_window, "Info Title", "Info message"
            )
    
    def test_close_event_stops_listening(self, main_window):
        """Test that closing window stops listening."""
        # Start listening
        main_window._start_listening()
        assert main_window.is_listening is True
        
        # Mock close event
        mock_event = Mock()
        mock_event.accept = Mock()
        
        # Close window
        main_window.closeEvent(mock_event)
        
        # Should stop listening and accept close
        assert main_window.is_listening is False
        mock_event.accept.assert_called_once()
    
    def test_panel_title_updates_on_language_change(self, main_window):
        """Test that panel titles update when language changes."""
        # Initial state: Thai -> English
        assert "ไทย" in main_window.source_panel.title
        assert "English" in main_window.target_panel.title
        
        # Change to English -> Thai
        main_window.set_language_pair("en", "th")
        
        assert "English" in main_window.source_panel.title
        assert "ไทย" in main_window.target_panel.title
    
    def test_text_cleared_on_language_change(self, main_window):
        """Test that text is cleared when language changes."""
        # Add some text
        main_window.source_panel.set_text("Test text")
        main_window.target_panel.set_text("Target text")
        
        assert main_window.source_panel.get_text() != ""
        assert main_window.target_panel.get_text() != ""
        
        # Change language
        main_window.set_language_pair("en", "th")
        
        # Text should be cleared
        assert main_window.source_panel.get_text() == ""
        assert main_window.target_panel.get_text() == ""


class TestMainWindowIntegration:
    """Integration tests for MainWindow components."""
    
    def test_complete_workflow_simulation(self, main_window):
        """Test complete workflow from start to translation display."""
        # Mock signals
        start_mock = Mock()
        language_mock = Mock()
        main_window.start_listening.connect(start_mock)
        main_window.language_changed.connect(language_mock)
        
        # 1. Start listening
        QTest.mouseClick(main_window.start_stop_button, Qt.MouseButton.LeftButton)
        assert main_window.is_listening is True
        start_mock.assert_called_once()
        
        # 2. Display ASR result
        asr_result = ASRResult(
            text="สวัสดีครับ",
            confidence=0.95,
            language="th",
            processing_time_ms=800,
            model_used="pythaiASR",
            alternatives=[],
            timestamp=datetime.now()
        )
        main_window.display_asr_result(asr_result)
        assert main_window.source_panel.get_text() == "สวัสดีครับ"
        
        # 3. Display translation result
        translation_result = TranslationResult(
            source_text="สวัสดีครับ",
            target_text="Hello",
            source_lang="th",
            target_lang="en",
            confidence=0.92,
            processing_time_ms=300,
            model_used="marianmt_opus",
            alternatives=[],
            timestamp=datetime.now()
        )
        main_window.display_translation_result(translation_result)
        assert main_window.target_panel.get_text() == "Hello"
        
        # 4. Change language direction
        QTest.mouseClick(main_window.language_toggle.toggle_button, Qt.MouseButton.LeftButton)
        language_mock.assert_called_once_with("en", "th")
        
        # Text should be cleared after language change
        assert main_window.source_panel.get_text() == ""
        assert main_window.target_panel.get_text() == ""
    
    def test_audio_visualization_update(self, main_window):
        """Test audio visualization update."""
        import numpy as np
        
        # Create sample audio data
        audio_data = np.random.randn(1600).astype(np.float32)  # 100ms at 16kHz
        
        # Mock the audio visualization update
        main_window.audio_visualization.update_audio_data = Mock()
        
        # Update audio visualization
        main_window.update_audio_visualization(audio_data)
        
        # Check that the method was called
        main_window.audio_visualization.update_audio_data.assert_called_once_with(audio_data)
    
    def test_processing_state_methods(self, main_window):
        """Test processing state setting methods."""
        # Test ASR processing state
        main_window.set_asr_processing("Processing Thai speech...")
        assert main_window.status_panel.asr_indicator.get_state() == ProcessingState.PROCESSING_ASR
        
        # Test MT processing state
        main_window.set_mt_processing("Translating to English...")
        assert main_window.status_panel.mt_indicator.get_state() == ProcessingState.PROCESSING_MT
        
        # Test error states
        main_window.set_error_state("asr", "ASR model failed")
        assert main_window.status_panel.asr_indicator.get_state() == ProcessingState.ERROR
        
        main_window.set_error_state("mt", "Translation failed")
        assert main_window.status_panel.mt_indicator.get_state() == ProcessingState.ERROR
        
        main_window.set_error_state("audio", "Microphone error")
        assert main_window.status_panel.audio_indicator.get_state() == ProcessingState.ERROR
    
    def test_pipeline_state_change_handling(self, main_window):
        """Test pipeline state change handling."""
        # Mock the status update method
        main_window._update_status = Mock()
        
        # Simulate pipeline state changes
        main_window._on_pipeline_state_changed("listening")
        main_window._update_status.assert_called_with("Listening...", "#f39c12")
        
        main_window._on_pipeline_state_changed("processing_asr")
        main_window._update_status.assert_called_with("Processing speech...", "#3498db")
        
        main_window._on_pipeline_state_changed("processing_mt")
        main_window._update_status.assert_called_with("Translating...", "#9b59b6")
        
        main_window._on_pipeline_state_changed("completed")
        main_window._update_status.assert_called_with("Completed", "#27ae60")
        
        main_window._on_pipeline_state_changed("error")
        main_window._update_status.assert_called_with("Error", "#e74c3c")
    
    def test_start_listening_updates_status_panel(self, main_window):
        """Test that starting listening updates status panel."""
        # Start listening
        main_window._start_listening()
        
        # Check that audio state is set to listening
        assert main_window.status_panel.audio_indicator.get_state() == ProcessingState.LISTENING
    
    def test_stop_listening_resets_components(self, main_window):
        """Test that stopping listening resets all components."""
        # Mock the reset methods
        main_window.status_panel.reset_all_states = Mock()
        main_window.audio_visualization.reset = Mock()
        main_window.metrics_widget.reset_metrics = Mock()
        
        # Stop listening
        main_window._stop_listening()
        
        # Check that all components are reset
        main_window.status_panel.reset_all_states.assert_called_once()
        main_window.audio_visualization.reset.assert_called_once()
        main_window.metrics_widget.reset_metrics.assert_called_once()
        
        # 5. Stop listening
        QTest.mouseClick(main_window.start_stop_button, Qt.MouseButton.LeftButton)
        assert main_window.is_listening is False
    
    def test_resource_monitoring_display(self, main_window):
        """Test resource monitoring display updates."""
        # Simulate resource updates
        test_values = [
            (10.5, 25.3, 0.0),    # Low usage
            (45.2, 67.8, 23.4),   # Medium usage
            (89.1, 95.2, 87.6),   # High usage
        ]
        
        for cpu, memory, gpu in test_values:
            main_window.update_resource_usage(cpu, memory, gpu)
            resource_text = main_window.resource_label.text()
            
            assert f"CPU: {cpu:.1f}%" in resource_text
            assert f"RAM: {memory:.1f}%" in resource_text
            assert f"GPU: {gpu:.1f}%" in resource_text


if __name__ == "__main__":
    pytest.main([__file__])