"""Audio processing module for capture, buffering, and preprocessing."""

from .data_models import AudioChunk, SystemMetrics, ASRResult, TranslationResult, ProcessingSession
from .interfaces import IAudioProcessor

# Import other modules conditionally to avoid dependency issues during testing
try:
    from .capture import AudioCapture, AudioDevice
    from .buffer import AudioBuffer
    from .vad import VoiceActivityDetector
    from .processor import AudioProcessor
    from .preprocessing import AudioPreprocessor
    from .visualization import AudioLevelMeter, SpectrumAnalyzer, WaveformVisualizer
    
    __all__ = [
        'AudioChunk',
        'SystemMetrics',
        'ASRResult',
        'TranslationResult',
        'ProcessingSession',
        'IAudioProcessor',
        'AudioCapture',
        'AudioDevice',
        'AudioBuffer',
        'VoiceActivityDetector',
        'AudioProcessor',
        'AudioPreprocessor',
        'AudioLevelMeter',
        'SpectrumAnalyzer',
        'WaveformVisualizer'
    ]
except ImportError:
    # If dependencies are missing, only export data models and interfaces
    __all__ = [
        'AudioChunk',
        'SystemMetrics',
        'ASRResult',
        'TranslationResult',
        'ProcessingSession',
        'IAudioProcessor'
    ]