---
id: S02-pq
titulo: Product Quantization (PQ) e a memória de um índice
bloco: C
autor: 56356
fontes: [S02·d20, S02·d21, Jégou et al. (2011)]
conceitos_relacionados: [IVF, HNSW, K-Means, bases vetoriais]
---
## Definição (2–3 frases)
A Product Quantization divide cada vetor em m partes e, para cada parte, guarda só o índice do centróide mais próximo num pequeno dicionário treinado com K-Means [S02·d20]. Um vetor de 768 floats (3072 bytes) passa a ocupar 96 bytes [S02·d20]. As distâncias calculam-se de forma aproximada a partir dos centróides, o que custa algum recall.

## Fórmula ou algoritmo
- Memória sem compressão = N × d × 4 bytes [S02·d21].
- Memória com PQ = N × m × (bits/8) bytes; com m = 96 e 8 bits, 96 bytes por vetor [S02·d20, S02·d21].
- Fator de compressão = (d × 4) / m = 3072 / 96 = 32× [S02·d21].

## Exemplo resolvido (refeito em Python, com o código)
10 M vetores × 768 × 4 bytes = 30,7 GB; com PQ a 96 bytes, 0,96 GB; fator 32× [S02·d21].

```python
N, d = 10_000_000, 768
print(N * d * 4 / 1e9, N * 96 / 1e9, (d * 4) / 96)   # 30.72  0.96  32.0
import faiss
pq = faiss.IndexPQ(768, 96, 8); pq.train(X_treino)
assert pq.code_size == 96                            # confirmado no FAISS
```
Alargamento (secção 4 de `exemplo_resolvido/bloco_c.py`): com o bge-m3 (1024 dim.) os mesmos 10 M vetores ocupam 41,0 GB; o HNSW com M = 32 junta ainda cerca de 2,56 GB de ligações.

## Quando usar / quando não usar
- Usar: quando os vetores não cabem na RAM (o limite por aluno no servidor da UC é 4 GB). Normalmente com IVF (IVF-PQ) e com um reranking exato dos melhores candidatos.
- Não usar: em coleções que cabem na memória, onde só se perde recall sem ganhar nada.

## Erro típico
Medir só a memória ganha e não o recall perdido. O recall do índice com PQ tem de ser medido contra a pesquisa exata, como em qualquer ANN [S02·d21]. Outro erro: treinar o PQ com poucos vetores (o FAISS avisa a partir de menos de ~39 vetores por centróide).

## Ligação ao meu projeto
O índice do esquema do BI-Copilot ocupa menos de 2 MB, logo não precisa de PQ. Se o projeto indexasse os valores de todas as colunas do BIRD, a conta N × 768 × 4 diria logo se cabe nos 4 GB do servidor.

## Pergunta tipo exame + resposta
**Quanto ocupa um índice de 10 milhões de vetores de dimensão 768 em float32, e com PQ de 96 bytes?** 10⁷ × 768 × 4 = 3,07×10¹⁰ bytes = 30,7 GB; com PQ, 10⁷ × 96 = 0,96 GB, 32 vezes menos [S02·d21].
