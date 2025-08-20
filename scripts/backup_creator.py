#!/usr/bin/env python3
"""
Backup Creation Tool for Mako Project Documentation Cleanup

This script safely preserves the current state of documentation and specs
before cleanup operations are performed.
"""

import os
import shutil
import json
import hashlib
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
import tarfile
import zipfile


@dataclass
class BackupItem:
    """Represents an item in the backup."""
    original_path: str
    backup_path: str
    file_type: str
    size_bytes: int
    checksum: str
    timestamp: datetime


@dataclass
class BackupManifest:
    """Represents the complete backup manifest."""
    backup_id: str
    creation_timestamp: datetime
    backup_root: str
    total_files: int
    total_size_bytes: int
    items: List[BackupItem]
    metadata: Dict


class BackupCreator:
    """Creates comprehensive backups of documentation and specs."""
    
    def __init__(self, backup_root: str = "backups"):
        self.backup_root = Path(backup_root)
        self.backup_root.mkdir(exist_ok=True)
        
        # Generate unique backup ID
        self.backup_id = f"doc_cleanup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.backup_dir = self.backup_root / self.backup_id
        
        self.manifest = BackupManifest(
            backup_id=self.backup_id,
            creation_timestamp=datetime.now(),
            backup_root=str(self.backup_dir),
            total_files=0,
            total_size_bytes=0,
            items=[],
            metadata={}
        )
        
        # File patterns to include in backup
        self.include_patterns = [
            "*.md",
            "*.rst", 
            "*.txt",
            "README*",
            "CHANGELOG*",
            "LICENSE*",
            "*.json",
            "*.yaml",
            "*.yml"
        ]
        
        # Directories to backup completely
        self.backup_dirs = [
            ".kiro/specs",
            "docs",
            "config"
        ]
        
        # Individual files to backup
        self.backup_files = [
            "README.md",
            "QUICKSTART.md",
            "SETUP_GUIDE.md",
            "DEPLOYMENT.md",
            "TROUBLESHOOTING_GUIDE.md",
            "pyproject.toml",
            "requirements.txt"
        ]
    
    def create_backup(self, compress: bool = True) -> str:
        """Create a complete backup of documentation and specs."""
        print(f"Creating backup: {self.backup_id}")
        
        # Create backup directory
        self.backup_dir.mkdir(exist_ok=True)
        
        # Backup specified directories
        for dir_path in self.backup_dirs:
            self._backup_directory(dir_path)
        
        # Backup individual files
        for file_path in self.backup_files:
            self._backup_file(file_path)
        
        # Backup all documentation files in root
        self._backup_root_documentation()
        
        # Calculate totals
        self.manifest.total_files = len(self.manifest.items)
        self.manifest.total_size_bytes = sum(item.size_bytes for item in self.manifest.items)
        
        # Save manifest
        manifest_path = self.backup_dir / "backup_manifest.json"
        self._save_manifest(manifest_path)
        
        # Create compressed archive if requested
        archive_path = None
        if compress:
            archive_path = self._create_compressed_archive()
        
        print(f"Backup completed: {self.backup_dir}")
        print(f"Total files backed up: {self.manifest.total_files}")
        print(f"Total size: {self._format_size(self.manifest.total_size_bytes)}")
        
        if archive_path:
            print(f"Compressed archive: {archive_path}")
        
        return str(archive_path if archive_path else self.backup_dir)
    
    def _backup_directory(self, dir_path: str) -> None:
        """Backup an entire directory recursively."""
        source_dir = Path(dir_path)
        
        if not source_dir.exists():
            print(f"Warning: Directory not found: {dir_path}")
            return
        
        print(f"Backing up directory: {dir_path}")
        
        # Create corresponding directory in backup
        backup_subdir = self.backup_dir / dir_path
        backup_subdir.mkdir(parents=True, exist_ok=True)
        
        # Copy all files recursively
        for root, dirs, files in os.walk(source_dir):
            root_path = Path(root)
            
            # Skip hidden directories and common ignore patterns
            dirs[:] = [d for d in dirs if not d.startswith('.') and d not in {'__pycache__', 'node_modules'}]
            
            for file in files:
                source_file = root_path / file
                
                # Calculate relative path from source directory
                rel_path = source_file.relative_to(source_dir)
                backup_file = backup_subdir / rel_path
                
                # Ensure parent directory exists
                backup_file.parent.mkdir(parents=True, exist_ok=True)
                
                # Copy file and add to manifest
                self._copy_file_with_manifest(source_file, backup_file)
    
    def _backup_file(self, file_path: str) -> None:
        """Backup a single file."""
        source_file = Path(file_path)
        
        if not source_file.exists():
            print(f"Warning: File not found: {file_path}")
            return
        
        print(f"Backing up file: {file_path}")
        
        backup_file = self.backup_dir / file_path
        backup_file.parent.mkdir(parents=True, exist_ok=True)
        
        self._copy_file_with_manifest(source_file, backup_file)
    
    def _backup_root_documentation(self) -> None:
        """Backup all documentation files in the root directory."""
        print("Backing up root documentation files...")
        
        root_path = Path(".")
        
        for pattern in self.include_patterns:
            for file_path in root_path.glob(pattern):
                if file_path.is_file() and not file_path.name.startswith('.'):
                    backup_file = self.backup_dir / file_path.name
                    self._copy_file_with_manifest(file_path, backup_file)
    
    def _copy_file_with_manifest(self, source_file: Path, backup_file: Path) -> None:
        """Copy a file and add it to the backup manifest."""
        try:
            # Copy the file
            shutil.copy2(source_file, backup_file)
            
            # Calculate checksum
            checksum = self._calculate_checksum(source_file)
            
            # Get file info
            stat = source_file.stat()
            
            # Add to manifest
            backup_item = BackupItem(
                original_path=str(source_file),
                backup_path=str(backup_file),
                file_type=source_file.suffix.lower() if source_file.suffix else "no_extension",
                size_bytes=stat.st_size,
                checksum=checksum,
                timestamp=datetime.fromtimestamp(stat.st_mtime)
            )
            
            self.manifest.items.append(backup_item)
            
        except Exception as e:
            print(f"Error backing up {source_file}: {e}")
    
    def _calculate_checksum(self, file_path: Path) -> str:
        """Calculate MD5 checksum of a file."""
        hash_md5 = hashlib.md5()
        
        try:
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_md5.update(chunk)
            return hash_md5.hexdigest()
        except Exception:
            return "error_calculating_checksum"
    
    def _save_manifest(self, manifest_path: Path) -> None:
        """Save the backup manifest to a JSON file."""
        manifest_data = asdict(self.manifest)
        
        with open(manifest_path, 'w') as f:
            json.dump(manifest_data, f, indent=2, default=str)
    
    def _create_compressed_archive(self) -> Optional[Path]:
        """Create a compressed archive of the backup."""
        archive_path = self.backup_root / f"{self.backup_id}.tar.gz"
        
        try:
            print(f"Creating compressed archive: {archive_path}")
            
            with tarfile.open(archive_path, "w:gz") as tar:
                tar.add(self.backup_dir, arcname=self.backup_id)
            
            return archive_path
            
        except Exception as e:
            print(f"Error creating compressed archive: {e}")
            return None
    
    def _format_size(self, size_bytes: int) -> str:
        """Format file size in human-readable format."""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"
    
    def verify_backup(self) -> bool:
        """Verify the integrity of the backup."""
        print("Verifying backup integrity...")
        
        verification_errors = []
        
        for item in self.manifest.items:
            backup_file = Path(item.backup_path)
            
            # Check if backup file exists
            if not backup_file.exists():
                verification_errors.append(f"Backup file missing: {item.backup_path}")
                continue
            
            # Verify checksum
            backup_checksum = self._calculate_checksum(backup_file)
            if backup_checksum != item.checksum:
                verification_errors.append(f"Checksum mismatch: {item.backup_path}")
            
            # Verify file size
            backup_size = backup_file.stat().st_size
            if backup_size != item.size_bytes:
                verification_errors.append(f"Size mismatch: {item.backup_path}")
        
        if verification_errors:
            print("Backup verification failed:")
            for error in verification_errors:
                print(f"  - {error}")
            return False
        else:
            print("Backup verification successful!")
            return True
    
    def restore_backup(self, backup_path: str, target_dir: str = ".") -> bool:
        """Restore files from a backup."""
        print(f"Restoring backup from: {backup_path}")
        
        backup_dir = Path(backup_path)
        target_path = Path(target_dir)
        
        # Load manifest
        manifest_file = backup_dir / "backup_manifest.json"
        if not manifest_file.exists():
            print("Error: Backup manifest not found")
            return False
        
        try:
            with open(manifest_file, 'r') as f:
                manifest_data = json.load(f)
            
            restored_count = 0
            
            for item_data in manifest_data['items']:
                backup_file = Path(item_data['backup_path'])
                original_path = Path(item_data['original_path'])
                
                # Calculate target path
                target_file = target_path / original_path
                
                # Create parent directories
                target_file.parent.mkdir(parents=True, exist_ok=True)
                
                # Copy file
                if backup_file.exists():
                    shutil.copy2(backup_file, target_file)
                    restored_count += 1
                    print(f"Restored: {original_path}")
                else:
                    print(f"Warning: Backup file not found: {backup_file}")
            
            print(f"Restoration completed. {restored_count} files restored.")
            return True
            
        except Exception as e:
            print(f"Error during restoration: {e}")
            return False
    
    def list_backups(self) -> List[Dict]:
        """List all available backups."""
        backups = []
        
        for backup_dir in self.backup_root.iterdir():
            if backup_dir.is_dir():
                manifest_file = backup_dir / "backup_manifest.json"
                if manifest_file.exists():
                    try:
                        with open(manifest_file, 'r') as f:
                            manifest_data = json.load(f)
                        
                        backups.append({
                            'backup_id': manifest_data['backup_id'],
                            'creation_timestamp': manifest_data['creation_timestamp'],
                            'total_files': manifest_data['total_files'],
                            'total_size_bytes': manifest_data['total_size_bytes'],
                            'backup_path': str(backup_dir)
                        })
                    except Exception as e:
                        print(f"Error reading backup manifest {manifest_file}: {e}")
        
        return sorted(backups, key=lambda x: x['creation_timestamp'], reverse=True)


def main():
    """Main function to create a backup."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Create backup of documentation and specs")
    parser.add_argument("--no-compress", action="store_true", help="Don't create compressed archive")
    parser.add_argument("--verify", action="store_true", help="Verify backup after creation")
    parser.add_argument("--list", action="store_true", help="List existing backups")
    parser.add_argument("--restore", type=str, help="Restore from backup directory")
    
    args = parser.parse_args()
    
    backup_creator = BackupCreator()
    
    if args.list:
        backups = backup_creator.list_backups()
        print("Available backups:")
        for backup in backups:
            print(f"  {backup['backup_id']} - {backup['creation_timestamp']} "
                  f"({backup['total_files']} files, {backup_creator._format_size(backup['total_size_bytes'])})")
        return
    
    if args.restore:
        success = backup_creator.restore_backup(args.restore)
        if success:
            print("Backup restoration completed successfully")
        else:
            print("Backup restoration failed")
        return
    
    # Create backup
    compress = not args.no_compress
    backup_path = backup_creator.create_backup(compress=compress)
    
    # Verify if requested
    if args.verify:
        backup_creator.verify_backup()
    
    print(f"\nBackup created successfully: {backup_path}")


if __name__ == "__main__":
    main()