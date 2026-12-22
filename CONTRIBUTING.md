# Como contribuir

Use exemplos sintéticos ao relatar problemas. PDFs pessoais, caminhos locais, credenciais e relatórios derivados de documentos privados devem ficar fora de issues e pull requests.

## Desenvolvimento no Windows

Instale Python 3.12 x64 com Tk. Na raiz do projeto:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-v2.txt
.\.venv\Scripts\python.exe app_v2.py
```

Para testar OCR de digitalizações, instale Tesseract com os dados de idioma `por` e, opcionalmente, `eng`. Use os dois idiomas em `C:\Program Files\Tesseract-OCR` e Inno Setup 6 para compilar com `build_windows.ps1`.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -p "test*.py" -v
```

A suíte pula os cenários de OCR em português quando esse idioma está indisponível. Para mudanças em movimentação, cubra colisões de nomes, documentos modificados após a análise e restauração de lotes. Use uma pasta temporária para os testes de movimentação.

Veja o [mapa do código](docs/ARQUITETURA.md) antes de alterar o leitor, o classificador ou o executor.

## Build candidato no GitHub

O workflow [Instalador candidato Windows](https://github.com/Marcoferrera/DocOrganizer/actions/workflows/installer-candidate.yml) permite recompilar a linha RC4 em Windows isolado. Ele instala as dependências, executa a suíte, compila, verifica a instalação e desinstalação e gera um ZIP temporário com o setup e a soma SHA-256. Os artefatos expiram em sete dias; não são releases. Verifique o commit da execução antes de baixar. Os arquivos privados permanecem fora do repositório; o `.gitignore` é uma proteção adicional, não substitui a revisão de `git status`.
