"""Recuperação densa sobre o esquema: pergunta -> top-k chunks -> top-5 tabelas.

Os chunks de valores (tabela.coluna) contam para a tabela a que pertencem: uma pergunta
sobre «clientes de Praga» encontra district.A3 e, por arrasto, a tabela district.
Filtro de payload por db_id, feito dentro do índice [S02·d24].

Uso: python -m src.retrieve "pergunta" --db financial
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field

from . import config
from .index import cliente, criar_embedder, nome_colecao


@dataclass
class Recuperacao:
    tabelas: list[str]                    # "db.tabela", por ordem, sem repetidos
    chunks: list[dict] = field(default_factory=list)   # payload + score
    score_top1: float = 0.0
    recusa: bool = False


class Recuperador:
    def __init__(self, cfg: dict, variante: str, cli=None, embedder=None):
        self.cfg, self.variante = cfg, variante
        self.cli = cli or cliente(cfg)
        self.emb = embedder or criar_embedder(cfg, variante)
        self.col = nome_colecao(cfg, variante)
        self.limiar = config.limiar(cfg, variante)

    def __call__(self, pergunta: str, db_id: str | None = None) -> Recuperacao:
        from qdrant_client import models as qm
        r = self.cfg["recuperacao"]
        q = self.emb.consultas([pergunta])[0]
        filtro = None
        if db_id and r.get("filtrar_por_base", True):
            filtro = qm.Filter(must=[qm.FieldCondition(key="db_id", match=qm.MatchValue(value=db_id))])
        res = self.cli.query_points(self.col, query=q.tolist(), limit=r["k_chunks"],
                                    query_filter=filtro, with_payload=True).points
        chunks = [{**p.payload, "score": float(p.score)} for p in res]
        tabelas: list[str] = []
        for c in chunks:
            t = f"{c['db_id']}.{c['tabela']}"
            if t not in tabelas:
                tabelas.append(t)
        top1 = chunks[0]["score"] if chunks else 0.0
        return Recuperacao(tabelas[: r["k_tabelas"]], chunks, top1, top1 < self.limiar)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pergunta")
    ap.add_argument("--db")
    ap.add_argument("--variante", default=None)
    a = ap.parse_args()
    cfg = config.carregar()
    v = a.variante or next(iter(cfg["embeddings"]["variantes"]))
    rec = Recuperador(cfg, v)(a.pergunta, a.db)
    for i, c in enumerate(rec.chunks[:10], 1):
        print(f"{i:2d}. {c['score']:.3f}  {c['doc_id']}  ({c['tipo']})")
    print("Top tabelas:", rec.tabelas, "| recusa:", rec.recusa)


if __name__ == "__main__":
    main()
