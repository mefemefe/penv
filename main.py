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
import sys
from pathlib import Path
from util import find_venvs, get_activate_path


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
        "-c", "--common",
        action="store_true",
        help="Only search for common virtual environment names (venv, .venv, env, .env)",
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

    # PARSE
    args = parser.parse_args()


    # VALIDATE DIR ---
    search_dir = args.directory.resolve()
    
    if not search_dir.exists():
        print(f"Error: Directory does not exist: {search_dir}", file=sys.stderr)
        sys.exit(1)
    
    if not search_dir.is_dir():
        print(f"Error: {search_dir} is not a directory", file=sys.stderr)
        sys.exit(1)


    # FIND VENVS ---
    venvs = find_venvs(search_dir, args.depth, args.common)
    
    if not venvs:
        print(f"No virtual environments found in {search_dir}", file=sys.stderr)
        sys.exit(1)
    
    if args.list:
        print("Found virtual environments:", file=sys.stderr)
        for i, venv in enumerate(venvs, 1):
            relative = venv.relative_to(search_dir) if venv.is_relative_to(search_dir) else venv
            print(f"  {i}. {relative}", file=sys.stderr)
        sys.exit(0)


    # SELECT VENV ---
    if args.select is not None and not 1 <= args.select <= len(venvs):
        print(f"Error: Invalid selection {args.select}. Valid range: 1-{len(venvs)}", file=sys.stderr)
        sys.exit(1)

    if len(venvs) == 1:
        selected = venvs[0]
    elif args.select is not None:
        selected = venvs[args.select - 1]
    else:
        # Multiple venvs found, use the first one but warn
        selected = venvs[0]
        if not args.quiet:
            print(f"Multiple virtual environments found, using: {selected.name}", file=sys.stderr)
            print("Use --list to see all, or --select N to choose a specific one.", file=sys.stderr)


    # ACTIVATE ---
    activate_path = get_activate_path(selected)
    
    if not args.quiet:
        relative = selected.relative_to(search_dir) if selected.is_relative_to(search_dir) else selected
        print(f"Activating: {relative}", file=sys.stderr)
    
    # Output the source command (this goes to stdout so it can be eval'd)
    print(f'source "{activate_path}"')


if __name__ == "__main__":
    main()
