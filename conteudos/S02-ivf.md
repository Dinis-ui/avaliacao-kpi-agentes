---
id: S02-ivf
titulo: IVF (índice de ficheiros invertidos) e o parâmetro nprobe
bloco: C
autor: 56356
fontes: [S02·d20, S02·d22, S02·d27]
conceitos_relacionados: [K-Means, ANN, PQ, HNSW]
---
## Definição (2–3 frases)
O IVF agrupa os vetores com K-Means em n_list células e, na consulta, procura só nas nprobe células cujos centróides estão mais perto da consulta [S02·d20]. Em vez de comparar com todos os N vetores, compara com os centróides e com os vetores dessas poucas células [S02·d22]. O preço: se o vizinho verdadeiro estiver numa célula não visitada, perde-se [S02·d22].

## Fórmula ou algoritmo
- Comparações ≈ n_list (centróides) + nprobe · N / n_list (vetores nas células visitadas) [S02·d22].
- Fração da coleção visitada ≈ nprobe / n_list.
- Com nprobe fixo, o custo é mínimo em n_list = √(nprobe·N) (derivada igual a zero; dedução minha).

## Exemplo resolvido (refeito em Python, com o código)
10⁶ vetores em 1000 células de ~1000; com nprobe = 10 fazem-se 1000 + 10 000 = 11 000 comparações, cerca de 90× menos do que a pesquisa exata [S02·d22].

```python
def comparacoes_ivf(N, n_list, nprobe):
    return n_list + nprobe * N / n_list
c = comparacoes_ivf(10**6, 1000, 10)
print(c, 10**6 / c)          # 11000.0  90.9
```
Alargamento (secção 5 de `exemplo_resolvido/bloco_c.py`): com FAISS em 100 000 vetores agrupados e 316 células, o recall do índice@10 é 0,85 com nprobe = 1, 0,98 com nprobe = 2 e 1,00 a partir de nprobe = 5.

## Quando usar / quando não usar
- Usar: coleções muito grandes, sobretudo combinado com PQ (IVF-PQ), quando a RAM não chega para o HNSW.
- Não usar: coleções pequenas ou que mudam muito; o K-Means tem de ser treinado e as células desequilibram-se com dados novos.

## Erro típico
Pôr nprobe = 1 para ganhar velocidade sem medir o recall: as consultas que caem perto da fronteira entre células perdem os vizinhos que estão do outro lado.

## Ligação ao meu projeto
O esquema do BI-Copilot é pequeno de mais para o IVF (teria células com 2 ou 3 vetores). Passaria a fazer sentido se indexasse os valores de todas as colunas de texto do BIRD (milhões de valores), para encontrar «Praha» ou «gold» citados na pergunta.

## Pergunta tipo exame + resposta
**Com 2000 células e nprobe = 20, que fração da coleção é comparada?** [S02·d27] 20/2000 = 1% dos vetores, mais as comparações com os 2000 centróides. Num milhão de vetores: 10 000 vetores + 2000 centróides = 12 000 comparações.
