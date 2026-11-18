---
id: S02-hnsw
titulo: HNSW e os parâmetros M, ef_construction e ef_search
bloco: C
autor: 56356
fontes: [S02·d20, S02·d21, S02·d22, S02·d23, Malkov e Yashunin (2018)]
conceitos_relacionados: [pesquisa gulosa, ANN, recall do índice, IVF, Qdrant]
---
## Definição (2–3 frases)
O HNSW (Hierarchical Navigable Small World) é um grafo hierárquico navegável: cada nó é um vetor e cada aresta liga vizinhos próximos [S02·d20]. A pesquisa é gulosa, camada a camada: em cada passo salta para o vizinho mais perto do alvo e para quando nenhum vizinho melhora [S02·d20]. É rápido e muito exato, mas gasta memória, porque guarda os vetores completos e as ligações do grafo [S02·d20].

## Fórmula ou algoritmo
- **M**: número de ligações por nó. Mais M dá um grafo mais rico, mais recall e mais memória [S02·d20].
- **ef_construction**: tamanho da lista de candidatos ao construir o grafo; mais alto dá um grafo melhor e uma construção mais lenta (Malkov e Yashunin, 2018; não está nos diapositivos).
- **ef_search** (efSearch): tamanho da lista de candidatos na consulta; tem de ser ≥ k. Aumentar ef_search dá mais exatidão e mais latência [S02·d22].
- Valores de partida do guia: M = 32, ef_search = 64 [S02·d23].
- Memória ≈ N·d·4 bytes (vetores) + cerca de N·2M·4 bytes (ligações da camada 0, ids de 4 bytes no FAISS).

## Exemplo resolvido (refeito em Python, com o código)
O código do diapositivo [S02·d23], com a curva recall vs. ef_search que o guia pede:

```python
import faiss
idx = faiss.IndexHNSWFlat(d, 32, faiss.METRIC_INNER_PRODUCT)   # M = 32
idx.hnsw.efConstruction = 200
idx.add(E)                                                     # E normalizado
for ef in [32, 64, 128, 256]:
    idx.hnsw.efSearch = ef
    _, I = idx.search(Q, 10)
    recall = np.mean([len(set(I[i]) & set(V[i])) / 10 for i in range(len(Q))])  # V = vizinhos exatos
```
Em 100 000 vetores sintéticos (secção 6 de `exemplo_resolvido/bloco_c.py`): com M = 4 o recall@10 vai de 0,29 (ef = 16) a 0,87 (ef = 256); com M = 32 já é 0,96 em ef = 16 e chega a 1,00 em ef = 64. A curva do meu índice está em `results/curva_ef_search_*.png` (`eval/curva_ef.py`).

## Quando usar / quando não usar
- Usar: coleções grandes com consultas frequentes e RAM suficiente; é o índice por defeito do Qdrant, do Chroma e do pgvector.
- Não usar: quando a memória é o limite (10 M vetores de 768 dim. são 30,7 GB só de vetores [S02·d21]); aí usa-se IVF com PQ. Também não compensa para N pequeno, onde a pesquisa exata é instantânea.

## Erro típico
Afinar ef_search olhando só para a latência. Medir sempre o recall do índice contra a pesquisa exata [S02·d21]: com M baixo, um ef_search pequeno perde vizinhos sem dar erro (ótimo local da pesquisa gulosa [S02·d20]).

## Ligação ao meu projeto
O meu índice do esquema usa M = 32, ef_construction = 200 e ef_search = 64 (`config.yaml`). Com poucas centenas de chunks a curva fica quase plana em 1,0; a versão alargada a 50 000 vetores mostra a curva a sério. O Qdrant embutido que uso para os filtros faz pesquisa exata, por isso a curva é medida com FAISS sobre os mesmos vetores.

## Pergunta tipo exame + resposta
**Num HNSW com M = 32, o recall do índice é 0,93 com ef_search = 32. O que se faz para chegar a 0,99 e qual o preço?** Aumenta-se ef_search (64, depois 128): a pesquisa mantém mais candidatos e escapa a mais ótimos locais. O preço é a latência, que cresce mais ou menos em proporção com ef_search. Se não bastar, reconstrói-se com M ou ef_construction maiores, o que custa memória e tempo de construção [S02·d20, S02·d22].
