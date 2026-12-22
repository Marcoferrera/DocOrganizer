"""Janelas de informação e conferência dos movimentos autorizados pelo usuário."""
from dataclasses import replace
from pathlib import Path
import sys
import re
import tkinter as tk
from tkinter import ttk, simpledialog

from engine_v2 import _destination


# Identificador fixo do instalador Inno Setup (installer.iss), por usuário.
UNINSTALL_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\{B07CE6F3-73D6-4D7D-92B9-1FC5E5615C2A}_is1"


def registered_uninstaller(directory, command):
    """Aceita somente o executável Inno registrado para a pasta da aplicação atual."""
    if not isinstance(command, str):
        return None
    # O Inno Setup registra um caminho entre aspas, sem argumentos.
    if command.startswith('"') and command.endswith('"'):
        command = command[1:-1]
    try:
        target = Path(command)
        if not target.is_absolute() or not re.fullmatch(r"unins\d{3}\.exe", target.name, re.IGNORECASE):
            return None
        target = target.resolve(strict=True)
        if target.parent != Path(directory).resolve(strict=True):
            return None
        if not target.is_file() or not target.with_suffix(".dat").is_file():
            return None
        return target
    except (OSError, ValueError, RuntimeError):
        return None


def installed_uninstaller():
    """Não procura executáveis em pastas de PDFs ou em distribuições de desenvolvimento."""
    if sys.platform != "win32" or not getattr(sys, "frozen", False):
        return None
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY, 0,
                           winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
            command, kind = winreg.QueryValueEx(key, "UninstallString")
        if kind != winreg.REG_SZ:
            return None
        return registered_uninstaller(Path(sys.executable).parent, command)
    except OSError:
        return None


def movement_plan(root, items):
    """Copia apenas propostas aprovadas e vincula o nome exibido ao conteúdo conferido."""
    commands = []
    targets = set()
    for item in items:
        if item.state != "Aprovados" or not item.pdf.identity:
            raise ValueError("Selecione apenas PDFs aprovados.")
        target = _destination(root, item.folder, item.filename)
        if target == item.pdf.source:
            continue
        if target in targets:
            raise ValueError(f"Dois documentos têm o mesmo destino. Ajuste o nome de {target.name}.")
        targets.add(target)
        commands.append(replace(item.pdf, action="MOVE", needs_review=False, folder_pending=False,
                                subject=item.folder, proposed_name=item.filename,
                                keep_original_name=item.filename == item.pdf.source.name,
                                draft_hash=item.pdf.identity[2]))
    return commands


def notices():
    """Procura as licenças no projeto, na distribuição portátil ou junto ao executável."""
    base = Path(__file__).resolve().parent
    roots = [base, base.parent]
    if getattr(sys, "frozen", False):
        roots.insert(0, Path(sys.executable).parent)
    sections = []
    for name in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
        for root in roots:
            path = root / name
            if path.is_file():
                sections.append(path.read_text(encoding="utf-8"))
                break
    return "\n\n".join(sections) or "Consulte LICENSE e THIRD_PARTY_NOTICES.md na distribuição."


def show_info(root, licenses=False):
    """Abre a aba escolhida com informações do aplicativo ou licenças em texto selecionável."""
    window = tk.Toplevel(root)
    window.title("Docorganizer")
    window.transient(root)
    window.geometry("640x460")
    tabs = ttk.Notebook(window)
    tabs.pack(fill="both", expand=True, padx=14, pady=14)
    about = ("Docorganizer 3.0.2 RC1\nMarco Ferrera\n\n"
             "Organização local de PDFs para Windows.\n\n"
             "Analise a pasta, confira o título e o destino de cada PDF e aprove as sugestões. "
             "Use a aba Aprovados para selecionar um ou mais arquivos com Ctrl ou Shift. "
             "Confira a lista antes de confirmar a movimentação.\n\n"
             "Desfazer revisão (Ctrl+Z) recupera a decisão anterior. Desfazer movimento "
             "restaura a última sessão da pasta após conferência.\n\n"
             "O OCR usa o Tesseract instalado localmente. Os documentos ficam no seu computador.")
    for label, value in (("Sobre", about), ("Licenças", notices())):
        page = ttk.Frame(tabs)
        tabs.add(page, text=label)
        body = tk.Text(page, wrap="word", font=("Segoe UI", 11), padx=16, pady=16,
                       relief="flat", foreground="#17314a")
        bar = ttk.Scrollbar(page, command=body.yview)
        bar.pack(side="right", fill="y")
        body.configure(yscrollcommand=bar.set)
        body.insert("end", value)
        body.configure(state="disabled")
        body.pack(fill="both", expand=True)
    tabs.select(1 if licenses else 0)
    ttk.Button(window, text="Fechar", command=window.destroy).pack(pady=(0, 12))
    window.bind("<Escape>", lambda _: window.destroy())
    return window


class ConfirmPaths(simpledialog.Dialog):
    """Mostra a lista exata de caminhos que serão processados, com cancelamento como padrão."""

    def __init__(self, parent, root, pairs, verb):
        """Fixa o sentido da operação e a lista antes de abrir a janela modal."""
        self.folder, self.pairs, self.verb = root, pairs, verb
        super().__init__(parent, f"Conferir lote · {verb}")

    def body(self, master):
        """Exibe origens e destinos relativos à raiz, inclusive os novos nomes."""
        ttk.Label(master, text=f"{self.verb} {len(self.pairs)} PDF(s) em {self.folder}",
                  wraplength=600).pack(anchor="w", pady=8)
        ttk.Label(master, text="Arquivos alterados ou destinos ocupados serão preservados.").pack(anchor="w")
        body = tk.Text(master, width=72, height=15, wrap="char", padx=8, pady=8)
        bar = ttk.Scrollbar(master, command=body.yview)
        bar.pack(side="right", fill="y")
        body.configure(yscrollcommand=bar.set)
        for source, target in self.pairs:
            body.insert("end", f"De: {source.relative_to(self.folder)}\nPara: {target.relative_to(self.folder)}\n\n")
        body.configure(state="disabled")
        body.pack(fill="both", expand=True)

    def buttonbox(self):
        """Exige confirmação explícita e oferece saída pela tecla Esc."""
        box = ttk.Frame(self)
        box.pack(pady=10)
        cancel = ttk.Button(box, text="Cancelar", command=self.cancel)
        cancel.pack(side="left", padx=10)
        self.initial_focus = cancel
        ttk.Button(box, text=f"Confirmar e {self.verb.lower()}", style="Primary.TButton",
                   command=self.ok).pack(side="left")
        self.bind("<Escape>", self.cancel)

    def apply(self):
        """Informa ao chamador que o usuário aceitou a lista exibida."""
        self.result = True
