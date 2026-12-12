"""Descoberta local do Tesseract compartilhada pelos leitores de páginas digitalizadas."""
import shutil
import sys
from functools import lru_cache
from pathlib import Path

import pytesseract


@lru_cache(maxsize=1)
def available_ocr() -> tuple[bool, str]:
    """Verifica os executáveis candidatos e os idiomas instalados. Guarda em memória a
    disponibilidade de português e a combinação de idiomas.
    """
    candidates = [Path(sys.executable).parent / "Tesseract-OCR" / "tesseract.exe" if getattr(sys, "frozen", False) else None,
                  shutil.which("tesseract"), r"C:\Program Files\Tesseract-OCR\tesseract.exe", r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            pytesseract.pytesseract.tesseract_cmd = candidate
            try:
                langs = set(pytesseract.get_languages(config=""))
                return ("por" in langs, "por+eng" if "eng" in langs else "por")
            except Exception:
                continue
    return False, ""
