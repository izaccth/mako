"""Main application window for the real-time interpretation system."""

import sys
from typing import Optional, Dict, Any
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QTextEdit, QFrame, QSplitter, QStatusBar,
    QApplication, QMessageBox, QSizePolicy
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QSize
from PyQt6.QtGui import QFont, QIcon, QPalette, QColor, QPixmap, QKeySequence, QShortcut, QAction

from ..config.schemas import ApplicationConfig, GUIConfig
from ..audio.data_models import ASRResult, TranslationResult
from .audio_visualization import AudioVisualizationPanel
from .status_indicators import ProcessingStatusPanel, PerformanceMetricsWidget, ProcessingState
from .history_panel import HistoryPanel


class LanguageToggle(QWidget):
    """Language direction toggle widget (Thai ↔ English)."""
    
    language_changed = pyqtSignal(str, str)  # source_lang, target_lang
    
    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.source_lang = "th"
        self.target_lang = "en"
        self._setup_ui()
        self._connect_signals()
    
    def _setup_ui(self) -> None:
        """Set up the language toggle UI."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 5, 10, 5)
        layout.setSpacing(10)
        
        # Source language label
        self.source_label = QLabel("ไทย")
        self.source_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.source_label.setStyleSheet("""
            QLabel {
                font-size: 16px;
                font-weight: bold;
                color: #2c3e50;
                background-color: #ecf0f1;
                border: 2px solid #3498db;
                border-radius: 8px;
                padding: 8px 16px;
                min-width: 80px;
            }
        """)
        
        # Toggle button
        self.toggle_button = QPushButton("⇄")
        self.toggle_button.setFixedSize(50, 40)
        self.toggle_button.setStyleSheet("""
            QPushButton {
                font-size: 20px;
                font-weight: bold;
                color: #ffffff;
                background-color: #3498db;
                border: none;
                border-radius: 20px;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
            QPushButton:pressed {
                background-color: #21618c;
            }
        """)
        
        # Target language label
        self.target_label = QLabel("English")
        self.target_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.target_label.setStyleSheet("""
            QLabel {
                font-size: 16px;
                font-weight: bold;
                color: #2c3e50;
                background-color: #ecf0f1;
                border: 2px solid #e74c3c;
                border-radius: 8px;
                padding: 8px 16px;
                min-width: 80px;
            }
        """)
        
        layout.addWidget(self.source_label)
        layout.addWidget(self.toggle_button)
        layout.addWidget(self.target_label)
        layout.addStretch()
    
    def _connect_signals(self) -> None:
        """Connect widget signals."""
        self.toggle_button.clicked.connect(self._toggle_languages)
    
    def _toggle_languages(self) -> None:
        """Toggle between language directions."""
        # Swap languages
        self.source_lang, self.target_lang = self.target_lang, self.source_lang
        
        # Update labels
        if self.source_lang == "th":
            self.source_label.setText("ไทย")
            self.target_label.setText("English")
        else:
            self.source_label.setText("English")
            self.target_label.setText("ไทย")
        
        # Emit signal
        self.language_changed.emit(self.source_lang, self.target_lang)
    
    def get_language_pair(self) -> tuple[str, str]:
        """Get current language pair."""
        return self.source_lang, self.target_lang
    
    def set_language_pair(self, source: str, target: str) -> None:
        """Set language pair programmatically."""
        if (source, target) != (self.source_lang, self.target_lang):
            self.source_lang = source
            self.target_lang = target
            
            # Update labels
            if self.source_lang == "th":
                self.source_label.setText("ไทย")
                self.target_label.setText("English")
            else:
                self.source_label.setText("English")
                self.target_label.setText("ไทย")


class TextDisplayPanel(QWidget):
    """Text display panel for source and target text."""
    
    def __init__(self, title: str, is_source: bool = True, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.title = title
        self.is_source = is_source
        self._setup_ui()
    
    def _setup_ui(self) -> None:
        """Set up the text display panel UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(5)
        
        # Title label
        title_label = QLabel(self.title)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet("""
            QLabel {
                font-size: 14px;
                font-weight: bold;
                color: #2c3e50;
                background-color: #ecf0f1;
                border: 1px solid #bdc3c7;
                border-radius: 4px;
                padding: 5px;
            }
        """)
        
        # Text display area
        self.text_display = QTextEdit()
        self.text_display.setReadOnly(True)
        self.text_display.setMinimumHeight(150)
        
        # Set appropriate font for Thai text rendering
        if not self.is_source or self.title.startswith("ไทย"):
            # Use a font that supports Thai characters
            thai_font = QFont("Noto Sans Thai", 12)
            thai_font.setStyleHint(QFont.StyleHint.SansSerif)
            self.text_display.setFont(thai_font)
        else:
            # Use standard font for English
            english_font = QFont("Arial", 12)
            self.text_display.setFont(english_font)
        
        # Style the text display
        border_color = "#3498db" if self.is_source else "#e74c3c"
        self.text_display.setStyleSheet(f"""
            QTextEdit {{
                border: 2px solid {border_color};
                border-radius: 8px;
                padding: 10px;
                background-color: #ffffff;
                selection-background-color: #3498db;
                selection-color: #ffffff;
            }}
            QTextEdit:focus {{
                border-color: #2980b9;
            }}
        """)
        
        # Confidence and timing info
        self.info_label = QLabel("")
        self.info_label.setStyleSheet("""
            QLabel {
                font-size: 10px;
                color: #7f8c8d;
                padding: 2px;
            }
        """)
        
        layout.addWidget(title_label)
        layout.addWidget(self.text_display)
        layout.addWidget(self.info_label)
    
    def set_text(self, text: str, confidence: Optional[float] = None, 
                 processing_time: Optional[int] = None, model: Optional[str] = None) -> None:
        """Set text content with optional metadata."""
        self.text_display.setPlainText(text)
        
        # Update info label
        info_parts = []
        if confidence is not None:
            info_parts.append(f"Confidence: {confidence:.2f}")
        if processing_time is not None:
            info_parts.append(f"Time: {processing_time}ms")
        if model is not None:
            info_parts.append(f"Model: {model}")
        
        self.info_label.setText(" | ".join(info_parts))
    
    def clear_text(self) -> None:
        """Clear text content."""
        self.text_display.clear()
        self.info_label.clear()
    
    def get_text(self) -> str:
        """Get current text content."""
        return self.text_display.toPlainText()
    
    def update_title(self, title: str) -> None:
        """Update panel title."""
        self.title = title
        # Find and update title label
        title_label = self.findChild(QLabel)
        if title_label:
            title_label.setText(title)


class MainWindow(QMainWindow):
    """Main application window for real-time interpretation."""
    
    # Signals
    start_listening = pyqtSignal()
    stop_listening = pyqtSignal()
    language_changed = pyqtSignal(str, str)
    settings_requested = pyqtSignal()
    
    def __init__(self, config: Optional[ApplicationConfig] = None):
        super().__init__()
        self.config = config or ApplicationConfig()
        self.is_listening = False
        self.current_session = None
        
        self._setup_ui()
        self._setup_status_bar()
        self._setup_shortcuts()
        self._apply_theme()
        self._connect_signals()
    
    def _setup_ui(self) -> None:
        """Set up the main window UI."""
        # Window properties
        self.setWindowTitle("Real-time Thai-English Interpretation")
        self.setMinimumSize(800, 600)
        self.resize(
            self.config.gui.window_width,
            self.config.gui.window_height
        )
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)
        
        # Header section
        header_layout = self._create_header_section()
        main_layout.addLayout(header_layout)
        
        # Text display section
        text_splitter = self._create_text_display_section()
        main_layout.addWidget(text_splitter, 1)  # Give it stretch factor
        
        # Control section
        control_layout = self._create_control_section()
        main_layout.addLayout(control_layout)
    
    def _create_header_section(self) -> QHBoxLayout:
        """Create the header section with language toggle."""
        layout = QHBoxLayout()
        layout.setSpacing(20)
        
        # Application title
        title_label = QLabel("Real-time Interpretation")
        title_label.setStyleSheet("""
            QLabel {
                font-size: 24px;
                font-weight: bold;
                color: #2c3e50;
                padding: 10px;
            }
        """)
        
        # Language toggle
        self.language_toggle = LanguageToggle()
        
        # Settings button
        self.settings_button = QPushButton("⚙️ Settings")
        self.settings_button.setFixedSize(120, 40)
        self.settings_button.setStyleSheet("""
            QPushButton {
                font-size: 12px;
                color: #ffffff;
                background-color: #95a5a6;
                border: none;
                border-radius: 8px;
                padding: 8px;
            }
            QPushButton:hover {
                background-color: #7f8c8d;
            }
            QPushButton:pressed {
                background-color: #6c7b7d;
            }
        """)
        
        layout.addWidget(title_label)
        layout.addStretch()
        layout.addWidget(self.language_toggle)
        layout.addStretch()
        layout.addWidget(self.settings_button)
        
        return layout
    
    def _create_text_display_section(self) -> QSplitter:
        """Create the text display section with source and target panels."""
        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        main_splitter.setChildrenCollapsible(False)
        
        # Left side: Text panels
        text_splitter = QSplitter(Qt.Orientation.Horizontal)
        text_splitter.setChildrenCollapsible(False)
        
        # Source text panel
        self.source_panel = TextDisplayPanel("Source (ไทย)", is_source=True)
        
        # Target text panel  
        self.target_panel = TextDisplayPanel("Target (English)", is_source=False)
        
        text_splitter.addWidget(self.source_panel)
        text_splitter.addWidget(self.target_panel)
        text_splitter.setSizes([400, 400])  # Equal sizes
        
        # Middle: Visualization and status panels
        middle_panel = QWidget()
        middle_layout = QVBoxLayout(middle_panel)
        middle_layout.setContentsMargins(5, 5, 5, 5)
        middle_layout.setSpacing(5)
        
        # Audio visualization panel
        self.audio_visualization = AudioVisualizationPanel()
        middle_layout.addWidget(self.audio_visualization, 2)  # Give it more space
        
        # Processing status panel
        self.status_panel = ProcessingStatusPanel()
        middle_layout.addWidget(self.status_panel, 1)
        
        # Performance metrics widget
        self.metrics_widget = PerformanceMetricsWidget()
        middle_layout.addWidget(self.metrics_widget, 0)  # Fixed size
        
        # Right side: History panel
        self.history_panel = HistoryPanel(max_items=self.config.gui.max_history_items)
        
        # Add to main splitter
        main_splitter.addWidget(text_splitter)
        main_splitter.addWidget(middle_panel)
        main_splitter.addWidget(self.history_panel)
        main_splitter.setSizes([500, 200, 300])  # Text panels, middle, history
        
        return main_splitter
    
    def _create_control_section(self) -> QHBoxLayout:
        """Create the control section with start/stop button."""
        layout = QHBoxLayout()
        layout.setSpacing(20)
        
        # Start/Stop button
        self.start_stop_button = QPushButton("🎤 Start Listening")
        self.start_stop_button.setFixedSize(200, 60)
        self.start_stop_button.setStyleSheet("""
            QPushButton {
                font-size: 16px;
                font-weight: bold;
                color: #ffffff;
                background-color: #27ae60;
                border: none;
                border-radius: 12px;
                padding: 10px;
            }
            QPushButton:hover {
                background-color: #229954;
            }
            QPushButton:pressed {
                background-color: #1e8449;
            }
        """)
        
        # Status indicator
        self.status_indicator = QLabel("Ready")
        self.status_indicator.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_indicator.setStyleSheet("""
            QLabel {
                font-size: 14px;
                font-weight: bold;
                color: #27ae60;
                background-color: #d5f4e6;
                border: 2px solid #27ae60;
                border-radius: 8px;
                padding: 8px 16px;
                min-width: 100px;
            }
        """)
        
        layout.addStretch()
        layout.addWidget(self.start_stop_button)
        layout.addWidget(self.status_indicator)
        layout.addStretch()
        
        return layout
    
    def _setup_status_bar(self) -> None:
        """Set up the status bar."""
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        # Add permanent widgets to status bar
        self.status_bar.showMessage("Ready to start interpretation")
        
        # Resource usage label (will be updated by monitoring)
        self.resource_label = QLabel("CPU: 0% | RAM: 0% | GPU: 0%")
        self.resource_label.setStyleSheet("color: #7f8c8d; font-size: 10px;")
        self.status_bar.addPermanentWidget(self.resource_label)
    
    def _setup_shortcuts(self) -> None:
        """Set up keyboard shortcuts."""
        # Push-to-talk shortcut (Space bar)
        self.push_to_talk_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Space), self)
        self.push_to_talk_shortcut.activated.connect(self._handle_push_to_talk)
        
        # Toggle listening shortcut (Ctrl+Space)
        toggle_shortcut = QShortcut(QKeySequence("Ctrl+Space"), self)
        toggle_shortcut.activated.connect(self._toggle_listening)
        
        # Language toggle shortcut (Ctrl+L)
        lang_toggle_shortcut = QShortcut(QKeySequence("Ctrl+L"), self)
        lang_toggle_shortcut.activated.connect(self.language_toggle._toggle_languages)
        
        # Settings shortcut (Ctrl+,)
        settings_shortcut = QShortcut(QKeySequence("Ctrl+,"), self)
        settings_shortcut.activated.connect(self.settings_requested.emit)
        
        # Copy source text shortcut (Ctrl+1)
        copy_source_shortcut = QShortcut(QKeySequence("Ctrl+1"), self)
        copy_source_shortcut.activated.connect(self._copy_source_text)
        
        # Copy target text shortcut (Ctrl+2)
        copy_target_shortcut = QShortcut(QKeySequence("Ctrl+2"), self)
        copy_target_shortcut.activated.connect(self._copy_target_text)
        
        # Copy both texts shortcut (Ctrl+3)
        copy_both_shortcut = QShortcut(QKeySequence("Ctrl+3"), self)
        copy_both_shortcut.activated.connect(self._copy_both_texts)
        
        # Clear current text shortcut (Ctrl+Delete)
        clear_text_shortcut = QShortcut(QKeySequence("Ctrl+Delete"), self)
        clear_text_shortcut.activated.connect(self._clear_current_text)
        
        # Focus search shortcut (Ctrl+F) - handled by history panel
        
        # Navigation shortcuts
        # Focus source panel (Alt+1)
        focus_source_shortcut = QShortcut(QKeySequence("Alt+1"), self)
        focus_source_shortcut.activated.connect(lambda: self.source_panel.text_display.setFocus())
        
        # Focus target panel (Alt+2)
        focus_target_shortcut = QShortcut(QKeySequence("Alt+2"), self)
        focus_target_shortcut.activated.connect(lambda: self.target_panel.text_display.setFocus())
        
        # Focus history panel (Alt+3)
        focus_history_shortcut = QShortcut(QKeySequence("Alt+3"), self)
        focus_history_shortcut.activated.connect(lambda: self.history_panel.search_input.setFocus())
        
        # Help shortcut (F1)
        help_shortcut = QShortcut(QKeySequence("F1"), self)
        help_shortcut.activated.connect(self._show_help)
        
        # Track space key state for push-to-talk
        self.space_pressed = False
    
    def _apply_theme(self) -> None:
        """Apply theme based on configuration."""
        if self.config.gui.theme == "dark":
            self._apply_dark_theme()
        else:
            self._apply_light_theme()
    
    def _apply_light_theme(self) -> None:
        """Apply light theme."""
        self.setStyleSheet("""
            QMainWindow {
                background-color: #ffffff;
                color: #2c3e50;
            }
        """)
    
    def _apply_dark_theme(self) -> None:
        """Apply dark theme."""
        self.setStyleSheet("""
            QMainWindow {
                background-color: #2c3e50;
                color: #ecf0f1;
            }
            QWidget {
                background-color: #34495e;
                color: #ecf0f1;
            }
            QTextEdit {
                background-color: #2c3e50;
                color: #ecf0f1;
                border: 2px solid #3498db;
            }
        """)
    
    def _connect_signals(self) -> None:
        """Connect widget signals."""
        self.start_stop_button.clicked.connect(self._toggle_listening)
        self.language_toggle.language_changed.connect(self._on_language_changed)
        self.settings_button.clicked.connect(self.settings_requested.emit)
        
        # Connect status panel signals
        self.status_panel.pipeline_state_changed.connect(self._on_pipeline_state_changed)
        
        # Connect history panel signals
        self.history_panel.item_copied.connect(self._on_history_item_copied)
        self.history_panel.history_cleared.connect(self._on_history_cleared)
    
    def _toggle_listening(self) -> None:
        """Toggle listening state."""
        if self.is_listening:
            self._stop_listening()
        else:
            self._start_listening()
    
    def _start_listening(self) -> None:
        """Start listening for audio input."""
        self.is_listening = True
        self.start_stop_button.setText("🛑 Stop Listening")
        self.start_stop_button.setStyleSheet("""
            QPushButton {
                font-size: 16px;
                font-weight: bold;
                color: #ffffff;
                background-color: #e74c3c;
                border: none;
                border-radius: 12px;
                padding: 10px;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
            QPushButton:pressed {
                background-color: #a93226;
            }
        """)
        
        self._update_status("Listening...", "#e67e22")
        
        # Update status indicators
        self.status_panel.set_audio_state(ProcessingState.LISTENING)
        
        self.start_listening.emit()
    
    def _stop_listening(self) -> None:
        """Stop listening for audio input."""
        self.is_listening = False
        self.start_stop_button.setText("🎤 Start Listening")
        self.start_stop_button.setStyleSheet("""
            QPushButton {
                font-size: 16px;
                font-weight: bold;
                color: #ffffff;
                background-color: #27ae60;
                border: none;
                border-radius: 12px;
                padding: 10px;
            }
            QPushButton:hover {
                background-color: #229954;
            }
            QPushButton:pressed {
                background-color: #1e8449;
            }
        """)
        
        self._update_status("Ready", "#27ae60")
        
        # Reset status indicators
        self.status_panel.reset_all_states()
        self.audio_visualization.reset()
        self.metrics_widget.reset_metrics()
        
        self.stop_listening.emit()
    
    def _on_language_changed(self, source_lang: str, target_lang: str) -> None:
        """Handle language direction change."""
        # Update panel titles
        if source_lang == "th":
            self.source_panel.update_title("Source (ไทย)")
            self.target_panel.update_title("Target (English)")
        else:
            self.source_panel.update_title("Source (English)")
            self.target_panel.update_title("Target (ไทย)")
        
        # Clear existing text
        self.source_panel.clear_text()
        self.target_panel.clear_text()
        
        # Start new session in history
        language_pair = f"{source_lang}-{target_lang}"
        self.history_panel.start_new_session(language_pair)
        
        # Emit signal
        self.language_changed.emit(source_lang, target_lang)
    
    def _on_pipeline_state_changed(self, state: str) -> None:
        """Handle overall pipeline state change."""
        # Update main status based on pipeline state
        state_enum = ProcessingState(state)
        
        if state_enum == ProcessingState.LISTENING:
            self._update_status("Listening...", "#f39c12")
        elif state_enum == ProcessingState.PROCESSING_ASR:
            self._update_status("Processing speech...", "#3498db")
        elif state_enum == ProcessingState.PROCESSING_MT:
            self._update_status("Translating...", "#9b59b6")
        elif state_enum == ProcessingState.COMPLETED:
            self._update_status("Completed", "#27ae60")
        elif state_enum == ProcessingState.ERROR:
            self._update_status("Error", "#e74c3c")
        else:
            self._update_status("Ready", "#27ae60")
    
    def _update_status(self, message: str, color: str = "#27ae60") -> None:
        """Update status indicator."""
        self.status_indicator.setText(message)
        self.status_indicator.setStyleSheet(f"""
            QLabel {{
                font-size: 14px;
                font-weight: bold;
                color: {color};
                background-color: {color}20;
                border: 2px solid {color};
                border-radius: 8px;
                padding: 8px 16px;
                min-width: 100px;
            }}
        """)
        
        # Also update status bar
        self.status_bar.showMessage(f"Status: {message}")
    
    def _handle_push_to_talk(self) -> None:
        """Handle push-to-talk activation."""
        if not self.space_pressed:
            self.space_pressed = True
            if not self.is_listening:
                self._start_listening()
                self.status_bar.showMessage("Push-to-talk activated (release Space to stop)")
    
    def _copy_source_text(self) -> None:
        """Copy source text to clipboard."""
        text = self.source_panel.get_text()
        if text:
            clipboard = QApplication.clipboard()
            clipboard.setText(text)
            self.status_bar.showMessage("Source text copied to clipboard", 2000)
    
    def _copy_target_text(self) -> None:
        """Copy target text to clipboard."""
        text = self.target_panel.get_text()
        if text:
            clipboard = QApplication.clipboard()
            clipboard.setText(text)
            self.status_bar.showMessage("Target text copied to clipboard", 2000)
    
    def _copy_both_texts(self) -> None:
        """Copy both source and target texts to clipboard."""
        source_text = self.source_panel.get_text()
        target_text = self.target_panel.get_text()
        
        if source_text or target_text:
            clipboard = QApplication.clipboard()
            combined_text = f"{source_text} → {target_text}"
            clipboard.setText(combined_text)
            self.status_bar.showMessage("Both texts copied to clipboard", 2000)
    
    def _clear_current_text(self) -> None:
        """Clear current text in both panels."""
        self.source_panel.clear_text()
        self.target_panel.clear_text()
        self.status_bar.showMessage("Text cleared", 2000)
    
    def _show_help(self) -> None:
        """Show help dialog with keyboard shortcuts."""
        help_text = """
<h3>Keyboard Shortcuts</h3>
<table>
<tr><td><b>Space</b></td><td>Push-to-talk (hold)</td></tr>
<tr><td><b>Ctrl+Space</b></td><td>Toggle listening</td></tr>
<tr><td><b>Ctrl+L</b></td><td>Toggle language direction</td></tr>
<tr><td><b>Ctrl+,</b></td><td>Open settings</td></tr>
<tr><td><b>Ctrl+1</b></td><td>Copy source text</td></tr>
<tr><td><b>Ctrl+2</b></td><td>Copy target text</td></tr>
<tr><td><b>Ctrl+3</b></td><td>Copy both texts</td></tr>
<tr><td><b>Ctrl+Delete</b></td><td>Clear current text</td></tr>
<tr><td><b>Ctrl+F</b></td><td>Search history</td></tr>
<tr><td><b>Ctrl+E</b></td><td>Export history</td></tr>
<tr><td><b>Ctrl+Shift+C</b></td><td>Clear history</td></tr>
<tr><td><b>Alt+1</b></td><td>Focus source panel</td></tr>
<tr><td><b>Alt+2</b></td><td>Focus target panel</td></tr>
<tr><td><b>Alt+3</b></td><td>Focus history search</td></tr>
<tr><td><b>F1</b></td><td>Show this help</td></tr>
</table>
        """
        
        QMessageBox.information(self, "Keyboard Shortcuts", help_text)
    
    def _on_history_item_copied(self, message: str) -> None:
        """Handle history item copy notification."""
        self.status_bar.showMessage(message, 2000)
    
    def _on_history_cleared(self) -> None:
        """Handle history cleared notification."""
        self.status_bar.showMessage("Translation history cleared", 2000)
    
    # Public methods for external control
    
    def display_asr_result(self, result: ASRResult) -> None:
        """Display ASR result in source panel."""
        self.source_panel.set_text(
            result.text,
            confidence=result.confidence,
            processing_time=result.processing_time_ms,
            model=result.model_used
        )
        
        # Update status indicators
        self.status_panel.set_asr_state(ProcessingState.COMPLETED)
        self.status_panel.set_mt_state(ProcessingState.PROCESSING_MT)
        
        # Update metrics
        self.metrics_widget.update_asr_metrics(
            result.processing_time_ms,
            result.confidence
        )
    
    def display_translation_result(self, result: TranslationResult) -> None:
        """Display translation result in target panel."""
        self.target_panel.set_text(
            result.target_text,
            confidence=result.confidence,
            processing_time=result.processing_time_ms,
            model=result.model_used
        )
        
        # Add to history
        self.history_panel.add_translation(result)
        
        # Update status indicators
        self.status_panel.set_mt_state(ProcessingState.COMPLETED)
        
        # Update metrics
        self.metrics_widget.update_mt_metrics(
            result.processing_time_ms,
            result.confidence
        )
        
        # Return to listening state if still active
        if self.is_listening:
            self.status_panel.set_audio_state(ProcessingState.LISTENING)
        else:
            self.status_panel.reset_all_states()
    
    def update_resource_usage(self, cpu: float, memory: float, gpu: float) -> None:
        """Update resource usage display."""
        self.resource_label.setText(f"CPU: {cpu:.1f}% | RAM: {memory:.1f}% | GPU: {gpu:.1f}%")
    
    def update_audio_visualization(self, audio_data) -> None:
        """Update audio visualization with new audio data."""
        self.audio_visualization.update_audio_data(audio_data)
    
    def set_asr_processing(self, message: Optional[str] = None) -> None:
        """Set ASR processing state."""
        self.status_panel.set_asr_state(ProcessingState.PROCESSING_ASR, message)
    
    def set_mt_processing(self, message: Optional[str] = None) -> None:
        """Set MT processing state."""
        self.status_panel.set_mt_state(ProcessingState.PROCESSING_MT, message)
    
    def set_error_state(self, component: str, message: str) -> None:
        """Set error state for a component."""
        if component.lower() == "asr":
            self.status_panel.set_asr_state(ProcessingState.ERROR, message)
        elif component.lower() == "mt":
            self.status_panel.set_mt_state(ProcessingState.ERROR, message)
        elif component.lower() == "audio":
            self.status_panel.set_audio_state(ProcessingState.ERROR, message)
    
    def show_error(self, title: str, message: str) -> None:
        """Show error dialog."""
        QMessageBox.critical(self, title, message)
    
    def show_info(self, title: str, message: str) -> None:
        """Show info dialog."""
        QMessageBox.information(self, title, message)
    
    def get_language_pair(self) -> tuple[str, str]:
        """Get current language pair."""
        return self.language_toggle.get_language_pair()
    
    def set_language_pair(self, source: str, target: str) -> None:
        """Set language pair programmatically."""
        self.language_toggle.set_language_pair(source, target)
        self._on_language_changed(source, target)
    
    def get_history_panel(self) -> HistoryPanel:
        """Get the history panel instance."""
        return self.history_panel
    
    def clear_history(self) -> None:
        """Clear translation history."""
        self.history_panel.clear_history()
    
    def export_history(self) -> None:
        """Export translation history."""
        self.history_panel._export_history()
    
    def search_history(self, query: str) -> None:
        """Search translation history."""
        self.history_panel.search_history(query)
    
    def keyPressEvent(self, event) -> None:
        """Handle key press events."""
        # Handle space key for push-to-talk
        if event.key() == Qt.Key.Key_Space and not event.isAutoRepeat():
            if not self.space_pressed:
                self.space_pressed = True
                if not self.is_listening:
                    self._start_listening()
                    self.status_bar.showMessage("Push-to-talk activated (release Space to stop)")
        else:
            super().keyPressEvent(event)
    
    def keyReleaseEvent(self, event) -> None:
        """Handle key release events."""
        # Handle space key release for push-to-talk
        if event.key() == Qt.Key.Key_Space and not event.isAutoRepeat():
            if self.space_pressed:
                self.space_pressed = False
                if self.is_listening:
                    self._stop_listening()
                    self.status_bar.showMessage("Push-to-talk released")
        else:
            super().keyReleaseEvent(event)
    
    def closeEvent(self, event) -> None:
        """Handle window close event."""
        if self.is_listening:
            self._stop_listening()
        event.accept()


def main():
    """Main function for testing the GUI."""
    app = QApplication(sys.argv)
    
    # Create and show main window
    window = MainWindow()
    window.show()
    
    # Test with sample data
    from datetime import datetime
    
    # Simulate ASR result
    asr_result = ASRResult(
        text="สวัสดีครับ",
        confidence=0.95,
        language="th",
        processing_time_ms=800,
        model_used="pythaiASR",
        alternatives=["สวัสดีค่ะ"],
        timestamp=datetime.now()
    )
    
    # Simulate translation result
    translation_result = TranslationResult(
        source_text="สวัสดีครับ",
        target_text="Hello",
        source_lang="th",
        target_lang="en",
        confidence=0.92,
        processing_time_ms=300,
        model_used="marianmt_opus",
        alternatives=["Hi", "Greetings"],
        timestamp=datetime.now()
    )
    
    # Display results after a short delay
    QTimer.singleShot(2000, lambda: window.display_asr_result(asr_result))
    QTimer.singleShot(3000, lambda: window.display_translation_result(translation_result))
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()