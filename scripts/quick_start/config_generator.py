"""
Configuration Generator for Quick Start Deployment

Generates optimized Mako configurations based on system hardware and user preferences.
"""

import os
import json
import yaml
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable
from pathlib import Path

from .system_detector import SystemInfo, HardwareInfo, ResourceInfo
from .environment_setup import DirectoryStructure
from .dependency_installer import InstallationProgress


@dataclass
class ConfigTemplate:
    """Configuration template with metadata"""
    name: str
    description: str
    config_data: Dict[str, Any]
    hardware_requirements: Dict[str, Any] = field(default_factory=dict)
    recommended_for: List[str] = field(default_factory=list)


@dataclass
class ConfigGenerationOptions:
    """Options for configuration generation"""
    template_type: str = "auto"  # auto, minimal, standard, gpu, low_resource
    enable_gpu: Optional[bool] = None  # Auto-detect if None
    memory_limit_gb: Optional[float] = None  # Auto-calculate if None
    enable_monitoring: bool = True
    log_level: str = "INFO"
    cache_size_gb: Optional[float] = None  # Auto-calculate if None
    custom_paths: Optional[Dict[str, str]] = None
    language_pair: tuple = ("th", "en")
    enable_fallbacks: bool = True
    performance_mode: str = "balanced"  # minimal, balanced, performance


class ConfigGenerationError(Exception):
    """Exception raised during configuration generation"""
    pass


class QuickConfigGenerator:
    """Generates optimized configurations for Mako quick start"""
    
    def __init__(self, 
                 system_info: SystemInfo,
                 progress_callback: Optional[Callable[[InstallationProgress], None]] = None):
        self.system_info = system_info
        self.progress_callback = progress_callback
        self.templates = self._initialize_templates()
    
    def generate_config(self, 
                       directory_structure: DirectoryStructure,
                       options: Optional[ConfigGenerationOptions] = None) -> Dict[str, Any]:
        """Generate optimized configuration"""
        if options is None:
            options = ConfigGenerationOptions()
        
        try:
            self._report_progress("Generating configuration", 0, 4)
            
            # Select appropriate template
            template = self._select_template(options)
            self._report_progress("Template selected", 1, 4)
            
            # Apply hardware optimizations
            config = self._optimize_for_hardware(template.config_data.copy(), options)
            self._report_progress("Hardware optimization applied", 2, 4)
            
            # Configure paths
            config = self._configure_paths(config, directory_structure, options)
            self._report_progress("Paths configured", 3, 4)
            
            # Validate configuration
            if not self._validate_config(config):
                raise ConfigGenerationError("Generated configuration failed validation")
            
            self._report_progress("Configuration generated", 4, 4)
            return config
            
        except Exception as e:
            raise ConfigGenerationError(f"Configuration generation failed: {str(e)}")
    
    def write_config(self, 
                    config: Dict[str, Any], 
                    config_path: str,
                    format: str = "yaml") -> bool:
        """Write configuration to file"""
        try:
            config_file = Path(config_path)
            config_file.parent.mkdir(parents=True, exist_ok=True)
            
            if format.lower() == "yaml":
                with open(config_file, 'w') as f:
                    yaml.dump(config, f, default_flow_style=False, indent=2)
            else:
                with open(config_file, 'w') as f:
                    json.dump(config, f, indent=2)
            
            return True
            
        except Exception:
            return False
    
    def get_available_templates(self) -> List[ConfigTemplate]:
        """Get list of available configuration templates"""
        return list(self.templates.values())
    
    def get_recommended_template(self, options: Optional[ConfigGenerationOptions] = None) -> ConfigTemplate:
        """Get recommended template based on system and options"""
        if options is None:
            options = ConfigGenerationOptions()
        
        return self._select_template(options)
    
    def _initialize_templates(self) -> Dict[str, ConfigTemplate]:
        """Initialize configuration templates"""
        templates = {}
        
        # Minimal template
        templates["minimal"] = ConfigTemplate(
            name="minimal",
            description="Minimal configuration for basic functionality",
            config_data=self._create_minimal_template(),
            hardware_requirements={
                "min_memory_gb": 2.0,
                "min_cpu_cores": 2,
                "gpu_required": False
            },
            recommended_for=["low_resource", "testing", "development"]
        )
        
        # Standard template
        templates["standard"] = ConfigTemplate(
            name="standard",
            description="Standard configuration for typical usage",
            config_data=self._create_standard_template(),
            hardware_requirements={
                "min_memory_gb": 4.0,
                "min_cpu_cores": 4,
                "gpu_required": False
            },
            recommended_for=["general_use", "production"]
        )
        
        # GPU template
        templates["gpu"] = ConfigTemplate(
            name="gpu",
            description="GPU-optimized configuration for high performance",
            config_data=self._create_gpu_template(),
            hardware_requirements={
                "min_memory_gb": 8.0,
                "min_cpu_cores": 4,
                "gpu_required": True,
                "min_gpu_memory_gb": 4.0
            },
            recommended_for=["high_performance", "production", "gpu_available"]
        )
        
        # Low resource template
        templates["low_resource"] = ConfigTemplate(
            name="low_resource",
            description="Optimized for systems with limited resources",
            config_data=self._create_low_resource_template(),
            hardware_requirements={
                "min_memory_gb": 1.0,
                "min_cpu_cores": 1,
                "gpu_required": False
            },
            recommended_for=["constrained_systems", "embedded", "minimal_hardware"]
        )
        
        return templates
    
    def _create_minimal_template(self) -> Dict[str, Any]:
        """Create minimal configuration template"""
        return {
            "audio": {
                "sample_rate": 16000,
                "channels": 1,
                "bit_depth": 16,
                "buffer_size": 2048,
                "device_id": None,
                "input_gain": 1.0,
                "noise_reduction": False,
                "auto_gain_control": False,
                "echo_cancellation": False
            },
            "asr": {
                "primary_model": "pythaiASR",
                "fallback_models": [],
                "device_preference": "cpu",
                "confidence_threshold": 0.6,
                "timeout_ms": 2000,
                "sample_rate": 16000,
                "chunk_duration_ms": 1000,
                "enable_vad": True,
                "vad_threshold": 0.5
            },
            "mt": {
                "primary_model": "marianmt_opus",
                "fallback_models": [],
                "device_preference": "cpu",
                "confidence_threshold": 0.7,
                "timeout_ms": 1000,
                "enable_alternatives": False,
                "max_alternatives": 1,
                "batch_size": 1
            },
            "gui": {
                "theme": "light",
                "font_size": 10,
                "window_width": 600,
                "window_height": 400,
                "always_on_top": False,
                "minimize_to_tray": False,
                "show_confidence_scores": False,
                "show_processing_time": False,
                "auto_scroll_history": True,
                "max_history_items": 50,
                "enable_fallback": True,
                "headless_mode": False,
                "diagnostic_mode": False,
                "platform_detection_timeout": 3.0,
                "initialization_retries": 2,
                "enable_platform_logging": False,
                "platform_log_level": "WARNING"
            },
            "system": {
                "max_memory_usage_gb": 2,
                "max_gpu_temperature": 75,
                "processing_timeout_ms": 3000,
                "enable_gpu_acceleration": False,
                "thread_pool_size": 2,
                "model_cache_size_gb": 1,
                "enable_performance_monitoring": False,
                "garbage_collection_interval": 600
            },
            "logging": {
                "log_level": "WARNING",
                "enable_file_logging": False,
                "enable_console_logging": True,
                "enable_performance_logging": False,
                "max_log_file_size_mb": 5,
                "max_log_files": 2,
                "log_format": "simple"
            },
            "model": {
                "auto_download_models": True,
                "verify_model_integrity": False,
                "enable_model_updates": False,
                "compression_enabled": True,
                "cleanup_old_models": True
            },
            "language": {
                "default_source_language": "th",
                "default_target_language": "en",
                "supported_pairs": [["th", "en"]],
                "auto_detect_language": False,
                "language_detection_threshold": 0.8
            },
            "monitoring": {
                "enabled": False,
                "collection_interval_seconds": 10.0,
                "max_metrics_in_memory": 1000,
                "enable_performance_monitoring": False,
                "enable_system_monitoring": False,
                "enable_health_monitoring": False,
                "auto_export_interval_hours": 24,
                "max_log_files": 2
            },
            "version": "0.1.0",
            "config_version": "1.0"
        }
    
    def _create_standard_template(self) -> Dict[str, Any]:
        """Create standard configuration template"""
        return {
            "audio": {
                "sample_rate": 16000,
                "channels": 1,
                "bit_depth": 16,
                "buffer_size": 4096,
                "device_id": None,
                "input_gain": 1.0,
                "noise_reduction": True,
                "auto_gain_control": True,
                "echo_cancellation": False
            },
            "asr": {
                "primary_model": "pythaiASR",
                "fallback_models": ["thonburian_whisper"],
                "device_preference": "auto",
                "confidence_threshold": 0.7,
                "timeout_ms": 1500,
                "sample_rate": 16000,
                "chunk_duration_ms": 1000,
                "enable_vad": True,
                "vad_threshold": 0.5
            },
            "mt": {
                "primary_model": "marianmt_opus",
                "fallback_models": ["m2m_100"],
                "device_preference": "auto",
                "confidence_threshold": 0.8,
                "timeout_ms": 500,
                "enable_alternatives": True,
                "max_alternatives": 2,
                "batch_size": 1
            },
            "gui": {
                "theme": "light",
                "font_size": 12,
                "window_width": 800,
                "window_height": 600,
                "always_on_top": False,
                "minimize_to_tray": True,
                "show_confidence_scores": True,
                "show_processing_time": False,
                "auto_scroll_history": True,
                "max_history_items": 100,
                "enable_fallback": True,
                "headless_mode": False,
                "diagnostic_mode": False,
                "platform_detection_timeout": 5.0,
                "initialization_retries": 3,
                "enable_platform_logging": True,
                "platform_log_level": "INFO"
            },
            "system": {
                "max_memory_usage_gb": 4,
                "max_gpu_temperature": 75,
                "processing_timeout_ms": 2000,
                "enable_gpu_acceleration": True,
                "thread_pool_size": 4,
                "model_cache_size_gb": 2,
                "enable_performance_monitoring": True,
                "garbage_collection_interval": 300
            },
            "logging": {
                "log_level": "INFO",
                "enable_file_logging": True,
                "enable_console_logging": True,
                "enable_performance_logging": True,
                "max_log_file_size_mb": 10,
                "max_log_files": 5,
                "log_format": "detailed"
            },
            "model": {
                "auto_download_models": True,
                "verify_model_integrity": True,
                "enable_model_updates": True,
                "compression_enabled": True,
                "cleanup_old_models": True
            },
            "language": {
                "default_source_language": "th",
                "default_target_language": "en",
                "supported_pairs": [["th", "en"], ["en", "th"]],
                "auto_detect_language": False,
                "language_detection_threshold": 0.8
            },
            "monitoring": {
                "enabled": True,
                "collection_interval_seconds": 5.0,
                "max_metrics_in_memory": 5000,
                "enable_performance_monitoring": True,
                "enable_system_monitoring": True,
                "enable_health_monitoring": True,
                "auto_export_interval_hours": 1,
                "max_log_files": 5
            },
            "version": "0.1.0",
            "config_version": "1.0"
        }
    
    def _create_gpu_template(self) -> Dict[str, Any]:
        """Create GPU-optimized configuration template"""
        config = self._create_standard_template()
        
        # GPU-specific optimizations
        config["asr"]["device_preference"] = "cuda"
        config["asr"]["primary_model"] = "faster_whisper"
        config["asr"]["fallback_models"] = ["pythaiASR", "thonburian_whisper"]
        
        config["mt"]["device_preference"] = "cuda"
        config["mt"]["primary_model"] = "nllb_200"
        config["mt"]["fallback_models"] = ["marianmt_opus", "m2m_100"]
        config["mt"]["batch_size"] = 4
        
        config["system"]["max_memory_usage_gb"] = 8
        config["system"]["enable_gpu_acceleration"] = True
        config["system"]["thread_pool_size"] = 8
        config["system"]["model_cache_size_gb"] = 4
        
        config["gui"]["window_width"] = 1000
        config["gui"]["window_height"] = 700
        config["gui"]["show_processing_time"] = True
        
        return config
    
    def _create_low_resource_template(self) -> Dict[str, Any]:
        """Create low-resource configuration template"""
        config = self._create_minimal_template()
        
        # Further resource optimizations
        config["audio"]["buffer_size"] = 1024
        config["asr"]["timeout_ms"] = 3000
        config["asr"]["chunk_duration_ms"] = 2000
        config["mt"]["timeout_ms"] = 1500
        config["system"]["max_memory_usage_gb"] = 1
        config["system"]["thread_pool_size"] = 1
        config["system"]["model_cache_size_gb"] = 0.5
        config["system"]["garbage_collection_interval"] = 120
        config["gui"]["max_history_items"] = 20
        config["monitoring"]["max_metrics_in_memory"] = 500
        
        return config
    
    def _select_template(self, options: ConfigGenerationOptions) -> ConfigTemplate:
        """Select appropriate template based on options and system info"""
        if options.template_type != "auto":
            if options.template_type in self.templates:
                return self.templates[options.template_type]
            else:
                raise ConfigGenerationError(f"Unknown template type: {options.template_type}")
        
        # Auto-select based on system capabilities
        hardware = self.system_info.hardware_info
        resource = self.system_info.resource_info
        
        # Check for low resource systems
        if (hardware.memory_gb < 3.0 or 
            hardware.cpu_cores < 3 or 
            resource.performance_tier == "low"):
            return self.templates["low_resource"]
        
        # Check for GPU systems
        if (hardware.gpu_available and 
            hardware.gpu_memory_gb and hardware.gpu_memory_gb >= 4.0 and
            hardware.memory_gb >= 8.0 and
            options.enable_gpu is not False):
            return self.templates["gpu"]
        
        # Check for minimal systems
        if (hardware.memory_gb < 6.0 or 
            hardware.cpu_cores < 4 or
            options.performance_mode == "minimal"):
            return self.templates["minimal"]
        
        # Default to standard
        return self.templates["standard"]
    
    def _optimize_for_hardware(self, 
                              config: Dict[str, Any], 
                              options: ConfigGenerationOptions) -> Dict[str, Any]:
        """Apply hardware-specific optimizations"""
        hardware = self.system_info.hardware_info
        resource = self.system_info.resource_info
        
        # Memory optimizations
        if options.memory_limit_gb is not None:
            max_memory = options.memory_limit_gb
        else:
            max_memory = min(resource.max_memory_usage_gb, hardware.memory_gb * 0.4)
        
        if "system" not in config:
            config["system"] = {}
        config["system"]["max_memory_usage_gb"] = int(max_memory)
        
        # Cache size optimization
        if options.cache_size_gb is not None:
            cache_size = options.cache_size_gb
        else:
            cache_size = min(resource.model_cache_size_gb, max_memory * 0.3)
        
        if "system" not in config:
            config["system"] = {}
        config["system"]["model_cache_size_gb"] = max(0.5, cache_size)
        
        # CPU optimizations
        thread_count = min(hardware.cpu_cores, 8)
        if resource.performance_tier == "low":
            thread_count = min(thread_count, 2)
        elif resource.performance_tier == "high":
            thread_count = hardware.cpu_cores
        
        if "system" not in config:
            config["system"] = {}
        config["system"]["thread_pool_size"] = thread_count
        
        # GPU optimizations
        gpu_enabled = False
        if options.enable_gpu is not None:
            gpu_enabled = options.enable_gpu
        elif hardware.gpu_available and resource.enable_gpu:
            gpu_enabled = True
        
        if gpu_enabled:
            if "asr" in config:
                config["asr"]["device_preference"] = "cuda"
            if "mt" in config:
                config["mt"]["device_preference"] = "cuda"
            if "system" in config:
                config["system"]["enable_gpu_acceleration"] = True
        else:
            if "asr" in config:
                config["asr"]["device_preference"] = "cpu"
            if "mt" in config:
                config["mt"]["device_preference"] = "cpu"
            if "system" in config:
                config["system"]["enable_gpu_acceleration"] = False
        
        # Performance mode optimizations
        if options.performance_mode == "minimal":
            if "asr" in config and "timeout_ms" in config["asr"]:
                config["asr"]["timeout_ms"] = min(config["asr"]["timeout_ms"] * 2, 5000)
            if "mt" in config and "timeout_ms" in config["mt"]:
                config["mt"]["timeout_ms"] = min(config["mt"]["timeout_ms"] * 2, 2000)
            if "system" in config and "processing_timeout_ms" in config["system"]:
                config["system"]["processing_timeout_ms"] = min(config["system"]["processing_timeout_ms"] * 2, 10000)
            if "monitoring" in config:
                config["monitoring"]["enabled"] = False
        elif options.performance_mode == "performance":
            if "asr" in config and "timeout_ms" in config["asr"]:
                config["asr"]["timeout_ms"] = max(config["asr"]["timeout_ms"] // 2, 500)
            if "mt" in config and "timeout_ms" in config["mt"]:
                config["mt"]["timeout_ms"] = max(config["mt"]["timeout_ms"] // 2, 200)
            if "system" in config and "processing_timeout_ms" in config["system"]:
                config["system"]["processing_timeout_ms"] = max(config["system"]["processing_timeout_ms"] // 2, 1000)
            if "mt" in config and "batch_size" in config["mt"]:
                config["mt"]["batch_size"] = min(config["mt"]["batch_size"] * 2, 8)
        
        # Fallback configuration
        if not options.enable_fallbacks:
            if "asr" in config:
                config["asr"]["fallback_models"] = []
            if "mt" in config:
                config["mt"]["fallback_models"] = []
        
        return config
    
    def _configure_paths(self, 
                        config: Dict[str, Any], 
                        directory_structure: DirectoryStructure,
                        options: ConfigGenerationOptions) -> Dict[str, Any]:
        """Configure file paths in the configuration"""
        # Set model cache directory
        config["model"]["model_cache_dir"] = directory_structure.models_dir
        
        # Set logging directory
        config["logging"]["log_dir"] = directory_structure.log_dir
        
        # Set monitoring log directory
        config["monitoring"]["log_dir"] = os.path.join(directory_structure.log_dir, "monitoring")
        
        # Apply custom paths if provided
        if options.custom_paths:
            for key, path in options.custom_paths.items():
                if key == "model_cache":
                    config["model"]["model_cache_dir"] = path
                elif key == "log_dir":
                    config["logging"]["log_dir"] = path
                elif key == "monitoring_log_dir":
                    config["monitoring"]["log_dir"] = path
        
        # Set language configuration
        if options.language_pair and "language" in config:
            source_lang, target_lang = options.language_pair
            config["language"]["default_source_language"] = source_lang
            config["language"]["default_target_language"] = target_lang
            config["language"]["supported_pairs"] = [[source_lang, target_lang]]
        
        # Set log level
        if "logging" in config:
            config["logging"]["log_level"] = options.log_level.upper()
        if "gui" in config:
            config["gui"]["platform_log_level"] = options.log_level.upper()
        
        # Enable/disable monitoring
        if "monitoring" in config:
            config["monitoring"]["enabled"] = options.enable_monitoring
        
        return config
    
    def _validate_config(self, config: Dict[str, Any]) -> bool:
        """Validate generated configuration"""
        try:
            # Basic structure validation
            required_sections = ["audio", "asr", "mt", "gui", "system", "logging", "model", "language", "monitoring"]
            for section in required_sections:
                if section not in config:
                    return False
            
            # Value range validation
            if config["system"]["max_memory_usage_gb"] <= 0:
                return False
            
            if config["system"]["thread_pool_size"] <= 0:
                return False
            
            if config["asr"]["confidence_threshold"] < 0 or config["asr"]["confidence_threshold"] > 1:
                return False
            
            if config["mt"]["confidence_threshold"] < 0 or config["mt"]["confidence_threshold"] > 1:
                return False
            
            # Path validation - allow None for model_cache_dir as it can be set later
            # if not config["model"]["model_cache_dir"]:
            #     return False
            
            return True
            
        except Exception:
            return False
    
    def _report_progress(self, step: str, completed: int, total: int):
        """Report progress to callback if available"""
        if self.progress_callback:
            progress = InstallationProgress(
                current_step=step,
                completed_steps=completed,
                total_steps=total,
                progress_percent=(completed / total * 100) if total > 0 else 0.0
            )
            self.progress_callback(progress)


class ConfigTemplates:
    """Static configuration templates"""
    
    @staticmethod
    def minimal_config() -> Dict[str, Any]:
        """Get minimal configuration template"""
        generator = QuickConfigGenerator(None)
        return generator._create_minimal_template()
    
    @staticmethod
    def standard_config() -> Dict[str, Any]:
        """Get standard configuration template"""
        generator = QuickConfigGenerator(None)
        return generator._create_standard_template()
    
    @staticmethod
    def gpu_config() -> Dict[str, Any]:
        """Get GPU-optimized configuration template"""
        generator = QuickConfigGenerator(None)
        return generator._create_gpu_template()
    
    @staticmethod
    def low_resource_config() -> Dict[str, Any]:
        """Get low-resource configuration template"""
        generator = QuickConfigGenerator(None)
        return generator._create_low_resource_template()


# Convenience functions
def generate_quick_config(
    system_info: SystemInfo,
    directory_structure: DirectoryStructure,
    options: Optional[ConfigGenerationOptions] = None,
    progress_callback: Optional[Callable[[InstallationProgress], None]] = None
) -> Dict[str, Any]:
    """Generate quick start configuration"""
    generator = QuickConfigGenerator(system_info, progress_callback)
    return generator.generate_config(directory_structure, options)


def write_quick_config(
    config: Dict[str, Any],
    config_path: str,
    format: str = "yaml"
) -> bool:
    """Write configuration to file"""
    generator = QuickConfigGenerator(None)
    return generator.write_config(config, config_path, format)


def get_recommended_template(
    system_info: SystemInfo,
    options: Optional[ConfigGenerationOptions] = None
) -> ConfigTemplate:
    """Get recommended configuration template"""
    generator = QuickConfigGenerator(system_info)
    return generator.get_recommended_template(options)