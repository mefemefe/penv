from pathlib import Path
from unittest import mock

from tests.helpers import PenvTestCase
from util import find_venvs, get_activate_path, is_venv


class TestGetActivatePath(PenvTestCase):
    def test_unix_activate(self):
        venv = self.make_venv()
        self.assertEqual(get_activate_path(venv), venv / "bin" / "activate")

    def test_windows_fallback(self):
        venv = self.make_venv(windows=True)
        self.assertEqual(get_activate_path(venv), venv / "Scripts" / "activate")

    def test_unix_preferred_when_both_exist(self):
        venv = self.make_venv(windows=True)
        self.make_venv()
        self.assertEqual(get_activate_path(venv), venv / "bin" / "activate")

    def test_missing_activate_raises(self):
        venv = self.workdir / ".venv"
        venv.mkdir()
        with self.assertRaises(FileNotFoundError):
            get_activate_path(venv)

    def test_nonexistent_path_raises(self):
        with self.assertRaises(FileNotFoundError):
            get_activate_path(self.workdir / "does-not-exist")


class TestIsVenv(PenvTestCase):
    def test_valid_unix_venv(self):
        self.assertTrue(is_venv(self.make_venv()))

    def test_valid_windows_venv(self):
        self.assertTrue(is_venv(self.make_venv(windows=True)))

    def test_valid_unix_random_name_venv(self):
        self.assertTrue(is_venv(self.make_venv(rel="random")))

    def test_dir_without_activate(self):
        plain = self.workdir / "plain"
        plain.mkdir()
        self.assertFalse(is_venv(plain))

    def test_regular_file(self):
        afile = self.workdir / "afile"
        afile.touch()
        self.assertFalse(is_venv(afile))

    def test_nonexistent_path(self):
        self.assertFalse(is_venv(self.workdir / "does-not-exist"))


class TestFindVenvs(PenvTestCase):
    def test_empty_dir(self):
        self.assertEqual(find_venvs(self.workdir), [])

    def test_common_names_in_priority_order(self):
        for name in [".env", "env", "venv", ".venv"]:  # scrambled creation order
            self.make_venv(name)
        expected = [self.workdir / name for name in [".venv", "venv", "env", ".env"]]
        self.assertEqual(find_venvs(self.workdir, only_common=True), expected)
        self.assertEqual(find_venvs(self.workdir), expected)

    def test_finds_custom_top_level_name(self):
        venv = self.make_venv("myenv")
        self.assertEqual(find_venvs(self.workdir), [venv])

    def test_only_common_ignores_custom_name(self):
        self.make_venv("myenv")
        self.assertEqual(find_venvs(self.workdir, only_common=True), [])

    def test_common_name_not_duplicated(self):
        self.make_venv(".venv")
        self.assertEqual(find_venvs(self.workdir), [self.workdir / ".venv"])

    def test_depth_limits_nested_search(self):
        venv = self.make_venv("proj/myenv")
        self.assertEqual(find_venvs(self.workdir, max_depth=1), [])
        self.assertEqual(find_venvs(self.workdir, max_depth=2), [venv])
        # util default depth is 3 (CLI default is 1, tested in test_main)
        self.assertEqual(find_venvs(self.workdir), [venv])

    def test_nested_common_name_found_via_recursion(self):
        venv = self.make_venv("proj/.venv")
        self.assertEqual(find_venvs(self.workdir, max_depth=2), [venv])

    def test_skipped_directories(self):
        for skipped in [".git", "__pycache__", "node_modules", ".tox", ".nox"]:
            with self.subTest(skipped=skipped):
                self.make_venv(skipped)  # even venv-shaped, must be ignored
                self.make_venv(f"{skipped}/inner-venv")
                self.assertEqual(find_venvs(self.workdir, max_depth=3), [])

    def test_does_not_descend_into_found_venv(self):
        outer = self.make_venv(".venv")
        self.make_venv(".venv/inner-venv")
        self.assertEqual(find_venvs(self.workdir), [outer])

    def test_permission_error_is_skipped(self):
        self.make_venv("proj/myenv")
        with mock.patch.object(Path, "iterdir", side_effect=PermissionError):
            self.assertEqual(find_venvs(self.workdir, max_depth=2), [])
