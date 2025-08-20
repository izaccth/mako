#!/usr/bin/env python3
"""
Documentation Analysis Tool for Mako Project

This script scans all documentation files and identifies inconsistencies,
outdated references, and broken links as part of the documentation cleanup process.
"""

import os
import re
import json
import hashlib
from pathlib import Path
from typing import Dict, List, Set, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime
import urllib.request
import urllib.error


@dataclass
class DocumentationIssue:
    """Represents an issue found in documentation."""
    file_path: str
    issue_type: str
    description: str
    line_number: Optional[int] = None
    severity: str = "medium"  # low, medium, high, critical


@dataclass
class DocumentationFile:
    """Represents a documentation file and its metadata."""
    path: str
    file_type: str
    last_modified: datetime
    content_hash: str
    word_count: int
    references: List[str]
    external_links: List[str]
    issues: List[DocumentationIssue]


class DocumentationAnalyzer:
    """Analyzes documentation files for inconsistencies and issues."""
    
    def __init__(self, root_path: str = "."):
        self.root_path = Path(root_path)
        self.doc_files: Dict[str, DocumentationFile] = {}
        self.issues: List[DocumentationIssue] = []
        
        # Patterns for different types of content
        self.link_patterns = {
            'internal': re.compile(r'\[([^\]]+)\]\(([^)]+\.md[^)]*)\)'),
            'external': re.compile(r'\[([^\]]+)\]\((https?://[^)]+)\)'),
            'relative': re.compile(r'\[([^\]]+)\]\(([^)]+)\)')
        }
        
        # Patterns for outdated references
        self.outdated_patterns = {
            'pip_install': re.compile(r'pip\s+install', re.IGNORECASE),
            'python_version': re.compile(r'python\s*3\.[0-9]+', re.IGNORECASE),
            'old_commands': re.compile(r'(setup\.py|easy_install)', re.IGNORECASE),
            'deprecated_tools': re.compile(r'(virtualenv\s|pipenv)', re.IGNORECASE)
        }
        
        # File extensions to analyze
        self.doc_extensions = {'.md', '.rst', '.txt'}
        
    def scan_documentation_files(self) -> None:
        """Scan all documentation files in the project."""
        print("Scanning documentation files...")
        
        for file_path in self._find_documentation_files():
            try:
                doc_file = self._analyze_file(file_path)
                self.doc_files[str(file_path)] = doc_file
                print(f"Analyzed: {file_path}")
            except Exception as e:
                issue = DocumentationIssue(
                    file_path=str(file_path),
                    issue_type="analysis_error",
                    description=f"Failed to analyze file: {str(e)}",
                    severity="high"
                )
                self.issues.append(issue)
                print(f"Error analyzing {file_path}: {e}")
    
    def _find_documentation_files(self) -> List[Path]:
        """Find all documentation files in the project."""
        doc_files = []
        
        # Skip certain directories
        skip_dirs = {'.git', '.venv', '__pycache__', 'node_modules', '.pytest_cache', 'htmlcov', 'dist'}
        
        for root, dirs, files in os.walk(self.root_path):
            # Remove skip directories from dirs list to prevent walking into them
            dirs[:] = [d for d in dirs if d not in skip_dirs]
            
            for file in files:
                file_path = Path(root) / file
                if file_path.suffix.lower() in self.doc_extensions:
                    doc_files.append(file_path)
        
        return doc_files
    
    def _analyze_file(self, file_path: Path) -> DocumentationFile:
        """Analyze a single documentation file."""
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        # Calculate file metadata
        stat = file_path.stat()
        last_modified = datetime.fromtimestamp(stat.st_mtime)
        content_hash = hashlib.md5(content.encode()).hexdigest()
        word_count = len(content.split())
        
        # Extract references and links
        references = self._extract_internal_references(content)
        external_links = self._extract_external_links(content)
        
        # Find issues in this file
        file_issues = self._find_file_issues(file_path, content)
        
        return DocumentationFile(
            path=str(file_path),
            file_type=self._determine_file_type(file_path),
            last_modified=last_modified,
            content_hash=content_hash,
            word_count=word_count,
            references=references,
            external_links=external_links,
            issues=file_issues
        )
    
    def _determine_file_type(self, file_path: Path) -> str:
        """Determine the type of documentation file."""
        name = file_path.name.lower()
        
        if name == 'readme.md':
            return 'readme'
        elif 'quickstart' in name:
            return 'quickstart'
        elif 'setup' in name or 'install' in name:
            return 'setup'
        elif 'config' in name:
            return 'configuration'
        elif 'deploy' in name:
            return 'deployment'
        elif 'troubleshoot' in name:
            return 'troubleshooting'
        elif file_path.parts and '.kiro' in file_path.parts and 'specs' in file_path.parts:
            return 'spec'
        else:
            return 'general'
    
    def _extract_internal_references(self, content: str) -> List[str]:
        """Extract internal file references from content."""
        references = []
        
        # Find markdown links to other files
        for match in self.link_patterns['internal'].finditer(content):
            ref_path = match.group(2)
            if not ref_path.startswith('http'):
                references.append(ref_path)
        
        # Find relative path references
        for match in self.link_patterns['relative'].finditer(content):
            ref_path = match.group(2)
            if not ref_path.startswith('http') and ('/' in ref_path or ref_path.endswith('.md')):
                references.append(ref_path)
        
        return list(set(references))
    
    def _extract_external_links(self, content: str) -> List[str]:
        """Extract external links from content."""
        links = []
        
        for match in self.link_patterns['external'].finditer(content):
            links.append(match.group(2))
        
        return list(set(links))
    
    def _find_file_issues(self, file_path: Path, content: str) -> List[DocumentationIssue]:
        """Find issues in a specific file."""
        issues = []
        lines = content.split('\n')
        
        # Check for outdated references
        for line_num, line in enumerate(lines, 1):
            for pattern_name, pattern in self.outdated_patterns.items():
                if pattern.search(line):
                    issues.append(DocumentationIssue(
                        file_path=str(file_path),
                        issue_type="outdated_reference",
                        description=f"Found outdated reference: {pattern_name}",
                        line_number=line_num,
                        severity="medium"
                    ))
        
        # Check for broken internal references
        for ref in self._extract_internal_references(content):
            if not self._validate_internal_reference(file_path, ref):
                issues.append(DocumentationIssue(
                    file_path=str(file_path),
                    issue_type="broken_internal_link",
                    description=f"Broken internal reference: {ref}",
                    severity="high"
                ))
        
        return issues
    
    def _validate_internal_reference(self, source_file: Path, ref_path: str) -> bool:
        """Validate that an internal reference exists."""
        # Handle relative paths
        if ref_path.startswith('./') or ref_path.startswith('../'):
            target_path = (source_file.parent / ref_path).resolve()
        else:
            target_path = (self.root_path / ref_path).resolve()
        
        return target_path.exists()
    
    def check_consistency(self) -> None:
        """Check for consistency issues across documentation files."""
        print("Checking consistency across documentation files...")
        
        # Find duplicate content
        self._find_duplicate_content()
        
        # Check for conflicting information
        self._check_conflicting_information()
        
        # Validate cross-references
        self._validate_cross_references()
    
    def _find_duplicate_content(self) -> None:
        """Find duplicate content across files."""
        content_hashes = {}
        
        for file_path, doc_file in self.doc_files.items():
            if doc_file.content_hash in content_hashes:
                self.issues.append(DocumentationIssue(
                    file_path=file_path,
                    issue_type="duplicate_content",
                    description=f"Duplicate content found in: {content_hashes[doc_file.content_hash]}",
                    severity="medium"
                ))
            else:
                content_hashes[doc_file.content_hash] = file_path
    
    def _check_conflicting_information(self) -> None:
        """Check for conflicting information between files."""
        # This is a simplified check - in practice, you'd want more sophisticated analysis
        setup_files = [f for f in self.doc_files.values() if f.file_type in ['readme', 'quickstart', 'setup']]
        
        if len(setup_files) > 1:
            self.issues.append(DocumentationIssue(
                file_path="multiple_files",
                issue_type="potential_conflict",
                description=f"Multiple setup/readme files found: {[f.path for f in setup_files]}",
                severity="medium"
            ))
    
    def _validate_cross_references(self) -> None:
        """Validate cross-references between documentation files."""
        all_file_paths = set(self.doc_files.keys())
        
        for file_path, doc_file in self.doc_files.items():
            for ref in doc_file.references:
                # Convert relative reference to absolute path for checking
                ref_path = str((Path(file_path).parent / ref).resolve())
                if ref_path not in all_file_paths and not Path(ref_path).exists():
                    self.issues.append(DocumentationIssue(
                        file_path=file_path,
                        issue_type="broken_cross_reference",
                        description=f"Broken cross-reference: {ref}",
                        severity="high"
                    ))
    
    def check_external_links(self) -> None:
        """Check external links for availability."""
        print("Checking external links...")
        
        checked_links = set()
        
        for doc_file in self.doc_files.values():
            for link in doc_file.external_links:
                if link in checked_links:
                    continue
                
                checked_links.add(link)
                
                try:
                    req = urllib.request.Request(link, headers={'User-Agent': 'Mozilla/5.0'})
                    with urllib.request.urlopen(req, timeout=10) as response:
                        if response.status >= 400:
                            self.issues.append(DocumentationIssue(
                                file_path=doc_file.path,
                                issue_type="broken_external_link",
                                description=f"External link returns {response.status}: {link}",
                                severity="medium"
                            ))
                except (urllib.error.URLError, urllib.error.HTTPError, Exception) as e:
                    self.issues.append(DocumentationIssue(
                        file_path=doc_file.path,
                        issue_type="broken_external_link",
                        description=f"External link failed: {link} - {str(e)}",
                        severity="low"
                    ))
    
    def generate_report(self) -> Dict:
        """Generate a comprehensive analysis report."""
        report = {
            'analysis_timestamp': datetime.now().isoformat(),
            'total_files_analyzed': len(self.doc_files),
            'total_issues_found': len(self.issues),
            'files': {path: asdict(doc_file) for path, doc_file in self.doc_files.items()},
            'issues_by_type': {},
            'issues_by_severity': {},
            'all_issues': [asdict(issue) for issue in self.issues]
        }
        
        # Group issues by type and severity
        for issue in self.issues:
            issue_type = issue.issue_type
            severity = issue.severity
            
            if issue_type not in report['issues_by_type']:
                report['issues_by_type'][issue_type] = 0
            report['issues_by_type'][issue_type] += 1
            
            if severity not in report['issues_by_severity']:
                report['issues_by_severity'][severity] = 0
            report['issues_by_severity'][severity] += 1
        
        return report
    
    def save_report(self, output_path: str = "doc_analysis_report.json") -> None:
        """Save the analysis report to a file."""
        report = self.generate_report()
        
        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        print(f"Analysis report saved to: {output_path}")
    
    def print_summary(self) -> None:
        """Print a summary of the analysis results."""
        print("\n" + "="*60)
        print("DOCUMENTATION ANALYSIS SUMMARY")
        print("="*60)
        print(f"Total files analyzed: {len(self.doc_files)}")
        print(f"Total issues found: {len(self.issues)}")
        
        if self.issues:
            print("\nIssues by type:")
            issue_counts = {}
            for issue in self.issues:
                issue_counts[issue.issue_type] = issue_counts.get(issue.issue_type, 0) + 1
            
            for issue_type, count in sorted(issue_counts.items()):
                print(f"  {issue_type}: {count}")
            
            print("\nIssues by severity:")
            severity_counts = {}
            for issue in self.issues:
                severity_counts[issue.severity] = severity_counts.get(issue.severity, 0) + 1
            
            for severity, count in sorted(severity_counts.items()):
                print(f"  {severity}: {count}")
        
        print("\n" + "="*60)


def main():
    """Main function to run the documentation analysis."""
    analyzer = DocumentationAnalyzer()
    
    # Perform analysis
    analyzer.scan_documentation_files()
    analyzer.check_consistency()
    analyzer.check_external_links()
    
    # Generate and save report
    analyzer.save_report()
    analyzer.print_summary()


if __name__ == "__main__":
    main()