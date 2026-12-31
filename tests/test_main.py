import venv as venv_module

from tests.helpers import PenvTestCase


class TestMainCLI(PenvTestCase):
    """Black-box tests of main.py; stdout is the eval'd contract, so assert it exactly."""

    def source_line(self, rel, windows=False):
        subdir = "Scripts" if windows else "bin"
        return f'source "{self.workdir.resolve() / rel / subdir / "activate"}"\n'

    def test_single_venv(self):
        self.make_venv()
        result = self.run_cli()
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, self.source_line(".venv"))
        self.assertEqual(result.stderr, "Activating: .venv\n")

    def test_quiet_suppresses_stderr(self):
        self.make_venv()
        result = self.run_cli("-q")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, self.source_line(".venv"))
        self.assertEqual(result.stderr, "")

    def test_no_venvs_found(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertEqual(
            result.stderr,
            f"No virtual environments found in {self.workdir.resolve()}\n",
        )

    def test_list(self):
        self.make_venv("venv")
        self.make_venv(".venv")
        result = self.run_cli("--list")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertEqual(
            result.stderr,
            "Found virtual environments:\n  1. .venv\n  2. venv\n",
        )

    def test_multiple_defaults_to_first_and_warns(self):
        self.make_venv("venv")
        self.make_venv(".venv")
        result = self.run_cli()
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, self.source_line(".venv"))
        self.assertIn("Multiple virtual environments found, using: .venv", result.stderr)
        self.assertIn("Activating: .venv", result.stderr)

    def test_multiple_quiet_suppresses_warning(self):
        self.make_venv(".venv")
        self.make_venv("venv")
        result = self.run_cli("-q")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, self.source_line(".venv"))
        self.assertEqual(result.stderr, "")

    def test_select_second(self):
        self.make_venv(".venv")
        self.make_venv("venv")
        result = self.run_cli("--select", "2")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, self.source_line("venv"))
        self.assertEqual(result.stderr, "Activating: venv\n")

    def test_select_invalid_with_multiple(self):
        self.make_venv(".venv")
        self.make_venv("venv")
        for bad in ["0", "3", "-1"]:
            with self.subTest(select=bad):
                result = self.run_cli(f"--select={bad}")
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, "")
                self.assertEqual(
                    result.stderr,
                    f"Error: Invalid selection {bad}. Valid range: 1-2\n",
                )

    def test_select_out_of_range_with_single_venv(self):
        self.make_venv(".venv")
        result = self.run_cli("--select", "2")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertEqual(
            result.stderr, "Error: Invalid selection 2. Valid range: 1-1\n"
        )

    def test_list_takes_precedence_over_select(self):
        self.make_venv(".venv")
        self.make_venv("venv")
        result = self.run_cli("--list", "--select", "99")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertIn("Found virtual environments:", result.stderr)

    def test_common_flag_ignores_custom_name(self):
        self.make_venv("myenv")
        result = self.run_cli("--common")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("No virtual environments found", result.stderr)
        # control: without --common the same directory is found
        self.assertEqual(self.run_cli().returncode, 0)

    def test_depth_flag(self):
        self.make_venv("proj/myenv")
        self.assertEqual(self.run_cli().returncode, 1)  # CLI default depth is 1
        result = self.run_cli("--depth", "2")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, self.source_line("proj/myenv"))
        self.assertEqual(result.stderr, "Activating: proj/myenv\n")

    def test_windows_venv(self):
        self.make_venv(windows=True)
        result = self.run_cli()
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, self.source_line(".venv", windows=True))

    def test_nonexistent_directory(self):
        missing = self.workdir / "missing"
        result = self.run_cli(directory=missing)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertEqual(
            result.stderr,
            f"Error: Directory does not exist: {missing.resolve()}\n",
        )

    def test_directory_is_a_file(self):
        afile = self.workdir / "afile"
        afile.touch()
        result = self.run_cli(directory=afile)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertEqual(
            result.stderr, f"Error: {afile.resolve()} is not a directory\n"
        )

    def test_help(self):
        result = self.run_cli("--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("usage:", result.stdout)
        self.assertIn("--select", result.stdout)

    def test_invalid_depth_value(self):
        result = self.run_cli("--depth", "abc")
        self.assertEqual(result.returncode, 2)  # argparse error
        self.assertEqual(result.stdout, "")
        self.assertIn("invalid int value", result.stderr)

    def test_real_venv_from_stdlib(self):
        venv_module.create(self.workdir / ".venv", with_pip=False)
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, self.source_line(".venv"))
