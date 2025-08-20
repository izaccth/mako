#!/usr/bin/env python3
"""
Advanced Link Checker for Documentation

This tool provides comprehensive link validation for all documentation files,
including internal references, external URLs, and anchor links.
"""

import re
import requests
from pathlib import Path
from typing import List, Dict, Set, Tuple, Optional
from dataclasses import dataclass
from urllib.parse import urljoin, urlparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import logging
import json

logger = logging.getLogger(__name__)

@dataclass
class LinkInfo:
    """Information about a link found in documentation"""
    source_file: str
    line_number: int
    link_text: str
    url: str
    link_type: str  # 'internal', 'external', 'anchor', 'mailto'

@dataclass
class LinkValidationResult:
    """Result of validating a single link"""
    link: LinkInfo
    is_valid: bool
    status_code: Optional[int] = None
    error_message: Optional[str] = None
    redirect_url: Optional[str] = None

class LinkChecker:
    """Advanced link checker for documentation files"""
    
    def __init__(self, project_root: str = "."):
        self.project_root = Path(project_root).resolve()
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Documentation Link Checker)'
        })
        
        # Cache for external link checks to avoid duplicate requests
        self.external_cache: Dict[str, LinkValidationResult] = {}
        
        # Set of all files in the project for internal link validation
        self.project_files: Set[Path] = set()
        self._build_file_index()
    
    def _build_file_index(self):
        """Build an index of all files in the project"""
        for file_path in self.project_root.rglob("*"):
            if file_path.is_file():
                self.project_files.add(file_path)
    
    def find_all_links(self) -> List[LinkInfo]:
        """Find all links in documentation files"""
        links = []
        
        # Find all markdown files
        markdown_files = list(self.project_root.rglob("*.md"))
        
        for md_file in markdown_files:
            try:
                links.extend(self._extract_links_from_file(md_file))
            except Exception as e:
                logger.error(f"Error processing {md_file}: {e}")
        
        return links
    
    def _extract_links_from_file(self, file_path: Path) -> List[LinkInfo]:
        """Extract all links from a single markdown file"""
        links = []
        
        try:
            content = file_path.read_text(encoding='utf-8')
            lines = content.split('\n')
            
            for line_num, line in enumerate(lines, 1):
                # Extract markdown links [text](url)
                inline_links = re.finditer(r'\[([^\]]*)\]\(([^)]+)\)', line)
                for match in inline_links:
                    link_text, url = match.groups()
                    links.append(LinkInfo(
                        source_file=str(file_path.relative_to(self.project_root)),
                        line_number=line_num,
                        link_text=link_text,
                        url=url,
                        link_type=self._classify_link(url)
                    ))
                
                # Extract reference-style link definitions [id]: url
                ref_links = re.finditer(r'^\s*\[([^\]]+)\]:\s*(.+)$', line)
                for match in ref_links:
                    link_id, url = match.groups()
                    links.append(LinkInfo(
                        source_file=str(file_path.relative_to(self.project_root)),
                        line_number=line_num,
                        link_text=f"[{link_id}]",
                        url=url.strip(),
                        link_type=self._classify_link(url.strip())
                    ))
                
                # Extract HTML links <a href="url">
                html_links = re.finditer(r'<a\s+[^>]*href=["\']([^"\']+)["\'][^>]*>([^<]*)</a>', line, re.IGNORECASE)
                for match in html_links:
                    url, link_text = match.groups()
                    links.append(LinkInfo(
                        source_file=str(file_path.relative_to(self.project_root)),
                        line_number=line_num,
                        link_text=link_text,
                        url=url,
                        link_type=self._classify_link(url)
                    ))
        
        except Exception as e:
            logger.error(f"Error reading file {file_path}: {e}")
        
        return links
    
    def _classify_link(self, url: str) -> str:
        """Classify a link as internal, external, anchor, or mailto"""
        url = url.strip()
        
        if url.startswith('mailto:'):
            return 'mailto'
        elif url.startswith('#'):
            return 'anchor'
        elif url.startswith(('http://', 'https://')):
            return 'external'
        else:
            return 'internal'
    
    def validate_links(self, links: List[LinkInfo], max_workers: int = 10) -> List[LinkValidationResult]:
        """Validate all links with parallel processing for external links"""
        results = []
        
        # Separate links by type for different validation strategies
        internal_links = [link for link in links if link.link_type == 'internal']
        external_links = [link for link in links if link.link_type == 'external']
        anchor_links = [link for link in links if link.link_type == 'anchor']
        mailto_links = [link for link in links if link.link_type == 'mailto']
        
        # Validate internal links
        for link in internal_links:
            results.append(self._validate_internal_link(link))
        
        # Validate anchor links
        for link in anchor_links:
            results.append(self._validate_anchor_link(link))
        
        # Validate mailto links (basic format check)
        for link in mailto_links:
            results.append(self._validate_mailto_link(link))
        
        # Validate external links in parallel
        if external_links:
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                future_to_link = {
                    executor.submit(self._validate_external_link, link): link
                    for link in external_links
                }
                
                for future in as_completed(future_to_link):
                    results.append(future.result())
        
        return results
    
    def _validate_internal_link(self, link: LinkInfo) -> LinkValidationResult:
        """Validate an internal link"""
        url = link.url
        
        # Remove anchor fragment for file existence check
        file_url = url.split('#')[0] if '#' in url else url
        
        # Resolve the target path
        source_path = self.project_root / link.source_file
        
        if file_url.startswith('/'):
            # Absolute path from project root
            target_path = self.project_root / file_url.lstrip('/')
        else:
            # Relative path from source file directory
            target_path = source_path.parent / file_url
        
        try:
            target_path = target_path.resolve()
            
            # Check if target exists
            if target_path.exists():
                # If there's an anchor, validate it exists in the target file
                if '#' in url:
                    anchor = url.split('#')[1]
                    if target_path.suffix == '.md':
                        anchor_valid = self._validate_anchor_in_file(target_path, anchor)
                        if not anchor_valid:
                            return LinkValidationResult(
                                link=link,
                                is_valid=False,
                                error_message=f"Anchor #{anchor} not found in {target_path.name}"
                            )
                
                return LinkValidationResult(link=link, is_valid=True)
            else:
                return LinkValidationResult(
                    link=link,
                    is_valid=False,
                    error_message=f"File not found: {target_path}"
                )
        
        except Exception as e:
            return LinkValidationResult(
                link=link,
                is_valid=False,
                error_message=f"Error resolving path: {str(e)}"
            )
    
    def _validate_anchor_in_file(self, file_path: Path, anchor: str) -> bool:
        """Check if an anchor exists in a markdown file"""
        try:
            content = file_path.read_text(encoding='utf-8')
            
            # Convert anchor to expected header format
            # GitHub-style anchor: lowercase, spaces to hyphens, remove special chars
            expected_anchor = re.sub(r'[^\w\s-]', '', anchor.lower()).replace(' ', '-')
            
            # Find all headers in the file
            headers = re.findall(r'^#+\s+(.+)$', content, re.MULTILINE)
            
            for header in headers:
                # Convert header to anchor format
                header_anchor = re.sub(r'[^\w\s-]', '', header.lower()).replace(' ', '-')
                if header_anchor == expected_anchor:
                    return True
            
            return False
        
        except Exception:
            return False
    
    def _validate_external_link(self, link: LinkInfo) -> LinkValidationResult:
        """Validate an external HTTP/HTTPS link"""
        url = link.url
        
        # Check cache first
        if url in self.external_cache:
            cached_result = self.external_cache[url]
            return LinkValidationResult(
                link=link,
                is_valid=cached_result.is_valid,
                status_code=cached_result.status_code,
                error_message=cached_result.error_message,
                redirect_url=cached_result.redirect_url
            )
        
        try:
            response = self.session.head(url, timeout=10, allow_redirects=True)
            
            is_valid = response.status_code < 400
            redirect_url = response.url if response.url != url else None
            
            result = LinkValidationResult(
                link=link,
                is_valid=is_valid,
                status_code=response.status_code,
                redirect_url=redirect_url
            )
            
            if not is_valid:
                result.error_message = f"HTTP {response.status_code}"
            
            # Cache the result
            self.external_cache[url] = result
            
            return result
        
        except requests.RequestException as e:
            result = LinkValidationResult(
                link=link,
                is_valid=False,
                error_message=str(e)
            )
            
            # Cache the result
            self.external_cache[url] = result
            
            return result
    
    def _validate_anchor_link(self, link: LinkInfo) -> LinkValidationResult:
        """Validate an anchor link within the same file"""
        anchor = link.url[1:]  # Remove the #
        source_path = self.project_root / link.source_file
        
        if self._validate_anchor_in_file(source_path, anchor):
            return LinkValidationResult(link=link, is_valid=True)
        else:
            return LinkValidationResult(
                link=link,
                is_valid=False,
                error_message=f"Anchor #{anchor} not found in current file"
            )
    
    def _validate_mailto_link(self, link: LinkInfo) -> LinkValidationResult:
        """Validate a mailto link (basic format check)"""
        email_pattern = r'^mailto:[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        
        if re.match(email_pattern, link.url):
            return LinkValidationResult(link=link, is_valid=True)
        else:
            return LinkValidationResult(
                link=link,
                is_valid=False,
                error_message="Invalid email format in mailto link"
            )
    
    def generate_report(self, results: List[LinkValidationResult], output_file: Optional[str] = None) -> str:
        """Generate a comprehensive link validation report"""
        if output_file is None:
            output_file = str(self.project_root / "link_validation_report.json")
        
        # Categorize results
        valid_links = [r for r in results if r.is_valid]
        invalid_links = [r for r in results if not r.is_valid]
        
        # Group by link type
        by_type = {}
        for result in results:
            link_type = result.link.link_type
            if link_type not in by_type:
                by_type[link_type] = {'valid': 0, 'invalid': 0, 'total': 0}
            
            by_type[link_type]['total'] += 1
            if result.is_valid:
                by_type[link_type]['valid'] += 1
            else:
                by_type[link_type]['invalid'] += 1
        
        report_data = {
            "timestamp": self._get_timestamp(),
            "summary": {
                "total_links": len(results),
                "valid_links": len(valid_links),
                "invalid_links": len(invalid_links),
                "success_rate": f"{(len(valid_links) / len(results) * 100):.1f}%" if results else "0%",
                "by_type": by_type
            },
            "invalid_links": [
                {
                    "source_file": result.link.source_file,
                    "line_number": result.link.line_number,
                    "link_text": result.link.link_text,
                    "url": result.link.url,
                    "link_type": result.link.link_type,
                    "error_message": result.error_message,
                    "status_code": result.status_code
                }
                for result in invalid_links
            ],
            "all_results": [
                {
                    "source_file": result.link.source_file,
                    "line_number": result.link.line_number,
                    "link_text": result.link.link_text,
                    "url": result.link.url,
                    "link_type": result.link.link_type,
                    "is_valid": result.is_valid,
                    "error_message": result.error_message,
                    "status_code": result.status_code,
                    "redirect_url": result.redirect_url
                }
                for result in results
            ]
        }
        
        with open(output_file, 'w') as f:
            json.dump(report_data, f, indent=2)
        
        return output_file
    
    def _get_timestamp(self) -> str:
        """Get current timestamp"""
        from datetime import datetime
        return datetime.now().isoformat()


def main():
    """Main entry point for link checker"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Check all links in documentation")
    parser.add_argument("--project-root", default=".", help="Project root directory")
    parser.add_argument("--output", help="Output file for link validation report")
    parser.add_argument("--max-workers", type=int, default=10, help="Max parallel workers for external link checking")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.basicConfig(level=logging.DEBUG)
    else:
        logging.basicConfig(level=logging.INFO)
    
    # Run link checking
    checker = LinkChecker(args.project_root)
    
    print("Finding all links in documentation...")
    links = checker.find_all_links()
    print(f"Found {len(links)} links")
    
    print("Validating links...")
    results = checker.validate_links(links, max_workers=args.max_workers)
    
    # Generate report
    report_file = checker.generate_report(results, args.output)
    
    # Print summary
    valid_count = sum(1 for r in results if r.is_valid)
    invalid_count = len(results) - valid_count
    
    print(f"\nLink Validation Summary:")
    print(f"Total links: {len(results)}")
    print(f"Valid links: {valid_count}")
    print(f"Invalid links: {invalid_count}")
    print(f"Success rate: {(valid_count / len(results) * 100):.1f}%" if results else "0%")
    print(f"\nDetailed report saved to: {report_file}")
    
    # Show invalid links
    if invalid_count > 0:
        print(f"\nInvalid links found:")
        for result in results:
            if not result.is_valid:
                print(f"  {result.link.source_file}:{result.link.line_number} - {result.link.url}")
                print(f"    Error: {result.error_message}")
    
    # Exit with error code if there are invalid links
    if invalid_count > 0:
        exit(1)


if __name__ == "__main__":
    main()