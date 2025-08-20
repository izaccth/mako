#!/usr/bin/env python3
"""
Documentation Validation and Testing Framework

This module provides comprehensive validation for all project documentation,
including setup instructions, configuration examples, links, and completeness checks.
"""

import os
import re
import json
import yaml
import subprocess
import tempfile
import shutil
from pathlib import Path
from typing import Dict, List, Set, Tuple, Optional, Any
from dataclasses import dataclass, field
from urllib.parse import urlparse
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@dataclass
class ValidationResult:
    """Result of a validation check"""
    check_type: str
    file_path: str
    status: str  # 'pass', 'fail', 'warning'
    message: str
    details: Optional[Dict[str, Any]] = None

@dataclass
class ValidationReport:
    """Complete validation report"""
    timestamp: str
    total_checks: int = 0
    passed: int = 0
    failed: int = 0
    warnings: int = 0
    results: List[ValidationResult] = field(default_factory=list)
    
    def add_result(self, result: ValidationResult):
        """Add a validation result to the report"""
        self.results.append(result)
        self.total_checks += 1
        if result.status == 'pass':
            self.passed += 1
        elif result.status == 'fail':
            self.failed += 1
        elif result.status == 'warning':
            self.warnings += 1

class DocumentationValidator:
    """Main documentation validation framework"""
    
    def __init__(self, project_root: str = "."):
        self.project_root = Path(project_root).resolve()
        self.report = ValidationReport(timestamp=self._get_timestamp())
        
        # Documentation paths to validate
        self.doc_paths = [
            self.project_root / "README.md",
            self.project_root / "docs",
            self.project_root / "config",
            self.project_root / "scripts"
        ]
        
        # Configuration paths
        self.config_paths = [
            self.project_root / "config" / "examples",
            self.project_root / "config" / "config.yaml.template",
            self.project_root / "config" / "config.json.template"
        ]
        
        # Setup script paths
        self.setup_scripts = [
            self.project_root / "scripts" / "install.sh",
            self.project_root / "scripts" / "setup_dev2.sh",
            self.project_root / "setup_production.sh"
        ]
    
    def _get_timestamp(self) -> str:
        """Get current timestamp for reporting"""
        from datetime import datetime
        return datetime.now().isoformat()
    
    def validate_all(self) -> ValidationReport:
        """Run all validation checks"""
        logger.info("Starting comprehensive documentation validation...")
        
        # Run all validation checks
        self._validate_setup_instructions()
        self._validate_configuration_examples()
        self._validate_links()
        self._validate_completeness()
        
        logger.info(f"Validation complete: {self.report.passed} passed, "
                   f"{self.report.failed} failed, {self.report.warnings} warnings")
        
        return self.report
    
    def _validate_setup_instructions(self):
        """Validate all setup and installation instructions"""
        logger.info("Validating setup instructions...")
        
        for script_path in self.setup_scripts:
            if script_path.exists():
                self._validate_shell_script(script_path)
        
        # Validate Python setup scripts
        python_scripts = [
            self.project_root / "scripts" / "setup_models.py",
            self.project_root / "scripts" / "validate_installation.py"
        ]
        
        for script_path in python_scripts:
            if script_path.exists():
                self._validate_python_script(script_path)
    
    def _validate_shell_script(self, script_path: Path):
        """Validate a shell script for syntax and common issues"""
        try:
            # Check shell syntax
            result = subprocess.run(
                ["bash", "-n", str(script_path)],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                self.report.add_result(ValidationResult(
                    check_type="setup_validation",
                    file_path=str(script_path.relative_to(self.project_root)),
                    status="pass",
                    message="Shell script syntax is valid"
                ))
            else:
                self.report.add_result(ValidationResult(
                    check_type="setup_validation",
                    file_path=str(script_path.relative_to(self.project_root)),
                    status="fail",
                    message=f"Shell script syntax error: {result.stderr}",
                    details={"stderr": result.stderr}
                ))
        
        except subprocess.TimeoutExpired:
            self.report.add_result(ValidationResult(
                check_type="setup_validation",
                file_path=str(script_path.relative_to(self.project_root)),
                status="fail",
                message="Script validation timed out"
            ))
        except Exception as e:
            self.report.add_result(ValidationResult(
                check_type="setup_validation",
                file_path=str(script_path.relative_to(self.project_root)),
                status="fail",
                message=f"Error validating script: {str(e)}"
            ))
    
    def _validate_python_script(self, script_path: Path):
        """Validate a Python script for syntax"""
        try:
            # Check Python syntax
            result = subprocess.run(
                ["python3", "-m", "py_compile", str(script_path)],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                self.report.add_result(ValidationResult(
                    check_type="setup_validation",
                    file_path=str(script_path.relative_to(self.project_root)),
                    status="pass",
                    message="Python script syntax is valid"
                ))
            else:
                self.report.add_result(ValidationResult(
                    check_type="setup_validation",
                    file_path=str(script_path.relative_to(self.project_root)),
                    status="fail",
                    message=f"Python script syntax error: {result.stderr}",
                    details={"stderr": result.stderr}
                ))
        
        except subprocess.TimeoutExpired:
            self.report.add_result(ValidationResult(
                check_type="setup_validation",
                file_path=str(script_path.relative_to(self.project_root)),
                status="fail",
                message="Script validation timed out"
            ))
        except Exception as e:
            self.report.add_result(ValidationResult(
                check_type="setup_validation",
                file_path=str(script_path.relative_to(self.project_root)),
                status="fail",
                message=f"Error validating script: {str(e)}"
            ))    

    def _validate_configuration_examples(self):
        """Validate all configuration examples and templates"""
        logger.info("Validating configuration examples...")
        
        for config_path in self.config_paths:
            if config_path.exists():
                if config_path.is_file():
                    self._validate_config_file(config_path)
                elif config_path.is_dir():
                    for config_file in config_path.rglob("*.yaml"):
                        self._validate_config_file(config_file)
                    for config_file in config_path.rglob("*.json"):
                        self._validate_config_file(config_file)
    
    def _validate_config_file(self, config_path: Path):
        """Validate a single configuration file"""
        try:
            content = config_path.read_text()
            
            if config_path.suffix in ['.yaml', '.yml']:
                # Validate YAML syntax
                yaml.safe_load(content)
                
                # Check for required configuration sections
                config_data = yaml.safe_load(content)
                self._check_config_completeness(config_path, config_data)
                
                self.report.add_result(ValidationResult(
                    check_type="config_validation",
                    file_path=str(config_path.relative_to(self.project_root)),
                    status="pass",
                    message="YAML configuration is valid"
                ))
            
            elif config_path.suffix == '.json':
                # Validate JSON syntax
                json.loads(content)
                
                # Check for required configuration sections
                config_data = json.loads(content)
                self._check_config_completeness(config_path, config_data)
                
                self.report.add_result(ValidationResult(
                    check_type="config_validation",
                    file_path=str(config_path.relative_to(self.project_root)),
                    status="pass",
                    message="JSON configuration is valid"
                ))
        
        except yaml.YAMLError as e:
            self.report.add_result(ValidationResult(
                check_type="config_validation",
                file_path=str(config_path.relative_to(self.project_root)),
                status="fail",
                message=f"YAML syntax error: {str(e)}",
                details={"error": str(e)}
            ))
        
        except json.JSONDecodeError as e:
            self.report.add_result(ValidationResult(
                check_type="config_validation",
                file_path=str(config_path.relative_to(self.project_root)),
                status="fail",
                message=f"JSON syntax error: {str(e)}",
                details={"error": str(e)}
            ))
        
        except Exception as e:
            self.report.add_result(ValidationResult(
                check_type="config_validation",
                file_path=str(config_path.relative_to(self.project_root)),
                status="fail",
                message=f"Error validating configuration: {str(e)}"
            ))
    
    def _check_config_completeness(self, config_path: Path, config_data: Dict[str, Any]):
        """Check if configuration contains required sections"""
        required_sections = {
            'audio': ['sample_rate', 'chunk_size'],
            'asr': ['backend', 'model'],
            'mt': ['backend', 'model'],
            'gui': ['theme'],
            'logging': ['level']
        }
        
        missing_sections = []
        incomplete_sections = []
        
        for section, required_keys in required_sections.items():
            if section not in config_data:
                missing_sections.append(section)
            else:
                section_data = config_data[section]
                if isinstance(section_data, dict):
                    missing_keys = [key for key in required_keys if key not in section_data]
                    if missing_keys:
                        incomplete_sections.append(f"{section}: missing {missing_keys}")
        
        if missing_sections or incomplete_sections:
            issues = []
            if missing_sections:
                issues.append(f"Missing sections: {missing_sections}")
            if incomplete_sections:
                issues.append(f"Incomplete sections: {incomplete_sections}")
            
            self.report.add_result(ValidationResult(
                check_type="config_completeness",
                file_path=str(config_path.relative_to(self.project_root)),
                status="warning",
                message=f"Configuration completeness issues: {'; '.join(issues)}",
                details={
                    "missing_sections": missing_sections,
                    "incomplete_sections": incomplete_sections
                }
            ))
    
    def _validate_links(self):
        """Validate all internal and external links in documentation"""
        logger.info("Validating documentation links...")
        
        # Find all markdown files
        markdown_files = []
        for doc_path in self.doc_paths:
            if doc_path.exists():
                if doc_path.is_file() and doc_path.suffix == '.md':
                    markdown_files.append(doc_path)
                elif doc_path.is_dir():
                    markdown_files.extend(doc_path.rglob("*.md"))
        
        # Extract and validate links from each file
        for md_file in markdown_files:
            self._validate_links_in_file(md_file)
    
    def _validate_links_in_file(self, md_file: Path):
        """Validate all links in a single markdown file"""
        try:
            content = md_file.read_text()
            
            # Extract markdown links [text](url)
            link_pattern = r'\[([^\]]*)\]\(([^)]+)\)'
            links = re.findall(link_pattern, content)
            
            # Extract reference-style links [text]: url
            ref_pattern = r'^\s*\[([^\]]+)\]:\s*(.+)$'
            ref_links = re.findall(ref_pattern, content, re.MULTILINE)
            
            all_links = [(text, url) for text, url in links] + [(text, url) for text, url in ref_links]
            
            for link_text, link_url in all_links:
                self._validate_single_link(md_file, link_text, link_url)
        
        except Exception as e:
            self.report.add_result(ValidationResult(
                check_type="link_validation",
                file_path=str(md_file.relative_to(self.project_root)),
                status="fail",
                message=f"Error reading file for link validation: {str(e)}"
            ))
    
    def _validate_single_link(self, source_file: Path, link_text: str, link_url: str):
        """Validate a single link"""
        # Skip anchor links and mailto links
        if link_url.startswith('#') or link_url.startswith('mailto:'):
            return
        
        # Handle relative links
        if not link_url.startswith(('http://', 'https://')):
            # Internal link - check if file exists
            if link_url.startswith('/'):
                # Absolute path from project root
                target_path = self.project_root / link_url.lstrip('/')
            else:
                # Relative path from current file
                target_path = source_file.parent / link_url
            
            # Remove anchor fragments
            if '#' in link_url:
                target_path = Path(str(target_path).split('#')[0])
            
            if target_path.exists():
                self.report.add_result(ValidationResult(
                    check_type="link_validation",
                    file_path=str(source_file.relative_to(self.project_root)),
                    status="pass",
                    message=f"Internal link valid: {link_url}",
                    details={"link_text": link_text, "target": str(target_path)}
                ))
            else:
                self.report.add_result(ValidationResult(
                    check_type="link_validation",
                    file_path=str(source_file.relative_to(self.project_root)),
                    status="fail",
                    message=f"Broken internal link: {link_url}",
                    details={"link_text": link_text, "target": str(target_path)}
                ))
        else:
            # External link - check if accessible
            self._validate_external_link(source_file, link_text, link_url)
    
    def _validate_external_link(self, source_file: Path, link_text: str, link_url: str):
        """Validate an external HTTP/HTTPS link"""
        try:
            response = requests.head(link_url, timeout=10, allow_redirects=True)
            if response.status_code < 400:
                self.report.add_result(ValidationResult(
                    check_type="link_validation",
                    file_path=str(source_file.relative_to(self.project_root)),
                    status="pass",
                    message=f"External link accessible: {link_url}",
                    details={"link_text": link_text, "status_code": response.status_code}
                ))
            else:
                self.report.add_result(ValidationResult(
                    check_type="link_validation",
                    file_path=str(source_file.relative_to(self.project_root)),
                    status="fail",
                    message=f"External link returns error: {link_url} (HTTP {response.status_code})",
                    details={"link_text": link_text, "status_code": response.status_code}
                ))
        
        except requests.RequestException as e:
            self.report.add_result(ValidationResult(
                check_type="link_validation",
                file_path=str(source_file.relative_to(self.project_root)),
                status="warning",
                message=f"External link check failed: {link_url} ({str(e)})",
                details={"link_text": link_text, "error": str(e)}
            ))
    
    def _validate_completeness(self):
        """Check documentation completeness"""
        logger.info("Validating documentation completeness...")
        
        # Required documentation files
        required_docs = {
            "README.md": "Main project documentation",
            "docs/user/user-manual.md": "User manual",
            "docs/deployment/installation.md": "Installation guide",
            "docs/deployment/configuration.md": "Configuration reference",
            "docs/developer/setup.md": "Development setup guide"
        }
        
        # Check if required documentation exists
        for doc_path, description in required_docs.items():
            full_path = self.project_root / doc_path
            if full_path.exists():
                # Check if file has substantial content
                content = full_path.read_text()
                if len(content.strip()) > 100:  # Minimum content threshold
                    self.report.add_result(ValidationResult(
                        check_type="completeness_check",
                        file_path=doc_path,
                        status="pass",
                        message=f"Required documentation exists: {description}"
                    ))
                else:
                    self.report.add_result(ValidationResult(
                        check_type="completeness_check",
                        file_path=doc_path,
                        status="warning",
                        message=f"Required documentation exists but appears incomplete: {description}"
                    ))
            else:
                self.report.add_result(ValidationResult(
                    check_type="completeness_check",
                    file_path=doc_path,
                    status="fail",
                    message=f"Missing required documentation: {description}"
                ))
        
        # Check for critical sections in main README
        self._validate_readme_completeness()
    
    def _validate_readme_completeness(self):
        """Validate that README contains critical sections"""
        readme_path = self.project_root / "README.md"
        if not readme_path.exists():
            return
        
        content = readme_path.read_text().lower()
        
        required_sections = {
            "installation": ["install", "setup"],
            "usage": ["usage", "how to", "getting started"],
            "configuration": ["config", "configuration"],
            "requirements": ["requirements", "dependencies"],
            "license": ["license"]
        }
        
        missing_sections = []
        for section, keywords in required_sections.items():
            if not any(keyword in content for keyword in keywords):
                missing_sections.append(section)
        
        if missing_sections:
            self.report.add_result(ValidationResult(
                check_type="completeness_check",
                file_path="README.md",
                status="warning",
                message=f"README missing sections: {missing_sections}",
                details={"missing_sections": missing_sections}
            ))
        else:
            self.report.add_result(ValidationResult(
                check_type="completeness_check",
                file_path="README.md",
                status="pass",
                message="README contains all critical sections"
            ))
    
    def generate_report(self, output_path: Optional[str] = None) -> str:
        """Generate a comprehensive validation report"""
        if output_path is None:
            output_path = self.project_root / "doc_validation_report.json"
        
        report_data = {
            "timestamp": self.report.timestamp,
            "summary": {
                "total_checks": self.report.total_checks,
                "passed": self.report.passed,
                "failed": self.report.failed,
                "warnings": self.report.warnings,
                "success_rate": f"{(self.report.passed / self.report.total_checks * 100):.1f}%" if self.report.total_checks > 0 else "0%"
            },
            "results": [
                {
                    "check_type": result.check_type,
                    "file_path": result.file_path,
                    "status": result.status,
                    "message": result.message,
                    "details": result.details
                }
                for result in self.report.results
            ]
        }
        
        with open(output_path, 'w') as f:
            json.dump(report_data, f, indent=2)
        
        logger.info(f"Validation report saved to: {output_path}")
        return str(output_path)


def main():
    """Main entry point for documentation validation"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Validate project documentation")
    parser.add_argument("--project-root", default=".", help="Project root directory")
    parser.add_argument("--output", help="Output file for validation report")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Run validation
    validator = DocumentationValidator(args.project_root)
    report = validator.validate_all()
    
    # Generate report
    report_path = validator.generate_report(args.output)
    
    # Print summary
    print(f"\nDocumentation Validation Summary:")
    print(f"Total checks: {report.total_checks}")
    print(f"Passed: {report.passed}")
    print(f"Failed: {report.failed}")
    print(f"Warnings: {report.warnings}")
    print(f"Success rate: {(report.passed / report.total_checks * 100):.1f}%" if report.total_checks > 0 else "0%")
    print(f"\nDetailed report saved to: {report_path}")
    
    # Exit with error code if there are failures
    if report.failed > 0:
        exit(1)


if __name__ == "__main__":
    main()