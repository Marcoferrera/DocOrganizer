# Docorganizer

<img src="assets/docorganizer.png" alt="Docorganizer" width="100">

[Português](README.md) · English

**Review and organize PDFs locally on Windows.** Docorganizer reads the folder you choose, shows why it suggested a title or destination, and lets you decide which PDFs to move. The desktop interface is in Brazilian Portuguese.

**[Download 3.0.1 installer (Windows x64)](https://github.com/Marcoferrera/DocOrganizer/releases/download/v3.0.1/Docorganizer-3.0.1-Setup.exe)** · [Download portable Debug](https://github.com/Marcoferrera/DocOrganizer/releases/download/v3.0.1/Docorganizer-Debug-Windows.zip)

## Which version should I use?

| Version or package | Use it to | Where to find it |
| --- | --- | --- |
| **3.0.1 · published stable release** | Install and organize PDFs on Windows x64. | [Official 3.0.1 release](https://github.com/Marcoferrera/DocOrganizer/releases/tag/v3.0.1) |
| **3.0.2 RC4 · release candidate** | Test progressive review and the uninstall shortcut, preferably with sample PDFs. | [Candidate source](https://github.com/Marcoferrera/DocOrganizer/tree/candidate/docorganizer-3.0.2-rc4) · [Temporary test builds](https://github.com/Marcoferrera/DocOrganizer/actions/workflows/installer-candidate.yml) · [Release notes in Portuguese](RELEASE_NOTES.md) |
| **Portable Debug · OCR diagnostics** | Investigate how scanned PDFs are read. It is not the main installer. | [Debug ZIP for 3.0.1](https://github.com/Marcoferrera/DocOrganizer/releases/download/v3.0.1/Docorganizer-Debug-Windows.zip) · [Debug guide in Portuguese](https://github.com/Marcoferrera/DocOrganizer/blob/feat/debug-ocr/docs/DEBUG-OCR.md) |

RC4 changes are in the candidate source and are not part of the stable 3.0.1 installer. A GitHub Actions test artifact is not a published release.

## Install and review your first PDFs

1. Open the [stable 3.0.1 release](https://github.com/Marcoferrera/DocOrganizer/releases/tag/v3.0.1). Under **Assets**, download `Docorganizer-3.0.1-Setup.exe`. **Source code** is not the installer.
2. Run the installer and open **Docorganizer** from the Start menu. Start with a folder of **copies**, not the only copies of your files.
3. Select the folder and click **Analisar PDFs** (Analyze PDFs). The app extracts existing text and can use local OCR on scanned pages.
4. Check the title, folder and evidence. The original filename is the default. Approve the items you want to organize, open **Aprovados** (Approved), select a batch, and confirm **Mover seleção** (Move selection).
5. Use **Desfazer movimento** (Undo move) to review and, if necessary, restore the last eligible batch in that folder. **Salvar plano** (Save plan) exports HTML or JSON without moving PDFs.

**Uninstall:** close the app and use **Windows Settings > Installed apps > Docorganizer > Uninstall**. RC4 also adds the **Desinstalar Docorganizer** shortcut in the installation folder. Uninstalling does not undo previous file moves. See the [user guide in Portuguese](docs/USO.md).

**Diagnostics:** extract the [Debug ZIP](https://github.com/Marcoferrera/DocOrganizer/releases/download/v3.0.1/Docorganizer-Debug-Windows.zip) and run `Abrir-Debug.cmd`. Follow the [Debug guide](https://github.com/Marcoferrera/DocOrganizer/blob/feat/debug-ocr/docs/DEBUG-OCR.md). Keep personal PDFs, paths, and diagnostic output out of issues and pull requests.

## Run and test from source

On Windows with Python 3.12 x64 and Tk, run these commands from the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-v2.txt
.\.venv\Scripts\python.exe app_v2.py
.\.venv\Scripts\python.exe -m unittest discover -p "test*.py" -v
```

Install Tesseract with Portuguese language data for OCR-dependent source tests. Tests that require Portuguese OCR are skipped when this language is not available.

## Find your way around the code

| Area | Entry point |
| --- | --- |
| Desktop UI and move confirmation | [app_v2.py](app_v2.py) · [desktop_actions.py](desktop_actions.py) |
| PDF reading, local OCR and suggestions | [progressive_reader.py](progressive_reader.py) · [local_ocr.py](local_ocr.py) · [subject_classifier.py](subject_classifier.py) |
| Review queue and plan export | [review_plan.py](review_plan.py) |
| File moves, SQLite history and undo | [engine_v2.py](engine_v2.py) |
| Windows package and installer | [build_windows.ps1](build_windows.ps1) · [installer.iss](installer.iss) |

Some filenames still include `v2`; these modules also serve the current 3.x line. See the [architecture map in Portuguese](docs/ARQUITETURA.md), [bilingual evaluation guide](docs/AVALIACAO.md) and [contributing guide in Portuguese](CONTRIBUTING.md).

## Testing, privacy and limits

- **RC2:** 57 automated tests passed. The maintainer also checked selection of approved PDFs on Windows.
- **RC4:** the [isolated Windows run](https://github.com/Marcoferrera/DocOrganizer/actions/runs/51110469869) passed 55 automated tests with Portuguese OCR. It opened the installed app, checked the shortcut and native uninstaller, and completed removal. This was not an installer test on the maintainer's PC or a measure of suggestion accuracy on real collections.
- The current line handles **PDFs**. It runs offline, without an account or generative AI. Tesseract performs local OCR; rules and evidence drive suggestions. Scans, ambiguous titles and protected files may need manual review.
- Approval does not move files on its own. The app asks for selection and confirmation, checks file identity and avoids overwriting files. The review queue is held in memory; movement history stays local.

[Version 1 history](docs/historico/README-v1.md) · [Version 2 history](docs/historico/README-v2.md).

## License

The current source uses the [MIT License](LICENSE). Packaged dependencies have separate licenses. See the [third-party notices](THIRD_PARTY_NOTICES.md) and [legacy code notice](LEGACY_AGPL_NOTICE.md).
