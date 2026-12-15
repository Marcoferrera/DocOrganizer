"""Compara o fluxo de revisão com e sem OCR e exporta métricas locais sem conteúdo de PDFs."""

import argparse
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
import sys
from time import perf_counter

from local_ocr import available_ocr
from review_plan import scan


def measure(root, enable_ocr, scope, ids, progress):
    """Executa o mesmo leitor da interface e registra apenas indicadores e tempos."""
    rows = []

    def observe(item, reading):
        """Usa identificadores temporários para comparar o mesmo PDF nas duas passagens."""
        pdf = item.pdf
        number = ids.setdefault(pdf.source, len(ids) + 1)
        source = reading.get("title_source", "").split()[0] if reading.get("title_source") else ""
        rows.append({
            "id": number,
            "identidade_verificada": pdf.identity is not None,
            "leitura_concluida": bool(reading),
            "texto_legivel": bool(reading.get("text", "").strip()),
            "titulo_sugerido": bool(item.title),
            "origem_titulo": {"Texto": "texto_nativo", "OCR": "ocr", "Metadados": "metadados"}.get(source),
            "pasta_sugerida": bool(item.folder),
            "paginas_examinadas": reading.get("pages_examined"),
            "paginas_total": reading.get("total_pages"),
            "paginas_ocr_concluido": reading.get("ocr_pages", 0),
        })

    start = perf_counter()
    scan(root, scope, enable_ocr, lambda: False, progress, observe=observe, use_history=False)
    summary = Counter({key: 0 for key in ("com_texto", "com_titulo", "com_pasta", "sem_identidade", "falhas_leitura", "paginas_ocr")})
    for row in rows:
        summary["com_texto"] += row["texto_legivel"]
        summary["com_titulo"] += row["titulo_sugerido"]
        summary["com_pasta"] += row["pasta_sugerida"]
        summary["sem_identidade"] += not row["identidade_verificada"]
        summary["falhas_leitura"] += not row["leitura_concluida"]
        summary["paginas_ocr"] += row["paginas_ocr_concluido"]
    return {"segundos": round(perf_counter() - start, 3), "total_pdfs": len(rows),
            "resumo": dict(summary), "documentos": rows}


def main():
    """Valida o escopo, roda as duas leituras e escreve um JSON novo fora da pasta analisada."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", type=Path, help="Pasta de PDFs")
    parser.add_argument("--scope", choices=("all", "inbox", "audit"), default="all")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    folder = args.folder
    if folder is None:
        import tkinter as tk
        from tkinter import filedialog

        window = tk.Tk()
        window.withdraw()
        try:
            selected = filedialog.askdirectory(parent=window, title="Escolha a pasta de PDFs")
        finally:
            window.destroy()
        if not selected:
            return
        folder = Path(selected)
    root = folder.resolve()
    if not root.is_dir():
        parser.error("Informe uma pasta existente.")
    report_dir = (Path(sys.executable).parent.parent / "relatorios" if getattr(sys, "frozen", False)
                  else Path(__file__).resolve().parent / "dist" / "debug")
    default_output = report_dir / (
        datetime.now().strftime("debug-%Y%m%d-%H%M%S-%f.json"))
    output = (args.output or default_output).resolve()
    if output.suffix.lower() != ".json" or output.is_relative_to(root):
        parser.error("Escolha um relatório .json fora da pasta analisada.")
    if output.exists():
        parser.error("O relatório já existe. Escolha outro nome.")
    ready, language = available_ocr()
    ids = {}

    def progress(_name, page, _total):
        """Mostra atividade sem revelar nomes dos PDFs no console."""
        if page == 1:
            print(".", end="", flush=True)

    print("Leitura sem OCR")
    off = measure(root, False, args.scope, ids, progress)
    print()
    on = None
    if ready:
        print(f"Leitura com OCR ({language})")
        on = measure(root, True, args.scope, ids, progress)
        print()
    else:
        print("OCR em português indisponível. Segunda passagem omitida.")
    report = {"formato": 1, "escopo": args.scope, "idiomas_ocr": language if ready else None,
              "sem_ocr": off, "com_ocr": on}
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
    print(f"Relatório: {output}")
    for label, result in (("Sem OCR", off), ("Com OCR", on)):
        if result is not None:
            summary = result["resumo"]
            print(f'{label}: {result["total_pdfs"]} PDFs, {summary["com_texto"]} com texto, '
                  f'{summary["com_titulo"]} com título, {summary["com_pasta"]} com pasta, '
                  f'{summary["paginas_ocr"]} páginas com OCR concluído em {result["segundos"]} s.')


if __name__ == "__main__":
    main()
