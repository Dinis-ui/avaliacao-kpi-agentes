"""pass^k (S09): repete cada tarefa k vezes e vê se o sistema acerta SEMPRE, não só uma vez.

  python pass_k.py kpi          (k = 3)
  python pass_k.py kpi 5        (k = 5)
  -> eval/pass_k_<proj>.csv e eval/tabela_pass_k.md

Para cada sistema (agente único e equipa completa), nas 10 tarefas de eval/tarefas_<proj>.jsonl:
  pass@k = tarefas certas em PELO MENOS UMA das k corridas (o sistema consegue)
  pass^k = tarefas certas em TODAS as k corridas (o sistema é fiável)
  acertos = corridas certas no total (k × 10)
Sucesso = a resposta contém os textos esperados (o mesmo critério da tabela S6).
"""
import csv
import importlib
import sys
import time
from pathlib import Path

from avaliar_agente import tarefas, textos_em_falta
from perguntar_equipa import perguntar
from src.agente import correr_agente
from src.ferramentas import MODELO

ERROS = []

SISTEMAS = ("Agente único", "Equipa")


def uma_corrida(sistema: str, t: dict, agente, equipa, grafo, i: int) -> bool:
    if sistema == "Agente único":
        r = correr_agente(t["tarefa"], agente.FERRAMENTAS, agente.SISTEMA)
        return r["parou"] == "resposta" and not textos_em_falta(r["resposta"], t["contem"])
    q = perguntar(grafo, equipa, t["tarefa"], sessao=f"passk-{t['id']}-{i}-{time.time()}")
    return not textos_em_falta(q["resposta"], t["contem"])


def resumo(linhas: list[dict], k: int) -> str:
    tabela = (f"| Sistema | Modelo | Tarefas | k | pass@{k} | pass^{k} | Acertos |\n"
              "|---|---|---|---|---|---|---|\n")
    for sistema in SISTEMAS:
        ls = [l for l in linhas if l["sistema"] == sistema]
        n = len(ls)
        tabela += (f"| {sistema} | {MODELO} | {n} | {k} | {sum(l['certas'] > 0 for l in ls)}/{n} "
                   f"| {sum(l['certas'] == k for l in ls)}/{n} | {sum(l['certas'] for l in ls)}/{n * k} |\n")
    return tabela


if __name__ == "__main__":
    projeto = sys.argv[1] if len(sys.argv) > 1 else "kpi"
    k = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    agente = importlib.import_module(f"src.agente_{projeto}")
    equipa = importlib.import_module(f"src.equipa_{projeto}")
    grafo = equipa.construir()
    linhas = []
    for sistema in SISTEMAS:
        for t in tarefas(projeto):
            resultados = []
            for i in range(k):
                try:
                    resultados.append(uma_corrida(sistema, t, agente, equipa, grafo, i))
                except Exception as erro:             # noqa: BLE001 (fica registado como falha)
                    print(f"   erro: {erro}")
                    ERROS.append(str(erro))
                    resultados.append(False)
            linhas.append({"sistema": sistema, "id": t["id"], "certas": sum(resultados),
                           "corridas": "".join("✓" if r else "✗" for r in resultados), "tarefa": t["tarefa"]})
            print(f"{sistema:<13} {t['id']:>2}: {linhas[-1]['corridas']}")
    Path("eval").mkdir(exist_ok=True)
    with open(f"eval/pass_k_{projeto}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)
    tabela = resumo(linhas, k)
    Path("eval/tabela_pass_k.md").write_text(tabela, encoding="utf-8")
    print(tabela + f"-> eval/pass_k_{projeto}.csv · eval/tabela_pass_k.md")
    if ERROS:
        print(f"ATENÇÃO: {len(ERROS)} corridas deram erro (o Ollama está a correr? corre isto no servidor "
              "da UC). Resultados inválidos.")
