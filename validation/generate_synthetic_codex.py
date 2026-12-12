"""Gera material fictício para testes. Use uma pasta temporária exclusiva porque a subpasta
synthetic existente é removida e recriada.
"""
import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter


def _make_pdf(path: Path, pages: list[str], title: str = ""):
    """Cria um PDF de texto com metadado de título opcional e quebra a página ao atingir a margem
    inferior.
    """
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
    """Produz um livro de teste com pistas em páginas distantes. O sumário opcional é texto
    impresso na página.
    """
    c = canvas.Canvas(str(path), pagesize=letter)
    c.setTitle("Livro Longo de Teste")
    # A capa contém pistas de capítulos futuros.
    c.setFont("Helvetica-Bold", 16)
    c.drawString(60, 750, "Livro Longo de Teste")
    c.setFont("Helvetica", 11)
    c.drawString(60, 720, "Capitulo 1: Introducao a Matematica")
    c.drawString(60, 700, "Capitulo 2: Algebra Linear")
    c.drawString(60, 680, "Capitulo 3: Geometria")
    c.showPage()
    # Sumário impresso para exercitar a leitura de texto.
    if has_toc:
        c.setFont("Helvetica", 11)
        c.drawString(60, 750, "Sumario")
        c.drawString(60, 730, "1. Introducao .................... 3")
        c.drawString(60, 710, "2. Algebra Linear ................ 50")
        c.drawString(60, 690, "3. Geometria .................... 100")
        c.showPage()
    # Corpo do livro com termos em páginas distantes.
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
    """Recria o conjunto de ensaio com casos de leitura, classificação e caminhos. A amostra
    criptografada depende de pypdf.
    """
    out = output_dir / "synthetic"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    # Livro longo com sumário.
    _make_long_book(out / "livro_longo_com_toc.pdf", 120, has_toc=True)

    # Livro longo sem sumário.
    _make_long_book(out / "livro_longo_sem_toc.pdf", 120, has_toc=False)

    # Atividade que cita IA sem identificar uma disciplina de IA.
    _make_pdf(out / "atividade_ia.pdf", [
        "UNIVESP - Atividade Avaliativa - Semana 3\n"
        "Disciplina: Projeto Integrador - Professor: Joao\n\n"
        "Questao 1. Leia o texto e responda.\n"
        "O texto discute como a inteligencia artificial muda o mercado.\n\n"
        "Questao 2. Faca um resumo de cinco linhas."
    ], title="Atividade")

    # Comprovante com dados fictícios.
    _make_pdf(out / "documento_pessoal.pdf", [
        "COMPROVANTE DE RESIDENCIA\n\n"
        "Nome: Exemplo de Usuario\n"
        "CPF: 000.000.000-00\n"
        "Endereco: Rua Exemplo, 000\n"
    ], title="Comprovante")

    # Arquivo sem páginas desenhadas.
    c = canvas.Canvas(str(out / "vazio.pdf"))
    c.save()

    # Documento com uma única página.
    _make_pdf(out / "pagina_unica.pdf", ["Conteudo de uma unica pagina."])

    # Nome com acento e emoji.
    _make_pdf(out / "arquivo_com_acentos_e_emoji_😀.pdf", ["Conteudo com acentos: matematica, geometria."])

    # Nome reservado no Windows. Gere este caso em sistema compatível.
    _make_pdf(out / "CON.pdf", ["Conteudo reservado."])

    # Documento em pasta de outro assunto.
    wrong = out / "Guitarra"
    wrong.mkdir()
    _make_pdf(wrong / "matematica_no_lugar_errado.pdf", [
        "Este documento e sobre matematica, algebra e geometria.\n"
        "Nao tem nada a ver com guitarra."
    ])

    # Assuntos concorrentes no mesmo texto.
    _make_pdf(out / "ambiguo.pdf", [
        "Este documento fala de matematica e de guitarra.\n"
        "Algebra e tablatura aparecem juntas."
    ])

    # Subpastas profundas para exercitar caminhos longos.
    deep = out
    for i in range(5):
        deep = deep / f"nivel_{i}"
    deep.mkdir(parents=True, exist_ok=True)
    _make_pdf(deep / "profundo.pdf", ["Conteudo em caminho profundo."])

    # Preparação do PDF que será truncado.
    _make_pdf(out / "corrompido.pdf", ["Conteudo valido."])
    with open(out / "corrompido.pdf", "ab") as f:
        f.write(b"\x00" * 100)
    # Corta a segunda metade para simular dano ao documento.
    size = (out / "corrompido.pdf").stat().st_size
    with open(out / "corrompido.pdf", "r+b") as f:
        f.truncate(size // 2)

    # O exemplo protegido por senha requer a biblioteca opcional pypdf.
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

    # Texto nativo curto para testar o gatilho do OCR.
    _make_pdf(out / "pagina_curta.pdf", ["Hi"])

    print(f"Generated {len(list(out.rglob('*.pdf')))} synthetic PDFs in {out}")


def main():
    """Recebe o diretório pai do conjunto descartável e inicia a geração dos exemplos."""
    parser = argparse.ArgumentParser()
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()
    generate(args.output_dir)


if __name__ == "__main__":
    main()