"""Formato JSON para revisão humana privada. Identificadores e anotações devem ficar fora do
repositório.
"""
import hashlib
import json
from pathlib import Path


LABEL_FIELDS = [
    "file_hash_sha256",        # SHA-256 integral na data da análise
    "file_size_bytes",         # tamanho em bytes
    "file_mtime_ns",           # data de modificação em nanossegundos
    "document_type",           # atividade | prova | livro | pessoal | certificado | comprovante | artigo | apostila | manual | outro
    "context",                 # faculdade | desenvolvimento | musica | pessoal | indefinido
    "subject_expected",        # pasta escolhida pelo revisor ou campo vazio
    "subject_alternative_ok",  # outras pastas aceitáveis
    "decision_expected",      # AUTO | REVIEW | DEFER | BLOCK
    "reason_code",            # justificativa da decisão, sem dados pessoais
    "rater",                  # identificador anônimo do revisor
    "rated_at",               # data e hora em formato ISO
    "confidence",             # confiança de 1 a 5 após a revisão
    "notes",                  # observações sem dados pessoais
]


def compute_file_identity(path: Path) -> dict:
    """Calcula SHA-256 em blocos e coleta tamanho e data para identificar a versão do PDF que
    recebeu o rótulo.
    """
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    st = path.stat()
    return {
        "file_hash_sha256": h.hexdigest(),
        "file_size_bytes": st.st_size,
        "file_mtime_ns": st.st_mtime_ns,
    }


def make_label_template(path: Path) -> dict:
    """Inicializa os campos da revisão com a identidade do PDF, alternativas vazias e confiança
    zero antes da avaliação.
    """
    ident = compute_file_identity(path)
    out = {k: "" for k in LABEL_FIELDS}
    out.update(ident)
    out["subject_alternative_ok"] = []
    out["rated_at"] = ""
    out["confidence"] = 0
    return out


def save_labels(path: Path, labels: list[dict]) -> None:
    """Cria as pastas necessárias e grava a lista em UTF-8, substituindo o JSON de destino se ele
    já existir.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(labels, f, ensure_ascii=False, indent=2)


def load_labels(path: Path) -> list[dict]:
    """Lê o JSON como foi salvo. A validação dos campos e a interpretação dos rótulos cabem ao
    consumidor.
    """
    with path.open(encoding="utf-8") as f:
        return json.load(f)