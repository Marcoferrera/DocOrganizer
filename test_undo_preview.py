"""Testa a restauração histórica limitada à sessão e à pasta previamente conferidas."""

import tempfile
import unittest
from pathlib import Path

from reportlab.pdfgen import canvas

import engine_v2 as engine


class UndoPreviewTests(unittest.TestCase):
    """Separa duas pastas em um histórico comum para simular sessões concorrentes."""
    def setUp(self):
        """Cria a raiz de teste, os dois diretórios de origem e o caminho do banco temporário."""
        context = tempfile.TemporaryDirectory()
        self.addCleanup(context.cleanup)
        self.base = Path(context.name).resolve()
        self.db = self.base / "history.db"
        self.a, self.b = (self.base / name for name in ("Pasta A", "Pasta B"))
        for folder in (self.a, self.b):
            folder.mkdir()

    def move_pdf(self, folder, name):
        """Gera um PDF, aprova um movimento de teste e devolve identificador, caminhos e conteúdo
        para comparação.
        """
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
        """Garante que uma sessão mais recente em outra pasta não substitua a sessão solicitada."""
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
        """Verifica que uma nova operação após a prévia não muda a sessão que será desfeita."""
        _, src, _, data = self.move_pdf(self.a, "Aula-1.pdf")
        plan = engine.preview_undo(self.a, self.db)
        _, newer, newer_current, newer_data = self.move_pdf(self.a, "Aula-2.pdf")
        self.assertEqual(engine.undo_last(self.db, plan=plan)["session_id"], plan.session_id)
        self.assertEqual(src.read_bytes(), data)
        self.assertFalse(newer.exists())
        self.assertEqual(newer_current.read_bytes(), newer_data)

    def test_stale_plan_does_not_restore_a_different_session(self):
        """Exige erro ao reutilizar uma prévia antiga e preserva os arquivos da sessão posterior."""
        _, src, _, data = self.move_pdf(self.a, "Aula-1.pdf")
        plan = engine.preview_undo(self.a, self.db)
        self.assertEqual(engine.undo_last(self.db, plan=plan)["restored"], 1)
        # Deixa uma operação elegível em outra pasta.
        _, other, current, other_data = self.move_pdf(self.b, "Aula-2.pdf")
        with self.assertRaisesRegex(RuntimeError, "sessão mudou"):
            engine.undo_last(self.db, plan=plan)
        self.assertEqual(src.read_bytes(), data)
        self.assertEqual(current.read_bytes(), other_data)
        self.assertFalse(other.exists())

    def test_occupied_origin_is_not_overwritten(self):
        """Garante que uma origem ocupada bloqueie a restauração e mantenha os dois conteúdos
        intactos.
        """
        _, src, current, data = self.move_pdf(self.a, "Aula.pdf")
        plan = engine.preview_undo(self.a, self.db)
        src.write_bytes(b"outro arquivo")
        result = engine.undo_last(self.db, plan=plan)
        self.assertEqual((result["restored"], result["blocked"]), (0, 1))
        self.assertEqual(src.read_bytes(), b"outro arquivo")
        self.assertEqual(current.read_bytes(), data)

if __name__ == "__main__":
    unittest.main()
