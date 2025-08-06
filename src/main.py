"""Main entry point for the real-time offline interpretation system."""

import sys
import argparse
from pathlib import Path

from .config import setup_logging, get_config_manager, get_logger


def setup_application() -> bool:
    """
    Initialize the application with logging and configuration.
    
    Returns:
        True if setup successful, False otherwise
    """
    try:
        # Setup logging
        logger_instance = setup_logging()
        logger = get_logger(__name__)
        
        logger.info("Starting Real-time Offline Interpretation System")
        logger.info(f"Python version: {sys.version}")
        
        # Load configuration
        config_manager = get_config_manager()
        config = config_manager.config
        
        logger.info(f"Application version: {config.version}")
        logger.info(f"Configuration loaded from: {config_manager.config_file}")
        
        # Log system information
        logger.info(f"ASR primary model: {config.asr.primary_model}")
        logger.info(f"MT primary model: {config.mt.primary_model}")
        logger.info(f"Device preference: {config.asr.device_preference}")
        logger.info(f"Max memory usage: {config.system.max_memory_usage_gb}GB")
        
        return True
        
    except Exception as e:
        print(f"Failed to setup application: {e}", file=sys.stderr)
        return False


def main():
    """Main application entry point."""
    parser = argparse.ArgumentParser(
        description="Real-time Offline Interpretation System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                    # Start GUI application
  %(prog)s --config-check     # Validate configuration
  %(prog)s --reset-config     # Reset to default configuration
        """
    )
    
    parser.add_argument(
        "--config-file",
        type=Path,
        help="Path to configuration file"
    )
    
    parser.add_argument(
        "--config-check",
        action="store_true",
        help="Validate configuration and exit"
    )
    
    parser.add_argument(
        "--reset-config",
        action="store_true",
        help="Reset configuration to defaults"
    )
    
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        default="INFO",
        help="Set logging level"
    )
    
    parser.add_argument(
        "--version",
        action="version",
        version="Real-time Offline Interpretation System 0.1.0"
    )
    
    args = parser.parse_args()
    
    # Setup application
    if not setup_application():
        sys.exit(1)
    
    logger = get_logger(__name__)
    
    try:
        # Handle configuration operations
        if args.config_check:
            config_manager = get_config_manager(args.config_file)
            config = config_manager.config
            validation_errors = config.validate()
            
            if validation_errors:
                logger.error("Configuration validation failed:")
                for error in validation_errors:
                    logger.error(f"  - {error}")
                sys.exit(1)
            else:
                logger.info("Configuration validation passed")
                summary = config_manager.get_config_summary()
                for key, value in summary.items():
                    logger.info(f"  {key}: {value}")
                sys.exit(0)
        
        if args.reset_config:
            config_manager = get_config_manager(args.config_file)
            if config_manager.reset_to_defaults():
                logger.info("Configuration reset to defaults")
                sys.exit(0)
            else:
                logger.error("Failed to reset configuration")
                sys.exit(1)
        
        # Start GUI application (placeholder)
        logger.info("Starting GUI application...")
        logger.info("GUI implementation will be added in subsequent tasks")
        
        # For now, just show configuration summary
        config_manager = get_config_manager(args.config_file)
        summary = config_manager.get_config_summary()
        
        print("\n=== Real-time Offline Interpretation System ===")
        print("Configuration Summary:")
        for key, value in summary.items():
            print(f"  {key}: {value}")
        
        print("\nSystem is ready. GUI implementation pending.")
        print("Press Ctrl+C to exit.")
        
        # Keep application running
        try:
            import time
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("Application shutdown requested")
    
    except Exception as e:
        logger.error(f"Application error: {e}")
        sys.exit(1)
    
    logger.info("Application shutdown complete")


if __name__ == "__main__":
    main()