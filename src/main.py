"""Main entry point for the real-time offline interpretation system."""

import sys
import asyncio
import argparse
from pathlib import Path

from .config import setup_logging, get_config_manager, get_logger
from .app_orchestrator import ApplicationOrchestrator, application_context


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
        
        return True
        
    except Exception as e:
        print(f"Failed to setup application: {e}", file=sys.stderr)
        return False


async def run_application(config_file: Path = None) -> int:
    """
    Run the main application using the orchestrator.
    
    Args:
        config_file: Optional path to configuration file
        
    Returns:
        Exit code (0 for success, non-zero for error)
    """
    try:
        async with application_context(config_file) as orchestrator:
            return await orchestrator.run()
    except Exception as e:
        logger = get_logger(__name__)
        logger.error(f"Application runtime error: {e}")
        return 1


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
        
        # Start main application
        logger.info("Starting main application with orchestrator...")
        
        # Run the application using asyncio
        if sys.platform == "win32":
            # Windows-specific event loop policy
            asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
        
        exit_code = asyncio.run(run_application(args.config_file))
        sys.exit(exit_code)
    
    except KeyboardInterrupt:
        logger.info("Application shutdown requested by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Application error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()