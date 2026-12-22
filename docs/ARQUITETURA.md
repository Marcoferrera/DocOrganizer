# Como o Docorganizer funciona

O aplicativo extrai texto e metadados do PDF. Quando há pouco texto, pode usar o Tesseract para reconhecer caracteres da página. O classificador combina regras, palavras-chave e exemplos de pastas existentes. A interface mostra as sugestões para aprovação. Só depois da confirmação o executor move os arquivos selecionados e registra o lote no SQLite.

## Fluxo da linha 3.0.2 RC4

```text
PDFs da pasta escolhida
       |
       v  leitura e OCR local (um documento por vez)
Proposta provisória -> fila visível -> revisão humana -> autorização do lote
       |                                                  |
       v                                                  v
Sugestão final / evidências                         fila de movimentos
                                                          |
                                        limite entre documentos
                                                          |
                                          executor + histórico SQLite
                                                          |
                                           verificação / Desfazer
```

A RC4 libera a revisão conforme cada PDF termina. Para mover, aprove e selecione os itens, depois confirme os caminhos. O executor verifica novamente a identidade e o destino; não sobrescreve um arquivo ocupado. Durante a análise, o movimento confirmado aguarda um limite entre documentos e ocorre no mesmo trabalhador, evitando disputa entre leitura e gravação. O identificador da origem preserva a linha já movida quando chegam as sugestões finais. Cancelar a análise preserva os itens concluídos e os rascunhos da janela, mas não salva uma sessão de revisão persistente. Desfazer movimentos e exportar um plano completo aguardam a conclusão da análise, exceto que, após cancelar, é possível desfazer um movimento já realizado; a exportação completa continua bloqueada.

## Como encontrar cada parte do código

Cada arquivo Python começa com um resumo. Logo após cada declaração de classe ou função, o texto entre três aspas explica sua responsabilidade. No VS Code, passe o mouse sobre o nome de uma função para consultar essa explicação. Use F12 sobre uma chamada para abrir a definição.

| O que você quer entender | Por onde começar | O que procurar |
|---|---|---|
| Janela e botões | [app_v2.py](../app_v2.py) | `_build` monta a tela. `_analyze` inicia a leitura e `_poll` exibe os resultados. |
| Origem das propostas | [review_plan.py](../review_plan.py) | `scan` entrega o leitor ao motor. `prepare` cruza as pistas com as pastas e inicia a fila de revisão. |
| Procura de título e tema | [progressive_reader.py](../progressive_reader.py) | `read_pdf` continua enquanto faltar uma das duas pistas. `candidate_title` filtra as linhas de texto. |
| Leitura de imagens | [local_ocr.py](../local_ocr.py) e [book_preview.py](../book_preview.py) | `available_ocr` identifica idiomas. `render` gera uma imagem da página. O piloto `inspect_book` possui seus próprios limites. |
| Escolha do assunto | [subject_classifier.py](../subject_classifier.py) | `classify_kind` identifica o contexto, `classify` pontua matérias e `FolderModel` compara exemplos locais. |
| Integridade e histórico | [engine_v2.py](../engine_v2.py) | `stability_token` identifica o arquivo. `execute` e `undo_last` registram movimentos e restaurações. [desktop_actions.py](../desktop_actions.py) prepara a seleção e mostra a confirmação. |
| Confirmação da revisão | [review_plan.py](../review_plan.py) | `Review.approve` e `Review.keep` registram decisões em memória. `save_plan` verifica o lote e grava o HTML ou JSON. |
| Diagnóstico por amostragem | [adaptive_analysis.py](../adaptive_analysis.py) | `page_plan` escolhe até 16 páginas no modo de diagnóstico. A tela usa o leitor progressivo. |
| Medição de erros | [baseline_v2.py](../baseline_v2.py) e [review_baseline.py](../review_baseline.py) | O primeiro gera o inventário da v2. O segundo compara suas decisões automáticas com os rótulos revisados. |
| Material de teste | [validation](../validation) e [test_review_plan.py](../test_review_plan.py) | Os scripts de validação preparam exemplos e relatórios. Os arquivos `test_*.py` descrevem o resultado esperado de cada cenário. |
| Preparação para Windows | [requirements-v2.txt](../requirements-v2.txt), [build_windows.ps1](../build_windows.ps1) e [installer.iss](../installer.iss) | Dependências, testes, empacotamento do programa e montagem do instalador. |

**Exemplo de leitura do código.** Se um PDF tem título na página 18 e assunto na 27, comece pelo teste `test_late_title_and_theme`. Abra `read_pdf` para acompanhar a busca. Em seguida, veja como `prepare` preserva o nome original e como `_use_title` copia a alternativa para o campo editável.

Os arquivos de configuração do editor em [extensions.json](../.vscode/extensions.json) recomendam as extensões de Python, Pylance e ChatGPT. O diretório [assets](../assets) contém os ícones. As regras em [.gitignore](../.gitignore) excluem artefatos locais do controle de versão. Mantenha relatórios e rótulos privados fora do repositório.

## Leitura e validação

Os sinais incluem nome original, metadados, texto nativo, OCR local, palavras de assunto, contexto e nomes de pastas. O leitor favorece um caminho existente quando encontra uma única pasta equivalente. As regras cobrem exemplos acadêmicos, pessoais, técnicos, musicais, de saúde e financeiros. Um trecho, cabeçalho ou metadado pode ser confundido com um título. PDFs protegidos, corrompidos ou sem texto legível exigem conferência manual. A interface informa se o OCR em português está disponível.

Em Linux com tela virtual e Tesseract em português, foram exercitados os controles reais da interface, OCR na página 20, título e tema em páginas diferentes, cancelamento, integridade SHA-256, exportação sem substituição e os testes de segurança legados. Os exemplos sintéticos de pasta são 15 casos de desenvolvimento e 8 casos adicionais. A suíte também passou no Windows com Python 3.14. Para medir a precisão em um acervo real, compare as sugestões com nomes e destinos conferidos por uma pessoa.

