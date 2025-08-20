#!/usr/bin/env python3
"""
Master Documentation Validation Runner

This script runs all documentation validation tools and generates a comprehensive report.
"""

import os
import sys
import json
import argparse
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any

# Add current directory to path for importing validation modules
sys.path.insert(0, str(Path(__file__).parent))

from doc_validation_framework import DocumentationValidator
from link_checker import LinkChecker
from config_validator import ConfigValidator
from doc_completeness_checker import DocumentationCompletenessChecker

logger = logging.getLogger(__name__)

class MasterDocumentationValidator:
    """Master validator that runs all documentation validation tools"""
    
    def __init__(self, project_root: str = "."):
        self.project_root = Path(project_root).resolve()
        self.timestamp = datetime.now().isoformat()
        
        # Initialize all validators
        self.doc_validator = DocumentationValidator(project_root)
        self.link_checker = LinkChecker(project_root)
        self.config_validator = ConfigValidator(project_root)
        self.completeness_checker = DocumentationCompletenessChecker(project_root)
        
        # Results storage
        self.results = {}
    
    def run_all_validations(self) -> Dict[str, Any]:
        """Run all validation checks and return comprehensive results"""
        logger.info("Starting comprehensive documentation validation...")
        
        # Run documentation framework validation
        logger.info("Running documentation framework validation...")
        doc_report = self.doc_validator.validate_all()
        self.results['documentation_framework'] = {
            'total_checks': doc_report.total_checks,
            'passed': doc_report.passed,
            'failed': doc_report.failed,
            'warnings': doc_report.warnings,
            'success_rate': f"{(doc_report.passed / doc_report.total_checks * 100):.1f}%" if doc_report.total_checks > 0 else "0%",
            'results': [
                {
                    'check_type': result.check_type,
                    'file_path': result.file_path,
                    'status': result.status,
                    'message': result.message,
                    'details': result.details
                }
                for result in doc_report.results
            ]
        }
        
        # Run link validation
        logger.info("Running link validation...")
        links = self.link_checker.find_all_links()
        link_results = self.link_checker.validate_links(links)
        
        valid_links = sum(1 for r in link_results if r.is_valid)
        invalid_links = len(link_results) - valid_links
        
        self.results['link_validation'] = {
            'total_links': len(link_results),
            'valid_links': valid_links,
            'invalid_links_count': invalid_links,
            'success_rate': f"{(valid_links / len(link_results) * 100):.1f}%" if link_results else "0%",
            'by_type': self._categorize_links_by_type(link_results),
            'invalid_links_details': [
                {
                    'source_file': result.link.source_file,
                    'line_number': result.link.line_number,
                    'link_text': result.link.link_text,
                    'url': result.link.url,
                    'link_type': result.link.link_type,
                    'error_message': result.error_message,
                    'status_code': result.status_code
                }
                for result in link_results if not result.is_valid
            ]
        }
        
        # Run configuration validation
        logger.info("Running configuration validation...")
        config_results = self.config_validator.validate_all_configs()
        
        valid_configs = sum(1 for r in config_results if r.is_valid)
        invalid_configs = len(config_results) - valid_configs
        
        self.results['configuration_validation'] = {
            'total_configurations': len(config_results),
            'valid_configurations': valid_configs,
            'invalid_configurations': invalid_configs,
            'success_rate': f"{(valid_configs / len(config_results) * 100):.1f}%" if config_results else "0%",
            'results': [
                {
                    'file_path': result.file_path,
                    'is_valid': result.is_valid,
                    'format_valid': result.format_valid,
                    'schema_valid': result.schema_valid,
                    'issues': [
                        {
                            'severity': issue.severity,
                            'message': issue.message,
                            'path': issue.path,
                            'details': issue.details
                        }
                        for issue in result.issues
                    ]
                }
                for result in config_results
            ]
        }
        
        # Run completeness validation
        logger.info("Running documentation completeness validation...")
        completeness_analyses = self.completeness_checker.check_all_documentation()
        
        existing_docs = sum(1 for a in completeness_analyses if a.exists)
        missing_docs = len(completeness_analyses) - existing_docs
        avg_score = sum(a.completeness_score for a in completeness_analyses) / len(completeness_analyses) if completeness_analyses else 0
        
        self.results['completeness_validation'] = {
            'total_required_documents': len(completeness_analyses),
            'existing_documents': existing_docs,
            'missing_documents': missing_docs,
            'average_completeness_score': f"{avg_score:.1f}%",
            'document_analyses': [
                {
                    'file_path': analysis.file_path,
                    'exists': analysis.exists,
                    'content_length': analysis.content_length,
                    'completeness_score': analysis.completeness_score,
                    'missing_sections': analysis.missing_sections,
                    'issues_count': len(analysis.issues),
                    'critical_issues': sum(1 for issue in analysis.issues if issue.severity == 'critical'),
                    'major_issues': sum(1 for issue in analysis.issues if issue.severity == 'major'),
                    'minor_issues': sum(1 for issue in analysis.issues if issue.severity == 'minor')
                }
                for analysis in completeness_analyses
            ]
        }
        
        # Calculate overall summary
        self.results['overall_summary'] = self._calculate_overall_summary()
        
        logger.info("Comprehensive validation complete!")
        return self.results
    
    def _categorize_links_by_type(self, link_results) -> Dict[str, Dict[str, int]]:
        """Categorize link validation results by type"""
        by_type = {}
        
        for result in link_results:
            link_type = result.link.link_type
            if link_type not in by_type:
                by_type[link_type] = {'valid': 0, 'invalid': 0, 'total': 0}
            
            by_type[link_type]['total'] += 1
            if result.is_valid:
                by_type[link_type]['valid'] += 1
            else:
                by_type[link_type]['invalid'] += 1
        
        return by_type
    
    def _calculate_overall_summary(self) -> Dict[str, Any]:
        """Calculate overall validation summary"""
        total_checks = 0
        total_passed = 0
        total_failed = 0
        
        # Documentation framework
        doc_results = self.results['documentation_framework']
        total_checks += doc_results['total_checks']
        total_passed += doc_results['passed']
        total_failed += doc_results['failed']
        
        # Link validation
        link_results = self.results['link_validation']
        total_checks += link_results['total_links']
        total_passed += link_results['valid_links']
        total_failed += link_results['invalid_links_count']
        
        # Configuration validation
        config_results = self.results['configuration_validation']
        total_checks += config_results['total_configurations']
        total_passed += config_results['valid_configurations']
        total_failed += config_results['invalid_configurations']
        
        # Completeness validation (count missing docs as failures)
        completeness_results = self.results['completeness_validation']
        total_checks += completeness_results['total_required_documents']
        total_passed += completeness_results['existing_documents']
        total_failed += completeness_results['missing_documents']
        
        success_rate = (total_passed / total_checks * 100) if total_checks > 0 else 0
        
        return {
            'timestamp': self.timestamp,
            'total_checks': total_checks,
            'total_passed': total_passed,
            'total_failed': total_failed,
            'overall_success_rate': f"{success_rate:.1f}%",
            'validation_categories': {
                'documentation_framework': {
                    'status': 'pass' if doc_results['failed'] == 0 else 'fail',
                    'success_rate': doc_results['success_rate']
                },
                'link_validation': {
                    'status': 'pass' if link_results['invalid_links_count'] == 0 else 'fail',
                    'success_rate': link_results['success_rate']
                },
                'configuration_validation': {
                    'status': 'pass' if config_results['invalid_configurations'] == 0 else 'fail',
                    'success_rate': config_results['success_rate']
                },
                'completeness_validation': {
                    'status': 'pass' if completeness_results['missing_documents'] == 0 else 'fail',
                    'average_score': completeness_results['average_completeness_score']
                }
            }
        }
    
    def generate_comprehensive_report(self, output_file: str = None) -> str:
        """Generate a comprehensive validation report"""
        if output_file is None:
            output_file = str(self.project_root / "comprehensive_validation_report.json")
        
        with open(output_file, 'w') as f:
            json.dump(self.results, f, indent=2)
        
        return output_file
    
    def generate_summary_report(self, output_file: str = None) -> str:
        """Generate a human-readable summary report"""
        if output_file is None:
            output_file = str(self.project_root / "validation_summary.md")
        
        summary = self.results['overall_summary']
        
        report_content = f"""# Documentation Validation Summary

**Generated:** {summary['timestamp']}

## Overall Results

- **Total Checks:** {summary['total_checks']}
- **Passed:** {summary['total_passed']}
- **Failed:** {summary['total_failed']}
- **Success Rate:** {summary['overall_success_rate']}

## Validation Categories

### Documentation Framework
- **Status:** {summary['validation_categories']['documentation_framework']['status'].upper()}
- **Success Rate:** {summary['validation_categories']['documentation_framework']['success_rate']}

### Link Validation
- **Status:** {summary['validation_categories']['link_validation']['status'].upper()}
- **Success Rate:** {summary['validation_categories']['link_validation']['success_rate']}

### Configuration Validation
- **Status:** {summary['validation_categories']['configuration_validation']['status'].upper()}
- **Success Rate:** {summary['validation_categories']['configuration_validation']['success_rate']}

### Documentation Completeness
- **Status:** {summary['validation_categories']['completeness_validation']['status'].upper()}
- **Average Score:** {summary['validation_categories']['completeness_validation']['average_score']}

## Detailed Results

### Failed Link Validation
"""
        
        # Add failed links
        failed_links = self.results['link_validation']['invalid_links_details']
        if failed_links:
            for link in failed_links[:10]:  # Show first 10 failed links
                report_content += f"- `{link['source_file']}:{link['line_number']}` - {link['url']} ({link['error_message']})\n"
            if len(failed_links) > 10:
                report_content += f"- ... and {len(failed_links) - 10} more failed links\n"
        else:
            report_content += "No failed links found.\n"
        
        report_content += "\n### Configuration Issues\n"
        
        # Add configuration issues
        config_issues = []
        for config in self.results['configuration_validation']['results']:
            if not config['is_valid']:
                config_issues.extend([
                    f"- `{config['file_path']}` - {issue['message']}"
                    for issue in config['issues']
                    if issue['severity'] == 'error'
                ])
        
        if config_issues:
            for issue in config_issues[:10]:  # Show first 10 issues
                report_content += issue + "\n"
            if len(config_issues) > 10:
                report_content += f"- ... and {len(config_issues) - 10} more configuration issues\n"
        else:
            report_content += "No configuration issues found.\n"
        
        report_content += "\n### Missing Documentation\n"
        
        # Add missing documentation
        missing_docs = [
            doc for doc in self.results['completeness_validation']['document_analyses']
            if not doc['exists']
        ]
        
        if missing_docs:
            for doc in missing_docs:
                report_content += f"- `{doc['file_path']}` - Required documentation missing\n"
        else:
            report_content += "All required documentation files exist.\n"
        
        report_content += f"""
## Recommendations

Based on the validation results, here are the recommended actions:

"""
        
        # Generate recommendations
        recommendations = []
        
        if failed_links:
            recommendations.append("Fix broken links in documentation")
        
        if config_issues:
            recommendations.append("Resolve configuration file syntax and validation errors")
        
        if missing_docs:
            recommendations.append("Create missing required documentation files")
        
        low_score_docs = [
            doc for doc in self.results['completeness_validation']['document_analyses']
            if doc['exists'] and doc['completeness_score'] < 70
        ]
        if low_score_docs:
            recommendations.append("Improve documentation with low completeness scores")
        
        if not recommendations:
            recommendations.append("All validation checks passed! Documentation is in good shape.")
        
        for i, rec in enumerate(recommendations, 1):
            report_content += f"{i}. {rec}\n"
        
        with open(output_file, 'w') as f:
            f.write(report_content)
        
        return output_file


def main():
    """Main entry point for comprehensive documentation validation"""
    parser = argparse.ArgumentParser(description="Run comprehensive documentation validation")
    parser.add_argument("--project-root", default=".", help="Project root directory")
    parser.add_argument("--output-json", help="Output file for JSON report")
    parser.add_argument("--output-summary", help="Output file for summary report")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    parser.add_argument("--fail-on-errors", action="store_true", help="Exit with error code if validation fails")
    
    args = parser.parse_args()
    
    # Configure logging
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    try:
        # Run comprehensive validation
        validator = MasterDocumentationValidator(args.project_root)
        results = validator.run_all_validations()
        
        # Generate reports
        json_report = validator.generate_comprehensive_report(args.output_json)
        summary_report = validator.generate_summary_report(args.output_summary)
        
        # Print summary
        summary = results['overall_summary']
        print(f"\n{'='*60}")
        print("DOCUMENTATION VALIDATION SUMMARY")
        print(f"{'='*60}")
        print(f"Total Checks: {summary['total_checks']}")
        print(f"Passed: {summary['total_passed']}")
        print(f"Failed: {summary['total_failed']}")
        print(f"Success Rate: {summary['overall_success_rate']}")
        print(f"\nDetailed JSON report: {json_report}")
        print(f"Summary report: {summary_report}")
        
        # Print category results
        print(f"\n{'Category Results:'}")
        for category, result in summary['validation_categories'].items():
            status_icon = "✓" if result['status'] == 'pass' else "✗"
            category_name = category.replace('_', ' ').title()
            if 'success_rate' in result:
                print(f"  {status_icon} {category_name}: {result['success_rate']}")
            else:
                print(f"  {status_icon} {category_name}: {result['average_score']}")
        
        # Exit with appropriate code
        if args.fail_on_errors and summary['total_failed'] > 0:
            print(f"\nValidation failed with {summary['total_failed']} errors.")
            sys.exit(1)
        else:
            print(f"\nValidation completed successfully!")
            sys.exit(0)
    
    except Exception as e:
        logger.error(f"Validation failed with error: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()