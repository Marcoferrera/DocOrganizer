"""Regressões da desinstalação: nenhum desinstalador real é executado."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from app_v2 import App
from desktop_actions import installed_uninstaller, registered_uninstaller


class UninstallerPathTests(unittest.TestCase):
    def test_only_registered_inno_pair_in_current_folder(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp) / "instalação com espaço"
            directory.mkdir()
            target = directory / "unins000.exe"
            target.touch()
            self.assertIsNone(registered_uninstaller(directory, f'"{target}"'))
            target.with_suffix(".dat").touch()
            self.assertEqual(registered_uninstaller(directory, f'"{target}"'), target.resolve())
            self.assertEqual(registered_uninstaller(directory, str(target)), target.resolve())
            self.assertIsNone(registered_uninstaller(directory, f'"{target}" /SILENT'))
            other = Path(temp) / "unins001.exe"
            other.touch()
            other.with_suffix(".dat").touch()
            self.assertIsNone(registered_uninstaller(directory, str(other)))
            self.assertIsNone(registered_uninstaller(directory, "unins000.exe"))
            self.assertIsNone(registered_uninstaller(directory, None))

    def test_source_mode_does_not_use_registry(self):
        with patch.object(sys, "frozen", False, create=True):
            self.assertIsNone(installed_uninstaller())


class UninstallMenuTests(unittest.TestCase):
    def setUp(self):
        self.app = App.__new__(App)
        self.app.root = MagicMock()
        self.app.running = False
        self.app.saving = False
        self.app.poll_id = "test"
        self.app._can_reset = MagicMock(return_value=True)
        self.target = Path("unins000.exe").absolute()

    def test_busy_never_starts_uninstaller(self):
        with patch("app_v2.installed_uninstaller") as find, patch("app_v2.messagebox"), \
             patch("app_v2.subprocess.Popen") as launch:
            for running, saving in [(True, False), (False, True)]:
                self.app.running, self.app.saving = running, saving
                self.app._uninstall()
            find.assert_not_called()
            launch.assert_not_called()
            self.app.root.destroy.assert_not_called()

    def test_cancel_and_missing_preserve_window(self):
        with patch("app_v2.installed_uninstaller", return_value=self.target) as find, \
             patch("app_v2.messagebox") as dialog, patch("app_v2.subprocess.Popen") as launch:
            dialog.askyesno.return_value = False
            self.app._uninstall()
            launch.assert_not_called()
            dialog.askyesno.return_value = True
            self.app._can_reset.return_value = False
            self.app._uninstall()
            launch.assert_not_called()
            find.return_value = None
            self.app._uninstall()
            launch.assert_not_called()
            self.app.root.destroy.assert_not_called()

    def test_success_and_failure(self):
        with patch("app_v2.installed_uninstaller", return_value=self.target), \
             patch("app_v2.messagebox") as dialog, patch("app_v2.subprocess.Popen") as launch:
            dialog.askyesno.return_value = True
            launch.side_effect = OSError()
            self.app._uninstall()
            self.app.root.destroy.assert_not_called()
            dialog.showerror.assert_called_once()
            launch.side_effect = None
            self.app._uninstall()
            launch.assert_called_with([str(self.target)], cwd=str(self.target.parent))
            self.app.root.after_cancel.assert_called_once_with("test")
            self.app.root.destroy.assert_called_once()


if __name__ == "__main__":
    unittest.main()
