# DocOrganizer 2

Aplicativo Windows para organizar PDFs locais por matéria ou categoria, sem enviar documentos para a internet.

**Instalador:** a versão 2.2 ainda não possui instalador publicado. O processo de compilação está descrito abaixo.

A documentação da versão 1.3 permanece em [README-v1.md](README-v1.md); os módulos executáveis antigos foram removidos da árvore atual e estão apenas no histórico Git. Os comandos antigos de movimentação não contam com as proteções da versão 2. Use `app_v2.py` para organizar arquivos. O histórico de desfazer da versão 1.3 não é importado para a versão 2.

## Uso

Em **Revisar selecionado**, use **Conferir título e página** para ver a evidência
e trazer o título ao campo de nome. **Aprovar nome e decidir pasta depois** salva
essa escolha no histórico local. Para retomá-la após reabrir, analise a mesma
pasta e abra o item **PASTA PENDENTE**. Escolha o destino e aprove a pasta e o
nome exibido. A movimentação ocorre na confirmação final do lote.

Veja a [apresentação visual da proposta PRO](docs/DocOrganizer-PRO.pdf).
O menu **Revisar livro (piloto PRO)** abre uma janela somente de leitura.
Ela procura candidatos a título e tema nas primeiras 16 páginas, permite até três
leituras por OCR e exibe a página que sustenta o título ou, na ausência dela, o tema.
Os resultados são sugestões para conferência. Para abrir diretamente pelo terminal,
execute `python book_preview.py`.

1. Instale e abra o DocOrganizer 2.
2. Selecione a pasta que contém os PDFs. O aplicativo também lê as subpastas e pode sugerir correções para arquivos já organizados.
3. Clique em **Analisar**. O texto nativo é lido; páginas sem texto podem passar pelo OCR local em português.
4. Confira a tabela. Itens **PENDENTE** ficam no lugar até você escolher o destino. Dê um clique duplo para abrir a revisão e, se necessário, abra o PDF original.
5. Crie novas pastas pelo botão **Criar pasta** ou digite o nome de uma nova categoria na revisão.
6. Ajuste o nome proposto de cada arquivo, se quiser. Uma mudança de nome sugerida pelo aplicativo sempre exige revisão.
7. Clique em **Organizar plano aprovado** e confirme a quantidade de arquivos. Nenhum item pendente é movido.
8. Para reverter, clique em **Desfazer última sessão**. Um PDF alterado depois da organização é preservado e sinalizado como bloqueado.

O aplicativo evita sobrescrever arquivos. Quando existe um arquivo idêntico no destino, ele mantém a origem. Se há outro arquivo com o mesmo nome e conteúdo diferente, acrescenta um número ao nome. O histórico fica em `%APPDATA%\DocOrganizer\history_v2.db`.
Se um arquivo mudar depois da análise, a operação é bloqueada e registrada como falha; analise novamente para atualizar a proposta.

## Classificação

As pastas existentes fornecem os nomes das categorias. Matemática e Método para Produção de Trabalhos Científicos também estão disponíveis inicialmente. O aplicativo usa pistas do nome e do texto e aprende semelhanças com PDFs já colocados nas pastas. Sugestões fracas, falhas de leitura e mudanças de nome propostas aparecem como pendentes. A leitura agora seleciona até 16 páginas: início, capítulos indicados pelo sumário navegável e amostras posteriores. Até três páginas com pouco texto podem receber OCR local. A revisão mostra as páginas analisadas e as pistas encontradas. O classificador adaptativo só oferece sugestão pendente quando o classificador atual não encontra uma categoria forte; seus limiares ainda precisam ser calibrados em documentos conferidos.

Para gerar um relatório CSV sem alterar os PDFs, execute `python adaptive_analysis.py "C:\caminho\dos\PDFs" "C:\caminho\relatorio.csv"`. Acrescente `--ocr` para aplicar OCR seletivo. Salve o relatório fora da pasta de origem; ele pode conter nomes de documentos pessoais.

## Desenvolvimento e instalador

No Windows, com Python 3 e Tesseract OCR com os idiomas `por` e `eng` instalados em `C:\Program Files\Tesseract-OCR`, execute `build_windows.ps1`. Ele instala as dependências locais, executa os testes, gera o executável e compila o instalador com Inno Setup 6. O instalador é salvo em `dist\installer`. Para usar diretamente durante o desenvolvimento, execute `python app_v2.py` no ambiente virtual.

O instalador inclui o OCR local. Ele não modifica seus PDFs durante a instalação. A organização só ocorre após confirmação explícita na interface.

## Licença

O código do DocOrganizer é distribuído sob a licença [MIT](LICENSE). O instalador contém componentes com licenças próprias; veja [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
