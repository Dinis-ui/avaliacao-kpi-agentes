"""Chunking do esquema: um chunk por tabela e um chunk por coluna categórica.

  * chunk de tabela  = DDL + descrição das colunas + 3 linhas de exemplo
  * chunk de valores = tabela.coluna + descrição + lista de valores distintos

Cada linha de chunks.jsonl tem os metadados mínimos do guia [S02·d11]: doc_id, fonte,
pagina, seccao, data_versao, acesso, hash, texto (+ db_id, tabela, tipo).

Uso: python -m src.chunk
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from . import config

DATA_VERSAO = "BIRD dev (Li et al., 2023)"


def texto_tabela(db_id: str, t: dict) -> str:
    linhas = [f"Base: {db_id} | Tabela: {t['nome']} ({t['n_linhas']} linhas)", t["ddl"], "Colunas:"]
    for c in t["colunas"]:
        extra = []
        if c["pk"]:
            extra.append("PK")
        if c["fk"]:
            extra.append(f"FK -> {c['fk']}")
        if c["descricao"]:
            extra.append(c["descricao"])
        linhas.append(f"- {c['nome']} ({c['tipo']}){': ' + '; '.join(extra) if extra else ''}")
    if t["exemplo"]:
        nomes = [c["nome"] for c in t["colunas"]]
        linhas.append("Exemplo de linhas: " + " | ".join(nomes))
        linhas += ["  " + " | ".join(r) for r in t["exemplo"]]
    return "\n".join(linhas)


def texto_valores(db_id: str, t: dict, c: dict) -> str:
    desc = f" — {c['descricao']}" if c["descricao"] else ""
    return (f"Base: {db_id} | Coluna categórica {t['nome']}.{c['nome']} ({c['tipo']}){desc}\n"
            f"Valores possíveis: {', '.join(c['valores'])}")


def _chunk(db_id: str, fonte: str, tabela: str, tipo: str, seccao: str, texto: str) -> dict:
    return {
        "doc_id": f"{db_id}/{seccao}",
        "fonte": fonte,
        "pagina": None,                       # não se aplica a uma base de dados
        "seccao": seccao,
        "data_versao": DATA_VERSAO,
        "acesso": "publico",                  # BIRD: CC BY-SA 4.0, dados públicos
        "hash": hashlib.sha256(texto.encode()).hexdigest()[:16],
        "texto": texto,
        "db_id": db_id,
        "tabela": tabela,
        "tipo": tipo,
    }


def fazer_chunks(esquemas: list[dict]) -> list[dict]:
    chunks = []
    for e in esquemas:
        for t in e["tabelas"]:
            chunks.append(_chunk(e["db_id"], e["fonte"], t["nome"], "tabela", t["nome"],
                                 texto_tabela(e["db_id"], t)))
            for c in t["colunas"]:
                if c["valores"]:
                    chunks.append(_chunk(e["db_id"], e["fonte"], t["nome"], "valores",
                                         f"{t['nome']}.{c['nome']}", texto_valores(e["db_id"], t, c)))
    return chunks


def main(cfg: dict | None = None) -> Path:
    cfg = cfg or config.carregar()
    pasta = config.caminho(cfg["dados"]["processed_dir"])
    esquemas = json.loads((pasta / "esquema.json").read_text(encoding="utf-8"))
    chunks = fazer_chunks(esquemas)
    out = pasta / "chunks.jsonl"
    with open(out, "w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    n_tab = sum(c["tipo"] == "tabela" for c in chunks)
    print(f"{len(chunks)} chunks ({n_tab} de tabela, {len(chunks) - n_tab} de valores) -> {out}")
    return out


def ler_chunks(cfg: dict) -> list[dict]:
    p = config.caminho(cfg["dados"]["processed_dir"]) / "chunks.jsonl"
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


if __name__ == "__main__":
    main()
