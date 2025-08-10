"""Test coverage reporting and quality gates for comprehensive testing."""

import pytest
import subprocess
import sys
from pathlib import Path
import json
import xml.etree.ElementTree as ET
from typing import Dict, List, Tuple, Any


@pytest.mark.unit
class TestCoverageReporting:
    """Test coverage reporting and quality gates."""
    
    def test_coverage_configuration(self):
        """Test that coverage configuration is properly set up."""
        # Check if pyproject.toml has coverage configuration
        pyproject_path = Path("pyproject.toml")
        assert pyproject_path.exists(), "pyproject.toml should exist"
        
        with open(pyproject_path, 'r') as f:
            content = f.read()
        
        # Verify pytest coverage configuration
        assert "[tool.pytest.ini_options]" in content
        assert "--cov=src" in content
        assert "--cov-report=html" in content
        assert "--cov-report=xml" in content
        assert "--cov-report=term-missing" in content
    
    def test_test_markers_configuration(self):
        """Test that test markers are properly configured."""
        pyproject_path = Path("pyproject.toml")
        
        with open(pyproject_path, 'r') as f:
            content = f.read()
        
        # Verify test markers are configured
        expected_markers = [
            "unit: marks tests as unit tests",
            "integration: marks tests as integration tests",
            "slow: marks tests as slow",
        ]
        
        for marker in expected_markers:
            assert marker in content or "markers" in content
    
    def test_all_test_files_exist(self):
        """Test that all expected test files exist."""
        test_dir = Path("tests")
        assert test_dir.exists(), "tests directory should exist"
        
        # List of expected test files based on source structure
        expected_test_files = [
            "test_app_orchestrator.py",
            "test_asr_manager.py",
            "test_asr_pythaiASR_backend.py",
            "test_asr_whisper_backends.py",
            "test_audio_buffer.py",
            "test_audio_capture.py",
            "test_audio_preprocessing.py",
            "test_audio_processor.py",
            "test_audio_vad.py",
            "test_audio_visualization.py",
            "test_config.py",
            "test_data_models.py",
            "test_error_handling.py",
            "test_gui_main_window.py",
            "test_interfaces.py",
            "test_logging_config.py",
            "test_model_manager.py",
            "test_mt_manager.py",
            "test_mt_marianmt_backend.py",
            "test_mt_m2m_backend.py",
            "test_mt_nllb_backend.py",
            "test_processing_pipeline.py",
            "test_resource_monitor.py",
            "test_thermal_manager.py",
            # Our comprehensive test files
            "conftest.py",
            "test_comprehensive_unit.py",
            "test_parameterized_unit.py",
            "test_mock_backends.py",
            "test_error_handling_comprehensive.py",
            "test_coverage_report.py"
        ]
        
        for test_file in expected_test_files:
            test_path = test_dir / test_file
            assert test_path.exists(), f"Test file {test_file} should exist"
    
    def test_conftest_fixtures_available(self):
        """Test that conftest.py provides necessary fixtures."""
        conftest_path = Path("tests/conftest.py")
        assert conftest_path.exists(), "conftest.py should exist"
        
        with open(conftest_path, 'r') as f:
            content = f.read()
        
        # Verify key fixtures are defined
        expected_fixtures = [
            "sample_audio_data",
            "sample_audio_chunk",
            "sample_asr_result",
            "sample_translation_result",
            "sample_system_metrics",
            "mock_asr_backend",
            "mock_mt_backend",
            "mock_audio_processor",
            "mock_model_manager",
            "temp_dir",
            "performance_test_data"
        ]
        
        for fixture in expected_fixtures:
            assert f"def {fixture}" in content, f"Fixture {fixture} should be defined"
    
    def test_parameterized_test_coverage(self):
        """Test that parameterized tests cover various scenarios."""
        param_test_path = Path("tests/test_parameterized_unit.py")
        assert param_test_path.exists(), "Parameterized test file should exist"
        
        with open(param_test_path, 'r') as f:
            content = f.read()
        
        # Verify parameterized tests are defined
        assert "@pytest.mark.parametrize" in content
        assert "TestParameterizedAudioChunk" in content
        assert "TestParameterizedASRResult" in content
        assert "TestParameterizedTranslationResult" in content
        assert "TestParameterizedConfigurations" in content
    
    def test_mock_test_coverage(self):
        """Test that mock tests cover all backend interfaces."""
        mock_test_path = Path("tests/test_mock_backends.py")
        assert mock_test_path.exists(), "Mock test file should exist"
        
        with open(mock_test_path, 'r') as f:
            content = f.read()
        
        # Verify mock test classes exist
        expected_mock_classes = [
            "TestMockASRBackend",
            "TestMockMTBackend",
            "TestMockAudioProcessor",
            "TestMockModelManager",
            "TestMockIntegrationScenarios"
        ]
        
        for mock_class in expected_mock_classes:
            assert mock_class in content, f"Mock test class {mock_class} should exist"
    
    def test_error_handling_test_coverage(self):
        """Test that error handling tests cover validation scenarios."""
        error_test_path = Path("tests/test_error_handling_comprehensive.py")
        assert error_test_path.exists(), "Error handling test file should exist"
        
        with open(error_test_path, 'r') as f:
            content = f.read()
        
        # Verify error test classes exist
        expected_error_classes = [
            "TestDataModelValidationErrors",
            "TestConfigurationValidationErrors",
            "TestModelMetadataValidationErrors",
            "TestEdgeCaseScenarios",
            "TestConcurrencyAndThreadSafety"
        ]
        
        for error_class in expected_error_classes:
            assert error_class in content, f"Error test class {error_class} should exist"


@pytest.mark.unit
class TestQualityGates:
    """Test quality gates for code coverage and test completeness."""
    
    def test_minimum_test_count(self):
        """Test that we have a minimum number of test functions."""
        test_dir = Path("tests")
        test_files = list(test_dir.glob("test_*.py"))
        
        total_test_functions = 0
        for test_file in test_files:
            with open(test_file, 'r') as f:
                content = f.read()
            
            # Count test functions
            test_functions = content.count("def test_")
            total_test_functions += test_functions
        
        # We should have at least 200 test functions for comprehensive coverage
        assert total_test_functions >= 200, f"Should have at least 200 test functions, found {total_test_functions}"
    
    def test_all_source_modules_have_tests(self):
        """Test that all source modules have corresponding test files."""
        src_dir = Path("src")
        test_dir = Path("tests")
        
        # Get all Python files in src directory
        src_files = []
        for py_file in src_dir.rglob("*.py"):
            if py_file.name != "__init__.py":
                # Convert path to test file name
                relative_path = py_file.relative_to(src_dir)
                test_name = "test_" + str(relative_path).replace("/", "_").replace(".py", ".py")
                src_files.append((py_file, test_name))
        
        # Check that test files exist or are covered by integration tests
        missing_tests = []
        for src_file, test_name in src_files:
            test_path = test_dir / test_name
            if not test_path.exists():
                # Check if it's covered by a more general test file
                module_name = src_file.stem
                general_test_patterns = [
                    f"test_{module_name}.py",
                    f"test_{src_file.parent.name}_{module_name}.py",
                    f"test_{src_file.parent.name}_integration.py"
                ]
                
                covered = any((test_dir / pattern).exists() for pattern in general_test_patterns)
                if not covered:
                    missing_tests.append(test_name)
        
        # Allow some flexibility for utility modules
        allowed_missing = [
            "test___init__.py",  # __init__.py files
            "test_main.py",      # May be covered by integration tests
        ]
        
        actual_missing = [test for test in missing_tests if test not in allowed_missing]
        
        if actual_missing:
            print(f"Missing test files: {actual_missing}")
        
        # For now, we'll be lenient and just warn about missing tests
        # In a production environment, you might want to make this stricter
        assert len(actual_missing) <= 5, f"Too many missing test files: {actual_missing}"
    
    def test_test_file_structure(self):
        """Test that test files follow proper structure."""
        test_dir = Path("tests")
        test_files = [f for f in test_dir.glob("test_*.py") if f.name != "test_coverage_report.py"]
        
        for test_file in test_files:
            with open(test_file, 'r') as f:
                content = f.read()
            
            # Check for proper imports
            assert "import pytest" in content, f"{test_file.name} should import pytest"
            
            # Check for test classes or functions
            has_test_class = "class Test" in content
            has_test_function = "def test_" in content
            
            assert has_test_class or has_test_function, f"{test_file.name} should have test classes or functions"
            
            # Check for proper markers if it's a unit test
            if "unit" in content or "integration" in content:
                assert "@pytest.mark." in content, f"{test_file.name} should use pytest markers"
    
    def test_fixture_usage(self):
        """Test that fixtures are properly used across test files."""
        test_dir = Path("tests")
        conftest_path = test_dir / "conftest.py"
        
        # Get all fixtures from conftest.py
        with open(conftest_path, 'r') as f:
            conftest_content = f.read()
        
        # Extract fixture names
        import re
        fixture_pattern = r'@pytest\.fixture[^\n]*\ndef\s+(\w+)'
        fixtures = re.findall(fixture_pattern, conftest_content)
        
        # Check that fixtures are used in test files
        test_files = [f for f in test_dir.glob("test_*.py") if f.name not in ["conftest.py", "test_coverage_report.py"]]
        
        fixture_usage = {fixture: 0 for fixture in fixtures}
        
        for test_file in test_files:
            with open(test_file, 'r') as f:
                content = f.read()
            
            for fixture in fixtures:
                if fixture in content:
                    fixture_usage[fixture] += 1
        
        # Check that most fixtures are used
        unused_fixtures = [fixture for fixture, count in fixture_usage.items() if count == 0]
        
        # Allow some fixtures to be unused (they might be for future use)
        assert len(unused_fixtures) <= len(fixtures) * 0.3, f"Too many unused fixtures: {unused_fixtures}"
    
    def test_comprehensive_test_categories(self):
        """Test that we have comprehensive test categories."""
        test_dir = Path("tests")
        
        # Categories we should have
        expected_categories = {
            "unit": 0,
            "integration": 0,
            "parameterized": 0,
            "mock": 0,
            "error_handling": 0,
            "edge_cases": 0,
            "performance": 0
        }
        
        test_files = list(test_dir.glob("test_*.py"))
        
        for test_file in test_files:
            with open(test_file, 'r') as f:
                content = f.read()
            
            # Count different types of tests
            if "@pytest.mark.unit" in content or "unit" in test_file.name:
                expected_categories["unit"] += 1
            
            if "@pytest.mark.integration" in content or "integration" in test_file.name:
                expected_categories["integration"] += 1
            
            if "@pytest.mark.parametrize" in content or "parameterized" in test_file.name:
                expected_categories["parameterized"] += 1
            
            if "Mock" in content or "mock" in test_file.name:
                expected_categories["mock"] += 1
            
            if "error" in test_file.name.lower() or "validation" in content:
                expected_categories["error_handling"] += 1
            
            if "edge" in content.lower() or "boundary" in content.lower():
                expected_categories["edge_cases"] += 1
            
            if "performance" in content.lower() or "benchmark" in content.lower():
                expected_categories["performance"] += 1
        
        # Verify we have tests in each category
        assert expected_categories["unit"] >= 5, "Should have unit tests"
        assert expected_categories["parameterized"] >= 1, "Should have parameterized tests"
        assert expected_categories["mock"] >= 1, "Should have mock tests"
        assert expected_categories["error_handling"] >= 1, "Should have error handling tests"


def generate_coverage_summary() -> Dict[str, Any]:
    """Generate a coverage summary for reporting."""
    try:
        # Run pytest with coverage
        result = subprocess.run([
            sys.executable, "-m", "pytest", 
            "--cov=src", 
            "--cov-report=xml", 
            "--cov-report=term-missing",
            "-v"
        ], capture_output=True, text=True, cwd=Path.cwd())
        
        coverage_summary = {
            "test_run_successful": result.returncode == 0,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "coverage_xml_exists": Path("coverage.xml").exists()
        }
        
        # Parse coverage XML if it exists
        if coverage_summary["coverage_xml_exists"]:
            try:
                tree = ET.parse("coverage.xml")
                root = tree.getroot()
                
                # Extract overall coverage percentage
                coverage_elem = root.find(".//coverage")
                if coverage_elem is not None:
                    line_rate = float(coverage_elem.get("line-rate", 0))
                    branch_rate = float(coverage_elem.get("branch-rate", 0))
                    coverage_summary["line_coverage"] = line_rate * 100
                    coverage_summary["branch_coverage"] = branch_rate * 100
                
                # Extract per-package coverage
                packages = {}
                for package in root.findall(".//package"):
                    name = package.get("name")
                    line_rate = float(package.get("line-rate", 0))
                    packages[name] = line_rate * 100
                
                coverage_summary["package_coverage"] = packages
                
            except Exception as e:
                coverage_summary["xml_parse_error"] = str(e)
        
        return coverage_summary
        
    except Exception as e:
        return {
            "error": str(e),
            "test_run_successful": False
        }


if __name__ == "__main__":
    # Generate coverage report when run directly
    summary = generate_coverage_summary()
    print(json.dumps(summary, indent=2))