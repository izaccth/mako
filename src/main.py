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


async def run_application(config_file: Path = None, headless: bool = False, gui_diagnostics: bool = False) -> int:
    """
    Run the main application using the orchestrator.
    
    Args:
        config_file: Optional path to configuration file
        headless: Run in headless mode
        gui_diagnostics: Run GUI diagnostics
        
    Returns:
        Exit code (0 for success, non-zero for error)
    """
    try:
        # Handle GUI diagnostics mode
        if gui_diagnostics:
            from .gui.platform_diagnostics import LinuxPlatformDiagnostics
            from .gui.platform_compatibility import PlatformCompatibilityManager
            from .config.schemas import ApplicationConfig
            
            logger = get_logger(__name__)
            logger.info("Running GUI platform diagnostics...")
            
            config = ApplicationConfig()
            
            # Create platform compatibility manager to gather information
            platform_manager = PlatformCompatibilityManager(config)
            
            # Detect platform and validate dependencies
            platform_info = await platform_manager.detect_platform()
            dependency_status = await platform_manager.validate_dependencies()
            
            # Create diagnostics instance and generate report
            diagnostics = LinuxPlatformDiagnostics()
            report = diagnostics.generate_diagnostic_report(
                platform_info=platform_info,
                dependency_status=dependency_status,
                initialization_attempts=[]  # No initialization attempts in diagnostic mode
            )
            
            print("🔍 GUI Platform Diagnostics Report")
            print("=" * 50)
            print(f"Platform: {report.platform_info.display_server.value}")
            print(f"Desktop Environment: {report.platform_info.desktop_environment or 'Unknown'}")
            print(f"Available Plugins: {', '.join(report.platform_info.available_plugins)}")
            print(f"Missing Dependencies: {', '.join(report.platform_info.missing_dependencies)}")
            
            if report.dependency_status.missing_packages:
                print("\n📦 Missing Packages:")
                for package in report.dependency_status.missing_packages:
                    print(f"  - {package}")
                
                print("\n💡 Installation Commands:")
                for distro, command in report.dependency_status.installation_commands.items():
                    print(f"  {distro}: {command}")
            
            return 0
        
        async with application_context(config_file, headless=headless) as orchestrator:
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
        "--headless",
        action="store_true",
        help="Run in headless mode without GUI"
    )
    
    parser.add_argument(
        "--gui-diagnostics",
        action="store_true",
        help="Run GUI platform diagnostics and exit"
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
        
        exit_code = asyncio.run(run_application(
            config_file=args.config_file,
            headless=args.headless,
            gui_diagnostics=args.gui_diagnostics
        ))
        sys.exit(exit_code)
    
    except KeyboardInterrupt:
        logger.info("Application shutdown requested by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Application error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()