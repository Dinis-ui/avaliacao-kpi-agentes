---
id: S02-bases-vetoriais
titulo: Bases vetoriais — FAISS, Chroma, Qdrant e pgvector; filtros, atualização e apagamento
bloco: C
autor: 56356
fontes: [S02·d23, S02·d24, Regulamento (UE) 2016/679, art. 17.º]
conceitos_relacionados: [HNSW, metadados, filtros, RGPD, text-to-SQL]
---
## Definição (2–3 frases)
Uma biblioteca de índices (FAISS) só pesquisa vetores; uma base vetorial (Chroma, Qdrant, pgvector) também guarda os metadados, persiste os dados e filtra por eles [S02·d23, S02·d24]. A escolha depende de precisar de persistência, de filtros, de escalar ou de ter os vetores junto aos dados relacionais [S02·d24].

## Fórmula ou algoritmo
| Solução | Tipo | Pontos fortes [S02·d24] |
|---|---|---|
| FAISS | Biblioteca | Muito rápida; sem persistência nem filtros simples |
| Chroma | Base embutida | Simples para protótipos; metadados e filtros |
| Qdrant | Servidor | Filtros ricos, pesquisa híbrida, quantização, escalável |
| pgvector | Extensão PostgreSQL | Vetores junto aos dados relacionais; SQL e filtros |

Operações que uma base vetorial dá e o FAISS não:
- **Filtros de payload** na própria pesquisa (ex.: `db_id = 'financial'`), em vez de filtrar depois e ficar com menos de k resultados.
- **Atualização**: substituir o chunk de um documento que mudou (upsert pelo mesmo id).
- **Apagamento**: remover todos os chunks de um documento. Necessário para o direito ao apagamento do RGPD (art. 17.º); no FAISS, os metadados ficam numa lista paralela [S02·d23] e apagar obriga a manter os ids à mão ou a reconstruir.

## Exemplo resolvido (refeito em Python, com o código)
Qdrant embutido (sem servidor nem Docker), como em `src/index.py`:

```python
from qdrant_client import QdrantClient, models as qm
cli = QdrantClient(path="data/index/qdrant")
cli.create_collection("esquema", vectors_config=qm.VectorParams(size=768, distance=qm.Distance.COSINE))
cli.upsert("esquema", points=[qm.PointStruct(id=i, vector=E[i].tolist(), payload=chunks[i]) for i in range(len(E))])
filtro = qm.Filter(must=[qm.FieldCondition(key="db_id", match=qm.MatchValue(value="financial"))])
res = cli.query_points("esquema", query=q.tolist(), limit=20, query_filter=filtro).points
# apagamento RGPD de um documento
cli.delete("esquema", points_selector=qm.FilterSelector(filter=qm.Filter(must=[
    qm.FieldCondition(key="doc_id", match=qm.MatchValue(value="financial/district.A3"))])))
```
O teste `test_apagar_rgpd` confirma que o chunk apagado deixa de ser recuperado.

## Quando usar / quando não usar
- FAISS: experiências e medições (a curva de ef_search), sem persistência.
- Chroma: protótipo rápido com metadados.
- Qdrant: filtros ricos e produção; no servidor da UC, em modo embutido (sem Docker).
- pgvector: quando os dados já estão em PostgreSQL e se quer juntar a pesquisa vetorial ao SQL. No servidor da UC não há PostgreSQL nem sudo, por isso não o uso.

## Erro típico
Filtrar depois da pesquisa: pedir k = 5 e só então tirar os resultados de outras bases deixa às vezes 1 ou 2 resultados. O filtro tem de entrar na pesquisa. Outro erro: apagar o documento original e esquecer os chunks e os vetores no índice, que continuam a ser recuperados e citados.

## Ligação ao meu projeto
O BI-Copilot pergunta sempre sobre uma base conhecida, por isso filtro por `db_id` dentro do Qdrant. `run_eval.py --sem-filtro` mede quanto se perde sem o filtro. pgvector seria a escolha natural para um BI-Copilot em produção (o guia sugere-o), mas no servidor não há PostgreSQL; registo-o como trabalho futuro.

## Pergunta tipo exame + resposta
**Um utilizador pede, ao abrigo do RGPD, que os seus dados sejam apagados. O que tem de acontecer num sistema RAG?** Apagar o documento original e também todos os seus chunks e vetores no índice, identificando-os pelo `doc_id` nos metadados. Numa base vetorial faz-se com um apagamento por filtro; com FAISS puro é preciso manter o mapeamento de ids ou reconstruir o índice. Depois, confirmar que nenhuma consulta o recupera [S02·d23, S02·d24].
