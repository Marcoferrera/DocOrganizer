"""Testa nomes salvos no banco local da v2 enquanto a pasta está pendente."""

import tempfile
import unittest
from pathlib import Path
from reportlab.pdfgen import canvas

from review_plan import prepare
from engine_v2 import analyze, defer_folder, execute, restore_titles, undo_last


class PendingTitleTests(unittest.TestCase):
    """Simula a retomada de uma revisão com o documento intacto ou alterado."""
    def make_pdf(self, path):
        """Monta uma amostra com título na sétima página e metadado genérico."""
        doc = canvas.Canvas(str(path))
        doc.setTitle("Microsoft Word")
        for _ in range(6):
            doc.showPage()
        doc.drawString(40, 640, "Atlas de Numeros")
        doc.save()

    def test_modified_pdf_requires_new_review(self):
        """Altera os bytes após salvar o nome e exige que o rascunho antigo fique pendente de
        conferência.
        """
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
        """Verifica a recuperação do título e a limpeza da pendência depois de executar e desfazer
        no histórico legado.
        """
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src, db = root / "scan.pdf", root / "history.db"
            self.make_pdf(src)
            original = src.read_bytes()
            p, = analyze(root, False)
            defer_folder(p, "Atlas de Numeros.pdf", "Página 7", db)
            self.assertEqual(execute(root, [p], db)["moved"], 0)
            self.assertEqual(src.read_bytes(), original)
            fresh, = restore_titles(analyze(root, False), db)
            item, = prepare([fresh], [])
            self.assertEqual(item.filename, src.name)
            self.assertIn("7", fresh.title_evidence)
            self.assertEqual(item.title, "Atlas de Numeros.pdf")
            fresh.folder_pending, fresh.needs_review = False, False
            fresh.subject, fresh.action = "Livros", "MOVE"
            self.assertEqual(execute(root, [fresh], db)["moved"], 1)
            self.assertEqual((root / "Livros" / fresh.proposed_name).read_bytes(), original)
            self.assertEqual(undo_last(db)["restored"], 1)
            self.assertEqual(src.read_bytes(), original)
            self.assertFalse(restore_titles(analyze(root, False), db)[0].folder_pending)
