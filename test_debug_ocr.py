"""Regressão do diagnóstico offline com um PDF nativo e um PDF de imagem."""

import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from debug_ocr import measure
from engine_v2 import available_ocr, sha256


class DebugOCRTests(unittest.TestCase):
    def test_compare_text_coverage_without_changing_pdfs(self):
        """Confere a cobertura, a identidade dos PDFs e o pareamento entre passagens."""
        if not available_ocr()[0]:
            self.skipTest("Tesseract em português indisponível.")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            native = canvas.Canvas(str(root / "nativo.pdf"))
            native.drawString(72, 720, "RELATORIO FINANCEIRO")
            native.drawString(72, 690, "Pagina com texto selecionavel para comparar o reconhecimento de caracteres.")
            native.save()
            image = Image.new("RGB", (1400, 280), "white")
            try:
                font = ImageFont.truetype("arial.ttf", 72)
            except OSError:
                font = ImageFont.truetype("DejaVuSans.ttf", 72)
            ImageDraw.Draw(image).text((50, 50), "CERTIFICADO DE CONCLUSAO", fill="black", font=font)
            scanned = canvas.Canvas(str(root / "imagem.pdf"), pagesize=(700, 140))
            scanned.drawImage(ImageReader(image), 0, 0, width=700, height=140)
            scanned.save()
            before = {p.name: sha256(p) for p in root.iterdir()}
            ids = {}
            off = measure(root, False, "all", ids, lambda *_: None)
            on = measure(root, True, "all", ids, lambda *_: None)
            self.assertEqual(off["resumo"]["com_texto"], 1)
            self.assertEqual(on["resumo"]["com_texto"], 2)
            self.assertEqual(on["resumo"]["paginas_ocr"], 1)
            self.assertEqual([r["id"] for r in off["documentos"]], [r["id"] for r in on["documentos"]])
            self.assertEqual(before, {p.name: sha256(p) for p in root.iterdir()})
