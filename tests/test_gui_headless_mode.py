"""Unit tests for headless mode functionality."""

import pytest
import asyncio
import os
from unittest.mock import Mock, patch, AsyncMock
from pathlib import Path

from src.gui.headless_mode import HeadlessMode, HeadlessInterface
from src.config.schemas import ApplicationConfig
from src.processing_pipeline import ProcessingPipeline


class TestHeadlessMode:
    """Test cases for HeadlessMode class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.config = ApplicationConfig()
        self.headless_mode = HeadlessMode(self.config)
    
    def test_initialization(self):
        """Test headless mode initialization."""
        assert self.headless_mode.config == self.config
        assert self.headless_mode.interface is not None
        assert isinstance(self.headless_mode.interface, HeadlessInterface)
    
    @patch.dict(os.environ, {}, clear=True)
    def test_is_headless_environment_no_display(self):
        """Test headless detection when no display variables are set."""
        result = self.headless_mode.is_headless_environment()
        # Should default to False (GUI mode) when uncertain
        assert result is False
    
    @patch.dict(os.environ, {'DISPLAY': ':0'}, clear=True)
    def test_is_headless_environment_with_display(self):
        """Test headless detection with X11 display."""
        result = self.headless_mode.is_headless_environment()
        assert result is False
    
    @patch.dict(os.environ, {'WAYLAND_DISPLAY': 'wayland-0'}, clear=True)
    def test_is_headless_environment_with_wayland(self):
        """Test headless detection with Wayland display."""
        result = self.headless_mode.is_headless_environment()
        assert result is False
    
    @patch.dict(os.environ, {'SSH_CONNECTION': '192.168.1.1 22 192.168.1.2 12345'}, clear=True)
    def test_is_headless_environment_ssh_no_display(self):
        """Test headless detection in SSH session without display."""
        result = self.headless_mode.is_headless_environment()
        assert result is True
    
    @patch.dict(os.environ, {'CI': 'true'}, clear=True)
    def test_is_headless_environment_ci(self):
        """Test headless detection in CI environment."""
        result = self.headless_mode.is_headless_environment()
        assert result is True
    
    @patch.dict(os.environ, {'HEADLESS': 'true'}, clear=True)
    def test_is_headless_environment_explicit(self):
        """Test headless detection with explicit headless flag."""
        result = self.headless_mode.is_headless_environment()
        assert result is True
    
    @patch.dict(os.environ, {}, clear=True)
    def test_is_headless_environment_no_display_vars(self):
        """Test headless detection when no display variables are set."""
        # When no display variables are set and PyQt6 is available,
        # it should default to GUI mode (False)
        result = self.headless_mode.is_headless_environment()
        assert result is False
    
    def test_set_processing_pipeline(self):
        """Test setting processing pipeline."""
        mock_pipeline = Mock(spec=ProcessingPipeline)
        self.headless_mode.set_processing_pipeline(mock_pipeline)
        assert self.headless_mode.interface.processing_pipeline == mock_pipeline
    
    @pytest.mark.asyncio
    async def test_run_interactive(self):
        """Test running interactive headless mode."""
        mock_pipeline = Mock(spec=ProcessingPipeline)
        self.headless_mode.set_processing_pipeline(mock_pipeline)
        
        with patch.object(self.headless_mode.interface, 'run_interactive_session', 
                         return_value=0) as mock_run:
            result = await self.headless_mode.run_interactive()
            assert result == 0
            mock_run.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_run_batch(self):
        """Test running batch processing mode."""
        mock_pipeline = Mock(spec=ProcessingPipeline)
        self.headless_mode.set_processing_pipeline(mock_pipeline)
        
        input_files = [Path("test1.wav"), Path("test2.wav")]
        
        with patch.object(self.headless_mode.interface, 'run_batch_processing', 
                         return_value=0) as mock_run:
            result = await self.headless_mode.run_batch(input_files)
            assert result == 0
            mock_run.assert_called_once_with(input_files)
    
    def test_print_capabilities(self, capsys):
        """Test printing headless mode capabilities."""
        self.headless_mode.print_capabilities()
        captured = capsys.readouterr()
        assert "Headless Mode Capabilities" in captured.out
        assert "Real-time audio capture" in captured.out
        assert "Speech recognition" in captured.out
        assert "Machine translation" in captured.out


class TestHeadlessInterface:
    """Test cases for HeadlessInterface class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.config = ApplicationConfig()
        self.interface = HeadlessInterface(self.config)
    
    def test_initialization(self):
        """Test headless interface initialization."""
        assert self.interface.config == self.config
        assert self.interface.is_running is False
        assert self.interface.is_listening is False
        assert self.interface.current_session is None
        assert self.interface.translation_count == 0
        assert self.interface.processing_pipeline is None
    
    def test_set_processing_pipeline(self):
        """Test setting processing pipeline."""
        mock_pipeline = Mock(spec=ProcessingPipeline)
        mock_pipeline.add_result_callback = Mock()
        mock_pipeline.add_error_callback = Mock()
        
        self.interface.set_processing_pipeline(mock_pipeline)
        
        assert self.interface.processing_pipeline == mock_pipeline
        mock_pipeline.add_result_callback.assert_called_once()
        mock_pipeline.add_error_callback.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_start_listening_success(self):
        """Test successful start listening."""
        mock_pipeline = AsyncMock(spec=ProcessingPipeline)
        mock_pipeline.start.return_value = True
        self.interface.set_processing_pipeline(mock_pipeline)
        
        result = await self.interface.start_listening()
        
        assert result is True
        assert self.interface.is_listening is True
        assert self.interface.start_time is not None
        assert self.interface.translation_count == 0
        mock_pipeline.start.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_start_listening_no_pipeline(self):
        """Test start listening without pipeline."""
        result = await self.interface.start_listening()
        
        assert result is False
        assert self.interface.is_listening is False
    
    @pytest.mark.asyncio
    async def test_start_listening_pipeline_failure(self):
        """Test start listening with pipeline failure."""
        mock_pipeline = AsyncMock(spec=ProcessingPipeline)
        mock_pipeline.start.return_value = False
        self.interface.set_processing_pipeline(mock_pipeline)
        
        result = await self.interface.start_listening()
        
        assert result is False
        assert self.interface.is_listening is False
    
    @pytest.mark.asyncio
    async def test_start_listening_already_listening(self):
        """Test start listening when already listening."""
        self.interface.is_listening = True
        
        result = await self.interface.start_listening()
        
        assert result is True
    
    @pytest.mark.asyncio
    async def test_stop_listening_success(self):
        """Test successful stop listening."""
        mock_pipeline = AsyncMock(spec=ProcessingPipeline)
        self.interface.set_processing_pipeline(mock_pipeline)
        self.interface.is_listening = True
        
        result = await self.interface.stop_listening()
        
        assert result is True
        assert self.interface.is_listening is False
        mock_pipeline.stop.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_stop_listening_not_listening(self):
        """Test stop listening when not listening."""
        result = await self.interface.stop_listening()
        
        assert result is True
        assert self.interface.is_listening is False
    
    def test_on_translation_result_with_full_result(self):
        """Test handling translation result with full result object."""
        mock_result = Mock()
        mock_result.translation_result = Mock()
        mock_result.translation_result.translated_text = "Hello"
        mock_result.translation_result.confidence = 0.95
        mock_result.asr_result = Mock()
        mock_result.asr_result.text = "สวัสดี"
        
        self.interface._on_translation_result(mock_result)
        
        assert self.interface.translation_count == 1
    
    def test_on_translation_result_with_direct_text(self):
        """Test handling translation result with direct text."""
        mock_result = Mock()
        mock_result.translated_text = "Hello"
        mock_result.confidence = 0.95
        
        self.interface._on_translation_result(mock_result)
        
        assert self.interface.translation_count == 1
    
    def test_on_translation_result_unknown_format(self):
        """Test handling translation result with unknown format."""
        mock_result = Mock()
        # Remove all expected attributes
        del mock_result.translation_result
        del mock_result.translated_text
        
        self.interface._on_translation_result(mock_result)
        
        assert self.interface.translation_count == 1
    
    def test_on_processing_error(self):
        """Test handling processing errors."""
        error = Exception("Test error")
        context = "Test context"
        
        # Should not raise exception
        self.interface._on_processing_error(error, context)
    
    @pytest.mark.asyncio
    async def test_run_interactive_session_success(self):
        """Test successful interactive session."""
        mock_pipeline = AsyncMock(spec=ProcessingPipeline)
        mock_pipeline.start.return_value = True
        self.interface.set_processing_pipeline(mock_pipeline)
        
        # Mock the main loop to exit immediately
        with patch.object(self.interface, '_shutdown_requested', True):
            result = await self.interface.run_interactive_session()
        
        assert result == 0
    
    @pytest.mark.asyncio
    async def test_run_interactive_session_no_pipeline(self):
        """Test interactive session without pipeline."""
        result = await self.interface.run_interactive_session()
        assert result == 1
    
    @pytest.mark.asyncio
    async def test_run_batch_processing_success(self):
        """Test successful batch processing."""
        mock_pipeline = AsyncMock(spec=ProcessingPipeline)
        self.interface.set_processing_pipeline(mock_pipeline)
        
        input_files = [Path("test1.wav"), Path("test2.wav")]
        
        with patch.object(self.interface, '_process_audio_file', return_value=True):
            result = await self.interface.run_batch_processing(input_files)
        
        assert result == 0
    
    @pytest.mark.asyncio
    async def test_run_batch_processing_no_files(self):
        """Test batch processing with no input files."""
        result = await self.interface.run_batch_processing([])
        assert result == 1
    
    @pytest.mark.asyncio
    async def test_run_batch_processing_no_pipeline(self):
        """Test batch processing without pipeline."""
        input_files = [Path("test1.wav")]
        result = await self.interface.run_batch_processing(input_files)
        assert result == 1
    
    @pytest.mark.asyncio
    async def test_run_batch_processing_with_failures(self):
        """Test batch processing with some failures."""
        mock_pipeline = AsyncMock(spec=ProcessingPipeline)
        self.interface.set_processing_pipeline(mock_pipeline)
        
        input_files = [Path("test1.wav"), Path("test2.wav")]
        
        # Mock first file success, second file failure
        with patch.object(self.interface, '_process_audio_file', 
                         side_effect=[True, False]):
            result = await self.interface.run_batch_processing(input_files)
        
        assert result == 1  # Should return 1 if any failures
    
    @pytest.mark.asyncio
    async def test_process_audio_file(self):
        """Test processing single audio file."""
        file_path = Path("test.wav")
        result = await self.interface._process_audio_file(file_path)
        
        # Currently returns True as placeholder
        assert result is True
    
    def test_print_status(self, capsys):
        """Test printing status information."""
        self.interface.is_running = True
        self.interface.is_listening = True
        self.interface.translation_count = 5
        
        self.interface.print_status()
        
        captured = capsys.readouterr()
        assert "Current Status" in captured.out
        assert "Running: True" in captured.out
        assert "Listening: True" in captured.out
        assert "Translations: 5" in captured.out


@pytest.mark.integration
class TestHeadlessModeIntegration:
    """Integration tests for headless mode."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.config = ApplicationConfig()
        self.headless_mode = HeadlessMode(self.config)
    
    @pytest.mark.asyncio
    async def test_full_headless_workflow(self):
        """Test complete headless mode workflow."""
        # Create mock pipeline
        mock_pipeline = AsyncMock(spec=ProcessingPipeline)
        mock_pipeline.start.return_value = True
        mock_pipeline.stop.return_value = True
        
        # Set up headless mode
        self.headless_mode.set_processing_pipeline(mock_pipeline)
        
        # Mock the interactive session to exit quickly
        with patch.object(self.headless_mode.interface, '_shutdown_requested', True):
            result = await self.headless_mode.run_interactive()
        
        assert result == 0
        mock_pipeline.start.assert_called_once()
        mock_pipeline.stop.assert_called_once()
    
    def test_environment_detection_integration(self):
        """Test environment detection with various scenarios."""
        # Test with different environment configurations
        test_cases = [
            ({}, False),  # No environment variables
            ({'DISPLAY': ':0'}, False),  # X11 display
            ({'WAYLAND_DISPLAY': 'wayland-0'}, False),  # Wayland display
            ({'SSH_CONNECTION': '1.1.1.1 22 2.2.2.2 12345'}, True),  # SSH without display
            ({'CI': 'true'}, True),  # CI environment
            ({'HEADLESS': 'true'}, True),  # Explicit headless
        ]
        
        for env_vars, expected_headless in test_cases:
            with patch.dict(os.environ, env_vars, clear=True):
                result = self.headless_mode.is_headless_environment()
                assert result == expected_headless, f"Failed for env: {env_vars}"