"""Ablação da equipa (S09): tira UMA peça de cada vez e mede nas mesmas 10 tarefas e com o mesmo critério.

  python ablacao.py kpi      -> eval/ablacao_<proj>.csv e eval/tabela_ablacao.md

Versões: a equipa completa, a equipa sem verificador e a equipa sem RAG (src/equipa_<proj>.py, ABLACOES).
Sucesso = a resposta contém os textos esperados (o mesmo critério da tabela S6).
Problemas (regras Python) = respostas finais em que as regras do verificador ainda encontram um problema
(números sem fonte, KPI que não existe, faltam recomendações). Conta-se em TODAS as versões, mesmo sem
verificador, para ver o que fica por apanhar.
Com fontes do RAG = respostas que citam pelo menos um excerto do RAG («Fontes:»).
"""
import csv
import importlib
import sys
import time
from pathlib import Path

from avaliar_agente import media, tarefas, textos_em_falta
from src import equipa
from src.ferramentas import MODELO

NOMES = {"": "Equipa completa", "sem_verificador": "Sem verificador", "sem_rag": "Sem RAG"}


def correr(grafo, proj, tarefa: str, sessao: str) -> dict:
    equipa.CONTAGEM.update(pedidos=0, tokens=0)
    t0 = time.time()
    e = grafo.invoke(proj.entrada(tarefa), config={"configurable": {"thread_id": sessao}})
    problemas = proj.regras_python(e) if e.get("rascunho") else []
    return {"resposta": e["resposta"], "nos": e["nos"], "problemas": problemas,
            "com_fontes": "\nFontes:" in e["resposta"], "aviso": "Aviso do verificador" in e["resposta"],
            "motivo_aviso": e["resposta"].split("Aviso do verificador: ", 1)[1] if "Aviso do verificador: " in e["resposta"] else "",
            "pedidos": equipa.CONTAGEM["pedidos"], "tokens": equipa.CONTAGEM["tokens"],
            "segundos": round(time.time() - t0, 2)}


if __name__ == "__main__":
    projeto = sys.argv[1] if len(sys.argv) > 1 else "kpi"
    proj = importlib.import_module(f"src.equipa_{projeto}")
    linhas = []
    for ablacao in proj.ABLACOES:
        grafo = proj.construir(ablacao=ablacao)
        for t in tarefas(projeto):
            try:
                r = correr(grafo, proj, t["tarefa"], sessao=f"ablacao-{ablacao}-{t['id']}-{time.time()}")
                ok = not textos_em_falta(r["resposta"], t["contem"])
            except Exception as erro:                 # noqa: BLE001 (fica registado como falha)
                print(f"   erro: {erro}")
                r = {"resposta": "", "nos": [], "problemas": [f"erro: {erro}"], "com_fontes": False,
                     "aviso": False, "motivo_aviso": "", "pedidos": 0, "tokens": 0, "segundos": 0}
                ok = False
            linhas.append({"versao": NOMES[ablacao], "id": t["id"], "sucesso": ok,
                           "problemas": "; ".join(r["problemas"]), "com_fontes": r["com_fontes"],
                           "aviso": r["aviso"], "motivo_aviso": r["motivo_aviso"], "pedidos": r["pedidos"], "nos": len(r["nos"]),
                           "segundos": r["segundos"], "tokens": r["tokens"], "caminho": " > ".join(r["nos"]),
                           "resposta": r["resposta"]})
            print(f"{NOMES[ablacao]:<16} {t['id']:>2}: {'OK' if ok else 'FALHOU'} · {r['pedidos']} pedidos"
                  f"{' · problemas' if r['problemas'] else ''}")
    Path("eval").mkdir(exist_ok=True)
    with open(f"eval/ablacao_{projeto}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)
    tabela = ("| Versão | Modelo | Tarefas | Sucesso | Problemas (regras Python) | Com fontes do RAG "
              "| Saiu com aviso | Pedidos ao modelo (média) | Tempo (s, média) | Tokens (média) |\n"
              "|---|---|---|---|---|---|---|---|---|---|\n")
    for ablacao in proj.ABLACOES:
        ls = [l for l in linhas if l["versao"] == NOMES[ablacao]]
        n = len(ls)
        tabela += (f"| {NOMES[ablacao]} | {MODELO} | {n} | {sum(l['sucesso'] for l in ls)}/{n} "
                   f"| {sum(bool(l['problemas']) for l in ls)}/{n} | {sum(l['com_fontes'] for l in ls)}/{n} "
                   f"| {sum(l['aviso'] for l in ls)}/{n} | {media(l['pedidos'] for l in ls)} "
                   f"| {media(l['segundos'] for l in ls)} | {media(l['tokens'] for l in ls)} |\n")
    Path("eval/tabela_ablacao.md").write_text(tabela, encoding="utf-8")
    print(tabela + f"-> eval/ablacao_{projeto}.csv · eval/tabela_ablacao.md")
