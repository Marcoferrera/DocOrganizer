# Docorganizer

<img src="assets/docorganizer.png" alt="Docorganizer" width="100">

Português · [English](README.en.md)

**Organize PDFs no Windows sem enviar seus documentos para a internet.** O Docorganizer lê a pasta escolhida, mostra por que sugeriu um título ou destino e deixa você decidir quais PDFs mover.

**[Baixar instalador 3.0.1 (Windows x64)](https://github.com/Marcoferrera/DocOrganizer/releases/download/v3.0.1/Docorganizer-3.0.1-Setup.exe)** · [Baixar Debug portátil](https://github.com/Marcoferrera/DocOrganizer/releases/download/v3.0.1/Docorganizer-Debug-Windows.zip)

## Qual versão usar?

| Versão ou pacote | Use para | Onde encontrar |
| --- | --- | --- |
| **3.0.1 · versão estável publicada** | Instalar e organizar PDFs no Windows x64. | [Release oficial 3.0.1](https://github.com/Marcoferrera/DocOrganizer/releases/tag/v3.0.1) |
| **3.0.2 RC4 · código candidato atual** | Testar a revisão progressiva e a desinstalação na pasta instalada, de preferência com PDFs fictícios. | [Código da candidata](https://github.com/Marcoferrera/DocOrganizer/tree/candidate/docorganizer-3.0.2-rc4) · [Compilações de teste (temporárias)](https://github.com/Marcoferrera/DocOrganizer/actions/workflows/installer-candidate.yml) · [Notas de versão](RELEASE_NOTES.md) |
| **Debug portátil · diagnóstico de OCR** | Investigar a leitura de PDFs digitalizados. Não é o instalador nem substitui a edição principal. | [ZIP Debug da release 3.0.1](https://github.com/Marcoferrera/DocOrganizer/releases/download/v3.0.1/Docorganizer-Debug-Windows.zip) · [Guia do Debug](https://github.com/Marcoferrera/DocOrganizer/blob/feat/debug-ocr/docs/DEBUG-OCR.md) |

As mudanças da RC4 fazem parte do código candidato. Elas não fazem parte do instalador estável 3.0.1. Um artefato de teste gerado no GitHub Actions não é uma release publicada.

## Instalar e fazer a primeira revisão

1. Abra a [release estável 3.0.1](https://github.com/Marcoferrera/DocOrganizer/releases/tag/v3.0.1). Em **Assets**, baixe `Docorganizer-3.0.1-Setup.exe`. **Source code** é o código, não o instalador.
2. Execute o instalador e abra **Docorganizer** pelo menu Iniciar. Na primeira tentativa, use uma pasta com **cópias** de alguns PDFs.
3. Selecione a pasta e clique em **Analisar PDFs**. O aplicativo extrai texto existente e pode usar OCR local para reconhecer caracteres em páginas digitalizadas.
4. Confira o título, a pasta e a evidência. O nome original é o padrão; só adote a sugestão se concordar. Aprove os itens, abra **Aprovados**, selecione o lote desejado e confirme em **Mover seleção**.
5. Use **Desfazer movimento** para conferir e, se necessário, restaurar o último lote compatível com a pasta. **Salvar plano** gera HTML ou JSON sem mover documentos.

**Desinstalar:** feche o programa e use **Configurações do Windows > Aplicativos instalados > Docorganizer > Desinstalar**. Na RC4 também há o atalho **Desinstalar Docorganizer** dentro da pasta instalada. Desinstalar não desfaz movimentos já executados. [Guia de uso e desinstalação](docs/USO.md).

**Diagnóstico:** extraia o [ZIP Debug](https://github.com/Marcoferrera/DocOrganizer/releases/download/v3.0.1/Docorganizer-Debug-Windows.zip), abra `Abrir-Debug.cmd` e siga o [guia](https://github.com/Marcoferrera/DocOrganizer/blob/feat/debug-ocr/docs/DEBUG-OCR.md). Mantenha PDFs, caminhos e relatórios de diagnóstico fora de issues e pull requests.

## Como o código está organizado

| Se você quer entender… | Comece por |
| --- | --- |
| Tela, botões e confirmação do lote | [app_v2.py](app_v2.py) · [desktop_actions.py](desktop_actions.py) |
| Leitura, OCR e sugestões | [progressive_reader.py](progressive_reader.py) · [local_ocr.py](local_ocr.py) · [subject_classifier.py](subject_classifier.py) |
| Fila de revisão e exportação de plano | [review_plan.py](review_plan.py) |
| Movimentação, histórico em SQLite e restauração | [engine_v2.py](engine_v2.py) |
| Empacotamento e funcionamento do instalador | [build_windows.ps1](build_windows.ps1) · [installer.iss](installer.iss) |

Os nomes de alguns arquivos ainda incluem `v2`, mas esses módulos atendem à linha atual 3.x. [Mapa da arquitetura](docs/ARQUITETURA.md) · [Compilar e testar pelo código](CONTRIBUTING.md) · [Guia de avaliação técnica](docs/AVALIACAO.md).

## Validação, privacidade e limites

- **RC2:** 57 testes automatizados passaram. O mantenedor também conferiu a seleção de PDFs aprovados no Windows.
- **RC4:** o [teste no Windows isolado](https://github.com/Marcoferrera/DocOrganizer/actions/runs/51110469869) passou em 55 testes automatizados com OCR em português. Abriu o programa instalado, conferiu o atalho e o desinstalador nativo e concluiu a remoção. Isso não é teste do instalador no computador do mantenedor nem medição da precisão das sugestões em acervos reais.
- Nesta linha, o aplicativo trabalha com **PDFs**. Funciona offline, sem conta ou IA generativa. O Tesseract faz OCR local; as sugestões vêm de regras e evidências. Títulos ambíguos, digitalizações ruins e arquivos protegidos precisam de revisão.
- A aprovação de uma sugestão não move o arquivo. A movimentação exige seleção e confirmação; o programa verifica a identidade do arquivo e evita sobrescrita. A revisão em andamento fica em memória; o registro de movimentos fica no histórico local.

[Histórico da v1](docs/historico/README-v1.md) · [Histórico da v2](docs/historico/README-v2.md).

## Licença

O código atual está sob [licença MIT](LICENSE). O pacote usa componentes com licenças próprias. Consulte os [avisos de terceiros](THIRD_PARTY_NOTICES.md) e o [aviso sobre código legado](LEGACY_AGPL_NOTICE.md).
