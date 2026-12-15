# Guia de avaliação técnica · Technical evaluation guide

## Português

**O núcleo do projeto** é o fluxo que transforma evidências de leitura em propostas revisáveis e aplica movimentos confirmados com histórico de restauração. O Tesseract faz o reconhecimento de caracteres. O Docorganizer decide quais sugestões oferecer com regras e exemplos de pastas.

**Tarefa candidata para avaliação assistida.** Salvar e retomar uma revisão interrompida. Hoje as escolhas da revisão ficam em memória, enquanto o histórico de movimentação já é persistido. A tarefa é salvar nome, destino e status de cada proposta e restaurar essas escolhas quando a mesma pasta for aberta.

**Critérios de aceitação**

- Fechar e reabrir a mesma pasta restaura as escolhas de revisão para PDFs inalterados.
- PDFs substituídos, removidos ou alterados são sinalizados para conferência.
- Retomar uma sessão mantém os PDFs no lugar até uma confirmação explícita.
- Testes usam PDFs sintéticos e verificam que a operação de retomar preserva os bytes dos originais.

Para reproduzir o comportamento atual, siga o [README](../README.md) e execute os testes do [guia de contribuição](../CONTRIBUTING.md). A tarefa acima é uma proposta. A aprovação da candidatura depende da plataforma avaliadora.

## English

**Project core.** The application turns PDF reading evidence into reviewable proposals, then applies approved file moves with an undo history. Tesseract recognizes characters. Docorganizer suggests names and destinations using rules and examples from folders already present.

**Candidate task for a coding-assistant evaluation.** Save and resume an interrupted review. Review choices currently live in memory, while completed moves are persisted. The task is to persist the proposed filename, destination, and review status and restore them when the same folder is opened again.

**Acceptance criteria**

- Closing and reopening the same folder restores review decisions for unchanged PDFs.
- Replaced, removed, or modified PDFs are flagged for review.
- Resuming a session leaves PDFs in place until explicit confirmation.
- Tests use synthetic PDFs and verify the original bytes are preserved by resuming.

Follow the [English README](../README.en.md) to reproduce the current behavior and run tests. The candidate task is proposed work. Eligibility is determined by the evaluation platform.
