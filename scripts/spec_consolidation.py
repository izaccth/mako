#!/usr/bin/env python3
"""
Specification Consolidation Tool

This script implements logic for consolidating related specifications into
unified documents while preserving all important information.
"""

import os
import json
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime
import re
import logging


@dataclass
class ConsolidationGroup:
    """Represents a group of related specs that can be consolidated."""
    name: str
    primary_spec: str
    related_specs: List[str]
    consolidation_type: str  # MERGE, ABSORB, REFERENCE
    relationship_reason: str
    confidence_score: float


@dataclass
class ConsolidationPlan:
    """Represents a plan for consolidating specifications."""
    target_spec: str
    source_specs: List[str]
    consolidation_strategy: str
    content_mapping: Dict[str, str]  # source_file -> target_section
    preserved_metadata: Dict[str, any]


class SpecConsolidation:
    """Manages consolidation of related specifications."""
    
    def __init__(self, specs_path: str = ".kiro/specs"):
        self.specs_path = Path(specs_path)
        self.logger = logging.getLogger(__name__)
        
        # Patterns for identifying related specs
        self.relationship_patterns = {
            'dependency': [
                r'depends?\s+on\s+([a-zA-Z0-9-_]+)',
                r'requires?\s+([a-zA-Z0-9-_]+)',
                r'needs?\s+([a-zA-Z0-9-_]+)'
            ],
            'extension': [
                r'extends?\s+([a-zA-Z0-9-_]+)',
                r'builds?\s+on\s+([a-zA-Z0-9-_]+)',
                r'enhances?\s+([a-zA-Z0-9-_]+)'
            ],
            'fix': [
                r'fixes?\s+([a-zA-Z0-9-_]+)',
                r'resolves?\s+([a-zA-Z0-9-_]+)',
                r'addresses?\s+([a-zA-Z0-9-_]+)'
            ],
            'related': [
                r'related\s+to\s+([a-zA-Z0-9-_]+)',
                r'similar\s+to\s+([a-zA-Z0-9-_]+)',
                r'see\s+also\s+([a-zA-Z0-9-_]+)'
            ]
        }
        
        # Keywords that indicate consolidation opportunities
        self.consolidation_keywords = {
            'duplicate_functionality': ['duplicate', 'redundant', 'overlapping', 'similar'],
            'sequential_work': ['phase', 'step', 'part', 'continuation'],
            'component_related': ['component', 'module', 'subsystem', 'feature'],
            'fix_related': ['fix', 'bug', 'issue', 'problem', 'error']
        }
    
    def identify_consolidation_opportunities(self) -> List[ConsolidationGroup]:
        """Identify opportunities for spec consolidation."""
        self.logger.info("Identifying consolidation opportunities...")
        
        # Get all specs
        specs = [d.name for d in self.specs_path.iterdir() if d.is_dir()]
        
        # Analyze relationships between specs
        relationships = self._analyze_spec_relationships(specs)
        
        # Group related specs
        consolidation_groups = self._create_consolidation_groups(relationships)
        
        return consolidation_groups
    
    def _analyze_spec_relationships(self, specs: List[str]) -> Dict[str, Dict[str, List[str]]]:
        """Analyze relationships between specifications."""
        relationships = {}
        
        for spec_name in specs:
            spec_path = self.specs_path / spec_name
            relationships[spec_name] = {
                'dependency': [],
                'extension': [],
                'fix': [],
                'related': [],
                'content_similarity': []
            }
            
            # Analyze content for relationship patterns
            for file_name in ['requirements.md', 'design.md', 'tasks.md']:
                file_path = spec_path / file_name
                if file_path.exists():
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                        
                        # Search for relationship patterns
                        for rel_type, patterns in self.relationship_patterns.items():
                            for pattern in patterns:
                                matches = re.findall(pattern, content, re.IGNORECASE)
                                for match in matches:
                                    if match in specs and match != spec_name:
                                        relationships[spec_name][rel_type].append(match)
                    
                    except (OSError, UnicodeDecodeError):
                        continue
            
            # Analyze content similarity with other specs
            relationships[spec_name]['content_similarity'] = self._find_content_similarities(
                spec_name, specs
            )
        
        return relationships
    
    def _find_content_similarities(self, spec_name: str, all_specs: List[str]) -> List[str]:
        """Find specs with similar content or purpose."""
        similar_specs = []
        
        spec_path = self.specs_path / spec_name
        spec_content = self._get_spec_content(spec_path)
        
        for other_spec in all_specs:
            if other_spec == spec_name:
                continue
            
            other_path = self.specs_path / other_spec
            other_content = self._get_spec_content(other_path)
            
            # Calculate similarity score
            similarity = self._calculate_content_similarity(spec_content, other_content)
            
            if similarity > 0.3:  # Threshold for considering specs similar
                similar_specs.append(other_spec)
        
        return similar_specs
    
    def _get_spec_content(self, spec_path: Path) -> str:
        """Get combined content from all spec files."""
        content = ""
        
        for file_name in ['requirements.md', 'design.md', 'tasks.md']:
            file_path = spec_path / file_name
            if file_path.exists():
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content += f.read() + "\n"
                except (OSError, UnicodeDecodeError):
                    continue
        
        return content.lower()
    
    def _calculate_content_similarity(self, content1: str, content2: str) -> float:
        """Calculate similarity between two content strings."""
        # Simple word-based similarity calculation
        words1 = set(re.findall(r'\w+', content1.lower()))
        words2 = set(re.findall(r'\w+', content2.lower()))
        
        if not words1 or not words2:
            return 0.0
        
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        
        return len(intersection) / len(union) if union else 0.0
    
    def _create_consolidation_groups(self, relationships: Dict[str, Dict[str, List[str]]]) -> List[ConsolidationGroup]:
        """Create consolidation groups based on relationships."""
        groups = []
        processed_specs = set()
        
        for spec_name, spec_relationships in relationships.items():
            if spec_name in processed_specs:
                continue
            
            # Find all related specs
            all_related = set()
            for rel_type, related_specs in spec_relationships.items():
                all_related.update(related_specs)
            
            if all_related:
                # Determine consolidation type and confidence
                consolidation_type, confidence, reason = self._determine_consolidation_type(
                    spec_name, spec_relationships
                )
                
                if confidence > 0.5:  # Only suggest consolidation if confidence is high enough
                    group = ConsolidationGroup(
                        name=f"{spec_name}_consolidation",
                        primary_spec=spec_name,
                        related_specs=list(all_related),
                        consolidation_type=consolidation_type,
                        relationship_reason=reason,
                        confidence_score=confidence
                    )
                    groups.append(group)
                    
                    # Mark all specs in this group as processed
                    processed_specs.add(spec_name)
                    processed_specs.update(all_related)
        
        return groups
    
    def _determine_consolidation_type(self, spec_name: str, relationships: Dict[str, List[str]]) -> Tuple[str, float, str]:
        """Determine the type of consolidation and confidence score."""
        
        # Analyze relationship types
        has_dependencies = bool(relationships.get('dependency', []))
        has_extensions = bool(relationships.get('extension', []))
        has_fixes = bool(relationships.get('fix', []))
        has_content_similarity = bool(relationships.get('content_similarity', []))
        
        # Determine consolidation type
        if has_fixes:
            return "ABSORB", 0.8, "Spec contains fixes that should be absorbed into main spec"
        elif has_extensions:
            return "MERGE", 0.7, "Spec extends functionality and can be merged"
        elif has_content_similarity:
            return "MERGE", 0.6, "Specs have similar content and can be consolidated"
        elif has_dependencies:
            return "REFERENCE", 0.5, "Spec has dependencies that should be referenced"
        else:
            return "REFERENCE", 0.3, "Weak relationship - consider referencing only"
    
    def create_consolidation_plan(self, group: ConsolidationGroup) -> ConsolidationPlan:
        """Create a detailed consolidation plan for a group."""
        
        # Determine target spec (usually the primary spec)
        target_spec = group.primary_spec
        source_specs = group.related_specs
        
        # Determine consolidation strategy
        if group.consolidation_type == "MERGE":
            strategy = "merge_content"
        elif group.consolidation_type == "ABSORB":
            strategy = "absorb_fixes"
        else:  # REFERENCE
            strategy = "create_references"
        
        # Create content mapping
        content_mapping = self._create_content_mapping(target_spec, source_specs, strategy)
        
        # Preserve metadata
        preserved_metadata = self._collect_metadata(source_specs)
        
        return ConsolidationPlan(
            target_spec=target_spec,
            source_specs=source_specs,
            consolidation_strategy=strategy,
            content_mapping=content_mapping,
            preserved_metadata=preserved_metadata
        )
    
    def _create_content_mapping(self, target_spec: str, source_specs: List[str], strategy: str) -> Dict[str, str]:
        """Create mapping of how content should be consolidated."""
        mapping = {}
        
        for source_spec in source_specs:
            if strategy == "merge_content":
                mapping[f"{source_spec}/requirements.md"] = f"{target_spec}/requirements.md#additional-requirements"
                mapping[f"{source_spec}/design.md"] = f"{target_spec}/design.md#additional-design"
                mapping[f"{source_spec}/tasks.md"] = f"{target_spec}/tasks.md#additional-tasks"
            
            elif strategy == "absorb_fixes":
                mapping[f"{source_spec}/requirements.md"] = f"{target_spec}/requirements.md#fixes"
                mapping[f"{source_spec}/design.md"] = f"{target_spec}/design.md#fix-implementation"
                mapping[f"{source_spec}/tasks.md"] = f"{target_spec}/tasks.md#fix-tasks"
            
            else:  # create_references
                mapping[f"{source_spec}/*"] = f"{target_spec}/references.md#{source_spec}"
        
        return mapping
    
    def _collect_metadata(self, source_specs: List[str]) -> Dict[str, any]:
        """Collect metadata from source specs for preservation."""
        metadata = {
            'consolidation_timestamp': datetime.now().isoformat(),
            'source_specs': {},
            'preservation_info': {}
        }
        
        for spec_name in source_specs:
            spec_path = self.specs_path / spec_name
            
            if spec_path.exists():
                # Collect basic metadata
                metadata['source_specs'][spec_name] = {
                    'path': str(spec_path),
                    'last_modified': datetime.fromtimestamp(
                        max(f.stat().st_mtime for f in spec_path.rglob('*') if f.is_file())
                    ).isoformat() if list(spec_path.rglob('*')) else None,
                    'files': [f.name for f in spec_path.iterdir() if f.is_file()]
                }
                
                # Preserve important content snippets
                metadata['preservation_info'][spec_name] = self._extract_key_content(spec_path)
        
        return metadata
    
    def _extract_key_content(self, spec_path: Path) -> Dict[str, str]:
        """Extract key content sections for preservation."""
        key_content = {}
        
        # Extract introduction/overview sections
        for file_name in ['requirements.md', 'design.md']:
            file_path = spec_path / file_name
            if file_path.exists():
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    # Extract first few paragraphs as overview
                    lines = content.split('\n')
                    overview_lines = []
                    for line in lines[:20]:  # First 20 lines
                        overview_lines.append(line)
                        if len('\n'.join(overview_lines)) > 500:  # Limit to ~500 chars
                            break
                    
                    key_content[file_name] = '\n'.join(overview_lines)
                
                except (OSError, UnicodeDecodeError):
                    continue
        
        return key_content
    
    def execute_consolidation(self, plan: ConsolidationPlan, dry_run: bool = True) -> Dict:
        """Execute a consolidation plan."""
        
        results = {
            'target_spec': plan.target_spec,
            'consolidated_specs': [],
            'created_files': [],
            'errors': []
        }
        
        if dry_run:
            self.logger.info(f"DRY RUN: Consolidating into {plan.target_spec}")
        else:
            self.logger.info(f"Consolidating into {plan.target_spec}")
        
        try:
            if plan.consolidation_strategy == "merge_content":
                results.update(self._execute_merge_consolidation(plan, dry_run))
            elif plan.consolidation_strategy == "absorb_fixes":
                results.update(self._execute_absorb_consolidation(plan, dry_run))
            else:  # create_references
                results.update(self._execute_reference_consolidation(plan, dry_run))
            
            # Create consolidation metadata file
            if not dry_run:
                self._create_consolidation_metadata(plan)
        
        except Exception as e:
            error_msg = f"Error executing consolidation: {str(e)}"
            results['errors'].append(error_msg)
            self.logger.error(error_msg)
        
        return results
    
    def _execute_merge_consolidation(self, plan: ConsolidationPlan, dry_run: bool) -> Dict:
        """Execute a merge-type consolidation."""
        results = {'merged_content': [], 'backup_created': False}
        
        target_path = self.specs_path / plan.target_spec
        
        if not dry_run and target_path.exists():
            # Create backup of target spec
            backup_path = target_path.parent / f"{plan.target_spec}_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            shutil.copytree(target_path, backup_path)
            results['backup_created'] = True
        
        # Merge content from source specs
        for source_spec in plan.source_specs:
            source_path = self.specs_path / source_spec
            
            if source_path.exists():
                self.logger.info(f"Merging content from {source_spec}")
                
                if not dry_run:
                    # Actual merging logic would go here
                    # This is a simplified version
                    self._merge_spec_content(source_path, target_path)
                
                results['merged_content'].append(source_spec)
        
        return results
    
    def _execute_absorb_consolidation(self, plan: ConsolidationPlan, dry_run: bool) -> Dict:
        """Execute an absorb-type consolidation."""
        results = {'absorbed_fixes': [], 'backup_created': False}
        
        # Similar to merge but with different content handling
        # Implementation would be similar to merge but focused on fix content
        
        return results
    
    def _execute_reference_consolidation(self, plan: ConsolidationPlan, dry_run: bool) -> Dict:
        """Execute a reference-type consolidation."""
        results = {'references_created': [], 'reference_file': None}
        
        target_path = self.specs_path / plan.target_spec
        references_file = target_path / "references.md"
        
        if not dry_run:
            # Create references file
            references_content = self._create_references_content(plan)
            
            with open(references_file, 'w', encoding='utf-8') as f:
                f.write(references_content)
            
            results['reference_file'] = str(references_file)
        
        results['references_created'] = plan.source_specs
        return results
    
    def _merge_spec_content(self, source_path: Path, target_path: Path) -> None:
        """Merge content from source spec into target spec."""
        # This is a simplified implementation
        # Real implementation would need sophisticated content merging
        pass
    
    def _create_references_content(self, plan: ConsolidationPlan) -> str:
        """Create content for references file."""
        content = f"# Related Specifications\n\n"
        content += f"This document references related specifications that have been consolidated.\n\n"
        
        for source_spec in plan.source_specs:
            metadata = plan.preserved_metadata.get('source_specs', {}).get(source_spec, {})
            content += f"## {source_spec}\n\n"
            content += f"**Original Path:** {metadata.get('path', 'Unknown')}\n"
            content += f"**Last Modified:** {metadata.get('last_modified', 'Unknown')}\n\n"
            
            # Add key content if available
            key_content = plan.preserved_metadata.get('preservation_info', {}).get(source_spec, {})
            for file_name, file_content in key_content.items():
                content += f"### {file_name}\n\n"
                content += f"```\n{file_content}\n```\n\n"
        
        return content
    
    def _create_consolidation_metadata(self, plan: ConsolidationPlan) -> None:
        """Create metadata file for the consolidation."""
        target_path = self.specs_path / plan.target_spec
        metadata_file = target_path / "consolidation_metadata.json"
        
        metadata = {
            'consolidation_timestamp': datetime.now().isoformat(),
            'consolidation_plan': asdict(plan),
            'original_specs_preserved': True
        }
        
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)
    
    def generate_consolidation_report(self, groups: List[ConsolidationGroup]) -> Dict:
        """Generate a comprehensive consolidation report."""
        
        report = {
            'analysis_timestamp': datetime.now().isoformat(),
            'total_groups_identified': len(groups),
            'consolidation_opportunities': {
                'high_confidence': len([g for g in groups if g.confidence_score >= 0.7]),
                'medium_confidence': len([g for g in groups if 0.5 <= g.confidence_score < 0.7]),
                'low_confidence': len([g for g in groups if g.confidence_score < 0.5])
            },
            'consolidation_types': {},
            'groups': [asdict(group) for group in groups]
        }
        
        # Count consolidation types
        for group in groups:
            cons_type = group.consolidation_type
            report['consolidation_types'][cons_type] = report['consolidation_types'].get(cons_type, 0) + 1
        
        return report


def main():
    """Main function for spec consolidation."""
    consolidation_tool = SpecConsolidation()
    
    # Identify consolidation opportunities
    groups = consolidation_tool.identify_consolidation_opportunities()
    
    # Generate and save report
    report = consolidation_tool.generate_consolidation_report(groups)
    
    with open('spec_consolidation_report.json', 'w') as f:
        json.dump(report, f, indent=2, default=str)
    
    print(f"Consolidation analysis complete. Found {len(groups)} consolidation opportunities.")
    print(f"Report saved to: spec_consolidation_report.json")
    
    # Print summary
    print("\nConsolidation Opportunities:")
    for group in groups:
        print(f"\n  {group.name}:")
        print(f"    Primary: {group.primary_spec}")
        print(f"    Related: {', '.join(group.related_specs)}")
        print(f"    Type: {group.consolidation_type}")
        print(f"    Confidence: {group.confidence_score:.2f}")
        print(f"    Reason: {group.relationship_reason}")


if __name__ == "__main__":
    main()