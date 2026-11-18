import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "eval"))
import curva_ef  # noqa: E402
import make_testset  # noqa: E402
import run_eval  # noqa: E402

from src import chunk, config, ingest  # noqa: E402
from src.index import cliente, indexar  # noqa: E402
from src.retrieve import Recuperador  # noqa: E402


def test_metricas_exemplo_dos_diapositivos():
    # [R, N, R, N, N] com 3 relevantes -> recall@5 = 0,67 e RR = 1 [S03·d19]
    rel, ranking = ["a", "b", "c"], ["a", "x", "b", "y", "z"]
    assert round(run_eval.recall_at(rel, ranking, 5), 2) == 0.67
    assert run_eval.rr(rel, ranking) == 1.0
    assert run_eval.rr(["b"], ["x", "b"]) == 0.5
    assert run_eval.mesmo_resultado([(1,), (2,)], [(2,), (1,)])


def test_tabelas_do_sql():
    sql = "WITH t AS (SELECT * FROM orders) SELECT c.name FROM customers c JOIN t ON 1"
    assert set(make_testset.tabelas_do_sql(sql, {"orders", "customers"})) == {"orders", "customers"}


def test_testset_e_ablacao(cfg):
    ingest.main(cfg)
    chunk.main(cfg)
    qs = make_testset.construir(cfg)
    assert len(qs) == 10 and sum(not q["tem_resposta"] for q in qs) == 4
    assert sum(q["multi_hop"] for q in qs) >= 3
    config.caminho(cfg["avaliacao"]["testset"]).write_text(
        "\n".join(json.dumps(q, ensure_ascii=False) for q in qs))
    cli = cliente(cfg)
    indexar(cfg, "hash", cli)
    linha, det = run_eval.avaliar(cfg, "hash", qs, recuperador=Recuperador(cfg, "hash", cli))
    assert 0 <= linha["recall@5"] <= 1
    assert linha["recusa_correta"] == 1.0          # as sem resposta são de outras bases
    assert "| configuracao |" in run_eval.para_markdown([linha])


def test_curva_ef():
    rnd = np.random.default_rng(0)
    X = curva_ef.normalizar(rnd.normal(size=(2000, 32)))
    linhas = curva_ef.curva(X, X[:50], [4, 16], [8, 64], 10, 40, "teste")
    r = {(l["M"], l["ef_search"]): l["recall_indice@10"] for l in linhas}
    assert r[(16, 64)] >= r[(4, 8)]
    assert r[(16, 64)] > 0.9


def test_curva_ef_main_e_run_eval_main(cfg, monkeypatch):
    ingest.main(cfg)
    chunk.main(cfg)
    make_testset.main()
    indexar(cfg, "hash", cliente(cfg))
    import gc
    gc.collect()                                   # o Qdrant embutido só aceita um cliente
    monkeypatch.setattr(sys, "argv", ["run_eval.py", "--sem-filtro"])
    run_eval.main()
    res = config.caminho(cfg["avaliacao"]["resultados_dir"])
    assert "sem filtro por base" in (res / "ablacao.md").read_text()
    monkeypatch.setattr(sys, "argv", ["curva_ef.py", "--variante", "hash", "--n", "3000"])
    curva_ef.main()
    assert (res / "curva_ef_search_hash.png").exists()


def test_ex_ignora_limiar_e_mede_recusa_do_llm(cfg):
    from test_pipeline import LLMFalso
    ingest.main(cfg)
    chunk.main(cfg)
    qs = make_testset.construir(cfg)
    cli = cliente(cfg)
    indexar(cfg, "hash", cli)
    rec = Recuperador(cfg, "hash", cli)
    rec.limiar = 2.0                          # limiar impossível: recusaria tudo antes do LLM
    linha, det = run_eval.avaliar(cfg, "hash", qs, ex=True, recuperador=rec,
                                  llm=LLMFalso("SEM_RESPOSTA"))
    assert rec.limiar == 2.0                  # o limiar original é reposto
    assert linha["recusa_llm_correta"] == 1.0
    assert linha["EX"] == 0.0 and all("ex" in d for d in det if d["tem_resposta"])
