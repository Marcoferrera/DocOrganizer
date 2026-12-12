"""Regressões do motor de classificação e do executor histórico usando arquivos temporários."""

import tempfile
import unittest
import sqlite3
from contextlib import closing
from pathlib import Path

from reportlab.pdfgen import canvas

from engine_v2 import Proposal, analyze, execute, extract_pdf, last_undoable, stability_token, undo_last
from subject_classifier import classify, classify_kind


class DocOrganizerV2Tests(unittest.TestCase):
    """Exercita o vínculo entre análise, identidade do arquivo e histórico das operações."""
    def test_prompts_are_not_a_course_and_folder_is_undone(self):
        """Separa prompts de disciplinas e confere a remoção das pastas vazias criadas na sessão."""
        self.assertEqual(classify_kind("Prompt Mestre Windows - Limbus Split Pro.pdf", "Prompts mestres para Claude e ChatGPT")["suggestion"], "DEV/Prompts e IA")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "IA NA PRATICA").mkdir()
            source = root / "Prompt Mestre Windows - Limbus Split Pro.pdf"
            document = canvas.Canvas(str(source))
            document.drawString(72, 720, "Prompts mestres para Claude e ChatGPT")
            document.save()
            proposal = analyze(root, False, scope="inbox")[0]
            self.assertEqual(proposal.subject, "DEV/Prompts e IA")
            self.assertTrue(proposal.needs_review)
            self.assertTrue(proposal.new_folder)
            self.assertFalse((root / "DEV").exists())
            proposal.action = "MOVE"
            proposal.needs_review = False
            db = root / "history.db"
            self.assertEqual(execute(root, [proposal], db)["moved"], 1)
            self.assertTrue((root / "DEV" / "Prompts e IA" / source.name).exists())
            self.assertEqual(undo_last(db)["restored"], 1)
            self.assertTrue(source.exists())
            self.assertFalse((root / "DEV").exists())

    def test_analysis_scopes(self):
        """Compara os PDFs da raiz e das subpastas para verificar a seleção de escopo."""
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            subject = root / "Matemática"
            subject.mkdir()
            for path in (root / "solto.pdf", subject / "organizado.pdf"):
                document = canvas.Canvas(str(path))
                document.drawString(72, 720, "Matematica e aritmetica")
                document.save()
            inbox = analyze(root, False, scope="inbox")
            audit = analyze(root, False, scope="audit")
            self.assertEqual([p.source.name for p in inbox], ["solto.pdf"])
            self.assertEqual([p.source.name for p in audit], ["organizado.pdf"])
            self.assertIn("Matematica", inbox[0].excerpt)

    def test_subject_ranking_and_ambiguity(self):
        """Contrasta um tema claro com texto insuficiente e uma palavra partida durante a
        extração.
        """
        subjects = ["Matemática", "Ética e Cidadania"]
        result = classify("aula.pdf", "Matemática. Aritmética e álgebra.", subjects)
        self.assertEqual(result["suggestion"], "Matemática")
        self.assertFalse(result["needs_review"])
        ambiguous = classify("arquivo.pdf", "conteúdo sem identificação", subjects)
        self.assertTrue(ambiguous["needs_review"])
        broken_pdf_text = classify("arquivo.pdf", "Média aritm etica simples dos termos. Matemática", subjects)
        self.assertEqual(broken_pdf_text["suggestion"], "Matemática")

    def test_analyze_real_pdf_and_undo_exact_session(self):
        """Percorre extração, classificação, movimentação e restauração de um PDF sintético
        válido.
        """
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "Matemática").mkdir()
            source = root / "aula.pdf"
            document = canvas.Canvas(str(source))
            document.drawString(72, 720, "Matematica: aritmetica e algebra")
            document.showPage()
            document.save()
            result = extract_pdf(source, False)
            self.assertIn("Matematica", result["text"])
            proposals = analyze(root, False)
            self.assertEqual(len(proposals), 1)
            self.assertEqual(proposals[0].subject, "Matemática")
            db = root / "history.db"
            outcome = execute(root, proposals, db)
            self.assertEqual(outcome["moved"], 1)
            destination = root / "Matemática" / "aula.pdf"
            self.assertTrue(destination.exists())
            self.assertEqual(last_undoable(db), outcome["session_id"])
            undone = undo_last(db)
            self.assertEqual(undone["restored"], 1)
            self.assertTrue(source.exists())
            self.assertFalse(destination.exists())

    def test_conflict_does_not_overwrite_and_changed_file_blocks_undo(self):
        """Preserva o nome ocupado, usa um sufixo para a cópia e bloqueia a restauração após
        edição.
        """
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "Matemática").mkdir()
            source = root / "aula.pdf"
            source.write_bytes(b"first")
            existing = root / "Matemática" / "aula.pdf"
            existing.write_bytes(b"another")
            proposal = Proposal(source, "Matemática", "", "", "", "aula.pdf", "aula.pdf", "", False, identity=stability_token(source))
            db = root / "history.db"
            outcome = execute(root, [proposal], db)
            self.assertEqual(outcome["moved"], 1)
            moved = root / "Matemática" / "aula_1.pdf"
            self.assertEqual(existing.read_bytes(), b"another")
            self.assertEqual(moved.read_bytes(), b"first")
            moved.write_bytes(b"edited")
            undone = undo_last(db)
            self.assertEqual(undone["blocked"], 1)
            self.assertFalse(source.exists())
            self.assertEqual(moved.read_bytes(), b"edited")

    def test_change_after_analysis_is_blocked_and_logged(self):
        """Altera o original após a análise e verifica que a falha foi registrada no SQLite."""
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "Matemática").mkdir()
            source = root / "aula.pdf"
            source.write_bytes(b"first")
            proposal = Proposal(source, "Matemática", "", "", "", source.name, source.name, "", False,
                                identity=stability_token(source))
            source.write_bytes(b"changed")
            db = root / "history.db"
            outcome = execute(root, [proposal], db)
            self.assertEqual((outcome["moved"], outcome["failed"]), (0, 1))
            self.assertEqual(source.read_bytes(), b"changed")
            self.assertFalse((root / "Matemática" / source.name).exists())
            with closing(sqlite3.connect(db)) as connection:
                self.assertEqual(connection.execute("SELECT status FROM moves").fetchone()[0], "FAILED")

    def test_unanalyzed_proposal_cannot_move(self):
        """Impede o executor de aceitar uma proposta sem identidade verificada."""
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "aula.pdf"
            source.write_bytes(b"original")
            proposal = Proposal(source, "Matemática", "", "", "", source.name, source.name, "", False)
            self.assertEqual(execute(root, [proposal], root / "history.db")["failed"], 1)
            self.assertTrue(source.exists())


if __name__ == "__main__":
    unittest.main()
