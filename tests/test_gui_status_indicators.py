"""Unit tests for GUI status indicator components."""

import pytest
from unittest.mock import Mock, patch, MagicMock
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer
from PyQt6.QtTest import QTest

from src.gui.status_indicators import (
    ProcessingState, StatusIndicator, ProcessingStatusPanel, PerformanceMetricsWidget
)


@pytest.fixture
def qapp():
    """Create QApplication instance for testing."""
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


class TestProcessingState:
    """Test cases for ProcessingState enum."""
    
    def test_enum_values(self):
        """Test enum values."""
        assert ProcessingState.IDLE.value == "idle"
        assert ProcessingState.LISTENING.value == "listening"
        assert ProcessingState.PROCESSING_ASR.value == "processing_asr"
        assert ProcessingState.PROCESSING_MT.value == "processing_mt"
        assert ProcessingState.COMPLETED.value == "completed"
        assert ProcessingState.ERROR.value == "error"
    
    def test_enum_creation_from_string(self):
        """Test creating enum from string value."""
        assert ProcessingState("idle") == ProcessingState.IDLE
        assert ProcessingState("listening") == ProcessingState.LISTENING
        assert ProcessingState("processing_asr") == ProcessingState.PROCESSING_ASR
        assert ProcessingState("processing_mt") == ProcessingState.PROCESSING_MT
        assert ProcessingState("completed") == ProcessingState.COMPLETED
        assert ProcessingState("error") == ProcessingState.ERROR


class TestStatusIndicator:
    """Test cases for StatusIndicator widget."""
    
    def test_widget_initialization(self, qapp):
        """Test widget initialization."""
        widget = StatusIndicator("Test Component")
        
        assert widget is not None
        assert widget.component_name == "Test Component"
        assert widget.current_state == ProcessingState.IDLE
        assert widget.pulse_timer is not None
        assert not widget.pulse_timer.isActive()  # Should not be active initially
        
        # Check UI elements
        assert widget.status_icon is not None
        assert widget.name_label is not None
        assert widget.status_label is not None
        assert widget.progress_bar is not None
        assert not widget.progress_bar.isVisible()  # Hidden by default
    
    def test_set_state_idle(self, qapp):
        """Test setting idle state."""
        widget = StatusIndicator("Test")
        
        # Set idle state
        widget.set_state(ProcessingState.IDLE)
        
        assert widget.current_state == ProcessingState.IDLE
        assert widget.status_label.text() == "Idle"
        assert not widget.progress_bar.isVisible()
        assert not widget.pulse_timer.isActive()
    
    def test_set_state_listening(self, qapp):
        """Test setting listening state."""
        widget = StatusIndicator("Test")
        
        # Set listening state
        widget.set_state(ProcessingState.LISTENING)
        
        assert widget.current_state == ProcessingState.LISTENING
        assert widget.status_label.text() == "Listening..."
        assert not widget.progress_bar.isVisible()
        assert widget.pulse_timer.isActive()  # Should start pulsing
    
    def test_set_state_processing_asr(self, qapp):
        """Test setting ASR processing state."""
        widget = StatusIndicator("Test")
        
        # Set processing state
        widget.set_state(ProcessingState.PROCESSING_ASR)
        
        assert widget.current_state == ProcessingState.PROCESSING_ASR
        assert widget.status_label.text() == "Processing speech..."
        assert widget.progress_bar.isVisible()
        assert not widget.pulse_timer.isActive()
    
    def test_set_state_processing_mt(self, qapp):
        """Test setting MT processing state."""
        widget = StatusIndicator("Test")
        
        # Set processing state
        widget.set_state(ProcessingState.PROCESSING_MT)
        
        assert widget.current_state == ProcessingState.PROCESSING_MT
        assert widget.status_label.text() == "Translating..."
        assert widget.progress_bar.isVisible()
        assert not widget.pulse_timer.isActive()
    
    def test_set_state_completed(self, qapp):
        """Test setting completed state."""
        widget = StatusIndicator("Test")
        
        # Set completed state
        widget.set_state(ProcessingState.COMPLETED)
        
        assert widget.current_state == ProcessingState.COMPLETED
        assert widget.status_label.text() == "Completed"
        assert widget.progress_bar.isVisible()
        assert widget.progress_bar.value() == 100
    
    def test_set_state_error(self, qapp):
        """Test setting error state."""
        widget = StatusIndicator("Test")
        
        # Set error state
        widget.set_state(ProcessingState.ERROR)
        
        assert widget.current_state == ProcessingState.ERROR
        assert widget.status_label.text() == "Error"
        assert not widget.progress_bar.isVisible()
        assert not widget.pulse_timer.isActive()
    
    def test_set_state_with_custom_message(self, qapp):
        """Test setting state with custom message."""
        widget = StatusIndicator("Test")
        
        # Set state with custom message
        custom_message = "Custom processing message"
        widget.set_state(ProcessingState.PROCESSING_ASR, custom_message)
        
        assert widget.status_label.text() == custom_message
    
    def test_set_progress(self, qapp):
        """Test setting progress value."""
        widget = StatusIndicator("Test")
        
        # Set processing state first to make progress bar visible
        widget.set_state(ProcessingState.PROCESSING_ASR)
        
        # Set progress
        widget.set_progress(50)
        
        assert widget.progress_bar.value() == 50
        assert widget.progress_bar.minimum() == 0
        assert widget.progress_bar.maximum() == 100
    
    def test_state_changed_signal(self, qapp):
        """Test state changed signal emission."""
        widget = StatusIndicator("Test Component")
        
        # Connect signal to mock
        mock_handler = Mock()
        widget.state_changed.connect(mock_handler)
        
        # Change state
        widget.set_state(ProcessingState.LISTENING)
        
        # Check signal was emitted
        mock_handler.assert_called_once_with("Test Component", "listening")
    
    def test_get_state(self, qapp):
        """Test getting current state."""
        widget = StatusIndicator("Test")
        
        # Initial state
        assert widget.get_state() == ProcessingState.IDLE
        
        # Change state
        widget.set_state(ProcessingState.LISTENING)
        assert widget.get_state() == ProcessingState.LISTENING


class TestProcessingStatusPanel:
    """Test cases for ProcessingStatusPanel widget."""
    
    def test_panel_initialization(self, qapp):
        """Test panel initialization."""
        panel = ProcessingStatusPanel()
        
        assert panel is not None
        assert panel.audio_indicator is not None
        assert panel.asr_indicator is not None
        assert panel.mt_indicator is not None
        assert panel.overall_status is not None
        
        # Check initial states
        assert panel.component_states["Audio"] == ProcessingState.IDLE
        assert panel.component_states["ASR"] == ProcessingState.IDLE
        assert panel.component_states["MT"] == ProcessingState.IDLE
        assert panel.pipeline_state == ProcessingState.IDLE
    
    def test_set_audio_state(self, qapp):
        """Test setting audio state."""
        panel = ProcessingStatusPanel()
        
        # Set audio state
        panel.set_audio_state(ProcessingState.LISTENING)
        
        assert panel.audio_indicator.get_state() == ProcessingState.LISTENING
        assert panel.component_states["Audio"] == ProcessingState.LISTENING
    
    def test_set_asr_state(self, qapp):
        """Test setting ASR state."""
        panel = ProcessingStatusPanel()
        
        # Set ASR state
        panel.set_asr_state(ProcessingState.PROCESSING_ASR)
        
        assert panel.asr_indicator.get_state() == ProcessingState.PROCESSING_ASR
        assert panel.component_states["ASR"] == ProcessingState.PROCESSING_ASR
    
    def test_set_mt_state(self, qapp):
        """Test setting MT state."""
        panel = ProcessingStatusPanel()
        
        # Set MT state
        panel.set_mt_state(ProcessingState.PROCESSING_MT)
        
        assert panel.mt_indicator.get_state() == ProcessingState.PROCESSING_MT
        assert panel.component_states["MT"] == ProcessingState.PROCESSING_MT
    
    def test_set_progress(self, qapp):
        """Test setting progress values."""
        panel = ProcessingStatusPanel()
        
        # Mock the progress methods
        panel.asr_indicator.set_progress = Mock()
        panel.mt_indicator.set_progress = Mock()
        
        # Set progress
        panel.set_asr_progress(75)
        panel.set_mt_progress(50)
        
        # Check methods were called
        panel.asr_indicator.set_progress.assert_called_once_with(75)
        panel.mt_indicator.set_progress.assert_called_once_with(50)
    
    def test_reset_all_states(self, qapp):
        """Test resetting all states."""
        panel = ProcessingStatusPanel()
        
        # Set some states first
        panel.set_audio_state(ProcessingState.LISTENING)
        panel.set_asr_state(ProcessingState.PROCESSING_ASR)
        panel.set_mt_state(ProcessingState.PROCESSING_MT)
        
        # Reset
        panel.reset_all_states()
        
        # Check all states are idle
        assert panel.audio_indicator.get_state() == ProcessingState.IDLE
        assert panel.asr_indicator.get_state() == ProcessingState.IDLE
        assert panel.mt_indicator.get_state() == ProcessingState.IDLE
    
    def test_pipeline_state_update_listening(self, qapp):
        """Test pipeline state update for listening."""
        panel = ProcessingStatusPanel()
        
        # Set listening state
        panel.set_audio_state(ProcessingState.LISTENING)
        
        # Check overall state
        assert panel.pipeline_state == ProcessingState.LISTENING
        assert "Listening" in panel.overall_status.text()
    
    def test_pipeline_state_update_processing_asr(self, qapp):
        """Test pipeline state update for ASR processing."""
        panel = ProcessingStatusPanel()
        
        # Set ASR processing state
        panel.set_asr_state(ProcessingState.PROCESSING_ASR)
        
        # Check overall state
        assert panel.pipeline_state == ProcessingState.PROCESSING_ASR
        assert "Processing Speech" in panel.overall_status.text()
    
    def test_pipeline_state_update_processing_mt(self, qapp):
        """Test pipeline state update for MT processing."""
        panel = ProcessingStatusPanel()
        
        # Set MT processing state
        panel.set_mt_state(ProcessingState.PROCESSING_MT)
        
        # Check overall state
        assert panel.pipeline_state == ProcessingState.PROCESSING_MT
        assert "Translating" in panel.overall_status.text()
    
    def test_pipeline_state_update_error(self, qapp):
        """Test pipeline state update for error."""
        panel = ProcessingStatusPanel()
        
        # Set error state
        panel.set_asr_state(ProcessingState.ERROR)
        
        # Check overall state
        assert panel.pipeline_state == ProcessingState.ERROR
        assert "Error" in panel.overall_status.text()
    
    def test_pipeline_state_changed_signal(self, qapp):
        """Test pipeline state changed signal."""
        panel = ProcessingStatusPanel()
        
        # Connect signal to mock
        mock_handler = Mock()
        panel.pipeline_state_changed.connect(mock_handler)
        
        # Change state
        panel.set_asr_state(ProcessingState.PROCESSING_ASR)
        
        # Check signal was emitted
        mock_handler.assert_called_once_with("processing_asr")
    
    def test_get_pipeline_state(self, qapp):
        """Test getting pipeline state."""
        panel = ProcessingStatusPanel()
        
        # Initial state
        assert panel.get_pipeline_state() == ProcessingState.IDLE
        
        # Change state
        panel.set_asr_state(ProcessingState.PROCESSING_ASR)
        assert panel.get_pipeline_state() == ProcessingState.PROCESSING_ASR


class TestPerformanceMetricsWidget:
    """Test cases for PerformanceMetricsWidget."""
    
    def test_widget_initialization(self, qapp):
        """Test widget initialization."""
        widget = PerformanceMetricsWidget()
        
        assert widget is not None
        assert widget.asr_time_label is not None
        assert widget.mt_time_label is not None
        assert widget.total_time_label is not None
        assert widget.asr_conf_label is not None
        assert widget.mt_conf_label is not None
        
        # Check initial metrics
        assert widget.metrics["asr_time"] == 0
        assert widget.metrics["mt_time"] == 0
        assert widget.metrics["total_time"] == 0
        assert widget.metrics["asr_confidence"] == 0.0
        assert widget.metrics["mt_confidence"] == 0.0
    
    def test_update_asr_metrics(self, qapp):
        """Test updating ASR metrics."""
        widget = PerformanceMetricsWidget()
        
        # Update ASR metrics
        widget.update_asr_metrics(800, 0.95)
        
        assert widget.metrics["asr_time"] == 800
        assert widget.metrics["asr_confidence"] == 0.95
        assert "800ms" in widget.asr_time_label.text()
        assert "95%" in widget.asr_conf_label.text()
    
    def test_update_mt_metrics(self, qapp):
        """Test updating MT metrics."""
        widget = PerformanceMetricsWidget()
        
        # Update MT metrics
        widget.update_mt_metrics(300, 0.88)
        
        assert widget.metrics["mt_time"] == 300
        assert widget.metrics["mt_confidence"] == 0.88
        assert "300ms" in widget.mt_time_label.text()
        assert "88%" in widget.mt_conf_label.text()
    
    def test_total_time_calculation(self, qapp):
        """Test total time calculation."""
        widget = PerformanceMetricsWidget()
        
        # Update both metrics
        widget.update_asr_metrics(800, 0.95)
        widget.update_mt_metrics(300, 0.88)
        
        assert widget.metrics["total_time"] == 1100
        assert "1100ms" in widget.total_time_label.text()
    
    def test_total_time_color_coding(self, qapp):
        """Test total time color coding based on performance."""
        widget = PerformanceMetricsWidget()
        
        # Good performance (<=1500ms) - should be green
        widget.update_asr_metrics(800, 0.95)
        widget.update_mt_metrics(300, 0.88)
        style = widget.total_time_label.styleSheet()
        assert "#27ae60" in style  # Green color
        
        # Acceptable performance (<=2500ms) - should be orange
        widget.update_asr_metrics(1500, 0.95)
        widget.update_mt_metrics(800, 0.88)
        style = widget.total_time_label.styleSheet()
        assert "#f39c12" in style  # Orange color
        
        # Poor performance (>2500ms) - should be red
        widget.update_asr_metrics(2000, 0.95)
        widget.update_mt_metrics(1000, 0.88)
        style = widget.total_time_label.styleSheet()
        assert "#e74c3c" in style  # Red color
    
    def test_reset_metrics(self, qapp):
        """Test resetting metrics."""
        widget = PerformanceMetricsWidget()
        
        # Set some metrics first
        widget.update_asr_metrics(800, 0.95)
        widget.update_mt_metrics(300, 0.88)
        
        # Reset
        widget.reset_metrics()
        
        # Check all metrics are reset
        assert widget.metrics["asr_time"] == 0
        assert widget.metrics["mt_time"] == 0
        assert widget.metrics["total_time"] == 0
        assert widget.metrics["asr_confidence"] == 0.0
        assert widget.metrics["mt_confidence"] == 0.0
        
        # Check labels are reset
        assert "0ms" in widget.asr_time_label.text()
        assert "0ms" in widget.mt_time_label.text()
        assert "0ms" in widget.total_time_label.text()
        assert "0%" in widget.asr_conf_label.text()
        assert "0%" in widget.mt_conf_label.text()


if __name__ == "__main__":
    pytest.main([__file__])