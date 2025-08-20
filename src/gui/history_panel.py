"""Translation history panel with search and export functionality."""

import json
import csv
from datetime import datetime
from typing import List, Optional, Dict, Any
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QScrollArea, QFrame,
    QLabel, QPushButton, QLineEdit, QTextEdit, QSplitter,
    QListWidget, QListWidgetItem, QMessageBox, QFileDialog,
    QMenu, QApplication, QCheckBox, QSpinBox, QComboBox
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer, QMimeData
from PyQt6.QtGui import QFont, QAction, QKeySequence, QShortcut, QClipboard

from ..audio.data_models import TranslationResult, ProcessingSession


class TranslationHistoryItem(QFrame):
    """Individual translation history item widget."""
    
    # Signals
    copy_requested = pyqtSignal(str, str)  # source_text, target_text
    delete_requested = pyqtSignal(str)  # item_id
    
    def __init__(self, translation: TranslationResult, item_id: str, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.translation = translation
        self.item_id = item_id
        self._setup_ui()
        self._setup_context_menu()
        # Ensure widget is visible by default
        self.setVisible(True)
    
    def _setup_ui(self) -> None:
        """Set up the history item UI."""
        self.setFrameStyle(QFrame.Shape.Box)
        self.setStyleSheet("""
            QFrame {
                border: 1px solid #bdc3c7;
                border-radius: 8px;
                background-color: #ffffff;
                margin: 2px;
                padding: 5px;
            }
            QFrame:hover {
                border-color: #3498db;
                background-color: #f8f9fa;
            }
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(5)
        
        # Header with timestamp and language pair
        header_layout = QHBoxLayout()
        header_layout.setSpacing(10)
        
        # Timestamp
        timestamp_label = QLabel(self.translation.timestamp.strftime("%H:%M:%S"))
        timestamp_label.setStyleSheet("""
            QLabel {
                font-size: 10px;
                color: #7f8c8d;
                font-weight: bold;
            }
        """)
        
        # Language pair indicator
        lang_pair = f"{self.translation.source_lang.upper()} → {self.translation.target_lang.upper()}"
        lang_label = QLabel(lang_pair)
        lang_label.setStyleSheet("""
            QLabel {
                font-size: 10px;
                color: #3498db;
                font-weight: bold;
                background-color: #ecf0f1;
                border-radius: 4px;
                padding: 2px 6px;
            }
        """)
        
        # Confidence indicator
        confidence_label = QLabel(f"{self.translation.confidence:.2f}")
        confidence_color = "#27ae60" if self.translation.confidence >= 0.8 else "#f39c12" if self.translation.confidence >= 0.6 else "#e74c3c"
        confidence_label.setStyleSheet(f"""
            QLabel {{
                font-size: 10px;
                color: {confidence_color};
                font-weight: bold;
                background-color: {confidence_color}20;
                border-radius: 4px;
                padding: 2px 6px;
            }}
        """)
        
        header_layout.addWidget(timestamp_label)
        header_layout.addWidget(lang_label)
        header_layout.addWidget(confidence_label)
        header_layout.addStretch()
        
        # Copy button
        self.copy_button = QPushButton("📋")
        self.copy_button.setFixedSize(24, 24)
        self.copy_button.setToolTip("Copy translation")
        self.copy_button.setStyleSheet("""
            QPushButton {
                border: none;
                border-radius: 12px;
                background-color: #ecf0f1;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #d5dbdb;
            }
        """)
        self.copy_button.clicked.connect(self._copy_translation)
        
        header_layout.addWidget(self.copy_button)
        
        # Text content
        content_layout = QHBoxLayout()
        content_layout.setSpacing(10)
        
        # Source text
        source_label = QLabel(self.translation.source_text)
        source_label.setWordWrap(True)
        source_label.setStyleSheet("""
            QLabel {
                font-size: 12px;
                color: #2c3e50;
                background-color: #e8f4fd;
                border-left: 3px solid #3498db;
                padding: 8px;
                border-radius: 4px;
            }
        """)
        
        # Set appropriate font for Thai text
        if self.translation.source_lang == "th":
            thai_font = QFont("Noto Sans Thai", 12)
            thai_font.setStyleHint(QFont.StyleHint.SansSerif)
            source_label.setFont(thai_font)
        
        # Arrow
        arrow_label = QLabel("→")
        arrow_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        arrow_label.setStyleSheet("""
            QLabel {
                font-size: 16px;
                color: #7f8c8d;
                font-weight: bold;
            }
        """)
        
        # Target text
        target_label = QLabel(self.translation.target_text)
        target_label.setWordWrap(True)
        target_label.setStyleSheet("""
            QLabel {
                font-size: 12px;
                color: #2c3e50;
                background-color: #fdf2e9;
                border-left: 3px solid #e67e22;
                padding: 8px;
                border-radius: 4px;
            }
        """)
        
        # Set appropriate font for Thai text
        if self.translation.target_lang == "th":
            thai_font = QFont("Noto Sans Thai", 12)
            thai_font.setStyleHint(QFont.StyleHint.SansSerif)
            target_label.setFont(thai_font)
        
        content_layout.addWidget(source_label, 1)
        content_layout.addWidget(arrow_label, 0)
        content_layout.addWidget(target_label, 1)
        
        # Metadata footer
        footer_layout = QHBoxLayout()
        footer_layout.setSpacing(10)
        
        model_label = QLabel(f"Model: {self.translation.model_used}")
        model_label.setStyleSheet("""
            QLabel {
                font-size: 9px;
                color: #95a5a6;
            }
        """)
        
        time_label = QLabel(f"Time: {self.translation.processing_time_ms}ms")
        time_label.setStyleSheet("""
            QLabel {
                font-size: 9px;
                color: #95a5a6;
            }
        """)
        
        footer_layout.addWidget(model_label)
        footer_layout.addWidget(time_label)
        footer_layout.addStretch()
        
        # Add all layouts
        layout.addLayout(header_layout)
        layout.addLayout(content_layout)
        layout.addLayout(footer_layout)
    
    def _setup_context_menu(self) -> None:
        """Set up context menu for the history item."""
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_context_menu)
    
    def _show_context_menu(self, position) -> None:
        """Show context menu."""
        menu = QMenu(self)
        
        # Copy actions
        copy_source_action = QAction("Copy Source Text", self)
        copy_source_action.triggered.connect(lambda: self._copy_text(self.translation.source_text))
        menu.addAction(copy_source_action)
        
        copy_target_action = QAction("Copy Target Text", self)
        copy_target_action.triggered.connect(lambda: self._copy_text(self.translation.target_text))
        menu.addAction(copy_target_action)
        
        copy_both_action = QAction("Copy Both", self)
        copy_both_action.triggered.connect(self._copy_translation)
        menu.addAction(copy_both_action)
        
        menu.addSeparator()
        
        # Delete action
        delete_action = QAction("Delete", self)
        delete_action.triggered.connect(lambda: self.delete_requested.emit(self.item_id))
        menu.addAction(delete_action)
        
        menu.exec(self.mapToGlobal(position))
    
    def _copy_text(self, text: str) -> None:
        """Copy text to clipboard."""
        clipboard = QApplication.clipboard()
        clipboard.setText(text)
    
    def _copy_translation(self) -> None:
        """Copy full translation to clipboard."""
        self.copy_requested.emit(self.translation.source_text, self.translation.target_text)
    
    def matches_search(self, query: str) -> bool:
        """Check if this item matches the search query."""
        if not query:
            return True
        query = query.lower()
        return (query in self.translation.source_text.lower() or 
                query in self.translation.target_text.lower() or
                query in self.translation.model_used.lower())


class HistoryPanel(QWidget):
    """Translation history panel with search and export functionality."""
    
    # Signals
    history_cleared = pyqtSignal()
    item_copied = pyqtSignal(str)  # message
    
    def __init__(self, max_items: int = 100, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.max_items = max_items
        self.history_items: List[TranslationHistoryItem] = []
        self.filtered_items: List[TranslationHistoryItem] = []
        self.current_session: Optional[ProcessingSession] = None
        self._item_counter = 0
        
        self._setup_ui()
        self._setup_shortcuts()
        self._connect_signals()
    
    def _setup_ui(self) -> None:
        """Set up the history panel UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)
        
        # Header section
        header_layout = self._create_header_section()
        layout.addLayout(header_layout)
        
        # Search section
        search_layout = self._create_search_section()
        layout.addLayout(search_layout)
        
        # History list section
        self.scroll_area = self._create_history_list_section()
        layout.addWidget(self.scroll_area, 1)  # Give it stretch factor
        
        # Footer section
        footer_layout = self._create_footer_section()
        layout.addLayout(footer_layout)
    
    def _create_header_section(self) -> QHBoxLayout:
        """Create the header section."""
        layout = QHBoxLayout()
        layout.setSpacing(10)
        
        # Title
        title_label = QLabel("Translation History")
        title_label.setStyleSheet("""
            QLabel {
                font-size: 14px;
                font-weight: bold;
                color: #2c3e50;
                padding: 5px;
            }
        """)
        
        # Item count
        self.count_label = QLabel("0 items")
        self.count_label.setStyleSheet("""
            QLabel {
                font-size: 10px;
                color: #7f8c8d;
                padding: 5px;
            }
        """)
        
        # Clear button
        self.clear_button = QPushButton("🗑️ Clear")
        self.clear_button.setFixedSize(80, 30)
        self.clear_button.setToolTip("Clear all history (Ctrl+Shift+C)")
        self.clear_button.setStyleSheet("""
            QPushButton {
                font-size: 10px;
                color: #ffffff;
                background-color: #e74c3c;
                border: none;
                border-radius: 4px;
                padding: 4px;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
            QPushButton:disabled {
                background-color: #bdc3c7;
            }
        """)
        self.clear_button.setEnabled(False)
        
        layout.addWidget(title_label)
        layout.addStretch()
        layout.addWidget(self.count_label)
        layout.addWidget(self.clear_button)
        
        return layout
    
    def _create_search_section(self) -> QHBoxLayout:
        """Create the search section."""
        layout = QHBoxLayout()
        layout.setSpacing(5)
        
        # Search input
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search translations... (Ctrl+F)")
        self.search_input.setStyleSheet("""
            QLineEdit {
                font-size: 11px;
                padding: 6px;
                border: 1px solid #bdc3c7;
                border-radius: 4px;
                background-color: #ffffff;
            }
            QLineEdit:focus {
                border-color: #3498db;
            }
        """)
        
        # Search clear button
        self.search_clear_button = QPushButton("✕")
        self.search_clear_button.setFixedSize(24, 24)
        self.search_clear_button.setToolTip("Clear search")
        self.search_clear_button.setStyleSheet("""
            QPushButton {
                border: none;
                border-radius: 12px;
                background-color: #ecf0f1;
                font-size: 10px;
            }
            QPushButton:hover {
                background-color: #d5dbdb;
            }
        """)
        self.search_clear_button.setVisible(False)
        
        layout.addWidget(self.search_input)
        layout.addWidget(self.search_clear_button)
        
        return layout
    
    def _create_history_list_section(self) -> QScrollArea:
        """Create the scrollable history list section."""
        # Create scroll area
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll_area.setStyleSheet("""
            QScrollArea {
                border: 1px solid #bdc3c7;
                border-radius: 4px;
                background-color: #ffffff;
            }
        """)
        
        # Create content widget
        self.history_content = QWidget()
        self.history_layout = QVBoxLayout(self.history_content)
        self.history_layout.setContentsMargins(5, 5, 5, 5)
        self.history_layout.setSpacing(3)
        self.history_layout.addStretch()  # Push items to top
        
        # Empty state label
        self.empty_label = QLabel("No translations yet.\nStart speaking to see your translation history here.")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setStyleSheet("""
            QLabel {
                font-size: 12px;
                color: #95a5a6;
                padding: 40px;
                background-color: #f8f9fa;
                border-radius: 8px;
                margin: 20px;
            }
        """)
        self.history_layout.addWidget(self.empty_label)
        
        scroll_area.setWidget(self.history_content)
        return scroll_area
    
    def _create_footer_section(self) -> QHBoxLayout:
        """Create the footer section with export options."""
        layout = QHBoxLayout()
        layout.setSpacing(5)
        
        # Auto-scroll checkbox
        self.auto_scroll_checkbox = QCheckBox("Auto-scroll")
        self.auto_scroll_checkbox.setChecked(True)
        self.auto_scroll_checkbox.setStyleSheet("""
            QCheckBox {
                font-size: 10px;
                color: #7f8c8d;
            }
        """)
        
        # Max items spinner
        max_items_label = QLabel("Max items:")
        max_items_label.setStyleSheet("""
            QLabel {
                font-size: 10px;
                color: #7f8c8d;
            }
        """)
        
        self.max_items_spinner = QSpinBox()
        self.max_items_spinner.setRange(10, 1000)
        self.max_items_spinner.setValue(self.max_items)
        self.max_items_spinner.setFixedWidth(60)
        self.max_items_spinner.setStyleSheet("""
            QSpinBox {
                font-size: 10px;
                padding: 2px;
                border: 1px solid #bdc3c7;
                border-radius: 2px;
            }
        """)
        
        # Export button
        self.export_button = QPushButton("📤 Export")
        self.export_button.setFixedSize(80, 25)
        self.export_button.setToolTip("Export history (Ctrl+E)")
        self.export_button.setStyleSheet("""
            QPushButton {
                font-size: 10px;
                color: #ffffff;
                background-color: #3498db;
                border: none;
                border-radius: 4px;
                padding: 4px;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
            QPushButton:disabled {
                background-color: #bdc3c7;
            }
        """)
        self.export_button.setEnabled(False)
        
        layout.addWidget(self.auto_scroll_checkbox)
        layout.addStretch()
        layout.addWidget(max_items_label)
        layout.addWidget(self.max_items_spinner)
        layout.addWidget(self.export_button)
        
        return layout
    
    def _setup_shortcuts(self) -> None:
        """Set up keyboard shortcuts."""
        # Search shortcut (Ctrl+F)
        search_shortcut = QShortcut(QKeySequence("Ctrl+F"), self)
        search_shortcut.activated.connect(self._focus_search)
        
        # Clear history shortcut (Ctrl+Shift+C)
        clear_shortcut = QShortcut(QKeySequence("Ctrl+Shift+C"), self)
        clear_shortcut.activated.connect(self._clear_history)
        
        # Export shortcut (Ctrl+E)
        export_shortcut = QShortcut(QKeySequence("Ctrl+E"), self)
        export_shortcut.activated.connect(self._export_history)
        
        # Copy shortcut (Ctrl+C) - handled by individual items
        
        # Escape to clear search
        escape_shortcut = QShortcut(QKeySequence("Escape"), self)
        escape_shortcut.activated.connect(self._clear_search)
    
    def _connect_signals(self) -> None:
        """Connect widget signals."""
        self.search_input.textChanged.connect(self._filter_history)
        self.search_clear_button.clicked.connect(self._clear_search)
        self.clear_button.clicked.connect(self._clear_history)
        self.export_button.clicked.connect(self._export_history)
        self.max_items_spinner.valueChanged.connect(self._update_max_items)
    
    def _focus_search(self) -> None:
        """Focus the search input."""
        self.search_input.setFocus(Qt.FocusReason.ShortcutFocusReason)
        self.search_input.selectAll()
    
    def _filter_history(self, query: str) -> None:
        """Filter history items based on search query."""
        query = query.strip()
        
        # Show/hide search clear button
        self.search_clear_button.setVisible(bool(query))
        
        if not query:
            # Show all items
            self.filtered_items = self.history_items.copy()
        else:
            # Filter items
            self.filtered_items = [item for item in self.history_items if item.matches_search(query)]
        
        self._update_display()
    
    def _clear_search(self) -> None:
        """Clear search input."""
        self.search_input.clear()
    
    def _clear_history(self) -> None:
        """Clear all history items."""
        if not self.history_items:
            return
        
        # Confirm with user
        reply = QMessageBox.question(
            self,
            "Clear History",
            "Are you sure you want to clear all translation history?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            # Clear all items
            for item in self.history_items:
                item.setParent(None)
                item.deleteLater()
            
            self.history_items.clear()
            self.filtered_items.clear()
            self._item_counter = 0
            
            # Clear search input as well
            self.search_input.clear()
            
            self._update_display()
            self._update_buttons()
            
            self.history_cleared.emit()
    
    def _export_history(self) -> None:
        """Export history to file."""
        if not self.history_items:
            QMessageBox.information(self, "Export History", "No history to export.")
            return
        
        # Get export format
        formats = {
            "JSON (*.json)": self._export_json,
            "CSV (*.csv)": self._export_csv,
            "Text (*.txt)": self._export_text
        }
        
        file_path, selected_filter = QFileDialog.getSaveFileName(
            self,
            "Export Translation History",
            f"translation_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            ";;".join(formats.keys())
        )
        
        if file_path and selected_filter in formats:
            try:
                formats[selected_filter](file_path)
                QMessageBox.information(self, "Export Complete", f"History exported to:\n{file_path}")
            except Exception as e:
                QMessageBox.critical(self, "Export Error", f"Failed to export history:\n{str(e)}")
    
    def _export_json(self, file_path: str) -> None:
        """Export history as JSON."""
        data = []
        for item in self.history_items:
            translation = item.translation
            data.append({
                "timestamp": translation.timestamp.isoformat(),
                "source_text": translation.source_text,
                "target_text": translation.target_text,
                "source_lang": translation.source_lang,
                "target_lang": translation.target_lang,
                "confidence": translation.confidence,
                "processing_time_ms": translation.processing_time_ms,
                "model_used": translation.model_used,
                "alternatives": translation.alternatives
            })
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    
    def _export_csv(self, file_path: str) -> None:
        """Export history as CSV."""
        with open(file_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # Header
            writer.writerow([
                "Timestamp", "Source Text", "Target Text", "Source Lang", 
                "Target Lang", "Confidence", "Processing Time (ms)", "Model Used"
            ])
            
            # Data
            for item in self.history_items:
                translation = item.translation
                writer.writerow([
                    translation.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                    translation.source_text,
                    translation.target_text,
                    translation.source_lang,
                    translation.target_lang,
                    translation.confidence,
                    translation.processing_time_ms,
                    translation.model_used
                ])
    
    def _export_text(self, file_path: str) -> None:
        """Export history as plain text."""
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write("Translation History Export\n")
            f.write("=" * 50 + "\n\n")
            
            for item in self.history_items:
                translation = item.translation
                f.write(f"Timestamp: {translation.timestamp.strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Language: {translation.source_lang} → {translation.target_lang}\n")
                f.write(f"Source: {translation.source_text}\n")
                f.write(f"Target: {translation.target_text}\n")
                f.write(f"Confidence: {translation.confidence:.2f}\n")
                f.write(f"Model: {translation.model_used}\n")
                f.write(f"Time: {translation.processing_time_ms}ms\n")
                f.write("-" * 30 + "\n\n")
    
    def _update_max_items(self, value: int) -> None:
        """Update maximum number of items."""
        self.max_items = value
        
        # Remove excess items if necessary
        if len(self.history_items) > self.max_items:
            excess_items = self.history_items[:-self.max_items]
            for item in excess_items:
                item.setParent(None)
                item.deleteLater()
            
            self.history_items = self.history_items[-self.max_items:]
            self._filter_history(self.search_input.text())
    
    def _update_display(self) -> None:
        """Update the display with filtered items."""
        # Hide all items first
        for item in self.history_items:
            item.setVisible(False)
        
        # Show filtered items
        for item in self.filtered_items:
            item.setVisible(True)
        
        # Update empty state - show empty label when no history items exist
        self.empty_label.setVisible(len(self.history_items) == 0)
        
        # Update count
        if self.search_input.text().strip():
            self.count_label.setText(f"{len(self.filtered_items)}/{len(self.history_items)} items")
        else:
            self.count_label.setText(f"{len(self.history_items)} items")
        
        # Auto-scroll to bottom if enabled and not searching
        if (self.auto_scroll_checkbox.isChecked() and 
            not self.search_input.text().strip() and 
            self.filtered_items):
            QTimer.singleShot(100, self._scroll_to_bottom)
    
    def _update_buttons(self) -> None:
        """Update button states."""
        has_items = len(self.history_items) > 0
        self.clear_button.setEnabled(has_items)
        self.export_button.setEnabled(has_items)
    
    def _scroll_to_bottom(self) -> None:
        """Scroll to the bottom of the history list."""
        scrollbar = self.scroll_area.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
    
    def _on_item_copy_requested(self, source_text: str, target_text: str) -> None:
        """Handle copy request from history item."""
        clipboard = QApplication.clipboard()
        text = f"{source_text} → {target_text}"
        clipboard.setText(text)
        self.item_copied.emit(f"Copied: {text[:50]}{'...' if len(text) > 50 else ''}")
    
    def _on_item_delete_requested(self, item_id: str) -> None:
        """Handle delete request from history item."""
        # Find and remove the item
        for i, item in enumerate(self.history_items):
            if item.item_id == item_id:
                item.setParent(None)
                item.deleteLater()
                self.history_items.pop(i)
                break
        
        # Update display
        self._filter_history(self.search_input.text())
        self._update_buttons()
    
    # Public methods
    
    def add_translation(self, translation: TranslationResult) -> None:
        """Add a new translation to the history."""
        # Create history item
        item_id = f"item_{self._item_counter}"
        self._item_counter += 1
        
        history_item = TranslationHistoryItem(translation, item_id)
        history_item.copy_requested.connect(self._on_item_copy_requested)
        history_item.delete_requested.connect(self._on_item_delete_requested)
        
        # Add to layout (insert before stretch)
        self.history_layout.insertWidget(self.history_layout.count() - 1, history_item)
        
        # Add to lists
        self.history_items.append(history_item)
        
        # Remove excess items if necessary
        if len(self.history_items) > self.max_items:
            old_item = self.history_items.pop(0)
            old_item.setParent(None)
            old_item.deleteLater()
        
        # Update current session if exists
        if self.current_session:
            self.current_session.add_translation(translation)
        
        # Update display
        self._filter_history(self.search_input.text())
        self._update_buttons()
    
    def start_new_session(self, language_pair: str) -> ProcessingSession:
        """Start a new processing session."""
        session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.current_session = ProcessingSession(
            session_id=session_id,
            start_time=datetime.now(),
            language_pair=language_pair
        )
        return self.current_session
    
    def get_current_session(self) -> Optional[ProcessingSession]:
        """Get the current processing session."""
        return self.current_session
    
    def clear_history(self) -> None:
        """Clear all history (public method)."""
        self._clear_history()
    
    def get_history_count(self) -> int:
        """Get the number of items in history."""
        return len(self.history_items)
    
    def get_filtered_count(self) -> int:
        """Get the number of filtered items."""
        return len(self.filtered_items)
    
    def set_auto_scroll(self, enabled: bool) -> None:
        """Set auto-scroll behavior."""
        self.auto_scroll_checkbox.setChecked(enabled)
    
    def search_history(self, query: str) -> None:
        """Search history programmatically."""
        self.search_input.setText(query)