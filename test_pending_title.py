import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import tkinter as tk
from tkinter import ttk
from reportlab.pdfgen import canvas

from app_v2 import App
from engine_v2 import analyze, defer_folder, execute, restore_titles, undo_last


class PendingTitleTests(unittest.TestCase):
    def make_pdf(self, path):
        doc = canvas.Canvas(str(path))
        doc.setTitle("Microsoft Word")
        for _ in range(6):
            doc.showPage()
        doc.drawString(40, 640, "Atlas de Numeros")
        doc.save()

    def test_modified_pdf_requires_new_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "scan.pdf"
            db = root / "history.db"
            self.make_pdf(src)
            p, = analyze(root, False)
            defer_folder(p, "Atlas.pdf", "Página 7", db)
            src.write_bytes(src.read_bytes() + b"\n")
            fresh, = restore_titles(analyze(root, False), db)
            self.assertTrue(fresh.needs_review and fresh.folder_pending)
            self.assertFalse(fresh.draft_hash)
            self.assertNotEqual(fresh.proposed_name, "Atlas.pdf")
            self.assertIn("alterado", fresh.warning)

    def test_review_restart_move_undo(self):
        def descendants(w):
            for child in w.winfo_children():
                yield child
                yield from descendants(child)
        def click(w, text):
            next(b for b in descendants(w) if isinstance(b, ttk.Button) and b.cget("text") == text).invoke()
        def session(p):
            window = tk.Tk()
            window.withdraw()
            app = SimpleNamespace(root=window, proposals=[p], table=SimpleNamespace(selection=lambda: ("0",)),
                                  _root_path=lambda: root, _refresh=lambda: None, _open_selected=lambda: None,
                                  ocr=tk.BooleanVar(window, False))
            App._review(app)
            return window
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src, db = root / "scan.pdf", root / "history.db"
            self.make_pdf(src)
            original = src.read_bytes()
            p, = analyze(root, False)
            try:
                window = session(p)
            except tk.TclError:
                self.skipTest("Tela Tk indisponível")
            try:
                click(window, "Conferir título e página")
                import time
                deadline = time.monotonic() + 8
                while time.monotonic() < deadline:
                    window.update()
                    if any(isinstance(b, ttk.Button) and b.cget("text") == "Usar este título" for b in descendants(window)):
                        break
                    time.sleep(.02)
                click(window, "Usar este título")
                with patch("app_v2.defer_folder", side_effect=lambda *args, **kw: defer_folder(*args, db, **kw)):
                    click(window, "Aprovar nome e decidir pasta depois")
                self.assertEqual(execute(root, [p], db)["moved"], 0)
                self.assertEqual(src.read_bytes(), original)
            finally:
                window.destroy()
            fresh, = restore_titles(analyze(root, False), db)
            self.assertIn("7", fresh.title_evidence)
            self.assertEqual(fresh.proposed_name, "Atlas de Numeros.pdf")
            window = session(fresh)
            try:
                next(b for b in descendants(window) if isinstance(b, ttk.Combobox)).set("Livros")
                click(window, "Aprovar pasta e nome exibido")
                self.assertTrue(src.exists())
                self.assertEqual(execute(root, [fresh], db)["moved"], 1)
                self.assertEqual((root / "Livros" / fresh.proposed_name).read_bytes(), original)
                self.assertEqual(undo_last(db)["restored"], 1)
                self.assertEqual(src.read_bytes(), original)
                self.assertFalse(restore_titles(analyze(root, False), db)[0].folder_pending)
            finally:
                window.destroy()
