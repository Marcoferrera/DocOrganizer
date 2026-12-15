# Docorganizer Debug e demonstração do OCR

## Baixar e abrir no Windows

1. Obtenha o pacote portátil **Docorganizer-Debug-Windows.zip** com o mantenedor.
2. Clique com o botão direito no ZIP e escolha **Extrair tudo**.
3. Abra **Abrir-Debug.cmd** e selecione sua pasta de PDFs. O resultado aparece em **relatorios** na pasta extraída.

O ZIP já inclui o Python e o OCR.

## Rodar a partir do código

Arraste uma pasta de PDFs para `Abrir-Docorganizer-Debug.cmd`. O relatório JSON fica em `dist/debug`. Esta edição roda a partir do código e usa o mesmo Python já configurado no PC. Em outra máquina, instale as dependências de `requirements-v2.txt` e o Tesseract com português e inglês.

Pelo PowerShell, na pasta do projeto:

```powershell
python debug_ocr.py "C:\caminho\PDFs"
```

Use `--scope inbox` para só analisar PDFs soltos ou `--scope audit` para analisar só subpastas. O padrão inclui ambos. Use `--output` para escolher um JSON novo fora da pasta analisada.

O diagnóstico faz duas passagens com o mesmo leitor e as mesmas regras da versão estável. Ele ignora rascunhos históricos para isolar o efeito do OCR. Registra tempo, páginas examinadas, páginas em que o OCR terminou, títulos e destinos sugeridos, falhas de leitura e a origem do título. Os IDs numéricos permitem comparar as duas passagens do mesmo relatório. O arquivo omite conteúdo, nomes, caminhos e hashes dos PDFs. Os documentos só são lidos. Os relatórios padrão ficam em uma pasta ignorada pelo Git.

Compare primeiro a contagem de documentos com texto legível. Depois confira se o OCR também aumentou a quantidade de títulos ou destinos sugeridos. Essas contagens medem cobertura. Para medir acerto, compare cada sugestão com um título e destino revisados por uma pessoa. A segunda passagem pode se beneficiar do cache de disco.

## Fala de 45 segundos

> O Docorganizer ajuda a organizar uma pasta de PDFs. Primeiro tenta ler o texto que já existe no arquivo. Se uma página tem pouco texto, o programa pode renderizar a página como uma imagem e usar o Tesseract para reconhecer as letras. Isso é OCR, reconhecimento óptico de caracteres. O Tesseract pode usar uma rede neural treinada para essa tarefa específica. O Docorganizer não usa IA generativa nem serviços na nuvem. Depois da leitura, o programa usa regras, palavras-chave e semelhança com pastas existentes para sugerir um nome e um destino. Eu consigo conferir a evidência e escolher quais arquivos mover.

## Demonstração em três minutos

1. Prepare um PDF com texto selecionável e um PDF digitalizado, de preferência sem dados pessoais.
2. Rode o diagnóstico. Mostre quantos PDFs ficaram legíveis com o OCR desligado e ligado, e o tempo de cada passagem.
3. Abra os mesmos arquivos no Docorganizer. Mostre a origem do título e a sugestão de pasta. Explique que a escolha fica com o usuário e que é possível desfazer o último lote confirmado da pasta.

**Termos para a apresentação**. OCR descreve a tarefa de converter imagem de texto em caracteres. LSTM é uma arquitetura de rede neural que o Tesseract oferece para reconhecimento. IA generativa é outra categoria de tecnologia. A formulação precisa para o projeto é **OCR local e classificação por regras, sem IA generativa**.

[Manual oficial do Tesseract](https://tesseract-ocr.github.io/tessdoc/Home.html)
