"""Unit tests for GUI audio visualization components."""

import pytest
import numpy as np
from unittest.mock import Mock, patch, MagicMock
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer
from PyQt6.QtTest import QTest

from src.gui.audio_visualization import (
    AudioLevelWidget, SpectrumWidget, WaveformWidget, AudioVisualizationPanel
)


@pytest.fixture
def qapp():
    """Create QApplication instance for testing."""
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


@pytest.fixture
def sample_audio_data():
    """Generate sample audio data for testing."""
    # Generate a sine wave with some noise
    sample_rate = 16000
    duration = 0.1  # 100ms
    t = np.linspace(0, duration, int(sample_rate * duration))
    frequency = 440  # A4 note
    
    # Sine wave with some noise
    audio = 0.5 * np.sin(2 * np.pi * frequency * t) + 0.1 * np.random.randn(len(t))
    return audio.astype(np.float32)


class TestAudioLevelWidget:
    """Test cases for AudioLevelWidget."""
    
    def test_widget_initialization(self, qapp):
        """Test widget initialization."""
        widget = AudioLevelWidget()
        
        assert widget is not None
        assert widget.level_meter is not None
        assert widget.update_timer is not None
        assert widget.update_timer.isActive()
        
        # Check initial state
        assert widget._current_rms == 0.0
        assert widget._current_peak == 0.0
        assert widget._held_peak == 0.0
    
    def test_update_audio_data(self, qapp, sample_audio_data):
        """Test updating with audio data."""
        widget = AudioLevelWidget()
        
        # Update with sample data
        widget.update_audio_data(sample_audio_data)
        
        # Check that levels are updated
        assert widget._current_rms > 0.0
        assert widget._current_peak > 0.0
        assert widget._held_peak >= 0.0
    
    def test_update_with_empty_data(self, qapp):
        """Test updating with empty audio data."""
        widget = AudioLevelWidget()
        
        # Update with empty data
        widget.update_audio_data(np.array([]))
        
        # Should handle gracefully
        assert widget._current_rms >= 0.0
        assert widget._current_peak >= 0.0
    
    def test_update_with_none_data(self, qapp):
        """Test updating with None audio data."""
        widget = AudioLevelWidget()
        
        # Update with None data
        widget.update_audio_data(None)
        
        # Should handle gracefully
        assert widget._current_rms >= 0.0
        assert widget._current_peak >= 0.0
    
    def test_reset(self, qapp, sample_audio_data):
        """Test reset functionality."""
        widget = AudioLevelWidget()
        
        # Update with data first
        widget.update_audio_data(sample_audio_data)
        assert widget._current_rms > 0.0
        
        # Reset
        widget.reset()
        
        # Check reset state
        assert widget._current_rms == 0.0
        assert widget._current_peak == 0.0
        assert widget._held_peak == 0.0
    
    def test_paint_event(self, qapp):
        """Test paint event handling."""
        widget = AudioLevelWidget()
        widget.show()
        
        # Trigger paint event
        widget.update()
        
        # Should not raise any exceptions
        assert widget.isVisible()


class TestSpectrumWidget:
    """Test cases for SpectrumWidget."""
    
    def test_widget_initialization(self, qapp):
        """Test widget initialization."""
        widget = SpectrumWidget()
        
        assert widget is not None
        assert widget.spectrum_analyzer is not None
        assert widget.update_timer is not None
        assert widget.update_timer.isActive()
        assert widget.num_bands == 20
        
        # Check initial state
        assert len(widget._band_levels) == widget.num_bands
        assert len(widget._band_frequencies) == widget.num_bands
    
    def test_update_audio_data(self, qapp, sample_audio_data):
        """Test updating with audio data."""
        widget = SpectrumWidget()
        
        # Update with sample data
        widget.update_audio_data(sample_audio_data)
        
        # Check that spectrum data is updated
        assert len(widget._band_levels) == widget.num_bands
        assert len(widget._band_frequencies) == widget.num_bands
        
        # Should have some non-zero values for a sine wave
        assert np.sum(widget._band_levels) > 0.0
    
    def test_update_with_empty_data(self, qapp):
        """Test updating with empty audio data."""
        widget = SpectrumWidget()
        
        # Update with empty data
        widget.update_audio_data(np.array([]))
        
        # Should handle gracefully
        assert len(widget._band_levels) == widget.num_bands
    
    def test_reset(self, qapp, sample_audio_data):
        """Test reset functionality."""
        widget = SpectrumWidget()
        
        # Update with data first
        widget.update_audio_data(sample_audio_data)
        
        # Reset
        widget.reset()
        
        # Check reset state
        assert np.all(widget._band_levels == 0.0)
        assert np.all(widget._band_frequencies == 0.0)
    
    def test_paint_event(self, qapp):
        """Test paint event handling."""
        widget = SpectrumWidget()
        widget.show()
        
        # Trigger paint event
        widget.update()
        
        # Should not raise any exceptions
        assert widget.isVisible()


class TestWaveformWidget:
    """Test cases for WaveformWidget."""
    
    def test_widget_initialization(self, qapp):
        """Test widget initialization."""
        widget = WaveformWidget()
        
        assert widget is not None
        assert widget.waveform_visualizer is not None
        assert widget.update_timer is not None
        assert widget.update_timer.isActive()
        
        # Check initial state
        assert len(widget._time_data) == 0
        assert len(widget._amplitude_data) == 0
    
    def test_update_audio_data(self, qapp, sample_audio_data):
        """Test updating with audio data."""
        widget = WaveformWidget()
        
        # Update with sample data
        import time
        timestamp = time.time()
        widget.update_audio_data(sample_audio_data, timestamp)
        
        # Check that waveform data is updated
        assert len(widget._time_data) > 0
        assert len(widget._amplitude_data) > 0
        assert len(widget._time_data) == len(widget._amplitude_data)
    
    def test_update_with_empty_data(self, qapp):
        """Test updating with empty audio data."""
        widget = WaveformWidget()
        
        # Update with empty data
        import time
        timestamp = time.time()
        widget.update_audio_data(np.array([]), timestamp)
        
        # Should handle gracefully
        assert len(widget._time_data) >= 0
        assert len(widget._amplitude_data) >= 0
    
    def test_reset(self, qapp, sample_audio_data):
        """Test reset functionality."""
        widget = WaveformWidget()
        
        # Update with data first
        import time
        timestamp = time.time()
        widget.update_audio_data(sample_audio_data, timestamp)
        assert len(widget._amplitude_data) > 0
        
        # Reset
        widget.reset()
        
        # Check reset state
        assert len(widget._time_data) == 0
        assert len(widget._amplitude_data) == 0
    
    def test_paint_event(self, qapp):
        """Test paint event handling."""
        widget = WaveformWidget()
        widget.show()
        
        # Trigger paint event
        widget.update()
        
        # Should not raise any exceptions
        assert widget.isVisible()


class TestAudioVisualizationPanel:
    """Test cases for AudioVisualizationPanel."""
    
    def test_panel_initialization(self, qapp):
        """Test panel initialization."""
        panel = AudioVisualizationPanel()
        
        assert panel is not None
        assert panel.level_widget is not None
        assert panel.spectrum_widget is not None
        assert panel.waveform_widget is not None
        assert panel._current_timestamp == 0.0
    
    def test_update_audio_data(self, qapp, sample_audio_data):
        """Test updating all widgets with audio data."""
        panel = AudioVisualizationPanel()
        
        # Mock the individual widgets
        panel.level_widget.update_audio_data = Mock()
        panel.spectrum_widget.update_audio_data = Mock()
        panel.waveform_widget.update_audio_data = Mock()
        
        # Update with sample data
        panel.update_audio_data(sample_audio_data)
        
        # Check that all widgets were updated
        panel.level_widget.update_audio_data.assert_called_once_with(sample_audio_data)
        panel.spectrum_widget.update_audio_data.assert_called_once_with(sample_audio_data)
        panel.waveform_widget.update_audio_data.assert_called_once()
        
        # Check timestamp was updated
        assert panel._current_timestamp > 0.0
    
    def test_reset(self, qapp):
        """Test reset functionality."""
        panel = AudioVisualizationPanel()
        
        # Mock the individual widgets
        panel.level_widget.reset = Mock()
        panel.spectrum_widget.reset = Mock()
        panel.waveform_widget.reset = Mock()
        
        # Set timestamp
        panel._current_timestamp = 123.456
        
        # Reset
        panel.reset()
        
        # Check that all widgets were reset
        panel.level_widget.reset.assert_called_once()
        panel.spectrum_widget.reset.assert_called_once()
        panel.waveform_widget.reset.assert_called_once()
        
        # Check timestamp was reset
        assert panel._current_timestamp == 0.0
    
    def test_widget_layout(self, qapp):
        """Test widget layout and structure."""
        panel = AudioVisualizationPanel()
        
        # Check that all child widgets are present
        children = panel.findChildren(AudioLevelWidget)
        assert len(children) == 1
        
        children = panel.findChildren(SpectrumWidget)
        assert len(children) == 1
        
        children = panel.findChildren(WaveformWidget)
        assert len(children) == 1
    
    def test_size_policy(self, qapp):
        """Test size policy settings."""
        panel = AudioVisualizationPanel()
        
        # Check size policy
        policy = panel.sizePolicy()
        assert policy.horizontalPolicy() != policy.verticalPolicy()  # Should be different


if __name__ == "__main__":
    pytest.main([__file__])