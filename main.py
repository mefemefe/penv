#!/usr/bin/env python3
"""
penv - Find and activate Python virtual environments.

This script searches for Python virtual environments in the current directory
and outputs the activation command. Since a Python script cannot modify the
parent shell's environment, you'll need to use eval or source:

Usage:
    eval "$(penv)"
    # or
    source <(penv)
"""

import argparse
import os
import sys
from pathlib import Path


def is_venv(path: Path) -> bool:
    """Check if a directory is a valid Python virtual environment."""
    if path.is_dir():
        # Check for Unix-style venv
        activate_unix = path / "bin" / "activate"
        if activate_unix.exists():
            return True
        
        # Check for Windows-style venv
        activate_windows = path / "Scripts" / "activate"
        if activate_windows.exists():
            return True
    
    return False


def find_venvs(search_dir: Path, max_depth: int = 3) -> list[Path]:
    """
    Find all virtual environments in the given directory.
    
    Searches common names first (venv, .venv), then does a deeper search
    in subdirectories up to max_depth.
    """
    found = []
    
    # Check common venv names first (priority order)
    common_names = [".venv", "venv", "env", ".env"]
    for name in common_names:
        candidate = search_dir / name
        if is_venv(candidate):
            found.append(candidate)
    
    # Search subdirectories for other venvs
    def search_recursive(directory: Path, current_depth: int):
        if current_depth > max_depth:
            return
        
        try:
            for entry in directory.iterdir():
                if not entry.is_dir():
                    continue
                
                # Skip common non-venv directories
                if entry.name in {".git", "__pycache__", "node_modules", ".tox", ".nox"}:
                    continue
                
                # Skip if we already found this as a common name
                if entry in found:
                    continue
                
                if is_venv(entry):
                    found.append(entry)
                else:
                    # Keep searching deeper
                    search_recursive(entry, current_depth + 1)
        except PermissionError:
            pass
    
    search_recursive(search_dir, 1)
    return found


def get_activate_path(venv_path: Path) -> Path:
    """Get the path to the activate script for a venv."""
    unix_activate = venv_path / "bin" / "activate"
    if unix_activate.exists():
        return unix_activate
    
    windows_activate = venv_path / "Scripts" / "activate"
    if windows_activate.exists():
        return windows_activate
    
    raise FileNotFoundError(f"No activate script found in {venv_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Find and activate Python virtual environments",
        epilog='Usage: eval "$(penv)" or source <(penv)',
    )
    parser.add_argument(
        "-d", "--directory",
        type=Path,
        default=Path.cwd(),
        help="Directory to search for virtual environments (default: current directory)",
    )
    parser.add_argument(
        "--depth",
        type=int,
        default=1,
        help="Maximum depth to search for virtual environments (default: 1)",
    )
    parser.add_argument(
        "-l", "--list",
        action="store_true",
        help="List all found virtual environments without activating",
    )
    parser.add_argument(
        "-s", "--select",
        type=int,
        metavar="N",
        help="Select the Nth virtual environment (1-indexed) if multiple are found",
    )
    parser.add_argument(
        "-q", "--quiet",
        action="store_true",
        help="Suppress informational messages (only output the activation command)",
    )
    
    args = parser.parse_args()
    
    search_dir = args.directory.resolve()
    
    if not search_dir.exists():
        print(f"Error: Directory does not exist: {search_dir}", file=sys.stderr)
        sys.exit(1)
    
    venvs = find_venvs(search_dir, args.depth)
    
    if not venvs:
        print(f"No virtual environments found in {search_dir}", file=sys.stderr)
        sys.exit(1)
    
    if args.list:
        print("Found virtual environments:", file=sys.stderr)
        for i, venv in enumerate(venvs, 1):
            relative = venv.relative_to(search_dir) if venv.is_relative_to(search_dir) else venv
            print(f"  {i}. {relative}", file=sys.stderr)
        sys.exit(0)
    
    # Select which venv to activate
    if len(venvs) == 1:
        selected = venvs[0]
    elif args.select:
        if args.select < 1 or args.select > len(venvs):
            print(f"Error: Invalid selection {args.select}. Valid range: 1-{len(venvs)}", file=sys.stderr)
            sys.exit(1)
        selected = venvs[args.select - 1]
    else:
        # Multiple venvs found, use the first one but warn
        selected = venvs[0]
        if not args.quiet:
            print(f"Multiple virtual environments found, using: {selected.name}", file=sys.stderr)
            print(f"Use --list to see all, or --select N to choose a specific one.", file=sys.stderr)
    
    activate_path = get_activate_path(selected)
    
    if not args.quiet:
        relative = selected.relative_to(search_dir) if selected.is_relative_to(search_dir) else selected
        print(f"Activating: {relative}", file=sys.stderr)
    
    # Output the source command (this goes to stdout so it can be eval'd)
    print(f'source "{activate_path}"')


if __name__ == "__main__":
    main()
