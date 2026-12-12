"""Testa o inventário da v2 com documentos e rótulos descartáveis."""

import tempfile
import unittest
from pathlib import Path

from reportlab.pdfgen import canvas

from baseline_v2 import baseline, load_labels


class BaselineTests(unittest.TestCase):
    """Verifica se a medição reflete as propostas do motor e preserva os arquivos."""
    def test_baseline_is_read_only_and_counts_actual_actions(self):
        """Compara o rótulo com a proposta e confere os bytes da origem e a pasta de destino
        vazia.
        """
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "Matemática").mkdir()
            source = root / "Matematica aula.pdf"
            pdf = canvas.Canvas(str(source))
            pdf.drawString(72, 720, "Univesp disciplina Matematica aritmetica algebra")
            pdf.save()
            original = source.read_bytes()
            result = baseline(root, labels={source.name: "Matemática"})
            self.assertEqual(result["total"], 1)
            self.assertEqual(sum(result["decisions"].values()), 1)
            self.assertEqual(result["documents"][0]["path"], source.name)
            self.assertEqual(result["documents"][0]["expected_subject"], "Matemática")
            self.assertEqual(result["documents"][0]["correct"], True)
            self.assertEqual(source.read_bytes(), original)
            self.assertEqual(list((root / "Matemática").iterdir()), [])

    def test_label_duplicates_are_rejected(self):
        """Exige uma exceção quando o CSV fornece duas respostas para o mesmo PDF."""
        with tempfile.TemporaryDirectory() as directory:
            labels = Path(directory) / "labels.csv"
            labels.write_text("path,subject\\na.pdf,A\\na.pdf,B\\n".replace("\\n", "\n"), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_labels(labels)


if __name__ == "__main__":
    unittest.main()
