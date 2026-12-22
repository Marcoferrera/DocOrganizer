# DocOrganizer: contexto para manutenção

## Objetivo e segurança

Desenvolver a linha 3 do organizador local de PDFs para Windows. O aplicativo deve funcionar offline, sem IA generativa, serviços pagos ou decisões inexplicáveis. A pasta de PDFs do usuário é material privado: não inclua documentos, caminhos pessoais, nomes de arquivos, trechos, rótulos ou relatórios derivados em commits, issues ou PRs.

## Código e versões

- A versão estável publicada é a [3.0.1](https://github.com/Marcoferrera/DocOrganizer/releases/tag/v3.0.1). A [candidata 3.0.2 RC4](https://github.com/Marcoferrera/DocOrganizer/tree/candidate/docorganizer-3.0.2-rc4) é distinta do instalador publicado. Antes de trabalhar, confira a branch, o commit em uso e as [notas de versão](RELEASE_NOTES.md).
- `app_v2.py` e `desktop_actions.py` apresentam a revisão e a confirmação. `progressive_reader.py`, `subject_classifier.py` e `review_plan.py` leem as evidências e propõem decisões. `engine_v2.py` confere a identidade dos arquivos antes do movimento e registra falhas e histórico.
- Sugestões não iniciam movimentação. Exija aprovação, seleção e confirmação explícitas; preserve o nome original como padrão. A RC4 mantém a movimentação seletiva por lotes aprovados, inclusive durante a leitura em limites de documento. Não habilite movimento automático com base em pontuação.
- `adaptive_analysis.py` e `baseline_v2.py` são úteis no diagnóstico somente de leitura. O estado `SEGURA` do diagnóstico não autoriza mover arquivos. [Plano de medição com rótulos privados](docs/BASELINE_V2.md).
- Preserve [Debug OCR](https://github.com/Marcoferrera/DocOrganizer/blob/feat/debug-ocr/docs/DEBUG-OCR.md) como diagnóstico separado. A v1 e a v2 têm documentação em [docs/historico](docs/historico/); não recupere executáveis antigos como alternativa para organizar PDFs.

## Como trabalhar e testar

- Use uma branch por mudança e preserve as cópias pessoais dos PDFs. Antes de alterar limiares ou regras, meça o baseline com rótulos privados conferidos por uma pessoa. Não divulgue taxa de acerto com base só em testes sintéticos.
- Instale as dependências de `requirements-v2.txt` em ambiente virtual e rode `python -m unittest discover -p 'test*.py' -q`. Para cobertura de OCR em português, confira o Tesseract e o idioma `por`; a suíte pula cenários que dependem desse idioma quando ele está indisponível.
- Use apenas PDFs sintéticos e diretórios temporários nos ensaios de movimentação. Cubra colisões, mudança de conteúdo após análise, falhas, preservação de originais e restauração. Ao alterar a revisão progressiva, cubra cancelamento e a manutenção dos lotes já realizados.
- Para distribuição Windows, teste o instalador, a abertura do app, OCR local, o fluxo aprovado de mover e desfazer e o desinstalador nativo em ambiente isolado. Não publique instalador estável sem verificar essas etapas. Um artefato do Actions é temporário e não equivale a uma release.
- Documente mudança, testes executados e limites em linguagem clara. Comece pelo [mapa da arquitetura](docs/ARQUITETURA.md) e pelo [guia de contribuição](CONTRIBUTING.md).
