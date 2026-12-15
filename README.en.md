# Docorganizer

[Português](README.md) · English

**Review and organize PDFs on Windows.** Docorganizer reads the folder you choose, suggests filenames and destinations, and shows evidence for review. Files are moved only after you approve and confirm a selection.

## Getting started

1. [Download the Windows x64 installer](https://github.com/Marcoferrera/DocOrganizer/releases/download/v3.0.1/Docorganizer-3.0.1-Setup.exe). For a source checkout, follow the commands below.
2. Choose a folder and click **Analisar PDFs** (Analyze PDFs). Existing text is extracted directly. Tesseract can recognize characters on scanned pages.
3. Review the evidence, adjust the suggestions if needed, and confirm the files you want to move. You can export decisions as HTML or JSON and restore the last movement batch for that folder.

The desktop interface is currently in Brazilian Portuguese. Processing runs offline, without an account or generative AI. Scans, ambiguous titles, and protected files may need manual review.

## Run and test from source

On Windows with Python 3.12 x64 and Tk:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-v2.txt
.\.venv\Scripts\python.exe app_v2.py
.\.venv\Scripts\python.exe -m unittest discover -p "test*.py" -v
```

Install Tesseract with Portuguese data to run OCR-dependent tests. Those tests are skipped when Portuguese OCR is unavailable.

## How it works

The [progressive reader](progressive_reader.py) gathers evidence from PDF metadata, native text, and local OCR. The [classifier](subject_classifier.py) combines rules and examples from existing folders. [Review and planning](review_plan.py) prepare suggestions for the UI. The [execution engine](engine_v2.py) checks file identity, applies approved moves, and records the batch in SQLite for undo.

See the [bilingual evaluation guide](docs/AVALIACAO.md), [release notes](RELEASE_NOTES.md), and [contributing guide in Portuguese](CONTRIBUTING.md).

## License

The current source code uses the [MIT License](LICENSE). Packaged dependencies have separate licenses. See the [third-party notices](THIRD_PARTY_NOTICES.md).
