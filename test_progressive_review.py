"""Revisão incremental sem gravar ou mover PDFs durante a análise."""

from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
import time
import tkinter as tk
import unittest
from unittest.mock import patch

from reportlab.pdfgen import canvas

from app_v2 import App
from engine_v2 import restore_titles
from progressive_reader import read_pdf
from review_plan import scan


def make_pdf(path):
    pdf = canvas.Canvas(str(path))
    pdf.drawString(50, 730, "Manual de instalacao de bancada")
    pdf.save()


class ProgressiveReviewTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name).resolve()
        self.root = base / "pdfs"
        self.root.mkdir()
        self.history_db = base / "test.sqlite"
        self.a, self.b = (self.root / "a.pdf", self.root / "b.pdf")
        make_pdf(self.a)
        make_pdf(self.b)
        restore = patch("engine_v2.restore_titles",
                        side_effect=lambda proposals: restore_titles(proposals, self.history_db))
        restore.start()
        self.addCleanup(restore.stop)

    def test_emits_first_pdf_before_reading_second_without_changing_final_suggestions(self):
        provisional = []
        snapshots = []

        def progress(name, _page, _total):
            if name == "b.pdf":
                snapshots.append([row.pdf.source for row in provisional])

        final, _ = scan(self.root, "all", False, lambda: False, progress,
                        on_item=lambda item, folders: provisional.append(item))
        self.assertTrue(snapshots and all(snapshot == [self.a] for snapshot in snapshots))
        baseline, _ = scan(self.root, "all", False, lambda: False, lambda *_: None)
        self.assertEqual([row.pdf.source for row in provisional], [self.a, self.b])
        self.assertTrue(all(row.provisional for row in provisional))
        self.assertTrue(all(not row.provisional for row in final))
        self.assertEqual(final, baseline)

    def test_cancel_does_not_emit_the_unfinished_pdf(self):
        seen = []
        canceled = Event()

        def progress(name, _page, _total):
            if name == "b.pdf":
                canceled.set()

        with self.assertRaises(InterruptedError):
            scan(self.root, "all", False, canceled.is_set, progress,
                 on_item=lambda item, folders: seen.append(item.pdf.source))
        self.assertEqual(seen, [self.a])

    def open_app_paused_on_second_pdf(self):
        try:
            window = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(window.destroy)
        ui = App(window)
        self.addCleanup(lambda: window.after_cancel(ui.poll_id))
        self.window = window
        ui.folder.set(str(self.root))
        ui.ocr.set(False)
        arrived, release = Event(), Event()

        def delayed(path, *args, **kwargs):
            if path == self.b:
                arrived.set()
                if not release.wait(timeout=15):
                    raise RuntimeError("O teste não liberou o segundo PDF.")
            return read_pdf(path, *args, **kwargs)

        reader = patch("progressive_reader.read_pdf", side_effect=delayed)
        reader.start()
        self.addCleanup(reader.stop)
        self.addCleanup(release.set)
        ui.analyze_button.invoke()
        self.wait_until(lambda: arrived.is_set() and len(ui.items) == 1)
        self.assertTrue(ui.running)
        self.assertEqual(ui.filename.get(), "a.pdf")
        self.assertTrue(ui.open_button.instate(["!disabled"]))
        self.assertTrue(ui.name_entry.instate(["!disabled"]))
        self.assertTrue(ui.approve.instate(["!disabled"]))
        for control in (ui.move_button, ui.restore_button, ui.save_button, ui.choose_button, *ui.modes):
            self.assertTrue(control.instate(["disabled"]))
        return ui, release

    def wait_until(self, check):
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            self.window.update()
            if check():
                return
            time.sleep(.01)
        self.fail("O estado esperado não apareceu na janela.")

    def test_app_approves_while_scan_is_running_and_preserves_edit_after_completion(self):
        ui, release = self.open_app_paused_on_second_pdf()
        ui.destination.set("Revisados")
        ui.filename.set("nome-conferido.pdf")
        ui.approve.invoke()
        self.assertEqual(ui.items[0].state, "Aprovados")
        self.assertTrue(ui.move_button.instate(["disabled"]))
        self.assertTrue(ui.save_button.instate(["disabled"]))
        release.set()
        self.wait_until(lambda: not ui.running)
        self.assertTrue(ui.complete)
        self.assertEqual(len(ui.items), 2)
        self.assertEqual((ui.items[0].state, ui.items[0].folder, ui.items[0].filename),
                         ("Aprovados", "Revisados", "nome-conferido.pdf"))
        self.assertTrue(ui.save_button.instate(["!disabled"]))
        self.assertTrue(ui.move_button.instate(["!disabled"]))
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ["a.pdf", "b.pdf"])

    def test_app_cancel_keeps_dirty_draft_but_does_not_unlock_file_operations(self):
        ui, release = self.open_app_paused_on_second_pdf()
        ui.filename.set("rascunho.pdf")
        ui.cancel_button.invoke()
        release.set()
        self.wait_until(lambda: not ui.running)
        self.assertFalse(ui.complete)
        self.assertEqual(len(ui.items), 1)
        self.assertEqual(ui.filename.get(), "rascunho.pdf")
        self.assertTrue(ui.dirty)
        for control in (ui.move_button, ui.restore_button, ui.save_button):
            self.assertTrue(control.instate(["disabled"]))
        self.assertTrue(ui.name_entry.instate(["!disabled"]))
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ["a.pdf", "b.pdf"])


if __name__ == "__main__":
    unittest.main()
