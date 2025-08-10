"""Integration tests for GUI components."""

import pytest
import sys
import os
from unittest.mock import Mock, patch
from datetime import datetime

# Set up headless environment for GUI testing
os.environ['QT_QPA_PLATFORM'] = 'offscreen'

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtTest import QTest

from src.gui.app import InterpretationApp
from src.gui.main_window import MainWindow
from src.config.schemas import ApplicationConfig, GUIConfig
from src.audio.data_models import ASRResult, TranslationResult


@pytest.fixture(scope="session")
def qapp():
    """Create QApplication instance for testing."""
    if not QApplication.instance():
        app = QApplication(sys.argv)
    else:
        app = QApplication.instance()
    yield app


@pytest.fixture
def config():
    """Create test configuration."""
    return ApplicationConfig(
        gui=GUIConfig(
            window_width=800,
            window_height=600,
            theme="light",
            font_size=12
        )
    )


@pytest.fixture
def interpretation_app(qapp, config):
    """Create InterpretationApp instance for testing."""
    app = InterpretationApp(config)
    yield app
    if app.main_window:
        app.main_window.close()


class TestInterpretationApp:
    """Test cases for InterpretationApp."""
    
    def test_initialization(self, interpretation_app):
        """Test InterpretationApp initialization."""
        assert interpretation_app.config is not None
        assert interpretation_app.app is None
        assert interpretation_app.main_window is None
    
    def test_setup_application(self, interpretation_app):
        """Test application setup."""
        app = interpretation_app.setup_application()
        
        assert app is not None
        assert app.applicationName() == "Real-time Interpretation"
        assert app.applicationVersion() == "0.1.0"
        assert app.organizationName() == "Interpretation Team"
        assert interpretation_app.timer is not None
    
    def test_create_main_window(self, interpretation_app):
        """Test main window creation."""
        interpretation_app.setup_application()
        main_window = interpretation_app.create_main_window()
        
        assert main_window is not None
        assert isinstance(main_window, MainWindow)
        assert interpretation_app.main_window is main_window
    
    def test_signal_connections(self, interpretation_app):
        """Test signal connections."""
        interpretation_app.setup_application()
        
        # Mock the signal handlers before creating main window
        with patch.object(interpretation_app, '_on_start_listening') as start_mock, \
             patch.object(interpretation_app, '_on_stop_listening') as stop_mock, \
             patch.object(interpretation_app, '_on_language_changed') as lang_mock, \
             patch.object(interpretation_app, '_on_settings_requested') as settings_mock:
            
            # Create main window (this will connect the signals to mocked handlers)
            main_window = interpretation_app.create_main_window()
            
            # Emit signals from main window
            main_window.start_listening.emit()
            main_window.stop_listening.emit()
            main_window.language_changed.emit("en", "th")
            main_window.settings_requested.emit()
            
            # Check that handlers were called
            start_mock.assert_called_once()
            stop_mock.assert_called_once()
            lang_mock.assert_called_once_with("en", "th")
            settings_mock.assert_called_once()
    
    def test_signal_handlers(self, interpretation_app, capsys):
        """Test signal handler methods."""
        interpretation_app.setup_application()
        interpretation_app.create_main_window()
        
        # Test start listening handler
        interpretation_app._on_start_listening()
        captured = capsys.readouterr()
        assert "Starting audio capture" in captured.out
        
        # Test stop listening handler
        interpretation_app._on_stop_listening()
        captured = capsys.readouterr()
        assert "Stopping audio capture" in captured.out
        
        # Test language change handler
        interpretation_app._on_language_changed("en", "th")
        captured = capsys.readouterr()
        assert "Language changed to en -> th" in captured.out
        
        # Test settings request handler
        interpretation_app._on_settings_requested()
        captured = capsys.readouterr()
        assert "Settings requested" in captured.out


class TestGUIWorkflow:
    """Test complete GUI workflow scenarios."""
    
    def test_complete_interpretation_workflow(self, qapp, config):
        """Test complete interpretation workflow through GUI."""
        # Create application and main window
        app = InterpretationApp(config)
        app.setup_application()
        main_window = app.create_main_window()
        
        # Mock signal handlers
        start_mock = Mock()
        stop_mock = Mock()
        lang_mock = Mock()
        
        main_window.start_listening.connect(start_mock)
        main_window.stop_listening.connect(stop_mock)
        main_window.language_changed.connect(lang_mock)
        
        try:
            # 1. Initial state verification
            assert main_window.is_listening is False
            source_lang, target_lang = main_window.get_language_pair()
            assert source_lang == "th"
            assert target_lang == "en"
            
            # 2. Start listening
            QTest.mouseClick(main_window.start_stop_button, Qt.MouseButton.LeftButton)
            assert main_window.is_listening is True
            start_mock.assert_called_once()
            
            # 3. Simulate ASR result
            asr_result = ASRResult(
                text="สวัสดีครับ ผมชื่อจอห์น",
                confidence=0.95,
                language="th",
                processing_time_ms=850,
                model_used="pythaiASR",
                alternatives=["สวัสดีค่ะ ดิฉันชื่อจอห์น"],
                timestamp=datetime.now()
            )
            main_window.display_asr_result(asr_result)
            
            # Verify ASR result display
            assert main_window.source_panel.get_text() == "สวัสดีครับ ผมชื่อจอห์น"
            source_info = main_window.source_panel.info_label.text()
            assert "Confidence: 0.95" in source_info
            assert "Time: 850ms" in source_info
            assert "Model: pythaiASR" in source_info
            
            # 4. Simulate translation result
            translation_result = TranslationResult(
                source_text="สวัสดีครับ ผมชื่อจอห์น",
                target_text="Hello, my name is John",
                source_lang="th",
                target_lang="en",
                confidence=0.92,
                processing_time_ms=320,
                model_used="marianmt_opus",
                alternatives=["Hi, my name is John", "Greetings, I'm John"],
                timestamp=datetime.now()
            )
            main_window.display_translation_result(translation_result)
            
            # Verify translation result display
            assert main_window.target_panel.get_text() == "Hello, my name is John"
            target_info = main_window.target_panel.info_label.text()
            assert "Confidence: 0.92" in target_info
            assert "Time: 320ms" in target_info
            assert "Model: marianmt_opus" in target_info
            
            # 5. Change language direction
            QTest.mouseClick(main_window.language_toggle.toggle_button, Qt.MouseButton.LeftButton)
            lang_mock.assert_called_once_with("en", "th")
            
            # Verify language change
            source_lang, target_lang = main_window.get_language_pair()
            assert source_lang == "en"
            assert target_lang == "th"
            
            # Text should be cleared after language change
            assert main_window.source_panel.get_text() == ""
            assert main_window.target_panel.get_text() == ""
            
            # 6. Test reverse direction with English input
            asr_result_en = ASRResult(
                text="Good morning, how are you today?",
                confidence=0.98,
                language="en",
                processing_time_ms=650,
                model_used="faster_whisper",
                alternatives=["Good morning, how are you?"],
                timestamp=datetime.now()
            )
            main_window.display_asr_result(asr_result_en)
            
            translation_result_th = TranslationResult(
                source_text="Good morning, how are you today?",
                target_text="สวัสดีตอนเช้า คุณเป็นอย่างไรบ้างวันนี้",
                source_lang="en",
                target_lang="th",
                confidence=0.89,
                processing_time_ms=380,
                model_used="marianmt_opus",
                alternatives=["สวัสดีครับ คุณสบายดีไหม"],
                timestamp=datetime.now()
            )
            main_window.display_translation_result(translation_result_th)
            
            # Verify reverse direction results
            assert main_window.source_panel.get_text() == "Good morning, how are you today?"
            assert main_window.target_panel.get_text() == "สวัสดีตอนเช้า คุณเป็นอย่างไรบ้างวันนี้"
            
            # 7. Test resource monitoring
            main_window.update_resource_usage(45.2, 67.8, 23.4)
            resource_text = main_window.resource_label.text()
            assert "CPU: 45.2%" in resource_text
            assert "RAM: 67.8%" in resource_text
            assert "GPU: 23.4%" in resource_text
            
            # 8. Stop listening
            QTest.mouseClick(main_window.start_stop_button, Qt.MouseButton.LeftButton)
            assert main_window.is_listening is False
            stop_mock.assert_called_once()
            
        finally:
            main_window.close()
    
    def test_error_handling_workflow(self, qapp, config):
        """Test error handling in GUI workflow."""
        app = InterpretationApp(config)
        app.setup_application()
        main_window = app.create_main_window()
        
        try:
            # Test error display
            with patch('src.gui.main_window.QMessageBox') as mock_msgbox:
                main_window.show_error("Test Error", "This is a test error message")
                mock_msgbox.critical.assert_called_once_with(
                    main_window, "Test Error", "This is a test error message"
                )
            
            # Test info display
            with patch('src.gui.main_window.QMessageBox') as mock_msgbox:
                main_window.show_info("Test Info", "This is a test info message")
                mock_msgbox.information.assert_called_once_with(
                    main_window, "Test Info", "This is a test info message"
                )
            
            # Test low confidence result handling
            low_confidence_result = TranslationResult(
                source_text="Unclear speech",
                target_text="[Uncertain translation]",
                source_lang="th",
                target_lang="en",
                confidence=0.45,  # Low confidence
                processing_time_ms=1200,
                model_used="fallback_model",
                alternatives=[],
                timestamp=datetime.now()
            )
            
            main_window.display_translation_result(low_confidence_result)
            assert main_window.target_panel.get_text() == "[Uncertain translation]"
            
            # Verify low confidence is displayed
            target_info = main_window.target_panel.info_label.text()
            assert "Confidence: 0.45" in target_info
            
        finally:
            main_window.close()
    
    def test_theme_and_styling(self, qapp):
        """Test theme application and styling."""
        # Test light theme
        light_config = ApplicationConfig(gui=GUIConfig(theme="light"))
        app = InterpretationApp(light_config)
        app.setup_application()
        main_window = app.create_main_window()
        
        try:
            # Verify light theme is applied
            assert main_window.config.gui.theme == "light"
            
        finally:
            main_window.close()
        
        # Test dark theme
        dark_config = ApplicationConfig(gui=GUIConfig(theme="dark"))
        app = InterpretationApp(dark_config)
        app.setup_application()
        main_window = app.create_main_window()
        
        try:
            # Verify dark theme is applied
            assert main_window.config.gui.theme == "dark"
            
        finally:
            main_window.close()


if __name__ == "__main__":
    pytest.main([__file__])