#!/usr/bin/env python3
"""
Cleanup script to delete generated CountryName_script.py files
Keeps only the manually created scripts
"""

import os
from pathlib import Path

# Scripts to KEEP (manually created)
KEEP_SCRIPTS = {
    'Australia_script.py',
    'Canada_script.py', 
    'France_script.py',
    'Germany_script.py',
    'Spain_script.py',
    'UK_script.py',
    'NZ_script.py',
    'canadim-scraper.py',
    'immigration_scraper_generator.py'
}

def cleanup_generated_scripts():
    """Delete generated scripts while keeping manually created ones"""
    script_dir = Path("/Users/andystowers/Documents/dev/RAG-script")
    
    deleted_count = 0
    kept_count = 0
    
    print("Cleaning up generated scripts...")
    print(f"Working directory: {script_dir}")
    print("\nScripts to KEEP (manually created):")
    for script in sorted(KEEP_SCRIPTS):
        print(f"  ✓ {script}")
    
    print("\nProcessing all script files...")
    
    # Find all *_script.py files
    for script_file in script_dir.glob("*_script.py"):
        if script_file.name in KEEP_SCRIPTS:
            print(f"  KEEPING: {script_file.name}")
            kept_count += 1
        else:
            try:
                script_file.unlink()  # Delete the file
                print(f"  DELETED: {script_file.name}")
                deleted_count += 1
            except Exception as e:
                print(f"  ERROR deleting {script_file.name}: {e}")
    
    print(f"\nCleanup complete!")
    print(f"Scripts kept: {kept_count}")
    print(f"Scripts deleted: {deleted_count}")
    
    # Show remaining scripts
    print(f"\nRemaining script files:")
    remaining_scripts = list(script_dir.glob("*script*.py"))
    for script in sorted(remaining_scripts):
        print(f"  - {script.name}")

if __name__ == "__main__":
    cleanup_generated_scripts()
