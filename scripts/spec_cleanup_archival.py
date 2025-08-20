#!/usr/bin/env python3
"""
Specification Cleanup and Archival System for Mako Project

This script implements a comprehensive system for evaluating, archiving, and cleaning up
completed or obsolete specifications while preserving important historical information.
"""

import os
import json
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime
import re
import tarfile
import logging

# Import the existing spec evaluator
from spec_evaluator import SpecEvaluator, SpecEvaluation


@dataclass
class ArchiveAction:
    """Represents an action to be taken on a specification."""
    spec_name: str
    action: str  # ARCHIVE, DELETE, CONSOLIDATE, KEEP
    reason: str
    target_location: Optional[str] = None
    consolidation_target: Optional[str] = None
    backup_created: bool = False
    executed: bool = False


@dataclass
class ArchiveStructure:
    """Defines the structure for archived specifications."""
    archive_root: Path
    completed_specs: Path
    obsolete_specs: Path
    consolidated_specs: Path
    metadata_file: Path


class SpecCleanupArchival:
    """Manages the cleanup and archival of specifications."""
    
    def __init__(self, specs_path: str = ".kiro/specs", archive_path: str = ".kiro/archive"):
        self.specs_path = Path(specs_path)
        self.archive_path = Path(archive_path)
        self.evaluator = SpecEvaluator(specs_path)
        self.actions: List[ArchiveAction] = []
        
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
        
        # Initialize archive structure
        self.archive_structure = self._create_archive_structure()
        
        # Specs that should be archived based on task requirements
        self.target_specs_for_archival = {
            'mako': 'Completed main application implementation',
            'config-monitoring-fix': 'Completed monitoring configuration fix',
            'test-failure-fixes': 'Partially completed - evaluate for archival',
            'uv-migration': 'Completed migration to uv package manager'
        }
    
    def _create_archive_structure(self) -> ArchiveStructure:
        """Create the archive directory structure."""
        archive_root = self.archive_path
        completed_specs = archive_root / "completed"
        obsolete_specs = archive_root / "obsolete"
        consolidated_specs = archive_root / "consolidated"
        metadata_file = archive_root / "archive_metadata.json"
        
        return ArchiveStructure(
            archive_root=archive_root,
            completed_specs=completed_specs,
            obsolete_specs=obsolete_specs,
            consolidated_specs=consolidated_specs,
            metadata_file=metadata_file
        )
    
    def evaluate_and_plan_cleanup(self) -> None:
        """Evaluate all specs and create cleanup plan."""
        self.logger.info("Starting specification evaluation and cleanup planning...")
        
        # Run evaluation
        self.evaluator.evaluate_all_specs()
        
        # Create cleanup actions based on evaluation
        self._create_cleanup_actions()
        
        # Log the plan
        self._log_cleanup_plan()
    
    def _create_cleanup_actions(self) -> None:
        """Create cleanup actions based on spec evaluations."""
        self.actions = []
        
        for spec_name, evaluation in self.evaluator.evaluations.items():
            action = self._determine_action(spec_name, evaluation)
            self.actions.append(action)
    
    def _determine_action(self, spec_name: str, evaluation: SpecEvaluation) -> ArchiveAction:
        """Determine the appropriate action for a specification."""
        
        # Check if this is one of the target specs mentioned in the task
        if spec_name in self.target_specs_for_archival:
            if evaluation.completion_percentage >= 100:
                return ArchiveAction(
                    spec_name=spec_name,
                    action="ARCHIVE",
                    reason=f"Completed spec: {self.target_specs_for_archival[spec_name]}",
                    target_location=str(self.archive_structure.completed_specs / spec_name)
                )
            elif evaluation.completion_percentage >= 50:
                return ArchiveAction(
                    spec_name=spec_name,
                    action="ARCHIVE",
                    reason=f"Substantially completed spec: {self.target_specs_for_archival[spec_name]}",
                    target_location=str(self.archive_structure.completed_specs / spec_name)
                )
        
        # Use existing evaluation recommendation
        if evaluation.recommendation == "ARCHIVE":
            target_dir = (self.archive_structure.completed_specs 
                         if evaluation.completion_percentage >= 100 
                         else self.archive_structure.obsolete_specs)
            
            return ArchiveAction(
                spec_name=spec_name,
                action="ARCHIVE",
                reason=f"Evaluation recommendation: {evaluation.recommendation}",
                target_location=str(target_dir / spec_name)
            )
        
        elif evaluation.recommendation == "DELETE":
            return ArchiveAction(
                spec_name=spec_name,
                action="DELETE",
                reason=f"Incomplete or invalid spec: {', '.join(evaluation.issues)}"
            )
        
        else:  # KEEP
            return ArchiveAction(
                spec_name=spec_name,
                action="KEEP",
                reason="Active or relevant specification"
            )
    
    def _log_cleanup_plan(self) -> None:
        """Log the cleanup plan for review."""
        self.logger.info("\n" + "="*60)
        self.logger.info("SPECIFICATION CLEANUP PLAN")
        self.logger.info("="*60)
        
        action_counts = {}
        for action in self.actions:
            action_counts[action.action] = action_counts.get(action.action, 0) + 1
        
        self.logger.info(f"Total specs: {len(self.actions)}")
        for action_type, count in sorted(action_counts.items()):
            self.logger.info(f"  {action_type}: {count}")
        
        self.logger.info("\nDetailed Actions:")
        for action in self.actions:
            self.logger.info(f"\n  {action.spec_name}:")
            self.logger.info(f"    Action: {action.action}")
            self.logger.info(f"    Reason: {action.reason}")
            if action.target_location:
                self.logger.info(f"    Target: {action.target_location}")
    
    def create_backups(self) -> None:
        """Create backups before performing any cleanup actions."""
        self.logger.info("Creating backups before cleanup...")
        
        backup_dir = Path("backups") / f"spec_cleanup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        backup_dir.mkdir(parents=True, exist_ok=True)
        
        # Create backup of entire specs directory
        specs_backup = backup_dir / "specs_backup"
        shutil.copytree(self.specs_path, specs_backup)
        
        # Create backup manifest
        manifest = {
            'backup_timestamp': datetime.now().isoformat(),
            'original_specs_path': str(self.specs_path),
            'backup_location': str(specs_backup),
            'planned_actions': [asdict(action) for action in self.actions]
        }
        
        with open(backup_dir / "backup_manifest.json", 'w') as f:
            json.dump(manifest, f, indent=2)
        
        self.logger.info(f"Backup created at: {backup_dir}")
        
        # Mark all actions as having backups created
        for action in self.actions:
            action.backup_created = True
    
    def execute_cleanup(self, dry_run: bool = True) -> None:
        """Execute the cleanup plan."""
        if dry_run:
            self.logger.info("DRY RUN MODE - No actual changes will be made")
        else:
            self.logger.info("EXECUTING CLEANUP - Making actual changes")
        
        # Ensure archive structure exists
        if not dry_run:
            self._ensure_archive_structure()
        
        # Execute each action
        for action in self.actions:
            if action.action == "ARCHIVE":
                self._execute_archive_action(action, dry_run)
            elif action.action == "DELETE":
                self._execute_delete_action(action, dry_run)
            elif action.action == "CONSOLIDATE":
                self._execute_consolidate_action(action, dry_run)
            # KEEP actions require no execution
        
        # Update archive metadata
        if not dry_run:
            self._update_archive_metadata()
        
        self.logger.info("Cleanup execution completed")
    
    def _ensure_archive_structure(self) -> None:
        """Ensure the archive directory structure exists."""
        for path in [
            self.archive_structure.archive_root,
            self.archive_structure.completed_specs,
            self.archive_structure.obsolete_specs,
            self.archive_structure.consolidated_specs
        ]:
            path.mkdir(parents=True, exist_ok=True)
    
    def _execute_archive_action(self, action: ArchiveAction, dry_run: bool) -> None:
        """Execute an archive action."""
        source_path = self.specs_path / action.spec_name
        target_path = Path(action.target_location)
        
        self.logger.info(f"Archiving {action.spec_name} to {target_path}")
        
        if not dry_run:
            if source_path.exists():
                # Create target directory
                target_path.parent.mkdir(parents=True, exist_ok=True)
                
                # Move the spec directory
                shutil.move(str(source_path), str(target_path))
                
                # Create archive info file
                archive_info = {
                    'archived_timestamp': datetime.now().isoformat(),
                    'original_location': str(source_path),
                    'archive_reason': action.reason,
                    'spec_evaluation': asdict(self.evaluator.evaluations.get(action.spec_name))
                }
                
                with open(target_path / "archive_info.json", 'w') as f:
                    json.dump(archive_info, f, indent=2)
                
                action.executed = True
                self.logger.info(f"Successfully archived {action.spec_name}")
            else:
                self.logger.warning(f"Source path does not exist: {source_path}")
    
    def _execute_delete_action(self, action: ArchiveAction, dry_run: bool) -> None:
        """Execute a delete action."""
        source_path = self.specs_path / action.spec_name
        
        self.logger.info(f"Deleting {action.spec_name} (reason: {action.reason})")
        
        if not dry_run:
            if source_path.exists():
                shutil.rmtree(source_path)
                action.executed = True
                self.logger.info(f"Successfully deleted {action.spec_name}")
            else:
                self.logger.warning(f"Source path does not exist: {source_path}")
    
    def _execute_consolidate_action(self, action: ArchiveAction, dry_run: bool) -> None:
        """Execute a consolidate action."""
        # This would be implemented for consolidating related specs
        # For now, just log the action
        self.logger.info(f"Consolidating {action.spec_name} (not implemented yet)")
    
    def _update_archive_metadata(self) -> None:
        """Update the archive metadata file."""
        metadata = {
            'last_cleanup': datetime.now().isoformat(),
            'archive_structure': {
                'completed_specs': str(self.archive_structure.completed_specs),
                'obsolete_specs': str(self.archive_structure.obsolete_specs),
                'consolidated_specs': str(self.archive_structure.consolidated_specs)
            },
            'executed_actions': [
                asdict(action) for action in self.actions if action.executed
            ],
            'cleanup_summary': {
                'total_actions': len(self.actions),
                'executed_actions': len([a for a in self.actions if a.executed]),
                'archived_specs': len([a for a in self.actions if a.action == "ARCHIVE" and a.executed]),
                'deleted_specs': len([a for a in self.actions if a.action == "DELETE" and a.executed])
            }
        }
        
        with open(self.archive_structure.metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        self.logger.info(f"Archive metadata updated: {self.archive_structure.metadata_file}")
    
    def generate_cleanup_report(self) -> Dict:
        """Generate a comprehensive cleanup report."""
        report = {
            'cleanup_timestamp': datetime.now().isoformat(),
            'specs_evaluated': len(self.evaluator.evaluations),
            'actions_planned': len(self.actions),
            'actions_executed': len([a for a in self.actions if a.executed]),
            'evaluation_summary': self.evaluator.generate_report(),
            'cleanup_actions': [asdict(action) for action in self.actions],
            'archive_structure': {
                'archive_root': str(self.archive_structure.archive_root),
                'completed_specs': str(self.archive_structure.completed_specs),
                'obsolete_specs': str(self.archive_structure.obsolete_specs),
                'consolidated_specs': str(self.archive_structure.consolidated_specs)
            }
        }
        
        return report
    
    def save_cleanup_report(self, output_path: str = "spec_cleanup_report.json") -> None:
        """Save the cleanup report to a file."""
        report = self.generate_cleanup_report()
        
        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        self.logger.info(f"Cleanup report saved to: {output_path}")
    
    def list_archived_specs(self) -> Dict[str, List[str]]:
        """List all archived specifications by category."""
        archived_specs = {
            'completed': [],
            'obsolete': [],
            'consolidated': []
        }
        
        if self.archive_structure.archive_root.exists():
            for category in archived_specs.keys():
                category_path = self.archive_structure.archive_root / category
                if category_path.exists():
                    archived_specs[category] = [
                        d.name for d in category_path.iterdir() if d.is_dir()
                    ]
        
        return archived_specs
    
    def restore_spec(self, spec_name: str, category: str = None) -> bool:
        """Restore an archived specification back to active specs."""
        # Find the spec in archives
        if category:
            search_paths = [self.archive_structure.archive_root / category / spec_name]
        else:
            search_paths = [
                self.archive_structure.completed_specs / spec_name,
                self.archive_structure.obsolete_specs / spec_name,
                self.archive_structure.consolidated_specs / spec_name
            ]
        
        for archive_path in search_paths:
            if archive_path.exists():
                target_path = self.specs_path / spec_name
                
                if target_path.exists():
                    self.logger.error(f"Cannot restore {spec_name}: target already exists")
                    return False
                
                shutil.move(str(archive_path), str(target_path))
                
                # Remove archive info file if it exists
                archive_info_file = target_path / "archive_info.json"
                if archive_info_file.exists():
                    archive_info_file.unlink()
                
                self.logger.info(f"Successfully restored {spec_name}")
                return True
        
        self.logger.error(f"Archived spec not found: {spec_name}")
        return False


def main():
    """Main function to run the spec cleanup and archival system."""
    cleanup_system = SpecCleanupArchival()
    
    # Evaluate and plan cleanup
    cleanup_system.evaluate_and_plan_cleanup()
    
    # Create backups
    cleanup_system.create_backups()
    
    # Execute cleanup (dry run first)
    print("\n" + "="*60)
    print("PERFORMING DRY RUN")
    print("="*60)
    cleanup_system.execute_cleanup(dry_run=True)
    
    # Ask for confirmation before actual execution
    print("\n" + "="*60)
    print("Review the dry run results above.")
    print("Do you want to proceed with the actual cleanup? (y/N): ", end="")
    
    # For automated execution, we'll skip the interactive prompt
    # In a real scenario, you might want to enable this
    proceed = False  # input().strip().lower() == 'y'
    
    if proceed:
        print("\nExecuting actual cleanup...")
        cleanup_system.execute_cleanup(dry_run=False)
    else:
        print("\nCleanup cancelled. No changes were made.")
    
    # Generate and save report
    cleanup_system.save_cleanup_report()
    
    # Print summary
    print("\n" + "="*60)
    print("CLEANUP SUMMARY")
    print("="*60)
    
    archived_specs = cleanup_system.list_archived_specs()
    for category, specs in archived_specs.items():
        print(f"{category.title()} specs: {len(specs)}")
        for spec in specs:
            print(f"  - {spec}")


if __name__ == "__main__":
    main()