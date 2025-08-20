#!/usr/bin/env python3
"""
Archive Structure Creator

This script creates and manages the archive structure for historical spec preservation.
"""

import os
import json
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
import logging


@dataclass
class ArchiveCategory:
    """Represents a category in the archive structure."""
    name: str
    path: Path
    description: str
    retention_policy: str
    max_items: Optional[int] = None


@dataclass
class ArchiveMetadata:
    """Metadata for the archive system."""
    created_timestamp: datetime
    last_updated: datetime
    version: str
    categories: List[ArchiveCategory]
    total_archived_specs: int
    archive_policies: Dict[str, str]


class ArchiveStructureCreator:
    """Creates and manages archive structure for spec preservation."""
    
    def __init__(self, archive_root: str = ".kiro/archive"):
        self.archive_root = Path(archive_root)
        self.logger = logging.getLogger(__name__)
        
        # Define archive categories
        self.categories = {
            'completed': ArchiveCategory(
                name='completed',
                path=self.archive_root / 'completed',
                description='Specifications that have been fully completed and implemented',
                retention_policy='permanent',
                max_items=None
            ),
            'obsolete': ArchiveCategory(
                name='obsolete',
                path=self.archive_root / 'obsolete',
                description='Specifications that are no longer relevant or have been superseded',
                retention_policy='5_years',
                max_items=50
            ),
            'consolidated': ArchiveCategory(
                name='consolidated',
                path=self.archive_root / 'consolidated',
                description='Specifications that have been merged into other specifications',
                retention_policy='permanent',
                max_items=None
            ),
            'experimental': ArchiveCategory(
                name='experimental',
                path=self.archive_root / 'experimental',
                description='Experimental or proof-of-concept specifications',
                retention_policy='2_years',
                max_items=20
            ),
            'deprecated': ArchiveCategory(
                name='deprecated',
                path=self.archive_root / 'deprecated',
                description='Specifications for deprecated features or approaches',
                retention_policy='3_years',
                max_items=30
            )
        }
        
        # Archive policies
        self.archive_policies = {
            'retention_periods': {
                'permanent': 'Never delete - keep indefinitely',
                '5_years': 'Delete after 5 years from archive date',
                '3_years': 'Delete after 3 years from archive date',
                '2_years': 'Delete after 2 years from archive date',
                '1_year': 'Delete after 1 year from archive date'
            },
            'access_levels': {
                'public': 'Accessible to all team members',
                'restricted': 'Accessible to senior team members only',
                'private': 'Accessible to archive administrators only'
            },
            'backup_frequency': {
                'daily': 'Create daily backups',
                'weekly': 'Create weekly backups',
                'monthly': 'Create monthly backups'
            }
        }
    
    def create_archive_structure(self) -> None:
        """Create the complete archive directory structure."""
        self.logger.info("Creating archive structure...")
        
        # Create root archive directory
        self.archive_root.mkdir(parents=True, exist_ok=True)
        
        # Create category directories
        for category in self.categories.values():
            category.path.mkdir(parents=True, exist_ok=True)
            self._create_category_structure(category)
        
        # Create metadata and configuration files
        self._create_archive_metadata()
        self._create_archive_config()
        self._create_readme_files()
        
        self.logger.info(f"Archive structure created at: {self.archive_root}")
    
    def _create_category_structure(self, category: ArchiveCategory) -> None:
        """Create the internal structure for an archive category."""
        
        # Create subdirectories for organization
        subdirs = ['by_date', 'by_project', 'by_author']
        
        for subdir in subdirs:
            (category.path / subdir).mkdir(exist_ok=True)
        
        # Create category-specific files
        self._create_category_readme(category)
        self._create_category_index(category)
    
    def _create_category_readme(self, category: ArchiveCategory) -> None:
        """Create README file for a category."""
        readme_content = f"""# {category.name.title()} Specifications Archive

## Description
{category.description}

## Retention Policy
{self.archive_policies['retention_periods'].get(category.retention_policy, 'Unknown policy')}

## Organization
This category is organized into the following subdirectories:

- `by_date/` - Specifications organized by archive date (YYYY/MM/)
- `by_project/` - Specifications organized by project or component
- `by_author/` - Specifications organized by primary author

## Archive Format
Each archived specification follows this structure:
```
spec_name/
├── original_files/          # Original specification files
│   ├── requirements.md
│   ├── design.md
│   └── tasks.md
├── archive_metadata.json    # Archive metadata and provenance
├── preservation_info.json   # Information about why it was archived
└── related_artifacts/       # Any related files or documentation
```

## Access and Retrieval
To retrieve an archived specification:
1. Locate the specification in the appropriate subdirectory
2. Review the archive_metadata.json for context
3. Use the original_files/ directory for the actual specification content

## Maintenance
- Archive is reviewed {category.retention_policy.replace('_', ' ')}
- Maximum items: {category.max_items if category.max_items else 'No limit'}
- Last updated: {datetime.now().strftime('%Y-%m-%d')}
"""
        
        readme_path = category.path / 'README.md'
        with open(readme_path, 'w', encoding='utf-8') as f:
            f.write(readme_content)
    
    def _create_category_index(self, category: ArchiveCategory) -> None:
        """Create index file for a category."""
        index_data = {
            'category': category.name,
            'description': category.description,
            'created': datetime.now().isoformat(),
            'retention_policy': category.retention_policy,
            'max_items': category.max_items,
            'archived_specs': [],
            'organization': {
                'by_date': 'Specifications organized chronologically',
                'by_project': 'Specifications organized by project/component',
                'by_author': 'Specifications organized by primary author'
            }
        }
        
        index_path = category.path / 'index.json'
        with open(index_path, 'w', encoding='utf-8') as f:
            json.dump(index_data, f, indent=2)
    
    def _create_archive_metadata(self) -> None:
        """Create the main archive metadata file."""
        metadata = ArchiveMetadata(
            created_timestamp=datetime.now(),
            last_updated=datetime.now(),
            version='1.0.0',
            categories=list(self.categories.values()),
            total_archived_specs=0,
            archive_policies=self.archive_policies
        )
        
        metadata_path = self.archive_root / 'archive_metadata.json'
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(asdict(metadata), f, indent=2, default=str)
    
    def _create_archive_config(self) -> None:
        """Create archive configuration file."""
        config = {
            'archive_version': '1.0.0',
            'created': datetime.now().isoformat(),
            'settings': {
                'auto_cleanup': True,
                'backup_enabled': True,
                'backup_frequency': 'weekly',
                'compression_enabled': True,
                'encryption_enabled': False,
                'access_logging': True
            },
            'categories': {
                name: {
                    'path': str(category.path.relative_to(self.archive_root)),
                    'retention_policy': category.retention_policy,
                    'max_items': category.max_items,
                    'auto_organize': True
                }
                for name, category in self.categories.items()
            },
            'maintenance': {
                'cleanup_schedule': 'monthly',
                'index_rebuild_schedule': 'weekly',
                'backup_schedule': 'weekly',
                'health_check_schedule': 'daily'
            }
        }
        
        config_path = self.archive_root / 'archive_config.json'
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2)
    
    def _create_readme_files(self) -> None:
        """Create main README and documentation files."""
        
        # Main archive README
        main_readme = f"""# Specification Archive

This directory contains archived specifications from the Mako project. Specifications are archived when they are completed, obsolete, or consolidated into other specifications.

## Archive Structure

The archive is organized into the following categories:

"""
        
        for category in self.categories.values():
            main_readme += f"### {category.name.title()}\n"
            main_readme += f"**Path:** `{category.path.relative_to(self.archive_root)}/`\n"
            main_readme += f"**Description:** {category.description}\n"
            main_readme += f"**Retention:** {category.retention_policy.replace('_', ' ')}\n\n"
        
        main_readme += f"""
## Archive Policies

### Retention Policies
"""
        
        for policy, description in self.archive_policies['retention_periods'].items():
            main_readme += f"- **{policy}:** {description}\n"
        
        main_readme += f"""
### Access Levels
"""
        
        for level, description in self.archive_policies['access_levels'].items():
            main_readme += f"- **{level}:** {description}\n"
        
        main_readme += f"""
## Using the Archive

### Archiving a Specification
1. Use the spec cleanup tools to evaluate specifications
2. Follow the archival process to move specs to appropriate categories
3. Ensure all metadata is properly recorded

### Retrieving Archived Specifications
1. Navigate to the appropriate category directory
2. Use the index.json file to locate specific specifications
3. Review archive_metadata.json for context and provenance
4. Access original files in the `original_files/` subdirectory

### Maintenance
The archive is automatically maintained according to the policies defined in `archive_config.json`. Manual maintenance can be performed using the archive management tools.

## Archive Statistics
- Created: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
- Categories: {len(self.categories)}
- Total Archived Specs: 0 (newly created)

## Tools and Scripts
- `spec_cleanup_archival.py` - Main archival tool
- `archive_maintenance.py` - Archive maintenance and cleanup
- `archive_search.py` - Search and retrieval tools
"""
        
        readme_path = self.archive_root / 'README.md'
        with open(readme_path, 'w', encoding='utf-8') as f:
            f.write(main_readme)
        
        # Create archive management guide
        self._create_management_guide()
    
    def _create_management_guide(self) -> None:
        """Create archive management guide."""
        guide_content = """# Archive Management Guide

This guide provides instructions for managing the specification archive.

## Daily Operations

### Adding New Archives
1. Use the spec cleanup tools to identify candidates for archival
2. Run the archival process with appropriate categorization
3. Verify that metadata is correctly recorded
4. Update category indices

### Searching Archives
1. Use category-specific index.json files for quick searches
2. Use the archive search tools for complex queries
3. Check archive_metadata.json for detailed provenance information

## Maintenance Tasks

### Weekly Maintenance
- Rebuild category indices
- Verify archive integrity
- Update access logs
- Create incremental backups

### Monthly Maintenance
- Review retention policies
- Clean up expired archives
- Optimize storage usage
- Generate archive reports

### Quarterly Maintenance
- Review and update archive policies
- Audit access patterns
- Plan capacity requirements
- Update documentation

## Troubleshooting

### Common Issues
1. **Missing metadata:** Check archive_metadata.json and preservation_info.json
2. **Broken links:** Use the archive repair tools
3. **Access issues:** Verify permissions and access levels
4. **Storage issues:** Run cleanup and optimization tools

### Recovery Procedures
1. **Corrupted archives:** Restore from backups
2. **Lost metadata:** Reconstruct from available information
3. **Category reorganization:** Use migration tools
4. **Policy changes:** Update configurations and rebuild indices

## Best Practices

### Archival
- Always create backups before archival
- Document the reason for archival
- Preserve all important metadata
- Verify archive integrity after creation

### Retrieval
- Use search tools rather than manual browsing
- Document retrieval reasons for audit trails
- Verify archive authenticity before use
- Report any issues or inconsistencies

### Maintenance
- Follow scheduled maintenance procedures
- Monitor storage usage and performance
- Keep documentation up to date
- Regular testing of backup and recovery procedures
"""
        
        guide_path = self.archive_root / 'MANAGEMENT_GUIDE.md'
        with open(guide_path, 'w', encoding='utf-8') as f:
            f.write(guide_content)
    
    def add_archived_spec(self, spec_name: str, category: str, metadata: Dict) -> bool:
        """Add a specification to the archive with proper organization."""
        
        if category not in self.categories:
            self.logger.error(f"Unknown archive category: {category}")
            return False
        
        category_obj = self.categories[category]
        
        # Create date-based organization
        archive_date = datetime.now()
        date_path = category_obj.path / 'by_date' / archive_date.strftime('%Y') / archive_date.strftime('%m')
        date_path.mkdir(parents=True, exist_ok=True)
        
        # Create project-based organization if project info is available
        project = metadata.get('project', 'unknown')
        project_path = category_obj.path / 'by_project' / project
        project_path.mkdir(parents=True, exist_ok=True)
        
        # Update category index
        self._update_category_index(category, spec_name, metadata)
        
        # Update main archive metadata
        self._update_archive_metadata()
        
        return True
    
    def _update_category_index(self, category: str, spec_name: str, metadata: Dict) -> None:
        """Update the index for a category."""
        category_obj = self.categories[category]
        index_path = category_obj.path / 'index.json'
        
        # Load existing index
        if index_path.exists():
            with open(index_path, 'r', encoding='utf-8') as f:
                index_data = json.load(f)
        else:
            index_data = {'archived_specs': []}
        
        # Add new spec entry
        spec_entry = {
            'name': spec_name,
            'archived_date': datetime.now().isoformat(),
            'metadata': metadata
        }
        
        index_data['archived_specs'].append(spec_entry)
        index_data['last_updated'] = datetime.now().isoformat()
        
        # Save updated index
        with open(index_path, 'w', encoding='utf-8') as f:
            json.dump(index_data, f, indent=2)
    
    def _update_archive_metadata(self) -> None:
        """Update the main archive metadata."""
        metadata_path = self.archive_root / 'archive_metadata.json'
        
        if metadata_path.exists():
            with open(metadata_path, 'r', encoding='utf-8') as f:
                metadata = json.load(f)
        else:
            metadata = {}
        
        # Update statistics
        total_specs = 0
        for category in self.categories.values():
            index_path = category.path / 'index.json'
            if index_path.exists():
                with open(index_path, 'r', encoding='utf-8') as f:
                    index_data = json.load(f)
                    total_specs += len(index_data.get('archived_specs', []))
        
        metadata['total_archived_specs'] = total_specs
        metadata['last_updated'] = datetime.now().isoformat()
        
        # Save updated metadata
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, default=str)
    
    def validate_archive_structure(self) -> Dict[str, List[str]]:
        """Validate the archive structure and report any issues."""
        issues = {
            'missing_directories': [],
            'missing_files': [],
            'permission_issues': [],
            'corrupted_files': []
        }
        
        # Check main directories
        if not self.archive_root.exists():
            issues['missing_directories'].append(str(self.archive_root))
            return issues
        
        # Check category directories
        for category in self.categories.values():
            if not category.path.exists():
                issues['missing_directories'].append(str(category.path))
            else:
                # Check required files
                required_files = ['README.md', 'index.json']
                for req_file in required_files:
                    file_path = category.path / req_file
                    if not file_path.exists():
                        issues['missing_files'].append(str(file_path))
        
        # Check main archive files
        main_files = ['README.md', 'archive_metadata.json', 'archive_config.json', 'MANAGEMENT_GUIDE.md']
        for main_file in main_files:
            file_path = self.archive_root / main_file
            if not file_path.exists():
                issues['missing_files'].append(str(file_path))
        
        return issues
    
    def generate_archive_report(self) -> Dict:
        """Generate a comprehensive archive report."""
        report = {
            'generated': datetime.now().isoformat(),
            'archive_root': str(self.archive_root),
            'structure_valid': True,
            'categories': {},
            'statistics': {
                'total_categories': len(self.categories),
                'total_archived_specs': 0,
                'storage_usage': 0
            },
            'issues': self.validate_archive_structure()
        }
        
        # Check if structure is valid
        report['structure_valid'] = not any(report['issues'].values())
        
        # Gather category statistics
        for name, category in self.categories.items():
            category_stats = {
                'path': str(category.path),
                'exists': category.path.exists(),
                'spec_count': 0,
                'last_updated': None
            }
            
            if category.path.exists():
                index_path = category.path / 'index.json'
                if index_path.exists():
                    try:
                        with open(index_path, 'r', encoding='utf-8') as f:
                            index_data = json.load(f)
                            category_stats['spec_count'] = len(index_data.get('archived_specs', []))
                            category_stats['last_updated'] = index_data.get('last_updated')
                    except (json.JSONDecodeError, OSError):
                        pass
            
            report['categories'][name] = category_stats
            report['statistics']['total_archived_specs'] += category_stats['spec_count']
        
        return report


def main():
    """Main function to create archive structure."""
    creator = ArchiveStructureCreator()
    
    # Create the archive structure
    creator.create_archive_structure()
    
    # Validate the structure
    issues = creator.validate_archive_structure()
    
    if any(issues.values()):
        print("Archive structure created with issues:")
        for issue_type, issue_list in issues.items():
            if issue_list:
                print(f"  {issue_type}: {len(issue_list)} issues")
                for issue in issue_list:
                    print(f"    - {issue}")
    else:
        print("Archive structure created successfully with no issues.")
    
    # Generate and save report
    report = creator.generate_archive_report()
    
    with open('archive_structure_report.json', 'w') as f:
        json.dump(report, f, indent=2)
    
    print(f"Archive structure report saved to: archive_structure_report.json")
    print(f"Archive created at: {creator.archive_root}")


if __name__ == "__main__":
    main()