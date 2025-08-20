# Documentation Analysis Tools

This directory contains tools for analyzing and cleaning up the Mako project documentation and specifications.

## Tools Overview

### 1. `doc_cleanup_analyzer.py` - Main Orchestrator
The primary tool that coordinates all analysis activities.

**Usage:**
```bash
# Run full analysis with backup
python3 scripts/doc_cleanup_analyzer.py

# Run analysis without creating backup
python3 scripts/doc_cleanup_analyzer.py --no-backup

# Save reports to specific directory
python3 scripts/doc_cleanup_analyzer.py --output-dir reports/
```

**What it does:**
- Creates backup of current documentation state
- Analyzes all documentation files for issues
- Evaluates all specifications for completion and relevance
- Generates comprehensive reports with recommendations
- Provides risk assessment and mitigation strategies

### 2. `doc_analyzer.py` - Documentation Analysis
Analyzes documentation files for inconsistencies and issues.

**Usage:**
```bash
python3 scripts/doc_analyzer.py
```

**Features:**
- Scans all `.md`, `.rst`, and `.txt` files
- Detects broken internal and external links
- Identifies outdated references (pip install, old Python versions, etc.)
- Finds duplicate content across files
- Checks for consistency issues
- Generates detailed issue reports

### 3. `spec_evaluator.py` - Specification Evaluation
Evaluates specifications for completion status and relevance.

**Usage:**
```bash
python3 scripts/spec_evaluator.py
```

**Features:**
- Analyzes task completion percentages
- Calculates relevance scores based on content and activity
- Generates recommendations (KEEP, ARCHIVE, DELETE)
- Identifies incomplete or problematic specs
- Tracks dependencies between specs

### 4. `backup_creator.py` - Backup Management
Creates and manages backups of documentation and specs.

**Usage:**
```bash
# Create backup with compression
python3 scripts/backup_creator.py

# Create backup without compression
python3 scripts/backup_creator.py --no-compress

# Verify backup after creation
python3 scripts/backup_creator.py --verify

# List existing backups
python3 scripts/backup_creator.py --list

# Restore from backup
python3 scripts/backup_creator.py --restore backups/doc_cleanup_20250816_204931
```

**Features:**
- Creates comprehensive backups of documentation and specs
- Generates checksums for integrity verification
- Creates compressed archives for storage efficiency
- Provides backup verification and restoration capabilities
- Maintains backup manifests with metadata

## Output Files

The tools generate several types of output files:

### Analysis Reports
- `doc_cleanup_analysis_YYYYMMDD_HHMMSS.json` - Comprehensive analysis report
- `documentation_analysis_YYYYMMDD_HHMMSS.json` - Documentation-specific analysis
- `specification_evaluation_YYYYMMDD_HHMMSS.json` - Specification evaluation results

### Backup Files
- `backups/doc_cleanup_YYYYMMDD_HHMMSS/` - Backup directory
- `backups/doc_cleanup_YYYYMMDD_HHMMSS.tar.gz` - Compressed backup archive
- `backup_manifest.json` - Backup metadata and file listing

## Workflow Recommendations

1. **Before Cleanup:**
   ```bash
   # Run full analysis to understand current state
   python3 scripts/doc_cleanup_analyzer.py
   
   # Review the generated reports and recommendations
   ```

2. **During Cleanup:**
   ```bash
   # Create additional backups before major changes
   python3 scripts/backup_creator.py
   
   # Re-run analysis to track progress
   python3 scripts/doc_cleanup_analyzer.py --no-backup
   ```

3. **After Cleanup:**
   ```bash
   # Verify no new issues were introduced
   python3 scripts/doc_analyzer.py
   
   # Confirm spec evaluations are still appropriate
   python3 scripts/spec_evaluator.py
   ```

## Requirements

The tools require Python 3.7+ and use only standard library modules, making them portable and easy to run in any environment.

## Safety Features

- **Backup Creation**: Automatic backup creation before analysis
- **Integrity Verification**: Checksum-based backup verification
- **Non-Destructive Analysis**: All tools only read and analyze, never modify files
- **Rollback Capability**: Full restoration from backups if needed
- **Risk Assessment**: Identifies potential risks before cleanup operations

## Understanding the Reports

### Issue Severity Levels
- **Critical**: Issues that prevent documentation from functioning
- **High**: Broken links or references that affect usability
- **Medium**: Inconsistencies or outdated information
- **Low**: Minor issues or suggestions for improvement

### Spec Recommendations
- **KEEP**: Spec is active, relevant, or recently modified
- **ARCHIVE**: Spec is completed and can be moved to archive
- **DELETE**: Spec is incomplete, broken, or no longer relevant

### Risk Assessment
- **Data Loss Risk**: Likelihood of losing important information
- **Broken References Risk**: Chance of creating broken links during cleanup
- **User Confusion Risk**: Potential for changes to confuse users or developers