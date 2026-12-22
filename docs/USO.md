# Guia de uso

## Uso

1. Abra o aplicativo, selecione a pasta e escolha **Pasta inteira**, **PDFs soltos** ou **Só subpastas**. O primeiro modo inclui os PDFs na raiz e nas subpastas.
2. Clique em **Analisar PDFs**. O leitor procura um título e um tema página por página. Ele para ao encontrar ambos ou ao chegar ao fim. Documentos longos sem pistas e digitalizações podem levar mais tempo. A partir da 3.0.2 RC2, os PDFs concluídos aparecem enquanto os outros são lidos. Você pode conferir, editar e aprovar esses itens. A prévia interna da página aguarda o fim (o PDF original pode ser aberto no leitor externo). Use **Mover aprovados (n)** para conferir todos os aprovados, independentemente da linha selecionada, ou **Mover seleção (n)** para conferir exclusivamente os aprovados ou editados selecionados. Para um item editado, a confirmação do lote valida e autoriza a movimentação sem exigir uma aprovação separada. O lote aguarda o limite do PDF em leitura, antes de prosseguir. Não é possível restaurar movimentos, exportar ou trocar a origem durante a análise. Se cancelar, os itens e rascunhos já exibidos permanecem, e os aprovados podem ser movidos. A exportação do plano completo exige nova análise concluída.
3. Selecione um documento, confira a justificativa e use **Ver página** para olhar a página do título. Quando a fonte é um metadado, a prévia mostra a primeira página. **Abrir PDF** usa o leitor do sistema.
4. O nome original é o padrão. Use **Usar título encontrado** se concordar ou digite outro nome. Escolha uma pasta existente ou escreva uma sugestão nova. Para subpastas, use uma barra, como em Faculdade/Matemática.
5. **Editado** em amarelo indica um ajuste ainda sem aprovação. **Aprovar e avançar** marca o item em verde. **Manter** marca em azul. O verde-claro indica que a pasta sugerida já corresponde à atual. O roxo indica uma movimentação concluída.
6. **Mover aprovados (n)** exibe todos os PDFs marcados como Aprovado, mesmo se outra linha estiver selecionada. **Mover seleção (n)** exibe somente os aprovados ou editados selecionados (Ctrl para vários, Shift para um intervalo, Ctrl+A para os visíveis). O lote de editados passa pela mesma validação de nome e pasta e exige confirmação explícita. Os outros PDFs ficam na fila; nomes ocupados não são sobrescritos.
7. **Desfazer revisão** (Ctrl+Z) recupera a decisão anterior. **Desfazer movimento** apresenta a última sessão compatível com a pasta para restaurar os arquivos. Confira a lista antes de confirmar.
8. **Salvar plano** exporta os aprovados e mantidos de todos os filtros para HTML ou JSON. A exportação deixa os documentos no lugar. Os caminhos são privados.

No menu superior esquerdo, **Sobre** e **Licenças** abrem as informações e os avisos de terceiros. Para certificados digitalizados, ative o OCR. Confira o título proposto e clique em **Usar título encontrado** para substituir o nome na revisão.


## Desinstalação (3.0.2 RC4)

Aguarde qualquer análise ou movimentação terminar, salve o plano se necessário e feche o Docorganizer. No Explorador de Arquivos, abra a pasta de instalação (por padrão, `%LOCALAPPDATA%\Programs\DocOrganizer2`) e dê dois cliques em **Desinstalar Docorganizer**. O atalho abre o desinstalador nativo do Inno Setup (`unins000.exe` em uma instalação nova). Você também pode desinstalar por **Configurações do Windows > Aplicativos instalados**. A desinstalação não desfaz movimentos de PDFs. A execução pelo código e a edição Debug portátil não usam esse instalador.
