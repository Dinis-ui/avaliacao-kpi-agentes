---
id: S04-rag-estruturado-esquema
titulo: RAG estruturado sobre o esquema (text-to-SQL)
bloco: C
autor: 56356
fontes: [Guia da aula invertida, secção 2.3, Li et al. (2023), BIRD, S02·d8, S03·d19]
conceitos_relacionados: [bases vetoriais, embeddings, recall@5, RAG agêntico multiagente]
---
## Definição (2–3 frases)
Num RAG estruturado o corpus não são textos mas o esquema e os valores de uma base de dados relacional; recupera-se o que é preciso e gera-se SQL (Guia, secção 2.3). Em vez de enviar o esquema inteiro ao LLM, um índice vetorial escolhe as tabelas relevantes para a pergunta e só essas entram no prompt do escritor de SQL. A arquitetura é a mesma do RAG das semanas 2 e 3: indexação offline e consulta online [S02·d8].

## Fórmula ou algoritmo
1. Offline: ler o esquema (DDL, descrições, 3 linhas de exemplo, valores das colunas categóricas).
2. Chunking: um chunk por tabela e um por coluna categórica.
3. Embeddings normalizados + índice com filtro por base.
4. Online: pergunta → top-20 chunks → agregar por tabela → top-5 tabelas → prompt → SQL → validar (só SELECT) → executar só de leitura.
5. Métrica de recuperação: Recall@5 das tabelas que o SQL de referência usa [S03·d19]; métrica final: execution accuracy (EX), em que o resultado do SQL gerado tem de ser igual ao do SQL de referência (Li et al., 2023).

## Exemplo resolvido (refeito em Python, com o código)
```python
rec = Recuperador(cfg, "e5_com_prefixos")
r = rec("How many accounts in Prague have a loan?", db_id="financial")
print(r.tabelas)                    # ex.: ['financial.district', 'financial.loan', 'financial.account', ...]
recall5 = len({"financial.account", "financial.loan", "financial.district"} & set(r.tabelas)) / 3
```
A tabela completa (3 variantes de embeddings, com e sem filtro) sai de `python eval/run_eval.py`.

## Quando usar / quando não usar
- Usar: esquemas grandes (dezenas ou centenas de tabelas), em que o esquema inteiro não cabe ou distrai o modelo.
- Não usar: esquemas pequenos (as bases do BIRD dev têm até ~13 tabelas), em que mandar tudo pode dar a mesma EX; medir antes de decidir.

## Erro típico
Avaliar só a EX final. Se o SQL falha, não se sabe se foi a recuperação (faltou a tabela) ou a geração (o SQL estava mal escrito). Por isso meço o Recall@5 das tabelas à parte da EX, como se faz com a recuperação e a geração num RAG de texto [S03·d18].

## Ligação ao meu projeto
É o núcleo do agente de esquema do BI-Copilot (P2). Neste RAG mínimo é uma passagem, sem ciclo de correção; no Checkpoint 2 evolui para o grafo multiagente do projeto (planeador → esquema → escritor de SQL → executor com correção → explicador).

## Pergunta tipo exame + resposta
**Num text-to-SQL com recuperação de esquema, a EX é 0,40 e o Recall@5 das tabelas é 0,95. Onde está o problema?** Na geração: as tabelas certas chegam ao prompt em 95% dos casos, mas o SQL sai mal. Melhorar a recuperação quase não ajuda; ajudam um ciclo de correção com o erro do executor, exemplos no prompt ou valores das colunas categóricas no contexto.
