"""Diagnóstico experimental da v2. O JSON inclui metadados, sugestões e evidências privadas.
Mantenha-o fora do repositório.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from engine_v2 import analyze, available_ocr
import subject_classifier as sc


def _decision_logic(proposal, adaptive_subject, adaptive_status, kind, ranked):
    """Infere sinais compatíveis com cada regra a partir dos resultados. Uma coincidência de temas
    não prova qual regra decidiu.
    """
    logics = []
    # A pontuação primária é recalculada com a lista de matérias recebida.
    if ranked.get("score", 0) >= 6:
        logics.append("A_primary")
    # O contexto pode substituir a classificação acadêmica.
    if kind.get("kind") != "Faculdade" and kind.get("suggestion"):
        logics.append("B_kind_override")
    # A semelhança com exemplos usa pesos de termos por pasta.
    # O relatório só consegue indicar quando essa regra seria possível.
    # O motor também exige origem na raiz e pontuação primária fraca.
    # A comparação com o tema adaptativo indica concordância ou divergência.
    if adaptive_subject and proposal.subject == adaptive_subject:
        logics.append("D_adaptive_decisive")
    if adaptive_subject and proposal.subject != adaptive_subject:
        logics.append("D_adaptive_computed_discarded")
    # Marca uma possibilidade de uso do modelo, sem atribuir causalidade.
    if kind.get("kind") == "Faculdade" and not adaptive_subject:
        logics.append("C_foldermodel_possible")
    return logics


def run_baseline(folder: Path, output: Path, use_ocr: bool = False) -> dict:
    """Reanalisa a pasta e grava um JSON detalhado. O recálculo primário usa categorias vazias e
    não reproduz a pontuação original.
    """
    root = folder.resolve(strict=True)
    proposals = analyze(root, use_ocr=use_ocr, scope="all")

    records = []
    for p in proposals:
        # Repete os componentes para comparar os resultados com a proposta final.
        import adaptive_analysis as aa
        result = aa.analyze_pdf(p.source, ocr=use_ocr, include_text=True)
        kind = sc.classify_kind(p.source.name, result.get("text", ""))
        ranked = sc.classify(p.source.name, result.get("text", ""), [])
        adaptive_subject = result.get("subject", "")
        adaptive_status = result.get("status", "")

        logics = _decision_logic(p, adaptive_subject, adaptive_status, kind, ranked)

        records.append({
            "file_hash_sha256": __import__("hashlib").sha256(p.source.read_bytes()).hexdigest(),
            "file_size_bytes": p.source.stat().st_size,
            "proposal_subject": p.subject,
            "proposal_alternative": p.alternative,
            "proposal_kind": p.kind,
            "proposal_needs_review": p.needs_review,
            "proposal_action": p.action,
            "proposal_new_folder": p.new_folder,
            "evidence": p.evidence,
            "warning": p.warning,
            "adaptive_subject": adaptive_subject,
            "adaptive_status": adaptive_status,
            "adaptive_score": result.get("score", 0),
            "adaptive_margin": result.get("margin", 0),
            "primary_score": ranked.get("score", 0),
            "primary_needs_review": ranked.get("needs_review", True),
            "kind": kind.get("kind", ""),
            "kind_suggestion": kind.get("suggestion", ""),
            "logics_affecting": logics,
            "pages_read": result.get("pages_read", ""),
            "ocr_pages": result.get("ocr_pages", ""),
            "text_chars": result.get("text_chars", 0),
            "metadata_title": result.get("metadata_title", ""),
        })

    # Os grupos de revisão e permanência podem incluir o mesmo arquivo.
    total = len(records)
    auto_move = [r for r in records if r["proposal_action"] == "MOVE" and not r["proposal_needs_review"]]
    review = [r for r in records if r["proposal_needs_review"]]
    defer = [r for r in records if r["proposal_action"] == "KEEP"]

    # Cada PDF pode contribuir com mais de um sinal.
    logic_counts = {}
    for r in records:
        for l in r["logics_affecting"]:
            logic_counts[l] = logic_counts.get(l, 0) + 1

    summary = {
        "total_pdfs": total,
        "auto_move_count": len(auto_move),
        "review_count": len(review),
        "keep_count": len(defer),
        "ocr_available": available_ocr()[0],
        "logic_counts": logic_counts,
        "adaptive_status_distribution": {},
        "adaptive_subject_distribution": {},
    }
    for r in records:
        s = r["adaptive_status"]
        summary["adaptive_status_distribution"][s] = summary["adaptive_status_distribution"].get(s, 0) + 1
        sub = r["adaptive_subject"] or "(none)"
        summary["adaptive_subject_distribution"][sub] = summary["adaptive_subject_distribution"].get(sub, 0) + 1

    out = {"summary": summary, "records": records}
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    return out


import argparse

def main():
    """Recebe pasta e destino, ativa OCR se solicitado e imprime as contagens da auditoria."""
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--ocr", action="store_true")
    args = parser.parse_args()
    result = run_baseline(args.folder, args.output, use_ocr=args.ocr)
    s = result["summary"]
    print(f"Total PDFs: {s['total_pdfs']}")
    print(f"Auto-move (no review): {s['auto_move_count']}")
    print(f"Review: {s['review_count']}")
    print(f"Keep: {s['keep_count']}")
    print(f"OCR available: {s['ocr_available']}")
    print(f"Logic counts: {s['logic_counts']}")
    print(f"Adaptive status: {s['adaptive_status_distribution']}")
    print(f"Output: {args.output}")


if __name__ == "__main__":
    main()