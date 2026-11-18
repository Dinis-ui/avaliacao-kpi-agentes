---
id: S02-escolha-modelo-embeddings
titulo: Escolher o modelo de embeddings e o erro dos prefixos do E5
bloco: C
autor: 56356
fontes: [S02·d18, S02·d23, S02·d26]
conceitos_relacionados: [bi-encoder, multilingual-e5, bge-m3, truncagem, conjunto de teste]
---
## Definição (2–3 frases)
O modelo de embeddings escolhe-se pela língua, pela dimensão e pelo desempenho no próprio conjunto de teste [S02·d18]. Para português europeu usam-se modelos multilingues como o multilingual-e5 ou o bge-m3, com dimensão entre 384 e 1024, que é um compromisso entre qualidade, memória e velocidade [S02·d18]. O leaderboard MTEB é um ponto de partida, mas a decisão final é no conjunto de teste [S02·d18].

## Fórmula ou algoritmo
Critérios [S02·d18]:
1. Língua dos documentos e das perguntas (multilingue para pt-PT).
2. Dimensão 384–1024: memória = N × d × 4 bytes (ver S02-pq).
3. Respeitar os prefixos do modelo: no E5, `query: ` nas perguntas e `passage: ` nos documentos [S02·d18, S02·d23].
4. Janela máxima de tokens: o e5-base aceita 512; acima disso o texto é truncado sem aviso [S02·d26, S02·d27].
5. Decidir com recall@5 no conjunto de teste.

## Exemplo resolvido (refeito em Python, com o código)
O caso do RAG que «não encontrava nada»: recall@5 de 0,31 com chunks truncados e sem `query:`, e 0,74 depois de limpar, cortar os chunks a 400 tokens e pôr os prefixos, sem mudar de modelo [S02·d26].

```python
from sentence_transformers import SentenceTransformer
m = SentenceTransformer("intfloat/multilingual-e5-base")
E = m.encode(["passage: " + c for c in chunks], normalize_embeddings=True)   # documentos
q = m.encode(["query: " + pergunta], normalize_embeddings=True)              # pergunta
```
No meu RAG a comparação está em `config.yaml` (variantes `e5_com_prefixos`, `e5_sem_prefixos`, `bge_m3`) e o resultado em `results/ablacao.md`. `src/index.py` também conta quantos chunks passam os 512 tokens do e5 (`chunks_truncados`).

## Quando usar / quando não usar
- multilingual-e5-base (768 dim., 512 tokens): bom ponto de partida, leve, corre em CPU.
- bge-m3 (1024 dim., até 8192 tokens): melhor para chunks longos, como tabelas com muitas colunas; no servidor da UC corre no Ollama, na GPU.
- Não usar um modelo só de inglês com documentos em português [S02·d18].

## Erro típico
Esquecer os prefixos do E5 ou usar um modelo só de inglês com documentos em português. Ambos baixam o recall sem qualquer erro visível [S02·d18].

## Ligação ao meu projeto
O esquema do BIRD está em inglês e as perguntas de gestão do BI-Copilot chegam em português, por isso preciso de um modelo multilingue que aproxime as duas línguas. As tabelas com muitas colunas (ex.: `district` tem 16) geram chunks longos: com o e5 parte desse texto perde-se por truncagem, com o bge-m3 não.

## Pergunta tipo exame + resposta
**Indexou-se com o E5 sem os prefixos `query:` e `passage:`. O que acontece?** O sistema corre normalmente, mas o recall desce, porque o modelo foi treinado a ver esses prefixos e os vetores ficam fora da distribuição que conhece. Só se deteta medindo o recall no conjunto de teste; foi uma das três causas do caso 0,31 → 0,74 [S02·d18, S02·d26].
