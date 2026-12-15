# Docorganizer

Português · [English](README.en.md)

**Organize PDFs no Windows.** O Docorganizer lê arquivos da pasta escolhida, sugere nomes e destinos e mostra a evidência para você revisar. Você decide quais PDFs mover.

## Comece aqui

- **Instalador Windows x64.** [Baixe o instalador 3.0.1](https://github.com/Marcoferrera/DocOrganizer/releases/download/v3.0.1/Docorganizer-3.0.1-Setup.exe). Para executar pelo código, siga o [guia de desenvolvimento](CONTRIBUTING.md).
- **Analisar.** Escolha uma pasta e clique em **Analisar PDFs**. O aplicativo lê texto nativo e pode usar OCR local em páginas digitalizadas.
- **Revisar e mover.** Confira os títulos e destinos, selecione os aprovados e confirme a lista. Para organizar em etapas, mova apenas a seleção atual.
- **Exportar ou desfazer.** Salve as decisões em HTML ou JSON. O histórico pode restaurar o último lote de movimentações da pasta.

[Guia de uso](docs/USO.md) · [Como funciona](docs/ARQUITETURA.md) · [Notas de versão](RELEASE_NOTES.md)

## Privacidade e escopo

O programa trabalha offline, sem conta e sem IA generativa. O Tesseract reconhece caracteres localmente. O aplicativo combina regras e pistas para sugerir pastas. As sugestões pedem revisão humana, especialmente com títulos ambíguos, digitalizações ruins ou arquivos protegidos. Esta versão trabalha com PDFs. A revisão em andamento fica em memória.

## Código e versões

- [Guia de avaliação técnica em português e inglês](docs/AVALIACAO.md)

- [Contribuir e compilar no Windows](CONTRIBUTING.md)
- [Debug experimental de OCR](https://github.com/Marcoferrera/DocOrganizer/blob/feat/debug-ocr/docs/DEBUG-OCR.md)
- [Documentação histórica da v1](docs/historico/README-v1.md) e [da v2](docs/historico/README-v2.md)

## Licença

O código atual está sob a [licença MIT](LICENSE). Veja os [avisos de terceiros](THIRD_PARTY_NOTICES.md) e o [aviso sobre código legado](LEGACY_AGPL_NOTICE.md).
