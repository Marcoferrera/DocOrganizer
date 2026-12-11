import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from reportlab.pdfgen import canvas

import app_v2 as app
import engine_v2 as engine


class UndoPreviewTests(unittest.TestCase):
    def setUp(self):
        context = tempfile.TemporaryDirectory()
        self.addCleanup(context.cleanup)
        self.base = Path(context.name).resolve()
        self.db = self.base / "history.db"
        self.a, self.b = (self.base / name for name in ("Pasta A", "Pasta B"))
        for folder in (self.a, self.b):
            folder.mkdir()

    def move_pdf(self, folder, name):
        original = folder / name
        pdf = canvas.Canvas(str(original))
        pdf.drawString(50, 720, f"Aula {name}: algebra e equacoes.")
        pdf.save()
        content = original.read_bytes()
        p = next(p for p in engine.analyze(folder, False, scope="inbox") if p.source == original)
        p.subject, p.action, p.needs_review, p.keep_original_name = "Matematica", "MOVE", False, True
        moved = engine.execute(folder, [p], self.db)
        self.assertEqual(moved["moved"], 1, moved)
        current = folder / "Matematica" / name
        self.assertEqual(current.read_bytes(), content)
        return moved["session_id"], original, current, content

    def test_different_folder_newer_session_is_not_selected(self):
        aid, original, current, content = self.move_pdf(self.a, "Aula-A.pdf")
        bid, other, other_current, other_content = self.move_pdf(self.b, "Aula-B.pdf")
        self.assertEqual(engine.last_undoable(self.db), bid)
        plan = engine.preview_undo(self.a, self.db)
        self.assertEqual(plan.session_id, aid)
        self.assertEqual((plan.moves[0].current, plan.moves[0].original), (current, original))
        self.assertEqual(engine.undo_last(self.db, plan=plan)["restored"], 1)
        self.assertEqual(original.read_bytes(), content)
        self.assertEqual(other_current.read_bytes(), other_content)
        self.assertFalse(current.exists() or other.exists())
        self.assertIsNone(engine.preview_undo(self.a, self.db))

    def test_confirmation_is_pinned_even_if_a_new_session_appears(self):
        _, src, _, data = self.move_pdf(self.a, "Aula-1.pdf")
        plan = engine.preview_undo(self.a, self.db)
        _, newer, newer_current, newer_data = self.move_pdf(self.a, "Aula-2.pdf")
        self.assertEqual(engine.undo_last(self.db, plan=plan)["session_id"], plan.session_id)
        self.assertEqual(src.read_bytes(), data)
        self.assertFalse(newer.exists())
        self.assertEqual(newer_current.read_bytes(), newer_data)

    def test_stale_plan_does_not_restore_a_different_session(self):
        _, src, _, data = self.move_pdf(self.a, "Aula-1.pdf")
        plan = engine.preview_undo(self.a, self.db)
        self.assertEqual(engine.undo_last(self.db, plan=plan)["restored"], 1)
        # Leave an eligible new operation in another folder.
        _, other, current, other_data = self.move_pdf(self.b, "Aula-2.pdf")
        with self.assertRaisesRegex(RuntimeError, "sessão mudou"):
            engine.undo_last(self.db, plan=plan)
        self.assertEqual(src.read_bytes(), data)
        self.assertEqual(current.read_bytes(), other_data)
        self.assertFalse(other.exists())

    def test_occupied_origin_is_not_overwritten(self):
        _, src, current, data = self.move_pdf(self.a, "Aula.pdf")
        plan = engine.preview_undo(self.a, self.db)
        src.write_bytes(b"outro arquivo")
        result = engine.undo_last(self.db, plan=plan)
        self.assertEqual((result["restored"], result["blocked"]), (0, 1))
        self.assertEqual(src.read_bytes(), b"outro arquivo")
        self.assertEqual(current.read_bytes(), data)

    def test_ui_cancel_and_confirm_use_same_preview(self):
        self.move_pdf(self.a, "Aula.pdf")
        plan = engine.preview_undo(self.a, self.db)
        ui = SimpleNamespace(root=object(), _root_path=lambda: self.a, _busy=Mock(),
                             _worker=lambda procedure: procedure())
        with patch.object(app, "preview_undo", return_value=plan) as preview, \
             patch.object(app, "UndoPreviewDialog") as dialog, \
             patch.object(app, "undo_last") as undo, \
             patch.object(app.threading, "Thread") as thread:
            dialog.return_value.result = None
            app.App._undo(ui)
            thread.assert_not_called()
            ui._busy.assert_not_called()
            dialog.return_value.result = True
            app.App._undo(ui)
            preview.assert_called_with(self.a)
            dialog.assert_called_with(ui.root, plan)
            call = thread.call_args.kwargs
            call["target"](*call["args"])
            undo.assert_called_once_with(plan=plan)


if __name__ == "__main__":
    unittest.main()
