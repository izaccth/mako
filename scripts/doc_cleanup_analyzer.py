#!/usr/bin/env python3
"""
Documentation Cleanup Analysis Orchestrator

This script coordinates all documentation analysis tools to provide a comprehensive
assessment before beginning the cleanup process.
"""

import os
import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List

# Add the scripts directory to the path so we can import our modules
sys.path.insert(0, str(Path(__file__).parent))

from doc_analyzer import DocumentationAnalyzer
from spec_evaluator import SpecEvaluator
from backup_creator import BackupCreator


class DocumentationCleanupAnalyzer:
    """Orchestrates comprehensive documentation analysis and backup creation."""
    
    def __init__(self, create_backup: bool = True):
        self.create_backup = create_backup
        self.analysis_results = {}
        self.backup_path = None
        
    def run_full_analysis(self) -> Dict:
        """Run complete analysis of documentation and specs."""
        print("="*80)
        print("MAKO DOCUMENTATION CLEANUP ANALYSIS")
        print("="*80)
        print(f"Analysis started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        # Step 1: Create backup if requested
        if self.create_backup:
            print("Step 1: Creating backup of current state...")
            self._create_backup()
            print()
        
        # Step 2: Analyze documentation files
        print("Step 2: Analyzing documentation files...")
        self._analyze_documentation()
        print()
        
        # Step 3: Evaluate specifications
        print("Step 3: Evaluating specifications...")
        self._evaluate_specifications()
        print()
        
        # Step 4: Generate comprehensive report
        print("Step 4: Generating comprehensive report...")
        comprehensive_report = self._generate_comprehensive_report()
        print()
        
        # Step 5: Save results
        print("Step 5: Saving analysis results...")
        self._save_results(comprehensive_report)
        print()
        
        # Step 6: Print summary and recommendations
        print("Step 6: Analysis summary and recommendations...")
        self._print_summary_and_recommendations(comprehensive_report)
        
        return comprehensive_report
    
    def _create_backup(self) -> None:
        """Create a backup of the current documentation state."""
        try:
            backup_creator = BackupCreator()
            self.backup_path = backup_creator.create_backup(compress=True)
            
            # Verify backup
            if backup_creator.verify_backup():
                print(f"✓ Backup created and verified: {self.backup_path}")
            else:
                print("⚠ Backup created but verification failed")
                
        except Exception as e:
            print(f"✗ Error creating backup: {e}")
            self.backup_path = None
    
    def _analyze_documentation(self) -> None:
        """Analyze all documentation files."""
        try:
            analyzer = DocumentationAnalyzer()
            
            # Perform analysis
            analyzer.scan_documentation_files()
            analyzer.check_consistency()
            analyzer.check_external_links()
            
            # Store results
            self.analysis_results['documentation'] = analyzer.generate_report()
            
            print(f"✓ Analyzed {len(analyzer.doc_files)} documentation files")
            print(f"✓ Found {len(analyzer.issues)} issues")
            
        except Exception as e:
            print(f"✗ Error analyzing documentation: {e}")
            self.analysis_results['documentation'] = {'error': str(e)}
    
    def _evaluate_specifications(self) -> None:
        """Evaluate all specifications."""
        try:
            evaluator = SpecEvaluator()
            
            # Perform evaluation
            evaluator.evaluate_all_specs()
            
            # Store results
            self.analysis_results['specifications'] = evaluator.generate_report()
            
            print(f"✓ Evaluated {len(evaluator.evaluations)} specifications")
            
            # Print quick summary of recommendations
            recommendations = self.analysis_results['specifications']['recommendations']
            for action, count in recommendations.items():
                if count > 0:
                    print(f"  - {action}: {count} specs")
                    
        except Exception as e:
            print(f"✗ Error evaluating specifications: {e}")
            self.analysis_results['specifications'] = {'error': str(e)}
    
    def _generate_comprehensive_report(self) -> Dict:
        """Generate a comprehensive analysis report."""
        report = {
            'analysis_metadata': {
                'timestamp': datetime.now().isoformat(),
                'backup_created': self.backup_path is not None,
                'backup_path': self.backup_path,
                'analysis_version': '1.0.0'
            },
            'documentation_analysis': self.analysis_results.get('documentation', {}),
            'specification_evaluation': self.analysis_results.get('specifications', {}),
            'cleanup_recommendations': self._generate_cleanup_recommendations(),
            'priority_actions': self._identify_priority_actions(),
            'risk_assessment': self._assess_cleanup_risks()
        }
        
        return report
    
    def _generate_cleanup_recommendations(self) -> Dict:
        """Generate specific cleanup recommendations based on analysis."""
        recommendations = {
            'immediate_actions': [],
            'consolidation_opportunities': [],
            'archival_candidates': [],
            'deletion_candidates': [],
            'update_priorities': []
        }
        
        # Documentation-based recommendations
        doc_analysis = self.analysis_results.get('documentation', {})
        if 'issues_by_type' in doc_analysis:
            issues = doc_analysis['issues_by_type']
            
            if issues.get('broken_internal_link', 0) > 0:
                recommendations['immediate_actions'].append(
                    f"Fix {issues['broken_internal_link']} broken internal links"
                )
            
            if issues.get('outdated_reference', 0) > 0:
                recommendations['update_priorities'].append(
                    f"Update {issues['outdated_reference']} outdated references"
                )
            
            if issues.get('duplicate_content', 0) > 0:
                recommendations['consolidation_opportunities'].append(
                    f"Consolidate {issues['duplicate_content']} files with duplicate content"
                )
        
        # Specification-based recommendations
        spec_analysis = self.analysis_results.get('specifications', {})
        if 'specs' in spec_analysis:
            for spec_name, spec_data in spec_analysis['specs'].items():
                if spec_data['recommendation'] == 'ARCHIVE':
                    recommendations['archival_candidates'].append(
                        f"Archive spec '{spec_name}' ({spec_data['completion_percentage']:.1f}% complete)"
                    )
                elif spec_data['recommendation'] == 'DELETE':
                    recommendations['deletion_candidates'].append(
                        f"Delete spec '{spec_name}' (issues: {', '.join(spec_data['issues'])})"
                    )
        
        return recommendations
    
    def _identify_priority_actions(self) -> List[Dict]:
        """Identify high-priority actions based on analysis."""
        priority_actions = []
        
        # High-priority issues from documentation analysis
        doc_analysis = self.analysis_results.get('documentation', {})
        if 'all_issues' in doc_analysis:
            critical_issues = [
                issue for issue in doc_analysis['all_issues'] 
                if issue.get('severity') in ['high', 'critical']
            ]
            
            for issue in critical_issues[:5]:  # Top 5 critical issues
                priority_actions.append({
                    'type': 'fix_critical_issue',
                    'description': issue['description'],
                    'file': issue['file_path'],
                    'priority': 'high'
                })
        
        # Add README/QUICKSTART consolidation as high priority
        readme_files = []
        if 'files' in doc_analysis:
            for file_path, file_data in doc_analysis['files'].items():
                if file_data['file_type'] in ['readme', 'quickstart']:
                    readme_files.append(file_path)
        
        if len(readme_files) > 1:
            priority_actions.append({
                'type': 'consolidate_documentation',
                'description': 'Consolidate README and QUICKSTART files',
                'files': readme_files,
                'priority': 'high'
            })
        
        return priority_actions
    
    def _assess_cleanup_risks(self) -> Dict:
        """Assess risks associated with the cleanup process."""
        risks = {
            'data_loss_risk': 'low',
            'broken_references_risk': 'medium',
            'user_confusion_risk': 'low',
            'mitigation_strategies': []
        }
        
        # Assess data loss risk
        if not self.backup_path:
            risks['data_loss_risk'] = 'high'
            risks['mitigation_strategies'].append('Create backup before proceeding')
        
        # Assess broken references risk
        doc_analysis = self.analysis_results.get('documentation', {})
        if doc_analysis.get('total_issues_found', 0) > 10:
            risks['broken_references_risk'] = 'high'
            risks['mitigation_strategies'].append('Fix existing broken links before cleanup')
        
        # Assess user confusion risk
        spec_analysis = self.analysis_results.get('specifications', {})
        active_specs = spec_analysis.get('recommendations', {}).get('KEEP', 0)
        if active_specs > 5:
            risks['user_confusion_risk'] = 'medium'
            risks['mitigation_strategies'].append('Provide clear migration guide for spec changes')
        
        return risks
    
    def _save_results(self, report: Dict) -> None:
        """Save analysis results to files."""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Save comprehensive report
        report_file = f"doc_cleanup_analysis_{timestamp}.json"
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        print(f"✓ Comprehensive report saved: {report_file}")
        
        # Save individual component reports
        if 'documentation_analysis' in report:
            doc_file = f"documentation_analysis_{timestamp}.json"
            with open(doc_file, 'w') as f:
                json.dump(report['documentation_analysis'], f, indent=2, default=str)
            print(f"✓ Documentation analysis saved: {doc_file}")
        
        if 'specification_evaluation' in report:
            spec_file = f"specification_evaluation_{timestamp}.json"
            with open(spec_file, 'w') as f:
                json.dump(report['specification_evaluation'], f, indent=2, default=str)
            print(f"✓ Specification evaluation saved: {spec_file}")
    
    def _print_summary_and_recommendations(self, report: Dict) -> None:
        """Print analysis summary and recommendations."""
        print("="*80)
        print("ANALYSIS SUMMARY AND RECOMMENDATIONS")
        print("="*80)
        
        # Documentation summary
        doc_analysis = report.get('documentation_analysis', {})
        if doc_analysis:
            print(f"Documentation Files: {doc_analysis.get('total_files_analyzed', 0)}")
            print(f"Issues Found: {doc_analysis.get('total_issues_found', 0)}")
            
            issues_by_severity = doc_analysis.get('issues_by_severity', {})
            if issues_by_severity:
                print("Issue Severity Breakdown:")
                for severity, count in sorted(issues_by_severity.items()):
                    print(f"  {severity.capitalize()}: {count}")
        
        print()
        
        # Specification summary
        spec_analysis = report.get('specification_evaluation', {})
        if spec_analysis:
            print(f"Specifications Evaluated: {spec_analysis.get('total_specs_evaluated', 0)}")
            
            recommendations = spec_analysis.get('recommendations', {})
            if recommendations:
                print("Spec Recommendations:")
                for action, count in sorted(recommendations.items()):
                    print(f"  {action}: {count}")
        
        print()
        
        # Priority actions
        priority_actions = report.get('priority_actions', [])
        if priority_actions:
            print("HIGH PRIORITY ACTIONS:")
            for i, action in enumerate(priority_actions, 1):
                print(f"{i}. {action['description']}")
                if 'file' in action:
                    print(f"   File: {action['file']}")
                elif 'files' in action:
                    print(f"   Files: {', '.join(action['files'])}")
        
        print()
        
        # Risk assessment
        risks = report.get('risk_assessment', {})
        if risks:
            print("RISK ASSESSMENT:")
            print(f"Data Loss Risk: {risks.get('data_loss_risk', 'unknown').upper()}")
            print(f"Broken References Risk: {risks.get('broken_references_risk', 'unknown').upper()}")
            print(f"User Confusion Risk: {risks.get('user_confusion_risk', 'unknown').upper()}")
            
            mitigation = risks.get('mitigation_strategies', [])
            if mitigation:
                print("\nMitigation Strategies:")
                for strategy in mitigation:
                    print(f"  - {strategy}")
        
        print()
        print("="*80)
        print("Analysis complete. Review the recommendations above before proceeding with cleanup.")
        print("="*80)


def main():
    """Main function to run the comprehensive analysis."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Comprehensive documentation cleanup analysis")
    parser.add_argument("--no-backup", action="store_true", help="Skip backup creation")
    parser.add_argument("--output-dir", type=str, default=".", help="Output directory for reports")
    
    args = parser.parse_args()
    
    # Change to output directory if specified
    if args.output_dir != ".":
        os.makedirs(args.output_dir, exist_ok=True)
        os.chdir(args.output_dir)
    
    # Run analysis
    analyzer = DocumentationCleanupAnalyzer(create_backup=not args.no_backup)
    
    try:
        report = analyzer.run_full_analysis()
        print("\n✓ Analysis completed successfully!")
        return 0
    except Exception as e:
        print(f"\n✗ Analysis failed: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())