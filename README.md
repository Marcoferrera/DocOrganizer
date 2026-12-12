# DocOrganizer · revisão de PDFs

Aplicativo local para Windows. A tela principal sugere uma organização e salva um plano. O usuário faz as alterações de arquivos manualmente. O aplicativo funciona sem conta, rede ou serviços de IA.

## Uso

1. Abra o aplicativo, selecione a pasta e escolha **Pasta inteira**, **PDFs soltos** ou **Só subpastas**. O primeiro modo inclui os PDFs na raiz e nas subpastas.
2. Clique em **Analisar PDFs**. O leitor procura um título e um tema página por página. Ele para ao encontrar ambos ou ao chegar ao fim. Documentos longos sem pistas e digitalizações podem levar mais tempo. O cancelamento descarta a análise parcial.
3. Selecione um documento, confira a justificativa e use **Ver página** para olhar a página do título. Quando a fonte é um metadado, a prévia mostra a primeira página. **Abrir PDF** usa o leitor do sistema.
4. O nome original é o padrão. Use **Usar título encontrado** se concordar ou digite outro nome. Escolha uma pasta existente ou escreva uma sugestão nova. Para subpastas, use uma barra, como em Faculdade/Matemática.
5. **Aprovar e avançar** registra a sugestão em memória. **Manter** registra que o PDF deve permanecer como está. Confira todos os itens. O contador inclui documentos ocultos pelos filtros.
6. **Confirmar lote** grava um arquivo novo em HTML, para abrir no navegador, ou JSON, para consulta estruturada. Se o arquivo de saída já existir, escolha outro nome. Os planos contêm caminhos locais e devem ser mantidos em privado. A revisão em andamento fica na memória até a exportação.

A interface não move, renomeia, cria pastas de destino ou desfaz sessões antigas. O motor da v2 permanece para testes e compatibilidade. O histórico de títulos pendentes da v2 é consultado como sugestão. A análise de referência da v2 continua disponível em `baseline_v2.py`.

## Como encontrar cada parte do código

Cada arquivo Python começa com um resumo. Logo após cada declaração de classe ou função, o texto entre três aspas explica sua responsabilidade. No VS Code, passe o mouse sobre o nome de uma função para consultar essa explicação. Use F12 sobre uma chamada para abrir a definição.

| O que você quer entender | Por onde começar | O que procurar |
|---|---|---|
| Janela e botões | [app_v2.py](app_v2.py) | `_build` monta a tela. `_analyze` inicia a leitura e `_poll` exibe os resultados. |
| Origem das propostas | [review_plan.py](review_plan.py) | `scan` entrega o leitor ao motor. `prepare` cruza as pistas com as pastas e inicia a fila de revisão. |
| Procura de título e tema | [progressive_reader.py](progressive_reader.py) | `read_pdf` continua enquanto faltar uma das duas pistas. `candidate_title` filtra as linhas de texto. |
| Leitura de imagens | [local_ocr.py](local_ocr.py) e [book_preview.py](book_preview.py) | `available_ocr` identifica idiomas. `render` gera uma imagem da página. O piloto `inspect_book` possui seus próprios limites. |
| Escolha do assunto | [subject_classifier.py](subject_classifier.py) | `classify_kind` identifica o contexto, `classify` pontua matérias e `FolderModel` compara exemplos locais. |
| Integridade e histórico | [engine_v2.py](engine_v2.py) | `stability_token` identifica o arquivo. `execute` e `undo_last` pertencem ao fluxo histórico de movimentação. |
| Confirmação da revisão | [review_plan.py](review_plan.py) | `Review.approve` e `Review.keep` registram decisões em memória. `save_plan` verifica o lote e grava o HTML ou JSON. |
| Diagnóstico por amostragem | [adaptive_analysis.py](adaptive_analysis.py) | `page_plan` escolhe até 16 páginas no modo de diagnóstico. A tela usa o leitor progressivo. |
| Medição de erros | [baseline_v2.py](baseline_v2.py) e [review_baseline.py](review_baseline.py) | O primeiro gera o inventário da v2. O segundo compara suas decisões automáticas com os rótulos revisados. |
| Material de teste | [validation](validation) e [test_review_plan.py](test_review_plan.py) | Os scripts de validação preparam exemplos e relatórios. Os arquivos `test_*.py` descrevem o resultado esperado de cada cenário. |
| Estruturas antigas | [models.py](models.py) | Contratos de versões anteriores. O fluxo atual usa `Proposal` e `Review`. |
| Preparação para Windows | [requirements-v2.txt](requirements-v2.txt), [build_windows.ps1](build_windows.ps1) e [installer.iss](installer.iss) | Dependências, testes, empacotamento do programa e montagem do instalador. |

**Exemplo de leitura do código.** Se um PDF tem título na página 18 e assunto na 27, comece pelo teste `test_late_title_and_theme`. Abra `read_pdf` para acompanhar a busca. Em seguida, veja como `prepare` preserva o nome original e como `_use_title` copia a alternativa para o campo editável.

Os arquivos de configuração do editor em [extensions.json](.vscode/extensions.json) recomendam as extensões de Python, Pylance e ChatGPT. O diretório [assets](assets) contém os ícones. As regras em [.gitignore](.gitignore) excluem artefatos locais do controle de versão. Mantenha relatórios e rótulos privados fora do repositório.

## Leitura e validação

Os sinais incluem nome original, metadados, texto nativo, OCR local, palavras de assunto, contexto e nomes de pastas. O leitor favorece um caminho existente quando encontra uma única pasta equivalente. As regras cobrem exemplos acadêmicos, pessoais, técnicos, musicais, de saúde e financeiros. Um trecho, cabeçalho ou metadado pode ser confundido com um título. PDFs protegidos, corrompidos ou sem texto legível exigem conferência manual. A interface informa se o OCR em português está disponível.

Em Linux com tela virtual e Tesseract em português, foram exercitados os controles reais da interface, OCR na página 20, título e tema em páginas diferentes, cancelamento, integridade SHA-256, exportação sem substituição e os testes de segurança legados. Os exemplos sintéticos de pasta são 15 casos de desenvolvimento e 8 casos adicionais. A suíte também passou no Windows com Python 3.14. Para medir a precisão em um acervo real, compare as sugestões com nomes e destinos conferidos por uma pessoa.

## Desenvolvimento no Windows

Use Python 3.12 x64 com Tk, instale `python -m pip install -r requirements-v2.txt` e execute `python app_v2.py`. Para digitalizações, instale Tesseract com `por` e opcionalmente `eng`. Rode `python -m unittest discover -p "test*.py" -v`. Para compilar com `build_windows.ps1`, use Tesseract com ambos os idiomas em `C:\Program Files\Tesseract-OCR` e Inno Setup 6.

## Licença

O código do DocOrganizer é distribuído sob a licença [MIT](LICENSE). O instalador contém componentes com licenças próprias; veja [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
