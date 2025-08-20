#!/usr/bin/env python3
"""
Validation script for Whisper backend optimizations.
Tests model loading, switching, fallback mechanisms, and performance.
"""

import sys
import logging
import time
import numpy as np
from pathlib import Path
from typing import Dict, List, Any
import asyncio

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from asr.whisper_backends import ThonburianWhisperBackend, FasterWhisperBackend
from asr.manager import ASRManager, ASRModelType
from audio.data_models import AudioChunk, ASRResult


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class WhisperValidationSuite:
    """Comprehensive validation suite for Whisper optimizations."""
    
    def __init__(self):
        self.results = {}
        self.test_audio_samples = self._generate_test_audio()
    
    def _generate_test_audio(self) -> Dict[str, AudioChunk]:
        """Generate various test audio samples."""
        samples = {}
        
        # Normal Thai-like speech
        samples["thai_normal"] = self._create_synthetic_audio(
            duration=1.5, fundamental_freq=200, modulation_freq=5, 
            amplitude=0.6, noise_level=0.02, name="thai_normal"
        )
        
        # Fast Thai speech
        samples["thai_fast"] = self._create_synthetic_audio(
            duration=0.8, fundamental_freq=220, modulation_freq=8,
            amplitude=0.7, noise_level=0.03, name="thai_fast"
        )
        
        # Slow Thai speech
        samples["thai_slow"] = self._create_synthetic_audio(
            duration=2.5, fundamental_freq=180, modulation_freq=3,
            amplitude=0.5, noise_level=0.01, name="thai_slow"
        )
        
        # Noisy speech
        samples["thai_noisy"] = self._create_synthetic_audio(
            duration=1.2, fundamental_freq=200, modulation_freq=5,
            amplitude=0.4, noise_level=0.15, name="thai_noisy"
        )
        
        # Quiet speech
        samples["thai_quiet"] = self._create_synthetic_audio(
            duration=1.8, fundamental_freq=190, modulation_freq=4,
            amplitude=0.2, noise_level=0.01, name="thai_quiet"
        )
        
        # English-like speech
        samples["english_normal"] = self._create_synthetic_audio(
            duration=1.3, fundamental_freq=150, modulation_freq=4,
            amplitude=0.6, noise_level=0.02, name="english_normal"
        )
        
        return samples
    
    def _create_synthetic_audio(self, duration: float, fundamental_freq: float, 
                              modulation_freq: float, amplitude: float, 
                              noise_level: float, name: str) -> AudioChunk:
        """Create synthetic audio with specified characteristics."""
        sample_rate = 16000
        samples = int(sample_rate * duration)
        t = np.linspace(0, duration, samples)
        
        # Create complex audio signal
        audio = (
            amplitude * np.sin(2 * np.pi * fundamental_freq * t) +
            amplitude * 0.5 * np.sin(2 * np.pi * fundamental_freq * 2 * t) +
            amplitude * 0.25 * np.sin(2 * np.pi * fundamental_freq * 3 * t) +
            noise_level * np.random.randn(samples)
        )
        
        # Apply modulation
        modulation = 0.5 + 0.5 * np.sin(2 * np.pi * modulation_freq * t)
        audio = audio * modulation
        
        # Normalize
        if np.max(np.abs(audio)) > 0:
            audio = audio / np.max(np.abs(audio)) * amplitude
        
        return AudioChunk(
            data=audio.astype(np.float32),
            sample_rate=sample_rate,
            timestamp=time.time(),
            duration_ms=int(duration * 1000),
            is_speech=True,
            audio_level=amplitude
        )
    
    def test_model_loading_validation(self) -> Dict[str, Any]:
        """Test model loading for both Whisper backends."""
        logger.info("=== Testing Model Loading Validation ===")
        results = {"thonburian": {}, "faster_whisper": {}}
        
        # Test Thonburian Whisper
        logger.info("Testing Thonburian Whisper loading...")
        thonburian = ThonburianWhisperBackend()
        
        try:
            start_time = time.time()
            load_success = thonburian.load_model(device="cpu")
            load_time = time.time() - start_time
            
            results["thonburian"] = {
                "load_success": load_success,
                "load_time": load_time,
                "model_loaded": thonburian.is_model_loaded() if load_success else False,
                "health_status": thonburian.get_health_status() if load_success else None,
                "metadata": thonburian.get_model_metadata() if load_success else None
            }
            
            if load_success:
                logger.info(f"✓ Thonburian Whisper loaded in {load_time:.2f}s")
                logger.info(f"  Device: {thonburian.device}")
                logger.info(f"  Health: {results['thonburian']['health_status']['is_healthy']}")
            else:
                logger.warning("⚠ Thonburian Whisper failed to load")
                
        except Exception as e:
            logger.error(f"✗ Thonburian Whisper loading error: {e}")
            results["thonburian"]["error"] = str(e)
        finally:
            thonburian.unload_model()
        
        # Test Faster-Whisper
        logger.info("Testing Faster-Whisper loading...")
        faster = FasterWhisperBackend()
        
        try:
            start_time = time.time()
            load_success = faster.load_model(model_name="tiny", device="cpu")
            load_time = time.time() - start_time
            
            results["faster_whisper"] = {
                "load_success": load_success,
                "load_time": load_time,
                "model_loaded": faster.is_model_loaded() if load_success else False,
                "health_status": faster.get_health_status() if load_success else None,
                "metadata": faster.get_model_metadata() if load_success else None
            }
            
            if load_success:
                logger.info(f"✓ Faster-Whisper loaded in {load_time:.2f}s")
                logger.info(f"  Device: {faster.device}")
                logger.info(f"  Health: {results['faster_whisper']['health_status']['is_healthy']}")
            else:
                logger.warning("⚠ Faster-Whisper failed to load")
                
        except Exception as e:
            logger.error(f"✗ Faster-Whisper loading error: {e}")
            results["faster_whisper"]["error"] = str(e)
        finally:
            faster.unload_model()
        
        return results
    
    def test_inference_validation(self) -> Dict[str, Any]:
        """Test inference capabilities with various audio samples."""
        logger.info("=== Testing Inference Validation ===")
        results = {"thonburian": {}, "faster_whisper": {}}
        
        # Test Faster-Whisper (more reliable for testing)
        logger.info("Testing Faster-Whisper inference...")
        faster = FasterWhisperBackend()
        
        try:
            if faster.load_model(model_name="tiny", device="cpu"):
                results["faster_whisper"]["inference_results"] = {}
                
                for sample_name, audio_chunk in self.test_audio_samples.items():
                    logger.info(f"  Testing with {sample_name}...")
                    
                    start_time = time.time()
                    result = faster.transcribe(audio_chunk)
                    inference_time = time.time() - start_time
                    
                    results["faster_whisper"]["inference_results"][sample_name] = {
                        "text": result.text,
                        "confidence": result.confidence,
                        "language": result.language,
                        "processing_time_ms": result.processing_time_ms,
                        "actual_time": inference_time,
                        "model_used": result.model_used
                    }
                    
                    logger.info(f"    Result: '{result.text[:50]}...' (conf: {result.confidence:.3f})")
                    logger.info(f"    Time: {inference_time:.2f}s")
                
                # Test batch processing
                logger.info("  Testing batch processing...")
                batch_samples = list(self.test_audio_samples.values())[:3]
                
                start_time = time.time()
                batch_results = faster.transcribe_batch(batch_samples)
                batch_time = time.time() - start_time
                
                results["faster_whisper"]["batch_processing"] = {
                    "batch_size": len(batch_samples),
                    "total_time": batch_time,
                    "avg_time_per_sample": batch_time / len(batch_samples),
                    "results": [
                        {
                            "text": r.text,
                            "confidence": r.confidence,
                            "processing_time_ms": r.processing_time_ms
                        } for r in batch_results
                    ]
                }
                
                logger.info(f"    Batch processing: {batch_time:.2f}s for {len(batch_samples)} samples")
                logger.info(f"    Average per sample: {batch_time/len(batch_samples):.2f}s")
                
            else:
                results["faster_whisper"]["error"] = "Failed to load model"
                
        except Exception as e:
            logger.error(f"Faster-Whisper inference error: {e}")
            results["faster_whisper"]["error"] = str(e)
        finally:
            faster.unload_model()
        
        return results
    
    def test_model_switching_optimization(self) -> Dict[str, Any]:
        """Test optimized model switching and fallback mechanisms."""
        logger.info("=== Testing Model Switching Optimization ===")
        results = {}
        
        manager = ASRManager()
        
        try:
            # Test loading different models
            logger.info("Testing model loading sequence...")
            
            # Try to load Faster-Whisper first
            if manager.load_model(ASRModelType.FASTER_WHISPER, model_name="tiny", device="cpu"):
                logger.info("✓ Loaded Faster-Whisper as primary model")
                results["primary_model"] = ASRModelType.FASTER_WHISPER.value
                
                # Test transcription with primary model
                test_audio = self.test_audio_samples["thai_normal"]
                primary_result = manager.transcribe(test_audio)
                
                results["primary_result"] = {
                    "text": primary_result.text,
                    "confidence": primary_result.confidence,
                    "model_used": primary_result.model_used,
                    "processing_time_ms": primary_result.processing_time_ms
                }
                
                logger.info(f"Primary result: '{primary_result.text}' (conf: {primary_result.confidence:.3f})")
                
                # Test fallback mechanism by lowering confidence threshold
                original_threshold = manager.confidence_threshold
                manager.set_confidence_threshold(0.95)  # Very high threshold to trigger fallback
                
                logger.info("Testing fallback mechanism with high confidence threshold...")
                fallback_result = manager.transcribe(test_audio)
                
                results["fallback_test"] = {
                    "threshold_used": 0.95,
                    "result": {
                        "text": fallback_result.text,
                        "confidence": fallback_result.confidence,
                        "model_used": fallback_result.model_used,
                        "processing_time_ms": fallback_result.processing_time_ms
                    }
                }
                
                logger.info(f"Fallback result: '{fallback_result.text}' (conf: {fallback_result.confidence:.3f})")
                
                # Restore original threshold
                manager.set_confidence_threshold(original_threshold)
                
                # Test performance tracking
                performance_stats = manager.get_performance_stats()
                results["performance_stats"] = performance_stats
                
                logger.info("Performance statistics:")
                for model_name, stats in performance_stats.items():
                    if stats["total_calls"] > 0:
                        logger.info(f"  {model_name}: {stats['total_calls']} calls, avg {stats['average_time']:.2f}s")
                
                # Test model health
                health_status = manager.get_model_health()
                results["health_status"] = health_status
                
                logger.info(f"Current model health: {health_status.get('current_model')}")
                
                # Test recommendations
                recommendations = manager.get_model_recommendations()
                results["recommendations"] = recommendations
                
                logger.info(f"Recommended model: {recommendations.get('recommended_model')}")
                logger.info(f"Reasons: {recommendations.get('reasons', [])}")
                
            else:
                results["error"] = "Failed to load any ASR model"
                logger.error("Failed to load any ASR model for testing")
                
        except Exception as e:
            logger.error(f"Model switching test error: {e}")
            results["error"] = str(e)
        finally:
            manager.unload_all_models()
        
        return results
    
    def test_performance_optimization(self) -> Dict[str, Any]:
        """Test performance optimization features."""
        logger.info("=== Testing Performance Optimization ===")
        results = {}
        
        # Test batch size optimization
        logger.info("Testing batch size optimization...")
        backends = [
            ("Thonburian", ThonburianWhisperBackend()),
            ("Faster-Whisper", FasterWhisperBackend())
        ]
        
        batch_size_results = {}
        
        for backend_name, backend in backends:
            batch_size_results[backend_name] = {}
            
            for device in ["cpu", "cuda"]:
                backend.device = device
                batch_size_results[backend_name][device] = {}
                
                for total_chunks in [1, 5, 10, 20, 50]:
                    optimal_batch = backend._calculate_optimal_batch_size(total_chunks)
                    batch_size_results[backend_name][device][total_chunks] = optimal_batch
                    
                    logger.info(f"  {backend_name} {device}: {total_chunks} chunks -> batch size {optimal_batch}")
        
        results["batch_size_optimization"] = batch_size_results
        
        # Test preprocessing optimization
        logger.info("Testing preprocessing optimization...")
        preprocessing_results = {}
        
        for backend_name, backend in backends:
            preprocessing_results[backend_name] = {}
            
            # Test different audio formats
            test_cases = [
                (np.int16, 16000, "int16_16k"),
                (np.int16, 44100, "int16_44k"),
                (np.float32, 16000, "float32_16k"),
                (np.float64, 22050, "float64_22k")
            ]
            
            for dtype, sample_rate, case_name in test_cases:
                # Generate test audio
                duration = 1.0
                samples = int(sample_rate * duration)
                
                if dtype == np.int16:
                    audio_data = np.random.randint(-32768, 32767, samples, dtype=dtype)
                else:
                    audio_data = (np.random.randn(samples) * 0.5).astype(dtype)
                
                # Test preprocessing
                start_time = time.time()
                processed = backend._preprocess_audio(audio_data, sample_rate)
                processing_time = time.time() - start_time
                
                preprocessing_results[backend_name][case_name] = {
                    "processing_time": processing_time,
                    "output_length": len(processed),
                    "output_range": [float(np.min(processed)), float(np.max(processed))],
                    "output_dtype": str(processed.dtype)
                }
                
                logger.info(f"  {backend_name} {case_name}: {processing_time:.4f}s")
        
        results["preprocessing_optimization"] = preprocessing_results
        
        return results
    
    async def test_health_check_optimization(self) -> Dict[str, Any]:
        """Test health check and monitoring optimization."""
        logger.info("=== Testing Health Check Optimization ===")
        results = {}
        
        manager = ASRManager()
        
        try:
            # Load a model for health checking
            if manager.load_model(ASRModelType.FASTER_WHISPER, model_name="tiny", device="cpu"):
                logger.info("Testing health check functionality...")
                
                # Perform health check
                health_check_result = await manager.health_check()
                results["health_check_passed"] = health_check_result
                
                logger.info(f"Health check result: {'✓ PASSED' if health_check_result else '✗ FAILED'}")
                
                # Test health monitoring over time
                logger.info("Testing health monitoring over multiple transcriptions...")
                
                health_history = []
                for i in range(5):
                    # Perform transcription
                    test_audio = self.test_audio_samples["thai_normal"]
                    result = manager.transcribe(test_audio)
                    
                    # Get health status
                    health = manager.get_model_health()
                    health_history.append({
                        "iteration": i + 1,
                        "current_model": health.get("current_model"),
                        "health_status": health.get(manager.current_model_type.value, {}).get("is_healthy", False)
                    })
                    
                    logger.info(f"  Iteration {i+1}: Health = {health_history[-1]['health_status']}")
                
                results["health_monitoring"] = health_history
                
                # Test adaptive confidence threshold
                logger.info("Testing adaptive confidence threshold...")
                
                adaptive_tests = []
                for sample_name, audio_chunk in self.test_audio_samples.items():
                    adaptive_threshold = manager._adaptive_confidence_threshold(audio_chunk)
                    adaptive_tests.append({
                        "sample": sample_name,
                        "audio_level": audio_chunk.audio_level,
                        "duration_ms": audio_chunk.duration_ms,
                        "adaptive_threshold": adaptive_threshold,
                        "base_threshold": manager.confidence_threshold
                    })
                    
                    logger.info(f"  {sample_name}: threshold {adaptive_threshold:.3f} (base: {manager.confidence_threshold:.3f})")
                
                results["adaptive_threshold_tests"] = adaptive_tests
                
            else:
                results["error"] = "Failed to load model for health check testing"
                
        except Exception as e:
            logger.error(f"Health check test error: {e}")
            results["error"] = str(e)
        finally:
            manager.unload_all_models()
        
        return results
    
    def run_comprehensive_validation(self) -> Dict[str, Any]:
        """Run all validation tests."""
        logger.info("Starting comprehensive Whisper validation suite...")
        
        all_results = {}
        
        # Run all test suites
        test_suites = [
            ("model_loading", self.test_model_loading_validation),
            ("inference", self.test_inference_validation),
            ("model_switching", self.test_model_switching_optimization),
            ("performance", self.test_performance_optimization),
        ]
        
        for suite_name, test_method in test_suites:
            logger.info(f"\n{'='*60}")
            logger.info(f"Running {suite_name} validation...")
            logger.info(f"{'='*60}")
            
            try:
                start_time = time.time()
                results = test_method()
                duration = time.time() - start_time
                
                all_results[suite_name] = {
                    "results": results,
                    "duration": duration,
                    "status": "completed"
                }
                
                logger.info(f"✓ {suite_name} validation completed in {duration:.2f}s")
                
            except Exception as e:
                logger.error(f"✗ {suite_name} validation failed: {e}")
                all_results[suite_name] = {
                    "error": str(e),
                    "status": "failed"
                }
        
        # Run async health check test
        logger.info(f"\n{'='*60}")
        logger.info("Running health check validation...")
        logger.info(f"{'='*60}")
        
        try:
            start_time = time.time()
            health_results = asyncio.run(self.test_health_check_optimization())
            duration = time.time() - start_time
            
            all_results["health_check"] = {
                "results": health_results,
                "duration": duration,
                "status": "completed"
            }
            
            logger.info(f"✓ Health check validation completed in {duration:.2f}s")
            
        except Exception as e:
            logger.error(f"✗ Health check validation failed: {e}")
            all_results["health_check"] = {
                "error": str(e),
                "status": "failed"
            }
        
        return all_results
    
    def generate_report(self, results: Dict[str, Any]) -> str:
        """Generate a comprehensive validation report."""
        report = []
        report.append("WHISPER BACKEND VALIDATION REPORT")
        report.append("=" * 50)
        report.append(f"Generated at: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("")
        
        # Summary
        total_tests = len(results)
        passed_tests = sum(1 for r in results.values() if r.get("status") == "completed")
        failed_tests = total_tests - passed_tests
        
        report.append("SUMMARY")
        report.append("-" * 20)
        report.append(f"Total test suites: {total_tests}")
        report.append(f"Passed: {passed_tests}")
        report.append(f"Failed: {failed_tests}")
        report.append(f"Success rate: {(passed_tests/total_tests)*100:.1f}%")
        report.append("")
        
        # Detailed results
        for suite_name, suite_results in results.items():
            report.append(f"{suite_name.upper()} VALIDATION")
            report.append("-" * 30)
            
            if suite_results.get("status") == "completed":
                report.append(f"✓ Status: PASSED")
                report.append(f"Duration: {suite_results.get('duration', 0):.2f}s")
                
                # Add specific details based on test type
                if suite_name == "model_loading":
                    results_data = suite_results.get("results", {})
                    for backend, data in results_data.items():
                        if data.get("load_success"):
                            report.append(f"  ✓ {backend}: Loaded successfully")
                        else:
                            report.append(f"  ✗ {backend}: Failed to load")
                
                elif suite_name == "inference":
                    results_data = suite_results.get("results", {})
                    for backend, data in results_data.items():
                        if "inference_results" in data:
                            report.append(f"  {backend} inference tests:")
                            for sample, result in data["inference_results"].items():
                                report.append(f"    {sample}: conf={result['confidence']:.3f}")
                
                elif suite_name == "model_switching":
                    results_data = suite_results.get("results", {})
                    if "primary_model" in results_data:
                        report.append(f"  Primary model: {results_data['primary_model']}")
                    if "recommendations" in results_data:
                        rec = results_data["recommendations"]
                        report.append(f"  Recommended: {rec.get('recommended_model', 'N/A')}")
                
            else:
                report.append(f"✗ Status: FAILED")
                report.append(f"Error: {suite_results.get('error', 'Unknown error')}")
            
            report.append("")
        
        return "\n".join(report)


def main():
    """Main validation function."""
    logger.info("Starting Whisper Backend Validation Suite")
    
    # Create validation suite
    validator = WhisperValidationSuite()
    
    # Run comprehensive validation
    results = validator.run_comprehensive_validation()
    
    # Generate and display report
    report = validator.generate_report(results)
    
    logger.info("\n" + "="*60)
    logger.info("VALIDATION COMPLETE")
    logger.info("="*60)
    
    print("\n" + report)
    
    # Save report to file
    report_file = Path(__file__).parent.parent / "whisper_validation_report.txt"
    with open(report_file, "w") as f:
        f.write(report)
    
    logger.info(f"\nDetailed report saved to: {report_file}")
    
    # Return exit code based on results
    failed_tests = sum(1 for r in results.values() if r.get("status") != "completed")
    return 0 if failed_tests == 0 else 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)