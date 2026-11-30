# Relatório da Etapa 2 — preparação do DocOrganizer 3.0

## Escopo e resultado

Trabalho realizado na branch `feat/v3-baseline-review`. Os módulos da v1 foram excluídos da árvore de trabalho (permanecem no histórico do git): `gui.py`, `organizar.py`, `organizar_sqlite.py`, `executor.py`, `history.py`, `scanner.py`, `extractor.py`, `classifier.py`, `database.py`, `default_evidence.py`, `user_themes.py`, `config.py`, `detector.py`, `ocr.py` e `planner.py`. `ocr.py` usa PyMuPDF (AGPLv3) e `planner.py` depende de `config.py`. Não existe pasta `legacy/`; o código v1 está disponível apenas em commits anteriores.

A licença da raiz já continha o texto MIT sem ressalva AGPL. `LEGACY_AGPL_NOTICE.md` registra a dependência de PyMuPDF do código legado. A seção 2.1.0 foi acrescentada a `RELEASE_NOTES.md`, com separação entre as versões 2.0.0 e 2.2.0. `README-v2.md` agora informa o limite de até 16 páginas selecionadas e até três páginas de OCR. O script `teste_conflitos_duplicados.py`, sem asserções e fora do padrão de descoberta, foi removido.

`STOP_WORDS` em `subject_classifier.py` já continha apenas termos genéricos; nenhuma alteração foi necessária. As funções protegidas de `engine_v2.py` não foram modificadas. Nenhum PDF do acervo foi movido, renomeado, apagado ou publicado.

## Verificação

- Importações de `app_v2`, `engine_v2` e `subject_classifier`: OK.
- `python -m unittest -v test_v2.py test_dry_run.py test_adaptive_analysis.py`: 18 testes, OK. O critério original mencionava 16, mas o checkout contém 18 nesses três módulos.
- `python -m unittest discover -p 'test*.py' -q`: 24 testes, OK.
- `git diff --check`: sem problemas de espaços em branco.
- Nenhum import de módulo da v1 ou de PyMuPDF foi encontrado nos arquivos Python da raiz após a mudança.

Os testes foram executados com as versões de `requirements-v2.txt` instaladas em um ambiente virtual local ignorado pelo Git. Os testes de movimentação usam PDFs sintéticos em pastas temporárias.

## Limites e estado do trabalho

Esta etapa não valida a precisão da classificação da v3, não cria plano JSON e não produz instalador. Os módulos da v1 permanecem apenas no histórico Git, fora do fluxo de execução da v2. As alterações da Etapa 2 foram commitadas localmente; a situação de publicação deve ser conferida no Git ao consultar este relatório.
