"""Peças comuns da equipa de agentes (diapositivos S08, secções 6 a 8).

  llm()                 ChatOllama com as opções da UC (temperatura 0, seed 42, reasoning=False)
  invocar()             um pedido ao modelo; conta pedidos e tokens (para a tabela do Checkpoint 2)
  pedir_estruturado()   JSON validado com Pydantic; se falhar, o erro volta ao modelo (máx. 3)
  nova_memoria()        MemorySaver: guarda o estado depois de cada nó (memória da conversa)
  registar()            uma linha por pergunta em logs/equipa.jsonl
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from pydantic import BaseModel, ValidationError

from . import config
from .ferramentas import MODELO

_LLM: dict = {}
CONTAGEM = {"pedidos": 0, "tokens": 0}
LOGS = config.RAIZ / "logs"


def llm():
    from langchain_ollama import ChatOllama
    if MODELO not in _LLM:
        _LLM[MODELO] = ChatOllama(model=MODELO, temperature=0, seed=42, reasoning=False, num_ctx=16384)
    return _LLM[MODELO]


def invocar(mensagens: list, **extra) -> str:
    r = llm().invoke(mensagens, **extra)
    CONTAGEM["pedidos"] += 1
    CONTAGEM["tokens"] += (r.usage_metadata or {}).get("total_tokens", 0)
    return r.content.strip()


def pedir_estruturado(sistema: str, texto: str, Modelo: type[BaseModel], validar=None,
                      tentativas: int = 3) -> BaseModel:
    """A pedir_json da S06 dentro de um nó: format = esquema JSON; validar = regras do projeto."""
    mensagens = [("system", sistema), ("human", texto)]
    erro = ""
    for _ in range(tentativas):
        conteudo = invocar(mensagens, format=Modelo.model_json_schema())
        try:
            objeto = Modelo.model_validate_json(conteudo)
            erro = validar(objeto) if validar else ""
            if not erro:
                return objeto
        except ValidationError as e:
            erro = "; ".join(f"{'.'.join(str(p) for p in x['loc'])}: {x['msg']}" for x in e.errors()[:5])
        mensagens += [("ai", conteudo), ("human", f"A resposta não é válida ({erro}). "
                                                  "Corrige e responde só com o JSON.")]
    raise ValueError(f"O modelo não devolveu um JSON válido em {tentativas} tentativas: {erro}")


def nova_memoria():
    from langgraph.checkpoint.memory import MemorySaver
    return MemorySaver()


def registar(linha: dict, ficheiro: str | Path | None = None) -> Path:
    ficheiro = Path(ficheiro or LOGS / "equipa.jsonl")
    ficheiro.parent.mkdir(parents=True, exist_ok=True)
    with open(ficheiro, "a", encoding="utf-8") as f:
        f.write(json.dumps({"data": datetime.now().isoformat(timespec="seconds"), **linha},
                           ensure_ascii=False, default=str) + "\n")
    return ficheiro
