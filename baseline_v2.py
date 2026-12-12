"""Mede as decisões da classificação antiga sem executar os movimentos. O relatório por documento
deve ficar em armazenamento privado.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from engine_v2 import analyze


def load_labels(path: Path) -> dict[str, str]:
    """Lê o CSV de referência, normaliza as barras e rejeita caminhos vazios ou repetidos para
    evitar contagens ambíguas.
    """
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        if not {"path", "subject"} <= set(reader.fieldnames or []):
            raise ValueError("Rótulos exigem as colunas path,subject")
        labels = {}
        for row in reader:
            key = row["path"].replace("\\", "/").strip()
            if not key or key in labels:
                raise ValueError(f"Caminho vazio ou repetido nos rótulos: {key!r}")
            labels[key] = row["subject"].strip()
        return labels


def baseline(root: Path, *, scope: str = "inbox", ocr: bool = False,
             labels: dict[str, str] | None = None) -> dict:
    """Classifica o escopo selecionado e conta AUTO, KEEP, REVIEW e DEFER. Calcula erros
    automáticos apenas onde há rótulo humano.
    """
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Origem deve ser uma pasta")
    rows = []
    for proposal in analyze(root, use_ocr=ocr, scope=scope):
        decision = ("AUTO" if proposal.action == "MOVE" and not proposal.needs_review
                    else "KEEP" if proposal.action == "KEEP" and not proposal.needs_review
                    else "REVIEW" if proposal.subject else "DEFER")
        relative = proposal.source.relative_to(root).as_posix()
        row = {
            "path": relative,
            "decision": decision,
            "subject": proposal.subject,
            "kind": proposal.kind,
            "needs_review": proposal.needs_review,
            "evidence": proposal.evidence,
            "warning": proposal.warning,
            "identity_present": proposal.identity is not None,
        }
        if labels is not None and relative in labels:
            row["expected_subject"] = labels[relative]
            row["correct"] = proposal.subject == labels[relative]
        rows.append(row)
    counts = Counter(row["decision"] for row in rows)
    verified_auto = [row for row in rows if row["decision"] == "AUTO" and "correct" in row]
    return {
        "schema": "docorganizer-baseline-v1",
        "root": str(root),
        "scope": scope,
        "ocr": ocr,
        "total": len(rows),
        "decisions": {key: counts[key] for key in ("AUTO", "KEEP", "REVIEW", "DEFER")},
        "labeled_auto": len(verified_auto),
        "auto_errors": sum(not row["correct"] for row in verified_auto),
        "documents": rows,
    }


def main() -> None:
    """Valida a origem e cria um JSON novo fora dela, recusando substituir um relatório existente."""
    parser = argparse.ArgumentParser(description="Mede propostas da v2; nunca move arquivos")
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--labels", type=Path, help="CSV revisado: path,subject (caminho relativo)")
    parser.add_argument("--scope", choices=("inbox", "audit", "all"), default="inbox")
    parser.add_argument("--ocr", action="store_true")
    args = parser.parse_args()
    if not args.source.is_dir():
        parser.error("A origem deve ser uma pasta existente")
    if args.output.resolve().is_relative_to(args.source.resolve()):
        parser.error("Salve o relatório fora da pasta de origem")
    labels = load_labels(args.labels) if args.labels else None
    result = baseline(args.source, scope=args.scope, ocr=args.ocr, labels=labels)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(f"{result['total']} PDFs; decisões: {result['decisions']}; "
          f"auto-movimentos rotulados: {result['labeled_auto']}; erros: {result['auto_errors']}")


if __name__ == "__main__":
    main()
