#!/usr/bin/env python3
"""
Specification Evaluation Tool for Mako Project

This script evaluates existing specs to assess completion status and relevance
for the documentation cleanup process.
"""

import os
import json
from pathlib import Path
from typing import Dict, List, Optional, Set
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
import re


@dataclass
class TaskItem:
    """Represents a task item from a spec."""
    number: str
    description: str
    status: str  # completed, in_progress, not_started
    requirements: List[str]
    sub_tasks: List['TaskItem']


@dataclass
class SpecEvaluation:
    """Represents the evaluation of a specification."""
    name: str
    path: str
    has_requirements: bool
    has_design: bool
    has_tasks: bool
    last_modified: datetime
    completion_percentage: float
    total_tasks: int
    completed_tasks: int
    in_progress_tasks: int
    relevance_score: float
    recommendation: str  # KEEP, ARCHIVE, DELETE
    issues: List[str]
    dependencies: List[str]


class SpecEvaluator:
    """Evaluates specifications for completion status and relevance."""
    
    def __init__(self, specs_path: str = ".kiro/specs"):
        self.specs_path = Path(specs_path)
        self.evaluations: Dict[str, SpecEvaluation] = {}
        
        # Patterns for parsing task status
        self.task_patterns = {
            'completed': re.compile(r'^\s*-\s*\[x\]\s*(.+)', re.IGNORECASE | re.MULTILINE),
            'in_progress': re.compile(r'^\s*-\s*\[-\]\s*(.+)', re.IGNORECASE | re.MULTILINE),
            'not_started': re.compile(r'^\s*-\s*\[\s*\]\s*(.+)', re.IGNORECASE | re.MULTILINE)
        }
        
        # Keywords that indicate active/current relevance
        self.relevance_keywords = {
            'high': ['current', 'active', 'ongoing', 'priority', 'critical', 'urgent'],
            'medium': ['planned', 'future', 'enhancement', 'improvement'],
            'low': ['completed', 'done', 'finished', 'archived', 'deprecated', 'obsolete']
        }
    
    def evaluate_all_specs(self) -> None:
        """Evaluate all specifications in the specs directory."""
        print("Evaluating all specifications...")
        
        if not self.specs_path.exists():
            print(f"Specs directory not found: {self.specs_path}")
            return
        
        for spec_dir in self.specs_path.iterdir():
            if spec_dir.is_dir() and not spec_dir.name.startswith('.'):
                try:
                    evaluation = self._evaluate_spec(spec_dir)
                    self.evaluations[spec_dir.name] = evaluation
                    print(f"Evaluated spec: {spec_dir.name}")
                except Exception as e:
                    print(f"Error evaluating spec {spec_dir.name}: {e}")
    
    def _evaluate_spec(self, spec_dir: Path) -> SpecEvaluation:
        """Evaluate a single specification directory."""
        spec_name = spec_dir.name
        
        # Check for required files
        requirements_file = spec_dir / "requirements.md"
        design_file = spec_dir / "design.md"
        tasks_file = spec_dir / "tasks.md"
        
        has_requirements = requirements_file.exists()
        has_design = design_file.exists()
        has_tasks = tasks_file.exists()
        
        # Get last modification time
        last_modified = self._get_last_modified(spec_dir)
        
        # Analyze tasks if tasks file exists
        completion_percentage = 0.0
        total_tasks = 0
        completed_tasks = 0
        in_progress_tasks = 0
        
        if has_tasks:
            task_analysis = self._analyze_tasks_file(tasks_file)
            completion_percentage = task_analysis['completion_percentage']
            total_tasks = task_analysis['total_tasks']
            completed_tasks = task_analysis['completed_tasks']
            in_progress_tasks = task_analysis['in_progress_tasks']
        
        # Calculate relevance score
        relevance_score = self._calculate_relevance_score(spec_dir, last_modified, completion_percentage)
        
        # Generate recommendation
        recommendation = self._generate_recommendation(
            completion_percentage, relevance_score, last_modified, has_requirements, has_design, has_tasks
        )
        
        # Identify issues
        issues = self._identify_issues(spec_dir, has_requirements, has_design, has_tasks)
        
        # Find dependencies
        dependencies = self._find_dependencies(spec_dir)
        
        return SpecEvaluation(
            name=spec_name,
            path=str(spec_dir),
            has_requirements=has_requirements,
            has_design=has_design,
            has_tasks=has_tasks,
            last_modified=last_modified,
            completion_percentage=completion_percentage,
            total_tasks=total_tasks,
            completed_tasks=completed_tasks,
            in_progress_tasks=in_progress_tasks,
            relevance_score=relevance_score,
            recommendation=recommendation,
            issues=issues,
            dependencies=dependencies
        )
    
    def _get_last_modified(self, spec_dir: Path) -> datetime:
        """Get the last modification time of any file in the spec directory."""
        latest_time = datetime.fromtimestamp(0)
        
        for file_path in spec_dir.rglob("*"):
            if file_path.is_file():
                file_time = datetime.fromtimestamp(file_path.stat().st_mtime)
                if file_time > latest_time:
                    latest_time = file_time
        
        return latest_time
    
    def _analyze_tasks_file(self, tasks_file: Path) -> Dict:
        """Analyze the tasks file to determine completion status."""
        try:
            with open(tasks_file, 'r', encoding='utf-8') as f:
                content = f.read()
        except Exception:
            return {
                'completion_percentage': 0.0,
                'total_tasks': 0,
                'completed_tasks': 0,
                'in_progress_tasks': 0
            }
        
        completed_matches = self.task_patterns['completed'].findall(content)
        in_progress_matches = self.task_patterns['in_progress'].findall(content)
        not_started_matches = self.task_patterns['not_started'].findall(content)
        
        completed_tasks = len(completed_matches)
        in_progress_tasks = len(in_progress_matches)
        not_started_tasks = len(not_started_matches)
        total_tasks = completed_tasks + in_progress_tasks + not_started_tasks
        
        completion_percentage = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0.0
        
        return {
            'completion_percentage': completion_percentage,
            'total_tasks': total_tasks,
            'completed_tasks': completed_tasks,
            'in_progress_tasks': in_progress_tasks
        }
    
    def _calculate_relevance_score(self, spec_dir: Path, last_modified: datetime, completion_percentage: float) -> float:
        """Calculate a relevance score for the specification."""
        score = 0.0
        
        # Time-based scoring (more recent = more relevant)
        days_since_modified = (datetime.now() - last_modified).days
        if days_since_modified < 30:
            score += 0.4
        elif days_since_modified < 90:
            score += 0.3
        elif days_since_modified < 180:
            score += 0.2
        else:
            score += 0.1
        
        # Completion-based scoring
        if completion_percentage >= 100:
            score += 0.1  # Completed specs are less relevant for active work
        elif completion_percentage >= 50:
            score += 0.3  # Partially completed specs are moderately relevant
        elif completion_percentage > 0:
            score += 0.4  # Started specs are quite relevant
        else:
            score += 0.2  # Unstarted specs have some relevance
        
        # Content-based scoring
        content_score = self._analyze_spec_content_relevance(spec_dir)
        score += content_score * 0.3
        
        return min(score, 1.0)
    
    def _analyze_spec_content_relevance(self, spec_dir: Path) -> float:
        """Analyze the content of spec files for relevance keywords."""
        content_score = 0.5  # Default neutral score
        
        for file_path in spec_dir.glob("*.md"):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read().lower()
                
                # Check for relevance keywords
                for level, keywords in self.relevance_keywords.items():
                    for keyword in keywords:
                        if keyword in content:
                            if level == 'high':
                                content_score += 0.2
                            elif level == 'medium':
                                content_score += 0.1
                            elif level == 'low':
                                content_score -= 0.1
                
            except Exception:
                continue
        
        return max(0.0, min(content_score, 1.0))
    
    def _generate_recommendation(self, completion_percentage: float, relevance_score: float, 
                               last_modified: datetime, has_requirements: bool, 
                               has_design: bool, has_tasks: bool) -> str:
        """Generate a recommendation for what to do with the spec."""
        
        # If spec is incomplete (missing core files), recommend deletion
        if not (has_requirements and has_design and has_tasks):
            return "DELETE"
        
        # If spec is 100% complete and old, recommend archiving
        if completion_percentage >= 100:
            days_old = (datetime.now() - last_modified).days
            if days_old > 90:  # More than 3 months old
                return "ARCHIVE"
            else:
                return "KEEP"  # Recently completed, might still be relevant
        
        # If spec has high relevance, keep it
        if relevance_score >= 0.7:
            return "KEEP"
        
        # If spec is very old and low relevance, archive it
        days_old = (datetime.now() - last_modified).days
        if days_old > 180 and relevance_score < 0.4:
            return "ARCHIVE"
        
        # Default to keeping specs that don't clearly fall into other categories
        return "KEEP"
    
    def _identify_issues(self, spec_dir: Path, has_requirements: bool, 
                        has_design: bool, has_tasks: bool) -> List[str]:
        """Identify issues with the specification."""
        issues = []
        
        if not has_requirements:
            issues.append("Missing requirements.md file")
        
        if not has_design:
            issues.append("Missing design.md file")
        
        if not has_tasks:
            issues.append("Missing tasks.md file")
        
        # Check for empty files
        for filename in ["requirements.md", "design.md", "tasks.md"]:
            file_path = spec_dir / filename
            if file_path.exists():
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read().strip()
                    if len(content) < 100:  # Very short files might be incomplete
                        issues.append(f"{filename} appears to be incomplete (very short)")
                except Exception:
                    issues.append(f"Cannot read {filename}")
        
        return issues
    
    def _find_dependencies(self, spec_dir: Path) -> List[str]:
        """Find dependencies mentioned in the specification."""
        dependencies = []
        
        for file_path in spec_dir.glob("*.md"):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Look for references to other specs or components
                # This is a simple pattern - could be enhanced
                spec_refs = re.findall(r'(?:spec|specification)[\s-]*([a-zA-Z0-9-]+)', content, re.IGNORECASE)
                dependencies.extend(spec_refs)
                
            except Exception:
                continue
        
        return list(set(dependencies))
    
    def generate_report(self) -> Dict:
        """Generate a comprehensive evaluation report."""
        report = {
            'evaluation_timestamp': datetime.now().isoformat(),
            'total_specs_evaluated': len(self.evaluations),
            'recommendations': {
                'KEEP': 0,
                'ARCHIVE': 0,
                'DELETE': 0
            },
            'completion_stats': {
                'fully_completed': 0,
                'partially_completed': 0,
                'not_started': 0
            },
            'specs': {name: asdict(eval_data) for name, eval_data in self.evaluations.items()}
        }
        
        # Calculate summary statistics
        for evaluation in self.evaluations.values():
            report['recommendations'][evaluation.recommendation] += 1
            
            if evaluation.completion_percentage >= 100:
                report['completion_stats']['fully_completed'] += 1
            elif evaluation.completion_percentage > 0:
                report['completion_stats']['partially_completed'] += 1
            else:
                report['completion_stats']['not_started'] += 1
        
        return report
    
    def save_report(self, output_path: str = "spec_evaluation_report.json") -> None:
        """Save the evaluation report to a file."""
        report = self.generate_report()
        
        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        print(f"Spec evaluation report saved to: {output_path}")
    
    def print_summary(self) -> None:
        """Print a summary of the evaluation results."""
        print("\n" + "="*60)
        print("SPECIFICATION EVALUATION SUMMARY")
        print("="*60)
        print(f"Total specs evaluated: {len(self.evaluations)}")
        
        # Count recommendations
        recommendations = {}
        for evaluation in self.evaluations.values():
            rec = evaluation.recommendation
            recommendations[rec] = recommendations.get(rec, 0) + 1
        
        print("\nRecommendations:")
        for rec, count in sorted(recommendations.items()):
            print(f"  {rec}: {count}")
        
        print("\nSpec Details:")
        for name, evaluation in sorted(self.evaluations.items()):
            print(f"\n  {name}:")
            print(f"    Completion: {evaluation.completion_percentage:.1f}%")
            print(f"    Relevance: {evaluation.relevance_score:.2f}")
            print(f"    Recommendation: {evaluation.recommendation}")
            print(f"    Last Modified: {evaluation.last_modified.strftime('%Y-%m-%d')}")
            if evaluation.issues:
                print(f"    Issues: {', '.join(evaluation.issues)}")
        
        print("\n" + "="*60)
    
    def get_specs_by_recommendation(self, recommendation: str) -> List[SpecEvaluation]:
        """Get all specs with a specific recommendation."""
        return [eval_data for eval_data in self.evaluations.values() 
                if eval_data.recommendation == recommendation]


def main():
    """Main function to run the spec evaluation."""
    evaluator = SpecEvaluator()
    
    # Perform evaluation
    evaluator.evaluate_all_specs()
    
    # Generate and save report
    evaluator.save_report()
    evaluator.print_summary()
    
    # Print specific recommendations
    print("\nSpecs recommended for archival:")
    archive_specs = evaluator.get_specs_by_recommendation("ARCHIVE")
    for spec in archive_specs:
        print(f"  - {spec.name} (completed: {spec.completion_percentage:.1f}%)")
    
    print("\nSpecs recommended for deletion:")
    delete_specs = evaluator.get_specs_by_recommendation("DELETE")
    for spec in delete_specs:
        print(f"  - {spec.name} (issues: {', '.join(spec.issues)})")


if __name__ == "__main__":
    main()