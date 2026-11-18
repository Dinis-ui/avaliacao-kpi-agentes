---
id: S02-negativos-dificeis
titulo: Negativos difíceis
bloco: C
autor: 56356
fontes: [S02·d16, S02·d17]
conceitos_relacionados: [InfoNCE, bi-encoder, temperatura, reranking]
---
## Definição (2–3 frases)
Um negativo difícil é uma passagem parecida com a pergunta mas que não a responde [S02·d17]. No InfoNCE, os negativos fáceis (passagens claramente diferentes) quase não contribuem para a perda; são os difíceis que produzem gradiente e ensinam o modelo a distinguir casos próximos [S02·d17].

## Fórmula ou algoritmo
Para a consulta qᵢ, com Pᵢⱼ = softmax(sim(qᵢ,pⱼ)/τ):
- ∂ℒᵢ/∂zᵢⱼ = Pᵢⱼ − 1[j = i] (derivada da entropia cruzada; dedução minha a partir de [S02·d16]).
- Um negativo com semelhança próxima da do positivo tem Pᵢⱼ grande, logo gradiente grande.

## Exemplo resolvido (refeito em Python, com o código)
q₃ tem positivo a 0,6 e negativo difícil a 0,5; a perda é 0,318 contra 0,008 de q₁ [S02·d17].

```python
P, perdas = infonce(S, tau=0.1)       # ver S02-bi-encoder-infonce
G = P - np.eye(3)
print(G[2, 1], G[0, 1])               # 0.268 vs 0.0067: ~40x mais empurrão
```
Alargamento: subir o negativo de q₃ de 0,5 para 0,59 faz a perda passar de 0,318 para 0,648 (o positivo deixa de se distinguir).

## Quando usar / quando não usar
- Usar (ao treinar ou afinar um modelo de embeddings): minerar negativos difíceis com o próprio índice, por exemplo o top-10 que não é relevante.
- Cuidado: um «negativo difícil» pode ser, na verdade, um positivo não anotado. Treinar contra ele estraga o modelo.

## Erro típico
Juntar ao lote só negativos aleatórios. A perda desce depressa, mas o modelo não aprende a separar casos parecidos, que são precisamente os que aparecem na recuperação.

## Ligação ao meu projeto
No esquema do BIRD os negativos difíceis são naturais: `trans.amount` e `loan.amount`, ou `client.district_id` e `account.district_id`. Não treino o modelo, mas o conjunto de teste mostra estas confusões nas perguntas multi-hop (ver `results/detalhe_*.jsonl`).

## Pergunta tipo exame + resposta
**Porque é que um lote só com negativos aleatórios treina mal um bi-encoder?** Porque os negativos aleatórios ficam com probabilidade quase nula no softmax e geram gradiente quase nulo. A perda fica baixa sem o modelo aprender a separar as passagens parecidas mas erradas, que são as que confundem a recuperação [S02·d17].
