"""Revisão e movimentação seletiva durante uma análise incremental."""

from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, get_ident
import time
import tkinter as tk
import unittest
from unittest.mock import patch

from reportlab.pdfgen import canvas

from app_v2 import App
from engine_v2 import execute, preview_undo, restore_titles, undo_last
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

    def open_app_paused_on_second_pdf(self, *, pause_third=False):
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
        self.c = self.root / "c.pdf"
        self.c_started, self.release_c = Event(), Event()
        if pause_third:
            make_pdf(self.c)
        self.timeline = []
        self.move_results = []
        self.main_thread = get_ident()

        def delayed(path, *args, **kwargs):
            self.timeline.append(("start_read", path, get_ident()))
            if path == self.b:
                arrived.set()
                if not release.wait(timeout=20):
                    raise RuntimeError("O teste não liberou o segundo PDF.")
            elif path == self.c:
                self.c_started.set()
                if not self.release_c.wait(timeout=20):
                    raise RuntimeError("O teste não liberou o terceiro PDF.")
            try:
                return read_pdf(path, *args, **kwargs)
            finally:
                self.timeline.append(("finish_read", path, get_ident()))

        def move(root, commands, **kwargs):
            self.timeline.append(("move", tuple(cmd.source for cmd in commands), get_ident()))
            result = execute(root, commands, db_path=self.history_db, **kwargs)
            self.move_results.append(result)
            return result

        patches = [
            patch("app_v2.execute", side_effect=move),
            patch("app_v2.preview_undo", side_effect=lambda root: preview_undo(root, self.history_db)),
            patch("app_v2.undo_last", side_effect=lambda **kwargs: undo_last(self.history_db, **kwargs)),
            patch("app_v2.messagebox.showwarning"),
            patch("app_v2.messagebox.showerror"),
        ]
        for item in patches:
            item.start()
            self.addCleanup(item.stop)
        self.addCleanup(self.release_c.set)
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
        self.assertTrue(ui.move_button.instate(["!disabled"]))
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

    def test_app_cancel_keeps_dirty_draft_and_allows_confirmed_move_and_undo(self):
        ui, release = self.open_app_paused_on_second_pdf()
        ui.filename.set("rascunho.pdf")
        ui.cancel_button.invoke()
        release.set()
        self.wait_until(lambda: not ui.running)
        self.assertFalse(ui.complete)
        self.assertEqual(len(ui.items), 1)
        self.assertEqual(ui.filename.get(), "rascunho.pdf")
        self.assertTrue(ui.dirty)
        self.assertTrue(ui.move_button.instate(["!disabled"]))
        self.assertTrue(ui.save_button.instate(["disabled"]))
        self.assertTrue(ui.move_approved_button.instate(["disabled"]))
        self.assertTrue(ui.name_entry.instate(["!disabled"]))
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ["a.pdf", "b.pdf"])

        original = self.a.read_bytes()
        unchanged = self.b.read_bytes()
        self.approve_first(ui, "rascunho.pdf")
        self.confirm_move(ui)
        target = self.root / "Revisados" / "rascunho.pdf"
        self.wait_until(lambda: ui.items[0].state == "Movidos" and ui.restore_button.instate(["!disabled"]))
        self.assertEqual(target.read_bytes(), original)
        self.assertEqual(self.b.read_bytes(), unchanged)
        self.assertTrue(ui.save_button.instate(["disabled"]))
        self.confirm_undo(ui)
        self.wait_until(lambda: ui.items[0].pdf.source == self.a and self.a.exists())
        self.assertEqual(self.a.read_bytes(), original)
        self.assertFalse(target.exists())
        self.assertFalse(ui.complete)
        self.assertTrue(ui.save_button.instate(["disabled"]))

    def approve_first(self, ui, name):
        ui.table.selection_set("0")
        self.window.update()
        ui.destination.set("Revisados")
        ui.filename.set(name)
        ui.approve.invoke()
        ui.table.selection_set("0")
        self.window.update()
        self.assertEqual(ui.items[0].state, "Aprovados")
        self.assertTrue(ui.move_button.instate(["!disabled"]))

    def confirm_move(self, ui, confirm=True):
        with patch("app_v2.ConfirmPaths") as dialog:
            dialog.return_value.result = confirm
            ui.move_button.invoke()
            dialog.assert_called_once()
            self.assertEqual(dialog.call_args.args[-1], "Mover")
            return dialog.call_args.args[-2]

    def confirm_undo(self, ui):
        self.assertTrue(ui.restore_button.instate(["!disabled"]))
        with patch("app_v2.ConfirmPaths") as dialog:
            dialog.return_value.result = True
            ui.restore_button.invoke()
            dialog.assert_called_once()
            self.assertEqual(dialog.call_args.args[-1], "Restaurar")

    def test_confirmed_move_runs_between_documents_preserves_other_draft_and_supports_undo(self):
        ui, release_b = self.open_app_paused_on_second_pdf(pause_third=True)
        original = self.a.read_bytes()
        target = self.root / "Revisados" / "nome-conferido.pdf"
        self.approve_first(ui, target.name)
        self.assertEqual(self.confirm_move(ui, confirm=False), [(self.a, target)])
        self.assertTrue(self.a.exists())
        self.assertFalse(target.exists())
        self.assertEqual(self.confirm_move(ui), [(self.a, target)])
        # O leitor ainda está no segundo PDF: não pode iniciar outro trabalho de arquivo.
        self.window.update()
        self.assertTrue(self.a.exists())
        self.assertFalse(target.exists())
        self.assertTrue(ui.restore_button.instate(["disabled"]))
        self.assertTrue(ui.save_button.instate(["disabled"]))
        self.assertTrue(ui.choose_button.instate(["disabled"]))
        release_b.set()
        self.wait_until(lambda: self.c_started.is_set() and len(ui.items) == 2
                        and ui.items[0].state == "Movidos")
        self.assertTrue(ui.running)
        self.assertTrue(ui.save_button.instate(["disabled"]))
        self.assertFalse(self.a.exists())
        self.assertEqual(target.read_bytes(), original)
        finish_b = next(i for i, event in enumerate(self.timeline) if event[:2] == ("finish_read", self.b))
        start_c = next(i for i, event in enumerate(self.timeline) if event[:2] == ("start_read", self.c))
        move_index = next(i for i, event in enumerate(self.timeline) if event[0] == "move")
        self.assertLess(finish_b, move_index)
        self.assertLess(move_index, start_c)
        self.assertNotEqual(self.timeline[move_index][2], self.main_thread)
        self.assertEqual(self.timeline[move_index][2], self.timeline[finish_b][2])
        self.assertEqual(self.move_results[0]["moved_paths"], {self.a: target})
        ui.table.selection_set("1")
        self.window.update()
        ui.filename.set("outro-rascunho.pdf")
        self.release_c.set()
        self.wait_until(lambda: not ui.running)
        self.assertTrue(ui.complete)
        self.assertEqual([row.pdf.source for row in ui.items], [target, self.b, self.c])
        self.assertEqual(ui.items[0].state, "Movidos")
        self.assertEqual(ui.drafts[1][1], "outro-rascunho.pdf")
        self.assertEqual(ui.filename.get(), "outro-rascunho.pdf")
        self.confirm_undo(ui)
        self.wait_until(lambda: ui.items[0].pdf.source == self.a and self.a.exists())
        self.assertEqual(self.a.read_bytes(), original)
        self.assertFalse(target.exists())
        self.assertEqual(ui.drafts[1][1], "outro-rascunho.pdf")

    def test_move_all_approved_is_independent_of_selected_pending_pdf(self):
        ui, release_b = self.open_app_paused_on_second_pdf(pause_third=True)
        a_bytes, b_bytes, c_bytes = self.a.read_bytes(), self.b.read_bytes(), self.c.read_bytes()
        self.approve_first(ui, "primeiro.pdf")
        release_b.set()
        self.wait_until(lambda: self.c_started.is_set() and len(ui.items) == 2)
        ui.table.selection_set("1")
        self.window.update()
        ui.destination.set("Revisados")
        ui.filename.set("segundo.pdf")
        ui.approve.invoke()
        self.release_c.set()
        self.wait_until(lambda: not ui.running and ui.complete)
        # A aprovação avança a revisão, mas não seleciona os documentos anteriores.
        ui.table.selection_set("2")
        self.window.update()
        self.assertTrue(ui.move_button.instate(["disabled"]))
        self.assertTrue(ui.move_approved_button.instate(["!disabled"]))
        self.assertEqual(ui.move_approved_button.cget("text"), "Mover aprovados (2)")
        first, second = self.root / "Revisados" / "primeiro.pdf", self.root / "Revisados" / "segundo.pdf"
        with patch("app_v2.ConfirmPaths") as dialog:
            dialog.return_value.result = False
            ui.move_approved_button.invoke()
            self.assertEqual(dialog.call_args.args[-2], [(self.a, first), (self.b, second)])
        self.assertTrue(self.a.exists() and self.b.exists())
        with patch("app_v2.ConfirmPaths") as dialog:
            dialog.return_value.result = True
            ui.move_approved_button.invoke()
        self.wait_until(lambda: not ui.running and ui.items[0].state == "Movidos")
        self.assertEqual(first.read_bytes(), a_bytes)
        self.assertEqual(second.read_bytes(), b_bytes)
        self.assertEqual(self.c.read_bytes(), c_bytes)
        self.assertEqual([r.state for r in ui.items], ["Movidos", "Movidos", "Revisar"])
        self.assertTrue(ui.move_approved_button.instate(["disabled"]))
        self.confirm_undo(ui)
        self.wait_until(lambda: not ui.running and self.a.exists() and self.b.exists())
        self.assertEqual(self.a.read_bytes(), a_bytes)
        self.assertEqual(self.b.read_bytes(), b_bytes)

    def test_edited_selection_can_move_without_prior_approval_after_confirming(self):
        ui, release_b = self.open_app_paused_on_second_pdf()
        original = self.a.read_bytes()
        ui.destination.set("Revisados")
        ui.filename.set("direto.pdf")
        target = self.root / "Revisados" / "direto.pdf"
        self.assertEqual(ui.items[0].state, "Revisar")
        self.assertIn(0, ui.drafts)
        self.assertTrue(ui.move_button.instate(["!disabled"]))
        self.assertTrue(ui.move_approved_button.instate(["disabled"]))
        self.assertEqual(self.confirm_move(ui, confirm=False), [(self.a, target)])
        self.assertIn(0, ui.drafts)
        self.assertEqual(ui.items[0].state, "Revisar")
        self.assertTrue(self.a.exists())
        self.assertFalse(target.exists())
        self.assertEqual(self.confirm_move(ui), [(self.a, target)])
        self.assertTrue(self.a.exists())
        release_b.set()
        self.wait_until(lambda: not ui.running and ui.items[0].state == "Movidos")
        self.assertFalse(self.a.exists())
        self.assertEqual(target.read_bytes(), original)
        self.assertNotIn(0, ui.drafts)
        self.assertEqual(ui.items[1].state, "Revisar")
        self.assertTrue(self.b.exists())
        self.confirm_undo(ui)
        self.wait_until(lambda: not ui.running and self.a.exists())
        self.assertEqual(self.a.read_bytes(), original)

    def test_queued_move_checks_source_identity_again_and_does_not_copy_changed_pdf(self):
        ui, release_b = self.open_app_paused_on_second_pdf()
        self.approve_first(ui, "recebido.pdf")
        self.confirm_move(ui)
        changed = self.a.read_bytes() + b"\n% alterado depois de confirmar\n"
        self.a.write_bytes(changed)
        release_b.set()
        self.wait_until(lambda: not ui.running and len(self.move_results) == 1)
        self.assertEqual(self.move_results[0]["failed"], 1)
        self.assertFalse(self.move_results[0]["moved_paths"])
        self.assertEqual(self.a.read_bytes(), changed)
        self.assertFalse((self.root / "Revisados" / "recebido.pdf").exists())
        self.assertEqual([row.pdf.source for row in ui.items], [self.a, self.b])

    def test_queued_move_does_not_overwrite_a_name_occupied_after_confirming(self):
        ui, release_b = self.open_app_paused_on_second_pdf()
        source = self.a.read_bytes()
        target = self.root / "Revisados" / "ocupado.pdf"
        self.approve_first(ui, target.name)
        self.confirm_move(ui)
        target.parent.mkdir()
        make_pdf(target)
        occupied = target.read_bytes() + b"\n% arquivo independente\n"
        target.write_bytes(occupied)
        release_b.set()
        self.wait_until(lambda: not ui.running and len(self.move_results) == 1)
        self.assertEqual(target.read_bytes(), occupied)
        result = self.move_results[0]
        self.assertEqual(result["failed"], 1)
        self.assertFalse(result["moved_paths"])
        self.assertEqual(self.a.read_bytes(), source)
        self.assertEqual([row.pdf.source for row in ui.items], [self.a, self.b])


if __name__ == "__main__":
    unittest.main()
