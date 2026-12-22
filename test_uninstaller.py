"""Confere o atalho nativo e o menu; a instalação real roda no workflow Windows."""
from pathlib import Path
import tkinter as tk
import unittest

from app_v2 import App


class UninstallShortcutTests(unittest.TestCase):
    def test_installer_shortcut_targets_inno_uninstaller(self):
        script = (Path(__file__).resolve().parent / "installer.iss").read_text(encoding="utf-8-sig")
        icons = script.split("[Icons]", 1)[1].split("[Tasks]", 1)[0]
        self.assertIn(r'Name: "{app}\Desinstalar Docorganizer"; Filename: "{uninstallexe}"', icons)
        self.assertNotIn("Uninstallable=no", script)

    def test_about_menu_does_not_offer_uninstall(self):
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(root.destroy)
        app = App(root)
        self.addCleanup(lambda: root.after_cancel(app.poll_id))
        labels = [app.menu.entrycget(i, "label") for i in range(app.menu.index("end") + 1)
                  if app.menu.type(i) == "command"]
        self.assertEqual(labels, ["Sobre", "Licenças"])


if __name__ == "__main__":
    unittest.main()
