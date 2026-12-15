# Docorganizer 3.0.1 · revisão de PDFs

Aplicativo local para Windows. A tela permite revisar sugestões, salvar um plano e mover apenas os PDFs aprovados e selecionados após confirmação. O aplicativo funciona sem conta, rede ou serviços de IA.

## Instalação no Windows

Use o instalador x64 `Docorganizer-3.0.1-Setup.exe` quando estiver disponível em [Releases](https://github.com/Marcoferrera/DocOrganizer/releases). Ele inclui o OCR local. Para compilar a partir do código, veja **Desenvolvimento no Windows** abaixo.

O [Debug de OCR](https://github.com/Marcoferrera/DocOrganizer/blob/feat/debug-ocr/docs/DEBUG-OCR.md) é uma edição experimental separada. Consulte as [notas de versão](RELEASE_NOTES.md) e os manuais históricos da [v1](docs/historico/README-v1.md) e da [v2](docs/historico/README-v2.md).

## Escopo da versão

A distribuição Windows x64 abre a tela de revisão de PDFs e inclui OCR local em português e inglês. O fluxo cobre leitura, justificativa, prévia, edição de pasta e nome, aprovação por arquivo, exportação HTML/JSON e movimentação de uma seleção aprovada após confirmação. O SQLite registra os movimentos e permite restaurar a última sessão da pasta. O plano exportado pode ser consultado separadamente. A revisão em andamento fica em memória.

O instalador usa o perfil do usuário e inclui um desinstalador. A versão se concentra em PDFs. A análise usa heurísticas, com conferência humana para títulos e destinos. Scripts de auditoria e testes continuam no repositório como ferramentas de desenvolvimento. Os contratos antigos de `models.py` foram removidos porque o aplicativo usa `Proposal` e `Review`.

## Uso

1. Abra o aplicativo, selecione a pasta e escolha **Pasta inteira**, **PDFs soltos** ou **Só subpastas**. O primeiro modo inclui os PDFs na raiz e nas subpastas.
2. Clique em **Analisar PDFs**. O leitor procura um título e um tema página por página. Ele para ao encontrar ambos ou ao chegar ao fim. Documentos longos sem pistas e digitalizações podem levar mais tempo. O cancelamento descarta a análise parcial.
3. Selecione um documento, confira a justificativa e use **Ver página** para olhar a página do título. Quando a fonte é um metadado, a prévia mostra a primeira página. **Abrir PDF** usa o leitor do sistema.
4. O nome original é o padrão. Use **Usar título encontrado** se concordar ou digite outro nome. Escolha uma pasta existente ou escreva uma sugestão nova. Para subpastas, use uma barra, como em Faculdade/Matemática.
5. **Editado** em amarelo indica um ajuste ainda sem aprovação. **Aprovar e avançar** marca o item em verde. **Manter** marca em azul. O verde-claro indica que a pasta sugerida já corresponde à atual. O roxo indica uma movimentação concluída.
6. Em **Aprovados**, selecione um arquivo, use Ctrl para escolher vários, Shift para um intervalo ou Ctrl+A para os visíveis. **Mover seleção** exibe os caminhos antes de confirmar. Os demais PDFs ficam na fila. Se o nome já estiver ocupado, o original é preservado.
7. **Desfazer revisão** (Ctrl+Z) recupera a decisão anterior. **Desfazer movimento** apresenta a última sessão compatível com a pasta para restaurar os arquivos. Confira a lista antes de confirmar.
8. **Salvar plano** exporta os aprovados e mantidos de todos os filtros para HTML ou JSON. A exportação deixa os documentos no lugar. Os caminhos são privados.

No menu superior esquerdo, **Sobre** e **Licenças** abrem as informações e os avisos de terceiros. Para certificados digitalizados, ative o OCR. Confira o título proposto e clique em **Usar título encontrado** para substituir o nome na revisão.

## Como encontrar cada parte do código

Cada arquivo Python começa com um resumo. Logo após cada declaração de classe ou função, o texto entre três aspas explica sua responsabilidade. No VS Code, passe o mouse sobre o nome de uma função para consultar essa explicação. Use F12 sobre uma chamada para abrir a definição.

| O que você quer entender | Por onde começar | O que procurar |
|---|---|---|
| Janela e botões | [app_v2.py](app_v2.py) | `_build` monta a tela. `_analyze` inicia a leitura e `_poll` exibe os resultados. |
| Origem das propostas | [review_plan.py](review_plan.py) | `scan` entrega o leitor ao motor. `prepare` cruza as pistas com as pastas e inicia a fila de revisão. |
| Procura de título e tema | [progressive_reader.py](progressive_reader.py) | `read_pdf` continua enquanto faltar uma das duas pistas. `candidate_title` filtra as linhas de texto. |
| Leitura de imagens | [local_ocr.py](local_ocr.py) e [book_preview.py](book_preview.py) | `available_ocr` identifica idiomas. `render` gera uma imagem da página. O piloto `inspect_book` possui seus próprios limites. |
| Escolha do assunto | [subject_classifier.py](subject_classifier.py) | `classify_kind` identifica o contexto, `classify` pontua matérias e `FolderModel` compara exemplos locais. |
| Integridade e histórico | [engine_v2.py](engine_v2.py) | `stability_token` identifica o arquivo. `execute` e `undo_last` registram movimentos e restaurações. [desktop_actions.py](desktop_actions.py) prepara a seleção e mostra a confirmação. |
| Confirmação da revisão | [review_plan.py](review_plan.py) | `Review.approve` e `Review.keep` registram decisões em memória. `save_plan` verifica o lote e grava o HTML ou JSON. |
| Diagnóstico por amostragem | [adaptive_analysis.py](adaptive_analysis.py) | `page_plan` escolhe até 16 páginas no modo de diagnóstico. A tela usa o leitor progressivo. |
| Medição de erros | [baseline_v2.py](baseline_v2.py) e [review_baseline.py](review_baseline.py) | O primeiro gera o inventário da v2. O segundo compara suas decisões automáticas com os rótulos revisados. |
| Material de teste | [validation](validation) e [test_review_plan.py](test_review_plan.py) | Os scripts de validação preparam exemplos e relatórios. Os arquivos `test_*.py` descrevem o resultado esperado de cada cenário. |
| Preparação para Windows | [requirements-v2.txt](requirements-v2.txt), [build_windows.ps1](build_windows.ps1) e [installer.iss](installer.iss) | Dependências, testes, empacotamento do programa e montagem do instalador. |

**Exemplo de leitura do código.** Se um PDF tem título na página 18 e assunto na 27, comece pelo teste `test_late_title_and_theme`. Abra `read_pdf` para acompanhar a busca. Em seguida, veja como `prepare` preserva o nome original e como `_use_title` copia a alternativa para o campo editável.

Os arquivos de configuração do editor em [extensions.json](.vscode/extensions.json) recomendam as extensões de Python, Pylance e ChatGPT. O diretório [assets](assets) contém os ícones. As regras em [.gitignore](.gitignore) excluem artefatos locais do controle de versão. Mantenha relatórios e rótulos privados fora do repositório.

## Leitura e validação

Os sinais incluem nome original, metadados, texto nativo, OCR local, palavras de assunto, contexto e nomes de pastas. O leitor favorece um caminho existente quando encontra uma única pasta equivalente. As regras cobrem exemplos acadêmicos, pessoais, técnicos, musicais, de saúde e financeiros. Um trecho, cabeçalho ou metadado pode ser confundido com um título. PDFs protegidos, corrompidos ou sem texto legível exigem conferência manual. A interface informa se o OCR em português está disponível.

Em Linux com tela virtual e Tesseract em português, foram exercitados os controles reais da interface, OCR na página 20, título e tema em páginas diferentes, cancelamento, integridade SHA-256, exportação sem substituição e os testes de segurança legados. Os exemplos sintéticos de pasta são 15 casos de desenvolvimento e 8 casos adicionais. A suíte também passou no Windows com Python 3.14. Para medir a precisão em um acervo real, compare as sugestões com nomes e destinos conferidos por uma pessoa.

## Desenvolvimento no Windows

Use Python 3.12 x64 com Tk, instale `python -m pip install -r requirements-v2.txt` e execute `python app_v2.py`. Para digitalizações, instale Tesseract com `por` e opcionalmente `eng`. Rode `python -m unittest discover -p "test*.py" -v`. Para compilar com `build_windows.ps1`, use Tesseract com ambos os idiomas em `C:\Program Files\Tesseract-OCR` e Inno Setup 6.

## Licença

O código do Docorganizer é distribuído sob a licença [MIT](LICENSE). O instalador contém componentes com licenças próprias; veja [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
