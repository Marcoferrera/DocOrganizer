"""Generate synthetic PDFs for regression testing. No PII, no real content.

Creates PDFs in a temp directory with various edge cases:
- Long books with/without TOC
- Scanned (image-only) pages
- Encrypted, corrupted, empty
- Unicode names, reserved names, long paths
- Misfiled documents
- Generic mention traps

Usage:
    python validation/generate_synthetic.py <output_dir>
"""
import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter


def _make_pdf(path: Path, pages: list[str], title: str = ""):
    """Create a simple text PDF."""
    c = canvas.Canvas(str(path), pagesize=letter)
    if title:
        c.setTitle(title)
    for text in pages:
        c.setFont("Helvetica", 11)
        y = 750
        for line in text.split("\n"):
            c.drawString(60, y, line)
            y -= 18
            if y < 60:
                c.showPage()
                y = 750
        c.showPage()
    c.save()


def _make_long_book(path: Path, n_pages: int, has_toc: bool = True):
    """Create a long book PDF with optional TOC."""
    c = canvas.Canvas(str(path), pagesize=letter)
    c.setTitle("Livro Longo de Teste")
    # Page 1: cover
    c.setFont("Helvetica-Bold", 16)
    c.drawString(60, 750, "Livro Longo de Teste")
    c.setFont("Helvetica", 11)
    c.drawString(60, 720, "Capitulo 1: Introducao a Matematica")
    c.drawString(60, 700, "Capitulo 2: Algebra Linear")
    c.drawString(60, 680, "Capitulo 3: Geometria")
    c.showPage()
    # TOC page
    if has_toc:
        c.setFont("Helvetica", 11)
        c.drawString(60, 750, "Sumario")
        c.drawString(60, 730, "1. Introducao .................... 3")
        c.drawString(60, 710, "2. Algebra Linear ................ 50")
        c.drawString(60, 690, "3. Geometria .................... 100")
        c.showPage()
    # Body pages
    for i in range(2, n_pages + 1):
        c.setFont("Helvetica", 11)
        c.drawString(60, 750, f"Pagina {i}")
        if i == 3:
            c.drawString(60, 730, "Este livro trata de matematica, algebra e geometria.")
        elif i == 50:
            c.drawString(60, 730, "Algebra linear: matrizes, vetores, sistemas lineares.")
        elif i == 100:
            c.drawString(60, 730, "Geometria: pontos, retas, planos, angulos.")
        else:
            c.drawString(60, 730, "Conteudo generico da pagina.")
        c.showPage()
    c.save()


def generate(output_dir: Path):
    out = output_dir / "synthetic"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    # 1. Long book with TOC
    _make_long_book(out / "livro_longo_com_toc.pdf", 120, has_toc=True)

    # 2. Long book without TOC
    _make_long_book(out / "livro_longo_sem_toc.pdf", 120, has_toc=False)

    # 3. Generic mention trap (activity mentioning AI)
    _make_pdf(out / "atividade_ia.pdf", [
        "UNIVESP - Atividade Avaliativa - Semana 3\n"
        "Disciplina: Projeto Integrador - Professor: Joao\n\n"
        "Questao 1. Leia o texto e responda.\n"
        "O texto discute como a inteligencia artificial muda o mercado.\n\n"
        "Questao 2. Faca um resumo de cinco linhas."
    ], title="Atividade")

    # 4. Personal document (no real PII)
    _make_pdf(out / "documento_pessoal.pdf", [
        "COMPROVANTE DE RESIDENCIA\n\n"
        "Nome: Exemplo de Usuario\n"
        "CPF: 000.000.000-00\n"
        "Endereco: Rua Exemplo, 000\n"
    ], title="Comprovante")

    # 5. Empty PDF (0 pages)
    c = canvas.Canvas(str(out / "vazio.pdf"))
    c.save()

    # 6. Single page
    _make_pdf(out / "pagina_unica.pdf", ["Conteudo de uma unica pagina."])

    # 7. Unicode name
    _make_pdf(out / "arquivo_com_acentos_e_emoji_😀.pdf", ["Conteudo com acentos: matematica, geometria."])

    # 8. Reserved name
    _make_pdf(out / "CON.pdf", ["Conteudo reservado."])

    # 9. Misfiled document (in wrong folder)
    wrong = out / "Guitarra"
    wrong.mkdir()
    _make_pdf(wrong / "matematica_no_lugar_errado.pdf", [
        "Este documento e sobre matematica, algebra e geometria.\n"
        "Nao tem nada a ver com guitarra."
    ])

    # 10. Ambiguous multi-subject
    _make_pdf(out / "ambiguo.pdf", [
        "Este documento fala de matematica e de guitarra.\n"
        "Algebra e tablatura aparecem juntas."
    ])

    # 11. Long path (nested folders)
    deep = out
    for i in range(5):
        deep = deep / f"nivel_{i}"
    deep.mkdir(parents=True, exist_ok=True)
    _make_pdf(deep / "profundo.pdf", ["Conteudo em caminho profundo."])

    # 12. Corrupted PDF (truncate)
    _make_pdf(out / "corrompido.pdf", ["Conteudo valido."])
    with open(out / "corrompido.pdf", "ab") as f:
        f.write(b"\x00" * 100)
    # Truncate to make it invalid
    size = (out / "corrompido.pdf").stat().st_size
    with open(out / "corrompido.pdf", "r+b") as f:
        f.truncate(size // 2)

    # 13. Encrypted PDF (password protected)
    try:
        from pypdf import PdfWriter
        writer = PdfWriter()
        writer.add_blank_page(width=612, height=792)
        writer.encrypt(user_password="user", owner_password="owner")
        import io
        buf = io.BytesIO()
        writer.write(buf)
        with open(out / "protegido.pdf", "wb") as f:
            f.write(buf.getvalue())
    except Exception as e:
        print(f"  (encrypted PDF skipped: {e})")

    # 14. Empty text page (image-like, < 80 chars)
    _make_pdf(out / "pagina_curta.pdf", ["Hi"])

    print(f"Generated {len(list(out.rglob('*.pdf')))} synthetic PDFs in {out}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()
    generate(args.output_dir)


if __name__ == "__main__":
    main()