# Conteúdos do bloco C — embeddings, índices vetoriais e bases vetoriais

Um ficheiro por conceito, no modelo da secção 3.4 do guia, prontos a indexar no RAG da turma.
Autor: 56356 (bloco C, P2 BI-Copilot).

| Ficheiro | Conceito | Fontes |
|---|---|---|
| S02-similaridade-cosseno.md | Norma, cosseno, produto interno, euclidiana | S02·d16, d23, d27 |
| S02-bi-encoder-infonce.md | Bi-encoder e perda InfoNCE | S02·d16, d17 |
| S02-negativos-dificeis.md | Negativos difíceis | S02·d16, d17 |
| S02-escolha-modelo-embeddings.md | Critérios de escolha e prefixos do E5 | S02·d18, d23, d26 |
| S02-knn-ann.md | kNN, pesquisa exata e ANN | S02·d20, d21 |
| S02-hnsw.md | HNSW, M, ef_construction, ef_search | S02·d20–23 |
| S02-ivf.md | IVF e nprobe | S02·d20, d22, d27 |
| S02-pq.md | Product Quantization e memória | S02·d20, d21 |
| S02-bases-vetoriais.md | FAISS, Chroma, Qdrant, pgvector; filtros e RGPD | S02·d23, d24 |
| S04-rag-estruturado-esquema.md | RAG estruturado (text-to-SQL) | Guia 2.3; BIRD |

## Numeração dos diapositivos

As citações usam a numeração do guia da aula invertida (decisão do estudante). O PDF
`Diapositivos_S02.pdf` distribuído na UC tem mais diapositivos de revisão, por isso os
números impressos no PDF são diferentes. Correspondência para o bloco C:

| Conteúdo | Citação (guia) | Diapositivo no PDF |
|---|---|---|
| Revisão: norma e cosseno | S02·d16 | d18 (revisão, só no PDF) |
| Bi-encoder e fórmula do InfoNCE | S02·d16 | d19 |
| Exemplo InfoNCE (0,992 / 0,008 / 0,318) | S02·d17 | d20 |
| Escolha do modelo e erro dos prefixos do E5 | S02·d18 | d21 |
| Revisão: kNN e complexidade; grafos e K-Means | S02·d20 | d23–24 (revisão, só no PDF) |
| HNSW, IVF e PQ | S02·d20 | d25 |
| Memória 30,7 GB → 0,96 GB | S02·d21 | d26 |
| Custo do IVF (11 000 comparações) | S02·d22 | d27 |
| Código FAISS | S02·d23 | d28 |
| FAISS vs. Chroma vs. Qdrant vs. pgvector | S02·d24 | d29 |
| Caso do RAG que «não encontrava nada» | S02·d26 | d31 |
| Questões tipo exame (euclidiana, IVF) | S02·d27 | d32 |

Os diapositivos de revisão que só existem no PDF citam-se pelo diapositivo do guia com o
mesmo conteúdo (ex.: a revisão do cosseno como S02·d16, onde o guia põe «cosseno = produto
interno»). Na S03 aplica-se a mesma regra (ex.: BM25 = S03·d3, reranking = S03·d7).

## Fontes externas aos diapositivos

O que não está nos diapositivos vem da literatura e está marcado no ficheiro:

- Malkov, Y. A., e Yashunin, D. A. (2018). Efficient and robust approximate nearest neighbor search using Hierarchical Navigable Small World graphs. *IEEE TPAMI*. (ef_construction)
- Jégou, H., Douze, M., e Schmid, C. (2011). Product quantization for nearest neighbor search. *IEEE TPAMI*.
- Oord, A. van den, Li, Y., e Vinyals, O. (2018). Representation learning with contrastive predictive coding. arXiv:1807.03748. (InfoNCE)
- Wang, L. et al. (2022). Text embeddings by weakly-supervised contrastive pre-training. arXiv:2212.03533. (E5 e prefixos)
- Chen, J. et al. (2024). BGE M3-Embedding. arXiv:2402.03216.
- Li, J. et al. (2023). Can LLM already serve as a database interface? A BIg bench for large-scale database grounded text-to-SQLs (BIRD). *NeurIPS*.
- Regulamento (UE) 2016/679 (RGPD), art. 17.º, direito ao apagamento.

Ainda por confirmar nas Notas do Orador da S02: o que o docente diz sobre ef_construction e
sobre o apagamento RGPD nas bases vetoriais.
