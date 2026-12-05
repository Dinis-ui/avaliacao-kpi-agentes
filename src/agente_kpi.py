"""O agente do projeto (S08): as ferramentas de src/ferramentas_kpi.py e as regras próprias do SISTEMA.

Usado pelo agente único (perguntar_agente.py, a baseline) e pelo servidor MCP (servidor_mcp.py),
que expõe exatamente as mesmas ferramentas.
"""
from __future__ import annotations

import json

from .ferramentas_kpi import avaliar_empresa, ler_folha, listar_folhas, pesquisar_kpi

NOME_MCP = "kpi-empresas"
URI_RECURSO = "kpi://folhas"

FERRAMENTAS = [listar_folhas, ler_folha, avaliar_empresa, pesquisar_kpi]

# Regra própria do projeto (tabela «O SISTEMA de cada projeto», S08).
SISTEMA = """Projeto: avaliar uma empresa a partir da sua folha de KPIs e dizer onde deve melhorar.
- Para saber que empresas há, usa listar_folhas. Usa sempre o nome exato do ficheiro.
- A nota de cada KPI e a nota final vêm SEMPRE de avaliar_empresa; nunca as calcules.
- Só fales de KPIs que estão na folha da empresa.
- Para recomendar como melhorar um KPI, usa pesquisar_kpi e cita os excertos como [n] com o título.
- A ordem do que melhorar é a de «melhorar_primeiro» (já tem em conta o perfil da empresa)."""


def recurso() -> str:
    """Lista das folhas de KPIs disponíveis (uma por linha), só para ler."""
    return "\n".join(listar_folhas()["folhas"])


if __name__ == "__main__":                # python -m src.agente_kpi: mostra as fichas das ferramentas
    from .agente import ficha
    for f in FERRAMENTAS:
        print(json.dumps(ficha(f), ensure_ascii=False, indent=1))
