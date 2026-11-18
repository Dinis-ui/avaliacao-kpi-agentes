"""Constrói eval/testset.jsonl: 16 perguntas do BIRD dev + 4 sem resposta (20 no total).

A anotação dos excertos relevantes sai do SQL de referência: as tabelas que o SQL usa
são as tabelas que a recuperação tem de devolver [guia, bloco C]. Uma pergunta é
multi-hop quando o SQL junta >= 2 tabelas. As 4 sem resposta estão em
eval/sem_resposta.jsonl, escritas à mão (o BIRD não tem perguntas sem resposta).

Uso: python eval/make_testset.py      (seed fixa: o ficheiro sai sempre igual)
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

import sqlglot
from sqlglot import exp

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src import config  # noqa: E402


def tabelas_do_sql(sql: str, nomes_validos: set[str]) -> list[str]:
    arv = sqlglot.parse_one(sql, read="sqlite")
    ctes = {c.alias_or_name.lower() for c in arv.find_all(exp.CTE)}
    out = []
    for t in arv.find_all(exp.Table):
        n = t.name.lower()
        if n not in ctes and n in nomes_validos and n not in out:
            out.append(n)
    return out


def nomes_tabelas(db) -> dict[str, str]:
    from src.ingest import abrir_so_leitura
    con = abrir_so_leitura(db)
    nomes = [r[0] for r in con.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
    con.close()
    return {n.lower(): n for n in nomes}


def construir(cfg: dict) -> list[dict]:
    av = cfg["avaliacao"]
    base = config.bird_dir(cfg)
    dev = json.loads((base / "dev.json").read_text(encoding="utf-8"))
    bases = cfg["dados"]["bases"]
    nomes = {d: nomes_tabelas(config.db_path(base, d)) for d in bases}
    pool = []
    for q in dev:
        if q["db_id"] not in bases:
            continue
        try:
            tabs = tabelas_do_sql(q["SQL"], set(nomes[q["db_id"]]))
        except sqlglot.errors.ParseError:
            continue
        if not tabs:
            continue
        pool.append({
            "id": f"bird{q['question_id']}", "db_id": q["db_id"], "pergunta": q["question"],
            "evidence": q.get("evidence", ""), "sql": q["SQL"],
            "tabelas_relevantes": [f"{q['db_id']}.{nomes[q['db_id']][t]}" for t in tabs],
            "multi_hop": len(tabs) >= 2, "tem_resposta": True,
            "dificuldade": q.get("difficulty", ""),
        })
    rnd = random.Random(cfg["seed"])
    rnd.shuffle(pool)
    n, n_multi = av["n_respondiveis"], av["min_multi_hop"]
    escolhidas: list[dict] = []
    # 1) garantir as multi-hop, rodando pelas bases; 2) completar rodando pelas bases
    for so_multi, alvo in ((True, n_multi), (False, n)):
        i = 0
        while len(escolhidas) < alvo and i < 10 * n:
            db = bases[i % len(bases)]
            i += 1
            for q in pool:
                if q in escolhidas or q["db_id"] != db or (so_multi and not q["multi_hop"]):
                    continue
                escolhidas.append(q)
                break
    sem = [json.loads(l) for l in (Path(__file__).parent / "sem_resposta.jsonl")
           .read_text(encoding="utf-8").splitlines() if l.strip()]
    for s in sem:
        escolhidas.append({**s, "sql": None, "tabelas_relevantes": [], "multi_hop": False,
                           "tem_resposta": False, "dificuldade": "sem_resposta"})
    return escolhidas


def main():
    cfg = config.carregar()
    out = config.caminho(cfg["avaliacao"]["testset"])
    qs = construir(cfg)
    with open(out, "w", encoding="utf-8") as f:
        for q in qs:
            f.write(json.dumps(q, ensure_ascii=False) + "\n")
    print(f"{len(qs)} perguntas -> {out} | multi-hop: {sum(q['multi_hop'] for q in qs)} | "
          f"sem resposta: {sum(not q['tem_resposta'] for q in qs)}")


if __name__ == "__main__":
    main()
