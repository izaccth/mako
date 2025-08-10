"""Status indicator widgets for processing pipeline visualization."""

from typing import Optional, Dict, Any
from enum import Enum
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QProgressBar,
    QFrame, QSizePolicy, QGridLayout
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QPropertyAnimation, QEasingCurve
from PyQt6.QtGui import QColor, QFont, QPalette, QPixmap, QPainter, QBrush


class ProcessingState(Enum):
    """Processing state enumeration."""
    IDLE = "idle"
    LISTENING = "listening"
    PROCESSING_ASR = "processing_asr"
    PROCESSING_MT = "processing_mt"
    COMPLETED = "completed"
    ERROR = "error"


class StatusIndicator(QWidget):
    """Individual status indicator widget."""
    
    state_changed = pyqtSignal(str, str)  # component, state
    
    def __init__(self, component_name: str, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.component_name = component_name
        self.current_state = ProcessingState.IDLE
        self._setup_ui()
        
        # Animation timer for pulsing effect
        self.pulse_timer = QTimer()
        self.pulse_timer.timeout.connect(self._pulse_animation)
        self.pulse_opacity = 1.0
        self.pulse_direction = -1
    
    def _setup_ui(self) -> None:
        """Set up the status indicator UI."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(8)
        
        # Status icon/indicator
        self.status_icon = QLabel("●")
        self.status_icon.setFixedSize(16, 16)
        self.status_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_icon.setStyleSheet("""
            QLabel {
                font-size: 14px;
                font-weight: bold;
                color: #95a5a6;
                border-radius: 8px;
            }
        """)
        
        # Component name label
        self.name_label = QLabel(self.component_name)
        self.name_label.setStyleSheet("""
            QLabel {
                font-size: 11px;
                font-weight: bold;
                color: #2c3e50;
            }
        """)
        
        # Status text label
        self.status_label = QLabel("Idle")
        self.status_label.setStyleSheet("""
            QLabel {
                font-size: 10px;
                color: #7f8c8d;
            }
        """)
        
        # Progress bar (hidden by default)
        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(4)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setVisible(False)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: none;
                background-color: #ecf0f1;
                border-radius: 2px;
            }
            QProgressBar::chunk {
                background-color: #3498db;
                border-radius: 2px;
            }
        """)
        
        # Layout components
        info_layout = QVBoxLayout()
        info_layout.setSpacing(2)
        info_layout.addWidget(self.name_label)
        info_layout.addWidget(self.status_label)
        info_layout.addWidget(self.progress_bar)
        
        layout.addWidget(self.status_icon)
        layout.addLayout(info_layout)
        layout.addStretch()
        
        # Set initial state
        self.set_state(ProcessingState.IDLE)
    
    def set_state(self, state: ProcessingState, message: Optional[str] = None) -> None:
        """Set the current processing state."""
        self.current_state = state
        
        # Update status text
        if message:
            status_text = message
        else:
            status_text = self._get_default_status_text(state)
        
        self.status_label.setText(status_text)
        
        # Update visual appearance
        self._update_appearance(state)
        
        # Emit signal
        self.state_changed.emit(self.component_name, state.value)
    
    def _get_default_status_text(self, state: ProcessingState) -> str:
        """Get default status text for a state."""
        status_texts = {
            ProcessingState.IDLE: "Idle",
            ProcessingState.LISTENING: "Listening...",
            ProcessingState.PROCESSING_ASR: "Processing speech...",
            ProcessingState.PROCESSING_MT: "Translating...",
            ProcessingState.COMPLETED: "Completed",
            ProcessingState.ERROR: "Error"
        }
        return status_texts.get(state, "Unknown")
    
    def _update_appearance(self, state: ProcessingState) -> None:
        """Update visual appearance based on state."""
        # Stop any existing animations
        self.pulse_timer.stop()
        
        # Color and animation settings
        if state == ProcessingState.IDLE:
            color = "#95a5a6"  # Gray
            self.status_icon.setStyleSheet(f"""
                QLabel {{
                    font-size: 14px;
                    font-weight: bold;
                    color: {color};
                    border-radius: 8px;
                }}
            """)
            self.progress_bar.setVisible(False)
            
        elif state == ProcessingState.LISTENING:
            color = "#f39c12"  # Orange
            self.status_icon.setStyleSheet(f"""
                QLabel {{
                    font-size: 14px;
                    font-weight: bold;
                    color: {color};
                    border-radius: 8px;
                }}
            """)
            self.progress_bar.setVisible(False)
            # Start pulsing animation
            self.pulse_timer.start(100)
            
        elif state == ProcessingState.PROCESSING_ASR:
            color = "#3498db"  # Blue
            self.status_icon.setStyleSheet(f"""
                QLabel {{
                    font-size: 14px;
                    font-weight: bold;
                    color: {color};
                    border-radius: 8px;
                }}
            """)
            self.progress_bar.setVisible(True)
            self.progress_bar.setStyleSheet("""
                QProgressBar {
                    border: none;
                    background-color: #ecf0f1;
                    border-radius: 2px;
                }
                QProgressBar::chunk {
                    background-color: #3498db;
                    border-radius: 2px;
                }
            """)
            # Start indeterminate progress
            self.progress_bar.setRange(0, 0)
            
        elif state == ProcessingState.PROCESSING_MT:
            color = "#9b59b6"  # Purple
            self.status_icon.setStyleSheet(f"""
                QLabel {{
                    font-size: 14px;
                    font-weight: bold;
                    color: {color};
                    border-radius: 8px;
                }}
            """)
            self.progress_bar.setVisible(True)
            self.progress_bar.setStyleSheet("""
                QProgressBar {
                    border: none;
                    background-color: #ecf0f1;
                    border-radius: 2px;
                }
                QProgressBar::chunk {
                    background-color: #9b59b6;
                    border-radius: 2px;
                }
            """)
            # Start indeterminate progress
            self.progress_bar.setRange(0, 0)
            
        elif state == ProcessingState.COMPLETED:
            color = "#27ae60"  # Green
            self.status_icon.setStyleSheet(f"""
                QLabel {{
                    font-size: 14px;
                    font-weight: bold;
                    color: {color};
                    border-radius: 8px;
                }}
            """)
            self.progress_bar.setVisible(True)
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(100)
            self.progress_bar.setStyleSheet("""
                QProgressBar {
                    border: none;
                    background-color: #ecf0f1;
                    border-radius: 2px;
                }
                QProgressBar::chunk {
                    background-color: #27ae60;
                    border-radius: 2px;
                }
            """)
            
        elif state == ProcessingState.ERROR:
            color = "#e74c3c"  # Red
            self.status_icon.setStyleSheet(f"""
                QLabel {{
                    font-size: 14px;
                    font-weight: bold;
                    color: {color};
                    border-radius: 8px;
                }}
            """)
            self.progress_bar.setVisible(False)
    
    def _pulse_animation(self) -> None:
        """Animate pulsing effect for listening state."""
        self.pulse_opacity += self.pulse_direction * 0.1
        
        if self.pulse_opacity <= 0.3:
            self.pulse_direction = 1
            self.pulse_opacity = 0.3
        elif self.pulse_opacity >= 1.0:
            self.pulse_direction = -1
            self.pulse_opacity = 1.0
        
        # Update opacity
        opacity_value = int(255 * self.pulse_opacity)
        if self.current_state == ProcessingState.LISTENING:
            self.status_icon.setStyleSheet(f"""
                QLabel {{
                    font-size: 14px;
                    font-weight: bold;
                    color: rgba(243, 156, 18, {opacity_value});
                    border-radius: 8px;
                }}
            """)
    
    def set_progress(self, value: int) -> None:
        """Set progress bar value (0-100)."""
        if self.progress_bar.isVisible():
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(value)
    
    def get_state(self) -> ProcessingState:
        """Get current processing state."""
        return self.current_state


class ProcessingStatusPanel(QWidget):
    """Panel containing all processing status indicators."""
    
    pipeline_state_changed = pyqtSignal(str)  # overall pipeline state
    
    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._setup_ui()
        
        # Component states
        self.component_states = {
            "Audio": ProcessingState.IDLE,
            "ASR": ProcessingState.IDLE,
            "MT": ProcessingState.IDLE
        }
        
        # Overall pipeline state
        self.pipeline_state = ProcessingState.IDLE
    
    def _setup_ui(self) -> None:
        """Set up the status panel UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)
        
        # Title
        title_label = QLabel("Processing Status")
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
        
        # Status indicators
        self.audio_indicator = StatusIndicator("Audio")
        self.asr_indicator = StatusIndicator("ASR")
        self.mt_indicator = StatusIndicator("MT")
        
        # Connect signals
        self.audio_indicator.state_changed.connect(self._on_component_state_changed)
        self.asr_indicator.state_changed.connect(self._on_component_state_changed)
        self.mt_indicator.state_changed.connect(self._on_component_state_changed)
        
        layout.addWidget(self.audio_indicator)
        layout.addWidget(self.asr_indicator)
        layout.addWidget(self.mt_indicator)
        
        # Overall status
        self.overall_status = QLabel("System Ready")
        self.overall_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.overall_status.setStyleSheet("""
            QLabel {
                font-size: 11px;
                font-weight: bold;
                color: #27ae60;
                background-color: #d5f4e6;
                border: 1px solid #27ae60;
                border-radius: 4px;
                padding: 5px;
                margin-top: 5px;
            }
        """)
        layout.addWidget(self.overall_status)
        
        layout.addStretch()
        
        # Set size policy
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
    
    def _on_component_state_changed(self, component: str, state: str) -> None:
        """Handle component state change."""
        state_enum = ProcessingState(state)
        self.component_states[component] = state_enum
        
        # Update overall pipeline state
        self._update_pipeline_state()
    
    def _update_pipeline_state(self) -> None:
        """Update overall pipeline state based on component states."""
        states = list(self.component_states.values())
        
        # Determine overall state
        if ProcessingState.ERROR in states:
            new_state = ProcessingState.ERROR
            status_text = "System Error"
            status_color = "#e74c3c"
            bg_color = "#fadbd8"
            
        elif ProcessingState.PROCESSING_ASR in states:
            new_state = ProcessingState.PROCESSING_ASR
            status_text = "Processing Speech..."
            status_color = "#3498db"
            bg_color = "#d6eaf8"
            
        elif ProcessingState.PROCESSING_MT in states:
            new_state = ProcessingState.PROCESSING_MT
            status_text = "Translating..."
            status_color = "#9b59b6"
            bg_color = "#e8daef"
            
        elif ProcessingState.LISTENING in states:
            new_state = ProcessingState.LISTENING
            status_text = "Listening for Speech..."
            status_color = "#f39c12"
            bg_color = "#fdeaa7"
            
        elif ProcessingState.COMPLETED in states:
            new_state = ProcessingState.COMPLETED
            status_text = "Processing Complete"
            status_color = "#27ae60"
            bg_color = "#d5f4e6"
            
        else:
            new_state = ProcessingState.IDLE
            status_text = "System Ready"
            status_color = "#27ae60"
            bg_color = "#d5f4e6"
        
        # Update overall status display
        self.overall_status.setText(status_text)
        self.overall_status.setStyleSheet(f"""
            QLabel {{
                font-size: 11px;
                font-weight: bold;
                color: {status_color};
                background-color: {bg_color};
                border: 1px solid {status_color};
                border-radius: 4px;
                padding: 5px;
                margin-top: 5px;
            }}
        """)
        
        # Emit signal if state changed
        if new_state != self.pipeline_state:
            self.pipeline_state = new_state
            self.pipeline_state_changed.emit(new_state.value)
    
    # Public methods for external control
    
    def set_audio_state(self, state: ProcessingState, message: Optional[str] = None) -> None:
        """Set audio processing state."""
        self.audio_indicator.set_state(state, message)
    
    def set_asr_state(self, state: ProcessingState, message: Optional[str] = None) -> None:
        """Set ASR processing state."""
        self.asr_indicator.set_state(state, message)
    
    def set_mt_state(self, state: ProcessingState, message: Optional[str] = None) -> None:
        """Set MT processing state."""
        self.mt_indicator.set_state(state, message)
    
    def set_asr_progress(self, value: int) -> None:
        """Set ASR progress (0-100)."""
        self.asr_indicator.set_progress(value)
    
    def set_mt_progress(self, value: int) -> None:
        """Set MT progress (0-100)."""
        self.mt_indicator.set_progress(value)
    
    def reset_all_states(self) -> None:
        """Reset all components to idle state."""
        self.set_audio_state(ProcessingState.IDLE)
        self.set_asr_state(ProcessingState.IDLE)
        self.set_mt_state(ProcessingState.IDLE)
    
    def get_pipeline_state(self) -> ProcessingState:
        """Get current overall pipeline state."""
        return self.pipeline_state


class PerformanceMetricsWidget(QWidget):
    """Widget displaying performance metrics and timing information."""
    
    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._setup_ui()
        
        # Metrics data
        self.metrics = {
            "asr_time": 0,
            "mt_time": 0,
            "total_time": 0,
            "asr_confidence": 0.0,
            "mt_confidence": 0.0
        }
    
    def _setup_ui(self) -> None:
        """Set up the metrics widget UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(3)
        
        # Title
        title_label = QLabel("Performance Metrics")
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
        
        # Metrics grid
        metrics_layout = QGridLayout()
        metrics_layout.setSpacing(3)
        
        # Timing metrics
        self.asr_time_label = QLabel("ASR: 0ms")
        self.mt_time_label = QLabel("MT: 0ms")
        self.total_time_label = QLabel("Total: 0ms")
        
        # Confidence metrics
        self.asr_conf_label = QLabel("ASR Conf: 0%")
        self.mt_conf_label = QLabel("MT Conf: 0%")
        
        # Style labels
        label_style = """
            QLabel {
                font-size: 10px;
                color: #2c3e50;
                padding: 2px;
            }
        """
        
        for label in [self.asr_time_label, self.mt_time_label, self.total_time_label,
                     self.asr_conf_label, self.mt_conf_label]:
            label.setStyleSheet(label_style)
        
        # Add to grid
        metrics_layout.addWidget(self.asr_time_label, 0, 0)
        metrics_layout.addWidget(self.asr_conf_label, 0, 1)
        metrics_layout.addWidget(self.mt_time_label, 1, 0)
        metrics_layout.addWidget(self.mt_conf_label, 1, 1)
        metrics_layout.addWidget(self.total_time_label, 2, 0, 1, 2)
        
        layout.addLayout(metrics_layout)
        layout.addStretch()
        
        # Set size policy
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
    
    def update_asr_metrics(self, processing_time: int, confidence: float) -> None:
        """Update ASR metrics."""
        self.metrics["asr_time"] = processing_time
        self.metrics["asr_confidence"] = confidence
        
        self.asr_time_label.setText(f"ASR: {processing_time}ms")
        self.asr_conf_label.setText(f"ASR Conf: {confidence*100:.0f}%")
        
        self._update_total_time()
    
    def update_mt_metrics(self, processing_time: int, confidence: float) -> None:
        """Update MT metrics."""
        self.metrics["mt_time"] = processing_time
        self.metrics["mt_confidence"] = confidence
        
        self.mt_time_label.setText(f"MT: {processing_time}ms")
        self.mt_conf_label.setText(f"MT Conf: {confidence*100:.0f}%")
        
        self._update_total_time()
    
    def _update_total_time(self) -> None:
        """Update total processing time."""
        total = self.metrics["asr_time"] + self.metrics["mt_time"]
        self.metrics["total_time"] = total
        
        # Color code based on performance
        if total <= 1500:  # Good performance
            color = "#27ae60"
        elif total <= 2500:  # Acceptable performance
            color = "#f39c12"
        else:  # Poor performance
            color = "#e74c3c"
        
        self.total_time_label.setText(f"Total: {total}ms")
        self.total_time_label.setStyleSheet(f"""
            QLabel {{
                font-size: 10px;
                font-weight: bold;
                color: {color};
                padding: 2px;
            }}
        """)
    
    def reset_metrics(self) -> None:
        """Reset all metrics."""
        self.metrics = {
            "asr_time": 0,
            "mt_time": 0,
            "total_time": 0,
            "asr_confidence": 0.0,
            "mt_confidence": 0.0
        }
        
        self.asr_time_label.setText("ASR: 0ms")
        self.mt_time_label.setText("MT: 0ms")
        self.total_time_label.setText("Total: 0ms")
        self.asr_conf_label.setText("ASR Conf: 0%")
        self.mt_conf_label.setText("MT Conf: 0%")
        
        # Reset total time color
        self.total_time_label.setStyleSheet("""
            QLabel {
                font-size: 10px;
                color: #2c3e50;
                padding: 2px;
            }
        """)