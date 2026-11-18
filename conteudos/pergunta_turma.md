---
id: S02-pergunta-turma-bloco-c
titulo: Pergunta do bloco C para o debate
bloco: C
autor: 56356
fontes: [S02·d16, S02·d27]
---
## Pergunta
Porque é que vetores normalizados permitem usar a distância euclidiana? [S02·d27]

## Resposta
Com ‖a‖ = ‖b‖ = 1:

‖a − b‖² = ‖a‖² + ‖b‖² − 2·a·b = 2 − 2·cos(a, b)

A distância euclidiana ao quadrado é uma função decrescente do cosseno. Logo, ordenar
por menor distância é o mesmo que ordenar por maior cosseno, e os k vizinhos são
exatamente os mesmos [S02·d16]. Por isso, um índice L2 (ex.: `faiss.IndexFlatL2`) dá os
mesmos resultados que um índice de produto interno, desde que os vetores estejam
normalizados.

## Para lançar o debate
- E se só a consulta estiver normalizada e os documentos não? (A identidade falha:
  documentos com norma grande ficam «longe» mesmo na mesma direção.)
- Verificação numérica em `exemplo_resolvido/bloco_c.py`, secção 1: top-10 igual com
  vetores normalizados, diferente quando cada vetor é escalado por um fator entre 0,5 e 3.
