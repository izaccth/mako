#!/usr/bin/env python3
"""
Documentation Completeness Checker

This tool ensures that all critical documentation is present and complete,
checking for required sections, proper structure, and comprehensive coverage.
"""

import re
import json
from pathlib import Path
from typing import Dict, List, Set, Optional, Any, Tuple
from dataclasses import dataclass, field
import logging

logger = logging.getLogger(__name__)

@dataclass
class DocumentationRequirement:
    """Defines a documentation requirement"""
    name: str
    description: str
    file_path: str
    required_sections: List[str] = field(default_factory=list)
    optional_sections: List[str] = field(default_factory=list)
    min_content_length: int = 100
    check_code_examples: bool = False
    check_links: bool = False

@dataclass
class CompletenessIssue:
    """Represents a completeness issue"""
    severity: str  # 'critical', 'major', 'minor'
    category: str  # 'missing_file', 'missing_section', 'insufficient_content', etc.
    message: str
    file_path: Optional[str] = None
    section: Optional[str] = None
    details: Optional[Dict[str, Any]] = None

@dataclass
class DocumentationAnalysis:
    """Analysis result for a single document"""
    file_path: str
    exists: bool
    content_length: int
    sections_found: List[str]
    missing_sections: List[str]
    code_examples_count: int
    links_count: int
    issues: List[CompletenessIssue] = field(default_factory=list)
    completeness_score: float = 0.0

class DocumentationCompletenessChecker:
    """Checks documentation completeness against requirements"""
    
    def __init__(self, project_root: str = "."):
        self.project_root = Path(project_root).resolve()
        
        # Define documentation requirements
        self.requirements = self._define_requirements()
        
        # Patterns for extracting sections and content
        self.header_pattern = re.compile(r'^(#{1,6})\s+(.+)$', re.MULTILINE)
        self.code_block_pattern = re.compile(r'```[\s\S]*?```', re.MULTILINE)
        self.inline_code_pattern = re.compile(r'`[^`]+`')
        self.link_pattern = re.compile(r'\[([^\]]*)\]\(([^)]+)\)')
    
    def _define_requirements(self) -> List[DocumentationRequirement]:
        """Define all documentation requirements"""
        return [
            DocumentationRequirement(
                name="Main README",
                description="Primary project documentation",
                file_path="README.md",
                required_sections=[
                    "Mako - Real-time Offline Interpretation System",
                    "Features",
                    "Installation",
                    "Quick Start",
                    "Configuration",
                    "Usage",
                    "Requirements",
                    "License"
                ],
                optional_sections=[
                    "Contributing",
                    "Troubleshooting",
                    "Changelog",
                    "Acknowledgments"
                ],
                min_content_length=2000,
                check_code_examples=True,
                check_links=True
            ),
            
            DocumentationRequirement(
                name="User Manual",
                description="Comprehensive user guide",
                file_path="docs/user/user-manual.md",
                required_sections=[
                    "Introduction",
                    "Getting Started",
                    "Interface Overview",
                    "Configuration",
                    "Audio Setup",
                    "Speech Recognition",
                    "Machine Translation",
                    "Troubleshooting"
                ],
                optional_sections=[
                    "Advanced Features",
                    "Tips and Tricks",
                    "FAQ"
                ],
                min_content_length=3000,
                check_code_examples=True
            ),
            
            DocumentationRequirement(
                name="Installation Guide",
                description="Detailed installation instructions",
                file_path="docs/deployment/installation.md",
                required_sections=[
                    "System Requirements",
                    "Prerequisites",
                    "Installation Steps",
                    "Verification",
                    "Troubleshooting"
                ],
                optional_sections=[
                    "Alternative Installation Methods",
                    "Docker Installation",
                    "Development Installation"
                ],
                min_content_length=1500,
                check_code_examples=True
            ),
            
            DocumentationRequirement(
                name="Configuration Reference",
                description="Complete configuration documentation",
                file_path="docs/deployment/configuration.md",
                required_sections=[
                    "Configuration Overview",
                    "Audio Configuration",
                    "ASR Configuration",
                    "MT Configuration",
                    "GUI Configuration",
                    "Logging Configuration",
                    "Examples"
                ],
                optional_sections=[
                    "Advanced Configuration",
                    "Performance Tuning",
                    "Monitoring Configuration"
                ],
                min_content_length=2500,
                check_code_examples=True
            ),
            
            DocumentationRequirement(
                name="Developer Setup Guide",
                description="Development environment setup",
                file_path="docs/developer/setup.md",
                required_sections=[
                    "Development Environment",
                    "Prerequisites",
                    "Setup Steps",
                    "Running Tests",
                    "Code Style",
                    "Contributing Guidelines"
                ],
                optional_sections=[
                    "IDE Setup",
                    "Debugging",
                    "Performance Profiling"
                ],
                min_content_length=1500,
                check_code_examples=True
            ),
            
            DocumentationRequirement(
                name="Troubleshooting Guide",
                description="Common issues and solutions",
                file_path="docs/user/troubleshooting.md",
                required_sections=[
                    "Common Issues",
                    "Installation Problems",
                    "Audio Issues",
                    "Model Loading Issues",
                    "Performance Issues",
                    "Getting Help"
                ],
                optional_sections=[
                    "Advanced Troubleshooting",
                    "Log Analysis",
                    "System Diagnostics"
                ],
                min_content_length=1000
            ),
            
            DocumentationRequirement(
                name="Production Deployment",
                description="Production deployment guide",
                file_path="docs/deployment/deployment.md",
                required_sections=[
                    "Deployment Overview",
                    "System Requirements",
                    "Installation",
                    "Configuration",
                    "Security Considerations",
                    "Monitoring",
                    "Maintenance"
                ],
                optional_sections=[
                    "Load Balancing",
                    "Backup and Recovery",
                    "Scaling"
                ],
                min_content_length=2000,
                check_code_examples=True
            ),
            
            DocumentationRequirement(
                name="System Requirements",
                description="Hardware and software requirements",
                file_path="docs/deployment/system-requirements.md",
                required_sections=[
                    "Hardware Requirements",
                    "Software Requirements",
                    "Supported Platforms",
                    "Performance Considerations"
                ],
                optional_sections=[
                    "Recommended Configurations",
                    "Minimum vs Recommended",
                    "GPU Requirements"
                ],
                min_content_length=800
            )
        ]
    
    def check_all_documentation(self) -> List[DocumentationAnalysis]:
        """Check completeness of all required documentation"""
        results = []
        
        logger.info(f"Checking {len(self.requirements)} documentation requirements...")
        
        for requirement in self.requirements:
            analysis = self.analyze_document(requirement)
            results.append(analysis)
            
            if analysis.exists:
                logger.info(f"✓ {requirement.name} - Score: {analysis.completeness_score:.1f}%")
            else:
                logger.warning(f"✗ {requirement.name} - Missing")
        
        return results
    
    def analyze_document(self, requirement: DocumentationRequirement) -> DocumentationAnalysis:
        """Analyze a single document against its requirements"""
        file_path = self.project_root / requirement.file_path
        
        analysis = DocumentationAnalysis(
            file_path=requirement.file_path,
            exists=file_path.exists(),
            content_length=0,
            sections_found=[],
            missing_sections=[],
            code_examples_count=0,
            links_count=0
        )
        
        if not analysis.exists:
            analysis.issues.append(CompletenessIssue(
                severity='critical',
                category='missing_file',
                message=f"Required documentation file missing: {requirement.file_path}",
                file_path=requirement.file_path
            ))
            return analysis
        
        try:
            content = file_path.read_text(encoding='utf-8')
            analysis.content_length = len(content)
            
            # Extract sections
            analysis.sections_found = self._extract_sections(content)
            
            # Check for missing required sections
            analysis.missing_sections = self._find_missing_sections(
                analysis.sections_found, requirement.required_sections
            )
            
            # Count code examples
            if requirement.check_code_examples:
                analysis.code_examples_count = self._count_code_examples(content)
            
            # Count links
            if requirement.check_links:
                analysis.links_count = len(self.link_pattern.findall(content))
            
            # Perform detailed analysis
            self._analyze_content_quality(content, requirement, analysis)
            self._check_section_completeness(content, requirement, analysis)
            self._validate_structure(content, requirement, analysis)
            
            # Calculate completeness score
            analysis.completeness_score = self._calculate_completeness_score(requirement, analysis)
        
        except Exception as e:
            analysis.issues.append(CompletenessIssue(
                severity='critical',
                category='read_error',
                message=f"Error reading file: {str(e)}",
                file_path=requirement.file_path
            ))
        
        return analysis
    
    def _extract_sections(self, content: str) -> List[str]:
        """Extract all section headers from markdown content"""
        headers = []
        for match in self.header_pattern.finditer(content):
            level = len(match.group(1))  # Number of # characters
            title = match.group(2).strip()
            headers.append(title)
        return headers
    
    def _find_missing_sections(self, found_sections: List[str], required_sections: List[str]) -> List[str]:
        """Find which required sections are missing"""
        missing = []
        
        for required in required_sections:
            # Check for exact match or partial match (case-insensitive)
            found = any(
                required.lower() in section.lower() or section.lower() in required.lower()
                for section in found_sections
            )
            if not found:
                missing.append(required)
        
        return missing
    
    def _count_code_examples(self, content: str) -> int:
        """Count code blocks and inline code examples"""
        code_blocks = len(self.code_block_pattern.findall(content))
        inline_code = len(self.inline_code_pattern.findall(content))
        return code_blocks + inline_code
    
    def _analyze_content_quality(self, content: str, requirement: DocumentationRequirement, analysis: DocumentationAnalysis):
        """Analyze the quality and completeness of content"""
        
        # Check minimum content length
        if analysis.content_length < requirement.min_content_length:
            analysis.issues.append(CompletenessIssue(
                severity='major',
                category='insufficient_content',
                message=f"Content too short: {analysis.content_length} chars (minimum: {requirement.min_content_length})",
                file_path=requirement.file_path,
                details={
                    'actual_length': analysis.content_length,
                    'required_length': requirement.min_content_length
                }
            ))
        
        # Check for missing required sections
        if analysis.missing_sections:
            analysis.issues.append(CompletenessIssue(
                severity='major',
                category='missing_sections',
                message=f"Missing required sections: {', '.join(analysis.missing_sections)}",
                file_path=requirement.file_path,
                details={'missing_sections': analysis.missing_sections}
            ))
        
        # Check for code examples if required
        if requirement.check_code_examples and analysis.code_examples_count == 0:
            analysis.issues.append(CompletenessIssue(
                severity='minor',
                category='missing_examples',
                message="No code examples found",
                file_path=requirement.file_path
            ))
        
        # Check for placeholder content
        placeholder_patterns = [
            r'TODO',
            r'FIXME',
            r'TBD',
            r'Coming soon',
            r'Under construction',
            r'\[placeholder\]',
            r'\[insert.*\]'
        ]
        
        for pattern in placeholder_patterns:
            if re.search(pattern, content, re.IGNORECASE):
                analysis.issues.append(CompletenessIssue(
                    severity='minor',
                    category='placeholder_content',
                    message=f"Placeholder content found: {pattern}",
                    file_path=requirement.file_path
                ))
    
    def _check_section_completeness(self, content: str, requirement: DocumentationRequirement, analysis: DocumentationAnalysis):
        """Check if sections have adequate content"""
        sections = self._extract_section_content(content)
        
        for section_title, section_content in sections.items():
            section_length = len(section_content.strip())
            
            # Check if section is too short
            if section_length < 50:  # Minimum section length
                analysis.issues.append(CompletenessIssue(
                    severity='minor',
                    category='short_section',
                    message=f"Section '{section_title}' appears incomplete ({section_length} chars)",
                    file_path=requirement.file_path,
                    section=section_title,
                    details={'section_length': section_length}
                ))
    
    def _extract_section_content(self, content: str) -> Dict[str, str]:
        """Extract content for each section"""
        sections = {}
        lines = content.split('\n')
        current_section = None
        current_content = []
        
        for line in lines:
            header_match = self.header_pattern.match(line)
            if header_match:
                # Save previous section
                if current_section:
                    sections[current_section] = '\n'.join(current_content)
                
                # Start new section
                current_section = header_match.group(2).strip()
                current_content = []
            else:
                if current_section:
                    current_content.append(line)
        
        # Save last section
        if current_section:
            sections[current_section] = '\n'.join(current_content)
        
        return sections
    
    def _validate_structure(self, content: str, requirement: DocumentationRequirement, analysis: DocumentationAnalysis):
        """Validate document structure and organization"""
        
        # Check for proper heading hierarchy
        headers = []
        for match in self.header_pattern.finditer(content):
            level = len(match.group(1))
            title = match.group(2).strip()
            headers.append((level, title))
        
        # Check for skipped heading levels
        prev_level = 0
        for level, title in headers:
            if level > prev_level + 1:
                analysis.issues.append(CompletenessIssue(
                    severity='minor',
                    category='structure_issue',
                    message=f"Skipped heading level before '{title}' (h{prev_level} -> h{level})",
                    file_path=requirement.file_path,
                    section=title
                ))
            prev_level = level
        
        # Check for table of contents if document is long
        if analysis.content_length > 3000 and 'table of contents' not in content.lower():
            analysis.issues.append(CompletenessIssue(
                severity='minor',
                category='missing_toc',
                message="Long document should include a table of contents",
                file_path=requirement.file_path
            ))
    
    def _calculate_completeness_score(self, requirement: DocumentationRequirement, analysis: DocumentationAnalysis) -> float:
        """Calculate a completeness score (0-100)"""
        if not analysis.exists:
            return 0.0
        
        score = 100.0
        
        # Deduct points for missing required sections
        if requirement.required_sections:
            missing_ratio = len(analysis.missing_sections) / len(requirement.required_sections)
            score -= missing_ratio * 40  # Up to 40 points for missing sections
        
        # Deduct points for insufficient content
        if analysis.content_length < requirement.min_content_length:
            length_ratio = analysis.content_length / requirement.min_content_length
            score -= (1 - length_ratio) * 20  # Up to 20 points for short content
        
        # Deduct points for issues
        for issue in analysis.issues:
            if issue.severity == 'critical':
                score -= 15
            elif issue.severity == 'major':
                score -= 10
            elif issue.severity == 'minor':
                score -= 5
        
        # Bonus points for good practices
        if requirement.check_code_examples and analysis.code_examples_count > 0:
            score += min(analysis.code_examples_count * 2, 10)  # Up to 10 bonus points
        
        if requirement.check_links and analysis.links_count > 0:
            score += min(analysis.links_count, 5)  # Up to 5 bonus points
        
        return max(0.0, min(100.0, score))
    
    def generate_report(self, analyses: List[DocumentationAnalysis], output_file: Optional[str] = None) -> str:
        """Generate a comprehensive completeness report"""
        if output_file is None:
            output_file = str(self.project_root / "doc_completeness_report.json")
        
        # Calculate overall statistics
        total_docs = len(analyses)
        existing_docs = sum(1 for a in analyses if a.exists)
        missing_docs = total_docs - existing_docs
        
        avg_score = sum(a.completeness_score for a in analyses) / total_docs if total_docs > 0 else 0
        
        total_issues = sum(len(a.issues) for a in analyses)
        critical_issues = sum(1 for a in analyses for issue in a.issues if issue.severity == 'critical')
        major_issues = sum(1 for a in analyses for issue in a.issues if issue.severity == 'major')
        minor_issues = sum(1 for a in analyses for issue in a.issues if issue.severity == 'minor')
        
        report_data = {
            "timestamp": self._get_timestamp(),
            "summary": {
                "total_documents": total_docs,
                "existing_documents": existing_docs,
                "missing_documents": missing_docs,
                "average_completeness_score": f"{avg_score:.1f}%",
                "total_issues": total_issues,
                "critical_issues": critical_issues,
                "major_issues": major_issues,
                "minor_issues": minor_issues
            },
            "document_analyses": [
                {
                    "file_path": analysis.file_path,
                    "exists": analysis.exists,
                    "content_length": analysis.content_length,
                    "sections_found": analysis.sections_found,
                    "missing_sections": analysis.missing_sections,
                    "code_examples_count": analysis.code_examples_count,
                    "links_count": analysis.links_count,
                    "completeness_score": analysis.completeness_score,
                    "issues": [
                        {
                            "severity": issue.severity,
                            "category": issue.category,
                            "message": issue.message,
                            "section": issue.section,
                            "details": issue.details
                        }
                        for issue in analysis.issues
                    ]
                }
                for analysis in analyses
            ],
            "recommendations": self._generate_recommendations(analyses)
        }
        
        with open(output_file, 'w') as f:
            json.dump(report_data, f, indent=2)
        
        return output_file
    
    def _generate_recommendations(self, analyses: List[DocumentationAnalysis]) -> List[str]:
        """Generate recommendations based on the analysis"""
        recommendations = []
        
        # Check for missing critical documents
        missing_critical = [a for a in analyses if not a.exists]
        if missing_critical:
            recommendations.append(
                f"Create missing critical documentation: {', '.join(a.file_path for a in missing_critical)}"
            )
        
        # Check for documents with low scores
        low_score_docs = [a for a in analyses if a.exists and a.completeness_score < 70]
        if low_score_docs:
            recommendations.append(
                f"Improve documentation with low completeness scores: {', '.join(a.file_path for a in low_score_docs)}"
            )
        
        # Check for common issues
        docs_missing_examples = [a for a in analyses if a.exists and a.code_examples_count == 0]
        if len(docs_missing_examples) > 2:
            recommendations.append("Add code examples to documentation to improve usability")
        
        docs_with_placeholders = [
            a for a in analyses 
            if a.exists and any(issue.category == 'placeholder_content' for issue in a.issues)
        ]
        if docs_with_placeholders:
            recommendations.append("Replace placeholder content with actual documentation")
        
        return recommendations
    
    def _get_timestamp(self) -> str:
        """Get current timestamp"""
        from datetime import datetime
        return datetime.now().isoformat()


def main():
    """Main entry point for documentation completeness checker"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Check documentation completeness")
    parser.add_argument("--project-root", default=".", help="Project root directory")
    parser.add_argument("--output", help="Output file for completeness report")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.basicConfig(level=logging.DEBUG)
    else:
        logging.basicConfig(level=logging.INFO)
    
    # Run completeness check
    checker = DocumentationCompletenessChecker(args.project_root)
    analyses = checker.check_all_documentation()
    
    # Generate report
    report_file = checker.generate_report(analyses, args.output)
    
    # Print summary
    total_docs = len(analyses)
    existing_docs = sum(1 for a in analyses if a.exists)
    missing_docs = total_docs - existing_docs
    avg_score = sum(a.completeness_score for a in analyses) / total_docs if total_docs > 0 else 0
    
    print(f"\nDocumentation Completeness Summary:")
    print(f"Total required documents: {total_docs}")
    print(f"Existing documents: {existing_docs}")
    print(f"Missing documents: {missing_docs}")
    print(f"Average completeness score: {avg_score:.1f}%")
    print(f"\nDetailed report saved to: {report_file}")
    
    # Show documents with issues
    problematic_docs = [a for a in analyses if not a.exists or a.completeness_score < 70]
    if problematic_docs:
        print(f"\nDocuments needing attention:")
        for analysis in problematic_docs:
            if not analysis.exists:
                print(f"  {analysis.file_path} - MISSING")
            else:
                print(f"  {analysis.file_path} - Score: {analysis.completeness_score:.1f}%")
    
    # Exit with error code if there are critical issues
    critical_issues = sum(1 for a in analyses for issue in a.issues if issue.severity == 'critical')
    if critical_issues > 0 or missing_docs > 0:
        exit(1)


if __name__ == "__main__":
    main()