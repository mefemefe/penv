import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

MAIN_PY = Path(__file__).resolve().parent.parent / "main.py"


class PenvTestCase(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.workdir = Path(self._tmpdir.name)

    def make_venv(self, rel=".venv", windows=False):
        """Create a fake venv: just an `activate` file under bin/ or Scripts/."""
        venv_path = self.workdir / rel
        activate = venv_path / ("Scripts" if windows else "bin") / "activate"
        activate.parent.mkdir(parents=True, exist_ok=True)
        activate.touch()
        return venv_path

    def run_cli(self, *args, directory=None):
        """Run main.py as a subprocess against `directory` (default: temp dir)."""
        target = directory if directory is not None else self.workdir
        return subprocess.run(
            [sys.executable, str(MAIN_PY), "-d", str(target), *args],
            capture_output=True,
            text=True,
        )
