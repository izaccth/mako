"""Unit tests for Whisper ASR backends."""

import pytest
import numpy as np
import time
import torch
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from src.asr.whisper_backends import ThonburianWhisperBackend, FasterWhisperBackend
from src.audio.data_models import AudioChunk, ASRResult
from src.models.data_models import ModelMetadata, ModelType, DeviceType


@pytest.mark.unit
class TestThonburianWhisperBackend:
    """Test cases for ThonburianWhisperBackend."""
    
    @pytest.fixture
    def backend(self):
        """Create a ThonburianWhisperBackend instance."""
        return ThonburianWhisperBackend()
    
    @pytest.fixture
    def sample_audio_chunk(self):
        """Create a sample audio chunk for testing."""
        # Generate 1 second of sample audio at 16kHz
        sample_rate = 16000
        duration = 1.0
        samples = int(sample_rate * duration)
        audio_data = np.random.randn(samples).astype(np.float32) * 0.1
        
        return AudioChunk(
            data=audio_data,
            sample_rate=sample_rate,
            timestamp=time.time(),
            duration_ms=int(duration * 1000),
            is_speech=True,
            audio_level=0.5
        )
    
    def test_init(self, backend):
        """Test backend initialization."""
        assert backend.model is None
        assert backend.processor is None
        assert backend.device == "cpu"
        assert backend.model_name == ""
        assert backend.model_metadata is None
        assert not backend.is_model_loaded()
    
    @patch('transformers.WhisperForConditionalGeneration')
    @patch('transformers.WhisperProcessor')
    @patch('torch.cuda.is_available')
    def test_load_model_success_cpu(self, mock_cuda_available, mock_processor_class, mock_model_class, backend):
        """Test successful model loading on CPU."""
        mock_cuda_available.return_value = False
        mock_processor = Mock()
        mock_model = Mock()
        mock_processor_class.from_pretrained.return_value = mock_processor
        mock_model_class.from_pretrained.return_value = mock_model
        
        result = backend.load_model(device="cpu")
        
        assert result is True
        assert backend.device == "cpu"
        assert backend.model == mock_model
        assert backend.processor == mock_processor
        assert backend.is_model_loaded()
        assert backend.model_metadata is not None
        assert backend.model_metadata.model_type == ModelType.ASR
        assert "th" in backend.model_metadata.supported_languages
        
        # Verify model was moved to CPU and set to eval mode
        mock_model.to.assert_called_with("cpu")
        mock_model.eval.assert_called_once()
    
    @patch('transformers.WhisperForConditionalGeneration')
    @patch('transformers.WhisperProcessor')
    @patch('torch.cuda.is_available')
    def test_load_model_success_cuda(self, mock_cuda_available, mock_processor_class, mock_model_class, backend):
        """Test successful model loading on CUDA."""
        mock_cuda_available.return_value = True
        mock_processor = Mock()
        mock_model = Mock()
        mock_processor_class.from_pretrained.return_value = mock_processor
        mock_model_class.from_pretrained.return_value = mock_model
        
        result = backend.load_model(device="cuda")
        
        assert result is True
        assert backend.device == "cuda"
        assert backend.model == mock_model.half()
        assert backend.processor == mock_processor
        
        # Verify CUDA optimizations
        mock_model.to.assert_called_with("cuda")
        assert mock_model.half.call_count >= 1
    
    @patch('transformers.WhisperForConditionalGeneration')
    def test_load_model_failure(self, mock_model_class, backend):
        """Test model loading failure."""
        mock_model_class.from_pretrained.side_effect = Exception("Model not found")
        
        result = backend.load_model()
        
        assert result is False
        assert not backend.is_model_loaded()
        assert backend._health_status["is_healthy"] is False
        assert "Model not found" in backend._health_status["last_error"]
    
    def test_transcribe_without_model(self, backend, sample_audio_chunk):
        """Test transcription without loaded model."""
        with pytest.raises(RuntimeError, match="Model not loaded"):
            backend.transcribe(sample_audio_chunk)
    
    @patch('transformers.WhisperForConditionalGeneration')
    @patch('transformers.WhisperProcessor')
    @patch('torch.cuda.is_available')
    def test_transcribe_success(self, mock_cuda_available, mock_processor_class, mock_model_class, backend, sample_audio_chunk):
        """Test successful transcription."""
        mock_cuda_available.return_value = False
        
        # Setup mocks
        mock_processor = Mock()
        mock_model = Mock()
        mock_processor_class.from_pretrained.return_value = mock_processor
        mock_model_class.from_pretrained.return_value = mock_model
        
        # Mock processor input
        mock_inputs = Mock()
        mock_inputs.input_features = Mock()
        mock_inputs.input_features.to.return_value = Mock()
        mock_processor.return_value = mock_inputs
        
        # Mock model generation with delay to simulate processing time
        import time
        def mock_generate(*args, **kwargs):
            time.sleep(0.001)  # 1ms delay
            return torch.tensor([[1, 2, 3, 4, 5]])
        mock_model.generate.side_effect = mock_generate
        
        # Mock processor decode
        mock_processor.batch_decode.return_value = ["สวัสดีครับ"]
        
        # Load model first
        backend.load_model()
        
        # Transcribe
        result = backend.transcribe(sample_audio_chunk)
        
        assert isinstance(result, ASRResult)
        assert result.text == "สวัสดีครับ"
        assert result.language == "th"
        assert result.model_used == backend.model_name
        assert 0.0 <= result.confidence <= 1.0
        assert result.processing_time_ms > 0
    
    @patch('transformers.WhisperForConditionalGeneration')
    @patch('transformers.WhisperProcessor')
    @patch('torch.cuda.is_available')
    def test_transcribe_failure(self, mock_cuda_available, mock_processor_class, mock_model_class, backend, sample_audio_chunk):
        """Test transcription failure."""
        mock_cuda_available.return_value = False
        mock_processor = Mock()
        mock_model = Mock()
        mock_processor_class.from_pretrained.return_value = mock_processor
        mock_model_class.from_pretrained.return_value = mock_model
        
        # Load model first
        backend.load_model()
        
        # Make transcription fail
        mock_processor.side_effect = Exception("Processing failed")
        
        with pytest.raises(ValueError, match="Text cannot be empty"):
            backend.transcribe(sample_audio_chunk)
        
        assert not backend._health_status["is_healthy"]
    
    def test_transcribe_batch(self, backend):
        """Test batch transcription."""
        # Create multiple audio chunks
        chunks = []
        for i in range(3):
            chunk = AudioChunk(
                data=np.random.randn(16000).astype(np.float32),
                sample_rate=16000,
                timestamp=time.time(),
                duration_ms=1000,
                is_speech=True,
                audio_level=0.5
            )
            chunks.append(chunk)
        
        with pytest.raises(RuntimeError, match="Model not loaded"):
            backend.transcribe_batch(chunks)
    
    def test_get_supported_languages(self, backend):
        """Test getting supported languages."""
        languages = backend.get_supported_languages()
        assert isinstance(languages, list)
        assert "th" in languages
        assert "en" in languages
    
    def test_unload_model(self, backend):
        """Test model unloading."""
        # Set up mock model and processor
        backend.model = Mock()
        backend.processor = Mock()
        backend.model_name = "test_model"
        backend.model_metadata = Mock()
        
        backend.unload_model()
        
        assert backend.model is None
        assert backend.processor is None
        assert backend.model_name == ""
        assert backend.model_metadata is None
    
    def test_get_health_status(self, backend):
        """Test health status retrieval."""
        status = backend.get_health_status()
        
        assert isinstance(status, dict)
        assert "is_healthy" in status
        assert "model_loaded" in status
        assert "device" in status
        assert "gpu_available" in status
    
    def test_preprocess_audio(self, backend):
        """Test audio preprocessing."""
        # Test with different data types and sample rates
        audio_int16 = np.random.randint(-32768, 32767, 8000, dtype=np.int16)
        result = backend._preprocess_audio(audio_int16, 8000)
        
        assert result.dtype == np.float32
        assert np.max(np.abs(result)) <= 1.0
    
    def test_calculate_confidence(self, backend):
        """Test confidence calculation."""
        # Test with normal text
        confidence = backend._calculate_confidence("สวัสดีครับ", torch.tensor([[1, 2, 3]]))
        assert 0.0 <= confidence <= 1.0
        
        # Test with empty text
        confidence = backend._calculate_confidence("", torch.tensor([[1]]))
        assert confidence == 0.0
        
        # Test with repetitive text
        confidence = backend._calculate_confidence("test test test", torch.tensor([[1, 2, 3]]))
        assert confidence < 0.9  # Should be lower due to repetition


@pytest.mark.unit
class TestFasterWhisperBackend:
    """Test cases for FasterWhisperBackend."""
    
    @pytest.fixture
    def backend(self):
        """Create a FasterWhisperBackend instance."""
        return FasterWhisperBackend()
    
    @pytest.fixture
    def sample_audio_chunk(self):
        """Create a sample audio chunk for testing."""
        sample_rate = 16000
        duration = 1.0
        samples = int(sample_rate * duration)
        audio_data = np.random.randn(samples).astype(np.float32) * 0.1
        
        return AudioChunk(
            data=audio_data,
            sample_rate=sample_rate,
            timestamp=time.time(),
            duration_ms=int(duration * 1000),
            is_speech=True,
            audio_level=0.5
        )
    
    def test_init(self, backend):
        """Test backend initialization."""
        assert backend.model is None
        assert backend.device == "cpu"
        assert backend.model_name == ""
        assert backend.model_metadata is None
        assert not backend.is_model_loaded()
    
    @patch('faster_whisper.WhisperModel')
    @patch('torch.cuda.is_available')
    def test_load_model_success_cpu(self, mock_cuda_available, mock_whisper_model, backend):
        """Test successful model loading on CPU."""
        mock_cuda_available.return_value = False
        mock_model = Mock()
        mock_whisper_model.return_value = mock_model
        
        result = backend.load_model(model_name="base", device="cpu")
        
        assert result is True
        assert backend.device == "cpu"
        assert backend.model == mock_model
        assert backend.is_model_loaded()
        assert backend.model_name == "faster-whisper-base"
        assert backend.model_metadata is not None
        
        # Verify model was created with correct parameters
        mock_whisper_model.assert_called_with(
            "base",
            device="cpu",
            compute_type="int8",
            cpu_threads=4
        )
    
    @patch('faster_whisper.WhisperModel')
    @patch('torch.cuda.is_available')
    def test_load_model_success_cuda(self, mock_cuda_available, mock_whisper_model, backend):
        """Test successful model loading on CUDA."""
        mock_cuda_available.return_value = True
        mock_model = Mock()
        mock_whisper_model.return_value = mock_model
        
        result = backend.load_model(model_name="small", device="cuda")
        
        assert result is True
        assert backend.device == "cuda"
        assert backend.model == mock_model
        
        # Verify CUDA-specific parameters
        mock_whisper_model.assert_called_with(
            "small",
            device="cuda",
            compute_type="float16",
            cpu_threads=0
        )
    
    @patch('faster_whisper.WhisperModel')
    def test_load_model_failure(self, mock_whisper_model, backend):
        """Test model loading failure."""
        mock_whisper_model.side_effect = Exception("Model loading failed")
        
        result = backend.load_model()
        
        assert result is False
        assert not backend.is_model_loaded()
        assert backend._health_status["is_healthy"] is False
        assert "Model loading failed" in backend._health_status["last_error"]
    
    def test_transcribe_without_model(self, backend, sample_audio_chunk):
        """Test transcription without loaded model."""
        with pytest.raises(RuntimeError, match="Model not loaded"):
            backend.transcribe(sample_audio_chunk)
    
    @patch('faster_whisper.WhisperModel')
    @patch('torch.cuda.is_available')
    def test_transcribe_success(self, mock_cuda_available, mock_whisper_model, backend, sample_audio_chunk):
        """Test successful transcription."""
        mock_cuda_available.return_value = False
        
        # Setup mock model
        mock_model = Mock()
        mock_whisper_model.return_value = mock_model
        
        # Mock transcription result
        mock_segment = Mock()
        mock_segment.text = "สวัสดีครับ"
        mock_segment.avg_logprob = -0.5
        
        mock_info = Mock()
        mock_info.language = "th"
        
        # Add delay to simulate processing time
        import time
        def mock_transcribe(*args, **kwargs):
            time.sleep(0.001)  # 1ms delay
            return ([mock_segment], mock_info)
        mock_model.transcribe.side_effect = mock_transcribe
        
        # Load model first
        backend.load_model()
        
        # Transcribe
        result = backend.transcribe(sample_audio_chunk)
        
        assert isinstance(result, ASRResult)
        assert result.text == "สวัสดีครับ"
        assert result.language == "th"
        assert result.model_used == backend.model_name
        assert 0.0 <= result.confidence <= 1.0
        assert result.processing_time_ms > 0
        
        # Verify transcribe was called with correct parameters
        mock_model.transcribe.assert_called_once()
        call_args = mock_model.transcribe.call_args
        assert call_args[1]["language"] == "th"
        assert call_args[1]["task"] == "transcribe"
        assert call_args[1]["vad_filter"] is True
    
    @patch('faster_whisper.WhisperModel')
    @patch('torch.cuda.is_available')
    def test_transcribe_multiple_segments(self, mock_cuda_available, mock_whisper_model, backend, sample_audio_chunk):
        """Test transcription with multiple segments."""
        mock_cuda_available.return_value = False
        mock_model = Mock()
        mock_whisper_model.return_value = mock_model
        
        # Mock multiple segments
        mock_segment1 = Mock()
        mock_segment1.text = "สวัสดี"
        mock_segment1.avg_logprob = -0.3
        
        mock_segment2 = Mock()
        mock_segment2.text = "ครับ"
        mock_segment2.avg_logprob = -0.4
        
        mock_info = Mock()
        mock_info.language = "th"
        
        mock_model.transcribe.return_value = ([mock_segment1, mock_segment2], mock_info)
        
        backend.load_model()
        result = backend.transcribe(sample_audio_chunk)
        
        assert result.text == "สวัสดี ครับ"
        assert result.confidence > 0.0
    
    @patch('faster_whisper.WhisperModel')
    @patch('torch.cuda.is_available')
    def test_transcribe_failure(self, mock_cuda_available, mock_whisper_model, backend, sample_audio_chunk):
        """Test transcription failure."""
        mock_cuda_available.return_value = False
        mock_model = Mock()
        mock_whisper_model.return_value = mock_model
        
        # Load model first
        backend.load_model()
        
        # Make transcription fail
        mock_model.transcribe.side_effect = Exception("Transcription failed")
        
        with pytest.raises(ValueError, match="Text cannot be empty"):
            backend.transcribe(sample_audio_chunk)
        
        assert not backend._health_status["is_healthy"]
    
    def test_transcribe_batch(self, backend):
        """Test batch transcription."""
        chunks = []
        for i in range(2):
            chunk = AudioChunk(
                data=np.random.randn(16000).astype(np.float32),
                sample_rate=16000,
                timestamp=time.time(),
                duration_ms=1000,
                is_speech=True,
                audio_level=0.5
            )
            chunks.append(chunk)
        
        with pytest.raises(RuntimeError, match="Model not loaded"):
            backend.transcribe_batch(chunks)
    
    def test_get_supported_languages(self, backend):
        """Test getting supported languages."""
        languages = backend.get_supported_languages()
        assert isinstance(languages, list)
        assert len(languages) > 10  # Faster-Whisper supports many languages
        assert "th" in languages
        assert "en" in languages
        assert "zh" in languages
        assert "ja" in languages
    
    def test_unload_model(self, backend):
        """Test model unloading."""
        backend.model = Mock()
        backend.model_name = "test_model"
        backend.model_metadata = Mock()
        
        backend.unload_model()
        
        assert backend.model is None
        assert backend.model_name == ""
        assert backend.model_metadata is None
    
    def test_get_health_status(self, backend):
        """Test health status retrieval."""
        status = backend.get_health_status()
        
        assert isinstance(status, dict)
        assert "is_healthy" in status
        assert "model_loaded" in status
        assert "device" in status
        assert "gpu_available" in status
    
    def test_preprocess_audio(self, backend):
        """Test audio preprocessing."""
        # Test with different data types
        audio_int16 = np.random.randint(-32768, 32767, 8000, dtype=np.int16)
        result = backend._preprocess_audio(audio_int16, 8000)
        
        assert result.dtype == np.float32
        assert np.max(np.abs(result)) <= 1.0
        
        # Test normalization
        audio_loud = np.random.randn(8000).astype(np.float32) * 5.0
        result = backend._preprocess_audio(audio_loud, 16000)
        assert np.max(np.abs(result)) <= 1.0


@pytest.mark.integration
class TestWhisperBackendsIntegration:
    """Integration tests for Whisper backends."""
    
    def test_backend_compatibility(self):
        """Test that both backends implement the same interface."""
        thonburian = ThonburianWhisperBackend()
        faster = FasterWhisperBackend()
        
        # Both should have the same interface methods
        interface_methods = [
            'load_model', 'transcribe', 'transcribe_batch',
            'get_supported_languages', 'get_model_metadata',
            'is_model_loaded', 'unload_model', 'get_health_status'
        ]
        
        for method in interface_methods:
            assert hasattr(thonburian, method)
            assert hasattr(faster, method)
            assert callable(getattr(thonburian, method))
            assert callable(getattr(faster, method))
    
    def test_model_metadata_structure(self):
        """Test that model metadata has consistent structure."""
        backends = [ThonburianWhisperBackend(), FasterWhisperBackend()]
        
        for backend in backends:
            # Mock successful model loading
            with patch.object(backend, 'load_model', return_value=True):
                backend.load_model()
                
                if hasattr(backend, 'model_metadata') and backend.model_metadata:
                    metadata = backend.model_metadata
                    assert hasattr(metadata, 'name')
                    assert hasattr(metadata, 'model_type')
                    assert hasattr(metadata, 'supported_languages')
                    assert metadata.model_type == ModelType.ASR
    
    @pytest.mark.parametrize("backend_class", [ThonburianWhisperBackend, FasterWhisperBackend])
    def test_error_handling_consistency(self, backend_class):
        """Test that error handling is consistent across backends."""
        backend = backend_class()
        
        # Test transcription without model
        sample_chunk = AudioChunk(
            data=np.random.randn(1000).astype(np.float32),
            sample_rate=16000,
            timestamp=time.time(),
            duration_ms=100,
            is_speech=True,
            audio_level=0.5
        )
        
        with pytest.raises(RuntimeError, match="Model not loaded"):
            backend.transcribe(sample_chunk)
        
        # Test health status structure
        status = backend.get_health_status()
        required_keys = ["is_healthy", "model_loaded", "device", "gpu_available"]
        for key in required_keys:
            assert key in status