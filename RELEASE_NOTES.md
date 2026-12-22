# Docorganizer 3.0.2 RC4 (candidata)

- Mover aprovados: confirma todos os PDFs verdes aprovados, sem depender da seleção atual. Mover seleção: permite apenas aprovados ou editados explicitamente selecionados; nenhum PDF pendente não editado é incluído. Confirmação exibe os caminhos antes de movimentar e cancelar mantém o rascunho.
- Desinstalação pelo arquivo nativo na pasta instalada e por atalho de nome legível, sem opção no menu da aplicação.

# Docorganizer 3.0.2 RC3 (candidata)

- Identidade visual: nome Docorganizer dentro da folha, acima da faixa de leitura. Os ícones maiores incluem a marca; os três formatos pequenos preservam o símbolo legível. Não modifica o motor nem as regras da RC2.

# Docorganizer 3.0.2 RC2 (candidata)

- Lotes aprovados durante a leitura podem ser confirmados e movidos em sequência no próprio trabalhador de análise, em limites de documento; preserva as escolhas e os caminhos já movimentados até o resultado final.
- Ao cancelar a leitura, os itens concluídos continuam disponíveis para revisão e movimentação seletiva. Exportar plano completo e restaurar movimentos durante a análise permanecem bloqueados.

# Docorganizer 3.0.2 RC1 (candidata)

- Opção Desinstalar programa no menu; bloqueada durante operações, com confirmação de saída e abertura do desinstalador original do Windows.
- Revisão progressiva: PDFs prontos aparecem e podem ser conferidos e aprovados antes do fim da análise. Movimentar, desfazer movimentos e exportar ficam bloqueados até a análise completa. A prévia interna de imagens aguarda a conclusão; o PDF original pode ser aberto no leitor do sistema.
- A versão Debug e as regras de classificação não mudam.
- A validação da instalação e desinstalação no Windows é necessária antes de publicar uma nova versão estável.

# Docorganizer 3.0.1

- Nome e ícone atualizados na interface e na distribuição Windows x64.
- Instalador em português, com OCR local em português e inglês.
- Remoção de arquivos obsoletos e de uma dependência opcional do pacote.

# DocOrganizer 3.0.0

- Revisão por documento, com prévia da evidência, sugestões de título e destino e exportação de plano.
- Movimentação dos PDFs aprovados e selecionados após confirmação, com restauração da última sessão da pasta.
- Leitura progressiva com suporte a diplomas, certificados e páginas digitalizadas.

Os manuais da [v1](docs/historico/README-v1.md) e da [v2](docs/historico/README-v2.md) descrevem o comportamento das versões anteriores.

# DocOrganizer 2.0.0

Nova implementação focada na organização offline de PDFs por matéria ou categoria.

- Lê texto nativo de PDFs e aplica OCR local em português e inglês a páginas escaneadas.
- Usa nomes de pastas existentes e exemplos já organizados para sugerir destinos, com alternativa e evidências.
- Permite revisar sugestões, corrigir pastas, criar novas categorias e ajustar nomes antes de mover.
- Exige confirmação final para executar o plano; itens pendentes permanecem no local original.
- Evita sobrescrita, identifica duplicados idênticos e guarda histórico para desfazer a última sessão.
- Inclui instalador Windows com OCR local.

O instalador não é assinado digitalmente. A versão 2 não importa o histórico de desfazer da versão 1.3. Sugestões incertas precisam de revisão humana.

# DocOrganizer 2.1.0

Não publicada.

# DocOrganizer 2.2.0

- Leitura adaptativa de PDFs: até 16 páginas, incluindo início, capítulos do sumário navegável e amostras posteriores.
- OCR local seletivo em até três páginas com pouco texto por documento.
- Sugestões explicáveis por página e diagnóstico CSV somente de leitura com `adaptive_analysis.py`.
- Metadados de título genéricos ou suspeitos deixam de propor nomes automaticamente.
- Classificação adaptativa permanece pendente quando o classificador anterior não encontra evidência forte; não há movimentação automática baseada apenas na nova pontuação.
- O diagnóstico ainda exige conferência humana para calibrar as regras antes de considerar suas classificações seguras para movimentação.
