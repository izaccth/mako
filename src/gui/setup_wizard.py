"""Setup wizard GUI for initial system configuration and model download."""

import sys
import asyncio
import threading
from typing import Dict, List, Optional, Callable
from pathlib import Path
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QProgressBar, QTextEdit, QCheckBox, QGroupBox, QScrollArea,
    QWidget, QSizePolicy, QMessageBox, QFrame, QGridLayout,
    QSpacerItem, QApplication
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QThread, QObject
from PyQt6.QtGui import QFont, QPixmap, QPainter, QColor

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

try:
    from scripts.setup_models_automated import ModelSetupWizard
    from src.config.schemas import ApplicationConfig
except ImportError as e:
    print(f"Import error: {e}")


class SetupWorker(QObject):
    """Worker thread for model setup operations."""
    
    progress_updated = pyqtSignal(dict)
    setup_completed = pyqtSignal(bool)
    error_occurred = pyqtSignal(str)
    
    def __init__(self, wizard: ModelSetupWizard, model_selection: Dict[str, List[str]]):
        super().__init__()
        self.wizard = wizard
        self.model_selection = model_selection
    
    def run_setup(self):
        """Run the model setup in worker thread."""
        try:
            def progress_callback(progress):
                self.progress_updated.emit(progress)
            
            # Create new event loop for this thread
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            try:
                success = loop.run_until_complete(
                    self.wizard.setup_models(self.model_selection, progress_callback)
                )
                self.setup_completed.emit(success)
            finally:
                loop.close()
                
        except Exception as e:
            self.error_occurred.emit(str(e))


class ModelSelectionWidget(QWidget):
    """Widget for selecting models to download."""
    
    def __init__(self, model_type: str, models: List[Dict], parent=None):
        super().__init__(parent)
        self.model_type = model_type
        self.models = models
        self.checkboxes = {}
        self._setup_ui()
    
    def _setup_ui(self):
        """Set up the model selection UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)
        
        # Title
        title = QLabel(f"{self.model_type.upper()} Models")
        title.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        title.setStyleSheet("color: #2c3e50; margin-bottom: 5px;")
        layout.addWidget(title)
        
        # Model checkboxes
        for model in self.models:
            checkbox_widget = self._create_model_checkbox(model)
            layout.addWidget(checkbox_widget)
            
        layout.addStretch()
    
    def _create_model_checkbox(self, model: Dict) -> QWidget:
        """Create a checkbox widget for a model."""
        widget = QFrame()
        widget.setFrameStyle(QFrame.Shape.Box)
        widget.setStyleSheet("""
            QFrame {
                border: 1px solid #bdc3c7;
                border-radius: 6px;
                background-color: #ffffff;
                margin: 2px;
            }
            QFrame:hover {
                border-color: #3498db;
                background-color: #f8f9fa;
            }
        """)
        
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(4)
        
        # Checkbox with model name
        checkbox = QCheckBox(model["name"])
        checkbox.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        checkbox.setStyleSheet("color: #2c3e50;")
        
        # Set default selection based on priority
        if model.get("priority", 3) <= 2:  # Select high priority models by default
            checkbox.setChecked(True)
        
        self.checkboxes[model["name"]] = checkbox
        layout.addWidget(checkbox)
        
        # Model details
        details_layout = QGridLayout()
        details_layout.setSpacing(4)
        
        # Size
        size_label = QLabel(f"Size: {model['size_mb']} MB")
        size_label.setStyleSheet("color: #7f8c8d; font-size: 9px;")
        details_layout.addWidget(size_label, 0, 0)
        
        # Languages
        languages = ", ".join(model["supported_languages"])
        lang_label = QLabel(f"Languages: {languages}")
        lang_label.setStyleSheet("color: #7f8c8d; font-size: 9px;")
        details_layout.addWidget(lang_label, 0, 1)
        
        # Priority indicator
        priority_colors = {1: "#27ae60", 2: "#f39c12", 3: "#95a5a6"}
        priority_text = {1: "Essential", 2: "Recommended", 3: "Optional"}
        
        priority = model.get("priority", 3)
        priority_label = QLabel(priority_text.get(priority, "Optional"))
        priority_label.setStyleSheet(f"""
            color: {priority_colors.get(priority, '#95a5a6')};
            font-size: 9px;
            font-weight: bold;
        """)
        details_layout.addWidget(priority_label, 1, 0)
        
        layout.addLayout(details_layout)
        
        # Description
        desc_label = QLabel(model["description"])
        desc_label.setWordWrap(True)
        desc_label.setStyleSheet("color: #34495e; font-size: 9px; margin-top: 4px;")
        layout.addWidget(desc_label)
        
        return widget
    
    def get_selected_models(self) -> List[str]:
        """Get list of selected model names."""
        selected = []
        for model_name, checkbox in self.checkboxes.items():
            if checkbox.isChecked():
                selected.append(model_name)
        return selected
    
    def select_all(self):
        """Select all models."""
        for checkbox in self.checkboxes.values():
            checkbox.setChecked(True)
    
    def select_none(self):
        """Deselect all models."""
        for checkbox in self.checkboxes.values():
            checkbox.setChecked(False)
    
    def select_recommended(self):
        """Select only recommended models (priority 1-2)."""
        for model in self.models:
            checkbox = self.checkboxes[model["name"]]
            checkbox.setChecked(model.get("priority", 3) <= 2)


class SystemRequirementsWidget(QWidget):
    """Widget showing system requirements check."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.requirements = {}
        self._setup_ui()
    
    def _setup_ui(self):
        """Set up the requirements UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)
        
        # Title
        title = QLabel("System Requirements")
        title.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        title.setStyleSheet("color: #2c3e50; margin-bottom: 10px;")
        layout.addWidget(title)
        
        # Requirements list
        self.requirements_layout = QVBoxLayout()
        layout.addLayout(self.requirements_layout)
        
        # Check button
        self.check_button = QPushButton("🔍 Check Requirements")
        self.check_button.setFixedHeight(35)
        self.check_button.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                border-radius: 6px;
                font-weight: bold;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
            QPushButton:pressed {
                background-color: #21618c;
            }
        """)
        self.check_button.clicked.connect(self.check_requirements)
        layout.addWidget(self.check_button)
        
        layout.addStretch()
    
    def check_requirements(self):
        """Check system requirements."""
        try:
            # This would normally use the ModelSetupWizard
            # For now, we'll simulate the check
            self.requirements = {
                "python_version": True,
                "disk_space": True,
                "internet_connection": True,
                "dependencies": False  # Simulate missing dependencies
            }
            
            self._update_requirements_display()
            
        except Exception as e:
            QMessageBox.warning(self, "Requirements Check", f"Error checking requirements: {e}")
    
    def _update_requirements_display(self):
        """Update the requirements display."""
        # Clear existing widgets
        for i in reversed(range(self.requirements_layout.count())):
            self.requirements_layout.itemAt(i).widget().setParent(None)
        
        # Add requirement items
        requirement_names = {
            "python_version": "Python 3.8+",
            "disk_space": "Disk Space (10GB+)",
            "internet_connection": "Internet Connection",
            "dependencies": "Required Dependencies"
        }
        
        for req_key, status in self.requirements.items():
            req_widget = self._create_requirement_item(
                requirement_names.get(req_key, req_key),
                status
            )
            self.requirements_layout.addWidget(req_widget)
    
    def _create_requirement_item(self, name: str, status: bool) -> QWidget:
        """Create a requirement status item."""
        widget = QFrame()
        widget.setFrameStyle(QFrame.Shape.Box)
        widget.setStyleSheet("""
            QFrame {
                border: 1px solid #bdc3c7;
                border-radius: 4px;
                background-color: #ffffff;
                margin: 1px;
            }
        """)
        
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(10, 6, 10, 6)
        
        # Status icon
        status_icon = QLabel("✅" if status else "❌")
        status_icon.setFixedSize(20, 20)
        layout.addWidget(status_icon)
        
        # Requirement name
        name_label = QLabel(name)
        name_label.setStyleSheet("color: #2c3e50; font-size: 10px;")
        layout.addWidget(name_label)
        
        layout.addStretch()
        
        return widget
    
    def all_requirements_met(self) -> bool:
        """Check if all requirements are met."""
        return all(self.requirements.values()) if self.requirements else False


class SetupWizardDialog(QDialog):
    """Main setup wizard dialog."""
    
    def __init__(self, config: Optional[ApplicationConfig] = None, parent=None):
        super().__init__(parent)
        self.config = config or ApplicationConfig()
        self.wizard = None
        self.setup_worker = None
        self.setup_thread = None
        
        self._setup_ui()
        self._initialize_wizard()
    
    def _setup_ui(self):
        """Set up the wizard UI."""
        self.setWindowTitle("System Setup Wizard")
        self.setFixedSize(800, 600)
        self.setModal(True)
        
        # Main layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        # Header
        header = self._create_header()
        layout.addWidget(header)
        
        # Content area
        content_splitter = self._create_content_area()
        layout.addWidget(content_splitter, 1)
        
        # Progress area
        progress_area = self._create_progress_area()
        layout.addWidget(progress_area)
        
        # Button area
        button_area = self._create_button_area()
        layout.addWidget(button_area)
    
    def _create_header(self) -> QWidget:
        """Create the header section."""
        header = QFrame()
        header.setFrameStyle(QFrame.Shape.Box)
        header.setStyleSheet("""
            QFrame {
                background-color: #3498db;
                border-radius: 8px;
                color: white;
            }
        """)
        
        layout = QVBoxLayout(header)
        layout.setContentsMargins(20, 15, 20, 15)
        
        title = QLabel("🚀 Real-time Interpretation System")
        title.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        title.setStyleSheet("color: white;")
        layout.addWidget(title)
        
        subtitle = QLabel("Initial Setup and Model Download")
        subtitle.setFont(QFont("Arial", 12))
        subtitle.setStyleSheet("color: #ecf0f1;")
        layout.addWidget(subtitle)
        
        return header
    
    def _create_content_area(self) -> QWidget:
        """Create the main content area."""
        splitter = QWidget()
        layout = QHBoxLayout(splitter)
        layout.setSpacing(15)
        
        # Left panel: Requirements
        left_panel = QFrame()
        left_panel.setFrameStyle(QFrame.Shape.Box)
        left_panel.setStyleSheet("""
            QFrame {
                border: 1px solid #bdc3c7;
                border-radius: 8px;
                background-color: #ffffff;
            }
        """)
        left_panel.setFixedWidth(250)
        
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        
        self.requirements_widget = SystemRequirementsWidget()
        left_layout.addWidget(self.requirements_widget)
        
        # Right panel: Model selection
        right_panel = QFrame()
        right_panel.setFrameStyle(QFrame.Shape.Box)
        right_panel.setStyleSheet("""
            QFrame {
                border: 1px solid #bdc3c7;
                border-radius: 8px;
                background-color: #ffffff;
            }
        """)
        
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        
        # Model selection scroll area
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        self.model_selection_widget = QWidget()
        self.model_selection_layout = QVBoxLayout(self.model_selection_widget)
        self.model_selection_layout.setSpacing(10)
        
        scroll_area.setWidget(self.model_selection_widget)
        right_layout.addWidget(scroll_area)
        
        # Selection buttons
        button_layout = QHBoxLayout()
        
        self.select_all_btn = QPushButton("Select All")
        self.select_all_btn.clicked.connect(self._select_all_models)
        
        self.select_recommended_btn = QPushButton("Recommended")
        self.select_recommended_btn.clicked.connect(self._select_recommended_models)
        
        self.select_none_btn = QPushButton("Select None")
        self.select_none_btn.clicked.connect(self._select_no_models)
        
        for btn in [self.select_all_btn, self.select_recommended_btn, self.select_none_btn]:
            btn.setStyleSheet("""
                QPushButton {
                    background-color: #95a5a6;
                    color: white;
                    border: none;
                    border-radius: 4px;
                    padding: 6px 12px;
                    font-size: 10px;
                }
                QPushButton:hover {
                    background-color: #7f8c8d;
                }
            """)
        
        button_layout.addWidget(self.select_all_btn)
        button_layout.addWidget(self.select_recommended_btn)
        button_layout.addWidget(self.select_none_btn)
        button_layout.addStretch()
        
        right_layout.addLayout(button_layout)
        
        layout.addWidget(left_panel)
        layout.addWidget(right_panel)
        
        return splitter
    
    def _create_progress_area(self) -> QWidget:
        """Create the progress area."""
        progress_frame = QFrame()
        progress_frame.setFrameStyle(QFrame.Shape.Box)
        progress_frame.setStyleSheet("""
            QFrame {
                border: 1px solid #bdc3c7;
                border-radius: 8px;
                background-color: #f8f9fa;
            }
        """)
        progress_frame.setFixedHeight(100)
        
        layout = QVBoxLayout(progress_frame)
        layout.setContentsMargins(15, 10, 15, 10)
        layout.setSpacing(8)
        
        # Progress label
        self.progress_label = QLabel("Ready to start setup")
        self.progress_label.setStyleSheet("color: #2c3e50; font-weight: bold;")
        layout.addWidget(self.progress_label)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 1px solid #bdc3c7;
                border-radius: 4px;
                text-align: center;
                background-color: #ecf0f1;
            }
            QProgressBar::chunk {
                background-color: #3498db;
                border-radius: 3px;
            }
        """)
        layout.addWidget(self.progress_bar)
        
        # Status text
        self.status_text = QLabel("")
        self.status_text.setStyleSheet("color: #7f8c8d; font-size: 10px;")
        layout.addWidget(self.status_text)
        
        return progress_frame
    
    def _create_button_area(self) -> QWidget:
        """Create the button area."""
        button_frame = QWidget()
        layout = QHBoxLayout(button_frame)
        layout.setContentsMargins(0, 10, 0, 0)
        
        # Cancel button
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.setFixedSize(100, 35)
        self.cancel_button.setStyleSheet("""
            QPushButton {
                background-color: #95a5a6;
                color: white;
                border: none;
                border-radius: 6px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #7f8c8d;
            }
        """)
        self.cancel_button.clicked.connect(self.reject)
        
        # Start setup button
        self.start_button = QPushButton("🚀 Start Setup")
        self.start_button.setFixedSize(150, 35)
        self.start_button.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                border: none;
                border-radius: 6px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #229954;
            }
            QPushButton:disabled {
                background-color: #bdc3c7;
            }
        """)
        self.start_button.clicked.connect(self._start_setup)
        
        layout.addStretch()
        layout.addWidget(self.cancel_button)
        layout.addWidget(self.start_button)
        
        return button_frame
    
    def _initialize_wizard(self):
        """Initialize the setup wizard."""
        try:
            self.wizard = ModelSetupWizard()
            
            # Load available models
            available_models = self.wizard.list_available_models()
            
            # Create model selection widgets
            self.model_widgets = {}
            
            for model_type, models in available_models.items():
                widget = ModelSelectionWidget(model_type, models)
                self.model_widgets[model_type] = widget
                self.model_selection_layout.addWidget(widget)
            
            # Check requirements automatically
            QTimer.singleShot(500, self.requirements_widget.check_requirements)
            
        except Exception as e:
            QMessageBox.critical(self, "Initialization Error", 
                               f"Failed to initialize setup wizard: {e}")
            self.reject()
    
    def _select_all_models(self):
        """Select all models."""
        for widget in self.model_widgets.values():
            widget.select_all()
    
    def _select_recommended_models(self):
        """Select recommended models."""
        for widget in self.model_widgets.values():
            widget.select_recommended()
    
    def _select_no_models(self):
        """Deselect all models."""
        for widget in self.model_widgets.values():
            widget.select_none()
    
    def _start_setup(self):
        """Start the model setup process."""
        # Check requirements
        if not self.requirements_widget.all_requirements_met():
            QMessageBox.warning(self, "Requirements Not Met",
                              "Please ensure all system requirements are met before starting setup.")
            return
        
        # Get selected models
        model_selection = {}
        total_selected = 0
        
        for model_type, widget in self.model_widgets.items():
            selected = widget.get_selected_models()
            model_selection[model_type] = selected
            total_selected += len(selected)
        
        if total_selected == 0:
            QMessageBox.warning(self, "No Models Selected",
                              "Please select at least one model to download.")
            return
        
        # Confirm setup
        plan = self.wizard.create_setup_plan(model_selection)
        message = (f"This will download {len(plan['models_to_download'])} models "
                  f"({plan['total_size_mb']:.1f} MB total).\n\n"
                  f"Estimated time: {plan['estimated_time_minutes']:.1f} minutes\n\n"
                  f"Continue with setup?")
        
        reply = QMessageBox.question(self, "Confirm Setup", message,
                                   QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        
        if reply != QMessageBox.StandardButton.Yes:
            return
        
        # Disable UI during setup
        self.start_button.setEnabled(False)
        self.cancel_button.setText("Cancel Setup")
        
        # Start setup in worker thread
        self._start_setup_worker(model_selection)
    
    def _start_setup_worker(self, model_selection: Dict[str, List[str]]):
        """Start the setup worker thread."""
        self.setup_thread = QThread()
        self.setup_worker = SetupWorker(self.wizard, model_selection)
        self.setup_worker.moveToThread(self.setup_thread)
        
        # Connect signals
        self.setup_thread.started.connect(self.setup_worker.run_setup)
        self.setup_worker.progress_updated.connect(self._update_progress)
        self.setup_worker.setup_completed.connect(self._setup_completed)
        self.setup_worker.error_occurred.connect(self._setup_error)
        
        # Start thread
        self.setup_thread.start()
    
    def _update_progress(self, progress: Dict):
        """Update progress display."""
        current = progress.get("downloaded_models", 0)
        total = progress.get("total_models", 1)
        current_model = progress.get("current_model", "")
        
        # Update progress bar
        progress_percent = int((current / total) * 100) if total > 0 else 0
        self.progress_bar.setValue(progress_percent)
        
        # Update labels
        if current_model:
            self.progress_label.setText(f"Downloading: {current_model}")
            self.status_text.setText(f"Progress: {current}/{total} models")
        else:
            self.progress_label.setText("Setup completed")
            self.status_text.setText(f"Downloaded {current} models successfully")
    
    def _setup_completed(self, success: bool):
        """Handle setup completion."""
        self.setup_thread.quit()
        self.setup_thread.wait()
        
        if success:
            self.progress_label.setText("✅ Setup completed successfully!")
            self.progress_bar.setValue(100)
            
            QMessageBox.information(self, "Setup Complete",
                                  "Model setup completed successfully!\n\n"
                                  "The system is now ready to use.")
            self.accept()
        else:
            self.progress_label.setText("❌ Setup completed with errors")
            
            QMessageBox.warning(self, "Setup Incomplete",
                              "Model setup completed with some errors.\n\n"
                              "Some models may not be available.")
            
            # Re-enable start button
            self.start_button.setEnabled(True)
            self.cancel_button.setText("Cancel")
    
    def _setup_error(self, error_message: str):
        """Handle setup error."""
        self.setup_thread.quit()
        self.setup_thread.wait()
        
        self.progress_label.setText("❌ Setup failed")
        
        QMessageBox.critical(self, "Setup Error",
                           f"Setup failed with error:\n\n{error_message}")
        
        # Re-enable start button
        self.start_button.setEnabled(True)
        self.cancel_button.setText("Cancel")
    
    def closeEvent(self, event):
        """Handle dialog close event."""
        if self.setup_thread and self.setup_thread.isRunning():
            reply = QMessageBox.question(self, "Cancel Setup",
                                       "Setup is in progress. Cancel setup?",
                                       QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            
            if reply == QMessageBox.StandardButton.Yes:
                self.setup_thread.quit()
                self.setup_thread.wait()
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()


def main():
    """Test the setup wizard."""
    app = QApplication(sys.argv)
    
    wizard = SetupWizardDialog()
    result = wizard.exec()
    
    sys.exit(result)


if __name__ == "__main__":
    main()