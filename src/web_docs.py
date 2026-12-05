"""Documentos recolhidos da web (scraper recolha_tema.py) -> chunks -> índice próprio.

O índice do esquema (src/index.py) fica igual. Os documentos web vão para uma coleção
separada (web_<variante>) no mesmo Qdrant embutido, com os mesmos embedders e os mesmos
metadados mínimos dos chunks do esquema [S02·d11]: doc_id, fonte, pagina, seccao,
data_versao, acesso, hash, texto (+ db_id="web", tipo="web", url, titulo, documento).

Entrada: data/raw/web/<tema>/documentos.jsonl (saída do recolha_tema.py com --saida).

Uso:
  python -m src.web_docs preparar                 # documentos.jsonl -> data/processed/chunks_web.jsonl
  python -m src.web_docs indexar [variantes...]   # embeddings + coleção web_<variante>
  python -m src.web_docs procurar "o que é um KPI?" [-k 5] [--variante bge_m3]
  python -m src.web_docs apagar <id do documento> # direito ao apagamento (RGPD)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

from . import config
from .index import _id, cliente, criar_embedder

PADRAO = {"raw_dir": "data/raw/web", "bloco_chars": 1500, "sobreposicao": 200,
          "min_relevancia": 0.0, "colecao_prefixo": "web"}


def opcoes(cfg: dict) -> dict:
    return {**PADRAO, **(cfg.get("web") or {})}


def ler_documentos(cfg: dict) -> list[dict]:
    o = opcoes(cfg)
    pasta = config.caminho(o["raw_dir"])
    docs, vistos = [], set()
    for f in sorted(pasta.rglob("documentos.jsonl")):
        for linha in f.read_text(encoding="utf-8").splitlines():
            if not linha.strip():
                continue
            d = json.loads(linha)
            if d.get("sha256") in vistos or float(d.get("relevancia") or 0) < o["min_relevancia"]:
                continue
            vistos.add(d.get("sha256"))
            docs.append(d)
    return docs


def dividir(texto: str, tamanho: int, sobreposicao: int) -> list[str]:
    """Blocos de ~tamanho caracteres, cortados em parágrafos (ou frases, se o parágrafo for longo)."""
    partes: list[str] = []
    for p in re.split(r"\n\s*\n", texto):
        p = p.strip()
        if not p:
            continue
        if len(p) <= tamanho:
            partes.append(p)
        else:
            partes += [s.strip() for s in re.split(r"(?<=[.!?])\s+", p) if s.strip()]
    blocos, atual = [], ""
    for p in partes:
        while len(p) > tamanho:                     # frase enorme (tabelas, listas sem pontuação)
            blocos.append(p[:tamanho])
            p = p[tamanho - sobreposicao:]
        if atual and len(atual) + len(p) + 2 > tamanho:
            blocos.append(atual)
            atual = atual[-sobreposicao:].split(" ", 1)[-1] if sobreposicao else ""
        atual = f"{atual}\n\n{p}" if atual else p
    if atual:
        blocos.append(atual)
    return blocos


def fazer_chunks(docs: list[dict], tamanho: int, sobreposicao: int) -> list[dict]:
    chunks = []
    for d in docs:
        titulo = d.get("titulo") or d.get("url", "")
        for i, b in enumerate(dividir(d.get("texto", ""), tamanho, sobreposicao)):
            texto = f"{titulo}\n{b}"                   # o título dá contexto a cada bloco
            chunks.append({
                "doc_id": f"web/{d['id']}#{i}",
                "fonte": d.get("url_final") or d.get("url"),
                "pagina": None,
                "seccao": f"bloco {i}",
                "data_versao": d.get("data_publicacao") or d.get("data_recolha", "")[:10],
                "acesso": "publico",                  # o scraper só recolhe conteúdo de acesso livre
                "hash": hashlib.sha256(texto.encode()).hexdigest()[:16],
                "texto": texto,
                "db_id": "web", "tabela": "", "tipo": "web",
                "documento": d["id"], "url": d.get("url"), "titulo": titulo,
                "licenca": d.get("licenca", ""), "tema": d.get("tema", ""),
            })
    return chunks


def caminho_chunks(cfg: dict) -> Path:
    return config.caminho(cfg["dados"]["processed_dir"]) / "chunks_web.jsonl"


def preparar(cfg: dict) -> Path:
    o = opcoes(cfg)
    docs = ler_documentos(cfg)
    chunks = fazer_chunks(docs, o["bloco_chars"], o["sobreposicao"])
    out = caminho_chunks(cfg)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    print(f"{len(docs)} documentos web -> {len(chunks)} chunks -> {out}")
    return out


def nome_colecao(cfg: dict, variante: str) -> str:
    return f"{opcoes(cfg)['colecao_prefixo']}_{variante}"


def indexar(cfg: dict, variante: str, cli=None, embedder=None, lote: int = 256) -> dict:
    from qdrant_client import models as qm
    chunks = [json.loads(l) for l in caminho_chunks(cfg).read_text(encoding="utf-8").splitlines() if l.strip()]
    if not chunks:
        raise ValueError("chunks_web.jsonl vazio: correr primeiro 'preparar'")
    emb = embedder or criar_embedder(cfg, variante)
    cli = cli or cliente(cfg)
    col = nome_colecao(cfg, variante)
    if cli.collection_exists(col):
        cli.delete_collection(col)
    h = cfg["indice"]["hnsw"]
    for i in range(0, len(chunks), lote):              # por lotes: memória constante
        parte = chunks[i:i + lote]
        E = emb.passagens([c["texto"] for c in parte])
        if i == 0:
            cli.create_collection(
                col, vectors_config=qm.VectorParams(size=E.shape[1], distance=qm.Distance.COSINE),
                hnsw_config=qm.HnswConfigDiff(m=h["M"], ef_construct=h["ef_construction"]))
        cli.upsert(col, points=[qm.PointStruct(id=_id(c["doc_id"]), vector=E[j].tolist(), payload=c)
                                for j, c in enumerate(parte)])
        print(f"  {min(i + lote, len(chunks))}/{len(chunks)} chunks", flush=True)
    info = {"variante": variante, "colecao": col, "chunks": len(chunks)}
    print(json.dumps(info, ensure_ascii=False))
    return info


def procurar(cfg: dict, variante: str, pergunta: str, k: int = 5, cli=None, embedder=None) -> list[dict]:
    emb = embedder or criar_embedder(cfg, variante)
    cli = cli or cliente(cfg)
    q = emb.consultas([pergunta])[0]
    res = cli.query_points(nome_colecao(cfg, variante), query=q.tolist(), limit=k, with_payload=True).points
    return [{**p.payload, "score": float(p.score)} for p in res]


def apagar(cfg: dict, documento: str, cli=None) -> int:
    from qdrant_client import models as qm
    cli = cli or cliente(cfg)
    n = 0
    for v in cfg["embeddings"]["variantes"]:
        col = nome_colecao(cfg, v)
        if cli.collection_exists(col):
            cli.delete(col, points_selector=qm.FilterSelector(filter=qm.Filter(must=[
                qm.FieldCondition(key="documento", match=qm.MatchValue(value=documento))])))
            n += 1
    return n


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m src.web_docs")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("preparar")
    p = sub.add_parser("indexar")
    p.add_argument("variantes", nargs="*")
    p = sub.add_parser("procurar")
    p.add_argument("pergunta")
    p.add_argument("-k", type=int, default=5)
    p.add_argument("--variante")
    p = sub.add_parser("apagar")
    p.add_argument("documento")
    a = ap.parse_args(argv)
    cfg = config.carregar()
    if a.cmd == "preparar":
        preparar(cfg)
    elif a.cmd == "indexar":
        cli = cliente(cfg)
        for v in a.variantes or list(cfg["embeddings"]["variantes"]):
            try:
                indexar(cfg, v, cli)
            except Exception as e:
                print(f"[aviso] variante {v} falhou: {type(e).__name__}: {e}")
    elif a.cmd == "procurar":
        v = a.variante or next(iter(cfg["embeddings"]["variantes"]))
        for i, c in enumerate(procurar(cfg, v, a.pergunta, a.k), 1):
            print(f"{i}. {c['score']:.3f}  {c['titulo'][:70]}  [{c['url']}]")
            print("   " + c["texto"].split("\n", 1)[-1][:200].replace("\n", " "))
    elif a.cmd == "apagar":
        print(f"{a.documento} apagado de {apagar(cfg, a.documento)} coleções")


if __name__ == "__main__":
    main()
