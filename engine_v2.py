"""Motor de análise e operações históricas da v2. O usuário confirma o lote antes de mover os PDFs.
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import sqlite3
import uuid
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable


from subject_classifier import FolderModel, classify, classify_kind, normalize, subject_names
from local_ocr import available_ocr
from adaptive_analysis import analyze_pdf, title_is_useful


APP_DIR = Path(os.environ.get("APPDATA", Path.home())) / "DocOrganizer"
DB_PATH = APP_DIR / "history_v2.db"
MAX_OCR_PAGES = 10
MAX_OCR_RENDER_PAGES = 2
MAX_PDF_MB = 100


def stability_token(path: Path) -> tuple[int, int, str]:
    """Combina tamanho, data de alteração e SHA-256 integral. Rejeita mudanças de tamanho ou data
    durante o cálculo.
    """
    before = path.stat()
    digest = sha256(path)
    after = path.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise RuntimeError("Arquivo mudou durante a análise")
    return before.st_size, before.st_mtime_ns, digest


def sha256(path: Path) -> str:
    """Lê o arquivo em blocos de um megabyte e devolve uma impressão digital de todo o conteúdo."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def extract_pdf(path: Path, use_ocr: bool = True) -> dict:
    """Aplica o limite de tamanho da leitura amostral e adapta a resposta do analisador ao formato
    usado pelo motor.
    """
    if path.stat().st_size > MAX_PDF_MB * 1024 * 1024:
        return {"text": "", "title": "", "warning": "PDF acima do limite de leitura de 100 MB", "ocr_pages": 0}
    result = analyze_pdf(path, ocr=use_ocr, include_text=True)
    return {"text": result.get("text", ""), "title": result["metadata_title"],
            "warning": result["warning"], "ocr_pages": len(result["ocr_pages"].split(",")) if result["ocr_pages"] else 0,
            "pages_read": result["pages_read"], "evidence": result["evidence"],
            "adaptive_subject": result["subject"], "adaptive_status": result["status"]}


def safe_name(name: str) -> str:
    """Limpa caracteres inválidos, encurta o nome base e acrescenta a extensão PDF. A validação da
    pasta ocorre separadamente.
    """
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", name).strip(" .")
    name = re.sub(r"\s+", " ", name)
    if not name or name.upper() in {"CON", "PRN", "AUX", "NUL"}:
        raise ValueError("Nome de arquivo inválido")
    return name[:150].rstrip(" .") + ".pdf"


def suggested_filename(original: str, title: str) -> str:
    """Usa o título dos metadados quando ele passa pelos filtros e conserva o nome original se a
    proposta falhar.
    """
    title = re.sub(r"\s+", " ", title or "").strip()
    if title_is_useful(title, original):
        try:
            return safe_name(title)
        except ValueError:
            pass
    return original


@dataclass
class Proposal:
    """Reúne origem, evidências, identidade, nome e decisão da v2. A interface atual converte a
    proposta em um item de revisão.
    """
    source: Path
    subject: str
    alternative: str
    evidence: str
    warning: str
    proposed_name: str
    original_name: str
    current_folder: str
    needs_review: bool
    action: str = "MOVE"
    excerpt: str = ""
    kind: str = "Indefinido"
    new_folder: bool = False
    identity: tuple[int, int, str] | None = None
    keep_original_name: bool = False
    folder_pending: bool = False
    draft_hash: str = ""
    title_evidence: str = ""


def analyze(root: Path, use_ocr: bool = True, progress: Callable[[int, int], None] | None = None,
            cancel: Callable[[], bool] | None = None, scope: str = "all", *, reader=None,
            on_read: Callable[[Proposal], None] | None = None, on_boundary=None) -> list[Proposal]:
    """Filtra o escopo, verifica a identidade antes e depois da leitura e combina assunto,
    contexto e exemplos. Um leitor opcional substitui a amostragem. O callback on_read recebe
    uma proposta preliminar sem exemplos de outras páginas/arquivos ainda não lidos.
    """
    root = root.resolve(strict=True)
    if scope not in {"all", "inbox", "audit"}:
        raise ValueError("Modo de análise inválido")
    subjects = subject_names(root)
    # O leitor da revisão inclui Triagem. O diagnóstico legado mantém sua exclusão histórica.
    all_documents = sorted((p for p in root.rglob("*") if p.suffix.lower() == ".pdf" and p.is_file() and not p.is_symlink() and (reader or "triagem" not in {normalize(part) for part in p.relative_to(root).parts[:-1]})), key=lambda p: str(p).lower())
    documents = [p for p in all_documents if scope == "all" or (p.parent == root) == (scope == "inbox")]
    extracted = []
    for index, path in enumerate(documents, 1):
        if cancel and cancel():
            break
        before = None
        try:
            # Verificar os dois lados da leitura evita associar pistas antigas ao arquivo substituído.
            before = stability_token(path)
            result = (reader or extract_pdf)(path, use_ocr)
        except InterruptedError:
            raise
        except Exception as error:
            result = {"text": "", "title": "", "warning": str(error), "ocr_pages": 0}
        try:
            result["identity"] = stability_token(path)
            if result["identity"] != before:
                raise RuntimeError("PDF alterado durante a leitura. Analise novamente.")
        except (OSError, RuntimeError) as error:
            result["identity"] = None
            result["warning"] = "; ".join(filter(None, (result.get("warning"), str(error))))
        extracted.append((path, result))
        if on_read and not (cancel and cancel()):
            on_read(_proposal_for(root, subjects, path, result))
        if progress:
            progress(index, len(documents))
        if on_boundary:
            on_boundary()
    examples = [(path.parent.name, path.name + " " + result["text"])
                for path, result in extracted if path.parent != root and result["text"].strip()]
    if scope == "inbox":
        # Na análise da raiz, até 15 exemplos por categoria alimentam a comparação sem OCR.
        per_folder = {}
        for path in all_documents:
            if cancel and cancel():
                break
            if path.parent == root or path.parent.name not in subjects:
                continue
            count = per_folder.get(path.parent.name, 0)
            if count >= 15:
                continue
            per_folder[path.parent.name] = count + 1
            try:
                sample = extract_pdf(path, use_ocr=False)
                if sample["text"].strip():
                    examples.append((path.parent.name, path.name + " " + sample["text"]))
            except Exception:
                pass
            finally:
                if on_boundary:
                    on_boundary()
    model = FolderModel(examples, subjects)
    return [_proposal_for(root, subjects, path, result, model) for path, result in extracted]


def _proposal_for(root, subjects, path, result, model=None):
    """Classifica um PDF lido. Sem modelo, a sugestão pode mudar ao final da leitura."""
    try:
        current = path.parent.name if path.parent != root else ""
        kind = classify_kind(path.name, result["text"])
        ranked = classify(path.name, result["text"], subjects, current)
        adaptive = result.get("adaptive_subject", "")
        # Uma pista adaptativa pode substituir uma classificação fraca, sempre com revisão.
        if adaptive and ranked["score"] < 6:
            ranked["suggestion"] = adaptive
            ranked["evidence"] = [result.get("evidence", "")]
            ranked["needs_review"] = True
        # O tipo documental tem prioridade fora do contexto de faculdade.
        if kind["kind"] != "Faculdade":
            ranked["suggestion"] = kind["suggestion"]
            ranked["alternative"] = ""
            ranked["evidence"] = [kind["evidence"]]
            ranked["needs_review"] = True
        elif model is not None and not current and ranked["score"] < 6:
            learned = model.suggest(path.name + " " + result["text"])
            if learned and learned[0][1] > 0.10:
                ranked["suggestion"] = learned[0][0]
                ranked["alternative"] = learned[1][0] if len(learned) > 1 else ranked["alternative"]
                ranked["evidence"] = ["semelhança com PDFs já organizados: " + ", ".join(learned[0][2])]
                ranked["needs_review"] = True
        subject = ranked["suggestion"]
        if subject == adaptive and result.get("evidence"):
            ranked["evidence"] = list(ranked["evidence"]) + ["Pistas por página: " + result["evidence"]]
        # Aqui True significa que ainda é necessário revisar, mesmo com uma sugestão disponível.
        confidence = ranked["needs_review"]
        warning = result["warning"]
        if result.get("pages_read"):
            warning = "; ".join(filter(None, (warning, "Páginas analisadas: " + result["pages_read"])))
        proposed_name = suggested_filename(path.name, result["title"])
        needs_review = confidence or kind["new_folder"] or (bool(warning) and not result["text"].strip()) or proposed_name != path.name
        proposal = Proposal(path, subject, ranked["alternative"], ", ".join(ranked["evidence"]), warning,
                            proposed_name, path.name, current, needs_review,
                            "KEEP" if needs_review or not subject or subject == current else "MOVE",
                            " ".join(result["text"].split())[:1400], kind["kind"],
                            bool(subject and not (root / subject).is_dir()), result.get("identity"))
        return proposal
    except Exception as error:
        return Proposal(path, "", "", "", str(error), path.name, path.name,
                        path.parent.name if path.parent != root else "", True, "KEEP")



def _connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    """Abre o histórico SQLite, prepara as tabelas e reconcilia cópias interrompidas quando o
    destino tem o conteúdo esperado e a origem sumiu.
    """
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    connection.execute("CREATE TABLE IF NOT EXISTS pending_titles (source TEXT PRIMARY KEY, filename TEXT NOT NULL, digest TEXT NOT NULL, mtime_ns INTEGER NOT NULL, evidence TEXT NOT NULL)")
    connection.execute("CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, started TEXT NOT NULL, status TEXT NOT NULL)")
    connection.execute("CREATE TABLE IF NOT EXISTS moves (id INTEGER PRIMARY KEY, session_id TEXT NOT NULL, source TEXT NOT NULL, destination TEXT NOT NULL, hash TEXT NOT NULL, status TEXT NOT NULL)")
    connection.execute("CREATE TABLE IF NOT EXISTS created_dirs (session_id TEXT NOT NULL, path TEXT NOT NULL, PRIMARY KEY (session_id, path))")
    connection.commit()
    # Recupera uma cópia concluída se a atualização final do histórico foi interrompida.
    for row in connection.execute("SELECT * FROM moves WHERE status='PLANNED'").fetchall():
        source, destination = Path(row["source"]), Path(row["destination"])
        if not source.exists() and destination.is_file() and sha256(destination) == row["hash"]:
            connection.execute("UPDATE moves SET status='MOVED' WHERE id=?", (row["id"],))
    connection.commit()
    return connection


def defer_folder(p: Proposal, filename: str, evidence: str, db_path: Path = DB_PATH,
                 evidence_hash: str = "") -> None:
    """Salva um nome revisado vinculado ao conteúdo e à data do PDF. A pasta permanece pendente
    até nova decisão.
    """
    if safe_name(Path(filename).stem) != filename or Path(filename).name != filename:
        raise ValueError("Nome de PDF inválido")
    if not p.identity or stability_token(p.source) != p.identity:
        raise ValueError("Arquivo alterado. Analise novamente.")
    digest = sha256(p.source)
    if (evidence_hash and evidence_hash != digest) or stability_token(p.source) != p.identity:
        raise ValueError("Arquivo alterado. Analise novamente.")
    with closing(_connection(db_path)) as db:
        db.execute("INSERT OR REPLACE INTO pending_titles VALUES (?, ?, ?, ?, ?)",
                   (str(p.source), filename, digest, p.identity[1], evidence))
        db.commit()
    p.proposed_name, p.title_evidence, p.draft_hash = filename, evidence, digest
    p.folder_pending, p.needs_review, p.action, p.keep_original_name = True, True, "KEEP", False


def restore_titles(proposals: list[Proposal], db_path: Path = DB_PATH) -> list[Proposal]:
    """Consulta os rascunhos por caminho e só reaplica o nome se data e conteúdo ainda
    coincidirem.
    """
    if not db_path.exists():
        return proposals
    with closing(_connection(db_path)) as db:
        for p in proposals:
            row = db.execute("SELECT * FROM pending_titles WHERE source=?", (str(p.source),)).fetchone()
            if row is None:
                continue
            p.folder_pending, p.needs_review, p.action = True, True, "KEEP"
            if p.identity and p.identity[1] == row["mtime_ns"] and sha256(p.source) == row["digest"]:
                p.proposed_name, p.title_evidence, p.draft_hash = row["filename"], row["evidence"], row["digest"]
            else:
                p.warning = "PDF alterado. Confira o nome novamente. " + p.warning
    return proposals


def discard_title(p: Proposal, db_path: Path = DB_PATH) -> None:
    """Remove o título adiado do histórico e limpa os campos correspondentes da proposta."""
    if p.folder_pending or p.draft_hash:
        with closing(_connection(db_path)) as db:
            db.execute("DELETE FROM pending_titles WHERE source=?", (str(p.source),))
            db.commit()
    p.folder_pending, p.draft_hash, p.title_evidence = False, "", ""


def _destination(root: Path, subject: str, filename: str) -> Path:
    """Valida cada segmento da pasta e a extensão do arquivo. Devolve um caminho dentro da raiz
    sem criar o destino.
    """
    parts = subject.replace("\\", "/").split("/")
    if not parts or any(not part or part in {".", ".."} or part.strip(" .") != part or re.fullmatch(r"(?i)(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?", part) or any(c in part for c in '<>:"|?*') for part in parts):
        raise ValueError("Pasta de destino inválida")
    if Path(filename).name != filename or Path(filename).suffix.lower() != ".pdf":
        raise ValueError("Nome de PDF inválido")
    destination = root.joinpath(*parts) / filename
    if any(parent.is_symlink() for parent in (root.joinpath(*parts[:i]) for i in range(1, len(parts) + 1))) or not destination.parent.resolve().is_relative_to(root.resolve()):
        raise ValueError("Destino fora da pasta selecionada")
    return destination


def _unique_destination(destination: Path, source_hash: str) -> Path | None:
    """Retorna o caminho livre, sinaliza uma cópia idêntica com None ou procura um sufixo numérico
    disponível.
    """
    if not destination.exists():
        return destination
    if sha256(destination) == source_hash:
        return None
    for number in range(1, 10000):
        candidate = destination.with_name(f"{destination.stem}_{number}{destination.suffix}")
        if not candidate.exists():
            return candidate
    raise RuntimeError("Não foi possível escolher nome livre")


def _safe_copy_then_delete(source: Path, destination: Path, expected_hash: str) -> None:
    """Copia para um temporário e compara os hashes antes de publicar e remover a origem. Tenta
    reverter a cópia se a remoção falhar.
    """
    destination.parent.mkdir(parents=True, exist_ok=True)
    temp = destination.parent / f".docorganizer-{uuid.uuid4().hex}.tmp"
    try:
        with source.open("rb") as reader, temp.open("xb") as writer:
            shutil.copyfileobj(reader, writer, 1024 * 1024)
            writer.flush()
            os.fsync(writer.fileno())
        shutil.copystat(source, temp)
        if sha256(temp) != expected_hash or sha256(source) != expected_hash:
            raise RuntimeError("Arquivo mudou durante a cópia")
        if os.name == "nt":
            os.rename(temp, destination)  # O Windows recusa a troca quando já há um destino com esse nome.
        else:
            os.link(temp, destination)  # O vínculo é criado atomicamente e falha se o nome estiver ocupado.
        try:
            if sha256(source) != expected_hash:
                raise RuntimeError("Origem mudou antes da remoção")
            source.unlink()
        except Exception:
            if destination.is_file() and sha256(destination) == expected_hash:
                destination.unlink()
            raise
    finally:
        temp.unlink(missing_ok=True)


def execute(root: Path, proposals: list[Proposal], db_path: Path = DB_PATH, progress: Callable[[int, int], None] | None = None, cancel: Callable[[], bool] | None = None) -> dict:
    """Executa movimentos históricos da v2 para propostas elegíveis. Registra a sessão e cada
    resultado no SQLite, inclusive falhas parciais.
    """
    root = root.resolve(strict=True)
    # O lote confirmado contém cópias das propostas. O plano exportado continua descritivo.
    approved = [p for p in proposals if p.action == "MOVE" and p.subject and not p.needs_review and not p.folder_pending]
    session_id = uuid.uuid4().hex
    moved_paths = {}
    counts = {"moved": 0, "skipped": 0, "failed": 0}
    errors = []
    with closing(_connection(db_path)) as db:
        db.execute("INSERT INTO sessions VALUES (?, ?, ?)", (session_id, datetime.now().isoformat(), "RUNNING"))
        db.commit()
        for index, proposal in enumerate(approved, 1):
            if cancel and cancel():
                break
            source = proposal.source
            try:
                if not source.is_file() or source.is_symlink() or not source.resolve().is_relative_to(root):
                    raise ValueError("Origem inválida ou ausente")
                if proposal.identity is None or stability_token(source) != proposal.identity:
                    raise RuntimeError("Arquivo mudou desde a análise; analise novamente")
                source_hash = sha256(source)
                if proposal.draft_hash and proposal.draft_hash != source_hash:
                    raise ValueError("Arquivo mudou após a aprovação do nome.")
                if stability_token(source) != proposal.identity:
                    raise RuntimeError("Arquivo mudou durante a preparação; analise novamente")
                filename = source.name if proposal.keep_original_name else proposal.proposed_name
                target = _destination(root, proposal.subject, filename)
                if source.resolve() == target.resolve():
                    counts["skipped"] += 1
                    continue
                # Um nome explicitamente preservado ou salvo impede a escolha silenciosa de um sufixo.
                exact_name = proposal.keep_original_name or bool(proposal.draft_hash)
                if exact_name and target.exists() and sha256(target) != source_hash:
                    raise ValueError("Nome ocupado no destino. Escolha outra pasta ou aprove outro nome.")
                if not exact_name:
                    target = _unique_destination(target, source_hash)
                elif target.exists():
                    target = None
                if target is None:
                    counts["skipped"] += 1
                    continue
                absent_dirs = []
                parent = target.parent
                while parent != root and not parent.exists():
                    absent_dirs.append(parent)
                    parent = parent.parent
                # Grava a intenção antes da cópia para permitir a reconciliação no próximo acesso.
                cursor = db.execute("INSERT INTO moves (session_id, source, destination, hash, status) VALUES (?, ?, ?, ?, 'PLANNED')", (session_id, str(source), str(target), source_hash))
                db.commit()
                _safe_copy_then_delete(source, target, source_hash)
                for directory in absent_dirs:
                    db.execute("INSERT OR IGNORE INTO created_dirs VALUES (?, ?)", (session_id, str(directory)))
                db.execute("UPDATE moves SET status='MOVED' WHERE id=?", (cursor.lastrowid,))
                db.execute("DELETE FROM pending_titles WHERE source=?", (str(source),))
                db.commit()
                moved_paths[source] = target
                counts["moved"] += 1
            except Exception as error:
                counts["failed"] += 1
                errors.append(f"{source.name}: {error}")
                db.execute("INSERT INTO moves (session_id, source, destination, hash, status) VALUES (?, ?, ?, ?, 'FAILED')",
                           (session_id, str(source), "", ""))
                db.commit()
            if progress:
                progress(index, len(approved))
        status = "CANCELLED" if cancel and cancel() else "PARTIAL" if counts["failed"] else "DONE"
        db.execute("UPDATE sessions SET status = ? WHERE id = ?", (status, session_id))
        db.commit()
    return {"session_id": session_id, **counts, "moved_paths": moved_paths, "status": status, "errors": errors}


@dataclass(frozen=True)
class UndoMove:
    """Identifica uma linha do histórico com o caminho original, a localização atual e o hash
    esperado para restauração.
    """
    id: int
    original: Path
    current: Path
    digest: str


@dataclass(frozen=True)
class UndoPlan:
    """Fixa a pasta, a sessão e a sequência de movimentos conferidos para impedir que uma sessão
    nova substitua a escolhida.
    """
    root: Path
    session_id: str
    moves: tuple[UndoMove, ...]


def _undo_path_in_root(path: Path, root: Path) -> bool:
    """Verifica o caminho absoluto e o caminho resolvido contra a raiz. Em caso de erro, bloqueia
    a restauração.
    """
    try:
        return path.is_absolute() and path.is_relative_to(root) and path.resolve().is_relative_to(root)
    except (OSError, RuntimeError):
        return False


def _undo_moves(db: sqlite3.Connection, session_id: str) -> tuple[UndoMove, ...]:
    """Lê apenas movimentos concluídos da sessão, do mais recente ao mais antigo, para desfazê-los
    na ordem inversa.
    """
    rows = db.execute(
        "SELECT id, source, destination, hash FROM moves "
        "WHERE session_id=? AND status='MOVED' ORDER BY id DESC", (session_id,))
    return tuple(UndoMove(row["id"], Path(row["source"]), Path(row["destination"]), row["hash"]) for row in rows)


def preview_undo(root: Path, db_path: Path = DB_PATH) -> UndoPlan | None:
    """Procura a sessão mais recente cujas origens e destinos estejam todos dentro da pasta
    escolhida.
    """
    root = root.resolve(strict=True)
    with closing(_connection(db_path)) as db:
        sessions = db.execute(
            "SELECT s.id FROM sessions s WHERE EXISTS ("
            "SELECT 1 FROM moves m WHERE m.session_id=s.id AND m.status='MOVED') "
            "ORDER BY s.started DESC, s.rowid DESC")
        for row in sessions:
            moves = _undo_moves(db, row["id"])
            if moves and all(_undo_path_in_root(p, root) for m in moves for p in (m.original, m.current)):
                return UndoPlan(root, row["id"], moves)
    return None


def last_undoable(db_path: Path = DB_PATH) -> str | None:
    """Busca a última sessão com movimentos disponíveis no histórico geral, sem limitar por pasta."""
    with closing(_connection(db_path)) as db:
        row = db.execute("SELECT s.id FROM sessions s JOIN moves m ON m.session_id=s.id AND m.status='MOVED' GROUP BY s.id ORDER BY s.started DESC LIMIT 1").fetchone()
        return row[0] if row else None


def undo_last(db_path: Path = DB_PATH, *, plan: UndoPlan | None = None) -> dict:
    """Revalida a sessão, o conteúdo e a disponibilidade das origens. Restaura os itens possíveis
    e contabiliza os bloqueios.
    """
    session_id = plan.session_id if plan is not None else last_undoable(db_path)
    if not session_id:
        return {"restored": 0, "blocked": 0, "session_id": None}
    restored_paths = {}
    restored = blocked = 0
    errors = []
    with closing(_connection(db_path)) as db:
        items = _undo_moves(db, session_id)
        # Uma prévia vencida deve ser refeita antes de iniciar qualquer restauração.
        if plan is not None and (not items or items != plan.moves or not plan.root.is_dir()):
            raise RuntimeError("A sessão mudou desde a conferência. Abra Desfazer novamente.")
        for item in items:
            source, destination = item.original, item.current
            try:
                if plan is not None and not all(_undo_path_in_root(p, plan.root) for p in (source, destination)):
                    raise RuntimeError("Caminho fora da pasta conferida")
                if not destination.is_file() or source.exists() or sha256(destination) != item.digest:
                    raise RuntimeError("Arquivo ausente, alterado ou origem ocupada")
                _safe_copy_then_delete(destination, source, item.digest)
                db.execute("UPDATE moves SET status='UNDONE' WHERE id=?", (item.id,))
                db.commit()
                restored_paths[destination] = source
                restored += 1
            except Exception as error:
                blocked += 1
                errors.append(f"{destination.name}: {error}")
        for row in db.execute("SELECT path FROM created_dirs WHERE session_id=? ORDER BY LENGTH(path) DESC", (session_id,)).fetchall():
            try:
                path = Path(row["path"])
                if plan is None or (path != plan.root and _undo_path_in_root(path, plan.root)):
                    path.rmdir()  # rmdir só remove diretórios vazios registrados na sessão.
            except OSError:
                pass
        db.execute("UPDATE sessions SET status=? WHERE id=?", ("UNDO_PARTIAL" if blocked else "UNDONE", session_id))
        db.commit()
    return {"restored_paths": restored_paths, "restored": restored, "blocked": blocked, "session_id": session_id, "errors": errors}
