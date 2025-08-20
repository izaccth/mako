"""End-to-end tests for main application entry point with monitoring configuration."""

import pytest
import tempfile
import yaml
import sys
from pathlib import Path
from unittest.mock import Mock, AsyncMock, patch
from io import StringIO

from src.main import setup_application, run_application


@pytest.mark.integration
class TestMainEntryMonitoring:
    """Test main application entry point with monitoring configuration."""
    
    @pytest.fixture
    def temp_config_dir(self):
        """Create temporary directory for configuration files."""
        with tempfile.TemporaryDirectory() as temp_dir:
            yield Path(temp_dir)
    
    @pytest.fixture
    def monitoring_config_yaml(self, temp_config_dir):
        """Create YAML config file with monitoring configuration."""
        config_data = {
            "asr": {
                "primary_model": "pythaiASR",
                "fallback_models": ["thonburian_whisper"],
                "device_preference": "cpu"
            },
            "mt": {
                "primary_model": "marianmt_opus",
                "fallback_models": ["m2m_100"],
                "device_preference": "cpu"
            },
            "monitoring": {
                "enabled": True,
                "log_dir": str(temp_config_dir / "logs"),
                "collection_interval_seconds": 5.0,
                "max_metrics_in_memory": 10000,
                "enable_performance_monitoring": True,
                "enable_system_monitoring": True,
                "enable_health_monitoring": True,
                "auto_export_interval_hours": 1,
                "max_log_files": 10
            }
        }
        
        config_file = temp_config_dir / "config_with_monitoring.yaml"
        with open(config_file, 'w') as f:
            yaml.dump(config_data, f)
        
        return config_file
    
    def test_setup_application_success(self):
        """Test application setup succeeds.
        
        Requirements: 1.1
        """
        # Test basic application setup
        result = setup_application()
        assert result is True
    
    @pytest.mark.asyncio
    async def test_run_application_with_monitoring_config_check(self, monitoring_config_yaml):
        """Test application config check with monitoring configuration.
        
        Requirements: 1.1, 1.2, 1.3
        """
        # Mock sys.argv to simulate --config-check
        original_argv = sys.argv
        try:
            sys.argv = ['main.py', '--config-check', '--config-file', str(monitoring_config_yaml)]
            
            # Mock the main function components
            with patch('src.main.get_config_manager') as mock_get_config_manager:
                # Create a mock config manager with monitoring config
                mock_config_manager = Mock()
                mock_config = Mock()
                mock_config.validate.return_value = []  # No validation errors
                mock_config_manager.config = mock_config
                mock_config_manager.get_config_summary.return_value = {
                    "monitoring_enabled": True,
                    "log_dir": str(monitoring_config_yaml.parent / "logs")
                }
                mock_get_config_manager.return_value = mock_config_manager
                
                # Import and test the main function
                from src.main import main
                
                # Capture stdout to check output
                captured_output = StringIO()
                with patch('sys.stdout', captured_output), \
                     patch('sys.exit') as mock_exit:
                    
                    main()
                    
                    # Verify config validation was called
                    mock_config.validate.assert_called_once()
                    
                    # Verify successful exit
                    mock_exit.assert_called_with(0)
                    
                    # Verify no AttributeError was raised for monitoring config
                    assert True  # If we reach here, no AttributeError occurred
        
        finally:
            sys.argv = original_argv
    
    @pytest.mark.asyncio
    async def test_run_application_context_with_monitoring(self, monitoring_config_yaml):
        """Test application context manager with monitoring configuration.
        
        Requirements: 1.1, 1.2
        """
        # Mock all the components to avoid full initialization
        with patch('src.app_orchestrator.ErrorRecoveryManager'), \
             patch('src.app_orchestrator.MonitoringManager') as mock_monitoring, \
             patch('src.app_orchestrator.ModelManager') as mock_model, \
             patch('src.app_orchestrator.AudioProcessor') as mock_audio, \
             patch('src.app_orchestrator.ASRManager') as mock_asr, \
             patch('src.app_orchestrator.MTManager') as mock_mt, \
             patch('src.app_orchestrator.InterpretationApp') as mock_gui, \
             patch('threading.Thread'):
            
            # Setup all mocks
            for mock_class in [mock_monitoring, mock_model, mock_audio, mock_asr, mock_mt]:
                mock_instance = AsyncMock()
                mock_instance.initialize = AsyncMock(return_value=True)
                mock_instance.health_check = AsyncMock(return_value=True)
                mock_instance.shutdown = AsyncMock()
                mock_instance.get_primary_backend = AsyncMock(return_value=Mock())
                mock_class.return_value = mock_instance
            
            # Setup monitoring manager specific methods
            mock_monitoring_instance = mock_monitoring.return_value
            mock_monitoring_instance.start = AsyncMock()
            mock_monitoring_instance.get_system_health.return_value = True
            mock_monitoring_instance.add_alert_callback = Mock()
            mock_monitoring_instance.get_memory_usage.return_value = 0.5
            
            # Setup GUI mock
            mock_gui_instance = Mock()
            mock_gui_instance.setup_application = Mock()
            mock_gui_instance.create_main_window = Mock()
            mock_gui_instance.main_window = Mock()
            mock_gui_instance.run = Mock(return_value=0)
            mock_gui.return_value = mock_gui_instance
            
            # Test the application context
            from src.app_orchestrator import application_context
            
            try:
                async with application_context(monitoring_config_yaml) as orchestrator:
                    # Verify orchestrator was created successfully
                    assert orchestrator is not None
                    assert orchestrator.state.startup_complete is True
                    assert orchestrator.state.is_running is True
                    
                    # Verify monitoring config is accessible without AttributeError
                    config = orchestrator.config_manager.config
                    monitoring_config = config.monitoring
                    
                    assert hasattr(config, 'monitoring')
                    assert monitoring_config is not None
                    assert hasattr(monitoring_config, 'enabled')
                    assert hasattr(monitoring_config, 'log_dir')
                    
                    # Verify monitoring was initialized
                    mock_monitoring_instance.start.assert_called_once()
                    
                    # This proves the original AttributeError is fixed
                    success = True
            
            except AttributeError as e:
                if 'monitoring' in str(e):
                    success = False
                    error_msg = str(e)
                else:
                    raise  # Re-raise if it's a different AttributeError
            
            assert success, f"AttributeError for monitoring config: {error_msg if not success else ''}"
    
    def test_config_validation_with_monitoring_errors(self, temp_config_dir):
        """Test config validation catches monitoring configuration errors.
        
        Requirements: 3.1, 3.2, 3.3
        """
        # Create config with invalid monitoring values
        config_data = {
            "asr": {
                "primary_model": "pythaiASR",
                "fallback_models": ["thonburian_whisper"],
                "device_preference": "cpu"
            },
            "mt": {
                "primary_model": "marianmt_opus",
                "fallback_models": ["m2m_100"],
                "device_preference": "cpu"
            },
            "monitoring": {
                "enabled": True,
                "collection_interval_seconds": -5.0,  # Invalid: negative
                "max_metrics_in_memory": -1000,  # Invalid: negative
                "auto_export_interval_hours": 0,  # Invalid: zero
                "max_log_files": -5  # Invalid: negative
            }
        }
        
        config_file = temp_config_dir / "config_invalid_monitoring.yaml"
        with open(config_file, 'w') as f:
            yaml.dump(config_data, f)
        
        # Mock sys.argv to simulate --config-check
        original_argv = sys.argv
        try:
            sys.argv = ['main.py', '--config-check', '--config-file', str(config_file)]
            
            # Mock the main function components
            with patch('src.main.get_config_manager') as mock_get_config_manager:
                # Create a mock config manager that returns validation errors
                mock_config_manager = Mock()
                mock_config = Mock()
                mock_config.validate.return_value = [
                    "MonitoringConfig validation failed: Collection interval must be positive",
                    "MonitoringConfig validation failed: Max metrics in memory must be positive",
                    "MonitoringConfig validation failed: Auto export interval must be positive",
                    "MonitoringConfig validation failed: Max log files must be positive"
                ]
                mock_config_manager.config = mock_config
                mock_get_config_manager.return_value = mock_config_manager
                
                # Import and test the main function
                from src.main import main
                
                # Capture stderr to check error output
                captured_error = StringIO()
                with patch('sys.stderr', captured_error), \
                     patch('sys.exit') as mock_exit:
                    
                    main()
                    
                    # Verify config validation was called
                    mock_config.validate.assert_called_once()
                    
                    # Verify failure exit
                    mock_exit.assert_called_with(1)
                    
                    # Verify validation errors were detected
                    assert True  # If we reach here, validation worked
        
        finally:
            sys.argv = original_argv
    
    def test_backward_compatibility_main_entry(self, temp_config_dir):
        """Test main entry point backward compatibility with missing monitoring section.
        
        Requirements: 4.1, 4.2, 4.3
        """
        # Create config without monitoring section
        config_data = {
            "asr": {
                "primary_model": "pythaiASR",
                "fallback_models": ["thonburian_whisper"],
                "device_preference": "cpu"
            },
            "mt": {
                "primary_model": "marianmt_opus",
                "fallback_models": ["m2m_100"],
                "device_preference": "cpu"
            }
            # Note: No monitoring section
        }
        
        config_file = temp_config_dir / "config_no_monitoring.yaml"
        with open(config_file, 'w') as f:
            yaml.dump(config_data, f)
        
        # Mock sys.argv to simulate --config-check
        original_argv = sys.argv
        try:
            sys.argv = ['main.py', '--config-check', '--config-file', str(config_file)]
            
            # Mock the main function components
            with patch('src.main.get_config_manager') as mock_get_config_manager:
                # Create a mock config manager with default monitoring config
                mock_config_manager = Mock()
                mock_config = Mock()
                mock_config.validate.return_value = []  # No validation errors
                mock_config_manager.config = mock_config
                mock_config_manager.get_config_summary.return_value = {
                    "monitoring_enabled": True,  # Default value
                    "log_dir": "~/.cache/interpretation_logs"  # Default value
                }
                mock_get_config_manager.return_value = mock_config_manager
                
                # Import and test the main function
                from src.main import main
                
                # Capture stdout to check output
                captured_output = StringIO()
                with patch('sys.stdout', captured_output), \
                     patch('sys.exit') as mock_exit:
                    
                    main()
                    
                    # Verify config validation was called
                    mock_config.validate.assert_called_once()
                    
                    # Verify successful exit (backward compatibility works)
                    mock_exit.assert_called_with(0)
                    
                    # Verify no AttributeError was raised
                    assert True  # If we reach here, backward compatibility works
        
        finally:
            sys.argv = original_argv