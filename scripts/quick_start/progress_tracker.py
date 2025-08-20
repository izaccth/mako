"""
Progress Tracking System for Quick Start Deployment

Provides comprehensive progress monitoring, state management, and error tracking
for the quick start installation process.
"""

import time
import threading
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Callable, Any, Union
from enum import Enum
from pathlib import Path
import json


class InstallationPhase(Enum):
    """Installation phases"""
    INITIALIZING = "initializing"
    DETECTING_SYSTEM = "detecting_system"
    INSTALLING_DEPENDENCIES = "installing_dependencies"
    SETTING_UP_ENVIRONMENT = "setting_up_environment"
    DOWNLOADING_MODELS = "downloading_models"
    CONFIGURING = "configuring"
    VALIDATING = "validating"
    COMPLETING = "completing"
    COMPLETED = "completed"
    FAILED = "failed"


class TaskStatus(Enum):
    """Individual task status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class InstallationTask:
    """Individual installation task"""
    id: str
    name: str
    description: str
    phase: InstallationPhase
    status: TaskStatus = TaskStatus.PENDING
    progress_percent: float = 0.0
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    error_message: Optional[str] = None
    details: Dict[str, Any] = field(default_factory=dict)
    
    def start(self):
        """Mark task as started"""
        self.status = TaskStatus.RUNNING
        self.start_time = datetime.now()
        self.progress_percent = 0.0
    
    def complete(self, details: Optional[Dict[str, Any]] = None):
        """Mark task as completed"""
        self.status = TaskStatus.COMPLETED
        self.end_time = datetime.now()
        self.progress_percent = 100.0
        if self.start_time:
            self.duration_seconds = (self.end_time - self.start_time).total_seconds()
        if details:
            self.details.update(details)
    
    def fail(self, error_message: str, details: Optional[Dict[str, Any]] = None):
        """Mark task as failed"""
        self.status = TaskStatus.FAILED
        self.end_time = datetime.now()
        self.error_message = error_message
        if self.start_time:
            self.duration_seconds = (self.end_time - self.start_time).total_seconds()
        if details:
            self.details.update(details)
    
    def skip(self, reason: str):
        """Mark task as skipped"""
        self.status = TaskStatus.SKIPPED
        self.end_time = datetime.now()
        self.details["skip_reason"] = reason
        self.progress_percent = 100.0
    
    def update_progress(self, percent: float, details: Optional[Dict[str, Any]] = None):
        """Update task progress"""
        self.progress_percent = max(0.0, min(100.0, percent))
        if details:
            self.details.update(details)


@dataclass
class InstallationWarning:
    """Installation warning"""
    timestamp: datetime
    phase: InstallationPhase
    task_id: Optional[str]
    message: str
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class InstallationError:
    """Installation error"""
    timestamp: datetime
    phase: InstallationPhase
    task_id: Optional[str]
    message: str
    error_type: str
    details: Dict[str, Any] = field(default_factory=dict)
    recoverable: bool = True


@dataclass
class InstallationState:
    """Complete installation state"""
    phase: InstallationPhase
    overall_progress: float
    current_task: Optional[InstallationTask]
    tasks: List[InstallationTask]
    errors: List[InstallationError]
    warnings: List[InstallationWarning]
    start_time: datetime
    estimated_completion: Optional[datetime] = None
    total_duration_seconds: Optional[float] = None
    success: bool = False
    
    def get_phase_progress(self, phase: InstallationPhase) -> float:
        """Get progress for a specific phase"""
        phase_tasks = [task for task in self.tasks if task.phase == phase]
        if not phase_tasks:
            return 0.0
        
        total_progress = sum(task.progress_percent for task in phase_tasks)
        return total_progress / len(phase_tasks)
    
    def get_completed_tasks(self) -> List[InstallationTask]:
        """Get all completed tasks"""
        return [task for task in self.tasks if task.status == TaskStatus.COMPLETED]
    
    def get_failed_tasks(self) -> List[InstallationTask]:
        """Get all failed tasks"""
        return [task for task in self.tasks if task.status == TaskStatus.FAILED]
    
    def get_running_tasks(self) -> List[InstallationTask]:
        """Get all running tasks"""
        return [task for task in self.tasks if task.status == TaskStatus.RUNNING]
    
    def has_errors(self) -> bool:
        """Check if there are any errors"""
        return len(self.errors) > 0 or len(self.get_failed_tasks()) > 0
    
    def has_warnings(self) -> bool:
        """Check if there are any warnings"""
        return len(self.warnings) > 0


class InstallationTracker:
    """Tracks installation progress and state"""
    
    def __init__(self, 
                 progress_callback: Optional[Callable[[InstallationState], None]] = None,
                 state_file: Optional[str] = None):
        self.progress_callback = progress_callback
        self.state_file = state_file
        self._lock = threading.Lock()
        
        # Initialize state
        self._state = InstallationState(
            phase=InstallationPhase.INITIALIZING,
            overall_progress=0.0,
            current_task=None,
            tasks=[],
            errors=[],
            warnings=[],
            start_time=datetime.now()
        )
        
        # Task registry
        self._task_registry: Dict[str, InstallationTask] = {}
        
        # Progress calculation weights for phases
        self._phase_weights = {
            InstallationPhase.INITIALIZING: 2,
            InstallationPhase.DETECTING_SYSTEM: 5,
            InstallationPhase.INSTALLING_DEPENDENCIES: 25,
            InstallationPhase.SETTING_UP_ENVIRONMENT: 15,
            InstallationPhase.DOWNLOADING_MODELS: 30,
            InstallationPhase.CONFIGURING: 10,
            InstallationPhase.VALIDATING: 10,
            InstallationPhase.COMPLETING: 3
        }
    
    def register_task(self, task: InstallationTask) -> None:
        """Register a task for tracking"""
        with self._lock:
            self._task_registry[task.id] = task
            self._state.tasks.append(task)
            self._update_overall_progress()
            self._notify_progress()
            self._save_state()
    
    def register_tasks(self, tasks: List[InstallationTask]) -> None:
        """Register multiple tasks for tracking"""
        with self._lock:
            for task in tasks:
                self._task_registry[task.id] = task
                self._state.tasks.append(task)
            self._update_overall_progress()
            self._notify_progress()
            self._save_state()
    
    def start_task(self, task_id: str) -> None:
        """Start a task"""
        with self._lock:
            if task_id in self._task_registry:
                task = self._task_registry[task_id]
                task.start()
                self._state.current_task = task
                self._update_phase_if_needed(task.phase)
                self._update_overall_progress()
                self._notify_progress()
                self._save_state()
    
    def complete_task(self, task_id: str, details: Optional[Dict[str, Any]] = None) -> None:
        """Complete a task"""
        with self._lock:
            if task_id in self._task_registry:
                task = self._task_registry[task_id]
                task.complete(details)
                self._update_overall_progress()
                self._update_estimated_completion()
                self._notify_progress()
                self._save_state()
    
    def fail_task(self, task_id: str, error_message: str, details: Optional[Dict[str, Any]] = None) -> None:
        """Fail a task"""
        with self._lock:
            if task_id in self._task_registry:
                task = self._task_registry[task_id]
                task.fail(error_message, details)
                
                # Add error to state
                error = InstallationError(
                    timestamp=datetime.now(),
                    phase=task.phase,
                    task_id=task_id,
                    message=error_message,
                    error_type="task_failure",
                    details=details or {}
                )
                self._state.errors.append(error)
                
                self._update_overall_progress()
                self._notify_progress()
                self._save_state()
    
    def skip_task(self, task_id: str, reason: str) -> None:
        """Skip a task"""
        with self._lock:
            if task_id in self._task_registry:
                task = self._task_registry[task_id]
                task.skip(reason)
                self._update_overall_progress()
                self._notify_progress()
                self._save_state()
    
    def update_task_progress(self, task_id: str, percent: float, details: Optional[Dict[str, Any]] = None) -> None:
        """Update task progress"""
        with self._lock:
            if task_id in self._task_registry:
                task = self._task_registry[task_id]
                task.update_progress(percent, details)
                self._update_overall_progress()
                self._notify_progress()
                self._save_state()
    
    def add_warning(self, message: str, phase: Optional[InstallationPhase] = None, 
                   task_id: Optional[str] = None, details: Optional[Dict[str, Any]] = None) -> None:
        """Add a warning"""
        with self._lock:
            warning = InstallationWarning(
                timestamp=datetime.now(),
                phase=phase or self._state.phase,
                task_id=task_id,
                message=message,
                details=details or {}
            )
            self._state.warnings.append(warning)
            self._notify_progress()
            self._save_state()
    
    def add_error(self, message: str, error_type: str = "general", 
                 phase: Optional[InstallationPhase] = None, task_id: Optional[str] = None,
                 details: Optional[Dict[str, Any]] = None, recoverable: bool = True) -> None:
        """Add an error"""
        with self._lock:
            error = InstallationError(
                timestamp=datetime.now(),
                phase=phase or self._state.phase,
                task_id=task_id,
                message=message,
                error_type=error_type,
                details=details or {},
                recoverable=recoverable
            )
            self._state.errors.append(error)
            self._notify_progress()
            self._save_state()
    
    def set_phase(self, phase: InstallationPhase) -> None:
        """Set current installation phase"""
        with self._lock:
            self._state.phase = phase
            self._update_overall_progress()
            self._notify_progress()
            self._save_state()
    
    def complete_installation(self, success: bool = True) -> None:
        """Mark installation as completed"""
        with self._lock:
            self._state.phase = InstallationPhase.COMPLETED if success else InstallationPhase.FAILED
            self._state.success = success
            self._state.overall_progress = 100.0 if success else self._state.overall_progress
            self._state.total_duration_seconds = (datetime.now() - self._state.start_time).total_seconds()
            self._state.current_task = None
            self._notify_progress()
            self._save_state()
    
    def get_state(self) -> InstallationState:
        """Get current installation state"""
        with self._lock:
            return self._state
    
    def get_task(self, task_id: str) -> Optional[InstallationTask]:
        """Get a specific task"""
        with self._lock:
            return self._task_registry.get(task_id)
    
    def get_tasks_by_phase(self, phase: InstallationPhase) -> List[InstallationTask]:
        """Get all tasks for a specific phase"""
        with self._lock:
            return [task for task in self._state.tasks if task.phase == phase]
    
    def get_summary(self) -> Dict[str, Any]:
        """Get installation summary"""
        with self._lock:
            state = self._state
            return {
                "phase": state.phase.value,
                "overall_progress": state.overall_progress,
                "success": state.success,
                "start_time": state.start_time.isoformat(),
                "duration_seconds": state.total_duration_seconds,
                "total_tasks": len(state.tasks),
                "completed_tasks": len(state.get_completed_tasks()),
                "failed_tasks": len(state.get_failed_tasks()),
                "warnings": len(state.warnings),
                "errors": len(state.errors),
                "current_task": state.current_task.name if state.current_task else None
            }
    
    def _update_phase_if_needed(self, task_phase: InstallationPhase) -> None:
        """Update phase if task phase is more advanced"""
        phase_order = list(InstallationPhase)
        current_index = phase_order.index(self._state.phase)
        task_index = phase_order.index(task_phase)
        
        if task_index > current_index:
            self._state.phase = task_phase
    
    def _update_overall_progress(self) -> None:
        """Update overall progress based on task progress and phase weights"""
        if not self._state.tasks:
            self._state.overall_progress = 0.0
            return
        
        # Calculate weighted progress by phase
        total_weight = sum(self._phase_weights.values())
        weighted_progress = 0.0
        
        for phase, weight in self._phase_weights.items():
            phase_progress = self._state.get_phase_progress(phase)
            weighted_progress += (phase_progress * weight) / total_weight
        
        self._state.overall_progress = min(100.0, weighted_progress)
    
    def _update_estimated_completion(self) -> None:
        """Update estimated completion time"""
        if self._state.overall_progress <= 0:
            return
        
        elapsed = (datetime.now() - self._state.start_time).total_seconds()
        if elapsed <= 0:
            return
        
        # Estimate based on current progress rate
        estimated_total_time = elapsed * (100.0 / self._state.overall_progress)
        self._state.estimated_completion = self._state.start_time + timedelta(seconds=estimated_total_time)
    
    def _notify_progress(self) -> None:
        """Notify progress callback if available"""
        if self.progress_callback:
            try:
                self.progress_callback(self._state)
            except Exception:
                # Don't let callback errors break the tracker
                pass
    
    def _save_state(self) -> None:
        """Save state to file if configured"""
        if not self.state_file:
            return
        
        try:
            state_data = {
                "phase": self._state.phase.value,
                "overall_progress": self._state.overall_progress,
                "start_time": self._state.start_time.isoformat(),
                "success": self._state.success,
                "tasks": [
                    {
                        "id": task.id,
                        "name": task.name,
                        "description": task.description,
                        "phase": task.phase.value,
                        "status": task.status.value,
                        "progress_percent": task.progress_percent,
                        "start_time": task.start_time.isoformat() if task.start_time else None,
                        "end_time": task.end_time.isoformat() if task.end_time else None,
                        "duration_seconds": task.duration_seconds,
                        "error_message": task.error_message,
                        "details": task.details
                    }
                    for task in self._state.tasks
                ],
                "errors": [
                    {
                        "timestamp": error.timestamp.isoformat(),
                        "phase": error.phase.value,
                        "task_id": error.task_id,
                        "message": error.message,
                        "error_type": error.error_type,
                        "details": error.details,
                        "recoverable": error.recoverable
                    }
                    for error in self._state.errors
                ],
                "warnings": [
                    {
                        "timestamp": warning.timestamp.isoformat(),
                        "phase": warning.phase.value,
                        "task_id": warning.task_id,
                        "message": warning.message,
                        "details": warning.details
                    }
                    for warning in self._state.warnings
                ]
            }
            
            with open(self.state_file, 'w') as f:
                json.dump(state_data, f, indent=2)
                
        except Exception:
            # Don't let state saving errors break the tracker
            pass
    
    def load_state(self, state_file: str) -> bool:
        """Load state from file"""
        try:
            with open(state_file, 'r') as f:
                state_data = json.load(f)
            
            # Reconstruct state
            self._state.phase = InstallationPhase(state_data["phase"])
            self._state.overall_progress = state_data["overall_progress"]
            self._state.start_time = datetime.fromisoformat(state_data["start_time"])
            self._state.success = state_data["success"]
            
            # Reconstruct tasks
            self._state.tasks = []
            self._task_registry = {}
            
            for task_data in state_data["tasks"]:
                task = InstallationTask(
                    id=task_data["id"],
                    name=task_data["name"],
                    description=task_data["description"],
                    phase=InstallationPhase(task_data["phase"]),
                    status=TaskStatus(task_data["status"]),
                    progress_percent=task_data["progress_percent"],
                    start_time=datetime.fromisoformat(task_data["start_time"]) if task_data["start_time"] else None,
                    end_time=datetime.fromisoformat(task_data["end_time"]) if task_data["end_time"] else None,
                    duration_seconds=task_data["duration_seconds"],
                    error_message=task_data["error_message"],
                    details=task_data["details"]
                )
                self._state.tasks.append(task)
                self._task_registry[task.id] = task
            
            # Reconstruct errors
            self._state.errors = [
                InstallationError(
                    timestamp=datetime.fromisoformat(error_data["timestamp"]),
                    phase=InstallationPhase(error_data["phase"]),
                    task_id=error_data["task_id"],
                    message=error_data["message"],
                    error_type=error_data["error_type"],
                    details=error_data["details"],
                    recoverable=error_data["recoverable"]
                )
                for error_data in state_data["errors"]
            ]
            
            # Reconstruct warnings
            self._state.warnings = [
                InstallationWarning(
                    timestamp=datetime.fromisoformat(warning_data["timestamp"]),
                    phase=InstallationPhase(warning_data["phase"]),
                    task_id=warning_data["task_id"],
                    message=warning_data["message"],
                    details=warning_data["details"]
                )
                for warning_data in state_data["warnings"]
            ]
            
            return True
            
        except Exception:
            return False


# Convenience functions for creating common task sets
def create_standard_tasks() -> List[InstallationTask]:
    """Create standard set of installation tasks"""
    return [
        # Initialization
        InstallationTask(
            id="init_system_detection",
            name="System Detection",
            description="Detecting system capabilities and requirements",
            phase=InstallationPhase.DETECTING_SYSTEM
        ),
        
        # Dependencies
        InstallationTask(
            id="install_system_deps",
            name="System Dependencies",
            description="Installing required system packages",
            phase=InstallationPhase.INSTALLING_DEPENDENCIES
        ),
        InstallationTask(
            id="install_uv",
            name="UV Package Manager",
            description="Installing uv package manager",
            phase=InstallationPhase.INSTALLING_DEPENDENCIES
        ),
        InstallationTask(
            id="setup_python",
            name="Python Setup",
            description="Setting up Python environment",
            phase=InstallationPhase.INSTALLING_DEPENDENCIES
        ),
        
        # Environment
        InstallationTask(
            id="create_venv",
            name="Virtual Environment",
            description="Creating virtual environment",
            phase=InstallationPhase.SETTING_UP_ENVIRONMENT
        ),
        InstallationTask(
            id="install_packages",
            name="Python Packages",
            description="Installing Python packages",
            phase=InstallationPhase.SETTING_UP_ENVIRONMENT
        ),
        
        # Models
        InstallationTask(
            id="download_asr_model",
            name="ASR Model",
            description="Downloading speech recognition model",
            phase=InstallationPhase.DOWNLOADING_MODELS
        ),
        InstallationTask(
            id="download_mt_model",
            name="Translation Model",
            description="Downloading machine translation model",
            phase=InstallationPhase.DOWNLOADING_MODELS
        ),
        
        # Configuration
        InstallationTask(
            id="generate_config",
            name="Configuration",
            description="Generating optimized configuration",
            phase=InstallationPhase.CONFIGURING
        ),
        
        # Validation
        InstallationTask(
            id="validate_installation",
            name="Installation Validation",
            description="Validating installation completeness",
            phase=InstallationPhase.VALIDATING
        ),
        InstallationTask(
            id="test_functionality",
            name="Functionality Test",
            description="Testing core functionality",
            phase=InstallationPhase.VALIDATING
        ),
        
        # Completion
        InstallationTask(
            id="finalize_setup",
            name="Finalize Setup",
            description="Finalizing installation setup",
            phase=InstallationPhase.COMPLETING
        )
    ]


def create_minimal_tasks() -> List[InstallationTask]:
    """Create minimal set of installation tasks"""
    return [
        InstallationTask(
            id="init_system_detection",
            name="System Detection",
            description="Detecting system capabilities",
            phase=InstallationPhase.DETECTING_SYSTEM
        ),
        InstallationTask(
            id="install_essentials",
            name="Essential Dependencies",
            description="Installing essential dependencies",
            phase=InstallationPhase.INSTALLING_DEPENDENCIES
        ),
        InstallationTask(
            id="setup_environment",
            name="Environment Setup",
            description="Setting up minimal environment",
            phase=InstallationPhase.SETTING_UP_ENVIRONMENT
        ),
        InstallationTask(
            id="download_minimal_models",
            name="Essential Models",
            description="Downloading essential models",
            phase=InstallationPhase.DOWNLOADING_MODELS
        ),
        InstallationTask(
            id="basic_validation",
            name="Basic Validation",
            description="Basic installation validation",
            phase=InstallationPhase.VALIDATING
        )
    ]