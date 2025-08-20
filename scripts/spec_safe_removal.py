#!/usr/bin/env python3
"""
Safe Spec Directory Removal Tool

This script provides safe removal of obsolete spec directories while preserving
important information and maintaining data integrity.
"""

import os
import json
import shutil
import re
from pathlib import Path
from typing import Dict, List, Optional, Set
from dataclasses import dataclass, asdict
from datetime import datetime
import logging
import hashlib


@dataclass
class RemovalCandidate:
    """Represents a spec directory candidate for removal."""
    name: str
    path: Path
    size_bytes: int
    last_modified: datetime
    contains_important_info: bool
    important_files: List[str]
    dependencies: List[str]
    safety_score: float  # 0.0 (unsafe) to 1.0 (safe to remove)
    removal_recommendation: str  # SAFE, CAUTION, UNSAFE


class SpecSafeRemoval:
    """Manages safe removal of obsolete spec directories."""
    
    def __init__(self, specs_path: str = ".kiro/specs"):
        self.specs_path = Path(specs_path)
        self.logger = logging.getLogger(__name__)
        
        # Files that indicate important information
        self.important_file_patterns = {
            'design.md': 'Contains architectural decisions and design rationale',
            'requirements.md': 'Contains business requirements and acceptance criteria',
            'tasks.md': 'Contains implementation tasks and progress tracking',
            'archive_info.json': 'Contains archival metadata',
            '*.json': 'May contain configuration or metadata',
            '*.yaml': 'May contain configuration data',
            '*.yml': 'May contain configuration data',
            'README.md': 'Contains documentation',
            'NOTES.md': 'Contains development notes',
            'CHANGELOG.md': 'Contains change history'
        }
        
        # Patterns that indicate dependencies or references
        self.dependency_patterns = [
            r'(?:depends?\s+on|requires?|needs?)\s+([a-zA-Z0-9-_]+)',
            r'(?:see|refer\s+to|reference)\s+([a-zA-Z0-9-_]+)',
            r'(?:spec|specification)[\s-]*([a-zA-Z0-9-_]+)',
            r'\.kiro/specs/([a-zA-Z0-9-_]+)'
        ]
    
    def analyze_removal_candidates(self, candidate_specs: List[str] = None) -> List[RemovalCandidate]:
        """Analyze specs for safe removal."""
        candidates = []
        
        if candidate_specs is None:
            # Analyze all specs in the directory
            candidate_specs = [d.name for d in self.specs_path.iterdir() if d.is_dir()]
        
        for spec_name in candidate_specs:
            spec_path = self.specs_path / spec_name
            if spec_path.exists() and spec_path.is_dir():
                candidate = self._analyze_spec_for_removal(spec_name, spec_path)
                candidates.append(candidate)
        
        return candidates
    
    def _analyze_spec_for_removal(self, spec_name: str, spec_path: Path) -> RemovalCandidate:
        """Analyze a single spec for removal safety."""
        
        # Calculate directory size
        size_bytes = self._calculate_directory_size(spec_path)
        
        # Get last modification time
        last_modified = self._get_last_modified_time(spec_path)
        
        # Check for important files
        important_files = self._find_important_files(spec_path)
        contains_important_info = len(important_files) > 0
        
        # Find dependencies
        dependencies = self._find_dependencies(spec_path)
        
        # Calculate safety score
        safety_score = self._calculate_safety_score(
            spec_path, important_files, dependencies, last_modified
        )
        
        # Generate removal recommendation
        recommendation = self._generate_removal_recommendation(safety_score, important_files, dependencies)
        
        return RemovalCandidate(
            name=spec_name,
            path=spec_path,
            size_bytes=size_bytes,
            last_modified=last_modified,
            contains_important_info=contains_important_info,
            important_files=important_files,
            dependencies=dependencies,
            safety_score=safety_score,
            removal_recommendation=recommendation
        )
    
    def _calculate_directory_size(self, path: Path) -> int:
        """Calculate total size of directory in bytes."""
        total_size = 0
        try:
            for file_path in path.rglob('*'):
                if file_path.is_file():
                    total_size += file_path.stat().st_size
        except (OSError, PermissionError):
            pass
        return total_size
    
    def _get_last_modified_time(self, path: Path) -> datetime:
        """Get the most recent modification time in the directory."""
        latest_time = datetime.fromtimestamp(0)
        
        try:
            for file_path in path.rglob('*'):
                if file_path.is_file():
                    file_time = datetime.fromtimestamp(file_path.stat().st_mtime)
                    if file_time > latest_time:
                        latest_time = file_time
        except (OSError, PermissionError):
            pass
        
        return latest_time
    
    def _find_important_files(self, spec_path: Path) -> List[str]:
        """Find files that contain important information."""
        important_files = []
        
        for file_path in spec_path.rglob('*'):
            if file_path.is_file():
                relative_path = file_path.relative_to(spec_path)
                
                # Check against important file patterns
                for pattern, description in self.important_file_patterns.items():
                    if self._matches_pattern(relative_path.name, pattern):
                        important_files.append(f"{relative_path} ({description})")
                        break
                
                # Check file size - very large files might be important
                try:
                    if file_path.stat().st_size > 10000:  # > 10KB
                        important_files.append(f"{relative_path} (large file: {file_path.stat().st_size} bytes)")
                except (OSError, PermissionError):
                    pass
        
        return important_files
    
    def _matches_pattern(self, filename: str, pattern: str) -> bool:
        """Check if filename matches a pattern (simple glob-like matching)."""
        if '*' in pattern:
            # Simple wildcard matching
            if pattern.startswith('*'):
                return filename.endswith(pattern[1:])
            elif pattern.endswith('*'):
                return filename.startswith(pattern[:-1])
            else:
                # More complex patterns would need proper glob matching
                return pattern.replace('*', '') in filename
        else:
            return filename == pattern
    
    def _find_dependencies(self, spec_path: Path) -> List[str]:
        """Find dependencies or references to other specs."""
        dependencies = set()
        
        for file_path in spec_path.rglob('*.md'):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Search for dependency patterns
                for pattern in self.dependency_patterns:
                    matches = re.findall(pattern, content, re.IGNORECASE)
                    dependencies.update(matches)
                
            except (OSError, UnicodeDecodeError):
                continue
        
        return list(dependencies)
    
    def _calculate_safety_score(self, spec_path: Path, important_files: List[str], 
                               dependencies: List[str], last_modified: datetime) -> float:
        """Calculate a safety score for removal (0.0 = unsafe, 1.0 = safe)."""
        score = 1.0
        
        # Reduce score for important files
        if important_files:
            score -= min(0.4, len(important_files) * 0.1)
        
        # Reduce score for dependencies
        if dependencies:
            score -= min(0.3, len(dependencies) * 0.1)
        
        # Reduce score for recent modifications
        days_since_modified = (datetime.now() - last_modified).days
        if days_since_modified < 30:
            score -= 0.3
        elif days_since_modified < 90:
            score -= 0.2
        elif days_since_modified < 180:
            score -= 0.1
        
        # Check for completion indicators
        tasks_file = spec_path / "tasks.md"
        if tasks_file.exists():
            try:
                with open(tasks_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Count completed vs total tasks
                completed_tasks = len(re.findall(r'^\s*-\s*\[x\]', content, re.MULTILINE))
                total_tasks = len(re.findall(r'^\s*-\s*\[[x\s-]\]', content, re.MULTILINE))
                
                if total_tasks > 0:
                    completion_ratio = completed_tasks / total_tasks
                    if completion_ratio >= 1.0:
                        score += 0.2  # Completed specs are safer to remove
                    elif completion_ratio < 0.1:
                        score += 0.1  # Barely started specs might be safe to remove
            
            except (OSError, UnicodeDecodeError):
                pass
        
        return max(0.0, min(1.0, score))
    
    def _generate_removal_recommendation(self, safety_score: float, 
                                       important_files: List[str], 
                                       dependencies: List[str]) -> str:
        """Generate a removal recommendation based on analysis."""
        
        if safety_score >= 0.8 and not dependencies:
            return "SAFE"
        elif safety_score >= 0.6 and len(dependencies) <= 1:
            return "CAUTION"
        else:
            return "UNSAFE"
    
    def create_preservation_archive(self, candidates: List[RemovalCandidate], 
                                  archive_path: str = None) -> Path:
        """Create an archive of important information before removal."""
        
        if archive_path is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            archive_path = f"spec_removal_archive_{timestamp}"
        
        archive_dir = Path(archive_path)
        archive_dir.mkdir(parents=True, exist_ok=True)
        
        preservation_manifest = {
            'archive_timestamp': datetime.now().isoformat(),
            'preserved_specs': [],
            'preservation_reason': 'Safe removal with information preservation'
        }
        
        for candidate in candidates:
            if candidate.removal_recommendation in ['SAFE', 'CAUTION'] and candidate.important_files:
                # Create spec preservation directory
                spec_archive_dir = archive_dir / candidate.name
                spec_archive_dir.mkdir(exist_ok=True)
                
                # Copy important files
                preserved_files = []
                for important_file_desc in candidate.important_files:
                    # Extract filename from description
                    filename = important_file_desc.split(' (')[0]
                    source_file = candidate.path / filename
                    
                    if source_file.exists():
                        target_file = spec_archive_dir / filename
                        target_file.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(source_file, target_file)
                        preserved_files.append(filename)
                
                # Create preservation metadata
                spec_metadata = {
                    'original_path': str(candidate.path),
                    'removal_timestamp': datetime.now().isoformat(),
                    'safety_score': candidate.safety_score,
                    'preserved_files': preserved_files,
                    'dependencies': candidate.dependencies,
                    'size_bytes': candidate.size_bytes,
                    'last_modified': candidate.last_modified.isoformat()
                }
                
                with open(spec_archive_dir / 'preservation_metadata.json', 'w') as f:
                    json.dump(spec_metadata, f, indent=2)
                
                preservation_manifest['preserved_specs'].append({
                    'name': candidate.name,
                    'files_preserved': len(preserved_files),
                    'metadata': spec_metadata
                })
        
        # Save preservation manifest
        with open(archive_dir / 'preservation_manifest.json', 'w') as f:
            json.dump(preservation_manifest, f, indent=2)
        
        self.logger.info(f"Preservation archive created at: {archive_dir}")
        return archive_dir
    
    def safe_remove_specs(self, candidates: List[RemovalCandidate], 
                         preserve_info: bool = True, dry_run: bool = True) -> Dict:
        """Safely remove spec directories with optional information preservation."""
        
        results = {
            'removed_specs': [],
            'preserved_specs': [],
            'skipped_specs': [],
            'errors': []
        }
        
        if dry_run:
            self.logger.info("DRY RUN MODE - No actual removal will be performed")
        
        # Create preservation archive if requested
        preservation_archive = None
        if preserve_info and not dry_run:
            preservation_archive = self.create_preservation_archive(candidates)
        
        for candidate in candidates:
            try:
                if candidate.removal_recommendation == 'UNSAFE':
                    results['skipped_specs'].append({
                        'name': candidate.name,
                        'reason': 'Unsafe to remove - contains important information or dependencies'
                    })
                    self.logger.warning(f"Skipping {candidate.name}: unsafe to remove")
                    continue
                
                if candidate.removal_recommendation == 'CAUTION':
                    self.logger.warning(f"Removing {candidate.name} with caution")
                
                # Log removal action
                self.logger.info(f"Removing spec directory: {candidate.name}")
                
                if not dry_run:
                    # Actually remove the directory
                    shutil.rmtree(candidate.path)
                    
                    results['removed_specs'].append({
                        'name': candidate.name,
                        'path': str(candidate.path),
                        'size_bytes': candidate.size_bytes,
                        'safety_score': candidate.safety_score
                    })
                    
                    if preserve_info and candidate.important_files:
                        results['preserved_specs'].append(candidate.name)
                
            except Exception as e:
                error_msg = f"Error removing {candidate.name}: {str(e)}"
                results['errors'].append(error_msg)
                self.logger.error(error_msg)
        
        # Add preservation archive info to results
        if preservation_archive:
            results['preservation_archive'] = str(preservation_archive)
        
        return results
    
    def generate_removal_report(self, candidates: List[RemovalCandidate]) -> Dict:
        """Generate a comprehensive removal analysis report."""
        
        report = {
            'analysis_timestamp': datetime.now().isoformat(),
            'total_candidates': len(candidates),
            'safety_analysis': {
                'safe_to_remove': len([c for c in candidates if c.removal_recommendation == 'SAFE']),
                'remove_with_caution': len([c for c in candidates if c.removal_recommendation == 'CAUTION']),
                'unsafe_to_remove': len([c for c in candidates if c.removal_recommendation == 'UNSAFE'])
            },
            'size_analysis': {
                'total_size_bytes': sum(c.size_bytes for c in candidates),
                'average_size_bytes': sum(c.size_bytes for c in candidates) / len(candidates) if candidates else 0,
                'largest_spec': max(candidates, key=lambda c: c.size_bytes).name if candidates else None
            },
            'candidates': [asdict(candidate) for candidate in candidates]
        }
        
        return report
    
    def print_removal_analysis(self, candidates: List[RemovalCandidate]) -> None:
        """Print a human-readable removal analysis."""
        
        print("\n" + "="*60)
        print("SPEC REMOVAL ANALYSIS")
        print("="*60)
        
        print(f"Total candidates analyzed: {len(candidates)}")
        
        # Group by recommendation
        by_recommendation = {}
        for candidate in candidates:
            rec = candidate.removal_recommendation
            if rec not in by_recommendation:
                by_recommendation[rec] = []
            by_recommendation[rec].append(candidate)
        
        for recommendation, specs in by_recommendation.items():
            print(f"\n{recommendation}: {len(specs)} specs")
            for spec in specs:
                print(f"  - {spec.name} (safety: {spec.safety_score:.2f})")
                if spec.important_files:
                    print(f"    Important files: {len(spec.important_files)}")
                if spec.dependencies:
                    print(f"    Dependencies: {', '.join(spec.dependencies)}")
        
        print("\n" + "="*60)


def main():
    """Main function for safe spec removal."""
    removal_tool = SpecSafeRemoval()
    
    # Analyze all specs for removal
    candidates = removal_tool.analyze_removal_candidates()
    
    # Print analysis
    removal_tool.print_removal_analysis(candidates)
    
    # Generate report
    report = removal_tool.generate_removal_report(candidates)
    
    # Save report
    with open('spec_removal_analysis.json', 'w') as f:
        json.dump(report, f, indent=2, default=str)
    
    print(f"\nDetailed analysis saved to: spec_removal_analysis.json")
    
    # Perform safe removal (dry run)
    print("\nPerforming safe removal (dry run)...")
    results = removal_tool.safe_remove_specs(candidates, preserve_info=True, dry_run=True)
    
    print(f"Would remove: {len(results['removed_specs'])} specs")
    print(f"Would preserve info for: {len(results['preserved_specs'])} specs")
    print(f"Would skip: {len(results['skipped_specs'])} specs")


if __name__ == "__main__":
    main()