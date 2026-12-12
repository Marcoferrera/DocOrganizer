"""Piloto independente de prévia de livros. A tela principal reutiliza a seleção de linhas e a
renderização de páginas.
"""
import argparse
import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, ttk

import pypdfium2 as pdfium
import pytesseract
from PIL import ImageTk
from adaptive_analysis import SUBJECTS, contains, normalize, title_is_useful
from engine_v2 import available_ocr


@dataclass(frozen=True)
class Finding:
    """Associa o texto encontrado à sua origem. A página zero identifica o título vindo dos
    metadados.
    """
    text: str
    page: int
    source: str


def title_line(text):
    """Busca uma linha curta com aparência de título entre as cinco primeiras, excluindo
    cabeçalhos editoriais comuns.
    """
    for line in text.splitlines()[:5]:
        line = " ".join(line.split())
        if (title_is_useful(line, "") and 2 <= len(line.split()) <= 14
                and not line.endswith((".", ":", ";"))
                and not re.match(r"^(capitulo|sumario|copyright|editora|isbn|indice|introducao|bibliografia)\b", normalize(line))):
            return line
    return ""


def render(page, longest):
    """Converte uma página em imagem RGB independente do PDF, limitando a escala e liberando o
    bitmap ao terminar.
    """
    w, h = page.get_size()
    if min(w, h) <= 0:
        raise ValueError("Dimensões de página inválidas")
    bitmap = page.render(scale=min(3, longest / max(w, h)))
    try:
        return bitmap.to_pil().convert("RGB")
    finally:
        bitmap.close()


def inspect_book(path, use_ocr=True):
    """Examina até 16 páginas e usa OCR em até três candidatas. Retorna título, tema, página,
    imagem e avisos para conferência.
    """
    if path.stat().st_size > 100 * 1024 * 1024:
        raise ValueError("Limite do piloto: 100 MB.")
    title = theme = None
    evidence = {}
    candidates = []
    warnings = []
    with pdfium.PdfDocument(path) as doc:
        if not len(doc):
            raise ValueError("PDF sem páginas.")
        meta = (doc.get_metadata_value("Title") or "").strip()
        def observe(text, n, source):
            """Reúne por assunto os termos presentes na página e conserva a primeira linha aceita
            como título.
            """
            nonlocal title
            line = title_line(text)
            if line and title is None:
                title = Finding(line, n, source)
            sample = normalize(text[:16000])
            for subject, aliases in SUBJECTS.items():
                hits = [term for term in aliases if contains(sample, term)]
                if hits:
                    evidence.setdefault(subject, []).append((n, hits, source))
        for idx in range(min(16, len(doc))):
            page = doc.get_page(idx)
            try:
                tp = page.get_textpage()
                try:
                    text = tp.get_text_range() or ""
                finally:
                    tp.close()
                observe(text, idx+1, "Texto nativo")
                if len(text.strip()) < 30 and use_ocr:
                    thumb = render(page, 220).convert("L")
                    hist = thumb.histogram()
                    ink = sum(hist[:205]) / sum(hist)
                    if ink > 0.001:
                        candidates.append((ink, idx))
            finally:
                page.close()
        if use_ocr and candidates and (not title or not evidence):
            ok, lang = available_ocr()
            if not ok:
                warnings.append("OCR em português indisponível.")
            else:
                # Distribui o OCR entre a abertura e páginas preliminares mais distantes.
                ranked = sorted(candidates, key=lambda x: abs(x[0] - .055))
                first = next((item for item in ranked if item[1] < 5), None)
                later = next((item for item in ranked if item[1] >= 5), None)
                order = list(dict.fromkeys(item[1] for item in [first, later, *ranked] if item is not None))
                for idx in order[:3]:
                    page = doc.get_page(idx)
                    try:
                        raw = pytesseract.image_to_string(render(page, 1800), lang=lang, timeout=12)
                        observe(raw, idx+1, "OCR")
                    except (RuntimeError, OSError) as exc:
                        warnings.append(f"Falha de OCR na página {idx+1}: {type(exc).__name__}.")
                    finally:
                        page.close()
                    if title and evidence:
                        break
        if not title and title_is_useful(meta, path.name):
            title = Finding(meta, 0, "Metadado Title")
        ranked = sorted(((sum(len(terms) for _, terms, _ in rows), subject, rows)
                         for subject, rows in evidence.items()), reverse=True)
        if ranked and (len(ranked) == 1 or ranked[0][0] > ranked[1][0]):
            _, subject, rows = ranked[0]
            n, terms, source = max(rows, key=lambda row: len(row[1]))
            theme = Finding(subject, n, source + " · " + ", ".join(terms))
        n = (title.page if title else 0) or (theme.page if theme else 1)
        page = doc.get_page(n-1)
        try:
            preview = render(page, 500)
        finally:
            page.close()
    return title, theme, n, preview, " ".join(warnings)


def main():
    """Abre a janela autônoma do piloto e aceita um PDF opcional pela linha de comando."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", nargs="?", type=Path)
    args = parser.parse_args()
    root = tk.Tk()
    root.title("DocOrganizer PRO · Revisão de livros")
    bar = ttk.Frame(root, padding=10)
    bar.pack(fill="x")
    body = ttk.Frame(root, padding=10)
    body.pack(fill="both", expand=True)
    image = ttk.Label(body)
    image.pack(side="left")
    details = tk.StringVar(value="Selecione um PDF para conferir o título e o tema.")
    ttk.Label(body, textvariable=details, wraplength=340, justify="left").pack(side="left", padx=15)
    pool = ThreadPoolExecutor(max_workers=1)
    def open_pdf(path=None):
        """Seleciona o documento, desativa a abertura concorrente e agenda a leitura em uma tarefa
        dedicada.
        """
        path = path or filedialog.askopenfilename(filetypes=[("PDF", "*.pdf")])
        if not path:
            return
        button.state(["disabled"])
        image.configure(image="")
        details.set("Examinando as primeiras páginas e procurando evidências…")
        future = pool.submit(inspect_book, Path(path))
        def show():
            """Consulta o resultado sem travar a janela e exibe a imagem com as pistas obtidas ou
            a falha de leitura.
            """
            if not future.done():
                root.after(120, show)
                return
            button.state(["!disabled"])
            try:
                title, theme, n, frame, note = future.result()
                photo = ImageTk.PhotoImage(frame)
                image.configure(image=photo)
                image.image = photo
                def describe(f):
                    """Formata uma descoberta com sua fonte e página ou informa que falta revisão."""
                    if not f:
                        return "Pendente de revisão"
                    return f"{f.text}\n{f.source}" + (f" · página {f.page}" if f.page else "")
                details.set(f"{Path(path).name}\n\nTítulo candidato\n{describe(title)}\n\nTema sugerido\n{describe(theme)}\n\nPrévia da página {n}\n{note}")
            except Exception as exc:
                details.set(f"Leitura interrompida: {exc}")
        show()
    button = ttk.Button(bar, text="Abrir PDF", command=open_pdf)
    button.pack(side="left")
    ttk.Label(bar, text="Piloto de leitura · até 16 páginas e 3 páginas de OCR").pack(side="left", padx=10)
    if args.pdf:
        root.after(0, lambda: open_pdf(args.pdf))
    root.mainloop()
    pool.shutdown(wait=False)


if __name__ == "__main__":
    main()

