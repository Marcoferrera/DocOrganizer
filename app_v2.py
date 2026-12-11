"""DocOrganizer 2: offline review-first Windows desktop interface."""

from __future__ import annotations

import os
import sys
import queue
import subprocess
import threading
import sqlite3
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk

from engine_v2 import Proposal, _destination, analyze, available_ocr, execute, preview_undo, safe_name, undo_last
from subject_classifier import subject_names
from engine_v2 import defer_folder, discard_title, restore_titles, sha256


class UndoPreviewDialog(simpledialog.Dialog):
    def __init__(self, parent, plan):
        self.plan = plan
        super().__init__(parent, "Conferir arquivos para desfazer")

    def body(self, frame):
        ttk.Label(frame, text=f"Pasta selecionada: {self.plan.root}", wraplength=660).pack(anchor="w", padx=8, pady=(8, 3))
        ttk.Label(frame, text=f"{len(self.plan.moves)} PDF(s) nesta sessão. Arquivos alterados ou com origem ocupada não serão restaurados.",
                  wraplength=660).pack(anchor="w", padx=8, pady=(0, 8))
        listing = ttk.Frame(frame)
        listing.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        bar = ttk.Scrollbar(listing, orient="vertical")
        bar.pack(side="right", fill="y")
        details = tk.Text(listing, width=78, height=12, wrap="char", yscrollcommand=bar.set)
        details.pack(side="left", fill="both", expand=True)
        bar.config(command=details.yview)
        for move in self.plan.moves:
            current = move.current.relative_to(self.plan.root)
            original = move.original.relative_to(self.plan.root)
            details.insert("end", f"De: {current}\nPara: {original}\n\n")
        details.configure(state="disabled")
        return details

    def buttonbox(self):
        box = ttk.Frame(self)
        ttk.Button(box, text="Restaurar estes PDFs", command=self.ok).pack(side="left", padx=6, pady=6)
        cancel = ttk.Button(box, text="Cancelar", command=self.cancel)
        cancel.pack(side="left", padx=6, pady=6)
        self.bind("<Escape>", self.cancel)
        box.pack()
        return cancel

    def apply(self):
        self.result = True


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("DocOrganizer 2 — Organização de PDFs")
        root.geometry("1320x800")
        icon = (Path(getattr(sys, "_MEIPASS", Path(__file__).parent)) / "assets" / "docorganizer.ico")
        if icon.exists():
            root.iconbitmap(str(icon))
        self.folder = tk.StringVar(value=str(Path.home() / "Desktop" / "PDF") if (Path.home() / "Desktop" / "PDF").is_dir() else "")
        self.ocr = tk.BooleanVar(value=True)
        self.scope = tk.StringVar(value="inbox")
        self.search = tk.StringVar()
        self.filter = tk.StringVar(value="Todos")
        self.status = tk.StringVar(value="Selecione a pasta e clique em Analisar.")
        self.events = queue.Queue()
        self.proposals: list[Proposal] = []
        self.cancelled = False
        self.running = False
        self._build()
        self.root.after(100, self._poll)

    def _build(self):
        menu = tk.Menu(self.root)
        menu.add_command(label="Revisar livro (piloto PRO)", command=self._preview_book)
        self.root.config(menu=menu)
        frame = ttk.Frame(self.root, padding=12)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(4, weight=1)
        ttk.Label(frame, text="Pasta dos PDFs").grid(row=0, column=0, sticky="w")
        self.folder_entry = ttk.Entry(frame, textvariable=self.folder)
        self.folder_entry.grid(row=0, column=1, sticky="ew", padx=8)
        self.choose_button = ttk.Button(frame, text="Escolher...", command=self._choose)
        self.choose_button.grid(row=0, column=2)
        options = ttk.Frame(frame)
        options.grid(row=1, column=0, columnspan=3, sticky="ew", pady=8)
        ttk.Checkbutton(options, text="Usar OCR para páginas escaneadas", variable=self.ocr).pack(side="left")
        self.ocr_label = ttk.Label(options, text="")
        self.ocr_label.pack(side="left", padx=12)
        self.inbox_radio = ttk.Radiobutton(options, text="PDFs soltos", variable=self.scope, value="inbox", command=self._change_scope)
        self.inbox_radio.pack(side="left", padx=(20, 4))
        self.audit_radio = ttk.Radiobutton(options, text="Auditar subpastas", variable=self.scope, value="audit", command=self._change_scope)
        self.audit_radio.pack(side="left")
        ok, _ = available_ocr()
        self.ocr_label.config(text="OCR em português disponível" if ok else "OCR indisponível: instale Tesseract com idioma português")
        toolbar = ttk.Frame(frame)
        toolbar.grid(row=2, column=0, columnspan=3, sticky="ew", pady=4)
        self.analyze_button = ttk.Button(toolbar, text="Analisar", command=self._analyze)
        self.analyze_button.pack(side="left", padx=3)
        self.review_button = ttk.Button(toolbar, text="Revisar selecionado", command=self._review)
        self.review_button.pack(side="left", padx=3)
        self.open_button = ttk.Button(toolbar, text="Abrir PDF", command=self._open_selected)
        self.open_button.pack(side="left", padx=3)
        self.new_folder_button = ttk.Button(toolbar, text="Criar pasta", command=self._new_folder)
        self.new_folder_button.pack(side="left", padx=3)
        self.execute_button = ttk.Button(toolbar, text="Organizar plano aprovado", command=self._execute)
        self.execute_button.pack(side="left", padx=3)
        self.undo_button = ttk.Button(toolbar, text="Desfazer última sessão", command=self._undo)
        self.undo_button.pack(side="left", padx=3)
        self.cancel_button = ttk.Button(toolbar, text="Cancelar", command=self._cancel, state="disabled")
        self.cancel_button.pack(side="left", padx=3)
        filters = ttk.Frame(frame)
        filters.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(3, 5))
        ttk.Label(filters, text="Buscar").pack(side="left")
        ttk.Entry(filters, textvariable=self.search, width=42).pack(side="left", padx=(8, 16))
        ttk.Label(filters, text="Mostrar").pack(side="left")
        ttk.Combobox(filters, textvariable=self.filter, values=("Todos", "Pendentes", "Sugeridos", "Manter"), state="readonly", width=15).pack(side="left", padx=8)
        self.search.trace_add("write", lambda *_: self._refresh())
        self.filter.trace_add("write", lambda *_: self._refresh())
        columns = ("file", "kind", "current", "suggested", "alternative", "name", "action", "warning")
        self.table = ttk.Treeview(frame, columns=columns, show="headings", selectmode="browse")
        for key, title, width in [
            ("file", "PDF", 230), ("kind", "Tipo", 110), ("current", "Pasta atual", 125), ("suggested", "Sugestão", 180),
            ("alternative", "Alternativa", 140), ("name", "Novo nome", 200),
            ("action", "Decisão", 90), ("warning", "Aviso", 200),
        ]:
            self.table.heading(key, text=title)
            self.table.column(key, width=width, minwidth=75)
        self.table.grid(row=4, column=0, columnspan=3, sticky="nsew")
        self.table.bind("<Double-1>", lambda _: self._review())
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=self.table.yview)
        scrollbar.grid(row=4, column=3, sticky="ns")
        hscroll = ttk.Scrollbar(frame, orient="horizontal", command=self.table.xview)
        hscroll.grid(row=5, column=0, columnspan=3, sticky="ew")
        self.table.configure(yscrollcommand=scrollbar.set, xscrollcommand=hscroll.set)
        ttk.Label(frame, text="Revise os itens marcados como PENDENTE. Nenhum arquivo será movido sem a confirmação final.").grid(row=6, column=0, columnspan=3, sticky="w", pady=(8, 0))
        self.progress = ttk.Progressbar(frame, mode="determinate")
        self.progress.grid(row=7, column=0, columnspan=3, sticky="ew", pady=8)
        ttk.Label(frame, textvariable=self.status).grid(row=8, column=0, columnspan=3, sticky="w")

    def _preview_book(self):
        path = filedialog.askopenfilename(filetypes=[("PDF", "*.pdf")])
        if path:
            command = [sys.executable]
            if not getattr(sys, "frozen", False):
                command.append(str(Path(__file__).resolve()))
            subprocess.Popen([*command, "--book-preview", path])

    def _change_scope(self):
        self.proposals.clear()
        self._refresh()
        self.status.set("Modo alterado. Clique em Analisar para gerar um novo plano.")

    def _open_selected(self):
        selected = self.table.selection()
        if not selected:
            messagebox.showinfo("Seleção", "Selecione um PDF na lista.")
            return
        source = self.proposals[int(selected[0])].source
        try:
            os.startfile(source)
        except OSError as error:
            messagebox.showerror("Não foi possível abrir o PDF", str(error))

    def _root_path(self) -> Path | None:
        path = Path(self.folder.get().strip())
        if not path.is_dir():
            messagebox.showerror("Pasta inválida", "Selecione uma pasta existente.")
            return None
        return path.resolve()

    def _choose(self):
        chosen = filedialog.askdirectory(title="Escolha a pasta de PDFs")
        if chosen:
            self.folder.set(chosen)
            self.proposals.clear()
            self._refresh()

    def _busy(self, value: bool):
        self.running = value
        for button in (self.analyze_button, self.review_button, self.open_button, self.new_folder_button, self.execute_button, self.undo_button):
            button.config(state="disabled" if value else "normal")
        for widget in (self.folder_entry, self.choose_button, self.inbox_radio, self.audit_radio):
            widget.config(state="disabled" if value else "normal")
        self.cancel_button.config(state="normal" if value else "disabled")

    def _cancel(self):
        self.cancelled = True
        self.status.set("Cancelando após o arquivo atual...")

    def _worker(self, task, *args):
        try:
            self.events.put(("result", task(*args)))
        except Exception as error:
            self.events.put(("error", str(error)))

    def _poll(self):
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "progress":
                    done, total = value
                    self.progress.config(maximum=max(total, 1), value=done)
                    self.status.set(f"Processados {done} de {total} PDFs...")
                elif kind == "result":
                    self._busy(False)
                    if isinstance(value, list):
                        self.proposals = value
                        self._refresh()
                        pending = sum(p.needs_review for p in value)
                        self.status.set(f"Análise concluída: {len(value)} PDFs; {pending} pedem revisão. Revise o plano antes de organizar.")
                    elif isinstance(value, dict) and "restored" in value:
                        self.status.set(f"Desfazer: {value['restored']} restaurados; {value['blocked']} bloqueados.")
                        self.proposals.clear()
                        self._refresh()
                        detail = "\n".join(value.get("errors", [])[:8])
                        (messagebox.showwarning if detail else messagebox.showinfo)("Desfazer concluído", self.status.get() + ("\n\n" + detail if detail else ""))
                    else:
                        self.status.set(f"Sessão {value['status']}: {value['moved']} movidos, {value['skipped']} ignorados, {value['failed']} erros.")
                        self.proposals.clear()
                        self._refresh()
                        detail = "\n".join(value.get("errors", [])[:8])
                        (messagebox.showwarning if detail else messagebox.showinfo)("Organização concluída", self.status.get() + ("\n\n" + detail if detail else ""))
                elif kind == "error":
                    self._busy(False)
                    self.status.set("Operação interrompida por erro.")
                    messagebox.showerror("Erro", value)
        except queue.Empty:
            pass
        self.root.after(100, self._poll)

    def _analyze(self):
        path = self._root_path()
        if not path:
            return
        self.cancelled = False
        self.proposals.clear()
        self._refresh()
        self._busy(True)
        self.status.set("Lendo PDFs...")
        scope = self.scope.get()
        use_ocr = self.ocr.get()
        def work():
            return restore_titles(analyze(path, use_ocr, lambda i, n: self.events.put(("progress", (i, n))), lambda: self.cancelled, scope))
        threading.Thread(target=self._worker, args=(work,), daemon=True).start()

    def _refresh(self):
        self.table.delete(*self.table.get_children())
        query = self.search.get().strip().casefold()
        selected_filter = self.filter.get()
        for index, proposal in enumerate(self.proposals):
            decision = "PENDENTE" if proposal.needs_review and proposal.action == "KEEP" else "MOVER" if proposal.action == "MOVE" else "MANTER"
            if query and query not in " ".join((proposal.source.name, proposal.current_folder, proposal.subject, proposal.alternative, proposal.proposed_name, proposal.warning)).casefold():
                continue
            if proposal.folder_pending:
                decision = "PASTA PENDENTE"
            if selected_filter == "Pendentes" and decision not in {"PENDENTE", "PASTA PENDENTE"}:
                continue
            if selected_filter == "Sugeridos" and decision != "MOVER":
                continue
            if selected_filter == "Manter" and decision != "MANTER":
                continue
            self.table.insert("", "end", iid=str(index), values=(proposal.source.name, proposal.kind, proposal.current_folder or "PDF", (proposal.subject + (" (nova pasta)" if proposal.new_folder else "")) if proposal.subject else "Sem sugestão",
                                                                  proposal.alternative, proposal.proposed_name, decision, proposal.warning))

    def _new_folder(self):
        root = self._root_path()
        if not root:
            return
        name = simpledialog.askstring("Nova pasta", "Nome da matéria ou categoria:", parent=self.root)
        if not name:
            return
        if name in {".", ".."} or Path(name).name != name or any(c in name for c in '<>:"/\\|?*'):
            messagebox.showerror("Nome inválido", "Use apenas um nome de pasta, sem barras ou caracteres especiais.")
            return
        (root / name).mkdir(exist_ok=True)
        self.status.set(f"Pasta {name} criada. Analise novamente para incluir a nova matéria nas sugestões.")

    def _review(self):
        selected = self.table.selection()
        if not selected:
            messagebox.showinfo("Seleção", "Selecione um PDF na lista.")
            return
        proposal = self.proposals[int(selected[0])]
        root = self._root_path()
        if not root:
            return
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Revisar {proposal.source.name}")
        dialog.geometry("850x720")
        dialog.transient(self.root)
        dialog.grab_set()
        body = ttk.Frame(dialog, padding=14)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text=proposal.source.name, wraplength=750, font=("Segoe UI", 11, "bold")).pack(anchor="w")
        ttk.Label(body, text=f"Pasta atual: {proposal.current_folder or 'PDF'}").pack(anchor="w", pady=5)
        ttk.Label(body, text=f"Tipo identificado: {proposal.kind}").pack(anchor="w")
        ttk.Label(body, text=f"Sugestão: {proposal.subject or 'nenhuma'}; alternativa: {proposal.alternative or 'nenhuma'}").pack(anchor="w")
        if proposal.new_folder:
            ttk.Label(body, text="Nova pasta proposta. Ela só será criada após confirmar a organização.").pack(anchor="w", pady=3)
        ttk.Label(body, text=f"Motivos: {proposal.evidence or 'nenhuma pista suficiente'}", wraplength=750).pack(anchor="w", pady=6)
        if proposal.warning:
            ttk.Label(body, text=f"Aviso: {proposal.warning}", wraplength=750).pack(anchor="w")
        ttk.Button(body, text="Abrir PDF para conferir", command=self._open_selected).pack(anchor="w", pady=8)
        ttk.Label(body, text="Trecho do conteúdo extraído:").pack(anchor="w")
        excerpt = tk.Text(body, height=8, wrap="word")
        excerpt.insert("1.0", proposal.excerpt or "Nenhum texto extraído. Abra o PDF para conferir.")
        excerpt.config(state="disabled")
        excerpt.pack(fill="both", expand=True, pady=(3, 8))
        ttk.Label(body, text="Pasta de destino (você pode digitar uma nova):").pack(anchor="w")
        subject = tk.StringVar(value=proposal.subject or proposal.current_folder)
        folders = [str(path.relative_to(root)).replace("\\", "/") for path in root.rglob("*") if path.is_dir() and not path.is_symlink()]
        selector = ttk.Combobox(body, textvariable=subject, values=sorted(set(subject_names(root) + folders)))
        selector.pack(fill="x")
        ttk.Label(body, text="Nome do arquivo:").pack(anchor="w", pady=(8, 0))
        filename = tk.StringVar(value=proposal.proposed_name)
        ttk.Entry(body, textvariable=filename).pack(fill="x")
        evidence = tk.StringVar(value=proposal.title_evidence)
        candidate = proposal.proposed_name
        evidence_hash = proposal.draft_hash
        ttk.Label(body, textvariable=evidence, wraplength=740).pack(anchor="w")
        def inspect_title():
            from book_preview import inspect_book
            from PIL import ImageTk
            view = tk.Toplevel(dialog)
            view.title("Conferir título e página")
            view.transient(dialog)
            view.grab_set()
            view.protocol("WM_DELETE_WINDOW", lambda: None)
            info = ttk.Label(view, text="Buscando título nas páginas do PDF…")
            info.pack(padx=10, pady=8)
            result = queue.Queue()
            use_ocr = self.ocr.get()
            def read():
                try:
                    before = sha256(proposal.source)
                    data = inspect_book(proposal.source, use_ocr)
                    if before != sha256(proposal.source):
                        raise ValueError("Arquivo alterado durante a leitura.")
                    result.put((data, before))
                except Exception as exc:
                    result.put(exc)
            def display():
                nonlocal candidate
                try:
                    data = result.get_nowait()
                except queue.Empty:
                    view.after(100, display)
                    return
                view.protocol("WM_DELETE_WINDOW", view.destroy)
                if isinstance(data, Exception):
                    info.config(text=str(data))
                    return
                findings, inspected_hash = data
                title, _, page, frame, note = findings
                photo = ImageTk.PhotoImage(frame)
                label = ttk.Label(view, image=photo)
                label.image = photo
                label.pack()
                if title:
                    reason = title.source + (f" · página {title.page}" if title.page else "")
                    info.config(text=f"{title.text} — {reason}")
                    def use():
                        nonlocal candidate, evidence_hash
                        try:
                            candidate = safe_name(title.text)
                        except ValueError as error:
                            messagebox.showerror("Título inválido", str(error), parent=view)
                            return
                        filename.set(candidate)
                        evidence_hash = inspected_hash
                        evidence.set(reason)
                        view.destroy()
                    ttk.Button(view, text="Usar este título", command=use).pack()
                else:
                    info.config(text=f"Título pendente. Prévia da página {page}. {note}")
                ttk.Button(view, text="Voltar", command=view.destroy).pack()
            threading.Thread(target=read, daemon=True).start()
            display()
        def save_name():
            try:
                value = filename.get().strip()
                reason = evidence.get() if value == candidate and evidence.get() else "Conferido na revisão"
                defer_folder(proposal, value, reason, evidence_hash=evidence_hash)
            except (ValueError, RuntimeError, OSError, sqlite3.Error) as error:
                messagebox.showerror("Nome pendente", str(error), parent=dialog)
                return
            self._refresh()
            dialog.destroy()
        title_buttons = ttk.Frame(body)
        title_buttons.pack(anchor="w")
        ttk.Button(title_buttons, text="Conferir título e página", command=inspect_title).pack(side="left")
        ttk.Button(title_buttons, text="Aprovar nome e decidir pasta depois", command=save_name).pack(side="left")
        def approve(keep_name=False):
            name = subject.get().strip()
            if not name:
                messagebox.showerror("Pasta necessária", "Escolha ou digite uma pasta.", parent=dialog)
                return
            try:
                clean = proposal.source.name if keep_name else safe_name(Path(filename.get().strip()).stem)
                if not keep_name and clean != filename.get().strip():
                    raise ValueError("Nome de PDF inválido")
                _destination(root, name, clean)
            except ValueError as error:
                messagebox.showerror("Destino inválido", str(error), parent=dialog)
                return
            if proposal.folder_pending and (keep_name or proposal.source == root / name / clean):
                discard_title(proposal)
            proposal.folder_pending = False
            proposal.subject = name
            proposal.keep_original_name = keep_name
            proposal.proposed_name = clean
            proposal.needs_review = False
            proposal.new_folder = not (root / name).is_dir()
            proposal.action = "MOVE" if proposal.source != root / name / clean else "KEEP"
            self._refresh()
            dialog.destroy()
        buttons = ttk.Frame(body)
        buttons.pack(anchor="w", pady=15)
        ttk.Button(buttons, text="Aprovar pasta e manter nome original", command=lambda: approve(True)).pack(side="left", padx=3)
        ttk.Button(buttons, text="Aprovar pasta e nome exibido", command=approve).pack(side="left", padx=3)
        ttk.Button(buttons, text="Manter onde está", command=lambda: self._keep(proposal, dialog)).pack(side="left", padx=3)

    def _keep(self, proposal: Proposal, dialog: tk.Toplevel):
        discard_title(proposal)
        proposal.action = "KEEP"
        proposal.needs_review = False
        self._refresh()
        dialog.destroy()

    def _execute(self):
        root = self._root_path()
        if not root:
            return
        approved = [p for p in self.proposals if p.action == "MOVE" and not p.needs_review]
        if not approved:
            messagebox.showinfo("Nada a organizar", "Analise os PDFs e aprove ao menos uma movimentação.")
            return
        pending = sum(p.needs_review for p in self.proposals)
        message = f"Mover {len(approved)} PDFs?\n\n{pending} itens pendentes permanecerão onde estão. Você poderá desfazer esta sessão."
        if not messagebox.askyesno("Confirmar organização", message):
            return
        self.cancelled = False
        self._busy(True)
        def work():
            return execute(root, approved, progress=lambda i, n: self.events.put(("progress", (i, n))), cancel=lambda: self.cancelled)
        threading.Thread(target=self._worker, args=(work,), daemon=True).start()

    def _undo(self):
        root = self._root_path()
        if not root:
            return
        try:
            plan = preview_undo(root)
        except (OSError, RuntimeError, sqlite3.Error) as error:
            messagebox.showerror("Não foi possível conferir a sessão", str(error))
            return
        if not plan:
            messagebox.showinfo("Nada para desfazer", "Não há sessão que possa ser restaurada inteiramente dentro da pasta selecionada.")
            return
        if not UndoPreviewDialog(self.root, plan).result:
            return
        self._busy(True)
        threading.Thread(target=self._worker, args=(lambda: undo_last(plan=plan),), daemon=True).start()


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    if sys.argv[1:2] == ["--book-preview"]:
        from book_preview import main as preview_main
        del sys.argv[1]
        preview_main()
    else:
        main()
