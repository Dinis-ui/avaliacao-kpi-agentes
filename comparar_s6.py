"""Agente único vs equipa (S08, secção 9) nas mesmas 10 tarefas e com o mesmo critério.

  python comparar_s6.py kpi     -> eval/comparacao_s6_<proj>.csv e eval/tabela_s6.md (tabela do Checkpoint 2)

Sucesso = respondeu e contém os textos esperados. Pedidos ao modelo: chamadas ao LLM por tarefa.
Ações: ferramentas pedidas (agente único) ou nós executados (equipa).
"""
import csv
import importlib
import sys
import time
from pathlib import Path

from avaliar_agente import media, tarefas, textos_em_falta
from perguntar_equipa import perguntar
from src.agente import correr_agente
from src.ferramentas import MODELO

if __name__ == "__main__":
    projeto = sys.argv[1] if len(sys.argv) > 1 else "kpi"
    agente = importlib.import_module(f"src.agente_{projeto}")
    equipa = importlib.import_module(f"src.equipa_{projeto}")
    grafo = equipa.construir()
    linhas = []
    for t in tarefas(projeto):
        r = correr_agente(t["tarefa"], agente.FERRAMENTAS, agente.SISTEMA)
        ok = r["parou"] == "resposta" and not textos_em_falta(r["resposta"], t["contem"])
        linhas.append({"id": t["id"], "sistema": "Agente único (S5)", "sucesso": ok, "pedidos": r["n_passos"],
                       "acoes": r["n_chamadas"], "segundos": r["segundos"], "tokens": r["tokens"],
                       "caminho": " > ".join(p["ferramenta"] for p in r["trajetoria"])})
        print(f"{t['id']:>2} unico : {'OK' if ok else 'FALHOU'} · {r['n_passos']} pedidos · {linhas[-1]['caminho']}")
        t0 = time.time()
        try:
            q = perguntar(grafo, equipa, t["tarefa"], sessao=f"tarefa-{t['id']}-{t0}")
            ok = not textos_em_falta(q["resposta"], t["contem"])
        except Exception as erro:                     # noqa: BLE001 (fica registado como falha)
            q = {"pedidos": 0, "nos": [], "segundos": round(time.time() - t0, 2), "tokens": 0}
            ok = False
            print(f"   erro na equipa: {erro}")
        linhas.append({"id": t["id"], "sistema": "Equipa (S6)", "sucesso": ok, "pedidos": q["pedidos"],
                       "acoes": len(q["nos"]), "segundos": q["segundos"], "tokens": q["tokens"],
                       "caminho": " > ".join(q["nos"])})
        print(f"{t['id']:>2} equipa: {'OK' if ok else 'FALHOU'} · {q['pedidos']} pedidos · {linhas[-1]['caminho']}")
    with open(f"eval/comparacao_s6_{projeto}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)
    tabela = ("| Projeto | Sistema | Modelo | Tarefas | Sucesso | Pedidos ao modelo (média) | Ações (média) "
              "| Tempo (s, média) | Tokens (média) |\n|---|---|---|---|---|---|---|---|---|\n")
    for sistema in ("Agente único (S5)", "Equipa (S6)"):
        ls = [l for l in linhas if l["sistema"] == sistema]
        tabela += (f"| {projeto} | {sistema} | {MODELO} | {len(ls)} | {sum(l['sucesso'] for l in ls)}/{len(ls)} "
                   f"| {media(l['pedidos'] for l in ls)} | {media(l['acoes'] for l in ls)} "
                   f"| {media(l['segundos'] for l in ls)} | {media(l['tokens'] for l in ls)} |\n")
    Path("eval/tabela_s6.md").write_text(tabela, encoding="utf-8")
    print(tabela + f"-> eval/comparacao_s6_{projeto}.csv · eval/tabela_s6.md")
