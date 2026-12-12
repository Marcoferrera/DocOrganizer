"""Testa o piloto de livros e a análise de documentos já classificados."""

import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from baseline_v2 import baseline
from book_preview import inspect_book
from engine_v2 import available_ocr


class PreviewTests(unittest.TestCase):
    """Cobre um destino já correto e uma capa digitalizada após páginas vazias."""
    def test_existing_destination_is_keep(self):
        """Confere se a auditoria preserva o documento que já está na pasta da matéria."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "Matemática"
            folder.mkdir()
            pdf = canvas.Canvas(str(folder / "Matematica.pdf"))
            pdf.drawString(70, 500, "Univesp disciplina Matematica aritmetica algebra")
            pdf.save()
            self.assertEqual(baseline(root, scope="audit")["decisions"]["KEEP"], 1)

    @unittest.skipUnless(available_ocr()[0], "OCR português necessário")
    def test_late_scanned_title(self):
        """Usa OCR na página sete para verificar título, tema, fonte e preservação do conteúdo
        original.
        """
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "scan.pdf"
            pdf = canvas.Canvas(str(path))
            pdf.setTitle("Microsoft Word")
            for _ in range(6):
                pdf.showPage()
            im = Image.new("RGB", (1200, 350), "white")
            draw = ImageDraw.Draw(im)
            try:
                font = ImageFont.truetype("arial.ttf", 72)
            except OSError:
                font = ImageFont.truetype("DejaVuSans.ttf", 72)
            draw.text((25, 30), "Atlas de Numeros", font=font, fill="black")
            draw.text((25, 155), "Matematica e algebra", font=font, fill="black")
            pdf.drawImage(ImageReader(im), 48, 450, 500, 146)
            pdf.save()
            original = path.read_bytes()
            title, theme, n, _, _ = inspect_book(path)
            self.assertIn("atlas de numeros", title.text.lower())
            self.assertEqual((title.page, title.source, n), (7, "OCR", 7))
            self.assertEqual(theme.text, "Matemática")
            self.assertEqual(path.read_bytes(), original)

