"""GUI application entry point for the real-time interpretation system."""

import sys
import signal
from typing import Optional
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer

from .main_window import MainWindow
from ..config.schemas import ApplicationConfig


class InterpretationApp:
    """Main application class for the interpretation system."""
    
    def __init__(self, config: Optional[ApplicationConfig] = None):
        self.config = config or ApplicationConfig()
        self.app = None
        self.main_window = None
    
    def setup_application(self) -> QApplication:
        """Set up the QApplication instance."""
        # Create QApplication if it doesn't exist
        if not QApplication.instance():
            self.app = QApplication(sys.argv)
        else:
            self.app = QApplication.instance()
        
        # Set application properties
        self.app.setApplicationName("Real-time Interpretation")
        self.app.setApplicationVersion("0.1.0")
        self.app.setOrganizationName("Interpretation Team")
        
        # Handle Ctrl+C gracefully
        signal.signal(signal.SIGINT, self._signal_handler)
        
        # Set up timer to handle signals
        self.timer = QTimer()
        self.timer.start(500)  # Check for signals every 500ms
        self.timer.timeout.connect(lambda: None)  # Allow Python signal handlers to run
        
        return self.app
    
    def create_main_window(self) -> MainWindow:
        """Create and configure the main window."""
        self.main_window = MainWindow(self.config)
        
        # Connect application-level signals
        self._connect_signals()
        
        return self.main_window
    
    def _connect_signals(self) -> None:
        """Connect application-level signals."""
        if self.main_window:
            # Connect window signals to application handlers
            self.main_window.start_listening.connect(self._on_start_listening)
            self.main_window.stop_listening.connect(self._on_stop_listening)
            self.main_window.language_changed.connect(self._on_language_changed)
            self.main_window.settings_requested.connect(self._on_settings_requested)
    
    def _on_start_listening(self) -> None:
        """Handle start listening signal."""
        print("Application: Starting audio capture...")
        # TODO: Connect to actual audio processing pipeline
    
    def _on_stop_listening(self) -> None:
        """Handle stop listening signal."""
        print("Application: Stopping audio capture...")
        # TODO: Connect to actual audio processing pipeline
    
    def _on_language_changed(self, source_lang: str, target_lang: str) -> None:
        """Handle language change signal."""
        print(f"Application: Language changed to {source_lang} -> {target_lang}")
        # TODO: Update processing pipeline configuration
    
    def _on_settings_requested(self) -> None:
        """Handle settings request signal."""
        print("Application: Settings requested")
        # TODO: Show settings dialog
    
    def _signal_handler(self, signum, frame) -> None:
        """Handle system signals (Ctrl+C)."""
        print("\nReceived interrupt signal. Shutting down gracefully...")
        if self.main_window:
            self.main_window.close()
        if self.app:
            self.app.quit()
    
    def run(self) -> int:
        """Run the application."""
        # Set up application
        app = self.setup_application()
        
        # Create and show main window
        main_window = self.create_main_window()
        main_window.show()
        
        # Start event loop
        return app.exec()


def main():
    """Main entry point for the GUI application."""
    # Create application configuration
    config = ApplicationConfig()
    
    # Create and run application
    app = InterpretationApp(config)
    return app.run()


if __name__ == "__main__":
    sys.exit(main())