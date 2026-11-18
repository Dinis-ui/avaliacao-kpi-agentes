"""Gera a tabela de ablação do bloco C.

Recuperação (sempre): para cada variante de embeddings
  * Recall@5 das tabelas necessárias (anotadas a partir do SQL de referência) [S03·d19]
  * MRR (posição da 1.ª tabela necessária) e cobertura total (todas as tabelas no top-5)
  * IC 95 % do Recall@5 por bootstrap [S03·d19]
  * recusa correta nas 4 perguntas sem resposta e recusa indevida nas restantes
Geração (com --ex, precisa do Ollama): execution accuracy (EX) do SQL gerado numa passagem.

Uso:
  python eval/run_eval.py                       # todas as variantes indexadas
  python eval/run_eval.py --ex --variantes e5_com_prefixos
  python eval/run_eval.py --sem-filtro          # linha extra: sem filtro por base
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src import config  # noqa: E402
from src.retrieve import Recuperador  # noqa: E402


def ler_testset(cfg) -> list[dict]:
    p = config.caminho(cfg["avaliacao"]["testset"])
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def recall_at(rel: list[str], ranking: list[str], k: int) -> float:
    return len(set(rel) & set(ranking[:k])) / len(rel) if rel else 0.0


def rr(rel: list[str], ranking: list[str]) -> float:
    for i, t in enumerate(ranking, 1):
        if t in rel:
            return 1 / i
    return 0.0


def bootstrap_ic(x: list[float], n: int = 2000, seed: int = 42) -> tuple[float, float]:
    if not x:
        return (float("nan"), float("nan"))
    rnd = np.random.default_rng(seed)
    a = np.asarray(x)
    medias = a[rnd.integers(0, len(a), (n, len(a)))].mean(axis=1)
    return float(np.percentile(medias, 2.5)), float(np.percentile(medias, 97.5))


def mesmo_resultado(a, b) -> bool:
    """Critério do BIRD: os conjuntos de linhas são iguais (a ordem não conta)."""
    return set(map(tuple, a)) == set(map(tuple, b))


def avaliar(cfg, variante: str, testset: list[dict], ex: bool = False, nome: str | None = None,
            recuperador: Recuperador | None = None, llm=None) -> tuple[dict, list[dict]]:
    k = cfg["recuperacao"]["k_tabelas"]
    rec = recuperador or Recuperador(cfg, variante)
    det, t_rec = [], []
    for q in testset:
        t0 = time.perf_counter()
        r = rec(q["pergunta"], q["db_id"])
        t_rec.append(time.perf_counter() - t0)
        ranking = []                               # ranking completo de tabelas (até k_chunks)
        for c in r.chunks:
            t = f"{c['db_id']}.{c['tabela']}"
            if t not in ranking:
                ranking.append(t)
        d = {"id": q["id"], "tem_resposta": q["tem_resposta"], "multi_hop": q["multi_hop"],
             "top5": r.tabelas, "score_top1": round(r.score_top1, 4), "recusa": r.recusa}
        if q["tem_resposta"]:
            d["recall5"] = recall_at(q["tabelas_relevantes"], ranking, k)
            d["rr"] = rr(q["tabelas_relevantes"], ranking)
            d["cobertura"] = float(d["recall5"] == 1.0)
        det.append(d)
    resp = [d for d in det if d["tem_resposta"]]
    sem = [d for d in det if not d["tem_resposta"]]
    multi = [d for d in resp if d["multi_hop"]]
    r5 = [d["recall5"] for d in resp]
    lo, hi = bootstrap_ic(r5, seed=cfg["seed"])
    linha = {
        "configuracao": nome or variante,
        "recall@5": np.mean(r5) if r5 else float("nan"),
        "ic95": f"[{lo:.2f}; {hi:.2f}]",
        "recall@5_multi_hop": np.mean([d["recall5"] for d in multi]) if multi else float("nan"),
        "MRR": np.mean([d["rr"] for d in resp]) if resp else float("nan"),
        "cobertura_total": np.mean([d["cobertura"] for d in resp]) if resp else float("nan"),
        "recusa_correta": np.mean([d["recusa"] for d in sem]) if sem else float("nan"),
        "recusa_indevida": np.mean([d["recusa"] for d in resp]) if resp else float("nan"),
        "cos_top1_resp": np.mean([d["score_top1"] for d in resp]) if resp else float("nan"),
        "cos_top1_sem": np.mean([d["score_top1"] for d in sem]) if sem else float("nan"),
        "latencia_rec_ms": 1000 * float(np.median(t_rec)),
    }
    if ex:
        linha.update(avaliar_ex(cfg, rec, testset, det, llm))
    return linha, det


def avaliar_ex(cfg, rec: Recuperador, testset, det, llm=None) -> dict:
    from src.generate import RECUSA, criar_llm, executar, responder
    llm = llm or criar_llm(cfg)
    base = config.bird_dir(cfg)
    # para comparar com o BIRD é preciso o resultado completo, não só as 200 primeiras linhas
    cfg = {**cfg, "geracao": {**cfg["geracao"], "max_linhas": 10**6}}
    # O EX mede a geração: o limiar de cosseno fica desligado, senão as perguntas recusadas
    # antes do LLM contavam como erros de SQL. A recusa fica a cargo do LLM (SEM_RESPOSTA).
    limiar_original, rec.limiar = rec.limiar, float("-inf")
    acertos, lat, recusas_llm = [], [], []
    try:
        for q, d in zip(testset, det):
            r = responder(cfg, rec, llm, q["pergunta"], q["db_id"], q.get("evidence", ""))
            lat.append(r["latencia_s"])
            if not q["tem_resposta"]:
                recusas_llm.append(r["resultado"] == RECUSA)
                d.update(sql=r["sql"], recusa_llm=recusas_llm[-1])
                continue
            ok = False
            if isinstance(r["resultado"], list):
                gold = executar(config.db_path(base, q["db_id"]), q["sql"], 10**6,
                                cfg["geracao"]["timeout_s"] * 4)
                ok = mesmo_resultado(r["resultado"], gold)
            d.update(sql=r["sql"], ex=ok,
                     erro=r["resultado"] if isinstance(r["resultado"], str) else None)
            acertos.append(ok)
    finally:
        rec.limiar = limiar_original
    return {"EX": float(np.mean(acertos)) if acertos else float("nan"),
            "recusa_llm_correta": float(np.mean(recusas_llm)) if recusas_llm else float("nan"),
            "latencia_total_s": float(np.median(lat)) if lat else float("nan")}


def para_markdown(linhas: list[dict]) -> str:
    cols = list(linhas[0].keys())
    for l in linhas[1:]:
        cols += [c for c in l if c not in cols]
    fmt = lambda v: f"{v:.2f}" if isinstance(v, float) else ("—" if v is None else str(v))
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    out += ["| " + " | ".join(fmt(l.get(c)) for c in cols) + " |" for l in linhas]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variantes", nargs="*")
    ap.add_argument("--ex", action="store_true", help="gera e executa SQL (precisa do Ollama)")
    ap.add_argument("--sem-filtro", action="store_true", help="linha extra sem filtro por base")
    a = ap.parse_args()
    cfg = config.carregar()
    testset = ler_testset(cfg)
    pasta = config.caminho(cfg["avaliacao"]["resultados_dir"])
    pasta.mkdir(parents=True, exist_ok=True)
    idx = config.caminho(cfg["dados"]["index_dir"])
    variantes = a.variantes or [v for v in cfg["embeddings"]["variantes"]
                                if (idx / f"{v}.npy").exists()]
    linhas = []
    for v in variantes:
        try:
            rec = Recuperador(cfg, v)
            linha, det = avaliar(cfg, v, testset, a.ex, recuperador=rec)
            linhas.append(linha)
            with open(pasta / f"detalhe_{v}.jsonl", "w", encoding="utf-8") as f:
                for d in det:
                    f.write(json.dumps(d, ensure_ascii=False) + "\n")
            if a.sem_filtro and v == variantes[0]:
                cfg["recuperacao"]["filtrar_por_base"] = False
                linha2, _ = avaliar(cfg, v, testset, False, nome=f"{v} sem filtro por base",
                                    recuperador=rec)
                cfg["recuperacao"]["filtrar_por_base"] = True
                linhas.append(linha2)
        except Exception as e:
            print(f"[aviso] variante {v} falhou: {type(e).__name__}: {e}")
    if not linhas:
        sys.exit("Nenhuma variante avaliada. Correu python -m src.index?")
    md = para_markdown(linhas)
    cab = (f"# Ablação do bloco C\n\n{len(testset)} perguntas "
           f"({sum(q['tem_resposta'] for q in testset)} com resposta, "
           f"{sum(q['multi_hop'] for q in testset)} multi-hop, "
           f"{sum(not q['tem_resposta'] for q in testset)} sem resposta). "
           f"k_tabelas = {cfg['recuperacao']['k_tabelas']}, seed = {cfg['seed']}.\n\n")
    (pasta / "ablacao.md").write_text(cab + md + "\n", encoding="utf-8")
    with open(pasta / "ablacao.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(dict.fromkeys(c for l in linhas for c in l)))
        w.writeheader()
        w.writerows(linhas)
    print(md)
    print(f"\n-> {pasta / 'ablacao.md'}")


if __name__ == "__main__":
    main()
