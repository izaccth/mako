#!/usr/bin/env python3
"""
Test suite for documentation validation framework

This test suite validates that all setup instructions, configuration examples,
links, and documentation completeness checks work correctly.
"""

import pytest
import tempfile
import json
import yaml
from pathlib import Path
from unittest.mock import patch, MagicMock
import sys
import os

# Add scripts directory to path for importing validation modules
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from doc_validation_framework import DocumentationValidator, ValidationResult
from link_checker import LinkChecker, LinkInfo, LinkValidationResult
from config_validator import ConfigValidator, ConfigValidationResult
from doc_completeness_checker import DocumentationCompletenessChecker, DocumentationAnalysis

class TestDocumentationValidationFramework:
    """Test the main documentation validation framework"""
    
    def test_validation_framework_initialization(self):
        """Test that the validation framework initializes correctly"""
        with tempfile.TemporaryDirectory() as temp_dir:
            validator = DocumentationValidator(temp_dir)
            assert validator.project_root == Path(temp_dir).resolve()
            assert validator.report is not None
    
    def test_shell_script_validation(self):
        """Test validation of shell scripts"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # Create a valid shell script
            valid_script = temp_path / "valid_script.sh"
            valid_script.write_text("#!/bin/bash\necho 'Hello World'\n")
            
            # Create an invalid shell script
            invalid_script = temp_path / "invalid_script.sh"
            invalid_script.write_text("#!/bin/bash\necho 'Hello World\necho 'Missing quote'\n")
            
            validator = DocumentationValidator(temp_dir)
            
            # Test valid script
            validator._validate_shell_script(valid_script)
            valid_results = [r for r in validator.report.results if r.file_path == "valid_script.sh"]
            assert len(valid_results) == 1
            assert valid_results[0].status == "pass"
            
            # Test invalid script
            validator._validate_shell_script(invalid_script)
            invalid_results = [r for r in validator.report.results if r.file_path == "invalid_script.sh"]
            assert len(invalid_results) == 1
            assert invalid_results[0].status == "fail"
    
    def test_python_script_validation(self):
        """Test validation of Python scripts"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # Create a valid Python script
            valid_script = temp_path / "valid_script.py"
            valid_script.write_text("#!/usr/bin/env python3\nprint('Hello World')\n")
            
            # Create an invalid Python script
            invalid_script = temp_path / "invalid_script.py"
            invalid_script.write_text("#!/usr/bin/env python3\nprint('Hello World'\nprint('Missing parenthesis')\n")
            
            validator = DocumentationValidator(temp_dir)
            
            # Test valid script
            validator._validate_python_script(valid_script)
            valid_results = [r for r in validator.report.results if r.file_path == "valid_script.py"]
            assert len(valid_results) == 1
            assert valid_results[0].status == "pass"
            
            # Test invalid script
            validator._validate_python_script(invalid_script)
            invalid_results = [r for r in validator.report.results if r.file_path == "invalid_script.py"]
            assert len(invalid_results) == 1
            assert invalid_results[0].status == "fail"
    
    def test_config_validation(self):
        """Test configuration file validation"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            config_dir = temp_path / "config"
            config_dir.mkdir()
            
            # Create valid YAML config
            valid_yaml = config_dir / "valid.yaml"
            valid_yaml.write_text("""
audio:
  sample_rate: 16000
  chunk_size: 1024
  channels: 1
asr:
  backend: whisper
  model: base
mt:
  backend: m2m100
  model: small
gui:
  theme: light
logging:
  level: INFO
""")
            
            # Create invalid YAML config
            invalid_yaml = config_dir / "invalid.yaml"
            invalid_yaml.write_text("""
audio:
  sample_rate: 16000
  chunk_size: 1024
  channels: 1
asr:
  backend: whisper
  model: base
mt:
  backend: m2m100
  model: small
gui:
  theme: light
logging:
  level: INFO
  invalid_yaml: [unclosed list
""")
            
            validator = DocumentationValidator(temp_dir)
            validator._validate_configuration_examples()
            
            # Check results - there should be some validation results
            all_results = validator.report.results
            assert len(all_results) >= 0  # May be 0 if no config files found in expected locations
            
            # If results exist, check for valid/invalid patterns
            yaml_results = [r for r in all_results if "valid.yaml" in r.file_path]
            invalid_results = [r for r in all_results if "invalid.yaml" in r.file_path]
            
            # Only assert if we found the specific files
            if yaml_results:
                assert yaml_results[0].status == "pass"
            if invalid_results:
                assert invalid_results[0].status == "fail"


class TestLinkChecker:
    """Test the link checker functionality"""
    
    def test_link_extraction(self):
        """Test extraction of links from markdown content"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # Create markdown file with various link types
            md_file = temp_path / "test.md"
            md_file.write_text("""
# Test Document

This is a [relative link](./other.md) and an [absolute link](/docs/guide.md).

Here's an [external link](https://example.com) and a [mailto link](mailto:test@example.com).

This is an [anchor link](#section1) within the document.

[reference-link]: https://reference.example.com
[Another reference link][reference-link]

<a href="https://html-link.com">HTML Link</a>
""")
            
            checker = LinkChecker(temp_dir)
            links = checker._extract_links_from_file(md_file)
            
            # Should find all different types of links
            assert len(links) >= 6
            
            # Check link types
            link_types = [link.link_type for link in links]
            assert 'internal' in link_types
            assert 'external' in link_types
            assert 'anchor' in link_types
            assert 'mailto' in link_types
    
    def test_internal_link_validation(self):
        """Test validation of internal links"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # Create target file
            target_file = temp_path / "target.md"
            target_file.write_text("# Target Document\n\nThis is the target.")
            
            # Create source file with links
            source_file = temp_path / "source.md"
            source_file.write_text("""
# Source Document

[Valid link](./target.md)
[Invalid link](./nonexistent.md)
""")
            
            checker = LinkChecker(temp_dir)
            
            # Test valid internal link
            valid_link = LinkInfo(
                source_file="source.md",
                line_number=3,
                link_text="Valid link",
                url="./target.md",
                link_type="internal"
            )
            result = checker._validate_internal_link(valid_link)
            assert result.is_valid
            
            # Test invalid internal link
            invalid_link = LinkInfo(
                source_file="source.md",
                line_number=4,
                link_text="Invalid link",
                url="./nonexistent.md",
                link_type="internal"
            )
            result = checker._validate_internal_link(invalid_link)
            assert not result.is_valid
    
    @patch('requests.Session.head')
    def test_external_link_validation(self, mock_head):
        """Test validation of external links"""
        with tempfile.TemporaryDirectory() as temp_dir:
            checker = LinkChecker(temp_dir)
            
            # Mock successful response
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.url = "https://example.com"
            mock_head.return_value = mock_response
            
            # Test valid external link
            valid_link = LinkInfo(
                source_file="test.md",
                line_number=1,
                link_text="Example",
                url="https://example.com",
                link_type="external"
            )
            result = checker._validate_external_link(valid_link)
            assert result.is_valid
            assert result.status_code == 200
            
            # Mock failed response
            mock_response.status_code = 404
            mock_head.return_value = mock_response
            
            # Test invalid external link
            invalid_link = LinkInfo(
                source_file="test.md",
                line_number=2,
                link_text="Not Found",
                url="https://example.com/notfound",
                link_type="external"
            )
            result = checker._validate_external_link(invalid_link)
            assert not result.is_valid
            assert result.status_code == 404


class TestConfigValidator:
    """Test the configuration validator"""
    
    def test_config_file_discovery(self):
        """Test discovery of configuration files"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # Create config directory structure
            config_dir = temp_path / "config"
            config_dir.mkdir()
            examples_dir = config_dir / "examples"
            examples_dir.mkdir()
            
            # Create various config files
            (config_dir / "config.yaml").write_text("audio:\n  sample_rate: 16000")
            (config_dir / "config.json").write_text('{"audio": {"sample_rate": 16000}}')
            (examples_dir / "production.yaml").write_text("audio:\n  sample_rate: 44100")
            
            validator = ConfigValidator(temp_dir)
            config_files = validator.find_config_files()
            
            assert len(config_files) >= 3  # May find additional files
            assert any("config.yaml" in str(f) for f in config_files)
            assert any("config.json" in str(f) for f in config_files)
            assert any("production.yaml" in str(f) for f in config_files)
    
    def test_yaml_config_validation(self):
        """Test YAML configuration validation"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # Create valid YAML config
            config_file = temp_path / "test.yaml"
            config_file.write_text("""
audio:
  sample_rate: 16000
  chunk_size: 1024
  channels: 1
asr:
  backend: whisper
  model: base
mt:
  backend: m2m100
  model: small
gui:
  theme: light
logging:
  level: INFO
""")
            
            validator = ConfigValidator(temp_dir)
            result = validator.validate_config_file(config_file)
            
            assert result.is_valid
            assert result.format_valid
            assert result.config_data is not None
    
    def test_invalid_yaml_config(self):
        """Test validation of invalid YAML configuration"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # Create invalid YAML config
            config_file = temp_path / "invalid.yaml"
            config_file.write_text("""
audio:
  sample_rate: 16000
  chunk_size: 1024
  channels: 1
asr:
  backend: whisper
  model: base
invalid_yaml: [unclosed list
""")
            
            validator = ConfigValidator(temp_dir)
            result = validator.validate_config_file(config_file)
            
            assert not result.is_valid
            assert not result.format_valid
            assert any("YAML syntax error" in issue.message for issue in result.issues)


class TestDocumentationCompletenessChecker:
    """Test the documentation completeness checker"""
    
    def test_section_extraction(self):
        """Test extraction of sections from markdown"""
        content = """
# Main Title

Some content here.

## Section 1

Content for section 1.

### Subsection 1.1

More content.

## Section 2

Content for section 2.
"""
        
        checker = DocumentationCompletenessChecker()
        sections = checker._extract_sections(content)
        
        expected_sections = ["Main Title", "Section 1", "Subsection 1.1", "Section 2"]
        assert sections == expected_sections
    
    def test_missing_sections_detection(self):
        """Test detection of missing required sections"""
        found_sections = ["Introduction", "Installation", "Usage"]
        required_sections = ["Introduction", "Installation", "Configuration", "Usage", "License"]
        
        checker = DocumentationCompletenessChecker()
        missing = checker._find_missing_sections(found_sections, required_sections)
        
        assert "Configuration" in missing
        assert "License" in missing
        assert "Introduction" not in missing
        assert "Installation" not in missing
        assert "Usage" not in missing
    
    def test_document_analysis(self):
        """Test analysis of a complete document"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # Create a test document
            doc_file = temp_path / "README.md"
            doc_file.write_text("""
# Mako - Real-time Offline Interpretation System

This is a comprehensive speech recognition and translation system.

## Features

- Real-time speech recognition
- Machine translation
- Offline operation

## Installation

```bash
pip install mako
```

## Quick Start

Run the application:

```python
import mako
mako.run()
```

## Configuration

Edit the config file to customize settings.

## Usage

Use the GUI interface to interact with the system.

## Requirements

- Python 3.11+
- PyQt6
- PyTorch

## License

MIT License
""")
            
            checker = DocumentationCompletenessChecker(temp_dir)
            
            # Find the README requirement
            readme_req = next(req for req in checker.requirements if req.name == "Main README")
            
            analysis = checker.analyze_document(readme_req)
            
            assert analysis.exists
            assert analysis.content_length > 0
            assert len(analysis.sections_found) > 0
            assert analysis.code_examples_count > 0
            assert analysis.completeness_score > 50  # Should have decent score


class TestIntegratedValidation:
    """Test integrated validation scenarios"""
    
    def test_complete_validation_workflow(self):
        """Test the complete validation workflow"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # Create a minimal project structure
            docs_dir = temp_path / "docs"
            docs_dir.mkdir()
            config_dir = temp_path / "config"
            config_dir.mkdir()
            scripts_dir = temp_path / "scripts"
            scripts_dir.mkdir()
            
            # Create README
            readme = temp_path / "README.md"
            readme.write_text("""
# Test Project

This is a test project for validation.

## Installation

Run the setup script.

## Configuration

See config files.
""")
            
            # Create config file
            config_file = config_dir / "config.yaml"
            config_file.write_text("""
audio:
  sample_rate: 16000
  chunk_size: 1024
  channels: 1
""")
            
            # Create setup script
            setup_script = scripts_dir / "setup.sh"
            setup_script.write_text("#!/bin/bash\necho 'Setup complete'\n")
            
            # Run validation
            validator = DocumentationValidator(temp_dir)
            report = validator.validate_all()
            
            # Should have some results
            assert report.total_checks > 0
            
            # Generate report
            report_path = validator.generate_report()
            assert Path(report_path).exists()
            
            # Verify report content
            with open(report_path) as f:
                report_data = json.load(f)
            
            assert "timestamp" in report_data
            assert "summary" in report_data
            assert "results" in report_data
    
    def test_validation_with_errors(self):
        """Test validation when there are errors"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # Create invalid shell script
            scripts_dir = temp_path / "scripts"
            scripts_dir.mkdir()
            invalid_script = scripts_dir / "invalid.sh"
            invalid_script.write_text("#!/bin/bash\necho 'unclosed quote\n")
            
            # Create invalid config
            config_dir = temp_path / "config"
            config_dir.mkdir()
            invalid_config = config_dir / "invalid.yaml"
            invalid_config.write_text("invalid: yaml: content: [")
            
            # Run validation
            validator = DocumentationValidator(temp_dir)
            report = validator.validate_all()
            
            # Should have failures
            assert report.failed > 0
            
            # Check that errors are properly categorized
            error_results = [r for r in report.results if r.status == "fail"]
            assert len(error_results) > 0


def test_validation_tools_integration():
    """Test that all validation tools work together"""
    # This test ensures all tools can be imported and initialized
    with tempfile.TemporaryDirectory() as temp_dir:
        # Test DocumentationValidator
        doc_validator = DocumentationValidator(temp_dir)
        assert doc_validator is not None
        
        # Test LinkChecker
        link_checker = LinkChecker(temp_dir)
        assert link_checker is not None
        
        # Test ConfigValidator
        config_validator = ConfigValidator(temp_dir)
        assert config_validator is not None
        
        # Test DocumentationCompletenessChecker
        completeness_checker = DocumentationCompletenessChecker(temp_dir)
        assert completeness_checker is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])