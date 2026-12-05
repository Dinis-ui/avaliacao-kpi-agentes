"""Pergunta à equipa de agentes (S08): mostra os nós executados e regista em logs/equipa.jsonl.

  python perguntar_equipa.py kpi "Qual é a nota da EDP e o que deve melhorar?"
  python perguntar_equipa.py kpi --conversa --sessao ana      (várias perguntas com memória)
"""
import argparse
import importlib
import time

from src import equipa


def perguntar(grafo, proj, pergunta: str, sessao: str) -> dict:
    equipa.CONTAGEM.update(pedidos=0, tokens=0)
    t0 = time.time()
    e = grafo.invoke(proj.entrada(pergunta), config={"configurable": {"thread_id": sessao}})
    r = {"sessao": sessao, "pergunta": pergunta, "resposta": e["resposta"], "nos": e["nos"],
         "ficheiro": e.get("ficheiro"), "problemas": e.get("problemas"), "revisoes": e.get("revisoes"),
         "pedidos": equipa.CONTAGEM["pedidos"], "tokens": equipa.CONTAGEM["tokens"],
         "segundos": round(time.time() - t0, 2)}
    equipa.registar(r)
    return r


def mostrar(r: dict):
    print(f"  nós: {' > '.join(r['nos'])}")
    print(f"Resposta ({len(r['nos'])} nós, {r['pedidos']} pedidos ao modelo, {r['segundos']} s):\n{r['resposta']}\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("projeto")
    ap.add_argument("pergunta", nargs="*")
    ap.add_argument("--conversa", action="store_true")
    ap.add_argument("--sessao", default="padrao")
    a = ap.parse_args()
    proj = importlib.import_module(f"src.equipa_{a.projeto}")
    grafo = proj.construir()
    if a.pergunta:
        mostrar(perguntar(grafo, proj, " ".join(a.pergunta), a.sessao))
    while a.conversa:
        pergunta = input("Você: ").strip()
        if pergunta.lower() in ("", "sair", "fim"):
            break
        mostrar(perguntar(grafo, proj, pergunta, a.sessao))
