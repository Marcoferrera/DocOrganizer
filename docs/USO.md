# Guia de uso

## Antes de começar

Para uso comum no Windows x64, abra a [release estável 3.0.1](https://github.com/Marcoferrera/DocOrganizer/releases/tag/v3.0.1) e, em **Assets**, baixe `Docorganizer-3.0.1-Setup.exe`. Execute o instalador e abra **Docorganizer** pelo menu Iniciar. O ZIP Debug serve só para diagnóstico de OCR. A 3.0.2 RC4 é uma candidata; a revisão progressiva e o atalho de desinstalação descritos abaixo ainda não fazem parte da 3.0.1.

Na primeira revisão, trabalhe com cópias de alguns PDFs em uma pasta de teste.

## Uso

1. Abra o aplicativo, selecione a pasta e escolha **Pasta inteira**, **PDFs soltos** ou **Só subpastas**. O primeiro modo inclui os PDFs na raiz e nas subpastas.
2. Clique em **Analisar PDFs**. O leitor procura um título e um tema página por página. Ele para ao encontrar ambos ou ao chegar ao fim. Documentos longos sem pistas e digitalizações podem levar mais tempo. A partir da 3.0.2 RC2, os PDFs concluídos aparecem enquanto os outros são lidos. Você pode conferir, editar e aprovar esses itens. A prévia interna da página aguarda o fim (o PDF original pode ser aberto no leitor externo). Selecione somente PDFs aprovados e confirme os caminhos para movê-los enquanto a análise continua. O lote aguarda o limite do PDF em leitura, antes de prosseguir. Não é possível restaurar movimentos, exportar ou trocar a origem durante a análise. Se cancelar, os itens e rascunhos já exibidos permanecem, e os aprovados podem ser movidos. A exportação do plano completo exige nova análise concluída.
3. Selecione um documento, confira a justificativa e use **Ver página** para olhar a página do título. Quando a fonte é um metadado, a prévia mostra a primeira página. **Abrir PDF** usa o leitor do sistema.
4. O nome original é o padrão. Use **Usar título encontrado** se concordar ou digite outro nome. Escolha uma pasta existente ou escreva uma sugestão nova. Para subpastas, use uma barra, como em Faculdade/Matemática.
5. **Editado** em amarelo indica um ajuste ainda sem aprovação. **Aprovar e avançar** marca o item em verde. **Manter** marca em azul. O verde-claro indica que a pasta sugerida já corresponde à atual. O roxo indica uma movimentação concluída.
6. Em **Aprovados**, selecione um arquivo, use Ctrl para escolher vários, Shift para um intervalo ou Ctrl+A para os visíveis. **Mover seleção** exibe os caminhos antes de confirmar. Os demais PDFs ficam na fila. Se o nome já estiver ocupado, o original é preservado.
7. **Desfazer revisão** (Ctrl+Z) recupera a decisão anterior. **Desfazer movimento** apresenta a última sessão compatível com a pasta para restaurar os arquivos. Confira a lista antes de confirmar.
8. **Salvar plano** exporta os aprovados e mantidos de todos os filtros para HTML ou JSON. A exportação deixa os documentos no lugar. Os caminhos são privados.

No menu superior esquerdo, **Sobre** e **Licenças** abrem as informações e os avisos de terceiros. Para certificados digitalizados, ative o OCR. Confira o título proposto e clique em **Usar título encontrado** para substituir o nome na revisão.

## Desinstalação

Aguarde terminar qualquer análise ou movimentação, salve o plano se precisar e feche o Docorganizer. Para uma edição instalada, abra **Configurações do Windows > Aplicativos instalados**, procure **Docorganizer** e escolha **Desinstalar**.

Na **3.0.2 RC4**, também é possível abrir a pasta de instalação no Explorador (por padrão, `%LOCALAPPDATA%\Programs\DocOrganizer2`) e dar dois cliques em **Desinstalar Docorganizer**. O atalho abre o desinstalador nativo registrado (`unins000.exe` em uma instalação nova).

A desinstalação não desfaz movimentos de PDFs. Se quiser restaurar um lote, faça isso dentro do app antes de removê-lo. A execução pelo código e o Debug portátil não usam este instalador. [Voltar ao guia inicial](../README.md).
