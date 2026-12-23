# Declaração de uso de IA generativa

Projeto: avaliação de empresas por KPIs com RAG e uma equipa de agentes.
Estudante: 56356, MEIC, Universidade Portucalense, 2026/2027.

Esta declaração segue a secção 8 do enunciado: ferramentas e versões, para que foram usadas, em que
partes do trabalho e como foi verificado o que produziram.

## 1. Ferramentas

| Ferramenta | Versão | Onde correu |
|---|---|---|
| Claude (Anthropic) | Claude Opus, via claude.ai e Claude Code | Nuvem da Anthropic |
| qwen3:8b | Ollama, temperatura 0, seed 42 | Servidor da UC |
| bge-m3 | Ollama (só embeddings) | Servidor da UC |
| multilingual-e5-base | sentence-transformers (só embeddings, bloco C) | Servidor da UC |

## 2. Uso do Claude no desenvolvimento

| Finalidade | Partes do trabalho | Como foi verificado |
|---|---|---|
| Bloco C (aula invertida): estrutura do repositório, primeiro rascunho do código, dos conteúdos, do exemplo resolvido e dos diapositivos; correção de erros da corrida no servidor | `src/` (ingest, chunk, index, retrieve, generate, cli), `eval/run_eval.py`, `eval/curva_ef.py`, `exemplo_resolvido/`, `conteudos/`, `docs/bloco_c.md` | `pytest`; o exemplo resolvido reproduz com `assert` os valores dos diapositivos; pipeline corrido no servidor (resultados em `results/`) |
| Dados sintéticos: 4 perguntas sem resposta | `eval/sem_resposta.jsonl` | Confirmado nas tabelas das 3 bases BIRD que a informação não existe |
| Scraper por tema (projeto à parte, `recolha_tema.py`) e módulo que indexa os documentos recolhidos | `src/web_docs.py`, `tests/test_web_docs.py`, secção `web:` do `config.yaml` | Testes sem rede; recolha real de 305 documentos no PC do estudante; índice com 19 133 blocos no servidor |
| Recolher nos relatórios públicos os KPIs de 2025 e as metas da EDP e da Jerónimo Martins e montar as duas folhas | `data/kpi/`, fontes em `data/kpi/FONTES.md` | Cada número tem a fonte indicada; o estudante confirmou os valores no PDF (ver secção 5) |
| Ferramentas, agente único, servidor e cliente MCP, equipa LangGraph, a partir do código dos diapositivos S06 e S08 | `src/ferramentas*.py`, `src/agente*.py`, `src/equipa*.py`, `servidor_mcp.py`, `cliente_mcp.py`, `perguntar_*.py`, `ver_grafo.py` | `pytest` com Ollama e RAG falsos; corridas reais no servidor; cada função comparada com o diapositivo correspondente |
| Avaliação: 10 tarefas, comparação agente único vs equipa, ablação, pass^k e 5 ataques de prompt injection | `eval/tarefas_kpi.jsonl`, `eval/injecoes_kpi.jsonl`, `avaliar_agente.py`, `comparar_s6.py`, `ablacao.py`, `pass_k.py`, `injecoes.py` | Todas as corridas feitas no servidor da UC pelo estudante; as respostas de cada tarefa ficam nos `.csv` de `eval/` e foram lidas para confirmar as falhas e os falsos alarmes |
| Correções depois das corridas: deteção da empresa na pergunta, perguntas 1 e 7, excertos com título para o verificador, defesa contra prompt injection | `src/equipa_kpi.py`, `tests/test_agentes_kpi.py` | 49 testes sem servidor; nova corrida real depois de cada correção |
| Documentação: README, figura do grafo, guiões das apresentações, rascunho do póster | `README.md`, `docs/grafo_kpi.md`, póster | Revisto pelo estudante contra os resultados em `eval/` |

**Interpretação dos resultados.** O Claude propôs leituras dos resultados (por exemplo, que os avisos
do verificador nas tarefas 5 e 9 eram corretos porque os excertos do RAG eram genéricos). Isto foi feito
com autorização do docente dada na aula. Os resultados (números) vêm só das corridas no servidor e não
foram alterados.

## 3. Uso dos modelos locais em execução

| Modelo | Papel | Onde está no código | Como é controlado |
|---|---|---|---|
| qwen3:8b | Agente único: decide que ferramenta usar | `src/agente.py`, `src/agente_kpi.py` | Máximo de 8 passos; trajetórias em `logs/trajetorias.jsonl` |
| qwen3:8b | Equipa: plano do orquestrador, recomendações do consultor, veredicto do verificador | `src/equipa_kpi.py` | Saídas em JSON validadas com Pydantic; as notas são calculadas em Python; regras de verificação em Python |
| bge-m3 | Transforma documentos e perguntas em vetores para a pesquisa no RAG | `src/web_docs.py` | Pesquisa densa no Qdrant; cada excerto leva o URL de origem |

Os prompts usados pelos agentes estão no próprio código (`SISTEMA` em `src/agente_kpi.py` e os textos
de cada nó em `src/equipa_kpi.py`).

## 4. Principais pedidos feitos ao Claude (anexo)

1. «Prepara o bloco C da aula invertida: embeddings, índices vetoriais e bases vetoriais, com o projeto P2.»
2. «Faz uma ferramenta de scraping que recebe um tema e recolhe documentos para alimentar o RAG.»
3. «O agente recebe a folha de KPIs de uma empresa, calcula a avaliação e diz onde melhorar de acordo com o perfil dela; duas empresas reais com KPIs diferentes.»
4. «Implementa os 5 agentes: MCP para as ferramentas e equipa em LangGraph, como nos diapositivos S08. Usa só código e termos dos diapositivos.»
5. «O stor pediu ablação da equipa; depois repetir os testes (pass^k) e 5 prompt injections.»
6. «Corrige as falhas encontradas» (perguntas 1 e 7, falsos alarmes do verificador, defesa contra injeções).
7. «Faz o README, a declaração de IA e o póster.»

## 5. Parte do estudante

- O que alterei ou não aceitei do que a IA propôs: [__]
- Como confirmei os números das folhas (em especial o CO2 e o dividendo da EDP): [__]
- Corri todas as avaliações no servidor da UC e li as respostas de cada tarefa: [__]
