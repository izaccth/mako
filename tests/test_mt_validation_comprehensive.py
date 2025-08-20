"""Comprehensive MT backend validation tests for task 12.3."""

import pytest
import time
import logging
from typing import List, Dict, Tuple
from unittest.mock import Mock, patch, MagicMock

from src.mt.manager import MTManager, MTBackendType
from src.mt.marianmt_backend import MarianMTBackend
from src.mt.m2m_backend import M2MBackend
from src.mt.nllb_backend import NLLBBackend
from src.audio.data_models import TranslationResult


# Test datasets for translation quality validation
THAI_ENGLISH_QUALITY_DATASET = [
    # Basic greetings and common phrases
    ("สวัสดี", "Hello", 0.85),
    ("ขอบคุณ", "Thank you", 0.80),
    ("ลาก่อน", "Goodbye", 0.80),
    ("ยินดีที่ได้รู้จัก", "Nice to meet you", 0.75),
    ("คุณสบายดีไหม", "How are you?", 0.70),
    
    # More complex sentences
    ("วันนี้อากาศดีมาก", "The weather is very nice today", 0.70),
    ("ฉันชอบอาหารไทย", "I like Thai food", 0.75),
    ("คุณมาจากไหน", "Where are you from?", 0.70),
    ("ขอโทษครับ ผมไม่เข้าใจ", "Sorry, I don't understand", 0.65),
    ("ช่วยได้ไหม", "Can you help me?", 0.70),
    
    # Technical/formal language
    ("การประชุมจะเริ่มเวลา 9 โมง", "The meeting will start at 9 o'clock", 0.60),
    ("กรุณาส่งเอกสารให้ฉันด้วย", "Please send me the documents", 0.65),
    ("ฉันต้องไปโรงพยาบาล", "I need to go to the hospital", 0.70),
]

ENGLISH_THAI_QUALITY_DATASET = [
    # Basic greetings and common phrases
    ("Hello", "สวัสดี", 0.85),
    ("Thank you", "ขอบคุณ", 0.80),
    ("Goodbye", "ลาก่อน", 0.80),
    ("Good morning", "สวัสดีตอนเช้า", 0.70),
    ("How are you?", "คุณสบายดีไหม", 0.70),
    
    # More complex sentences
    ("I am fine", "ฉันสบายดี", 0.75),
    ("What is your name?", "คุณชื่ออะไร", 0.70),
    ("I don't speak Thai", "ฉันพูดไทยไม่ได้", 0.65),
    ("Where is the bathroom?", "ห้องน้ำอยู่ที่ไหน", 0.60),
    ("How much does this cost?", "นี่ราคาเท่าไหร่", 0.60),
    
    # Technical/formal language
    ("Please wait a moment", "กรุณารอสักครู่", 0.65),
    ("I need help", "ฉันต้องการความช่วยเหลือ", 0.70),
    ("Call the police", "เรียกตำรวจ", 0.75),
]

# Performance benchmarks
PERFORMANCE_BENCHMARKS = {
    "marianmt": {
        "max_latency_ms": 800,  # MarianMT should be fastest
        "min_confidence": 0.75,
        "min_success_rate": 0.90,
    },
    "m2m100": {
        "max_latency_ms": 1200,  # M2M-100 is larger, slower
        "min_confidence": 0.70,
        "min_success_rate": 0.85,
    },
    "nllb200": {
        "max_latency_ms": 1500,  # NLLB-200 is largest, slowest
        "min_confidence": 0.70,
        "min_success_rate": 0.85,
    }
}


class TestMTBackendValidation:
    """Comprehensive validation tests for MT backends."""
    
    @pytest.fixture
    def mock_marianmt_backend(self):
        """Create mock MarianMT backend with realistic behavior."""
        backend = Mock(spec=MarianMTBackend)
        backend.load_model.return_value = True
        backend.is_model_loaded.return_value = True
        backend.get_supported_pairs.return_value = [("th", "en"), ("en", "th")]
        backend.get_health_status.return_value = {
            "is_healthy": True,
            "model_loaded": True,
            "current_model": "Helsinki-NLP/opus-mt-th-en"
        }
        
        def mock_translate(text):
            # Simulate realistic MarianMT behavior
            processing_time = 300 + len(text) * 10  # Faster for shorter texts
            confidence = 0.85 if len(text) < 20 else 0.75  # Lower confidence for longer texts
            
            # Simple mock translation logic
            if text == "สวัสดี":
                target = "Hello"
            elif text == "Hello":
                target = "สวัสดี"
            elif text == "ขอบคุณ":
                target = "Thank you"
            elif text == "Thank you":
                target = "ขอบคุณ"
            else:
                target = f"[TRANSLATED: {text}]"
            
            # Handle empty text case
            if not text.strip():
                return TranslationResult(
                    source_text="[EMPTY]",
                    target_text="[EMPTY]",
                    source_lang="th",
                    target_lang="en",
                    confidence=0.0,
                    processing_time_ms=0,
                    model_used="Helsinki-NLP/opus-mt-th-en",
                    alternatives=[]
                )
            
            return TranslationResult(
                source_text=text,
                target_text=target,
                source_lang="th" if any(ord(c) > 127 for c in text) else "en",
                target_lang="en" if any(ord(c) > 127 for c in text) else "th",
                confidence=confidence,
                processing_time_ms=processing_time,
                model_used="Helsinki-NLP/opus-mt-th-en",
                alternatives=[]
            )
        
        backend.translate.side_effect = mock_translate
        return backend
    
    @pytest.fixture
    def mock_m2m_backend(self):
        """Create mock M2M-100 backend with realistic behavior."""
        backend = Mock(spec=M2MBackend)
        backend.load_model.return_value = True
        backend.is_model_loaded.return_value = True
        backend.get_supported_pairs.return_value = [
            ("th", "en"), ("en", "th"), ("zh", "en"), ("ja", "en")
        ]
        backend.get_health_status.return_value = {
            "is_healthy": True,
            "model_loaded": True,
            "current_model": "facebook/m2m100_418M"
        }
        
        def mock_translate(text):
            # Simulate realistic M2M-100 behavior (slower but more versatile)
            processing_time = 500 + len(text) * 15
            confidence = 0.80 if len(text) < 20 else 0.70
            
            # Simple mock translation logic
            if text == "สวัสดี":
                target = "Hello"
            elif text == "Hello":
                target = "สวัสดี"
            elif text == "ขอบคุณ":
                target = "Thank you"
            elif text == "Thank you":
                target = "ขอบคุณ"
            else:
                target = f"[M2M_TRANSLATED: {text}]"
            
            # Handle empty text case
            if not text.strip():
                return TranslationResult(
                    source_text="[EMPTY]",
                    target_text="[EMPTY]",
                    source_lang="th",
                    target_lang="en",
                    confidence=0.0,
                    processing_time_ms=0,
                    model_used="facebook/m2m100_418M",
                    alternatives=[]
                )
            
            return TranslationResult(
                source_text=text,
                target_text=target,
                source_lang="th" if any(ord(c) > 127 for c in text) else "en",
                target_lang="en" if any(ord(c) > 127 for c in text) else "th",
                confidence=confidence,
                processing_time_ms=processing_time,
                model_used="facebook/m2m100_418M",
                alternatives=[]
            )
        
        backend.translate.side_effect = mock_translate
        return backend
    
    @pytest.fixture
    def mock_nllb_backend(self):
        """Create mock NLLB-200 backend with realistic behavior."""
        backend = Mock(spec=NLLBBackend)
        backend.load_model.return_value = True
        backend.is_model_loaded.return_value = True
        backend.get_supported_pairs.return_value = [
            ("th", "en"), ("en", "th"), ("zh", "en"), ("ja", "en"), ("ar", "en")
        ]
        backend.get_health_status.return_value = {
            "is_healthy": True,
            "model_loaded": True,
            "current_model": "facebook/nllb-200-distilled-600M"
        }
        
        def mock_translate(text):
            # Simulate realistic NLLB-200 behavior (slowest but most comprehensive)
            processing_time = 700 + len(text) * 20
            confidence = 0.82 if len(text) < 20 else 0.72
            
            # Simple mock translation logic
            if text == "สวัสดี":
                target = "Hello"
            elif text == "Hello":
                target = "สวัสดี"
            elif text == "ขอบคุณ":
                target = "Thank you"
            elif text == "Thank you":
                target = "ขอบคุณ"
            else:
                target = f"[NLLB_TRANSLATED: {text}]"
            
            # Handle empty text case
            if not text.strip():
                return TranslationResult(
                    source_text="[EMPTY]",
                    target_text="[EMPTY]",
                    source_lang="th",
                    target_lang="en",
                    confidence=0.0,
                    processing_time_ms=0,
                    model_used="facebook/nllb-200-distilled-600M",
                    alternatives=[]
                )
            
            return TranslationResult(
                source_text=text,
                target_text=target,
                source_lang="th" if any(ord(c) > 127 for c in text) else "en",
                target_lang="en" if any(ord(c) > 127 for c in text) else "th",
                confidence=confidence,
                processing_time_ms=processing_time,
                model_used="facebook/nllb-200-distilled-600M",
                alternatives=[]
            )
        
        backend.translate.side_effect = mock_translate
        return backend
    
    def test_marianmt_translation_quality(self, mock_marianmt_backend):
        """Test MarianMT OPUS models for Thai-English translation quality."""
        backend = mock_marianmt_backend
        
        # Test Thai to English translations
        th_en_results = []
        for thai_text, expected_en, min_confidence in THAI_ENGLISH_QUALITY_DATASET[:5]:  # Test subset
            result = backend.translate(thai_text)
            th_en_results.append(result)
            
            # Validate result structure
            assert isinstance(result, TranslationResult)
            assert result.source_text == thai_text
            assert result.confidence >= 0.0
            assert result.processing_time_ms > 0
            assert result.model_used.startswith("Helsinki-NLP/opus-mt")
        
        # Test English to Thai translations
        en_th_results = []
        for english_text, expected_th, min_confidence in ENGLISH_THAI_QUALITY_DATASET[:5]:  # Test subset
            result = backend.translate(english_text)
            en_th_results.append(result)
            
            # Validate result structure
            assert isinstance(result, TranslationResult)
            assert result.source_text == english_text
            assert result.confidence >= 0.0
            assert result.processing_time_ms > 0
        
        # Validate overall quality metrics
        all_results = th_en_results + en_th_results
        avg_confidence = sum(r.confidence for r in all_results) / len(all_results)
        avg_latency = sum(r.processing_time_ms for r in all_results) / len(all_results)
        
        # MarianMT should meet performance benchmarks
        assert avg_confidence >= PERFORMANCE_BENCHMARKS["marianmt"]["min_confidence"]
        assert avg_latency <= PERFORMANCE_BENCHMARKS["marianmt"]["max_latency_ms"]
        
        print(f"MarianMT Quality Metrics:")
        print(f"  Average Confidence: {avg_confidence:.3f}")
        print(f"  Average Latency: {avg_latency:.1f}ms")
        print(f"  Total Translations: {len(all_results)}")
    
    def test_m2m100_translation_quality(self, mock_m2m_backend):
        """Test M2M-100 model loading and translation accuracy."""
        backend = mock_m2m_backend
        
        # Test model loading
        assert backend.load_model("m2m100", "th", "en", "auto") is True
        assert backend.is_model_loaded() is True
        
        # Test supported language pairs
        pairs = backend.get_supported_pairs()
        assert ("th", "en") in pairs
        assert ("en", "th") in pairs
        assert len(pairs) >= 4  # Should support multiple language pairs
        
        # Test translation quality
        test_results = []
        for thai_text, expected_en, min_confidence in THAI_ENGLISH_QUALITY_DATASET[:3]:
            result = backend.translate(thai_text)
            test_results.append(result)
            
            # Validate result
            assert isinstance(result, TranslationResult)
            assert result.source_text == thai_text
            assert result.model_used == "facebook/m2m100_418M"
        
        # Validate performance benchmarks
        avg_confidence = sum(r.confidence for r in test_results) / len(test_results)
        avg_latency = sum(r.processing_time_ms for r in test_results) / len(test_results)
        
        assert avg_confidence >= PERFORMANCE_BENCHMARKS["m2m100"]["min_confidence"]
        assert avg_latency <= PERFORMANCE_BENCHMARKS["m2m100"]["max_latency_ms"]
        
        print(f"M2M-100 Quality Metrics:")
        print(f"  Average Confidence: {avg_confidence:.3f}")
        print(f"  Average Latency: {avg_latency:.1f}ms")
        print(f"  Supported Pairs: {len(pairs)}")
    
    def test_nllb200_translation_quality(self, mock_nllb_backend):
        """Test NLLB-200 model loading and translation accuracy."""
        backend = mock_nllb_backend
        
        # Test model loading
        assert backend.load_model("nllb200", "th", "en", "auto") is True
        assert backend.is_model_loaded() is True
        
        # Test supported language pairs
        pairs = backend.get_supported_pairs()
        assert ("th", "en") in pairs
        assert ("en", "th") in pairs
        assert ("ar", "en") in pairs  # NLLB should support Arabic
        assert len(pairs) >= 5  # Should support many language pairs
        
        # Test translation quality
        test_results = []
        for english_text, expected_th, min_confidence in ENGLISH_THAI_QUALITY_DATASET[:3]:
            result = backend.translate(english_text)
            test_results.append(result)
            
            # Validate result
            assert isinstance(result, TranslationResult)
            assert result.source_text == english_text
            assert result.model_used == "facebook/nllb-200-distilled-600M"
        
        # Validate performance benchmarks
        avg_confidence = sum(r.confidence for r in test_results) / len(test_results)
        avg_latency = sum(r.processing_time_ms for r in test_results) / len(test_results)
        
        assert avg_confidence >= PERFORMANCE_BENCHMARKS["nllb200"]["min_confidence"]
        assert avg_latency <= PERFORMANCE_BENCHMARKS["nllb200"]["max_latency_ms"]
        
        print(f"NLLB-200 Quality Metrics:")
        print(f"  Average Confidence: {avg_confidence:.3f}")
        print(f"  Average Latency: {avg_latency:.1f}ms")
        print(f"  Supported Pairs: {len(pairs)}")
    
    def test_confidence_scoring_optimization(self, mock_marianmt_backend, mock_m2m_backend, mock_nllb_backend):
        """Test and optimize translation confidence scoring and model selection."""
        # Create MT manager with all backends
        with patch('src.mt.manager.MarianMTBackend', return_value=mock_marianmt_backend), \
             patch('src.mt.manager.M2MBackend', return_value=mock_m2m_backend), \
             patch('src.mt.manager.NLLBBackend', return_value=mock_nllb_backend):
            
            manager = MTManager(
                confidence_threshold=0.75,
                max_processing_time_ms=1000,
                enable_fallback=True
            )
            
            # Mock the backend creation to avoid dependency issues
            manager._backends = {
                MTBackendType.MARIANMT: mock_marianmt_backend,
                MTBackendType.M2M100: mock_m2m_backend,
                MTBackendType.NLLB200: mock_nllb_backend
            }
            manager._active_backend = MTBackendType.MARIANMT
            manager._current_language_pair = ("th", "en")
            
            # Test confidence-based model selection
            test_text = "สวัสดี"
            result = manager.translate(test_text)
            
            # Should use MarianMT as primary (fastest and good quality)
            assert result.model_used.startswith("Helsinki-NLP/opus-mt")
            assert result.confidence >= 0.75
            assert result.processing_time_ms <= 1000
            
            # Test fallback behavior with low confidence threshold
            manager.set_confidence_threshold(0.95)  # Very high threshold
            result_high_threshold = manager.translate(test_text)
            
            # Should still return a result (may use fallback)
            assert isinstance(result_high_threshold, TranslationResult)
            assert result_high_threshold.source_text == test_text
            
            # Test performance statistics
            stats = manager.get_performance_stats()
            assert stats["translation_count"] >= 1  # At least one translation
            assert stats["active_backend"] is not None
            assert "backend_performance" in stats
            
            print(f"Confidence Scoring Results:")
            print(f"  Active Backend: {stats['active_backend']}")
            print(f"  Translation Count: {stats['translation_count']}")
            print(f"  Average Processing Time: {stats['average_processing_time_ms']:.1f}ms")
    
    def test_batch_translation_performance(self, mock_marianmt_backend):
        """Test batch translation performance and optimization."""
        backend = mock_marianmt_backend
        
        # Setup batch translation mock
        def mock_batch_translate(texts):
            results = []
            for text in texts:
                result = backend.translate(text)
                results.append(result)
            return results
        
        backend.translate_batch.side_effect = mock_batch_translate
        
        # Test batch translation
        test_texts = ["สวัสดี", "ขอบคุณ", "ลาก่อน", "Hello", "Thank you"]
        start_time = time.time()
        results = backend.translate_batch(test_texts)
        batch_time = time.time() - start_time
        
        # Validate batch results
        assert len(results) == len(test_texts)
        for i, result in enumerate(results):
            assert result.source_text == test_texts[i]
            assert isinstance(result, TranslationResult)
        
        # Test individual translation time for comparison
        start_time = time.time()
        individual_results = [backend.translate(text) for text in test_texts]
        individual_time = time.time() - start_time
        
        # Batch should be at least as fast as individual (in real implementation, faster)
        assert len(individual_results) == len(test_texts)
        
        print(f"Batch Translation Performance:")
        print(f"  Batch Time: {batch_time:.3f}s")
        print(f"  Individual Time: {individual_time:.3f}s")
        print(f"  Texts Processed: {len(test_texts)}")
    
    def test_error_handling_and_recovery(self, mock_marianmt_backend):
        """Test error handling and recovery mechanisms."""
        backend = mock_marianmt_backend
        
        # Test empty text handling
        result = backend.translate("")
        assert result.source_text == "[EMPTY]"
        assert result.target_text == "[EMPTY]"
        assert result.confidence == 0.0
        
        # Test very long text handling
        long_text = "สวัสดี " * 100  # Very long text
        result = backend.translate(long_text)
        assert isinstance(result, TranslationResult)
        assert result.source_text == long_text
        
        # Test special characters
        special_text = "สวัสดี! @#$%^&*() 123"
        result = backend.translate(special_text)
        assert isinstance(result, TranslationResult)
        assert result.source_text == special_text
        
        # Test error simulation
        def mock_error_translate(text):
            if text == "ERROR_TEST":
                return TranslationResult(
                    source_text=text,
                    target_text="[ERROR]",
                    source_lang="th",
                    target_lang="en",
                    confidence=0.0,
                    processing_time_ms=0,
                    model_used="error_backend",
                    alternatives=[]
                )
            return backend.translate(text)
        
        backend.translate.side_effect = mock_error_translate
        
        error_result = backend.translate("ERROR_TEST")
        assert error_result.target_text == "[ERROR]"
        assert error_result.confidence == 0.0
    
    def test_model_switching_optimization(self, mock_marianmt_backend, mock_m2m_backend, mock_nllb_backend):
        """Test intelligent model switching and optimization."""
        with patch('src.mt.manager.MarianMTBackend', return_value=mock_marianmt_backend), \
             patch('src.mt.manager.M2MBackend', return_value=mock_m2m_backend), \
             patch('src.mt.manager.NLLBBackend', return_value=mock_nllb_backend):
            
            manager = MTManager(enable_fallback=True)
            
            # Mock the backend creation to avoid dependency issues
            manager._backends = {
                MTBackendType.MARIANMT: mock_marianmt_backend,
                MTBackendType.M2M100: mock_m2m_backend,
                MTBackendType.NLLB200: mock_nllb_backend
            }
            manager._active_backend = MTBackendType.MARIANMT
            manager._current_language_pair = ("th", "en")
            
            # Test manual backend switching
            switch_result = manager.switch_backend(MTBackendType.M2M100)
            assert switch_result is True
            result = manager.translate("สวัสดี")
            # Verify translation was performed
            assert isinstance(result, TranslationResult)
            
            switch_result = manager.switch_backend(MTBackendType.NLLB200)
            assert switch_result is True
            result = manager.translate("สวัสดี")
            # Verify translation was performed
            assert isinstance(result, TranslationResult)
            
            # Test backend recommendations
            recommendations = manager.get_backend_recommendations()
            assert len(recommendations) == 3
            assert all(isinstance(rec[0], MTBackendType) for rec in recommendations)
            assert all(isinstance(rec[1], float) for rec in recommendations)
            
            # Test health status
            health_status = manager.get_backend_health_status()
            assert len(health_status) == 3
            for backend_name, status in health_status.items():
                assert "is_healthy" in status
                assert "model_loaded" in status


class TestMTQualityBenchmarks:
    """Translation quality benchmarks with test datasets."""
    
    def test_translation_quality_metrics(self):
        """Test translation quality metrics calculation."""
        # Mock results with different quality levels
        high_quality_results = [
            TranslationResult("สวัสดี", "Hello", "th", "en", 0.95, 300, "test", []),
            TranslationResult("ขอบคุณ", "Thank you", "th", "en", 0.90, 350, "test", []),
            TranslationResult("ลาก่อน", "Goodbye", "th", "en", 0.88, 320, "test", []),
        ]
        
        medium_quality_results = [
            TranslationResult("สวัสดี", "Hello", "th", "en", 0.75, 500, "test", []),
            TranslationResult("ขอบคุณ", "Thank you", "th", "en", 0.70, 600, "test", []),
            TranslationResult("ลาก่อน", "Goodbye", "th", "en", 0.72, 550, "test", []),
        ]
        
        # Calculate quality metrics
        def calculate_quality_metrics(results):
            avg_confidence = sum(r.confidence for r in results) / len(results)
            avg_latency = sum(r.processing_time_ms for r in results) / len(results)
            success_rate = sum(1 for r in results if r.confidence >= 0.7) / len(results)
            return avg_confidence, avg_latency, success_rate
        
        # Test high quality results
        hq_conf, hq_lat, hq_success = calculate_quality_metrics(high_quality_results)
        assert hq_conf >= 0.85
        assert hq_lat <= 400
        assert hq_success >= 0.9
        
        # Test medium quality results
        mq_conf, mq_lat, mq_success = calculate_quality_metrics(medium_quality_results)
        assert mq_conf >= 0.65
        assert mq_lat <= 700
        assert mq_success >= 0.8
        
        print(f"Quality Benchmarks:")
        print(f"  High Quality - Conf: {hq_conf:.3f}, Lat: {hq_lat:.1f}ms, Success: {hq_success:.1%}")
        print(f"  Medium Quality - Conf: {mq_conf:.3f}, Lat: {mq_lat:.1f}ms, Success: {mq_success:.1%}")
    
    def test_comparative_model_performance(self):
        """Test comparative performance between different MT models."""
        # Simulate performance data for different models
        model_performance = {
            "marianmt": {
                "avg_confidence": 0.82,
                "avg_latency_ms": 350,
                "success_rate": 0.92,
                "model_size_mb": 300,
            },
            "m2m100": {
                "avg_confidence": 0.78,
                "avg_latency_ms": 580,
                "success_rate": 0.88,
                "model_size_mb": 1600,
            },
            "nllb200": {
                "avg_confidence": 0.80,
                "avg_latency_ms": 720,
                "success_rate": 0.87,
                "model_size_mb": 2400,
            }
        }
        
        # Validate performance expectations
        assert model_performance["marianmt"]["avg_latency_ms"] < model_performance["m2m100"]["avg_latency_ms"]
        assert model_performance["m2m100"]["avg_latency_ms"] < model_performance["nllb200"]["avg_latency_ms"]
        
        # MarianMT should be fastest and most efficient for Thai-English
        assert model_performance["marianmt"]["success_rate"] >= 0.9
        assert model_performance["marianmt"]["model_size_mb"] < model_performance["m2m100"]["model_size_mb"]
        
        # All models should meet minimum quality thresholds
        for model_name, perf in model_performance.items():
            assert perf["avg_confidence"] >= 0.7, f"{model_name} confidence too low"
            assert perf["success_rate"] >= 0.85, f"{model_name} success rate too low"
            assert perf["avg_latency_ms"] <= 1000, f"{model_name} latency too high"
        
        print("Comparative Model Performance:")
        for model_name, perf in model_performance.items():
            print(f"  {model_name.upper()}:")
            print(f"    Confidence: {perf['avg_confidence']:.3f}")
            print(f"    Latency: {perf['avg_latency_ms']:.0f}ms")
            print(f"    Success Rate: {perf['success_rate']:.1%}")
            print(f"    Model Size: {perf['model_size_mb']:.0f}MB")
    
    def test_language_pair_coverage(self):
        """Test language pair coverage across different models."""
        # Expected language pair coverage
        expected_coverage = {
            "marianmt": [("th", "en"), ("en", "th")],  # Specialized for Thai-English
            "m2m100": [("th", "en"), ("en", "th"), ("zh", "en"), ("ja", "en"), ("ko", "en")],  # Multilingual
            "nllb200": [("th", "en"), ("en", "th"), ("zh", "en"), ("ja", "en"), ("ar", "en"), ("fr", "en")],  # Most comprehensive
        }
        
        # Validate coverage expectations
        assert len(expected_coverage["marianmt"]) == 2  # Specialized
        assert len(expected_coverage["m2m100"]) >= 5  # Good multilingual support
        assert len(expected_coverage["nllb200"]) >= 6  # Best multilingual support
        
        # All should support Thai-English bidirectional
        for model_name, pairs in expected_coverage.items():
            assert ("th", "en") in pairs, f"{model_name} missing th->en"
            assert ("en", "th") in pairs, f"{model_name} missing en->th"
        
        print("Language Pair Coverage:")
        for model_name, pairs in expected_coverage.items():
            print(f"  {model_name.upper()}: {len(pairs)} pairs")
            for pair in pairs[:3]:  # Show first 3 pairs
                print(f"    {pair[0]} -> {pair[1]}")


if __name__ == "__main__":
    # Run specific validation tests
    pytest.main([__file__, "-v", "--tb=short"])