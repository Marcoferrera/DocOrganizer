# DocOrganizer — contexto para o Codex no VS Code

## Objetivo

Desenvolver a versão 3 do organizador local e offline de PDFs para Windows. As decisões do aplicativo devem ser explicáveis e não depender de IA, rede ou serviços pagos. A pasta de PDFs do usuário é material privado de avaliação; nunca inclua documentos, caminhos pessoais, nomes de arquivos, trechos ou relatórios derivados em commits, issues ou PRs.

## Estado atual

- A branch `main` mantém a linha v3 do aplicativo. A [v3.0.1 publicada](https://github.com/Marcoferrera/DocOrganizer/releases/tag/v3.0.1) é o pacote de referência para testar a instalação no Windows; mudanças na `main` não atualizam esse instalador.
- A [edição Debug de OCR](https://github.com/Marcoferrera/DocOrganizer/blob/feat/debug-ocr/docs/DEBUG-OCR.md) fica na branch `feat/debug-ocr`. Use-a para comparar a leitura com e sem OCR e analisar os relatórios, sem mover arquivos. Guarde os relatórios de teste fora do Git.
- O [histórico da v1](docs/historico/README-v1.md), o [histórico da v2](docs/historico/README-v2.md) e o diagnóstico somente leitura `baseline_v2.py` documentam etapas anteriores. Não os use como guia para instalar a v3.
- `engine_v2.py` impede movimentos se o PDF mudar após a análise e registra falhas.
- A classificação adaptativa em `adaptive_analysis.py` produz `SEGURA`, mas esse estado não decide movimentos; o fluxo efetivo de execução passa por `subject_classifier.py` e `engine_v2.py`.
- Os módulos executáveis da v1 foram removidos da árvore atual e permanecem apenas no histórico Git. Não use versões antigas deles para organizar documentos.
- `docs/BASELINE_V2.md` explica a medição com rótulos privados. Nenhuma taxa de acerto foi validada por revisão humana.

## Como trabalhar

- Use uma branch para cada mudança e preserve as cópias pessoais dos PDFs.
- Antes de mudar limiares ou regras de classificação, meça e registre um baseline com dados rotulados privados.
- Execute `python -m unittest discover -p 'test*.py' -q` com as dependências de `requirements-v2.txt` instaladas.
- Em testes de movimentação, use apenas PDFs sintéticos em pastas temporárias. Teste conflitos, alteração entre análise e execução, falhas e desfazer.
- Documente o que mudou, os testes executados e limitações. Evite afirmar precisão sem rótulos conferidos.

## Próximas entregas

1. Validar a v3.0.1 num Windows isolado e com usuário comum: instalar, ler um PDF digitalizado com OCR em português, mover apenas o aprovado, desfazer e desinstalar.
2. Medir a qualidade das sugestões de título e destino contra uma revisão humana, sem publicar material privado.

Mantenha a aprovação explícita para mover arquivos. Antes de publicar outro instalador, confira a identidade dos PDFs antes da movimentação e teste a recuperação e o desfazer.
