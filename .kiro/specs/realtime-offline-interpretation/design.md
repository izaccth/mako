# Design Document

## Overview

The real-time offline interpretation system is designed as a modular, pipeline-based architecture that processes speech input through Automatic Speech Recognition (ASR) and Machine Translation (MT) stages to produce translated text output. The system is optimized for Thai-English language pairs with extensibility for additional language pairs.

The architecture follows a producer-consumer pattern with asynchronous processing pipelines, GPU acceleration where available, and intelligent fallback mechanisms for model selection. The system is designed to run entirely offline on consumer hardware (i7 gen 10, 32GB RAM, RTX 3070) while maintaining sub-2 second total processing latency.

The development environment prioritizes modern Python tooling with `uv` as the primary package manager, providing fast dependency resolution, reproducible builds, and streamlined development workflows.

## Development Environment Setup

### Prerequisites
- `uv` package manager (primary)
- Python 3.11+ (managed via `uv python install`)
- Git for version control
- Ubuntu 24.04 LTS (recommended target platform)
- CUDA 11.8+ for GPU acceleration (optional but recommended)

### Modern Python Environment with uv

The system uses `uv` for all Python environment management, providing fast, reliable dependency resolution and modern Python packaging standards.

**Project Structure with uv**:
```
realtime-interpretation/
├── pyproject.toml          # Modern Python packaging with uv
├── uv.lock                 # Locked dependencies for reproducibility
├── README.md               # Setup instructions with uv commands
├── src/                    # Source code
├── tests/                  # Test suite
└── .python-version         # Python version (managed by uv)
```

**Key uv Commands for Development**:
```bash
# Environment setup
uv python install 3.11
uv venv
uv sync

# Dependency management
uv add torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
uv add transformers accelerate faster-whisper
uv add PyQt6 sounddevice librosa psutil GPUtil

# Development dependencies
uv add --dev pytest black flake8 mypy

# Running the application
uv run python -m src.main

# Running tests
uv run pytest

# Building the project
uv build
```

**pyproject.toml Configuration**:
```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "realtime-interpretation"
version = "0.1.0"
description = "Real-time offline Thai-English interpretation system"
requires-python = ">=3.11"
dependencies = [
    "torch>=2.0.0",
    "transformers>=4.30.0",
    "accelerate>=0.20.0",
    "faster-whisper>=0.7.0",
    "PyQt6>=6.5.0",
    "sounddevice>=0.4.6",
    "librosa>=0.10.0",
    "psutil>=5.9.0",
    "GPUtil>=1.4.0",
    "numpy>=1.24.0",
    "scipy>=1.10.0"
]

[project.optional-dependencies]
dev = [
    "pytest>=7.0.0",
    "black>=23.0.0",
    "flake8>=6.0.0",
    "mypy>=1.0.0"
]

[tool.uv]
dev-dependencies = [
    "pytest>=7.0.0",
    "black>=23.0.0",
    "flake8>=6.0.0",
    "mypy>=1.0.0"
]
```

### System Dependencies with uv Integration

**System Dependencies (Ubuntu 24)**:
```bash
# Audio system
sudo apt install pulseaudio pulseaudio-utils alsa-utils
sudo apt install portaudio19-dev python3-pyaudio

# CUDA support (if not already installed)
sudo apt install nvidia-cuda-toolkit

# GUI dependencies
sudo apt install python3-pyqt6 python3-pyqt6.qtmultimedia

# Install uv if not available
curl -LsSf https://astral.sh/uv/install.sh | sh
```

## Architecture

### High-Level Architecture

```mermaid
graph TB
    A[Audio Input] --> B[Audio Processor]
    B --> C[ASR Pipeline]
    C --> D[MT Pipeline]
    D --> E[UI Display]
    
    F[Model Manager] --> C
    F --> D
    G[Configuration Manager] --> F
    H[Resource Monitor] --> B
    H --> C
    H --> D
    
    I[GUI Controller] --> B
    I --> E
    I --> G
```

### Core Components

1. **Audio Processing Layer**: Handles microphone input, audio buffering, and preprocessing
2. **ASR Pipeline**: Manages speech recognition with multiple model backends
3. **MT Pipeline**: Handles text translation with fallback model support
4. **Model Manager**: Orchestrates model loading, caching, and switching
5. **Resource Monitor**: Tracks system performance and manages resource allocation
6. **GUI Controller**: Manages user interface and user interactions
7. **Configuration Manager**: Handles system settings and model preferences

### Processing Flow

```mermaid
sequenceDiagram
    participant U as User
    participant GUI as GUI Controller
    participant AP as Audio Processor
    participant ASR as ASR Pipeline
    participant MT as MT Pipeline
    participant MM as Model Manager
    
    U->>GUI: Start Speaking
    GUI->>AP: Begin Audio Capture
    AP->>ASR: Audio Chunk
    ASR->>MM: Request ASR Model
    MM->>ASR: Return Model Instance
    ASR->>MT: Thai Text
    MT->>MM: Request MT Model
    MM->>MT: Return Model Instance
    MT->>GUI: English Translation
    GUI->>U: Display Result
```

## Components and Interfaces

### Audio Processing Component

**Purpose**: Capture, buffer, and preprocess audio input for ASR processing.

**Key Classes**:
- `AudioCapture`: Manages microphone input and device selection
- `AudioBuffer`: Implements circular buffer for continuous audio streaming
- `AudioPreprocessor`: Handles noise reduction, normalization, and format conversion
- `VoiceActivityDetector`: Detects speech segments in audio stream

**Interfaces**:
```python
from abc import ABC, abstractmethod
from typing import Optional
import numpy as np

class IAudioProcessor(ABC):
    @abstractmethod
    def start_capture(self, device_id: Optional[str] = None) -> bool:
        """Start audio capture from specified device"""
        pass
    
    @abstractmethod
    def stop_capture(self) -> None:
        """Stop audio capture and cleanup resources"""
        pass
    
    @abstractmethod
    def get_audio_chunk(self, duration_ms: int) -> np.ndarray:
        """Get audio chunk of specified duration"""
        pass
    
    @abstractmethod
    def get_audio_level(self) -> float:
        """Get current audio input level (0.0-1.0)"""
        pass
    
    @abstractmethod
    def is_speech_detected(self) -> bool:
        """Check if speech is currently detected"""
        pass
```

**Technical Specifications**:
- Sample Rate: 16kHz (minimum), 44.1kHz (preferred)
- Bit Depth: 16-bit PCM
- Channels: Mono
- Buffer Size: 4096 samples with 50% overlap
- Voice Activity Detection: WebRTC VAD integration

### ASR Pipeline Component

**Purpose**: Convert speech audio to text using configurable ASR models.

**Model Integration Strategy**:

1. **PyThaiASR** (Primary for Thai):
   - Hugging Face Transformers integration
   - GPU acceleration via CUDA
   - Model size: ~500MB
   - Expected latency: 800-1200ms

2. **Thonburian Whisper** (Fallback for Thai):
   - OpenAI Whisper architecture optimized for Thai
   - Model size: ~1.5GB
   - Expected latency: 1000-1500ms

3. **Faster-Whisper** (Universal fallback):
   - CTranslate2 optimized implementation
   - Multi-language support including Thai and English
   - Model size: 244MB (base), 769MB (small)
   - Expected latency: 600-1000ms

**Key Classes**:
- `ASRManager`: Orchestrates model selection and switching
- `PyThaiASRBackend`: PyThaiASR implementation wrapper
- `WhisperBackend`: Whisper model implementations
- `ASRResult`: Standardized result container with confidence scores

**Interfaces**:
```python
from abc import ABC, abstractmethod
from typing import List
from dataclasses import dataclass

@dataclass
class ASRResult:
    text: str
    confidence: float
    language: str
    processing_time_ms: int
    model_used: str
    alternatives: List[str]

@dataclass
class ModelInfo:
    name: str
    version: str
    size_mb: int
    supported_languages: List[str]

class IASRBackend(ABC):
    @abstractmethod
    def load_model(self, model_path: str, device: str) -> bool:
        """Load ASR model on specified device"""
        pass
    
    @abstractmethod
    def transcribe(self, audio: np.ndarray) -> ASRResult:
        """Transcribe audio to text"""
        pass
    
    @abstractmethod
    def get_supported_languages(self) -> List[str]:
        """Get list of supported language codes"""
        pass
    
    @abstractmethod
    def get_model_info(self) -> ModelInfo:
        """Get model information and metadata"""
        pass
```

### MT Pipeline Component

**Purpose**: Translate text between Thai and English using multiple MT models.

**Model Integration Strategy**:

1. **MarianMT with OPUS** (Primary):
   - Helsinki-NLP OPUS models
   - Separate models for th-en and en-th directions
   - Model size: ~300MB per direction
   - Expected latency: 200-400ms

2. **M2M-100 418M** (Fallback):
   - Facebook's multilingual model
   - Single model for multiple language pairs
   - Model size: ~1.6GB
   - Expected latency: 300-500ms

3. **NLLB-200 600M** (Backup):
   - Meta's No Language Left Behind model
   - Comprehensive language support
   - Model size: ~2.4GB
   - Expected latency: 400-600ms

**Key Classes**:
- `MTManager`: Manages translation model selection and caching
- `MarianMTBackend`: MarianMT implementation
- `M2MBackend`: M2M-100 model wrapper
- `NLLBBackend`: NLLB-200 model wrapper
- `TranslationResult`: Result container with confidence and alternatives

**Interfaces**:
```python
from typing import Tuple, List
from dataclasses import dataclass

@dataclass
class TranslationResult:
    source_text: str
    target_text: str
    source_lang: str
    target_lang: str
    confidence: float
    processing_time_ms: int
    model_used: str
    alternatives: List[str]

class IMTBackend(ABC):
    @abstractmethod
    def load_model(self, source_lang: str, target_lang: str, device: str) -> bool:
        """Load MT model for specified language pair"""
        pass
    
    @abstractmethod
    def translate(self, text: str) -> TranslationResult:
        """Translate text from source to target language"""
        pass
    
    @abstractmethod
    def get_supported_pairs(self) -> List[Tuple[str, str]]:
        """Get list of supported language pairs"""
        pass
    
    @abstractmethod
    def get_model_info(self) -> ModelInfo:
        """Get model information and metadata"""
        pass
```

### Model Manager Component

**Purpose**: Centralized management of all ML models with intelligent caching and resource allocation.

**Key Features**:
- Lazy loading with LRU cache eviction
- GPU memory management with fallback to CPU
- Model health monitoring and automatic reloading
- Hot-swapping support for model updates

**Key Classes**:
- `ModelManager`: Central orchestrator
- `ModelCache`: LRU cache with memory-aware eviction
- `ModelLoader`: Handles model downloading and validation
- `ResourceAllocator`: Manages GPU/CPU resource distribution
- `ModelHealthMonitor`: Tracks model performance and errors

### Resource Monitor Component

**Purpose**: Monitor system resources and optimize performance dynamically.

**Monitoring Metrics**:
- CPU usage per core
- RAM usage and available memory
- GPU utilization and temperature
- Model inference times
- Audio processing latency

**Key Classes**:
- `ResourceMonitor`: Main monitoring service
- `PerformanceOptimizer`: Dynamic optimization decisions
- `ThermalManager`: GPU temperature management
- `MemoryManager`: RAM and GPU memory optimization

### GUI Controller Component

**Purpose**: Desktop application interface built with PyQt6 for modern, responsive UI.

**Framework Selection**: **PyQt6**
- Cross-platform support (Ubuntu 24 primary)
- Native look and feel
- Excellent performance for real-time updates
- Built-in accessibility support
- Modern styling capabilities

**Key UI Components**:
- Main translation window with source/target panels
- Language direction toggle (Thai↔English)
- Real-time audio level visualization
- Processing status indicators with progress bars
- Settings dialog for model configuration
- Translation history panel with search
- Resource usage indicators

**Key Classes**:
- `MainWindow`: Primary application window
- `AudioVisualization`: Real-time audio level display with waveform
- `TranslationPanel`: Text display with proper Thai font rendering
- `SettingsDialog`: Configuration interface with model selection
- `StatusIndicator`: Processing state visualization
- `HistoryPanel`: Translation history with search and export

## Data Models

### Core Data Structures

```python
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional
import numpy as np

@dataclass
class AudioChunk:
    data: np.ndarray
    sample_rate: int
    timestamp: float
    duration_ms: int
    is_speech: bool
    audio_level: float

@dataclass
class ASRResult:
    text: str
    confidence: float
    language: str
    processing_time_ms: int
    model_used: str
    alternatives: List[str] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.now)

@dataclass
class TranslationResult:
    source_text: str
    target_text: str
    source_lang: str
    target_lang: str
    confidence: float
    processing_time_ms: int
    model_used: str
    alternatives: List[str] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.now)

@dataclass
class SystemMetrics:
    cpu_usage: float
    memory_usage: float
    gpu_usage: float
    gpu_temperature: float
    total_processing_time_ms: int
    timestamp: datetime
    active_models: List[str] = field(default_factory=list)

@dataclass
class ProcessingSession:
    session_id: str
    start_time: datetime
    language_pair: str
    translations: List[TranslationResult] = field(default_factory=list)
    total_processing_time: int = 0
    average_confidence: float = 0.0
```

### Configuration Schema

```python
@dataclass
class ASRConfig:
    primary_model: str = "pythaiASR"
    fallback_models: List[str] = field(default_factory=lambda: ["thonburian_whisper", "faster_whisper"])
    device_preference: str = "cuda"  # cuda, cpu, auto
    confidence_threshold: float = 0.7
    max_processing_time_ms: int = 1500

@dataclass
class MTConfig:
    primary_model: str = "marianmt_opus"
    fallback_models: List[str] = field(default_factory=lambda: ["m2m_100", "nllb_200"])
    device_preference: str = "cuda"
    confidence_threshold: float = 0.8
    max_processing_time_ms: int = 500

@dataclass
class AudioConfig:
    sample_rate: int = 16000
    buffer_size: int = 4096
    channels: int = 1
    device_id: Optional[str] = None
    noise_reduction: bool = True
    auto_gain_control: bool = True

@dataclass
class SystemConfig:
    max_memory_usage_gb: int = 12
    max_gpu_temperature: int = 75
    processing_timeout_ms: int = 2000
    enable_logging: bool = True
    log_level: str = "INFO"
    model_cache_size: int = 3
    
@dataclass
class UIConfig:
    theme: str = "light"  # light, dark, auto
    font_size: int = 12
    show_confidence: bool = True
    show_processing_time: bool = True
    auto_scroll_history: bool = True
    max_history_items: int = 100
```

## Error Handling

### Error Categories and Strategies

1. **Model Loading Errors**:
   - Automatic fallback to next available model
   - User notification with suggested actions
   - Graceful degradation to CPU-only mode
   - Model re-download if corruption detected

2. **Audio Input Errors**:
   - Device reconnection attempts with exponential backoff
   - Alternative audio device selection dialog
   - Clear user guidance for troubleshooting
   - Fallback to system default audio device

3. **Processing Timeout Errors**:
   - Partial result return when possible
   - Resource optimization suggestions
   - Model switching recommendations
   - Performance mode adjustment

4. **Resource Exhaustion**:
   - Automatic garbage collection
   - Model cache eviction (LRU)
   - Performance mode switching (GPU to CPU)
   - Memory usage warnings and suggestions

5. **Network/Dependency Errors**:
   - Offline mode enforcement
   - Local model validation
   - Dependency version checking
   - Clear error messages with uv-based solutions

### Error Recovery Mechanisms

```python
from enum import Enum
from typing import Optional, List, Any

class ErrorSeverity(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

@dataclass
class ErrorContext:
    error_type: str
    severity: ErrorSeverity
    component: str
    message: str
    suggested_actions: List[str]
    timestamp: datetime

class ErrorRecoveryManager:
    def handle_model_failure(self, model_type: str, error: Exception) -> bool:
        """Handle model loading/inference failures with fallback"""
        pass
    
    def handle_resource_exhaustion(self, resource_type: str) -> bool:
        """Handle memory/GPU exhaustion with optimization"""
        pass
    
    def handle_timeout(self, pipeline_stage: str) -> Optional[Any]:
        """Handle processing timeouts with partial results"""
        pass
    
    def suggest_user_actions(self, error_context: ErrorContext) -> List[str]:
        """Generate user-friendly action suggestions"""
        pass
    
    def log_error_with_context(self, error: Exception, context: ErrorContext) -> None:
        """Log errors with full context for debugging"""
        pass
```

## Testing Strategy

### Unit Testing with uv

```bash
# Run all tests
uv run pytest

# Run with coverage
uv run pytest --cov=src --cov-report=html

# Run specific test categories
uv run pytest tests/unit/
uv run pytest tests/integration/
uv run pytest tests/performance/
```

### Test Categories

1. **Unit Testing**:
   - Individual component testing with mocked dependencies
   - Model backend testing with sample audio/text data
   - Configuration validation testing
   - Error handling pathway testing
   - Data model validation testing

2. **Integration Testing**:
   - End-to-end pipeline testing with real audio samples
   - Model switching and fallback testing
   - Resource management under load testing
   - GUI interaction testing with PyQt6
   - Audio device integration testing

3. **Performance Testing**:
   - Latency benchmarking for each pipeline stage
   - Memory usage profiling under continuous operation
   - GPU utilization optimization testing
   - Thermal management validation
   - Concurrent processing testing

4. **System Testing**:
   - Full application testing on target hardware
   - Long-running stability testing (30+ minutes)
   - Resource exhaustion recovery testing
   - Model corruption and recovery testing

### Test Data Requirements

- **Thai Speech Samples**: Male/female voices, different accents, various speaking speeds
- **English Speech Samples**: Clear and noisy environments, different accents
- **Edge Cases**: Background noise, multiple speakers, rapid speech, whispers
- **Stress Test Scenarios**: Continuous operation, rapid language switching
- **Model Test Data**: Corrupted models, missing models, version mismatches

### Test Infrastructure

```python
# conftest.py for pytest configuration
import pytest
from unittest.mock import Mock
import numpy as np

@pytest.fixture
def sample_audio():
    """Generate sample audio data for testing"""
    return np.random.rand(16000).astype(np.float32)

@pytest.fixture
def mock_asr_backend():
    """Mock ASR backend for testing"""
    mock = Mock()
    mock.transcribe.return_value = ASRResult(
        text="สวัสดี",
        confidence=0.95,
        language="th",
        processing_time_ms=800,
        model_used="mock_asr",
        alternatives=[]
    )
    return mock

@pytest.fixture
def mock_mt_backend():
    """Mock MT backend for testing"""
    mock = Mock()
    mock.translate.return_value = TranslationResult(
        source_text="สวัสดี",
        target_text="Hello",
        source_lang="th",
        target_lang="en",
        confidence=0.92,
        processing_time_ms=300,
        model_used="mock_mt",
        alternatives=[]
    )
    return mock
```

## Hardware and Software Optimization

### Optimized Configuration for Target Hardware

**CPU Optimization (i7 gen 10)**:
- Thread pool size: 8 threads (matching core count)
- Process affinity for audio capture thread
- NUMA-aware memory allocation
- Async processing pipelines to prevent blocking

**Memory Optimization (32GB RAM)**:
- Model cache limit: 8GB
- Audio buffer allocation: 512MB
- System reserve: 12GB for OS and other applications
- Intelligent model swapping based on usage patterns

**GPU Optimization (RTX 3070)**:
- CUDA memory management with 6GB allocation limit
- Mixed precision inference (FP16) for compatible models
- Temperature monitoring with 75°C throttling threshold
- Dynamic batch sizing based on available memory

### Development Workflow with uv

**Initial Setup**:
```bash
# Clone repository
git clone <repository-url>
cd realtime-interpretation

# Install uv if not available
curl -LsSf https://astral.sh/uv/install.sh | sh

# Setup Python and environment
uv python install 3.11
uv sync

# Install system dependencies
sudo apt update
sudo apt install pulseaudio pulseaudio-utils alsa-utils portaudio19-dev
sudo apt install python3-pyqt6 python3-pyqt6.qtmultimedia

# Run the application
uv run python -m src.main
```

**Development Commands**:
```bash
# Add new dependency
uv add <package-name>

# Add development dependency
uv add --dev <package-name>

# Update dependencies
uv sync --upgrade

# Run tests
uv run pytest

# Format code
uv run black src/ tests/

# Type checking
uv run mypy src/

# Build package
uv build
```

**Model Storage Structure**:
```
~/.cache/interpretation_models/
├── asr/
│   ├── pythaiASR/
│   │   ├── model.bin
│   │   ├── config.json
│   │   └── tokenizer.json
│   ├── thonburian_whisper/
│   └── faster_whisper/
├── mt/
│   ├── marianmt_opus/
│   │   ├── th-en/
│   │   └── en-th/
│   ├── m2m_100/
│   └── nllb_200/
└── config/
    ├── model_registry.json
    └── performance_profiles.json
```

This design provides a robust, scalable foundation for the real-time offline interpretation system while leveraging modern Python tooling with uv for efficient development and deployment workflows.