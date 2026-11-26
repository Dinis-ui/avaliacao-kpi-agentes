"""Agente de avaliação de KPIs: folha de cálculo de uma empresa -> nota -> onde melhorar.

  folha.py    lê .xlsx/.csv, percebe que coluna é qual (sinónimos; LLM só se for preciso)
  avaliar.py  nota por KPI e nota final, em Python (o LLM nunca calcula números)
  agente.py   prioridades pelo perfil -> RAG (documentos sobre KPIs) -> recomendações -> verificação
  cli.py      python -m src.kpi avaliar <folha>
"""
