# Design Document

## Overview

The real-time offline interpretation system is designed as a modular, pipeline-based architecture that processes speech input through Automatic Speech Recognition (ASR) and Machine Translation (MT) stages to produce translated text output. The system is optimized for Thai-English language pairs with extensibility for additional language pairs.

The architecture follows a producer-consumer pattern with asynchronous processing pipelines, GPU acceleration where available, and intelligent fallback mechanisms for model selection. The system is designed to run entirely offline on consumer hardware (i7 gen 10, 32GB RAM, RTX 3070) while maintaining sub-2 second total processing latency.

## Development Environment Setup

### Prerequisites
- Python 3.9+ with virtual environment support
- Git for version control
- Ubuntu 24.04 LTS (recommended target platform)
- CUDA 11.8+ for GPU acceleration (optional but recommended)

### Environment Configuration
The system uses a Python virtual environment to isolate dependencies and ensure consistent behavior across development and deployment environments.

**Virtual Environment Structure:**
```
int_env/                    # Virtual environment directory
├── bin/                    # Executables and activation scripts
├── lib/python3.x/         # Python packages and dependencies
└── pyvenv.cfg             # Environment configuration

Project Dependencies:
├── requirements.txt        # Production dependencies
├── setup.py               # Package configuration
└── .python-version        # Python version specification
```

**Key Dependencies:**
- **ML/AI**: PyTorch, Transformers, Accelerate for model inference
- **Audio**: SoundDevice, LibROSA, PyAudio for audio processing
- **GUI**: PyQt6 for desktop interface
- **System**: psutil, GPUtil for resource monitoring
- **Development**: pytest, black, flake8 for testing and code quality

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

**Interfaces**:
```python
class IAudioProcessor:
    def start_capture(self, device_id: Optional[str] = None) -> bool
    def stop_capture(self) -> None
    def get_audio_chunk(self, duration_ms: int) -> np.ndarray
    def get_audio_level(self) -> float
    def is_speech_detected(self) -> bool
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
class IASRBackend:
    def load_model(self, model_path: str, device: str) -> bool
    def transcribe(self, audio: np.ndarray) -> ASRResult
    def get_supported_languages(self) -> List[str]
    def get_model_info(self) -> ModelInfo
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
class IMTBackend:
    def load_model(self, source_lang: str, target_lang: str, device: str) -> bool
    def translate(self, text: str) -> TranslationResult
    def get_supported_pairs(self) -> List[Tuple[str, str]]
    def get_model_info(self) -> ModelInfo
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

### GUI Controller Component

**Purpose**: Desktop application interface built with modern GUI framework.

**Framework Selection**: **PyQt6** or **Tkinter** (for broader compatibility)
- Cross-platform support (Ubuntu 24 primary)
- Native look and feel
- Good performance for real-time updates
- Accessibility support

**Key UI Components**:
- Main translation window with source/target panels
- Language direction toggle (Thai↔English)
- Audio level visualization
- Processing status indicators
- Settings dialog for model configuration
- Translation history panel

**Key Classes**:
- `MainWindow`: Primary application window
- `AudioVisualization`: Real-time audio level display
- `TranslationPanel`: Text display with formatting
- `SettingsDialog`: Configuration interface
- `StatusIndicator`: Processing state visualization

## Data Models

### Core Data Structures

```python
@dataclass
class AudioChunk:
    data: np.ndarray
    sample_rate: int
    timestamp: float
    duration_ms: int
    is_speech: bool

@dataclass
class ASRResult:
    text: str
    confidence: float
    language: str
    processing_time_ms: int
    model_used: str
    alternatives: List[str] = field(default_factory=list)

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

@dataclass
class SystemMetrics:
    cpu_usage: float
    memory_usage: float
    gpu_usage: float
    gpu_temperature: float
    total_processing_time_ms: int
    timestamp: datetime
```

### Configuration Schema

```python
@dataclass
class ASRConfig:
    primary_model: str = "pythaiASR"
    fallback_models: List[str] = field(default_factory=lambda: ["thonburian_whisper", "faster_whisper"])
    device_preference: str = "cuda"  # cuda, cpu, auto
    confidence_threshold: float = 0.7

@dataclass
class MTConfig:
    primary_model: str = "marianmt_opus"
    fallback_models: List[str] = field(default_factory=lambda: ["m2m_100", "nllb_200"])
    device_preference: str = "cuda"
    confidence_threshold: float = 0.8

@dataclass
class SystemConfig:
    max_memory_usage_gb: int = 12
    max_gpu_temperature: int = 75
    audio_sample_rate: int = 16000
    processing_timeout_ms: int = 2000
    enable_logging: bool = True
```

## Error Handling

### Error Categories and Strategies

1. **Model Loading Errors**:
   - Automatic fallback to next available model
   - User notification with suggested actions
   - Graceful degradation to CPU-only mode

2. **Audio Input Errors**:
   - Device reconnection attempts
   - Alternative audio device selection
   - Clear user guidance for troubleshooting

3. **Processing Timeout Errors**:
   - Partial result return when possible
   - Resource optimization suggestions
   - Model switching recommendations

4. **Resource Exhaustion**:
   - Automatic garbage collection
   - Model cache eviction
   - Performance mode switching

### Error Recovery Mechanisms

```python
class ErrorRecoveryManager:
    def handle_model_failure(self, model_type: str, error: Exception) -> bool
    def handle_resource_exhaustion(self, resource_type: str) -> bool
    def handle_timeout(self, pipeline_stage: str) -> Optional[Any]
    def suggest_user_actions(self, error_context: ErrorContext) -> List[str]
```

## Testing Strategy

### Unit Testing
- Individual component testing with mocked dependencies
- Model backend testing with sample audio/text data
- Configuration validation testing
- Error handling pathway testing

### Integration Testing
- End-to-end pipeline testing with real audio samples
- Model switching and fallback testing
- Resource management under load testing
- GUI interaction testing

### Performance Testing
- Latency benchmarking for each pipeline stage
- Memory usage profiling under continuous operation
- GPU utilization optimization testing
- Thermal management validation

### Test Data Requirements
- Thai speech samples (male/female voices, different accents)
- English speech samples with varying clarity
- Edge cases: background noise, multiple speakers, rapid speech
- Stress test scenarios: continuous 30+ minute operation

## Hardware and Software Recommendations

### Optimized Configuration for Target Hardware

**CPU Optimization (i7 gen 10)**:
- Thread pool size: 8 threads (matching core count)
- Process affinity for audio capture thread
- NUMA-aware memory allocation

**Memory Optimization (32GB RAM)**:
- Model cache limit: 8GB
- Audio buffer allocation: 512MB
- System reserve: 12GB for OS and other applications

**GPU Optimization (RTX 3070)**:
- CUDA memory management with 6GB allocation limit
- Mixed precision inference (FP16) for compatible models
- Temperature monitoring with 75°C throttling threshold

### Software Environment Setup

**Python Environment**:
```bash
# Python 3.9+ recommended
python -m venv interpretation_env
source interpretation_env/bin/activate

# Core dependencies
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
pip install transformers accelerate
pip install faster-whisper
pip install sentencepiece
pip install PyQt6
pip install sounddevice librosa
pip install psutil GPUtil
```

**System Dependencies (Ubuntu 24)**:
```bash
# Audio system
sudo apt install pulseaudio pulseaudio-utils alsa-utils
sudo apt install portaudio19-dev python3-pyaudio

# CUDA support (if not already installed)
sudo apt install nvidia-cuda-toolkit

# GUI dependencies
sudo apt install python3-pyqt6 python3-pyqt6.qtmultimedia
```

**Model Storage Structure**:
```
~/.cache/interpretation_models/
├── asr/
│   ├── pythaiASR/
│   ├── thonburian_whisper/
│   └── faster_whisper/
├── mt/
│   ├── marianmt_opus/
│   ├── m2m_100/
│   └── nllb_200/
└── config/
    └── model_registry.json
```

This design provides a robust, scalable foundation for the real-time offline interpretation system while optimizing for the specified hardware constraints and performance requirements.