"""Ponto de entrada único.

  python -m src.cli preparar                 # esquema.json + chunks.jsonl + testset.jsonl
  python -m src.cli indexar [variantes...]   # embeddings + Qdrant embutido
  python -m src.cli perguntar "..." --db financial [--variante bge_m3]
  python -m src.cli apagar financial/district.A3   # direito ao apagamento (RGPD)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import chunk, config, ingest
from .index import apagar_documento, cliente, indexar


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m src.cli")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("preparar")
    p = sub.add_parser("indexar")
    p.add_argument("variantes", nargs="*")
    p = sub.add_parser("perguntar")
    p.add_argument("pergunta")
    p.add_argument("--db", required=True)
    p.add_argument("--evidence", default="")
    p.add_argument("--variante")
    p = sub.add_parser("apagar")
    p.add_argument("doc_id")
    a = ap.parse_args(argv)
    cfg = config.carregar()

    if a.cmd == "preparar":
        ingest.main(cfg)
        chunk.main(cfg)
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "eval"))
        import make_testset
        make_testset.main()
    elif a.cmd == "indexar":
        cli = cliente(cfg)
        for v in a.variantes or list(cfg["embeddings"]["variantes"]):
            try:
                indexar(cfg, v, cli)
            except Exception as e:
                print(f"[aviso] variante {v} falhou: {type(e).__name__}: {e}")
    elif a.cmd == "perguntar":
        from .generate import criar_llm, responder
        from .retrieve import Recuperador
        v = a.variante or next(iter(cfg["embeddings"]["variantes"]))
        r = responder(cfg, Recuperador(cfg, v), criar_llm(cfg), a.pergunta, a.db, a.evidence)
        print("Pergunta :", r["pergunta"])
        print("Top-5    :", ", ".join(r["tabelas"]), f"(cos top-1 = {r['score_top1']:.3f})")
        print("SQL      :", r["sql"])
        res = r["resultado"]
        print("Resultado:", res if isinstance(res, str) else res[:10])
        print(f"Latência : {r['latencia_s']:.1f} s")
    elif a.cmd == "apagar":
        n = apagar_documento(cfg, a.doc_id)
        print(f"{a.doc_id} apagado de {n} coleções")


if __name__ == "__main__":
    main()
