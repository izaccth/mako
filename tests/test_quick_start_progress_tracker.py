"""
Unit tests for Quick Start Progress Tracker
"""

import pytest
import json
import tempfile
import os
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, mock_open
from scripts.quick_start.progress_tracker import (
    InstallationPhase, TaskStatus, InstallationTask, InstallationWarning,
    InstallationError, InstallationState, InstallationTracker,
    create_standard_tasks, create_minimal_tasks
)


class TestInstallationTask:
    """Test InstallationTask class"""
    
    def test_task_creation(self):
        """Test task creation with default values"""
        task = InstallationTask(
            id="test_task",
            name="Test Task",
            description="A test task",
            phase=InstallationPhase.INSTALLING_DEPENDENCIES
        )
        
        assert task.id == "test_task"
        assert task.name == "Test Task"
        assert task.description == "A test task"
        assert task.phase == InstallationPhase.INSTALLING_DEPENDENCIES
        assert task.status == TaskStatus.PENDING
        assert task.progress_percent == 0.0
        assert task.start_time is None
        assert task.end_time is None
        assert task.duration_seconds is None
        assert task.error_message is None
        assert task.details == {}
    
    def test_task_start(self):
        """Test task start functionality"""
        task = InstallationTask(
            id="test_task",
            name="Test Task",
            description="A test task",
            phase=InstallationPhase.INSTALLING_DEPENDENCIES
        )
        
        start_time_before = datetime.now()
        task.start()
        start_time_after = datetime.now()
        
        assert task.status == TaskStatus.RUNNING
        assert task.progress_percent == 0.0
        assert start_time_before <= task.start_time <= start_time_after
        assert task.end_time is None
    
    def test_task_complete(self):
        """Test task completion"""
        task = InstallationTask(
            id="test_task",
            name="Test Task",
            description="A test task",
            phase=InstallationPhase.INSTALLING_DEPENDENCIES
        )
        
        task.start()
        details = {"packages_installed": 5}
        
        end_time_before = datetime.now()
        task.complete(details)
        end_time_after = datetime.now()
        
        assert task.status == TaskStatus.COMPLETED
        assert task.progress_percent == 100.0
        assert end_time_before <= task.end_time <= end_time_after
        assert task.duration_seconds > 0
        assert task.details["packages_installed"] == 5
    
    def test_task_fail(self):
        """Test task failure"""
        task = InstallationTask(
            id="test_task",
            name="Test Task",
            description="A test task",
            phase=InstallationPhase.INSTALLING_DEPENDENCIES
        )
        
        task.start()
        error_message = "Installation failed"
        details = {"error_code": 1}
        
        task.fail(error_message, details)
        
        assert task.status == TaskStatus.FAILED
        assert task.error_message == error_message
        assert task.end_time is not None
        assert task.duration_seconds > 0
        assert task.details["error_code"] == 1
    
    def test_task_skip(self):
        """Test task skipping"""
        task = InstallationTask(
            id="test_task",
            name="Test Task",
            description="A test task",
            phase=InstallationPhase.INSTALLING_DEPENDENCIES
        )
        
        reason = "Already installed"
        task.skip(reason)
        
        assert task.status == TaskStatus.SKIPPED
        assert task.progress_percent == 100.0
        assert task.end_time is not None
        assert task.details["skip_reason"] == reason
    
    def test_task_update_progress(self):
        """Test task progress updates"""
        task = InstallationTask(
            id="test_task",
            name="Test Task",
            description="A test task",
            phase=InstallationPhase.INSTALLING_DEPENDENCIES
        )
        
        task.start()
        details = {"current_package": "numpy"}
        
        task.update_progress(50.0, details)
        
        assert task.progress_percent == 50.0
        assert task.details["current_package"] == "numpy"
        
        # Test bounds checking
        task.update_progress(-10.0)
        assert task.progress_percent == 0.0
        
        task.update_progress(150.0)
        assert task.progress_percent == 100.0


class TestInstallationState:
    """Test InstallationState class"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.tasks = [
            InstallationTask("task1", "Task 1", "First task", InstallationPhase.DETECTING_SYSTEM),
            InstallationTask("task2", "Task 2", "Second task", InstallationPhase.DETECTING_SYSTEM),
            InstallationTask("task3", "Task 3", "Third task", InstallationPhase.INSTALLING_DEPENDENCIES),
        ]
        
        self.state = InstallationState(
            phase=InstallationPhase.DETECTING_SYSTEM,
            overall_progress=25.0,
            current_task=self.tasks[0],
            tasks=self.tasks,
            errors=[],
            warnings=[],
            start_time=datetime.now()
        )
    
    def test_get_phase_progress(self):
        """Test phase progress calculation"""
        # Set progress for tasks in DETECTING_SYSTEM phase
        self.tasks[0].progress_percent = 100.0
        self.tasks[1].progress_percent = 50.0
        
        progress = self.state.get_phase_progress(InstallationPhase.DETECTING_SYSTEM)
        assert progress == 75.0  # (100 + 50) / 2
        
        # Test phase with no tasks
        progress = self.state.get_phase_progress(InstallationPhase.DOWNLOADING_MODELS)
        assert progress == 0.0
    
    def test_get_completed_tasks(self):
        """Test getting completed tasks"""
        self.tasks[0].status = TaskStatus.COMPLETED
        self.tasks[1].status = TaskStatus.RUNNING
        self.tasks[2].status = TaskStatus.COMPLETED
        
        completed = self.state.get_completed_tasks()
        assert len(completed) == 2
        assert completed[0] == self.tasks[0]
        assert completed[1] == self.tasks[2]
    
    def test_get_failed_tasks(self):
        """Test getting failed tasks"""
        self.tasks[0].status = TaskStatus.FAILED
        self.tasks[1].status = TaskStatus.COMPLETED
        self.tasks[2].status = TaskStatus.FAILED
        
        failed = self.state.get_failed_tasks()
        assert len(failed) == 2
        assert failed[0] == self.tasks[0]
        assert failed[1] == self.tasks[2]
    
    def test_get_running_tasks(self):
        """Test getting running tasks"""
        self.tasks[0].status = TaskStatus.RUNNING
        self.tasks[1].status = TaskStatus.COMPLETED
        self.tasks[2].status = TaskStatus.RUNNING
        
        running = self.state.get_running_tasks()
        assert len(running) == 2
        assert running[0] == self.tasks[0]
        assert running[1] == self.tasks[2]
    
    def test_has_errors(self):
        """Test error detection"""
        # No errors initially
        assert self.state.has_errors() is False
        
        # Add error to state
        error = InstallationError(
            timestamp=datetime.now(),
            phase=InstallationPhase.DETECTING_SYSTEM,
            task_id="task1",
            message="Test error",
            error_type="test"
        )
        self.state.errors.append(error)
        assert self.state.has_errors() is True
        
        # Clear errors, add failed task
        self.state.errors.clear()
        self.tasks[0].status = TaskStatus.FAILED
        assert self.state.has_errors() is True
    
    def test_has_warnings(self):
        """Test warning detection"""
        # No warnings initially
        assert self.state.has_warnings() is False
        
        # Add warning
        warning = InstallationWarning(
            timestamp=datetime.now(),
            phase=InstallationPhase.DETECTING_SYSTEM,
            task_id="task1",
            message="Test warning"
        )
        self.state.warnings.append(warning)
        assert self.state.has_warnings() is True


class TestInstallationTracker:
    """Test InstallationTracker class"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.progress_callback = Mock()
        self.tracker = InstallationTracker(progress_callback=self.progress_callback)
    
    def test_tracker_initialization(self):
        """Test tracker initialization"""
        state = self.tracker.get_state()
        
        assert state.phase == InstallationPhase.INITIALIZING
        assert state.overall_progress == 0.0
        assert state.current_task is None
        assert len(state.tasks) == 0
        assert len(state.errors) == 0
        assert len(state.warnings) == 0
        assert state.success is False
    
    def test_register_task(self):
        """Test task registration"""
        task = InstallationTask(
            id="test_task",
            name="Test Task",
            description="A test task",
            phase=InstallationPhase.DETECTING_SYSTEM
        )
        
        self.tracker.register_task(task)
        
        state = self.tracker.get_state()
        assert len(state.tasks) == 1
        assert state.tasks[0] == task
        assert self.tracker.get_task("test_task") == task
        self.progress_callback.assert_called()
    
    def test_register_multiple_tasks(self):
        """Test multiple task registration"""
        tasks = [
            InstallationTask("task1", "Task 1", "First task", InstallationPhase.DETECTING_SYSTEM),
            InstallationTask("task2", "Task 2", "Second task", InstallationPhase.INSTALLING_DEPENDENCIES),
        ]
        
        self.tracker.register_tasks(tasks)
        
        state = self.tracker.get_state()
        assert len(state.tasks) == 2
        assert self.tracker.get_task("task1") == tasks[0]
        assert self.tracker.get_task("task2") == tasks[1]
    
    def test_start_task(self):
        """Test starting a task"""
        task = InstallationTask(
            id="test_task",
            name="Test Task",
            description="A test task",
            phase=InstallationPhase.DETECTING_SYSTEM
        )
        
        self.tracker.register_task(task)
        self.tracker.start_task("test_task")
        
        state = self.tracker.get_state()
        assert task.status == TaskStatus.RUNNING
        assert state.current_task == task
        assert state.phase == InstallationPhase.DETECTING_SYSTEM
        self.progress_callback.assert_called()
    
    def test_complete_task(self):
        """Test completing a task"""
        task = InstallationTask(
            id="test_task",
            name="Test Task",
            description="A test task",
            phase=InstallationPhase.DETECTING_SYSTEM
        )
        
        self.tracker.register_task(task)
        self.tracker.start_task("test_task")
        
        details = {"result": "success"}
        self.tracker.complete_task("test_task", details)
        
        assert task.status == TaskStatus.COMPLETED
        assert task.progress_percent == 100.0
        assert task.details["result"] == "success"
        self.progress_callback.assert_called()
    
    def test_fail_task(self):
        """Test failing a task"""
        task = InstallationTask(
            id="test_task",
            name="Test Task",
            description="A test task",
            phase=InstallationPhase.DETECTING_SYSTEM
        )
        
        self.tracker.register_task(task)
        self.tracker.start_task("test_task")
        
        error_message = "Task failed"
        details = {"error_code": 1}
        self.tracker.fail_task("test_task", error_message, details)
        
        assert task.status == TaskStatus.FAILED
        assert task.error_message == error_message
        assert task.details["error_code"] == 1
        
        state = self.tracker.get_state()
        assert len(state.errors) == 1
        assert state.errors[0].message == error_message
        assert state.errors[0].task_id == "test_task"
    
    def test_skip_task(self):
        """Test skipping a task"""
        task = InstallationTask(
            id="test_task",
            name="Test Task",
            description="A test task",
            phase=InstallationPhase.DETECTING_SYSTEM
        )
        
        self.tracker.register_task(task)
        
        reason = "Already completed"
        self.tracker.skip_task("test_task", reason)
        
        assert task.status == TaskStatus.SKIPPED
        assert task.progress_percent == 100.0
        assert task.details["skip_reason"] == reason
    
    def test_update_task_progress(self):
        """Test updating task progress"""
        task = InstallationTask(
            id="test_task",
            name="Test Task",
            description="A test task",
            phase=InstallationPhase.DETECTING_SYSTEM
        )
        
        self.tracker.register_task(task)
        self.tracker.start_task("test_task")
        
        details = {"current_step": "downloading"}
        self.tracker.update_task_progress("test_task", 75.0, details)
        
        assert task.progress_percent == 75.0
        assert task.details["current_step"] == "downloading"
        self.progress_callback.assert_called()
    
    def test_add_warning(self):
        """Test adding warnings"""
        message = "This is a warning"
        details = {"warning_code": "W001"}
        
        self.tracker.add_warning(message, InstallationPhase.DETECTING_SYSTEM, "test_task", details)
        
        state = self.tracker.get_state()
        assert len(state.warnings) == 1
        
        warning = state.warnings[0]
        assert warning.message == message
        assert warning.phase == InstallationPhase.DETECTING_SYSTEM
        assert warning.task_id == "test_task"
        assert warning.details["warning_code"] == "W001"
    
    def test_add_error(self):
        """Test adding errors"""
        message = "This is an error"
        error_type = "validation_error"
        details = {"error_code": "E001"}
        
        self.tracker.add_error(message, error_type, InstallationPhase.VALIDATING, "test_task", details, False)
        
        state = self.tracker.get_state()
        assert len(state.errors) == 1
        
        error = state.errors[0]
        assert error.message == message
        assert error.error_type == error_type
        assert error.phase == InstallationPhase.VALIDATING
        assert error.task_id == "test_task"
        assert error.details["error_code"] == "E001"
        assert error.recoverable is False
    
    def test_set_phase(self):
        """Test setting installation phase"""
        self.tracker.set_phase(InstallationPhase.INSTALLING_DEPENDENCIES)
        
        state = self.tracker.get_state()
        assert state.phase == InstallationPhase.INSTALLING_DEPENDENCIES
        self.progress_callback.assert_called()
    
    def test_complete_installation_success(self):
        """Test successful installation completion"""
        self.tracker.complete_installation(success=True)
        
        state = self.tracker.get_state()
        assert state.phase == InstallationPhase.COMPLETED
        assert state.success is True
        assert state.overall_progress == 100.0
        assert state.total_duration_seconds > 0
        assert state.current_task is None
    
    def test_complete_installation_failure(self):
        """Test failed installation completion"""
        # Set some progress first
        task = InstallationTask("task1", "Task 1", "First task", InstallationPhase.DETECTING_SYSTEM)
        self.tracker.register_task(task)
        self.tracker.start_task("task1")
        self.tracker.update_task_progress("task1", 50.0)
        
        self.tracker.complete_installation(success=False)
        
        state = self.tracker.get_state()
        assert state.phase == InstallationPhase.FAILED
        assert state.success is False
        # Progress should remain at current level, not jump to 100%
        assert state.overall_progress < 100.0
        assert state.total_duration_seconds > 0
    
    def test_get_tasks_by_phase(self):
        """Test getting tasks by phase"""
        tasks = [
            InstallationTask("task1", "Task 1", "First task", InstallationPhase.DETECTING_SYSTEM),
            InstallationTask("task2", "Task 2", "Second task", InstallationPhase.DETECTING_SYSTEM),
            InstallationTask("task3", "Task 3", "Third task", InstallationPhase.INSTALLING_DEPENDENCIES),
        ]
        
        self.tracker.register_tasks(tasks)
        
        detecting_tasks = self.tracker.get_tasks_by_phase(InstallationPhase.DETECTING_SYSTEM)
        assert len(detecting_tasks) == 2
        assert detecting_tasks[0] == tasks[0]
        assert detecting_tasks[1] == tasks[1]
        
        installing_tasks = self.tracker.get_tasks_by_phase(InstallationPhase.INSTALLING_DEPENDENCIES)
        assert len(installing_tasks) == 1
        assert installing_tasks[0] == tasks[2]
    
    def test_get_summary(self):
        """Test getting installation summary"""
        task = InstallationTask("task1", "Task 1", "First task", InstallationPhase.DETECTING_SYSTEM)
        self.tracker.register_task(task)
        self.tracker.start_task("task1")
        self.tracker.add_warning("Test warning")
        self.tracker.add_error("Test error")
        
        summary = self.tracker.get_summary()
        
        assert summary["phase"] == InstallationPhase.DETECTING_SYSTEM.value
        assert summary["overall_progress"] >= 0.0
        assert summary["success"] is False
        assert "start_time" in summary
        assert summary["total_tasks"] == 1
        assert summary["completed_tasks"] == 0
        assert summary["failed_tasks"] == 0
        assert summary["warnings"] == 1
        assert summary["errors"] == 1
        assert summary["current_task"] == "Task 1"
    
    def test_overall_progress_calculation(self):
        """Test overall progress calculation with weighted phases"""
        # Create tasks for different phases
        tasks = [
            InstallationTask("detect", "Detect", "Detect system", InstallationPhase.DETECTING_SYSTEM),
            InstallationTask("install", "Install", "Install deps", InstallationPhase.INSTALLING_DEPENDENCIES),
            InstallationTask("models", "Models", "Download models", InstallationPhase.DOWNLOADING_MODELS),
        ]
        
        self.tracker.register_tasks(tasks)
        
        # Complete detection (5% weight)
        self.tracker.start_task("detect")
        self.tracker.complete_task("detect")
        
        # Partially complete installation (25% weight)
        self.tracker.start_task("install")
        self.tracker.update_task_progress("install", 50.0)
        
        # Models not started (30% weight)
        
        state = self.tracker.get_state()
        # Should be weighted: (100*5 + 50*25 + 0*30) / (5+25+30) = 1750/60 ≈ 29.17%
        # But only considering phases with tasks, so it's more complex
        assert state.overall_progress > 0
        assert state.overall_progress < 100


class TestStateFileOperations:
    """Test state file save/load operations"""
    
    def test_save_and_load_state(self):
        """Test saving and loading state to/from file"""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
            state_file = f.name
        
        try:
            # Create tracker with state file
            tracker = InstallationTracker(state_file=state_file)
            
            # Add some data
            task = InstallationTask("task1", "Task 1", "First task", InstallationPhase.DETECTING_SYSTEM)
            tracker.register_task(task)
            tracker.start_task("task1")
            tracker.update_task_progress("task1", 50.0, {"detail": "test"})
            tracker.add_warning("Test warning")
            tracker.add_error("Test error")
            
            # Create new tracker and load state
            new_tracker = InstallationTracker()
            success = new_tracker.load_state(state_file)
            
            assert success is True
            
            # Verify loaded state
            state = new_tracker.get_state()
            assert state.phase == InstallationPhase.DETECTING_SYSTEM
            assert len(state.tasks) == 1
            assert len(state.warnings) == 1
            assert len(state.errors) == 1
            
            loaded_task = new_tracker.get_task("task1")
            assert loaded_task is not None
            assert loaded_task.name == "Task 1"
            assert loaded_task.status == TaskStatus.RUNNING
            assert loaded_task.progress_percent == 50.0
            assert loaded_task.details["detail"] == "test"
            
        finally:
            if os.path.exists(state_file):
                os.unlink(state_file)
    
    def test_load_nonexistent_state_file(self):
        """Test loading from nonexistent state file"""
        tracker = InstallationTracker()
        success = tracker.load_state("/nonexistent/file.json")
        assert success is False
    
    def test_load_invalid_state_file(self):
        """Test loading from invalid state file"""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
            f.write("invalid json content")
            state_file = f.name
        
        try:
            tracker = InstallationTracker()
            success = tracker.load_state(state_file)
            assert success is False
        finally:
            os.unlink(state_file)


class TestTaskCreationFunctions:
    """Test task creation convenience functions"""
    
    def test_create_standard_tasks(self):
        """Test standard task creation"""
        tasks = create_standard_tasks()
        
        assert isinstance(tasks, list)
        assert len(tasks) > 0
        
        # Check that all phases are represented
        phases = {task.phase for task in tasks}
        expected_phases = {
            InstallationPhase.DETECTING_SYSTEM,
            InstallationPhase.INSTALLING_DEPENDENCIES,
            InstallationPhase.SETTING_UP_ENVIRONMENT,
            InstallationPhase.DOWNLOADING_MODELS,
            InstallationPhase.CONFIGURING,
            InstallationPhase.VALIDATING,
            InstallationPhase.COMPLETING
        }
        assert expected_phases.issubset(phases)
        
        # Check task IDs are unique
        task_ids = [task.id for task in tasks]
        assert len(task_ids) == len(set(task_ids))
        
        # Check all tasks have required fields
        for task in tasks:
            assert task.id
            assert task.name
            assert task.description
            assert isinstance(task.phase, InstallationPhase)
            assert task.status == TaskStatus.PENDING
    
    def test_create_minimal_tasks(self):
        """Test minimal task creation"""
        tasks = create_minimal_tasks()
        
        assert isinstance(tasks, list)
        assert len(tasks) > 0
        assert len(tasks) < len(create_standard_tasks())  # Should be fewer than standard
        
        # Check task IDs are unique
        task_ids = [task.id for task in tasks]
        assert len(task_ids) == len(set(task_ids))
        
        # Check all tasks have required fields
        for task in tasks:
            assert task.id
            assert task.name
            assert task.description
            assert isinstance(task.phase, InstallationPhase)
            assert task.status == TaskStatus.PENDING


@pytest.mark.integration
class TestProgressTrackerIntegration:
    """Integration tests for progress tracker"""
    
    def test_complete_installation_workflow(self):
        """Test complete installation workflow"""
        progress_updates = []
        
        def progress_callback(state):
            progress_updates.append({
                "phase": state.phase,
                "progress": state.overall_progress,
                "current_task": state.current_task.name if state.current_task else None
            })
        
        tracker = InstallationTracker(progress_callback=progress_callback)
        
        # Register standard tasks
        tasks = create_standard_tasks()
        tracker.register_tasks(tasks)
        
        # Simulate installation workflow
        for task in tasks[:3]:  # Process first 3 tasks
            tracker.start_task(task.id)
            
            # Simulate progress updates
            for progress in [25, 50, 75, 100]:
                tracker.update_task_progress(task.id, progress)
            
            tracker.complete_task(task.id)
        
        # Complete installation
        tracker.complete_installation(success=True)
        
        # Verify progress updates were called
        assert len(progress_updates) > 0
        
        # Verify final state
        final_state = tracker.get_state()
        assert final_state.phase == InstallationPhase.COMPLETED
        assert final_state.success is True
        assert len(final_state.get_completed_tasks()) == 3
        assert final_state.overall_progress == 100.0
    
    def test_installation_with_failures_and_recovery(self):
        """Test installation with task failures and recovery"""
        tracker = InstallationTracker()
        
        tasks = create_minimal_tasks()
        tracker.register_tasks(tasks)
        
        # Start first task and fail it
        first_task = tasks[0]
        tracker.start_task(first_task.id)
        tracker.fail_task(first_task.id, "System detection failed")
        
        # Add warning
        tracker.add_warning("GPU not detected, using CPU mode")
        
        # Skip second task
        second_task = tasks[1]
        tracker.skip_task(second_task.id, "Dependencies already installed")
        
        # Complete remaining tasks
        for task in tasks[2:]:
            tracker.start_task(task.id)
            tracker.complete_task(task.id)
        
        # Complete with partial success
        tracker.complete_installation(success=True)
        
        # Verify final state
        state = tracker.get_state()
        assert state.success is True
        assert len(state.get_failed_tasks()) == 1
        assert len(state.warnings) == 1
        assert len(state.errors) == 1  # From failed task
        
        # Get summary
        summary = tracker.get_summary()
        assert summary["failed_tasks"] == 1
        assert summary["warnings"] == 1
        assert summary["errors"] == 1