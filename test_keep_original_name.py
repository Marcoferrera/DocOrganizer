import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from engine_v2 import Proposal, execute, stability_token, undo_last


class KeepOriginalNameTests(unittest.TestCase):
    def test_review_button_and_execution(self):
        import tkinter as tk
        from app_v2 import App

        try:
            window = tk.Tk()
        except tk.TclError:
            self.skipTest("Tela Tk indisponível")
        window.withdraw()
        self.addCleanup(window.destroy)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "Scan  0042.PDF"
            source.write_bytes(b"document")
            p = Proposal(source, "Livros", "", "", "", "Novo titulo.pdf", source.name,
                         "", True, identity=stability_token(source))
            app = SimpleNamespace(root=window, proposals=[p], table=Mock(),
                                  _root_path=lambda: root, _refresh=Mock(), _open_selected=Mock())
            app.table.selection.return_value = ("0",)
            App._review(app)
            def widgets(parent):
                for child in parent.winfo_children():
                    yield child
                    yield from widgets(child)
            button = next(w for w in widgets(window) if w.winfo_class() == "TButton"
                          and w.cget("text") == "Aprovar pasta e manter nome original")
            button.invoke()
            self.assertEqual((p.action, p.needs_review, p.proposed_name), ("MOVE", False, source.name))
            self.assertTrue(source.exists())
            db = root / "history.db"
            target = root / "Livros" / source.name
            target.parent.mkdir()
            target.write_bytes(b"other")
            self.assertEqual(execute(root, [p], db)["failed"], 1)
            self.assertEqual(list(target.parent.iterdir()), [target])
            self.assertEqual(target.read_bytes(), b"other")
            target.unlink()
            self.assertEqual(execute(root, [p], db)["moved"], 1)
            self.assertEqual(target.name, "Scan  0042.PDF")
            self.assertEqual(target.read_bytes(), b"document")
            self.assertEqual(undo_last(db)["restored"], 1)
            self.assertEqual(source.read_bytes(), b"document")
