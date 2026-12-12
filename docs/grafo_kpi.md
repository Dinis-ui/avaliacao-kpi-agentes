# Arquitetura da equipa (kpi)

A equipa de agentes do projeto (diapositivos S08, secções 6 a 8): um grafo de estados em LangGraph.

                 ┌──────────────► leitor_folha ─┐
  START ► orquestrador ─────────► avaliador ────┤ (voltam ao orquestrador)
                 └──────────────► consultor ► verificador ─► END
                                      ▲              │
                                      └── problemas ─┘  (no máximo 1 revisão; depois sai com aviso)

  orquestrador  decide UMA vez (1 pedido ao modelo: o plano em JSON); depois encaminhar() só lê o
                plano e o que já está feito, em Python, sem gastar pedidos (padrão «supervisor» da S08)
  leitor_folha  lê a folha da empresa com a ferramenta ler_folha (Python, sem LLM)
  avaliador     calcula as notas com a ferramenta avaliar_empresa (Python, sem LLM: números exatos)
  consultor     procura no RAG (pesquisar_kpi) como melhorar os KPIs prioritários e o modelo escreve as
                recomendações em JSON, cada uma com as fontes [n]
  verificador   verificação final antes de responder: números sem fonte, recomendações sem fonte ou
                sobre KPIs que não existem (Python) e se a resposta é adequada e apoiada no RAG (modelo)

Estado = dicionário partilhado (TypedDict). Cada nó devolve só o que mudou.
Memória: MemorySaver + thread_id (--sessao): numa pergunta seguinte, a empresa da conversa fica guardada.

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	orquestrador(orquestrador)
	leitor_folha(leitor_folha)
	avaliador(avaliador)
	consultor(consultor)
	verificador(verificador)
	__end__([<p>__end__</p>]):::last
	__start__ --> orquestrador;
	avaliador --> orquestrador;
	consultor --> verificador;
	leitor_folha --> orquestrador;
	orquestrador -.-> avaliador;
	orquestrador -.-> consultor;
	orquestrador -.-> leitor_folha;
	verificador -.-> __end__;
	verificador -.-> consultor;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```

## Ablação (S09)

`python ablacao.py kpi` corre as 10 tarefas em três versões da equipa, cada uma sem UMA peça:

| Versão | O que muda no grafo |
|---|---|
| Equipa completa | nada (a de cima) |
| Sem verificador | consultor ► END: a resposta sai sem verificação final nem revisão |
| Sem RAG | o consultor não chama `pesquisar_kpi`: recomenda sem excertos e sem fontes |

Resultados em `eval/tabela_ablacao.md` e `eval/ablacao_kpi.csv`.
