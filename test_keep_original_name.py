"""Verifica a fidelidade do nome original na revisão atual e na execução legada."""

import tempfile
import unittest
from pathlib import Path
from review_plan import prepare

from engine_v2 import Proposal, execute, stability_token, undo_last


class KeepOriginalNameTests(unittest.TestCase):
    """Usa espaços repetidos e extensão maiúscula para detectar normalização indevida."""
    def test_review_button_and_execution(self):
        """Confere o nome mantido, a rejeição de conflito e a restauração no executor testado
        separadamente.
        """
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "Scan  0042.PDF"
            source.write_bytes(b"document")
            p = Proposal(source, "Livros", "", "", "", "Novo titulo.pdf", source.name,
                         "", True, identity=stability_token(source))
            item, = prepare([p], [])
            item.approve(root, item.folder, item.filename)
            self.assertEqual(item.filename, source.name)
            self.assertEqual(p.action, "KEEP")
            # Exercita o executor histórico de forma independente da tela de sugestões.
            p.action, p.needs_review, p.keep_original_name = "MOVE", False, True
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
