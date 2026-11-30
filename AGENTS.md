# DocOrganizer — contexto para o Codex no VS Code

## Objetivo

Desenvolver a versão 3 do organizador local e offline de PDFs para Windows. As decisões do aplicativo devem ser explicáveis e não depender de IA, rede ou serviços pagos. A pasta de PDFs do usuário é material privado de avaliação; nunca inclua documentos, caminhos pessoais, nomes de arquivos, trechos ou relatórios derivados em commits, issues ou PRs.

## Estado atual

- A branch principal contém a versão 2.2 e o diagnóstico somente leitura `baseline_v2.py`.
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

1. Revisar um conjunto representativo de PDFs e medir erros dos movimentos automáticos atuais, sem publicar material privado.
2. Introduzir decisões separadas de tipo, contexto e assunto, com uma política única `AUTO | REVIEW | DEFER | BLOCK`.
3. Persistir um plano JSON auditável com identidade do arquivo, como única entrada do executor.
4. Remover ou desativar os caminhos inseguros da v1, validar recuperação e desfazer, e então preparar o instalador Windows.

O movimento automático deve começar desligado por padrão na versão 3 até haver validação suficiente. Não publique um instalador antes dos testes de segurança e identidade do plano.
