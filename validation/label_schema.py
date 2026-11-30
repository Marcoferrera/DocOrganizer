"""Schema for human labels used in the validation base.

A label is a JSON object with these fields.  No PDF content, no paths, no names
are ever stored in the public repo — only hashes and labels.
"""
import hashlib
import json
from pathlib import Path


LABEL_FIELDS = [
    "file_hash_sha256",        # identity (sha256 of the file at analysis time)
    "file_size_bytes",         # secondary identity
    "file_mtime_ns",           # tertiary identity
    "document_type",           # atividade | prova | livro | pessoal | certificado | comprovante | artigo | apostila | manual | outro
    "context",                 # faculdade | desenvolvimento | musica | pessoal | indefinido
    "subject_expected",        # folder name the human chose (or "" if none)
    "subject_alternative_ok",  # list of other acceptable folders
    "decision_expected",      # AUTO | REVIEW | DEFER | BLOCK
    "reason_code",            # why the human chose that (free text, redacted ok)
    "rater",                  # anonymised rater id
    "rated_at",               # ISO timestamp
    "confidence",             # 1-5
    "notes",                  # free text, no PII
]


def compute_file_identity(path: Path) -> dict:
    """Compute the stability token recommended for the v3 plan (Etapa 5)."""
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
    """Return a blank label template for a given PDF (read-only)."""
    ident = compute_file_identity(path)
    out = {k: "" for k in LABEL_FIELDS}
    out.update(ident)
    out["subject_alternative_ok"] = []
    out["rated_at"] = ""
    out["confidence"] = 0
    return out


def save_labels(path: Path, labels: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(labels, f, ensure_ascii=False, indent=2)


def load_labels(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return json.load(f)