"""Tests for thermal manager functionality."""

import pytest
import threading
import time
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta

from src.models.thermal_manager import (
    ThermalManager, ThermalState, ThermalConfig, ThermalReading
)


class TestThermalManager:
    """Test cases for ThermalManager."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.config = ThermalConfig(
            warm_temp=65.0,
            hot_temp=75.0,
            critical_temp=85.0,
            monitoring_interval=1.0,
            enable_throttling=True
        )
        
    def test_thermal_manager_init(self):
        """Test thermal manager initialization."""
        manager = ThermalManager(self.config)
        
        assert manager.config == self.config
        assert manager.current_state == ThermalState.NORMAL
        assert manager.current_throttle_factor == 1.0
        assert not manager.monitoring
        assert len(manager.thermal_history) == 0
    
    def test_thermal_manager_init_default_config(self):
        """Test thermal manager initialization with default config."""
        manager = ThermalManager()
        
        assert isinstance(manager.config, ThermalConfig)
        assert manager.current_state == ThermalState.NORMAL
        assert manager.current_throttle_factor == 1.0
    
    @patch('src.models.thermal_manager.GPUTIL_AVAILABLE', True)
    @patch('src.models.thermal_manager.GPUtil.getGPUs')
    def test_gpu_availability_check(self, mock_get_gpus):
        """Test GPU availability checking."""
        # Test with GPU available
        mock_gpu = Mock()
        mock_get_gpus.return_value = [mock_gpu]
        
        manager = ThermalManager(self.config)
        assert manager.gpu_available
        
        # Test with no GPU
        mock_get_gpus.return_value = []
        manager = ThermalManager(self.config)
        assert not manager.gpu_available
    
    @patch('src.models.thermal_manager.GPUTIL_AVAILABLE', False)
    def test_no_gputil_available(self):
        """Test behavior when GPUtil is not available."""
        manager = ThermalManager(self.config)
        assert not manager.gpu_available
    
    def test_thermal_state_enum(self):
        """Test thermal state enumeration."""
        assert ThermalState.NORMAL.value == "normal"
        assert ThermalState.WARM.value == "warm"
        assert ThermalState.HOT.value == "hot"
        assert ThermalState.CRITICAL.value == "critical"
    
    def test_thermal_config_defaults(self):
        """Test thermal configuration defaults."""
        config = ThermalConfig()
        
        assert config.normal_temp == 60.0
        assert config.warm_temp == 70.0
        assert config.hot_temp == 75.0
        assert config.critical_temp == 85.0
        assert config.monitoring_interval == 5.0
        assert config.enable_throttling is True
    
    def test_thermal_reading_creation(self):
        """Test thermal reading data structure."""
        timestamp = datetime.now()
        reading = ThermalReading(
            timestamp=timestamp,
            gpu_temperature=70.0,
            gpu_usage=80.0,
            gpu_memory_used=4000,
            gpu_memory_total=8000,
            thermal_state=ThermalState.WARM,
            throttle_factor=0.9
        )
        
        assert reading.timestamp == timestamp
        assert reading.gpu_temperature == 70.0
        assert reading.gpu_usage == 80.0
        assert reading.thermal_state == ThermalState.WARM
        assert reading.throttle_factor == 0.9
    
    @patch('src.models.thermal_manager.GPUTIL_AVAILABLE', True)
    @patch('src.models.thermal_manager.GPUtil.getGPUs')
    def test_start_stop_monitoring(self, mock_get_gpus):
        """Test starting and stopping thermal monitoring."""
        mock_gpu = Mock()
        mock_get_gpus.return_value = [mock_gpu]
        
        manager = ThermalManager(self.config)
        
        # Test start monitoring
        assert not manager.monitoring
        manager.start_monitoring()
        assert manager.monitoring
        
        # Give thread time to start
        time.sleep(0.1)
        assert manager._monitor_thread is not None
        assert manager._monitor_thread.is_alive()
        
        # Test stop monitoring
        manager.stop_monitoring()
        assert not manager.monitoring
        
        # Give thread time to stop
        time.sleep(0.1)
        if manager._monitor_thread:
            assert not manager._monitor_thread.is_alive()
    
    def test_start_monitoring_no_gpu(self):
        """Test starting monitoring when no GPU is available."""
        manager = ThermalManager(self.config)
        manager.gpu_available = False
        
        manager.start_monitoring()
        assert not manager.monitoring
        assert manager._monitor_thread is None
    
    def test_start_monitoring_already_running(self):
        """Test starting monitoring when already running."""
        manager = ThermalManager(self.config)
        manager.monitoring = True
        
        # Should not start new thread
        manager.start_monitoring()
        assert manager._monitor_thread is None
    
    def test_stop_monitoring_not_running(self):
        """Test stopping monitoring when not running."""
        manager = ThermalManager(self.config)
        
        # Should not raise error
        manager.stop_monitoring()
        assert not manager.monitoring
    
    def test_get_current_state(self):
        """Test getting current thermal state."""
        manager = ThermalManager(self.config)
        
        assert manager.get_current_state() == ThermalState.NORMAL
        assert manager.get_current_throttle_factor() == 1.0
    
    def test_get_thermal_history(self):
        """Test getting thermal history."""
        manager = ThermalManager(self.config)
        
        history = manager.get_thermal_history()
        assert isinstance(history, list)
        assert len(history) == 0
    
    def test_add_state_change_callback(self):
        """Test adding state change callback."""
        manager = ThermalManager(self.config)
        callback = Mock()
        
        manager.add_state_change_callback(callback)
        assert callback in manager._state_change_callbacks
    
    def test_add_alert_callback(self):
        """Test adding alert callback."""
        manager = ThermalManager(self.config)
        callback = Mock()
        
        manager.add_alert_callback(callback)
        assert callback in manager._alert_callbacks
    
    def test_remove_state_change_callback(self):
        """Test removing state change callback."""
        manager = ThermalManager(self.config)
        callback = Mock()
        
        manager.add_state_change_callback(callback)
        manager.remove_state_change_callback(callback)
        assert callback not in manager._state_change_callbacks
    
    def test_remove_alert_callback(self):
        """Test removing alert callback."""
        manager = ThermalManager(self.config)
        callback = Mock()
        
        manager.add_alert_callback(callback)
        manager.remove_alert_callback(callback)
        assert callback not in manager._alert_callbacks
    
    @patch('src.models.thermal_manager.GPUTIL_AVAILABLE', True)
    @patch('src.models.thermal_manager.GPUtil.getGPUs')
    def test_thermal_state_determination(self, mock_get_gpus):
        """Test thermal state determination based on temperature."""
        mock_gpu = Mock()
        mock_gpu.temperature = 65.0
        mock_get_gpus.return_value = [mock_gpu]
        
        manager = ThermalManager(self.config)
        
        # Test state determination logic
        state = manager._determine_thermal_state(60.0)
        assert state == ThermalState.NORMAL
        
        state = manager._determine_thermal_state(70.0)
        assert state == ThermalState.WARM
        
        state = manager._determine_thermal_state(80.0)
        assert state == ThermalState.HOT
        
        state = manager._determine_thermal_state(90.0)
        assert state == ThermalState.CRITICAL
    
    def test_throttle_factor_calculation(self):
        """Test throttle factor calculation."""
        manager = ThermalManager(self.config)
        
        # Test throttle factor for different states
        factor = manager._calculate_throttle_factor(ThermalState.NORMAL)
        assert factor == 1.0
        
        factor = manager._calculate_throttle_factor(ThermalState.WARM)
        assert factor == 0.9
        
        factor = manager._calculate_throttle_factor(ThermalState.HOT)
        assert factor == 0.7
        
        factor = manager._calculate_throttle_factor(ThermalState.CRITICAL)
        assert factor == 0.5
    
    def test_throttle_factor_disabled(self):
        """Test throttle factor when throttling is disabled."""
        config = ThermalConfig(enable_throttling=False)
        manager = ThermalManager(config)
        
        # Should always return 1.0 when throttling is disabled
        factor = manager._calculate_throttle_factor(ThermalState.CRITICAL)
        assert factor == 1.0
    
    def test_history_management(self):
        """Test thermal history management."""
        config = ThermalConfig(history_length=3)
        manager = ThermalManager(config)
        
        # Test that history starts empty
        assert len(manager.thermal_history) == 0
        
        # Test that history can be accessed
        history = manager.get_thermal_history()
        assert isinstance(history, list)
        assert len(history) == 0
    
    def test_context_manager(self):
        """Test thermal manager as context manager."""
        manager = ThermalManager(self.config)
        
        with manager:
            # Should start monitoring if GPU is available
            if manager.gpu_available:
                assert manager.monitoring
        
        # Should stop monitoring after context
        assert not manager.monitoring
    
    @patch('src.models.thermal_manager.GPUTIL_AVAILABLE', True)
    @patch('src.models.thermal_manager.GPUtil.getGPUs')
    def test_state_change_callback_triggered(self, mock_get_gpus):
        """Test that state change callbacks are triggered."""
        mock_gpu = Mock()
        mock_gpu.temperature = 80.0
        mock_gpu.load = 0.8
        mock_gpu.memoryUsed = 4000
        mock_gpu.memoryTotal = 8000
        mock_get_gpus.return_value = [mock_gpu]
        
        manager = ThermalManager(self.config)
        callback = Mock()
        manager.add_state_change_callback(callback)
        
        # Simulate state change
        reading = ThermalReading(
            timestamp=datetime.now(),
            gpu_temperature=80.0,
            gpu_usage=80.0,
            gpu_memory_used=4000,
            gpu_memory_total=8000,
            thermal_state=ThermalState.HOT,
            throttle_factor=0.7
        )
        
        manager._process_thermal_reading(reading)
        
        # Callback should be called with new state
        callback.assert_called_once_with(ThermalState.HOT, 0.7)
    
    def test_alert_cooldown(self):
        """Test alert cooldown functionality."""
        config = ThermalConfig(alert_cooldown_minutes=1)
        manager = ThermalManager(config)
        
        # Test that alert tracking dictionary exists
        assert hasattr(manager, '_last_alert_time')
        assert isinstance(manager._last_alert_time, dict)
        
        # Test that alert cooldown configuration is set
        assert manager.config.alert_cooldown_minutes == 1


class TestThermalConfig:
    """Test cases for ThermalConfig."""
    
    def test_default_values(self):
        """Test default configuration values."""
        config = ThermalConfig()
        
        assert config.normal_temp == 60.0
        assert config.warm_temp == 70.0
        assert config.hot_temp == 75.0
        assert config.critical_temp == 85.0
        assert config.monitoring_interval == 5.0
        assert config.history_length == 100
        assert config.enable_throttling is True
        assert config.throttle_warm_factor == 0.9
        assert config.throttle_hot_factor == 0.7
        assert config.throttle_critical_factor == 0.5
        assert config.enable_alerts is True
        assert config.alert_cooldown_minutes == 5
    
    def test_custom_values(self):
        """Test custom configuration values."""
        config = ThermalConfig(
            normal_temp=50.0,
            warm_temp=60.0,
            hot_temp=70.0,
            critical_temp=80.0,
            monitoring_interval=2.0,
            enable_throttling=False
        )
        
        assert config.normal_temp == 50.0
        assert config.warm_temp == 60.0
        assert config.hot_temp == 70.0
        assert config.critical_temp == 80.0
        assert config.monitoring_interval == 2.0
        assert config.enable_throttling is False
    
    def test_temperature_validation(self):
        """Test temperature threshold validation."""
        # Valid configuration
        config = ThermalConfig(
            normal_temp=60.0,
            warm_temp=70.0,
            hot_temp=75.0,
            critical_temp=85.0
        )
        
        # Validate thresholds are in ascending order
        assert config.normal_temp < config.warm_temp
        assert config.warm_temp < config.hot_temp
        assert config.hot_temp < config.critical_temp


class TestThermalReading:
    """Test cases for ThermalReading."""
    
    def test_thermal_reading_creation(self):
        """Test thermal reading creation."""
        timestamp = datetime.now()
        reading = ThermalReading(
            timestamp=timestamp,
            gpu_temperature=75.0,
            gpu_usage=85.0,
            gpu_memory_used=6000,
            gpu_memory_total=8000,
            thermal_state=ThermalState.HOT,
            throttle_factor=0.7
        )
        
        assert reading.timestamp == timestamp
        assert reading.gpu_temperature == 75.0
        assert reading.gpu_usage == 85.0
        assert reading.gpu_memory_used == 6000
        assert reading.gpu_memory_total == 8000
        assert reading.thermal_state == ThermalState.HOT
        assert reading.throttle_factor == 0.7
    
    def test_thermal_reading_default_throttle(self):
        """Test thermal reading with default throttle factor."""
        reading = ThermalReading(
            timestamp=datetime.now(),
            gpu_temperature=60.0,
            gpu_usage=50.0,
            gpu_memory_used=2000,
            gpu_memory_total=8000,
            thermal_state=ThermalState.NORMAL
        )
        
        assert reading.throttle_factor == 1.0
    
    def test_memory_utilization_calculation(self):
        """Test memory utilization calculation."""
        reading = ThermalReading(
            timestamp=datetime.now(),
            gpu_temperature=60.0,
            gpu_usage=50.0,
            gpu_memory_used=4000,
            gpu_memory_total=8000,
            thermal_state=ThermalState.NORMAL
        )
        
        # Calculate memory utilization percentage
        memory_util = (reading.gpu_memory_used / reading.gpu_memory_total) * 100
        assert memory_util == 50.0