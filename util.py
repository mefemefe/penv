from pathlib import Path


def get_activate_path(venv_path: Path) -> Path:
    """Get the path to the activate script for a venv."""
    unix_activate = venv_path / "bin" / "activate"
    if unix_activate.exists():
        return unix_activate
    # TODO: Isn't Windows activate.bat ?
    windows_activate = venv_path / "Scripts" / "activate"
    if windows_activate.exists():
        return windows_activate
    
    raise FileNotFoundError(f"No activate script found in {venv_path}")


def is_venv(path: Path) -> bool:
    """Check if a directory is a valid Python virtual environment."""
    if path.is_dir():
        try:
            get_activate_path(path)
            return True
        except FileNotFoundError:
            return False
    return False


def find_venvs(search_dir: Path, max_depth: int = 3, only_common: bool = False) -> list[Path]:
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
    
    if not only_common:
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
