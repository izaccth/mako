"""Tests for GUI user interaction features and keyboard shortcuts."""

import pytest
from unittest.mock import Mock, patch, MagicMock
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtGui import QKeySequence

from src.gui.main_window import MainWindow
from src.audio.data_models import ASRResult, TranslationResult
from src.config.schemas import ApplicationConfig


@pytest.fixture
def app():
    """Create QApplication instance for testing."""
    if not QApplication.instance():
        return QApplication([])
    return QApplication.instance()


@pytest.fixture
def main_window(app):
    """Create main window instance for testing."""
    config = ApplicationConfig()
    return MainWindow(config)


@pytest.fixture
def sample_asr_result():
    """Create sample ASR result."""
    return ASRResult(
        text="สวัสดีครับ",
        confidence=0.95,
        language="th",
        processing_time_ms=800,
        model_used="pythaiASR",
        alternatives=["สวัสดีค่ะ"]
    )


@pytest.fixture
def sample_translation_result():
    """Create sample translation result."""
    return TranslationResult(
        source_text="สวัสดีครับ",
        target_text="Hello",
        source_lang="th",
        target_lang="en",
        confidence=0.92,
        processing_time_ms=300,
        model_used="marianmt_opus",
        alternatives=["Hi", "Greetings"]
    )


class TestKeyboardShortcuts:
    """Test keyboard shortcuts functionality."""
    
    def test_push_to_talk_space_key(self, main_window):
        """Test push-to-talk with space key."""
        # Initially not listening
        assert not main_window.is_listening
        assert not main_window.space_pressed
        
        # Press space key
        QTest.keyPress(main_window, Qt.Key.Key_Space)
        
        # Should start listening and set space_pressed
        assert main_window.space_pressed
        assert main_window.is_listening
        
        # Release space key
        QTest.keyRelease(main_window, Qt.Key.Key_Space)
        
        # Should stop listening and clear space_pressed
        assert not main_window.space_pressed
        assert not main_window.is_listening
    
    def test_toggle_listening_shortcut(self, main_window):
        """Test Ctrl+Space toggle listening shortcut."""
        # Initially not listening
        assert not main_window.is_listening
        
        # Press Ctrl+Space
        QTest.keySequence(main_window, QKeySequence("Ctrl+Space"))
        
        # Should start listening
        assert main_window.is_listening
        
        # Press Ctrl+Space again
        QTest.keySequence(main_window, QKeySequence("Ctrl+Space"))
        
        # Should stop listening
        assert not main_window.is_listening
    
    def test_language_toggle_shortcut(self, main_window):
        """Test Ctrl+L language toggle shortcut."""
        # Initially Thai -> English
        source, target = main_window.get_language_pair()
        assert source == "th"
        assert target == "en"
        
        # Press Ctrl+L
        QTest.keySequence(main_window, QKeySequence("Ctrl+L"))
        
        # Should toggle to English -> Thai
        source, target = main_window.get_language_pair()
        assert source == "en"
        assert target == "th"
    
    def test_settings_shortcut(self, main_window):
        """Test Ctrl+, settings shortcut."""
        # Mock settings signal
        settings_requested = []
        main_window.settings_requested.connect(lambda: settings_requested.append(True))
        
        # Press Ctrl+,
        QTest.keySequence(main_window, QKeySequence("Ctrl+,"))
        
        # Should emit settings signal
        assert len(settings_requested) == 1
    
    def test_copy_shortcuts(self, main_window, sample_translation_result):
        """Test copy text shortcuts."""
        # Display some text first
        main_window.source_panel.set_text("Test source text")
        main_window.target_panel.set_text("Test target text")
        
        # Mock clipboard
        with patch('src.gui.main_window.QApplication.clipboard') as mock_clipboard:
            mock_clipboard_instance = Mock()
            mock_clipboard.return_value = mock_clipboard_instance
            
            # Test Ctrl+1 (copy source)
            QTest.keySequence(main_window, QKeySequence("Ctrl+1"))
            mock_clipboard_instance.setText.assert_called_with("Test source text")
            
            # Test Ctrl+2 (copy target)
            QTest.keySequence(main_window, QKeySequence("Ctrl+2"))
            mock_clipboard_instance.setText.assert_called_with("Test target text")
            
            # Test Ctrl+3 (copy both)
            QTest.keySequence(main_window, QKeySequence("Ctrl+3"))
            mock_clipboard_instance.setText.assert_called_with("Test source text → Test target text")
    
    def test_clear_text_shortcut(self, main_window):
        """Test Ctrl+Delete clear text shortcut."""
        # Set some text
        main_window.source_panel.set_text("Test source")
        main_window.target_panel.set_text("Test target")
        
        # Press Ctrl+Delete
        QTest.keySequence(main_window, QKeySequence("Ctrl+Delete"))
        
        # Text should be cleared
        assert main_window.source_panel.get_text() == ""
        assert main_window.target_panel.get_text() == ""
    
    def test_focus_shortcuts(self, main_window):
        """Test Alt+1, Alt+2, Alt+3 focus shortcuts."""
        # Test Alt+1 (focus source panel)
        QTest.keySequence(main_window, QKeySequence("Alt+1"))
        assert main_window.source_panel.text_display.hasFocus()
        
        # Test Alt+2 (focus target panel)
        QTest.keySequence(main_window, QKeySequence("Alt+2"))
        assert main_window.target_panel.text_display.hasFocus()
        
        # Test Alt+3 (focus history search)
        QTest.keySequence(main_window, QKeySequence("Alt+3"))
        assert main_window.history_panel.search_input.hasFocus()
    
    def test_help_shortcut(self, main_window):
        """Test F1 help shortcut."""
        # Mock message box
        with patch('src.gui.main_window.QMessageBox.information') as mock_info:
            # Press F1
            QTest.keySequence(main_window, QKeySequence("F1"))
            
            # Should show help dialog
            mock_info.assert_called_once()
            args = mock_info.call_args[0]
            assert "Keyboard Shortcuts" in args[1]
    
    def test_space_key_auto_repeat_handling(self, main_window):
        """Test that space key auto-repeat is handled correctly."""
        # Simulate key press with auto-repeat
        event = Mock()
        event.key.return_value = Qt.Key.Key_Space
        event.isAutoRepeat.return_value = True
        
        # Should not trigger push-to-talk on auto-repeat
        initial_listening = main_window.is_listening
        main_window.keyPressEvent(event)
        
        assert main_window.is_listening == initial_listening


class TestUserInteractionFeatures:
    """Test user interaction features."""
    
    def test_language_toggle_interaction(self, main_window):
        """Test language toggle button interaction."""
        # Initially Thai -> English
        source, target = main_window.get_language_pair()
        assert source == "th"
        assert target == "en"
        
        # Click toggle button
        QTest.mouseClick(main_window.language_toggle.toggle_button, Qt.MouseButton.LeftButton)
        
        # Should toggle to English -> Thai
        source, target = main_window.get_language_pair()
        assert source == "en"
        assert target == "th"
        
        # Panel titles should update
        assert "English" in main_window.source_panel.title
        assert "ไทย" in main_window.target_panel.title
    
    def test_start_stop_button_interaction(self, main_window):
        """Test start/stop button interaction."""
        # Initially not listening
        assert not main_window.is_listening
        assert "Start Listening" in main_window.start_stop_button.text()
        
        # Click start button
        QTest.mouseClick(main_window.start_stop_button, Qt.MouseButton.LeftButton)
        
        # Should start listening
        assert main_window.is_listening
        assert "Stop Listening" in main_window.start_stop_button.text()
        
        # Click stop button
        QTest.mouseClick(main_window.start_stop_button, Qt.MouseButton.LeftButton)
        
        # Should stop listening
        assert not main_window.is_listening
        assert "Start Listening" in main_window.start_stop_button.text()
    
    def test_settings_button_interaction(self, main_window):
        """Test settings button interaction."""
        # Mock settings signal
        settings_requested = []
        main_window.settings_requested.connect(lambda: settings_requested.append(True))
        
        # Click settings button
        QTest.mouseClick(main_window.settings_button, Qt.MouseButton.LeftButton)
        
        # Should emit settings signal
        assert len(settings_requested) == 1
    
    def test_translation_display_and_history(self, main_window, sample_translation_result):
        """Test translation display and history integration."""
        # Initially no history
        assert main_window.history_panel.get_history_count() == 0
        
        # Display translation result
        main_window.display_translation_result(sample_translation_result)
        
        # Should display in target panel
        assert sample_translation_result.target_text in main_window.target_panel.get_text()
        
        # Should add to history
        assert main_window.history_panel.get_history_count() == 1
    
    def test_asr_result_display(self, main_window, sample_asr_result):
        """Test ASR result display."""
        # Display ASR result
        main_window.display_asr_result(sample_asr_result)
        
        # Should display in source panel
        assert sample_asr_result.text in main_window.source_panel.get_text()
        
        # Should update metrics
        # Note: This would require mocking the metrics widget
    
    def test_error_display(self, main_window):
        """Test error display functionality."""
        # Mock message box
        with patch('src.gui.main_window.QMessageBox.critical') as mock_critical:
            # Show error
            main_window.show_error("Test Error", "This is a test error message")
            
            # Should show error dialog
            mock_critical.assert_called_once_with(
                main_window, "Test Error", "This is a test error message"
            )
    
    def test_info_display(self, main_window):
        """Test info display functionality."""
        # Mock message box
        with patch('src.gui.main_window.QMessageBox.information') as mock_info:
            # Show info
            main_window.show_info("Test Info", "This is a test info message")
            
            # Should show info dialog
            mock_info.assert_called_once_with(
                main_window, "Test Info", "This is a test info message"
            )
    
    def test_resource_usage_display(self, main_window):
        """Test resource usage display."""
        # Update resource usage
        main_window.update_resource_usage(50.5, 75.2, 30.8)
        
        # Should update resource label
        expected_text = "CPU: 50.5% | RAM: 75.2% | GPU: 30.8%"
        assert main_window.resource_label.text() == expected_text
    
    def test_audio_visualization_update(self, main_window):
        """Test audio visualization update."""
        # Mock audio data
        audio_data = Mock()
        
        # Update audio visualization
        main_window.update_audio_visualization(audio_data)
        
        # Should call update method on visualization widget
        # Note: This would require mocking the audio visualization widget
    
    def test_processing_state_updates(self, main_window):
        """Test processing state updates."""
        # Set ASR processing
        main_window.set_asr_processing("Processing Thai speech...")
        
        # Set MT processing
        main_window.set_mt_processing("Translating to English...")
        
        # Set error state
        main_window.set_error_state("asr", "ASR model failed")
        main_window.set_error_state("mt", "Translation failed")
        main_window.set_error_state("audio", "Microphone error")
    
    def test_window_close_handling(self, main_window):
        """Test window close event handling."""
        # Start listening
        main_window._start_listening()
        assert main_window.is_listening
        
        # Mock close event
        close_event = Mock()
        close_event.accept = Mock()
        
        # Close window
        main_window.closeEvent(close_event)
        
        # Should stop listening and accept close
        assert not main_window.is_listening
        close_event.accept.assert_called_once()


class TestHistoryIntegration:
    """Test history panel integration with main window."""
    
    def test_history_panel_access(self, main_window):
        """Test history panel access methods."""
        # Get history panel
        history_panel = main_window.get_history_panel()
        assert history_panel is main_window.history_panel
    
    def test_clear_history_method(self, main_window, sample_translation_result):
        """Test clear history method."""
        # Add translation to history
        main_window.display_translation_result(sample_translation_result)
        assert main_window.history_panel.get_history_count() == 1
        
        # Mock confirmation dialog
        with patch('src.gui.history_panel.QMessageBox.question', 
                   return_value=16384):  # QMessageBox.StandardButton.Yes value
            # Clear history
            main_window.clear_history()
        
        # Should be cleared
        assert main_window.history_panel.get_history_count() == 0
    
    def test_search_history_method(self, main_window, sample_translation_result):
        """Test search history method."""
        # Add translation to history
        main_window.display_translation_result(sample_translation_result)
        
        # Search history
        main_window.search_history("Hello")
        
        # Should set search text
        assert main_window.history_panel.search_input.text() == "Hello"
    
    def test_session_management_on_language_change(self, main_window):
        """Test session management when language changes."""
        # Initially should have no session
        assert main_window.history_panel.get_current_session() is None
        
        # Change language (triggers session creation)
        main_window.set_language_pair("en", "th")
        
        # Should create new session
        session = main_window.history_panel.get_current_session()
        assert session is not None
        assert session.language_pair == "en-th"
    
    def test_history_signals_handling(self, main_window):
        """Test history panel signal handling."""
        # Mock status bar message
        main_window.status_bar.showMessage = Mock()
        
        # Trigger history item copied signal
        main_window._on_history_item_copied("Test message")
        main_window.status_bar.showMessage.assert_called_with("Test message", 2000)
        
        # Trigger history cleared signal
        main_window._on_history_cleared()
        main_window.status_bar.showMessage.assert_called_with("Translation history cleared", 2000)


class TestAccessibilityFeatures:
    """Test accessibility features."""
    
    def test_keyboard_navigation(self, main_window):
        """Test keyboard navigation between components."""
        # Test tab navigation
        main_window.setFocus()
        
        # Should be able to navigate with Tab key
        QTest.keyPress(main_window, Qt.Key.Key_Tab)
        
        # Test that focus moves between widgets
        # Note: Specific focus testing would require more detailed widget setup
    
    def test_tooltip_accessibility(self, main_window):
        """Test tooltip accessibility."""
        # Check that important buttons have tooltips
        assert main_window.settings_button.toolTip() != ""
        assert main_window.history_panel.clear_button.toolTip() != ""
        assert main_window.history_panel.export_button.toolTip() != ""
    
    def test_status_bar_feedback(self, main_window):
        """Test status bar provides feedback for actions."""
        # Mock clipboard
        with patch('src.gui.main_window.QApplication.clipboard') as mock_clipboard:
            mock_clipboard_instance = Mock()
            mock_clipboard.return_value = mock_clipboard_instance
            
            # Set some text and copy
            main_window.source_panel.set_text("Test text")
            main_window._copy_source_text()
            
            # Should show feedback in status bar
            assert "copied" in main_window.status_bar.currentMessage().lower()


class TestThemeAndStyling:
    """Test theme and styling functionality."""
    
    def test_light_theme_application(self, main_window):
        """Test light theme application."""
        # Set light theme
        main_window.config.gui.theme = "light"
        main_window._apply_theme()
        
        # Should apply light theme styles
        # Note: Specific style testing would require checking computed styles
    
    def test_dark_theme_application(self, main_window):
        """Test dark theme application."""
        # Set dark theme
        main_window.config.gui.theme = "dark"
        main_window._apply_theme()
        
        # Should apply dark theme styles
        # Note: Specific style testing would require checking computed styles
    
    def test_thai_font_rendering(self, main_window):
        """Test Thai font rendering in text panels."""
        # Set Thai text
        thai_text = "สวัสดีครับ ผมชื่อจอห์น"
        main_window.source_panel.set_text(thai_text)
        
        # Should display Thai text correctly
        assert main_window.source_panel.get_text() == thai_text
        
        # Font should be appropriate for Thai text
        font = main_window.source_panel.text_display.font()
        # Note: Specific font testing would require checking font properties


if __name__ == "__main__":
    pytest.main([__file__])