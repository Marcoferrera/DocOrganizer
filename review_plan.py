"""Converte propostas do motor em decisões humanas. Os únicos arquivos produzidos aqui são planos
para consulta.
"""
from __future__ import annotations

import json
from html import escape
import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path

from adaptive_analysis import contains
from engine_v2 import Proposal, _destination, safe_name, stability_token
from subject_classifier import normalize


# Estas pistas complementam apenas a revisão. A medição da v2 usa as regras históricas.
CATEGORIES = (
    ("Fiscal", "Notas fiscais", ("nota fiscal", "danfe", "nf-e", "nfs-e")),
    ("Financeiro", "Finanças", ("fatura do cartao", "boleto bancario", "extrato bancario", "comprovante de pagamento")),
    ("Jurídico", "Contratos", ("contrato de", "termo aditivo", "instrumento particular")),
    ("Saúde", "Saúde", ("laudo medico", "resultado de exame", "receita medica", "atestado medico")),
    ("Formação", "Certificados", ("certificado de conclusao", "certificamos que", "certificado de participacao")),
    ("Técnico", "Manuais", ("manual de instalacao", "manual do usuario", "ficha tecnica", "especificacao tecnica", "manual de instrucoes")),
    ("Pessoal", "Pessoal", ("carteira de identidade", "comprovante de residencia", "certidao de nascimento")),
)


def folder_index(root):
    """Lista caminhos relativos de pastas dentro da raiz para preservar a grafia e distinguir
    subpastas de mesmo nome.
    """
    return sorted((path.relative_to(root).as_posix() for path in root.rglob("*")
                   if path.is_dir() and not path.is_symlink() and path.resolve().is_relative_to(root)),
                  key=normalize)


@dataclass
class Review:
    """Mantém separadas a proposta recebida, a opção de título, o nome editável e a decisão do
    usuário.
    """
    pdf: Proposal
    folder: str
    filename: str
    title: str
    state: str = "Revisar"
    provisional: bool = False

    def approve(self, root, folder, name):
        """Valida a identidade disponível, o nome para Windows e os limites da pasta antes de
        registrar a escolha em memória.
        """
        if not self.pdf.identity:
            raise ValueError("Analise novamente para identificar o arquivo.")
        folder = folder.strip().replace("\\", "/")
        if not folder:
            raise ValueError("Escolha uma pasta ou clique em Manter.")
        if name != self.pdf.source.name:
            name = name.strip()
            if not name.lower().endswith(".pdf"):
                name += ".pdf"
            if safe_name(name[:-4]) != name or re.match(r"(?i)^(con|prn|aux|nul|com[1-9]|lpt[1-9])\.", name):
                raise ValueError("Use um nome de PDF válido para Windows.")
        _destination(root, folder, name)
        self.folder, self.filename, self.state = folder, name, "Aprovados"

    def keep(self, root):
        """Registra a pasta relativa e o nome original como decisão de manter o PDF onde está."""
        self.folder = self.pdf.source.parent.relative_to(root).as_posix()
        self.filename = self.pdf.source.name
        self.state = "Manter"


def prepare(proposals, folders):
    """Coloca todos os itens em revisão, cruza pistas com pastas existentes e usa o nome original
    até uma escolha explícita.
    """
    # O último segmento identifica equivalências mesmo dentro de pastas aninhadas.
    by_leaf = {}
    for folder in folders:
        by_leaf.setdefault(normalize(folder.split("/")[-1]), []).append(folder)
    reviews = []
    for p in proposals:
        # Reinicia a decisão para exigir conferência individual na nova tela.
        p.action, p.needs_review = "KEEP", True
        subject = p.subject
        sample = normalize(p.source.stem.replace("_", " ").replace("-", " ") + " " + p.excerpt[:650])
        hits = [(kind, target, term) for kind, target, cues in CATEGORIES
                if (term := next((cue for cue in cues if contains(sample, cue)), None))]
        if len(hits) == 1:
            p.kind, subject, cue = hits[0]
            p.evidence = f"Expressão encontrada: {cue}"
        elif len(hits) > 1:
            subject = ""
            p.evidence = "Indícios de mais de um tipo: " + ", ".join(hit[2] for hit in hits)
        if not subject and not hits and p.kind == "Indefinido":
            matches = [leaf for leaf in by_leaf if len(leaf) >= 5 and contains(sample, leaf)]
            if len(matches) == 1:
                subject = matches[0]
                p.evidence = f"Nome de pasta encontrado no texto ou arquivo: {subject}"
        existing = by_leaf.get(normalize(subject.split("/")[-1]), [])
        if subject not in folders and len(existing) == 1:
            subject = existing[0]
        # Nomes repetidos em caminhos diferentes exigem que o usuário escolha a pasta.
        elif subject not in folders and len(existing) > 1:
            p.evidence += " · Várias pastas com o mesmo nome. Escolha o caminho."
            subject = ""
        title = p.proposed_name if p.proposed_name != p.source.name else ""
        reviews.append(Review(p, subject, p.source.name, title))
    return reviews


def readable_plan(data):
    """Gera uma tabela HTML para consulta offline. Escapa os nomes para que sejam exibidos como
    texto no navegador.
    """
    rows = []
    for row in data["documentos"]:
        keep = row["decisao"] == "manter"
        folder = row["pasta"]
        target = "Manter no local atual" if keep else f"{folder}/{row['nome']}"
        rows.append(f"<tr><td>{escape(row['origem'])}</td><td>{escape(target)}</td></tr>")
    return f"""<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<title>Plano de organização · DocOrganizer</title>
<style>body{{font:16px/1.5 system-ui;color:#17314a;max-width:1080px;margin:4% auto;padding:0 2rem}}
h1{{margin:0}}p{{overflow-wrap:anywhere}}th{{background:#096b62;color:white;text-align:left}}
table{{border-collapse:collapse;width:100%;table-layout:fixed}}
td,th{{padding:12px;overflow-wrap:anywhere;border-bottom:1px solid #dce4ec}}
tr:nth-child(even){{background:#f3f7fa}}tr{{break-inside:avoid}}</style>
<h1>Plano de organização</h1><p>{escape(data['pasta_base'])}</p>
<p>{len(rows)} documentos revisados. Os arquivos originais continuam no lugar.
Confira se há nomes repetidos antes de fazer alterações manuais.</p>
<table><thead><tr><th>Arquivo original</th><th>Organização sugerida</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></html>"""


def save_plan(root, reviews, output):
    """Exige revisão completa e confere as origens. Grava um temporário ao lado da saída e publica
    o plano sem substituir outro arquivo.
    """
    if not reviews or any(item.state not in ("Aprovados", "Manter") for item in reviews):
        raise ValueError("Revise todos os documentos antes de confirmar.")
    if output.suffix.lower() not in {".json", ".html"}:
        raise ValueError("Escolha um arquivo .html ou .json novo para o plano.")
    rows = []
    for item in reviews:
        p = item.pdf
        if p.source.is_symlink() or not p.source.resolve().is_relative_to(root):
            raise ValueError("Origem fora da pasta analisada.")
        if item.state == "Aprovados":
            _destination(root, item.folder, item.filename)
        if p.identity and stability_token(p.source) != p.identity:
            raise ValueError(f"{p.source.name} mudou desde a análise. Analise novamente.")
        rows.append({"origem": p.source.relative_to(root).as_posix(),
                     "sha256": p.identity[2] if p.identity else None,
                     "decisao": "sugerir" if item.state == "Aprovados" else "manter",
                     "pasta": item.folder, "nome": item.filename, "tipo": p.kind})
    data = {"versao": 1, "modo": "somente_sugestoes", "pasta_base": str(root), "documentos": rows}
    # Usar o mesmo diretório mantém a publicação final no mesmo sistema de arquivos.
    with tempfile.NamedTemporaryFile(dir=output.parent, delete=False, mode="w", encoding="utf-8") as stream:
        temporary = Path(stream.name)
        try:
            if output.suffix.lower() == ".html":
                stream.write(readable_plan(data))
            else:
                json.dump(data, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        except Exception:
            stream.close()
            temporary.unlink(missing_ok=True)
            raise
    try:
        if os.name == "nt":
            temporary.rename(output)
        else:
            os.link(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)


def scan(root, scope, ocr, cancel, progress, *, on_item=None, on_boundary=None):
    """Combina leitura progressiva, classificação e títulos salvos. Devolve os itens revisáveis e
    o índice de pastas para a janela.
    """
    from engine_v2 import analyze
    from progressive_reader import read_pdf
    folders = folder_index(root)
    leaves = sorted({path.split("/")[-1] for path in folders})
    evidence = {}

    def reader(path, use_ocr):
        """Adapta a leitura de um arquivo ao motor da v2 e guarda as evidências por caminho para
        compor a revisão.
        """
        data = read_pdf(path, use_ocr, cancel, lambda n, total: progress(path.name, n, total),
                        CATEGORIES, leaves)
        evidence[path] = data
        return data

    def ready(proposal):
        review, = _build_reviews([proposal], folders, evidence)
        review.provisional = True
        on_item(review, folders)

    proposals = analyze(root, ocr, cancel=cancel, scope=scope, reader=reader,
                        on_read=ready if on_item is not None else None, on_boundary=on_boundary)
    if cancel():
        raise InterruptedError
    return _build_reviews(proposals, folders, evidence), folders


def _build_reviews(proposals, folders, evidence):
    """Enriquece a evidência e preserva títulos adiados tanto na prévia como no lote final."""
    from engine_v2 import restore_titles
    items = prepare(restore_titles(proposals), folders)
    for item in items:
        p = item.pdf
        data = evidence.get(p.source)
        if not data:
            item.folder = item.title = ""
            p.evidence = "Não foi possível ler este PDF. Confira o original."
            continue
        # O rascunho histórico válido tem preferência sobre o título detectado nesta leitura.
        if not p.folder_pending:
            p.title_evidence = data["title_source"]
            item.title = safe_name(data["title"]) if data["title"] else ""
        topic = data["adaptive_subject"]
        if data.get("credential"):
            p.kind = "Formação"
            p.evidence = data["evidence"]
            p.alternative = ""
            item.folder = ""
            # Uma pasta equivalente já existente tem prioridade sobre a criação de categoria.
            for alias in (topic, "Diplomas e Certificados", "Certificados e Diplomas", "Formação"):
                choices = [name for name in folders if normalize(name.split("/")[-1]) == normalize(alias)]
                if choices:
                    if len(choices) == 1:
                        item.folder = choices[0]
                    break
            else:
                item.folder = topic
        elif topic and (not item.folder or p.kind == "Indefinido"):
            matches = [name for name in folders if normalize(name.split("/")[-1]) == normalize(topic)]
            if len(matches) <= 1:
                item.folder = matches[0] if matches else topic
                p.evidence = data["evidence"]
        if data["evidence"] and data["evidence"] not in p.evidence:
            p.evidence = " · ".join(filter(None, (p.evidence, data["evidence"])))
        if not data["text"].strip():
            item.folder = ""
            p.evidence = "Confira o arquivo original."
    return items
