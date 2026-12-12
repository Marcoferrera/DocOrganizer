"""Leitor da tela de revisão. Percorre o documento em ordem até obter título e tema ou esgotar as
páginas.
"""
from pathlib import Path
import re

import pypdfium2 as pdfium
import pytesseract

from adaptive_analysis import SUBJECTS, contains, title_is_useful
from book_preview import render, title_line
from local_ocr import available_ocr
from subject_classifier import normalize


def candidate_title(raw):
    """Examina as linhas em ordem e retorna a primeira candidata curta que passa pelos filtros de
    cabeçalho e identificação pessoal.
    """
    for line in raw.splitlines():
        line = " ".join(line.split())
        if not line or not any(c.isalpha() for c in line) or len(line) > 115 or len(line.split()) > 14:
            continue
        if re.match(r"^(pagina|page|capitulo|modulo|www|https?|cpf|cnpj|nome|data|endereco|telefone|email|autor|isbn|sumario|indice|copyright|professor|aluno)\b", normalize(line)):
            continue
        if "@" in line or re.search(r"\d{5}|\d{3}\.\d{3}", line):
            continue
        if (title_line(line) or (len(line) >= 6 and line.isupper() and line.isalpha())
                or (6 <= len(line) < 12 and len(line.split()) >= 2 and line[0].isupper()
                    and not line.endswith((".", ":", ";")))):
            return line
    return ""


def read_pdf(path: Path, use_ocr, cancel, progress, categories, folders):
    """Procura título e assunto separadamente. Registra página e origem das pistas, limita os
    trechos em memória e aceita cancelamento entre páginas.
    """
    title = topic = reason = title_source = ""
    excerpts = []
    warnings = set()
    pages = scanned = 0
    ocr_ok, language = available_ocr() if use_ocr else (False, "")
    with pdfium.PdfDocument(path) as doc:
        total = len(doc)
        metadata = (doc.get_metadata_value("Title") or "").strip()
        if title_is_useful(metadata, path.name) and candidate_title(metadata) == metadata:
            title, title_source = metadata, "Metadados"
        for index in range(total):
            if cancel():
                raise InterruptedError
            pages = index + 1
            progress(pages, total)
            page = doc.get_page(index)
            try:
                text_page = page.get_textpage()
                try:
                    raw = text_page.get_text_range() or ""
                finally:
                    text_page.close()
                source = "Texto"
                # A miniatura evita enviar uma página aparentemente vazia ao OCR.
                if len(raw.strip()) < 80:
                    thumb = render(page, 240).convert("L")
                    if sum(thumb.histogram()[:210]) > 10:
                        if ocr_ok:
                            try:
                                text = pytesseract.image_to_string(render(page, 2200), lang=language, timeout=15)
                                scanned += 1
                                # Só substitui o texto nativo se o reconhecimento produzir mais caracteres úteis.
                                if text.strip() and len(text.strip()) > len(raw.strip()):
                                    raw, source = text, "OCR"
                            except (RuntimeError, OSError):
                                warnings.add("Falha em uma ou mais páginas de OCR")
                        elif not raw.strip():
                            warnings.add("Páginas sem texto, OCR desligado ou indisponível")
            finally:
                page.close()
            if not raw.strip():
                continue
            if not title:
                title = candidate_title(raw)
                if title:
                    title_source = f"{source} · página {pages}"
            sample = normalize(raw)
            if not topic:
                # Prioriza expressões específicas do tipo documental antes dos termos gerais.
                matches = [(target, cue) for _, target, cues in categories
                           if (cue := next((term for term in cues if contains(sample, term)), None))]
                if not matches:
                    matches = [(subject, cue) for subject, terms in SUBJECTS.items()
                               if (cue := next((term for term in terms if contains(sample, term)), None))]
                if not matches:
                    matches = [(leaf, normalize(leaf)) for leaf in folders
                               if len(leaf) >= 4 and contains(sample, normalize(leaf))]
                # Temas concorrentes deixam a busca aberta para as páginas seguintes.
                if len(matches) == 1:
                    topic, cue = matches[0]
                    reason = f"{source} · página {pages} · {cue}"
                elif matches:
                    warnings.add("Mais de um tema na mesma página")
            # Guarda os primeiros trechos e o trecho decisivo sem carregar todo o livro na memória.
            if len(excerpts) < 3 or (topic and title):
                excerpts.append(raw[:1800])
            if title and topic:
                break
    if not title:
        warnings.add("Título não identificado")
    if not topic:
        warnings.add("Tema sem confirmação nas páginas")
    if not excerpts:
        warnings.add("Sem texto legível")
    return dict(text="\n".join(excerpts), title=title, title_source=title_source,
                adaptive_subject=topic, evidence=reason, ocr_pages=scanned,
                warning=" · ".join([f"{pages} de {total} páginas lidas", f"{scanned} com OCR", *sorted(warnings)]))
