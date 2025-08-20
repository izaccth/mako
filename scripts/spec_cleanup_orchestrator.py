#!/usr/bin/env python3
"""
Specification Cleanup Orchestrator

This script orchestrates the complete spec cleanup and archival process,
integrating all the individual tools into a cohesive workflow.
"""

import os
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
import logging

# Import our cleanup tools
from spec_cleanup_archival import SpecCleanupArchival
from spec_safe_removal import SpecSafeRemoval
from spec_consolidation import SpecConsolidation
from archive_structure_creator import ArchiveStructureCreator


class SpecCleanupOrchestrator:
    """Orchestrates the complete specification cleanup process."""
    
    def __init__(self, specs_path: str = ".kiro/specs", archive_path: str = ".kiro/archive"):
        self.specs_path = Path(specs_path)
        self.archive_path = Path(archive_path)
        
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
        
        # Initialize tools
        self.cleanup_archival = SpecCleanupArchival(specs_path, archive_path)
        self.safe_removal = SpecSafeRemoval(specs_path)
        self.consolidation = SpecConsolidation(specs_path)
        self.archive_creator = ArchiveStructureCreator(archive_path)
        
        # Workflow state
        self.workflow_state = {
            'started': False,
            'archive_created': False,
            'evaluation_completed': False,
            'consolidation_analyzed': False,
            'cleanup_planned': False,
            'backups_created': False,
            'cleanup_executed': False,
            'completed': False
        }
    
    def execute_full_cleanup_workflow(self, dry_run: bool = True, interactive: bool = True) -> Dict:
        """Execute the complete cleanup workflow."""
        
        self.logger.info("Starting comprehensive spec cleanup workflow...")
        self.workflow_state['started'] = True
        
        workflow_results = {
            'workflow_id': f"cleanup_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            'started': datetime.now().isoformat(),
            'dry_run': dry_run,
            'interactive': interactive,
            'steps': {},
            'summary': {},
            'errors': []
        }
        
        try:
            # Step 1: Create archive structure
            self.logger.info("Step 1: Creating archive structure...")
            archive_result = self._step_create_archive_structure()
            workflow_results['steps']['archive_creation'] = archive_result
            
            # Step 2: Evaluate specifications
            self.logger.info("Step 2: Evaluating specifications...")
            evaluation_result = self._step_evaluate_specifications()
            workflow_results['steps']['evaluation'] = evaluation_result
            
            # Step 3: Analyze consolidation opportunities
            self.logger.info("Step 3: Analyzing consolidation opportunities...")
            consolidation_result = self._step_analyze_consolidation()
            workflow_results['steps']['consolidation'] = consolidation_result
            
            # Step 4: Plan cleanup actions
            self.logger.info("Step 4: Planning cleanup actions...")
            planning_result = self._step_plan_cleanup()
            workflow_results['steps']['planning'] = planning_result
            
            # Step 5: Create backups
            self.logger.info("Step 5: Creating backups...")
            backup_result = self._step_create_backups()
            workflow_results['steps']['backups'] = backup_result
            
            # Step 6: Execute cleanup (with confirmation if interactive)
            if interactive and not dry_run:
                proceed = self._get_user_confirmation()
            else:
                proceed = not interactive  # Auto-proceed if not interactive
            
            if proceed:
                self.logger.info("Step 6: Executing cleanup...")
                cleanup_result = self._step_execute_cleanup(dry_run)
                workflow_results['steps']['cleanup'] = cleanup_result
            else:
                self.logger.info("Step 6: Cleanup cancelled by user")
                workflow_results['steps']['cleanup'] = {'status': 'cancelled', 'reason': 'User cancelled'}
            
            # Step 7: Generate final report
            self.logger.info("Step 7: Generating final report...")
            report_result = self._step_generate_final_report(workflow_results)
            workflow_results['steps']['final_report'] = report_result
            
            # Mark workflow as completed
            self.workflow_state['completed'] = True
            workflow_results['completed'] = datetime.now().isoformat()
            workflow_results['status'] = 'completed'
            
        except Exception as e:
            error_msg = f"Workflow failed: {str(e)}"
            self.logger.error(error_msg)
            workflow_results['errors'].append(error_msg)
            workflow_results['status'] = 'failed'
            workflow_results['failed'] = datetime.now().isoformat()
        
        # Generate summary
        workflow_results['summary'] = self._generate_workflow_summary(workflow_results)
        
        return workflow_results
    
    def _step_create_archive_structure(self) -> Dict:
        """Step 1: Create archive structure."""
        try:
            self.archive_creator.create_archive_structure()
            validation_issues = self.archive_creator.validate_archive_structure()
            
            self.workflow_state['archive_created'] = True
            
            return {
                'status': 'success',
                'archive_path': str(self.archive_path),
                'validation_issues': validation_issues,
                'structure_valid': not any(validation_issues.values())
            }
        
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def _step_evaluate_specifications(self) -> Dict:
        """Step 2: Evaluate specifications."""
        try:
            self.cleanup_archival.evaluate_and_plan_cleanup()
            
            self.workflow_state['evaluation_completed'] = True
            
            return {
                'status': 'success',
                'evaluations': {
                    name: {
                        'completion_percentage': eval_data.completion_percentage,
                        'recommendation': eval_data.recommendation,
                        'relevance_score': eval_data.relevance_score
                    }
                    for name, eval_data in self.cleanup_archival.evaluator.evaluations.items()
                },
                'total_specs': len(self.cleanup_archival.evaluator.evaluations)
            }
        
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def _step_analyze_consolidation(self) -> Dict:
        """Step 3: Analyze consolidation opportunities."""
        try:
            consolidation_groups = self.consolidation.identify_consolidation_opportunities()
            
            self.workflow_state['consolidation_analyzed'] = True
            
            return {
                'status': 'success',
                'consolidation_groups': len(consolidation_groups),
                'high_confidence_groups': len([g for g in consolidation_groups if g.confidence_score >= 0.7]),
                'groups': [
                    {
                        'name': group.name,
                        'primary_spec': group.primary_spec,
                        'related_specs': group.related_specs,
                        'confidence_score': group.confidence_score,
                        'consolidation_type': group.consolidation_type
                    }
                    for group in consolidation_groups
                ]
            }
        
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def _step_plan_cleanup(self) -> Dict:
        """Step 4: Plan cleanup actions."""
        try:
            # Analyze removal candidates
            removal_candidates = self.safe_removal.analyze_removal_candidates()
            
            self.workflow_state['cleanup_planned'] = True
            
            # Summarize planned actions
            actions_summary = {}
            for action in self.cleanup_archival.actions:
                action_type = action.action
                actions_summary[action_type] = actions_summary.get(action_type, 0) + 1
            
            return {
                'status': 'success',
                'planned_actions': actions_summary,
                'removal_analysis': {
                    'total_candidates': len(removal_candidates),
                    'safe_to_remove': len([c for c in removal_candidates if c.removal_recommendation == 'SAFE']),
                    'remove_with_caution': len([c for c in removal_candidates if c.removal_recommendation == 'CAUTION']),
                    'unsafe_to_remove': len([c for c in removal_candidates if c.removal_recommendation == 'UNSAFE'])
                },
                'actions': [
                    {
                        'spec_name': action.spec_name,
                        'action': action.action,
                        'reason': action.reason,
                        'target_location': action.target_location
                    }
                    for action in self.cleanup_archival.actions
                ]
            }
        
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def _step_create_backups(self) -> Dict:
        """Step 5: Create backups."""
        try:
            self.cleanup_archival.create_backups()
            
            self.workflow_state['backups_created'] = True
            
            return {
                'status': 'success',
                'backup_created': True,
                'backup_timestamp': datetime.now().isoformat()
            }
        
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def _step_execute_cleanup(self, dry_run: bool) -> Dict:
        """Step 6: Execute cleanup."""
        try:
            cleanup_results = self.cleanup_archival.execute_cleanup(dry_run=dry_run)
            
            if not dry_run:
                self.workflow_state['cleanup_executed'] = True
            
            return {
                'status': 'success',
                'dry_run': dry_run,
                'executed_actions': len([a for a in self.cleanup_archival.actions if a.executed]),
                'total_actions': len(self.cleanup_archival.actions)
            }
        
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def _step_generate_final_report(self, workflow_results: Dict) -> Dict:
        """Step 7: Generate final report."""
        try:
            # Generate comprehensive report
            cleanup_report = self.cleanup_archival.generate_cleanup_report()
            archive_report = self.archive_creator.generate_archive_report()
            
            # Save reports
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            
            cleanup_report_path = f"spec_cleanup_comprehensive_report_{timestamp}.json"
            with open(cleanup_report_path, 'w') as f:
                json.dump(cleanup_report, f, indent=2, default=str)
            
            archive_report_path = f"archive_structure_report_{timestamp}.json"
            with open(archive_report_path, 'w') as f:
                json.dump(archive_report, f, indent=2, default=str)
            
            workflow_report_path = f"spec_cleanup_workflow_report_{timestamp}.json"
            with open(workflow_report_path, 'w') as f:
                json.dump(workflow_results, f, indent=2, default=str)
            
            return {
                'status': 'success',
                'reports_generated': {
                    'cleanup_report': cleanup_report_path,
                    'archive_report': archive_report_path,
                    'workflow_report': workflow_report_path
                }
            }
        
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def _get_user_confirmation(self) -> bool:
        """Get user confirmation for proceeding with cleanup."""
        print("\n" + "="*60)
        print("CLEANUP CONFIRMATION")
        print("="*60)
        print("The cleanup plan has been prepared and backups have been created.")
        print("Review the planned actions above.")
        print("\nDo you want to proceed with the actual cleanup? (y/N): ", end="")
        
        try:
            response = input().strip().lower()
            return response in ['y', 'yes']
        except (EOFError, KeyboardInterrupt):
            return False
    
    def _generate_workflow_summary(self, workflow_results: Dict) -> Dict:
        """Generate a summary of the workflow execution."""
        summary = {
            'total_steps': len(workflow_results.get('steps', {})),
            'successful_steps': len([
                step for step in workflow_results.get('steps', {}).values()
                if step.get('status') == 'success'
            ]),
            'failed_steps': len([
                step for step in workflow_results.get('steps', {}).values()
                if step.get('status') == 'error'
            ]),
            'workflow_status': workflow_results.get('status', 'unknown'),
            'errors_encountered': len(workflow_results.get('errors', [])),
            'dry_run': workflow_results.get('dry_run', True)
        }
        
        # Add specific metrics if available
        if 'evaluation' in workflow_results.get('steps', {}):
            eval_step = workflow_results['steps']['evaluation']
            if eval_step.get('status') == 'success':
                summary['specs_evaluated'] = eval_step.get('total_specs', 0)
        
        if 'planning' in workflow_results.get('steps', {}):
            plan_step = workflow_results['steps']['planning']
            if plan_step.get('status') == 'success':
                summary['planned_actions'] = plan_step.get('planned_actions', {})
        
        return summary
    
    def print_workflow_summary(self, workflow_results: Dict) -> None:
        """Print a human-readable workflow summary."""
        print("\n" + "="*60)
        print("SPEC CLEANUP WORKFLOW SUMMARY")
        print("="*60)
        
        summary = workflow_results.get('summary', {})
        
        print(f"Workflow Status: {summary.get('workflow_status', 'Unknown').upper()}")
        print(f"Execution Mode: {'DRY RUN' if summary.get('dry_run', True) else 'LIVE EXECUTION'}")
        print(f"Steps Completed: {summary.get('successful_steps', 0)}/{summary.get('total_steps', 0)}")
        
        if summary.get('errors_encountered', 0) > 0:
            print(f"Errors Encountered: {summary.get('errors_encountered')}")
        
        if 'specs_evaluated' in summary:
            print(f"Specifications Evaluated: {summary['specs_evaluated']}")
        
        if 'planned_actions' in summary:
            print("Planned Actions:")
            for action_type, count in summary['planned_actions'].items():
                print(f"  {action_type}: {count}")
        
        # Print step details
        print("\nStep Details:")
        for step_name, step_result in workflow_results.get('steps', {}).items():
            status = step_result.get('status', 'unknown')
            print(f"  {step_name}: {status.upper()}")
            if status == 'error':
                print(f"    Error: {step_result.get('error', 'Unknown error')}")
        
        # Print report locations
        if 'final_report' in workflow_results.get('steps', {}):
            final_step = workflow_results['steps']['final_report']
            if final_step.get('status') == 'success':
                reports = final_step.get('reports_generated', {})
                if reports:
                    print("\nGenerated Reports:")
                    for report_type, report_path in reports.items():
                        print(f"  {report_type}: {report_path}")
        
        print("\n" + "="*60)


def main():
    """Main function for the spec cleanup orchestrator."""
    
    # Parse command line arguments (simple version)
    dry_run = '--dry-run' in sys.argv or '-d' in sys.argv
    non_interactive = '--non-interactive' in sys.argv or '-n' in sys.argv
    
    print("Mako Specification Cleanup Orchestrator")
    print("="*50)
    print(f"Mode: {'DRY RUN' if dry_run else 'LIVE EXECUTION'}")
    print(f"Interactive: {'No' if non_interactive else 'Yes'}")
    print()
    
    # Create orchestrator
    orchestrator = SpecCleanupOrchestrator()
    
    # Execute workflow
    results = orchestrator.execute_full_cleanup_workflow(
        dry_run=dry_run,
        interactive=not non_interactive
    )
    
    # Print summary
    orchestrator.print_workflow_summary(results)
    
    # Exit with appropriate code
    if results.get('status') == 'completed':
        print("Workflow completed successfully!")
        sys.exit(0)
    else:
        print("Workflow failed or was cancelled.")
        sys.exit(1)


if __name__ == "__main__":
    main()