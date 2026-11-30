# Revisão privada do baseline v2

Use um relatório privado produzido por `baseline_v2.py`. As contagens de propostas descrevem decisões, não acertos.

Revise manualmente cada proposta `AUTO` em um CSV **fora do repositório** com as colunas `path,subject`. Use o caminho relativo exato do relatório e o assunto correto conferido no PDF. Inclua na revisão livros longos, scans e casos ambíguos; registre separadamente os critérios de seleção e a divisão entre calibração e avaliação final.

Para medir os rótulos sobre o relatório já gerado, sem reanalisar ou mover arquivos:

```powershell
python review_baseline.py "C:\caminho\baseline.json" "C:\caminho\rotulos.csv"
```

A saída contém somente contagens agregadas. `auto_error_rate` usa como denominador `auto_reviewed`; se `auto_pending` for maior que zero, a revisão está incompleta. Não use uma taxa parcial como estimativa do conjunto inteiro. Não publique o relatório, o CSV, caminhos, nomes de arquivos, trechos ou evidências privadas.
