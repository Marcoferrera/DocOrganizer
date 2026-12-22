"""Revisão local de PDFs com exportação e movimentação opcional de lotes confirmados."""
from __future__ import annotations

import os
import sqlite3
from dataclasses import replace
import re
import sys
import queue
import subprocess
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path

from PIL import Image, ImageTk

from engine_v2 import available_ocr, execute, preview_undo, undo_last
from desktop_actions import ConfirmPaths, installed_uninstaller, movement_plan, show_info
from review_plan import save_plan, scan


class App:
    """Coordena os controles da janela, as escolhas em memória e a comunicação com as tarefas em
    segundo plano.
    """
    def __init__(self, root: tk.Tk):
        """Prepara a pasta inicial, o modo de leitura e os rascunhos. Agenda a consulta à fila de
        eventos do Tk.
        """
        self.root = root
        root.title("Docorganizer 3.0.2 RC2 — Organização de PDFs")
        root.geometry(f"{min(1280, root.winfo_screenwidth()-30)}x{min(780, root.winfo_screenheight()-85)}")
        icon = (Path(getattr(sys, "_MEIPASS", Path(__file__).parent)) / "assets" / "docorganizer.ico")
        self.icon_path = icon
        if os.name == "nt" and icon.exists():
            root.iconbitmap(str(icon))
        self.folder = tk.StringVar(value=str(Path.home() / "Desktop" / "PDF") if (Path.home() / "Desktop" / "PDF").is_dir() else "")
        self.ocr = tk.BooleanVar(value=True)
        self.scope = tk.StringVar(value="all")
        self.search = tk.StringVar()
        self.filter = tk.StringVar(value="Todos")
        self.status = tk.StringVar(value="Selecione a pasta e clique em Analisar.")
        self.events = queue.Queue()
        self.items = []
        self.history = []
        self.folders = []
        self.current = None
        self.drafts = {}
        self.destination = tk.StringVar()
        self.filename = tk.StringVar()
        self.dirty = False
        self.cancelled = False
        self.saving = False
        self.running = False
        self.complete = False
        self.scan_lock = threading.Lock()
        self.scan_accepting = False
        self.scan_moves = queue.Queue()
        self.deferred_move = None
        self.scan_origins = {}
        self.scan_folders = set()
        self._build()
        self.poll_id = self.root.after(100, self._poll)

    def _build(self):
        """Monta origem, filtros, lista e painel de revisão. Os comandos ficam disponíveis
        conforme a seleção e o estado da tarefa.
        """
        root = self.root
        root.minsize(1000, 650)
        root.configure(bg="#eef2f6")
        self.menu = tk.Menu(root, tearoff=False)
        self.menu.add_command(label="Sobre", command=lambda: show_info(root))
        self.menu.add_command(label="Licenças", command=lambda: show_info(root, True))
        self.menu.add_command(label="Desinstalar programa", command=self._uninstall)
        root.configure(menu=self.menu)
        root.bind("<Control-z>", self._undo_review)
        root.protocol("WM_DELETE_WINDOW", self._close)
        self.complete = False
        self.font = "Segoe UI" if os.name == "nt" else "DejaVu Sans"
        # A paleta distingue a ação principal, o foco e as linhas já revisadas.
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", font=(self.font, 10), foreground="#17314a", background="white")
        style.configure("TButton", padding=(10, 7), background="#edf2f7", borderwidth=0)
        style.map("TButton", background=[("active", "#dae7f2")])
        style.configure("Primary.TButton", background="#096b62", foreground="white",
                        font=(self.font, 10, "bold"))
        style.map("Primary.TButton", background=[("disabled", "#dce4ec"), ("active", "#075149")],
                  foreground=[("disabled", "#54697c")])
        style.configure("Treeview", rowheight=44, borderwidth=0, background="white",
                        fieldbackground="white")
        style.map("Treeview", background=[("selected", "#234968")],
                  foreground=[("selected", "#ffffff")])
        style.configure("Treeview.Heading", font=(self.font, 9, "bold"), padding=(5, 9),
                        background="#edf2f7", foreground="#42566b", relief="flat")
        style.configure("TEntry", padding=7)
        style.configure("TCombobox", padding=6)
        style.configure("Horizontal.TProgressbar", background="#139985", troughcolor="#dce5ee",
                        borderwidth=0, thickness=4)
        header = tk.Frame(root, bg="#132c43", padx=22, pady=13)
        header.pack(fill="x")
        if self.icon_path.is_file():
            with Image.open(self.icon_path) as icon_file:
                self.header_icon = ImageTk.PhotoImage(icon_file.ico.getimage((32, 32)), master=root)
            tk.Label(header, image=self.header_icon, bg="#132c43").pack(side="left")
        tk.Label(header, text="Docorganizer", font=(self.font, 16, "bold"),
                 bg="#132c43", fg="white").pack(side="left", padx=10)
        tk.Label(header, text="Revisão de PDFs", bg="#132c43",
                 fg="#bdd1e2", font=(self.font, 10)).pack(side="left", padx=10)
        tk.Label(header, text="Revise e confirme antes de mover", bg="#132c43",
                 fg="#82e5d0", font=(self.font, 10)).pack(side="right")

        # A pasta é somente leitura na tela para evitar trocar a origem sem confirmar.
        source = ttk.Frame(root, padding=(18, 12))
        source.pack(fill="x")
        source.columnconfigure(1, weight=1)
        ttk.Label(source, text="Pasta", font=(self.font, 10, "bold")).grid(row=0, column=0)
        self.folder_entry = ttk.Entry(source, textvariable=self.folder)
        self.folder_entry.grid(row=0, column=1, sticky="ew", padx=10)
        self.choose_button = ttk.Button(source, text="Escolher pasta", command=self._choose)
        self.choose_button.grid(row=0, column=2)
        self.analyze_button = ttk.Button(source, text="Analisar PDFs", style="Primary.TButton", command=self._analyze)
        self.analyze_button.grid(row=0, column=3, padx=(10, 0))
        options = ttk.Frame(source)
        options.grid(row=1, column=0, columnspan=4, sticky="ew", pady=(9, 0))
        self.modes = []
        for mode, caption in (("inbox", "PDFs soltos"), ("audit", "Só subpastas"), ("all", "Pasta inteira")):
            button = ttk.Radiobutton(options, text=caption, variable=self.scope, value=mode, command=self._change_scope)
            button.pack(side="left", padx=(0, 14))
            self.modes.append(button)
        ok, _ = available_ocr()
        self.ocr.set(ok)
        self.ocr_button = ttk.Checkbutton(options, text="Ler digitalizações (OCR)" if ok else "OCR indisponível · instale Tesseract em português", variable=self.ocr)
        self.ocr_button.pack(side="right")
        self.has_ocr = ok

        # O rodapé mostra o estado do lote inteiro, mesmo durante uma busca.
        footer = ttk.Frame(root, padding=(18, 10))
        footer.pack(side="bottom", fill="x")
        self.undo_button = ttk.Button(footer, text="Desfazer revisão", command=self._undo_review)
        self.undo_button.pack(side="left")
        self.restore_button = ttk.Button(footer, text="Desfazer movimento", command=self._undo_move)
        self.restore_button.pack(side="left", padx=6)
        self.move_button = ttk.Button(footer, style="Primary.TButton", command=self._move)
        self.move_button.pack(side="right")
        self.save_button = ttk.Button(footer, command=self._save)
        self.save_button.pack(side="right", padx=6)
        self.cancel_button = ttk.Button(footer, text="Cancelar", command=self._cancel)
        ttk.Label(footer, textvariable=self.status, wraplength=275).pack(side="left", padx=5)
        self.progress = ttk.Progressbar(footer, length=115, mode="determinate")

        area = tk.Frame(root, bg="#eef2f6")
        area.pack(fill="both", expand=True, padx=16, pady=14)
        area.columnconfigure(0, weight=1)
        area.rowconfigure(0, weight=1)
        left = ttk.Frame(area, padding=12)
        left.grid(row=0, column=0, sticky="nsew")
        left.rowconfigure(2, weight=1)
        left.columnconfigure(0, weight=1)
        tools = ttk.Frame(left)
        tools.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        ttk.Label(tools, text="Documentos", font=(self.font, 14, "bold")).pack(side="left")
        ttk.Button(tools, text="Limpar", command=lambda: self.search.set("")).pack(side="right")
        self.search_entry = ttk.Entry(tools, textvariable=self.search, width=18)
        self.search_entry.pack(side="right", padx=6)
        ttk.Label(tools, text="Buscar").pack(side="right")
        root.bind("<Control-f>", lambda _: self.search_entry.focus_set())
        tabs = ttk.Frame(left)
        tabs.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        self.tabs = {}
        for key in ("Todos", "Revisar", "Aprovados", "Manter"):
            button = ttk.Button(tabs, width=12, command=lambda value=key: self.filter.set(value))
            button.pack(side="left", fill="x", expand=True, padx=(0, 3))
            self.tabs[key] = button
        # Cada linha usa o índice original como identificador, mesmo depois da filtragem.
        self.table = ttk.Treeview(left, columns=("file", "target", "state"), show="headings", selectmode="extended")
        for key, title, width in (("file", "Arquivo", 180), ("target", "Pasta sugerida", 140), ("state", "Decisão", 125)):
            self.table.heading(key, text=title, anchor="w")
            self.table.column(key, width=width, minwidth=95, stretch=key != "state")
        self.table.grid(row=2, column=0, sticky="nsew")
        bar = ttk.Scrollbar(left, orient="vertical", command=self.table.yview)
        bar.grid(row=2, column=1, sticky="ns")
        self.table.configure(yscrollcommand=bar.set)
        self.table.tag_configure("stripe", background="#f6f9fc")
        self.table.tag_configure("approved", foreground="#085639", background="#d4f5e1")
        self.table.tag_configure("kept", foreground="#204f82", background="#e0efff")
        self.table.tag_configure("moved", foreground="#593693", background="#eee5fc")
        self.table.tag_configure("draft", foreground="#784700", background="#fff0ca")
        self.table.tag_configure("matched", foreground="#176040", background="#eaf8ec")
        self.table.bind("<Control-a>", self._select_visible)
        ttk.Label(left, text="Em Aprovados, selecione com Ctrl ou Shift. Ctrl+A seleciona os visíveis.",
                  foreground="#42566b", wraplength=470).grid(row=3, column=0, sticky="w", pady=(6, 0))
        self.table.tag_configure("blocked", foreground="#a64224")
        self.table.bind("<<TreeviewSelect>>", self._details)
        self.table.bind("<Double-1>", lambda _: self.selector.focus_set())
        self.table.bind("<Return>", lambda _: self.selector.focus_set())
        self.empty = ttk.Label(left, justify="center", anchor="center", foreground="#51687c",
                               font=(self.font, 11), wraplength=365)
        # O painel direito reúne as evidências e a edição do item selecionado.
        side = ttk.Frame(area, padding=14, width=410)
        side.grid(row=0, column=1, sticky="nsew", padx=(14, 0))
        side.grid_propagate(False)
        side.columnconfigure(0, weight=1)
        side.rowconfigure(1, weight=1)
        ttk.Label(side, text="Revisar documento", font=(self.font, 14, "bold")).grid(row=0, column=0, sticky="w")
        self.detail = tk.Text(side, wrap="word", borderwidth=0, highlightthickness=0,
                              font=(self.font, 10), fg="#30495f", padx=0, spacing3=4, height=5, width=20)
        self.detail.grid(row=1, column=0, sticky="nsew", pady=10)
        detail_bar = ttk.Scrollbar(side, command=self.detail.yview)
        detail_bar.grid(row=1, column=1, sticky="ns", pady=10)
        self.detail.configure(yscrollcommand=detail_bar.set)
        self.detail.tag_configure("key", foreground="#096b62", font=(self.font, 9, "bold"), spacing1=8)
        self.open_button = ttk.Button(side, text="Abrir PDF", command=self._open_selected)
        self.open_button.grid(row=0, column=1, sticky="e")
        self.detail.grid_configure(columnspan=2)
        detail_bar.grid_configure(column=2)
        self.image = ttk.Label(side, anchor="center")
        form = ttk.Frame(side)
        form.grid(row=2, column=0, columnspan=3, sticky="ew")
        form.columnconfigure(0, weight=1)
        self.folder_label = ttk.Label(form, text="Pasta sugerida", foreground="#096b62")
        self.folder_label.grid(row=0, column=0, sticky="w")
        self.selector = ttk.Combobox(form, textvariable=self.destination)
        self.selector.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(3, 7))
        ttk.Label(form, text="Nome do PDF", foreground="#096b62").grid(row=2, column=0, sticky="w")
        self.name_entry = ttk.Entry(form, textvariable=self.filename)
        self.name_entry.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(3, 5))
        self.original = ttk.Button(form, text="Nome original", command=self._original)
        self.original.grid(row=4, column=0, sticky="ew", padx=(0, 4))
        self.inspect = ttk.Button(form, text="Conferir título e página", command=self._inspect)
        self.inspect.grid(row=4, column=1, sticky="ew")
        self.title_button = ttk.Button(form, text="Usar título encontrado", command=self._use_title)
        self.title_button.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(4, 8))
        self.keep = ttk.Button(form, text="Manter", command=lambda: self._decide(False))
        self.keep.grid(row=6, column=0, sticky="ew", padx=(0, 4))
        self.approve = ttk.Button(form, text="Aprovar e avançar", style="Primary.TButton",
                                  command=lambda: self._decide(True))
        self.approve.grid(row=6, column=1, sticky="ew")
        # Registrar os observadores por último evita gravar rascunhos durante a construção.
        self.destination.trace_add("write", self._edit)
        self.filename.trace_add("write", self._edit)
        self.folder_entry.configure(state="readonly")
        self.search.trace_add("write", lambda *_: self._refresh())
        self.filter.trace_add("write", lambda *_: self._refresh())
        self.previous_scope = self.scope.get()
        self._busy(False)

    def _can_reset(self):
        """Pede confirmação antes de perder decisões ou edições ainda sem exportação."""
        return not self.dirty or messagebox.askyesno("Descartar revisão?", "Há decisões ou edições sem salvar. Descartá-las?")

    def _close(self):
        """Durante a leitura, solicita cancelamento. Durante a gravação, aguarda. Ao sair, encerra
        a consulta periódica à fila.
        """
        if self.saving:
            self.status.set("Aguarde a conclusão da operação antes de fechar.")
        elif self.running:
            self._cancel()
        elif self._can_reset():
            self.root.after_cancel(self.poll_id)
            self.root.destroy()

    def _uninstall(self):
        """Abre somente o desinstalador registrado, sem remover documentos nem interromper trabalho."""
        if self.running or self.saving:
            messagebox.showinfo("Desinstalar programa",
                                "Aguarde a conclusão da operação antes de desinstalar.", parent=self.root)
            return
        target = installed_uninstaller()
        if target is None:
            messagebox.showinfo("Desinstalar programa",
                                "Desinstalador não encontrado nesta instalação. Se instalou o programa, "
                                "use Configurações do Windows > Aplicativos instalados. "
                                "A execução pelo código não precisa de desinstalação.", parent=self.root)
            return
        if not messagebox.askyesno("Desinstalar programa?",
                                   "O Docorganizer será fechado e o desinstalador do Windows será aberto. "
                                   "Isso não desfaz movimentações de PDFs. Deseja continuar?",
                                   default=messagebox.NO, parent=self.root):
            return
        if not self._can_reset():
            return
        try:
            subprocess.Popen([str(target)], cwd=str(target.parent))
        except OSError:
            messagebox.showerror("Desinstalar programa",
                                 "Não foi possível abrir o desinstalador. Use Configurações do Windows "
                                 "> Aplicativos instalados.", parent=self.root)
            return
        self.root.after_cancel(self.poll_id)
        self.root.destroy()

    def _choose(self):
        """Abre o seletor de diretórios e inicia outra revisão se o usuário aceitar descartar a
        anterior.
        """
        if self.running:
            return
        chosen = filedialog.askdirectory(title="Escolha a pasta dos PDFs")
        if chosen and self._can_reset():
            self.folder.set(str(Path(chosen).resolve()))
            self._reset()

    def _change_scope(self):
        """Troca entre raiz, subpastas e pasta inteira. Restaura o modo anterior se a troca for
        cancelada.
        """
        if self.running:
            self.scope.set(self.previous_scope)
            return
        if self.scope.get() == self.previous_scope:
            return
        if self._can_reset():
            self.previous_scope = self.scope.get()
            self._reset()
        else:
            self.scope.set(self.previous_scope)

    def _reset(self):
        """Limpa itens, filtros e rascunhos da janela, preservando a pasta escolhida e os
        documentos no disco.
        """
        self.items.clear()
        self.history.clear()
        self.drafts.clear()
        self.scan_origins.clear()
        self.scan_folders.clear()
        self.current = None
        self.dirty = self.complete = False
        self.progress.configure(value=0)
        self.search.set("")
        self.filter.set("Todos")
        self.status.set("Clique em Analisar PDFs para começar.")

    def _busy(self, value):
        """Bloqueia mudanças de origem durante o trabalho e habilita o OCR somente se o idioma
        português estiver disponível.
        """
        self.running = value
        for control in (self.choose_button, self.analyze_button, *self.modes):
            control.configure(state="disabled" if value else "normal")
        self.ocr_button.configure(state="disabled" if value or not self.has_ocr else "normal")
        self.cancel_button.configure(state="disabled" if self.saving else "normal")
        if value:
            self.cancel_button.pack(side="right", padx=10)
            self.progress.pack(side="right")
        else:
            self.cancel_button.pack_forget()
            self.progress.pack_forget()
        self._refresh()

    def _cancel(self):
        """Sinaliza ao leitor que interrompa a análise no próximo ponto de verificação."""
        if self.saving:
            return
        self.cancelled = True
        self.status.set("Cancelando ao concluir a página atual…")

    def _analyze(self):
        """Captura as opções antes de iniciar a tarefa. A leitura ocorre fora da janela para
        manter os controles responsivos.
        """
        if self.running:
            return
        if not self.folder.get() or not Path(self.folder.get()).is_dir():
            self._choose()
            if not self.folder.get() or not Path(self.folder.get()).is_dir():
                return
        if not self._can_reset():
            return
        self._reset()
        self.cancelled = False
        with self.scan_lock:
            self.scan_accepting = True
        self._busy(True)
        self.status.set("Localizando PDFs…")
        root = Path(self.folder.get()).resolve()
        scope, ocr = self.scope.get(), self.ocr.get()

        def report(name, page, total):
            """Envia o início, o fim e cada quinta página para reduzir o volume de eventos em
            livros extensos.
            """
            if page == 1 or page == total or page % 5 == 0:
                self.events.put(("page", (name, page, total)))

        def ready(item, folders):
            self.events.put(("scan_item", (item, folders)))
            # O leitor fechou o PDF e verificou sua identidade. Só aqui há movimento.
            self._drain_scan_moves()

        def worker():
            """Mantém leitura e movimentação na mesma thread, alternando em limites de PDFs."""
            try:
                result = ("result", scan(root, scope, ocr, lambda: self.cancelled, report,
                                         on_item=ready, on_boundary=self._drain_scan_moves))
            except InterruptedError:
                result = ("cancel", None)
            except Exception as error:
                result = ("error", str(error))
            # Não deixa uma confirmação aceita escapar se o último PDF acabou.
            with self.scan_lock:
                self.scan_accepting = False
            self._drain_scan_moves()
            self.events.put(result)

        threading.Thread(target=worker, daemon=True).start()

    def _drain_scan_moves(self):
        """Executa lotes confirmados em série no próprio trabalhador da análise."""
        while True:
            try:
                operation = self.scan_moves.get_nowait()
            except queue.Empty:
                return
            try:
                self.events.put(("scan_files", operation()))
            except Exception as exc:
                self.cancelled = True
                self.events.put(("scan_file_error", str(exc)))

    def _poll(self):
        """Entrega prévias pelo Tk e agrupa atualizações da tabela para manter a edição fluida."""
        refresh = False
        try:
            # Limita o trabalho por tick mesmo quando muitos PDFs terminam em sequência.
            for _ in range(64):
                event, value = self.events.get_nowait()
                # O estado deixa de ser pendente somente após o retorno bem-sucedido da gravação.
                if event in ("files", "scan_files"):
                    self._file_result(value, during_scan=event == "scan_files")
                    continue
                if event == "scan_file_error":
                    self.saving = False
                    self.cancel_button.configure(state="normal")
                    self._refresh()
                    self.status.set("Movimentação interrompida. Confira a pasta e o histórico antes de reanalisar.")
                    messagebox.showerror("Operação interrompida", value)
                    continue
                if event == "file_error":
                    self.saving = False
                    self._busy(False)
                    self.status.set("Operação interrompida. Confira a pasta e o histórico.")
                    messagebox.showerror("Operação interrompida", value)
                    continue
                if event == "saved":
                    self.saving = False
                    self._busy(False)
                    self.dirty = bool(self.drafts)
                    self.status.set(f"Plano salvo em {value}. PDFs preservados.")
                    continue
                if event == "save_error":
                    self.saving = False
                    self._busy(False)
                    self.status.set("Não foi possível salvar o plano.")
                    messagebox.showerror("Plano não salvo", value)
                    continue
                if event == "page":
                    name, page, total = value
                    self.progress.configure(maximum=total, value=page)
                    if not self.cancelled and not self.saving:
                        self.status.set(f"{name[:38]} · página {page} de {total} · "
                                        f"{len(self.items)} pronto(s) para revisar")
                    continue
                if event == "scan_item":
                    if not self.cancelled:
                        item, folders = value
                        self.folders = sorted(set(folders) | self.scan_folders, key=str.casefold)
                        self.scan_origins[len(self.items)] = item.pdf.source
                        self.items.append(item)
                        if not self.saving:
                            self.status.set(f"Analisando · {len(self.items)} pronto(s) para revisar")
                        refresh = True
                    continue
                if event == "result" and not self.cancelled:
                    self._finish_scan(*value)
                    self.status.set(f"Análise concluída · {len(self.items)} PDF(s) encontrados")
                    self.progress.configure(value=1, maximum=1)
                elif event == "error":
                    self.status.set("Análise interrompida. Revisões feitas foram mantidas em memória.")
                    messagebox.showerror("Falha na análise", value)
                else:
                    self.status.set("Análise cancelada. Revisões feitas foram mantidas em memória.")
                    self.progress.configure(value=0)
                self.selector.configure(values=self.folders)
                self._busy(False)
                refresh = False
                if self.deferred_move is not None:
                    operation, self.deferred_move = self.deferred_move, None
                    self._file_task(operation, "Movendo PDFs…")
        except queue.Empty:
            pass
        if refresh:
            self.selector.configure(values=self.folders)
            self._refresh(stream=True)
        self.poll_id = self.root.after(100, self._poll)

    def _finish_scan(self, parsed, folders):
        """Só substitui sugestões não editadas. IDs e decisões já feitas não são reordenados."""
        remaining = {item.pdf.source: item for item in parsed}
        touched = set(self.drafts) | {entry[0] for entry in self.history}
        for index, item in enumerate(self.items):
            final = remaining.pop(self.scan_origins.get(index, item.pdf.source))
            if index in touched or item.state != "Revisar":
                # O usuário viu e escolheu esta proposta. Não altere o conteúdo da decisão.
                item.provisional = False
            else:
                self.items[index] = final
        self.items.extend(remaining.values())
        self.folders = sorted(set(folders) | self.scan_folders, key=str.casefold)
        self.complete = True

    def _summary(self):
        """Habilita ações independentes para a seleção, o histórico e o conjunto revisado."""
        count = len(self._selected_batch())
        ready = sum(item.state in ("Aprovados", "Manter") for item in self.items)
        self.save_button.configure(text=f"Salvar plano ({ready})",
                                   state="normal" if ready and self.complete and not self.running else "disabled")
        self.move_button.configure(text=f"Mover seleção ({count})",
                                   state="normal" if count and not self.saving and not (self.running and self.cancelled) else "disabled")
        self.undo_button.configure(state="normal" if self.history and not self.saving else "disabled")
        restore = self.folder.get() and not self.running and not self.saving
        self.restore_button.configure(state="normal" if restore else "disabled")

    def _refresh(self, preferred=None, *, stream=False):
        """Reconstrói a tabela sem renumerar os documentos. Mantém a seleção visível ou escolhe o
        primeiro resultado.
        """
        previous = self.table.selection()
        self.table.delete(*self.table.get_children())
        query = self.search.get().strip().casefold()
        tab = self.filter.get()
        counts = dict.fromkeys(self.tabs, 0)
        counts["Todos"] = len(self.items)
        visible = []
        for index, item in enumerate(self.items):
            p = item.pdf
            if item.state in counts:
                counts[item.state] += 1
            if tab not in ("Todos", item.state):
                continue
            if query and query not in " ".join((p.source.name, p.current_folder, p.kind, item.folder,
                                                item.title, item.filename, p.excerpt)).casefold():
                continue
            tags = ["stripe"] if len(visible) % 2 else []
            label = "Aprovado" if item.state == "Aprovados" else item.state
            if item.state == "Aprovados":
                tags = ["approved"]
            elif item.state == "Manter":
                tags = ["kept"]
            elif item.state == "Movidos":
                tags, label = ["moved"], "Movido"
            elif index in self.drafts and p.identity:
                tags, label = ["draft"], "Editado"
            elif p.identity and item.folder and p.source == Path(self.folder.get()) / item.folder / item.filename:
                tags, label = ["matched"], "Já na pasta"
            if not p.identity and item.state == "Revisar":
                label = "Sem leitura"
                tags.append("blocked")
            visible.append(str(index))
            target = item.folder or "A definir"
            if item.state == "Manter":
                target = "Pasta atual"
            self.table.insert("", "end", iid=str(index), values=(p.source.name, target, label), tags=tags)
        for key, button in self.tabs.items():
            button.configure(text=f"{key}  {counts[key]}", style="Primary.TButton" if key == tab else "TButton")
        self._summary()
        if visible:
            self.empty.place_forget()
            choices = [str(preferred), *previous, visible[0]]
            key = next(choice for choice in choices if choice in visible)
            keep = tuple(p for p in previous if p in visible) if preferred is None else ()
            self.table.selection_set(*(keep if len(keep) > 1 else (key,)))
            self.table.focus(key)
            if not stream or not keep:
                self.table.see(key)
            if stream and self.current is not None and self.table.selection() == (str(self.current),):
                return
        else:
            message = "Escolha a pasta e clique em Analisar PDFs.\n\nConfira cada sugestão e salve o plano ao terminar."
            if self.running:
                message = "Lendo os documentos…"
            elif self.items:
                message = "Nenhum resultado neste filtro."
            elif self.complete:
                message = "Nenhum PDF encontrado. Confira a pasta e o modo escolhido."
            self.empty.configure(text=message)
            self.empty.place(in_=self.table, relx=.5, rely=.55, anchor="center")
        self._details()

    def _details(self, event=None):
        """Preenche a conferência com as evidências e o rascunho do item. Suspende o registro de
        edições durante essa troca.
        """
        selected = self.table.selection()
        self._summary()
        key = int(selected[0]) if len(selected) == 1 else None
        if event and key is not None and key == self.current:
            return
        self.current = None
        item = self.items[key] if key is not None else None
        self.image.grid_remove()
        self.image.image = None
        self.inspect.configure(text="Ver página")
        self.detail.configure(state="normal")
        self.detail.delete("1.0", "end")
        self.destination.set("")
        self.filename.set("")
        if item:
            p = item.pdf
            folder, filename = self.drafts.get(key, (item.folder, item.filename))
            self.destination.set(folder)
            self.filename.set(filename)
            if item.provisional:
                self.detail.insert("end", "Prévia de análise. Sugestões podem mudar até a conclusão.\n", "key")
            fields = [("Título encontrado" + ("  ·  " + p.title_evidence if p.title_evidence else ""),
                       item.title or "Não identificado"), ("Tipo", p.kind),
                      ("Original", str(p.source.relative_to(Path(self.folder.get())))),
                      ("Motivos", p.evidence), ("Alternativa", p.alternative),
                      ("Leitura", p.warning), ("Trecho", p.excerpt)]
            for label, value in fields:
                if value:
                    self.detail.insert("end", label + "\n", "key")
                    self.detail.insert("end", value + "\n")
        else:
            if len(selected) > 1:
                self.detail.insert("end", f"{len(selected)} PDFs selecionados.\n\nSomente uma seleção de aprovados pode ser movida. Confira a lista antes de confirmar.")
            else:
                self.detail.insert("end", "Selecione um PDF para conferir as evidências.")
        self.detail.yview_moveto(0)
        self.detail.configure(state="disabled")
        self.current = key
        for widget in (self.keep, self.open_button, self.original, self.name_entry, self.selector):
            widget.configure(state="normal" if item and not self.saving else "disabled")
        # PDFium não deve renderizar prévias no Tk ao mesmo tempo que o leitor em segundo plano.
        self.inspect.configure(state="normal" if item and not self.running else "disabled")
        self.approve.configure(state="normal" if item and item.pdf.identity and not self.saving else "disabled")
        self.title_button.configure(state="normal" if item and item.title and not self.saving else "disabled")
        if item and item.state == "Movidos":
            for widget in (self.keep, self.original, self.name_entry, self.selector, self.approve, self.title_button):
                widget.configure(state="disabled")
        self.title_button.configure(text="Usar título encontrado" if item and item.title else "Sem título sugerido")
        self._folder_hint()

    def _folder_hint(self):
        """Compara o caminho digitado com o índice da análise e indica se a pasta já existe ou é
        uma proposta.
        """
        folder = self.destination.get().strip().replace("\\", "/")
        hint = "existente" if folder in self.folders else "nova sugestão" if folder else "escolha ou digite"
        self.folder_label.configure(text=f"Pasta · {hint}")

    def _edit(self, *_):
        """Guarda o texto digitado por índice. Uma edição posterior à decisão exige nova aprovação
        antes de exportar.
        """
        if self.current is None:
            return
        self._folder_hint()
        self.drafts[self.current] = self.destination.get(), self.filename.get()
        self.dirty = True
        item = self.items[self.current]
        if item.state != "Revisar":
            item.state = "Revisar"
            self._summary()
            for tab, button in self.tabs.items():
                count = sum(tab == "Todos" or row.state == tab for row in self.items)
                button.configure(text=f"{tab}  {count}")

        if item.pdf.identity and self.table.exists(str(self.current)):
            self.table.set(str(self.current), "state", "Editado")
            self.table.item(str(self.current), tags=("draft",))

    def _original(self):
        """Repõe no campo de edição o nome exato do arquivo de origem, inclusive a extensão."""
        self.filename.set(self.items[self.current].pdf.source.name)

    def _use_title(self):
        """Copia o título sugerido para o rascunho e aguarda a decisão do usuário."""
        self.filename.set(self.items[self.current].title)

    def _inspect(self):
        """Alterna entre os dados e a imagem da página citada. Na ausência de número, exibe a
        primeira página.
        """
        if self.running:
            return
        if self.image.image:
            self._details()
            return
        p = self.items[self.current].pdf
        try:
            import pypdfium2 as pdfium
            from book_preview import render
            match = re.search(r"página (\d+)", p.title_evidence or p.evidence)
            number = int(match[1]) if match else 1
            with pdfium.PdfDocument(p.source) as doc:
                page = doc.get_page(number - 1)
                try:
                    frame = render(page, 900)
                finally:
                    page.close()
            frame.thumbnail((355, max(80, self.detail.winfo_height()-10)))
            self.image.image = ImageTk.PhotoImage(frame)
            self.image.configure(image=self.image.image, compound="top", wraplength=340,
                                 text=self.items[self.current].title or "Sem título sugerido")
            self.image.grid(row=1, column=0, columnspan=3, sticky="nsew", pady=10)
            self.inspect.configure(text=f"Página {number} · Voltar")
        except Exception as error:
            messagebox.showerror("Prévia indisponível", str(error))

    def _open_selected(self):
        """Pede ao leitor padrão do sistema que abra o PDF original selecionado."""
        source = self.items[self.current].pdf.source
        try:
            if os.name == "nt":
                os.startfile(source)
            else:
                subprocess.Popen(["xdg-open", str(source)])
        except OSError as error:
            messagebox.showerror("Não foi possível abrir o PDF", str(error))

    def _decide(self, approve):
        """Registra a proposta aprovada ou a decisão de manter o original. Avança na fila quando
        os filtros permitem.
        """
        index = self.current
        if index is None or self.saving:
            return
        item = self.items[index]
        previous = replace(item)
        root = Path(self.folder.get())
        try:
            if approve:
                item.approve(root, self.destination.get(), self.filename.get())
            else:
                item.keep(root)
        except (ValueError, OSError) as error:
            self.status.set(str(error))
            return
        self.history.append((index, previous, self.drafts.get(index)))
        self.dirty = True
        # A decisão substitui o rascunho. A busca pelo próximo item volta ao início se necessário.
        self.drafts.pop(index, None)
        pending = [i for i, row in enumerate(self.items) if row.state == "Revisar"]
        if pending:
            key = next((i for i in pending if i > index), pending[0])
            if self.filter.get() in ("Todos", "Revisar") and not self.search.get():
                self._refresh(key)
            else:
                self._refresh()
            self.status.set("Falta 1 PDF para revisar." if len(pending) == 1 else f"Faltam {len(pending)} PDFs para revisar.")
        else:
            self.filter.set("Todos")
            self.search.set("")
            if self.running or not self.complete:
                self.status.set("PDFs disponíveis revisados. Você já pode mover os aprovados; salvar plano aguarda o fim.")
            else:
                self.status.set("Revisão completa. Salve o plano ou selecione aprovados para mover.")

    def _select_visible(self, event=None):
        """Seleciona só as linhas visíveis para que a busca delimite o lote."""
        self.table.selection_set(*self.table.get_children())
        return "break"

    def _undo_review(self, event=None):
        """Reabre a decisão anterior, incluindo o texto digitado antes de aprovar ou manter."""
        if self.saving or not self.history:
            return "break"
        index, previous, draft = self.history.pop()
        self.items[index] = previous
        if draft is None:
            self.drafts.pop(index, None)
        else:
            self.drafts[index] = draft
        self.dirty = True
        self.search.set("")
        self.filter.set("Todos")
        self._refresh(index)
        self.status.set("Decisão desfeita. Confira o documento selecionado.")
        return "break"

    def _selected_batch(self):
        """Exclui as demais linhas do lote e impede misturar pendentes com aprovados."""
        selected = [self.items[int(key)] for key in self.table.selection()]
        return selected if all(row.state == "Aprovados" for row in selected) else []

    def _move(self):
        """Pede a conferência de cada caminho antes de passar as cópias aprovadas ao executor."""
        if self.saving or (self.running and self.cancelled):
            return
        root = Path(self.folder.get()).resolve()
        try:
            commands = movement_plan(root, self._selected_batch())
        except (ValueError, OSError) as error:
            messagebox.showerror("Confira os destinos", str(error))
            return
        if not commands:
            self.status.set("Selecione PDFs aprovados cujo nome ou pasta precisa mudar.")
            return
        pairs = [(p.source, root / p.subject / p.proposed_name) for p in commands]
        if not ConfirmPaths(self.root, root, pairs, "Mover").result:
            return
        operation = lambda: execute(root, commands)
        if not self.running:
            self._file_task(operation, "Movendo PDFs…")
            return
        self.saving = True
        self.cancel_button.configure(state="disabled")
        self._refresh()
        self.status.set("Lote confirmado. Movendo assim que o PDF em leitura terminar…")
        with self.scan_lock:
            if self.scan_accepting:
                self.scan_moves.put(operation)
            else:
                # O resultado final ainda está na fila da janela; execute após recebê-lo.
                self.deferred_move = operation

    def _undo_move(self):
        """Fixa a última sessão compatível com a raiz para restaurar somente o lote exibido."""
        if self.running or self.saving or not self.folder.get():
            return
        root = Path(self.folder.get()).resolve()
        try:
            plan = preview_undo(root)
        except (OSError, RuntimeError, sqlite3.Error) as error:
            messagebox.showerror("Histórico indisponível", str(error))
            return
        if not plan:
            self.status.set("Não há movimentos para desfazer nesta pasta.")
            return
        pairs = [(move.current, move.original) for move in plan.moves]
        if ConfirmPaths(self.root, root, pairs, "Restaurar").result:
            self._file_task(lambda: undo_last(plan=plan), "Restaurando PDFs…")

    def _file_task(self, operation, message):
        """Executa o lote confirmado fora do Tk e bloqueia alterações até o retorno do histórico."""
        self.saving = True
        self._busy(True)
        self.cancel_button.pack_forget()
        self.progress.pack_forget()
        self.status.set(message)

        def work():
            """Entrega resultados parciais e falhas à fila da interface."""
            try:
                self.events.put(("files", operation()))
            except Exception as exc:
                self.events.put(("file_error", str(exc)))

        threading.Thread(target=work, daemon=True).start()

    def _file_result(self, result, *, during_scan=False):
        """Atualiza só os caminhos confirmados pelo histórico e preserva as demais revisões."""
        restoring = "restored" in result
        changes = result["restored_paths" if restoring else "moved_paths"]
        changed = set()
        for index, item in enumerate(self.items):
            source = item.pdf.source
            if source not in changes:
                continue
            target = changes[source]
            changed.add(index)
            self.drafts.pop(index, None)
            item.pdf.source = target
            item.pdf.original_name = target.name
            item.pdf.current_folder = target.parent.relative_to(Path(self.folder.get())).as_posix()
            item.filename = target.name
            item.folder = "" if item.pdf.current_folder == "." else item.pdf.current_folder
            item.state = "Revisar" if restoring else "Movidos"
            item.provisional = False
            if not restoring and during_scan:
                for directory in target.parent.parents:
                    if directory == Path(self.folder.get()):
                        break
                    if directory.is_relative_to(Path(self.folder.get())):
                        self.scan_folders.add(directory.relative_to(Path(self.folder.get())).as_posix())
                if item.folder:
                    self.scan_folders.add(item.folder)
        self.history = [entry for entry in self.history if entry[0] not in changed]
        if not self.drafts and not any(row.state in ("Aprovados", "Manter") for row in self.items):
            self.dirty = False
        self.saving = False
        if during_scan:
            self.cancel_button.configure(state="normal")
            self.folders = sorted(set(self.folders) | self.scan_folders, key=str.casefold)
            self.selector.configure(values=self.folders)
            self._refresh()
        else:
            self._busy(False)
        if restoring:
            message = f"Restaurados: {len(changes)} · Bloqueados: {result['blocked']}"
            if len(changes) > len(changed):
                message += " · Reanalise para atualizar a lista."
        else:
            message = f"Movidos: {len(changes)} · Ignorados: {result['skipped']} · Falhas: {result['failed']}"
        self.status.set(message + (" · Análise continua" if during_scan else ""))
        if result.get("errors"):
            messagebox.showwarning("Confira o resultado", message + "\n\n" + "\n".join(result["errors"][:8]))

    def _save(self):
        """Solicita o destino do plano e inicia a gravação em segundo plano. Cancelar o seletor
        preserva a revisão.
        """
        if self.running or not self.complete:
            return
        output = filedialog.asksaveasfilename(title="Salvar sugestões · nenhum PDF será movido",
                                              defaultextension=".html", filetypes=[("Plano para abrir no navegador", "*.html"), ("Plano JSON", "*.json")],
                                              initialfile="Plano-Docorganizer")
        if not output:
            return
        root = Path(self.folder.get())
        self.saving = True
        self._busy(True)
        self.cancel_button.pack_forget()
        self.progress.pack_forget()
        self.status.set("Conferindo os arquivos e salvando o plano…")

        def export():
            """Grava os itens revisados e comunica o resultado à janela, distinguindo nome ocupado de
            outras falhas.
            """
            try:
                save_plan(root, [row for row in self.items if row.state in ("Aprovados", "Manter")], Path(output))
            except FileExistsError:
                self.events.put(("save_error", "Escolha outro nome para preservar o plano existente."))
            except Exception as error:
                self.events.put(("save_error", str(error)))
            else:
                self.events.put(("saved", output))

        threading.Thread(target=export, daemon=True).start()


def main():
    """Cria a janela principal e mantém o aplicativo aberto até o encerramento pelo usuário."""
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
