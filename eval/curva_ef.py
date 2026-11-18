"""Curva recall do índice vs. ef_search no HNSW, com os vetores do meu índice.

«Recall do índice» = fração dos k vizinhos verdadeiros (pesquisa exata) que o HNSW
devolve [S02·d21]. Não confundir com o Recall@5 das tabelas (run_eval.py), que mede
se a resposta certa está nos resultados.

O índice do esquema é pequeno (centenas de vetores), e aí o HNSW acerta quase sempre.
Por isso há duas curvas:
  1. «real»: os vetores do esquema, com as perguntas do testset e os próprios chunks
     como consultas;
  2. «alargado»: os mesmos vetores multiplicados até --n vetores (cópias com ruído
     gaussiano, renormalizadas), para ver a curva com um N realista.

O Qdrant embutido faz pesquisa exata, por isso a curva usa FAISS IndexHNSWFlat com os
mesmos M / ef_construction / ef_search [S02·d23]. Num servidor Qdrant seria
SearchParams(hnsw_ef=...).

Uso: python eval/curva_ef.py [--variante e5_com_prefixos] [--n 50000]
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


def normalizar(v):
    return (v / np.linalg.norm(v, axis=1, keepdims=True)).astype("float32")


def alargar(E: np.ndarray, n: int, sigma: float, seed: int) -> np.ndarray:
    rnd = np.random.default_rng(seed)
    base = E[rnd.integers(0, len(E), n - len(E))]
    # sigma = norma esperada do ruído (por coordenada: sigma/sqrt(d))
    ruido = rnd.normal(0, sigma / np.sqrt(E.shape[1]), base.shape).astype("float32")
    return np.vstack([E, normalizar(base + ruido)])


def curva(X: np.ndarray, Q: np.ndarray, Ms, efs, k: int, ef_c: int, cenario: str) -> list[dict]:
    import faiss
    faiss.omp_set_num_threads(4)                  # limite de 4 núcleos por aluno
    exato = faiss.IndexFlatIP(X.shape[1])
    exato.add(X)
    _, verdade = exato.search(Q, k)
    t0 = time.perf_counter()
    exato.search(Q, k)
    ms_exato = 1000 * (time.perf_counter() - t0) / len(Q)
    linhas = []
    for M in Ms:
        idx = faiss.IndexHNSWFlat(X.shape[1], M, faiss.METRIC_INNER_PRODUCT)
        idx.hnsw.efConstruction = ef_c
        t0 = time.perf_counter()
        idx.add(X)
        t_build = time.perf_counter() - t0
        for ef in efs:
            idx.hnsw.efSearch = max(ef, k)
            t0 = time.perf_counter()
            _, I = idx.search(Q, k)
            ms = 1000 * (time.perf_counter() - t0) / len(Q)
            rec = np.mean([len(set(I[i]) & set(verdade[i])) / k for i in range(len(Q))])
            linhas.append({"cenario": cenario, "N": len(X), "M": M, "ef_search": ef,
                           f"recall_indice@{k}": round(float(rec), 4),
                           "ms_por_consulta": round(ms, 4), "ms_exata": round(ms_exato, 4),
                           "s_construcao": round(t_build, 2)})
            print(linhas[-1])
    return linhas


def grafico(linhas: list[dict], k: int, out: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cenarios = list(dict.fromkeys(l["cenario"] for l in linhas))
    fig, axs = plt.subplots(1, len(cenarios), figsize=(5.5 * len(cenarios), 4), squeeze=False)
    for ax, cen in zip(axs[0], cenarios):
        sub = [l for l in linhas if l["cenario"] == cen]
        for M in sorted({l["M"] for l in sub}):
            s = [l for l in sub if l["M"] == M]
            ax.plot([l["ef_search"] for l in s], [l[f"recall_indice@{k}"] for l in s],
                    marker="o", label=f"M = {M}")
        ax.set_xscale("log", base=2)
        ax.set_xlabel("ef_search")
        ax.set_ylabel(f"recall do índice @{k}")
        ax.set_title(f"{cen} (N = {sub[0]['N']:,})".replace(",", " "))
        ax.grid(alpha=.3)
        ax.legend()
    fig.tight_layout()
    fig.savefig(out, dpi=150)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variante")
    ap.add_argument("--n", type=int, default=50_000, help="N do cenário alargado (0 = não fazer)")
    ap.add_argument("--sigma", type=float, default=0.4, help="norma do ruído das cópias")
    a = ap.parse_args()
    cfg = config.carregar()
    v = a.variante or next(iter(cfg["embeddings"]["variantes"]))
    ix = cfg["indice"]
    idx = config.caminho(cfg["dados"]["index_dir"])
    X = np.load(idx / f"{v}.npy").astype("float32")
    k = min(ix["curva_k"], len(X))
    # consultas: perguntas do testset (embebidas como query) + todos os chunks
    Q = X.copy()
    ts = config.caminho(cfg["avaliacao"]["testset"])
    if ts.exists():
        from src.index import criar_embedder
        try:
            perguntas = [json.loads(l)["pergunta"] for l in ts.read_text().splitlines() if l.strip()]
            Q = np.vstack([criar_embedder(cfg, v).consultas(perguntas), X])
        except Exception as e:
            print(f"[aviso] sem embeddings das perguntas ({e}); uso só os chunks como consultas")
    linhas = curva(X, Q, ix["curva_M"], ix["curva_ef_search"], k, ix["hnsw"]["ef_construction"], "real")
    if a.n and a.n > len(X):
        Xg = alargar(X, a.n, a.sigma, cfg["seed"])
        rnd = np.random.default_rng(cfg["seed"] + 1)
        Qg = normalizar(Q[rnd.integers(0, len(Q), 500)] + rnd.normal(0, a.sigma / np.sqrt(X.shape[1]), (500, X.shape[1])))
        linhas += curva(Xg, Qg, ix["curva_M"], ix["curva_ef_search"], k,
                        ix["hnsw"]["ef_construction"], "alargado")
    pasta = config.caminho(cfg["avaliacao"]["resultados_dir"])
    pasta.mkdir(parents=True, exist_ok=True)
    with open(pasta / f"curva_ef_search_{v}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)
    grafico(linhas, k, pasta / f"curva_ef_search_{v}.png")
    print(f"-> {pasta}/curva_ef_search_{v}.csv e .png")


if __name__ == "__main__":
    main()
