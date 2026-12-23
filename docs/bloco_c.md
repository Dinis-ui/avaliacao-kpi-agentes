# Bloco C (aula invertida S02–S03): RAG estruturado sobre o esquema BIRD

Aula invertida de RAG (S02–S03), **bloco C: embeddings, índices vetoriais e bases vetoriais**.
Projeto P2 BI-Copilot. Pergunta de gestão → top-5 tabelas do esquema → SQL → resultado.

Lugar no mapa de tipos de RAG: **RAG estruturado (text-to-SQL)**, numa passagem. O que falta
para ser agêntico: um ciclo executor → escritor de SQL que corrige com a mensagem de erro, e
um planeador que decide se precisa de recuperar (o grafo multiagente do Checkpoint 2).

## Correr no servidor da UC (VPN + `ssh aNNNNN@10.2.0.102`)

```bash
cd rag-56356-bi-copilot && uv venv -p 3.12 && source .venv/bin/activate
uv pip install torch --index-url https://download.pytorch.org/whl/cpu
uv pip install -r requirements.txt
python -m src.cli preparar          # esquema BIRD -> chunks.jsonl + eval/testset.jsonl
python -m src.cli indexar           # 3 variantes de embeddings -> Qdrant embutido
python eval/run_eval.py --sem-filtro                    # tabela de ablação (recuperação)
python eval/curva_ef.py                                 # curva recall vs. ef_search
python eval/run_eval.py --ex --variantes e5_com_prefixos bge_m3   # + execution accuracy
python -m src.cli perguntar "How many accounts in Prague have a loan?" --db financial
```

As corridas longas (`indexar`, `--ex`) fazem-se dentro do `tmux`, no horário de
`/srv/meic-ia/HORARIO.txt`. Testes sem rede nem Ollama: `pytest -q` (25 testes).

### BIRD no servidor (uma vez)
As bases do BIRD dev vêm comprimidas em `/srv/meic-ia/dados/bird/dev_20240627/dev_databases.zip`.
Extraem-se só as 3 bases usadas para `~/bird_dev` (o `config.yaml` já aponta para lá):

```bash
mkdir -p ~/bird_dev && ln -s /srv/meic-ia/dados/bird/dev_20240627/dev.json ~/bird_dev/dev.json
python - <<'PY'
import zipfile, os
z = zipfile.ZipFile('/srv/meic-ia/dados/bird/dev_20240627/dev_databases.zip')
bases = ('financial', 'debit_card_specializing', 'student_club')
ms = [m for m in z.namelist() if '__MACOSX' not in m and any('/' + b + '/' in '/' + m for b in bases)]
z.extractall(os.path.expanduser('~/bird_dev'), ms)
PY
```

### Notas do ambiente
- **Ollama**: `$OLLAMA_HOST` (o guia diz `127.0.0.1:11435`; se não responder, `export OLLAMA_HOST=http://127.0.0.1:11434`). Modelos: `qwen3:8b` (SQL, temperatura 0, seed 42) e `bge-m3` (embeddings).
- **multilingual-e5-base** corre em CPU com sentence-transformers e descarrega ~1,1 GB do Hugging Face na 1.ª vez. Se o servidor não tiver acesso ao Hugging Face, as variantes e5 falham com um aviso e fica só `python -m src.cli indexar bge_m3`.
- **Memória**: o maior consumo é o e5 em CPU (~1,5 GB); cabe nos 4 GB por aluno.
- **Dados**: o BIRD é lido em `$MEIC_DADOS`, em modo só de leitura (`mode=ro&immutable=1`); nada é copiado para a home.

## O que faz cada fase

| Fase | Escolha | Ficheiro | Fonte |
|---|---|---|---|
| Corpus | Esquema de 3 bases de negócio do BIRD dev: `financial`, `debit_card_specializing`, `student_club` | `src/ingest.py` | Guia, bloco C |
| Chunking | 1 chunk por tabela (DDL + descrições + 3 linhas) e 1 por coluna categórica (≤ 25 valores) | `src/chunk.py` | Guia, bloco C |
| Metadados | doc_id, fonte, pagina, seccao, data_versao, acesso, hash, texto (+ db_id, tabela, tipo) | `data/processed/chunks.jsonl` | S02·d11 |
| Embeddings | e5 com prefixos / e5 sem prefixos / bge-m3, sempre normalizados | `src/index.py` | S02·d18, d23 |
| Índice | Qdrant embutido, cosseno, filtro por `db_id`, apagamento por `doc_id` | `src/index.py` | S02·d24 |
| Curva HNSW | FAISS `IndexHNSWFlat`, M ∈ {4, 8, 32}, ef_search 8–256 | `eval/curva_ef.py` | S02·d20–23 |
| Recuperação | top-20 chunks → agregados por tabela → top-5 tabelas; recusa se cos top-1 < limiar | `src/retrieve.py` | S03·d23 |
| Geração | qwen3:8b, uma passagem, esquema entre delimitadores, «SEM_RESPOSTA» permitido | `src/generate.py` | S03·d9 |
| Segurança | só um SELECT (sqlglot), ligação só de leitura, limite de tempo e de linhas | `src/generate.py` | Enunciado P2 |
| Avaliação | Recall@5 das tabelas (anotadas pelo SQL de referência), MRR, IC 95 % bootstrap, recusa, EX | `eval/run_eval.py` | S03·d19 |

## Conjunto de teste
`eval/testset.jsonl` tem 20 perguntas: 16 do BIRD dev (seed 42, rodando pelas 3 bases, pelo
menos 6 multi-hop, isto é, com SQL que junta ≥ 2 tabelas) e 4 sem resposta escritas à mão
(`eval/sem_resposta.jsonl`, uma delas em português). É gerado por `python -m src.cli preparar`
e tem de ser feito commit dele depois da 1.ª corrida no servidor.

## Resultados
`results/ablacao.md`, `results/ablacao.csv`, `results/detalhe_*.jsonl` e
`results/curva_ef_search_*.{csv,png}`. Valores ainda por preencher: este repositório foi
testado fora do servidor com uma base de demonstração e um embedder de teste.

## Documentos da web (scraper)

Os documentos recolhidos com o scraper `recolha_tema.py` (pasta `scraping/recolha-tema`) gravam-se em
`data/raw/web/<tema>/documentos.jsonl` e entram no RAG por um módulo à parte, sem mexer no índice do
esquema:

```bash
python -m src.web_docs preparar                  # -> data/processed/chunks_web.jsonl (blocos de ~1500 car.)
python -m src.web_docs indexar e5_com_prefixos   # coleção web_e5_com_prefixos no mesmo Qdrant embutido
python -m src.web_docs procurar "o que é um KPI?" -k 5
python -m src.web_docs apagar <id>               # direito ao apagamento (RGPD)
```

Cada bloco tem os metadados mínimos do guia (`doc_id`, `fonte` = URL, `data_versao`, `acesso`, `hash`)
mais `titulo`, `url` e `documento`. Configuração na secção `web:` do `config.yaml`. Ainda não entra no
prompt do gerador de SQL: isso é uma decisão para o Checkpoint 2.

## Equipa de agentes de avaliação de KPIs (S06 e S08)

Recebe a **folha de cálculo de KPIs de uma empresa** (.xlsx ou .csv), calcula a nota e diz
**onde a empresa tem de melhorar para atingir as metas, de acordo com o perfil dela**. Cada empresa
pode ter KPIs e nomes de colunas diferentes: o leitor adapta-se. Não substitui o BI-Copilot.

**Empresas (dados reais e públicos, fontes em `data/kpi/FONTES.md`):**
- `data/kpi/edp_kpis_2025.xlsx`: EDP, 8 KPIs de 2025 contra as metas de 2028 do Plano de Negócios 2026-28.
- `data/kpi/jeronimo_martins_kpis_2025.csv`: Jerónimo Martins, 12 KPIs de 2025 contra 2024 ou contra as
  perspetivas para 2025 publicadas pela empresa (não publica metas financeiras). CSV com «;», sem coluna de sentido.

**Ferramentas (S06, `src/ferramentas_kpi.py`)**: `listar_folhas`, `ler_folha`, `avaliar_empresa` (notas
em Python: o LLM nunca calcula) e `pesquisar_kpi` (RAG sobre os documentos KPI do scraper, coleção
`web_<variante>`). Só leitura, entradas validadas, erros como texto.

**Agente único (S08, a baseline)**: `src/agente.py` (ciclo pensar → agir → observar, máx. 8 passos,
trajetórias em `logs/trajetorias.jsonl`) + `src/agente_kpi.py` (ferramentas e regras do projeto).
**Servidor MCP**: `servidor_mcp.py` (FastMCP, stdio) expõe as mesmas ferramentas; `cliente_mcp.py` testa-o.

**Equipa (S08, `src/equipa_kpi.py`, LangGraph)**: orquestrador → leitor da folha → avaliador → consultor →
verificador. Figura em `docs/grafo_kpi.md`.

| Agente | O que faz | LLM? |
|---|---|---|
| Orquestrador | Decide uma vez o plano em JSON (que empresa, avaliação, recomendações); depois encaminha em Python | 1 pedido |
| Leitor da folha | `ler_folha` | não |
| Avaliador | `avaliar_empresa`: nota de cada KPI, nota final, ordem do que melhorar (perfil) | não |
| Consultor | `pesquisar_kpi` para os 3 KPIs prioritários; escreve as recomendações com fontes [n] | 1 pedido |
| Verificador | Números sem fonte, KPIs e fontes inexistentes (Python) + resposta adequada e apoiada no RAG (LLM). Se falhar, volta ao consultor (máx. 1 revisão); depois sai com aviso | 1 pedido |

```bash
# 0) base de conhecimento sobre KPIs (uma vez): documentos do scraper em data/raw/web/kpi
python -m src.web_docs preparar && python -m src.web_docs indexar bge_m3

# 1) ferramentas e servidor MCP (sem Ollama)
python -m src.agente_kpi                                   # fichas das ferramentas
python cliente_mcp.py kpi                                  # lista tools e resource
python cliente_mcp.py kpi avaliar_empresa ficheiro=edp_kpis_2025.xlsx

# 2) agente único e equipa (com Ollama)
python perguntar_agente.py kpi "Qual é a nota final da EDP e o que deve melhorar primeiro?"
python perguntar_equipa.py kpi "Qual é a nota final da EDP e o que deve melhorar primeiro?"
python perguntar_equipa.py kpi --conversa --sessao ana     # conversa com memória
python ver_grafo.py kpi                                    # docs/grafo_kpi.md

# 3) medir (Checkpoint 2): 10 tarefas em eval/tarefas_kpi.jsonl
python avaliar_agente.py kpi      # eval/metrica_s5.md
python comparar_s6.py kpi         # eval/tabela_s6.md (agente único vs equipa)
```

## Estrutura
```
config.yaml           # modelo, chunking, k, seed — nada fixo no código
src/                  # ingest, chunk, index, retrieve, generate, cli, web_docs
                      # ferramentas(_kpi), agente(_kpi), equipa(_kpi): ferramentas, agente e equipa (S06, S08)
*.py na raiz          # servidor_mcp, cliente_mcp, perguntar_agente, perguntar_equipa, ver_grafo, avaliar_agente, comparar_s6
data/kpi/             # folhas reais da EDP e da Jerónimo Martins + FONTES.md
docs/                 # grafo_kpi.md (figura da equipa)
eval/                 # make_testset, testset.jsonl, run_eval, curva_ef
exemplo_resolvido/    # bloco_c.py e bloco_c.ipynb: InfoNCE, 30,7 GB → 0,96 GB, IVF, HNSW
conteudos/            # um Markdown por conceito (modelo 3.4) + pergunta à turma
diapositivos/         # infografia do RAG
tests/                # pytest com base de demonstração, embedder de hash e LLM falso
```
Não há `src/agent.py`: neste bloco o RAG é de uma passagem (o guia diz «quando aplicável»).
