"""Compara o inventário da v2 com decisões humanas e gera um resumo agregado da parcela revisada."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


def summarize(report: dict, labels: dict[str, str]) -> dict:
    """Confere o formato e os caminhos. Divide os erros pelos itens automáticos rotulados e
    retorna None se nenhum deles foi revisado.
    """
    if report.get("schema") != "docorganizer-baseline-v1":
        raise ValueError("Formato de baseline desconhecido")
    documents = report.get("documents")
    if not isinstance(documents, list):
        raise ValueError("Baseline sem documentos")
    paths = [row["path"] for row in documents]
    if len(paths) != len(set(paths)) or set(labels) - set(paths):
        raise ValueError("Rótulos desconhecidos ou caminhos repetidos no baseline")
    auto = [row for row in documents if row["decision"] == "AUTO"]
    reviewed = [row for row in auto if row["path"] in labels]
    errors = sum(row["subject"] != labels[row["path"]] for row in reviewed)
    return {
        "total": len(documents),
        "auto": len(auto),
        "auto_reviewed": len(reviewed),
        "auto_pending": len(auto) - len(reviewed),
        "auto_errors": errors,
        "auto_error_rate": errors / len(reviewed) if reviewed else None,
        "review_complete": len(reviewed) == len(auto),
    }


def load_labels(path: Path) -> dict[str, str]:
    """Exige o cabeçalho exato path,subject e uma única resposta preenchida para cada caminho
    informado.
    """
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["path", "subject"]:
            raise ValueError("CSV deve conter exatamente as colunas path,subject")
        labels = {}
        for row in reader:
            key = row["path"].replace("\\", "/").strip()
            value = row["subject"].strip()
            if not key or not value or key in labels:
                raise ValueError("Rótulo vazio ou caminho repetido")
            labels[key] = value
        return labels


def main() -> None:
    """Lê o inventário JSON e o CSV privado, imprime os indicadores e explica erros de formato na
    linha de comando.
    """
    parser = argparse.ArgumentParser(description="Resume rótulos privados sem mostrar nomes ou caminhos")
    parser.add_argument("report", type=Path)
    parser.add_argument("labels", type=Path)
    args = parser.parse_args()
    with args.report.open(encoding="utf-8") as stream:
        report = json.load(stream)
    try:
        result = summarize(report, load_labels(args.labels))
    except (KeyError, TypeError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
