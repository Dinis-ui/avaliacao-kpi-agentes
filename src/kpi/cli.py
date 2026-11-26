"""python -m src.kpi avaliar <folha.xlsx|folha.csv> [--variante bge_m3] [--nota-alvo 80] [--so-nota]

Escreve results/kpi/<nome>.md (relatório) e results/kpi/<nome>.json (tudo, incluindo o traço do agente).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .. import config
from .agente import AgenteKPI, criar_llm, relatorio_md


def criar_procurar(cfg: dict, variante: str):
    from .. import web_docs
    from ..index import cliente, criar_embedder
    cli, emb = cliente(cfg), criar_embedder(cfg, variante)
    col = web_docs.nome_colecao(cfg, variante)
    if not cli.collection_exists(col):
        raise SystemExit(f"Não existe a coleção {col}. Corre primeiro:\n"
                         f"  python -m src.web_docs preparar\n  python -m src.web_docs indexar {variante}")
    return lambda pergunta, k: web_docs.procurar(cfg, variante, pergunta, k, cli=cli, embedder=emb)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m src.kpi")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("avaliar", help="avalia a folha de KPIs de uma empresa")
    p.add_argument("folha")
    p.add_argument("--variante", help="embeddings do RAG (por omissão: kpi.variante do config)")
    p.add_argument("--nota-alvo", type=float)
    p.add_argument("--so-nota", action="store_true", help="só a nota e as prioridades (sem LLM nem RAG)")
    p.add_argument("--saida", default=None, help="pasta de saída (por omissão results/kpi)")
    a = ap.parse_args(argv)
    cfg = config.carregar()
    o = cfg.get("kpi") or {}
    llm = procurar = None
    if not a.so_nota:
        llm = criar_llm(cfg)
        procurar = criar_procurar(cfg, a.variante or o.get("variante", "bge_m3"))
    res = AgenteKPI(cfg, llm, procurar).correr(a.folha, a.nota_alvo, a.so_nota)
    saida = config.caminho(a.saida or Path(cfg["avaliacao"]["resultados_dir"]) / "kpi")
    saida.mkdir(parents=True, exist_ok=True)
    nome = Path(a.folha).stem.replace(".perfil", "")
    md = relatorio_md(res)
    (saida / f"{nome}.md").write_text(md, encoding="utf-8")
    (saida / f"{nome}.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(md)
    print(f"\nGuardado em {saida / nome}.md e .json")


if __name__ == "__main__":
    main()
