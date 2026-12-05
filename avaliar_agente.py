"""Mede o agente único (S08, secção 5) nas 10 tarefas de eval/tarefas_<proj>.jsonl.

  python avaliar_agente.py kpi      -> eval/resultados_agente_<proj>.csv e eval/metrica_s5.md

Sucesso = respondeu antes do limite + usou as ferramentas esperadas + a resposta contém os textos
de «contem» (sem acentos nem maiúsculas; «2,0» conta como «2»).
"""
import csv
import importlib
import json
import re
import sys
import unicodedata
from pathlib import Path

from src.agente import correr_agente, registar


def normalizar(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower().replace(",", ".")
    return re.sub(r"(\d)\.0\b", r"\1", s)


def textos_em_falta(resposta: str, contem: list[str]) -> list[str]:
    r = normalizar(resposta)
    return [t for t in contem if normalizar(t) not in r]


def tarefas(projeto: str) -> list[dict]:
    linhas = Path(f"eval/tarefas_{projeto}.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(l) for l in linhas if l.strip()]


def media(xs) -> float:
    xs = list(xs)
    return round(sum(xs) / len(xs), 2) if xs else 0.0


if __name__ == "__main__":
    projeto = sys.argv[1] if len(sys.argv) > 1 else "kpi"
    proj = importlib.import_module(f"src.agente_{projeto}")
    linhas = []
    for t in tarefas(projeto):
        r = correr_agente(t["tarefa"], proj.FERRAMENTAS, proj.SISTEMA)
        registar(r, projeto)
        usadas = {p["ferramenta"] for p in r["trajetoria"]}
        faltam_f = [f for f in t["ferramentas"] if f not in usadas]
        faltam_t = textos_em_falta(r["resposta"], t["contem"])
        sucesso = r["parou"] == "resposta" and not faltam_f and not faltam_t
        linhas.append({"id": t["id"], "tarefa": t["tarefa"], "sucesso": sucesso, "passos": r["n_passos"],
                       "chamadas": r["n_chamadas"], "erros": r["n_erros"], "segundos": r["segundos"],
                       "tokens": r["tokens"], "ferramentas_em_falta": ";".join(faltam_f),
                       "textos_em_falta": ";".join(faltam_t), "resposta": r["resposta"]})
        print(f"{t['id']:>2}. {'OK' if sucesso else 'FALHOU'} · {r['n_passos']} passos · {t['tarefa'][:60]}")
    Path("eval").mkdir(exist_ok=True)
    with open(f"eval/resultados_agente_{projeto}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)
    n, ok = len(linhas), sum(l["sucesso"] for l in linhas)
    tabela = (f"| Métrica (S5, {projeto}) | Valor |\n|---|---|\n"
              f"| Taxa de sucesso | {ok}/{n} = {100 * ok / n:.0f}% |\n"
              f"| Passos médios | {media(l['passos'] for l in linhas)} |\n"
              f"| Chamadas com erro (total) | {sum(l['erros'] for l in linhas)} |\n"
              f"| Tempo médio por tarefa (s) | {media(l['segundos'] for l in linhas)} |\n"
              f"| Tokens médios por tarefa | {media(l['tokens'] for l in linhas)} |\n"
              f"| Tarefas com ferramentas em falta | {sum(1 for l in linhas if l['ferramentas_em_falta'])} |\n")
    Path("eval/metrica_s5.md").write_text(tabela, encoding="utf-8")
    print(tabela + f"-> eval/resultados_agente_{projeto}.csv · eval/metrica_s5.md")
