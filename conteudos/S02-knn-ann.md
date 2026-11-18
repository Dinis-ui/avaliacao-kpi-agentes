---
id: S02-knn-ann
titulo: k vizinhos mais próximos, pesquisa exata e pesquisa aproximada (ANN)
bloco: C
autor: 56356
fontes: [S02·d20, S02·d21]
conceitos_relacionados: [HNSW, IVF, PQ, recall do índice]
---
## Definição (2–3 frases)
Recuperar é encontrar os k vetores mais parecidos com a pergunta (kNN, por exemplo k = 5 excertos) [S02·d20]. A pesquisa exata compara a consulta com todos os N vetores e custa O(N·d); a pesquisa aproximada (ANN) troca um pouco de exatidão por velocidade, com custos que crescem perto de O(log N) [S02·d20]. A exatidão de um índice ANN mede-se com o recall do índice: a fração dos vizinhos verdadeiros que ele devolve [S02·d21].

## Fórmula ou algoritmo
- Exata: custo N·d multiplicações por consulta [S02·d20].
- ANN: HNSW (grafo) ou IVF (partição em células) [S02·d20].
- Recall do índice@k = |vizinhos ANN ∩ vizinhos exatos| / k (mede-se contra a latência) [S02·d21].

## Exemplo resolvido (refeito em Python, com o código)
10⁶ × 768 ≈ 7,7×10⁸ operações por consulta; log₂(10⁶) ≈ 20 passos [S02·d20].

```python
import numpy as np
N, d = 10**6, 768
print(f"{N*d:.1e}")          # 7.7e+08
print(round(np.log2(N)))     # 20
```
Alargamento: no meu índice do esquema (centenas de vetores) a pesquisa exata leva menos de 1 ms por consulta (coluna `ms_exata` em `results/curva_ef_search_*.csv`). Para N pequeno, o ANN não compensa.

## Quando usar / quando não usar
- Exata: até dezenas de milhares de vetores, ou para medir a verdade quando se avalia um índice ANN.
- ANN: milhões de vetores ou latência apertada.

## Erro típico
Confundir o recall do índice (o ANN devolveu os mesmos vizinhos que a pesquisa exata?) com o recall@5 da recuperação (a resposta certa está nos 5 primeiros?). Um índice pode ter recall do índice = 1 e o sistema continuar a falhar, porque o modelo de embeddings pôs os vizinhos errados perto.

## Ligação ao meu projeto
O esquema das 3 bases do BIRD tem poucas centenas de chunks: pesquisa exata chega. Mesmo assim, meço a curva do HNSW no meu índice e num índice alargado a 50 000 vetores, para mostrar quando passa a compensar.

## Pergunta tipo exame + resposta
**Porque é que a pesquisa exata deixa de servir num milhão de vetores de dimensão 768?** Porque custa N·d ≈ 7,7×10⁸ multiplicações por consulta. Um índice ANN visita só uma parte da coleção (cerca de 20 passos num grafo de 10⁶ nós) e aceita perder alguns vizinhos verdadeiros em troca [S02·d20].
