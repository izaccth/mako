"""PyQt6 audio visualization widgets for real-time GUI feedback."""

import numpy as np
from typing import Optional, List, Tuple
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QProgressBar,
    QFrame, QSizePolicy
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QRect
from PyQt6.QtGui import QPainter, QPen, QBrush, QColor, QFont, QLinearGradient

from ..audio.visualization import AudioLevelMeter, SpectrumAnalyzer, WaveformVisualizer


class AudioLevelWidget(QWidget):
    """Real-time audio level visualization widget."""
    
    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(200, 60)
        self.setMaximumHeight(80)
        
        # Audio level meter
        self.level_meter = AudioLevelMeter(
            history_length=50,
            peak_hold_time=1.0,
            decay_rate=0.95
        )
        
        # Colors
        self.bg_color = QColor(45, 45, 45)
        self.rms_color = QColor(52, 152, 219)  # Blue
        self.peak_color = QColor(231, 76, 60)  # Red
        self.held_peak_color = QColor(241, 196, 15)  # Yellow
        self.text_color = QColor(255, 255, 255)
        
        # Update timer
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update)
        self.update_timer.start(50)  # 20 FPS
        
        # Current levels
        self._current_rms = 0.0
        self._current_peak = 0.0
        self._held_peak = 0.0
    
    def update_audio_data(self, audio_data: np.ndarray) -> None:
        """Update with new audio data."""
        self.level_meter.update(audio_data)
        
        # Get current levels
        self._current_rms = self.level_meter.get_smoothed_rms()
        self._current_peak = self.level_meter.get_smoothed_peak()
        self._held_peak = self.level_meter.get_held_peak()
    
    def paintEvent(self, event) -> None:
        """Paint the audio level visualization."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Get widget dimensions
        width = self.width()
        height = self.height()
        
        # Background
        painter.fillRect(self.rect(), self.bg_color)
        
        # Draw level meters
        meter_height = height - 40
        meter_y = 20
        
        # RMS level bar
        rms_width = int(width * 0.7 * self._current_rms)
        rms_rect = QRect(10, meter_y, rms_width, meter_height // 2 - 5)
        
        # Create gradient for RMS
        rms_gradient = QLinearGradient(0, 0, width * 0.7, 0)
        rms_gradient.setColorAt(0.0, QColor(46, 204, 113))  # Green
        rms_gradient.setColorAt(0.7, QColor(241, 196, 15))  # Yellow
        rms_gradient.setColorAt(1.0, QColor(231, 76, 60))   # Red
        
        painter.fillRect(rms_rect, QBrush(rms_gradient))
        
        # Peak level bar
        peak_width = int(width * 0.7 * self._current_peak)
        peak_rect = QRect(10, meter_y + meter_height // 2 + 5, peak_width, meter_height // 2 - 5)
        painter.fillRect(peak_rect, self.peak_color)
        
        # Held peak indicator
        if self._held_peak > 0:
            held_peak_x = int(10 + width * 0.7 * self._held_peak)
            painter.setPen(QPen(self.held_peak_color, 2))
            painter.drawLine(held_peak_x, meter_y, held_peak_x, meter_y + meter_height)
        
        # Draw scale marks
        painter.setPen(QPen(QColor(128, 128, 128), 1))
        scale_positions = [0.25, 0.5, 0.75, 1.0]
        for pos in scale_positions:
            x = int(10 + width * 0.7 * pos)
            painter.drawLine(x, meter_y - 5, x, meter_y + meter_height + 5)
        
        # Draw labels
        painter.setPen(QPen(self.text_color))
        painter.setFont(QFont("Arial", 8))
        
        # RMS label
        painter.drawText(10, 15, "RMS")
        
        # Peak label
        painter.drawText(10, meter_y + meter_height // 2 + 15, "Peak")
        
        # dB values
        rms_db = self.level_meter.get_db_level(self._current_rms)
        peak_db = self.level_meter.get_db_level(self._current_peak)
        
        painter.drawText(width - 80, 15, f"{rms_db:.1f} dB")
        painter.drawText(width - 80, meter_y + meter_height // 2 + 15, f"{peak_db:.1f} dB")
    
    def reset(self) -> None:
        """Reset the level meter."""
        self.level_meter.reset()
        self._current_rms = 0.0
        self._current_peak = 0.0
        self._held_peak = 0.0


class SpectrumWidget(QWidget):
    """Real-time spectrum analyzer visualization widget."""
    
    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(300, 150)
        
        # Spectrum analyzer
        self.spectrum_analyzer = SpectrumAnalyzer(
            sample_rate=16000,
            fft_size=1024,
            overlap=0.5
        )
        
        # Number of frequency bands to display
        self.num_bands = 20
        
        # Colors
        self.bg_color = QColor(30, 30, 30)
        self.bar_color = QColor(52, 152, 219)
        self.text_color = QColor(255, 255, 255)
        
        # Update timer
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update)
        self.update_timer.start(50)  # 20 FPS
        
        # Current spectrum data
        self._band_levels = np.zeros(self.num_bands)
        self._band_frequencies = np.zeros(self.num_bands)
    
    def update_audio_data(self, audio_data: np.ndarray) -> None:
        """Update with new audio data."""
        self.spectrum_analyzer.update(audio_data)
        
        # Get frequency bands
        self._band_frequencies, self._band_levels = self.spectrum_analyzer.get_frequency_bands(
            self.num_bands
        )
    
    def paintEvent(self, event) -> None:
        """Paint the spectrum visualization."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Get widget dimensions
        width = self.width()
        height = self.height()
        
        # Background
        painter.fillRect(self.rect(), self.bg_color)
        
        if len(self._band_levels) == 0:
            return
        
        # Calculate bar dimensions
        bar_width = (width - 20) // self.num_bands - 2
        max_bar_height = height - 40
        
        # Draw frequency bars
        for i, level in enumerate(self._band_levels):
            x = 10 + i * (bar_width + 2)
            bar_height = int(max_bar_height * level)
            y = height - 20 - bar_height
            
            # Color based on frequency
            hue = int(240 * (1.0 - i / self.num_bands))  # Blue to red
            color = QColor.fromHsv(hue, 200, 255)
            
            painter.fillRect(x, y, bar_width, bar_height, color)
        
        # Draw frequency labels (simplified)
        painter.setPen(QPen(self.text_color))
        painter.setFont(QFont("Arial", 8))
        
        # Show a few frequency markers
        if len(self._band_frequencies) > 0:
            for i in [0, self.num_bands // 2, self.num_bands - 1]:
                if i < len(self._band_frequencies):
                    x = 10 + i * (bar_width + 2)
                    freq = self._band_frequencies[i]
                    if freq >= 1000:
                        label = f"{freq/1000:.1f}k"
                    else:
                        label = f"{freq:.0f}"
                    painter.drawText(x, height - 5, label)
    
    def reset(self) -> None:
        """Reset the spectrum analyzer."""
        self.spectrum_analyzer.reset()
        self._band_levels = np.zeros(self.num_bands)
        self._band_frequencies = np.zeros(self.num_bands)


class WaveformWidget(QWidget):
    """Real-time waveform visualization widget."""
    
    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(400, 100)
        
        # Waveform visualizer
        self.waveform_visualizer = WaveformVisualizer(
            buffer_duration=2.0,
            sample_rate=16000,
            downsample_factor=8
        )
        
        # Colors
        self.bg_color = QColor(20, 20, 20)
        self.waveform_color = QColor(46, 204, 113)
        self.grid_color = QColor(60, 60, 60)
        self.text_color = QColor(255, 255, 255)
        
        # Update timer
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update)
        self.update_timer.start(50)  # 20 FPS
        
        # Current waveform data
        self._time_data = np.array([])
        self._amplitude_data = np.array([])
    
    def update_audio_data(self, audio_data: np.ndarray, timestamp: float) -> None:
        """Update with new audio data."""
        self.waveform_visualizer.update(audio_data, timestamp)
        
        # Get latest waveform data
        self._time_data, self._amplitude_data = self.waveform_visualizer.get_latest_samples(500)
    
    def paintEvent(self, event) -> None:
        """Paint the waveform visualization."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Get widget dimensions
        width = self.width()
        height = self.height()
        
        # Background
        painter.fillRect(self.rect(), self.bg_color)
        
        # Draw grid
        painter.setPen(QPen(self.grid_color, 1))
        
        # Horizontal grid lines
        for i in range(5):
            y = height * i / 4
            painter.drawLine(0, int(y), width, int(y))
        
        # Vertical grid lines
        for i in range(9):
            x = width * i / 8
            painter.drawLine(int(x), 0, int(x), height)
        
        # Draw waveform
        if len(self._amplitude_data) > 1:
            painter.setPen(QPen(self.waveform_color, 2))
            
            # Normalize amplitude data to widget height
            center_y = height // 2
            max_amplitude = max(np.max(np.abs(self._amplitude_data)), 1e-6)
            
            # Draw waveform lines
            for i in range(len(self._amplitude_data) - 1):
                x1 = int(width * i / len(self._amplitude_data))
                x2 = int(width * (i + 1) / len(self._amplitude_data))
                
                y1 = int(center_y - (self._amplitude_data[i] / max_amplitude) * center_y * 0.8)
                y2 = int(center_y - (self._amplitude_data[i + 1] / max_amplitude) * center_y * 0.8)
                
                painter.drawLine(x1, y1, x2, y2)
        
        # Draw center line
        painter.setPen(QPen(self.text_color, 1))
        painter.drawLine(0, height // 2, width, height // 2)
    
    def reset(self) -> None:
        """Reset the waveform visualizer."""
        self.waveform_visualizer.reset()
        self._time_data = np.array([])
        self._amplitude_data = np.array([])


class AudioVisualizationPanel(QWidget):
    """Combined audio visualization panel with level, spectrum, and waveform."""
    
    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._setup_ui()
        
        # Current timestamp for waveform
        self._current_timestamp = 0.0
    
    def _setup_ui(self) -> None:
        """Set up the visualization panel UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)
        
        # Title
        title_label = QLabel("Audio Visualization")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet("""
            QLabel {
                font-size: 12px;
                font-weight: bold;
                color: #2c3e50;
                background-color: #ecf0f1;
                border: 1px solid #bdc3c7;
                border-radius: 4px;
                padding: 3px;
            }
        """)
        layout.addWidget(title_label)
        
        # Audio level widget
        self.level_widget = AudioLevelWidget()
        layout.addWidget(self.level_widget)
        
        # Spectrum widget
        self.spectrum_widget = SpectrumWidget()
        layout.addWidget(self.spectrum_widget)
        
        # Waveform widget
        self.waveform_widget = WaveformWidget()
        layout.addWidget(self.waveform_widget)
        
        # Set size policy
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
    
    def update_audio_data(self, audio_data: np.ndarray) -> None:
        """Update all visualization widgets with new audio data."""
        import time
        self._current_timestamp = time.time()
        
        # Update all widgets
        self.level_widget.update_audio_data(audio_data)
        self.spectrum_widget.update_audio_data(audio_data)
        self.waveform_widget.update_audio_data(audio_data, self._current_timestamp)
    
    def reset(self) -> None:
        """Reset all visualization widgets."""
        self.level_widget.reset()
        self.spectrum_widget.reset()
        self.waveform_widget.reset()
        self._current_timestamp = 0.0