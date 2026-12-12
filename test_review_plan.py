"""Testes do fluxo de sugestões com arquivos gerados localmente, janela Tk e exportação do plano."""

import json
import os
from pathlib import Path
import tempfile
import time
import tkinter as tk
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from app_v2 import App
from engine_v2 import available_ocr, stability_token
from review_plan import scan, save_plan
from test_dry_run import pdf


class SuggestionTests(unittest.TestCase):
    """Exercita as decisões do usuário e o leitor progressivo em uma pasta temporária por cenário."""
    def setUp(self):
        """Isola a origem e o arquivo de saída e agenda a limpeza da pasta após o teste."""
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.output = self.root / "plano.json"

    def read(self, ocr=False):
        """Analisa a árvore temporária completa e devolve os itens que apareceriam na janela."""
        return scan(self.root, "all", ocr, lambda: False, lambda *args: None)[0]

    def test_subjects_and_real_folder_spelling(self):
        """Compara 15 exemplos com as pastas esperadas, preservando a grafia e os caminhos já
        existentes.
        """
        examples = [
            ("Manual de instalação do equipamento", "Manuais"),
            ("Nota fiscal eletrônica de serviços", "Notas fiscais"),
            ("Comprovante de residência CPF", "Pessoal"),
            ("Fatura do cartão de crédito", "Finanças"),
            ("Contrato de prestação de serviços", "Contratos"),
            ("Guia de programação em Python", "DEV"),
            ("Univesp disciplina Matemática e álgebra", "Matemática"),
            ("Univesp disciplina IA na Prática IA generativa", "IA NA PRATICA"),
            ("Laudo médico e resultado de exame", "Saúde"),
            ("Certificado de conclusão do curso", "Certificados"),
            ("Tablatura para guitarra", "Guitarra"),
            ("Prompt mestre para Claude", "DEV/Prompts e IA"),
            ("Ficha técnica do produto", "Manuais"),
            ("Univesp disciplina Pensamento Computacional", "Faculdade/Pensamento Computacional"),
            ("Uma tarde de sol", ""),
        ]
        for index, (text, target) in enumerate(examples):
            if target:
                (self.root / target).mkdir(parents=True, exist_ok=True)
            pdf(self.root / f"doc{index:02}.pdf", text)
        self.assertEqual([item.folder for item in self.read()], [folder for _, folder in examples])

    def test_other_examples_and_missing_folders(self):
        """Confere oito casos adicionais, incluindo uma subpasta personalizada e uma categoria
        ausente que deve permanecer virtual.
        """
        examples = [
            ("Instrumento particular de aluguel", "Contratos"),
            ("Atestado médico de comparecimento", "Saúde"),
            ("Extrato bancário mensal", "Finanças"),
            ("Certificamos que o estudante concluiu o curso", "Certificados"),
            ("Manual do usuário para roteadores", "Manuais"),
            ("Certidão de nascimento", "Pessoal"),
            ("Fundamentos de fotografia", "Acervo/Fotografia"),
            ("Amostra sem palavras reconhecidas", ""),
        ]
        (self.root / "Acervo/Fotografia").mkdir(parents=True)
        for i, (text, _) in enumerate(examples):
            pdf(self.root / f"item{i}.PDF", text)
        self.assertEqual([item.folder for item in self.read()], [folder for _, folder in examples])
        self.assertFalse((self.root / "Saúde").exists())

    def test_late_title_and_theme(self):
        """Verifica a leitura até o tema na página 27 mesmo após encontrar o título na página 18."""
        path = self.root / "livro.pdf"
        doc = canvas.Canvas(str(path))
        for n in range(1, 32):
            if n == 18:
                doc.drawString(50, 650, "Um guia para iniciantes")
            if n == 27:
                doc.drawString(50, 650, "Álgebra e matemática")
            doc.showPage()
        doc.save()
        item, = self.read()
        self.assertEqual(item.title, "Um guia para iniciantes.pdf")
        self.assertEqual(item.folder, "Matemática")
        self.assertIn("18", item.pdf.title_evidence)
        self.assertIn("27 de 31", item.pdf.warning)

    @unittest.skipUnless(available_ocr()[0], "OCR português necessário")
    def test_scanned_page_after_sixteen(self):
        """Exige leitura por OCR de um título na página 20 quando há suporte a português."""
        doc = canvas.Canvas(str(self.root / "scan.pdf"))
        for _ in range(19):
            doc.showPage()
        image = Image.new("RGB", (1400, 350), "white")
        try:
            font = ImageFont.truetype("arial.ttf", 70)
        except OSError:
            font = ImageFont.truetype("DejaVuSans.ttf", 70)
        ImageDraw.Draw(image).text((30, 60), "Manual de instalacao", font=font, fill="black")
        doc.drawImage(ImageReader(image), 40, 400, 520, 130)
        doc.save()
        item, = self.read(True)
        self.assertEqual(item.folder, "Manuais")
        self.assertIn("OCR · página 20", item.pdf.title_evidence)
        self.assertIn("manual", item.title.lower())

    def test_protected_and_corrupt(self):
        """Confere se arquivos ilegíveis geram avisos e ficam sem sugestão de pasta ou título."""
        (self.root / "erro.pdf").write_bytes(b"invalid")
        doc = canvas.Canvas(str(self.root / "senha.pdf"), encrypt="teste")
        doc.drawString(10, 50, "Segredo")
        doc.save()
        items = self.read()
        self.assertEqual(len(items), 2)
        for item in items:
            self.assertFalse(item.folder or item.title)
            self.assertTrue(item.pdf.warning)

    def test_no_overwrite_incomplete_or_stale_plan(self):
        """Bloqueia lote incompleto, saída ocupada, destino externo e PDF modificado depois da
        leitura.
        """
        src = self.root / "original.pdf"
        pdf(src, "Manual de instalação")
        items = self.read()
        with self.assertRaises(ValueError):
            save_plan(self.root, items, self.output)
        with self.assertRaises(ValueError):
            items[0].approve(self.root, "../outra", src.name)
        items[0].approve(self.root, "Manuais", src.name)
        self.output.write_text("preservar")
        with self.assertRaises(FileExistsError):
            save_plan(self.root, items, self.output)
        self.assertEqual(self.output.read_text(), "preservar")
        src.write_bytes(b"mudou")
        with self.assertRaises(ValueError):
            save_plan(self.root, items, self.root / "outro.json")

    def test_middle_changes_with_same_timestamp(self):
        """Altera um byte central e repõe a data para comprovar que o hash integral detecta a
        diferença.
        """
        src = self.root / "meio.pdf"
        src.write_bytes(b"a" * 400000)
        before = stability_token(src)
        with src.open("r+b") as file:
            file.seek(200000)
            file.write(b"b")
        os.utime(src, ns=(before[1], before[1]))
        self.assertNotEqual(before, stability_token(src))

    def test_readable_plan_escapes_names_and_preserves_sources(self):
        """Confere o escape do sinal de e comercial no HTML e a permanência do original."""
        src = self.root / "A & B.pdf"
        pdf(src, "Manual de instalação")
        items = self.read()
        items[0].approve(self.root, "Livros & manuais", src.name)
        output = self.root / "plano.html"
        save_plan(self.root, items, output)
        self.assertIn("Livros &amp; manuais/A &amp; B.pdf", output.read_text(encoding="utf-8"))
        self.assertTrue(src.is_file())

    def test_cancellation_inside_pdf_drops_partial_batch(self):
        """Interrompe o leitor na terceira página e exige o descarte da análise parcial."""
        doc = canvas.Canvas(str(self.root / "livro.pdf"))
        for _ in range(20):
            doc.showPage()
        doc.save()
        seen = []
        with self.assertRaises(InterruptedError):
            scan(self.root, "all", False, lambda: len(seen) >= 3,
                 lambda name, page, total: seen.append(page))
        self.assertEqual(seen, [1, 2, 3])

    def test_credential_heading_and_diploma(self):
        """Combina cabeçalho fragmentado e corpo do certificado sem usar nomes de participantes."""
        from progressive_reader import credential_title
        raw = ("XY, DISCIPLINA CULTURAL\nAB) DEEDUCACAO\nE ARTE\n\n"
               "A instituição certifica que\nPESSOA FICTÍCIA\n"
               "participou da Disciplina Cultural de Educacao, no período indicado.")
        self.assertEqual(credential_title(raw), "Certificado - Disciplina Cultural de Educacao e Arte")
        self.assertEqual(credential_title("DIPLOMA\nConfere o grau de Bacharel em Letras."),
                         "Diploma - Bacharel em Letras")
        self.assertFalse(credential_title("O edital exige cópia do diploma."))

    def test_partial_batch_and_undo(self):
        """Move um e vinte aprovados em sessões isoladas sem mover o PDF pendente."""
        from desktop_actions import movement_plan
        from engine_v2 import execute, preview_undo, undo_last
        for n in range(22):
            pdf(self.root / f"doc{n:02}.pdf", "Manual de instalação")
        rows = self.read()
        db = self.root / "teste.db"
        for item in rows[:21]:
            item.approve(self.root, "Manuais", item.filename)
        with self.assertRaises(ValueError):
            movement_plan(self.root, rows)
        for group in (rows[:1], rows[1:21]):
            result = execute(self.root, movement_plan(self.root, group), db)
            self.assertEqual(len(result["moved_paths"]), len(group))
            self.assertTrue(rows[-1].pdf.source.exists())
        for size in (20, 1):
            result = undo_last(db, plan=preview_undo(self.root, db))
            self.assertEqual(len(result["restored_paths"]), size)
        self.assertEqual(len(list(self.root.glob("*.pdf"))), 22)

    def test_full_desktop_flow(self):
        """Aciona os controles do Tk, revisa dois itens e verifica o plano salvo e os bytes de
        todos os originais.
        """
        try:
            window = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(window.destroy)
        ui = App(window)
        ui.folder.set(str(self.root))
        ui.ocr.set(False)
        pdf(self.root / "a.pdf", "Manual de instalação")
        pdf(self.root / "b.pdf", "Caderno de matemática")
        original = {f.name: f.read_bytes() for f in self.root.iterdir()}
        ui.analyze_button.invoke()
        deadline = time.monotonic() + 10
        while ui.running and time.monotonic() < deadline:
            window.update()
            time.sleep(.01)
        self.assertFalse(ui.running)
        self.assertEqual(ui.menu.entrycget(0, "label"), "Sobre")
        self.assertEqual(ui.menu.entrycget(1, "label"), "Licenças")
        self.assertEqual(ui.filename.get(), "a.pdf")
        ui.inspect.invoke()
        self.assertTrue(ui.image.image)
        ui.inspect.invoke()
        ui.title_button.invoke()
        self.assertEqual(ui.filename.get(), "Manual de instalação.pdf")
        self.assertIn("draft", ui.table.item("0", "tags"))
        ui.approve.invoke()
        window.update()
        self.assertEqual(ui.filename.get(), "b.pdf")
        self.assertIn("approved", ui.table.item("0", "tags"))
        ui.undo_button.invoke()
        window.update()
        self.assertEqual(ui.items[0].state, "Revisar")
        self.assertEqual(ui.filename.get(), "Manual de instalação.pdf")
        ui.approve.invoke()
        window.update()
        ui.table.selection_set("0")
        window.update()
        self.assertTrue(ui.move_button.instate(["!disabled"]))
        with patch("app_v2.ConfirmPaths") as dialog:
            dialog.return_value.result = False
            ui.move_button.invoke()
            dialog.assert_called_once()
        self.assertTrue((self.root / "a.pdf").exists())
        ui.table.selection_set("1")
        window.update()
        self.assertTrue(ui.save_button.instate(["!disabled"]))
        ui.keep.invoke()
        window.update()
        self.assertTrue(ui.save_button.instate(["!disabled"]))
        with patch("app_v2.filedialog.asksaveasfilename", return_value=str(self.output)):
            ui.save_button.invoke()
        while ui.saving and time.monotonic() < deadline:
            window.update()
            time.sleep(.01)
        self.assertFalse(ui.saving)
        data = json.loads(self.output.read_text(encoding="utf-8"))
        self.assertEqual([r["decisao"] for r in data["documentos"]], ["sugerir", "manter"])
        self.assertEqual({f.name: f.read_bytes() for f in self.root.iterdir() if f != self.output}, original)
        self.assertFalse((self.root / "Manuais").exists())
