# Medição da classificação 2.2

Esta etapa mede a **decisão que a versão 2 realmente executaria**. O estado `SEGURA` do diagnóstico adaptativo não controla movimentos na versão 2.2 e não deve ser contado como auto-movimento.

Execute no ambiente com as dependências de `requirements-v2.txt` instaladas:

```powershell
python -m unittest discover -p "test*.py" -q
python baseline_v2.py "C:\caminho\PDF" "C:\caminho\baseline.json" --scope inbox
```

O comando analisa os PDFs sem mover, renomear ou apagar documentos. O relatório JSON contém nomes, caminhos relativos, evidências e avisos: **mantenha fora do repositório** e fora da pasta analisada. A saída deve ser um arquivo novo, para não sobrescrever um relatório anterior. Adicione `--ocr` para habilitar OCR local; registre esse parâmetro ao comparar medições.

Para medir acertos, crie fora do repositório um CSV revisado manualmente:

```csv
path,subject
Matematica aula.pdf,Matemática
Subpasta/outro.pdf,Ética e Cidadania
```

Execute com `--labels "C:\caminho\rotulos.csv"`. O resumo informa quantos documentos têm decisão `AUTO`, `REVIEW` ou `DEFER`, quantos `AUTO` receberam rótulo e quantos desses divergem do destino correto. Um PDF sem rótulo não entra na taxa de erros. Uma sugestão correta que exige revisão também não conta como `AUTO`.

Antes de calibrar limites, separe um grupo de documentos para calibração e outro para avaliação final, com PDFs representativos de livros longos, scans e documentos ambíguos. Não declare precisão de 99% apenas pelo número total de PDFs: o denominador relevante são os **auto-movimentos rotulados e conferidos**. Nenhum PDF pessoal ou rótulo deve ser publicado.
