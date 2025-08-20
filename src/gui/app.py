"""GUI application entry point for the real-time interpretation system."""

import sys
import signal
import asyncio
import logging
from typing import Optional
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import QTimer

from .main_window import MainWindow
from .initialization_service import GuiInitializationService
from .platform_compatibility import PlatformCompatibilityManager
from .error_recovery import GuiErrorRecovery
from .platform_diagnostics import PlatformDiagnostics
from .platform_models import GuiInitResult
from ..config.schemas import ApplicationConfig
from ..config.error_handling import (
    GuiInitializationError,
    PlatformCompatibilityError,
    DependencyValidationError
)


logger = logging.getLogger(__name__)


class InterpretationApp:
    """Main application class for the interpretation system with enhanced platform compatibility."""
    
    def __init__(self, config: Optional[ApplicationConfig] = None):
        self.config = config or ApplicationConfig()
        self.app = None
        self.main_window = None
        
        # Platform compatibility components
        self.platform_manager: Optional[PlatformCompatibilityManager] = None
        self.gui_service: Optional[GuiInitializationService] = None
        self.error_recovery: Optional[GuiErrorRecovery] = None
        self.initialization_result: Optional[GuiInitResult] = None
        
        # Logger
        self.logger = logging.getLogger(__name__)
    
    async def setup_application_async(self) -> QApplication:
        """Set up the QApplication instance with platform compatibility support."""
        try:
            self.logger.info("Starting enhanced GUI application setup")
            
            # Initialize platform compatibility manager
            self.platform_manager = PlatformCompatibilityManager(self.config)
            
            # Initialize GUI initialization service
            self.gui_service = GuiInitializationService(self.platform_manager)
            
            # Initialize error recovery
            self.error_recovery = GuiErrorRecovery(self.config.gui)
            
            # Attempt GUI initialization with platform compatibility
            self.initialization_result = await self.gui_service.initialize_gui(self.config)
            
            if self.initialization_result.success:
                self.app = self.initialization_result.application
                self.logger.info(f"GUI initialized successfully with plugin: {self.initialization_result.plugin_used}")
                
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
            else:
                # Handle initialization failure
                await self._handle_gui_initialization_failure()
                return None
                
        except Exception as e:
            self.logger.error(f"GUI application setup failed: {e}")
            await self._handle_gui_initialization_failure()
            return None
    
    def setup_application(self) -> QApplication:
        """Set up the QApplication instance (synchronous wrapper)."""
        try:
            # Try to use existing QApplication first
            existing_app = QApplication.instance()
            if existing_app is not None:
                self.logger.info("Using existing QApplication instance")
                self.app = existing_app
                return self.app
            
            # Initialize platform compatibility manager
            self.platform_manager = PlatformCompatibilityManager(self.config)
            
            # Initialize GUI initialization service
            self.gui_service = GuiInitializationService(self.platform_manager)
            
            # Use fallback creation method (synchronous)
            self.app = self.gui_service.create_application_with_fallback()
            
            if self.app is not None:
                self.logger.info("GUI application created with fallback method")
                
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
            else:
                self.logger.error("Failed to create QApplication with fallback method")
                self._show_gui_error_dialog()
                return None
                
        except Exception as e:
            self.logger.error(f"GUI application setup failed: {e}")
            self._show_gui_error_dialog()
            return None
    
    def create_main_window(self) -> Optional[MainWindow]:
        """Create and configure the main window with error handling."""
        try:
            if self.app is None:
                self.logger.error("Cannot create main window: QApplication not initialized")
                return None
            
            self.main_window = MainWindow(self.config)
            
            # Connect application-level signals
            self._connect_signals()
            
            # Add platform compatibility information to main window if available
            if self.initialization_result and hasattr(self.main_window, 'set_platform_info'):
                self.main_window.set_platform_info(self.initialization_result)
            
            self.logger.info("Main window created successfully")
            return self.main_window
            
        except Exception as e:
            self.logger.error(f"Failed to create main window: {e}")
            self._show_main_window_error(e)
            return None
    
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
        self.logger.info("Received interrupt signal, shutting down")
        
        if self.main_window:
            self.main_window.close()
        if self.app:
            self.app.quit()
        
        # Cleanup platform compatibility resources
        self._cleanup_resources()
    
    async def _handle_gui_initialization_failure(self) -> None:
        """Handle GUI initialization failure with recovery attempts."""
        try:
            self.logger.error("GUI initialization failed, attempting recovery")
            
            if self.error_recovery and self.initialization_result:
                # Try error recovery
                recovery_result = await self.error_recovery.handle_initialization_error(
                    self.initialization_result
                )
                
                if recovery_result.success:
                    self.logger.info("GUI initialization recovered successfully")
                    self.app = recovery_result.application
                    return
            
            # Generate diagnostic report
            if self.platform_manager:
                diagnostics = PlatformDiagnostics(self.platform_manager)
                diagnostic_report = diagnostics.generate_diagnostic_report()
                
                self.logger.error("GUI initialization failed with diagnostics:")
                self.logger.error(f"Platform: {diagnostic_report.platform_info}")
                self.logger.error(f"Dependencies: {diagnostic_report.dependency_status}")
                
                # Show user-friendly error message
                self._show_diagnostic_error_dialog(diagnostic_report)
            else:
                self._show_gui_error_dialog()
                
        except Exception as e:
            self.logger.error(f"Error during GUI initialization failure handling: {e}")
            self._show_gui_error_dialog()
    
    def _show_gui_error_dialog(self) -> None:
        """Show a basic GUI error dialog."""
        try:
            # Try to show a simple error dialog
            import tkinter as tk
            from tkinter import messagebox
            
            root = tk.Tk()
            root.withdraw()  # Hide the main window
            
            messagebox.showerror(
                "GUI Initialization Error",
                "Failed to initialize the graphical user interface.\n\n"
                "This may be due to missing Qt dependencies or display server issues.\n"
                "Please check the logs for more details or try running with --headless flag."
            )
            
            root.destroy()
            
        except Exception:
            # Fallback to console message
            print("\n" + "="*60)
            print("GUI INITIALIZATION ERROR")
            print("="*60)
            print("Failed to initialize the graphical user interface.")
            print("This may be due to:")
            print("- Missing Qt platform plugins")
            print("- Missing system dependencies (xcb-cursor, etc.)")
            print("- Display server issues")
            print("\nTry running with --headless flag for CLI-only mode.")
            print("Check the logs for more detailed error information.")
            print("="*60)
    
    def _show_diagnostic_error_dialog(self, diagnostic_report) -> None:
        """Show detailed diagnostic error information."""
        try:
            import tkinter as tk
            from tkinter import messagebox, scrolledtext
            
            root = tk.Tk()
            root.title("GUI Platform Diagnostics")
            root.geometry("600x400")
            
            # Create scrolled text widget for diagnostics
            text_widget = scrolledtext.ScrolledText(root, wrap=tk.WORD)
            text_widget.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
            
            # Format diagnostic information
            diagnostic_text = f"""GUI Initialization Failed - Platform Diagnostics

Platform Information:
- Display Server: {diagnostic_report.platform_info.display_server if diagnostic_report.platform_info else 'Unknown'}
- Desktop Environment: {diagnostic_report.platform_info.desktop_environment if diagnostic_report.platform_info else 'Unknown'}

Dependency Status:
- XCB Available: {diagnostic_report.dependency_status.xcb_cursor_available if diagnostic_report.dependency_status else 'Unknown'}
- Wayland Available: {diagnostic_report.dependency_status.wayland_available if diagnostic_report.dependency_status else 'Unknown'}

Missing Packages:
{chr(10).join(diagnostic_report.dependency_status.missing_packages) if diagnostic_report.dependency_status and diagnostic_report.dependency_status.missing_packages else 'None detected'}

Recommendations:
- Try running with --headless flag for CLI-only mode
- Install missing dependencies using your package manager
- Check display server configuration
- Consult the troubleshooting documentation
"""
            
            text_widget.insert(tk.END, diagnostic_text)
            text_widget.config(state=tk.DISABLED)
            
            # Add close button
            close_button = tk.Button(root, text="Close", command=root.destroy)
            close_button.pack(pady=5)
            
            root.mainloop()
            
        except Exception:
            # Fallback to basic error dialog
            self._show_gui_error_dialog()
    
    def _show_main_window_error(self, error: Exception) -> None:
        """Show error dialog for main window creation failure."""
        self.logger.error(f"Main window creation failed: {error}")
        
        try:
            if self.app:
                # Use Qt message box if QApplication is available
                msg_box = QMessageBox()
                msg_box.setIcon(QMessageBox.Icon.Critical)
                msg_box.setWindowTitle("Main Window Error")
                msg_box.setText("Failed to create the main application window.")
                msg_box.setDetailedText(str(error))
                msg_box.setStandardButtons(QMessageBox.StandardButton.Ok)
                msg_box.exec()
            else:
                # Fallback to console message
                print(f"\nMain Window Error: {error}")
                
        except Exception:
            print(f"\nMain Window Error: {error}")
    
    def _cleanup_resources(self) -> None:
        """Clean up platform compatibility resources."""
        try:
            self.logger.debug("Cleaning up InterpretationApp resources")
            
            # Cleanup GUI initialization service
            if self.gui_service:
                self.gui_service.cleanup()
                self.gui_service = None
            
            # Cleanup platform manager
            if self.platform_manager:
                self.platform_manager.cleanup_configuration()
                self.platform_manager = None
            
            # Cleanup error recovery
            self.error_recovery = None
            
            # Clear initialization result
            self.initialization_result = None
            
            self.logger.debug("InterpretationApp resource cleanup completed")
            
        except Exception as e:
            self.logger.warning(f"Error during resource cleanup: {e}")
    
    def get_platform_info(self) -> Optional[dict]:
        """Get platform compatibility information for debugging."""
        if self.gui_service:
            return self.gui_service.get_initialization_summary()
        return None
    
    def run(self) -> int:
        """Run the application with enhanced error handling."""
        try:
            # Set up application
            app = self.setup_application()
            
            if app is None:
                self.logger.error("Failed to set up application")
                return 1
            
            # Create and show main window
            main_window = self.create_main_window()
            
            if main_window is None:
                self.logger.error("Failed to create main window")
                return 1
            
            main_window.show()
            
            # Log successful startup
            self.logger.info("Application started successfully")
            
            # Start event loop
            return app.exec()
            
        except Exception as e:
            self.logger.error(f"Application run failed: {e}")
            return 1
        finally:
            # Cleanup resources
            self._cleanup_resources()
    
    async def run_async(self) -> int:
        """Run the application asynchronously with full platform compatibility."""
        try:
            # Set up application with async initialization
            app = await self.setup_application_async()
            
            if app is None:
                self.logger.error("Failed to set up application asynchronously")
                return 1
            
            # Create and show main window
            main_window = self.create_main_window()
            
            if main_window is None:
                self.logger.error("Failed to create main window")
                return 1
            
            main_window.show()
            
            # Log successful startup with platform info
            if self.initialization_result:
                self.logger.info(
                    f"Application started successfully with platform plugin: "
                    f"{self.initialization_result.plugin_used}"
                )
            
            # Start event loop
            return app.exec()
            
        except Exception as e:
            self.logger.error(f"Async application run failed: {e}")
            return 1
        finally:
            # Cleanup resources
            self._cleanup_resources()


def main():
    """Main entry point for the GUI application."""
    # Create application configuration
    config = ApplicationConfig()
    
    # Create and run application
    app = InterpretationApp(config)
    return app.run()


async def main_async():
    """Async main entry point for the GUI application with full platform compatibility."""
    # Create application configuration
    config = ApplicationConfig()
    
    # Create and run application asynchronously
    app = InterpretationApp(config)
    return await app.run_async()


if __name__ == "__main__":
    # Check if we should run in async mode (for full platform compatibility)
    if "--async" in sys.argv:
        sys.argv.remove("--async")
        sys.exit(asyncio.run(main_async()))
    else:
        sys.exit(main())