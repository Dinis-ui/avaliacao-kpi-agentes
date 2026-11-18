"""Ingestão: lê o esquema das bases BIRD (só leitura) e grava data/processed/esquema.json.

Para cada tabela guarda: DDL, colunas (tipo, PK, FK, descrição do BIRD), 3 linhas de
exemplo e, para as colunas categóricas, os valores distintos. Os textos passam por
normalização NFC [S02·d11].

Uso: python -m src.ingest
"""
from __future__ import annotations

import csv
import json
import sqlite3
import unicodedata
from pathlib import Path

from . import config


def nfc(s) -> str:
    return unicodedata.normalize("NFC", str(s)).strip()


def abrir_so_leitura(db: Path) -> sqlite3.Connection:
    # immutable=1: a pasta $MEIC_DADOS é só de leitura, o SQLite não tenta criar o -journal
    return sqlite3.connect(f"file:{db}?mode=ro&immutable=1", uri=True)


def ler_descricoes(db_dir: Path) -> dict[str, dict[str, str]]:
    """database_description/<tabela>.csv do BIRD -> {tabela: {coluna: descrição}}."""
    out: dict[str, dict[str, str]] = {}
    pasta = db_dir / "database_description"
    if not pasta.is_dir():
        return out
    for f in sorted(pasta.glob("*.csv")):
        texto = None
        for enc in ("utf-8-sig", "latin-1"):          # alguns CSV do BIRD não estão em UTF-8
            try:
                texto = f.read_text(encoding=enc)
                break
            except UnicodeDecodeError:
                continue
        if texto is None:
            continue
        cols: dict[str, str] = {}
        for row in csv.DictReader(texto.splitlines()):
            row = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
            nome = row.get("original_column_name", "")
            partes = [row.get("column_description", ""), row.get("value_description", "")]
            desc = " ".join(p for p in partes if p and p.lower() != "nan")
            if nome:
                cols[nome.lower()] = nfc(" ".join(desc.split()))[:300]
        out[f.stem.lower()] = cols
    return out


def esquema_base(db: Path, db_id: str, cfg: dict) -> dict:
    ch = cfg["chunking"]
    descr = ler_descricoes(db.parent)
    con = abrir_so_leitura(db)
    cur = con.cursor()
    tabelas = []
    for nome, ddl in cur.execute(
            "SELECT name, sql FROM sqlite_master WHERE type='table' "
            "AND name NOT LIKE 'sqlite_%' ORDER BY name").fetchall():
        q = f'"{nome}"'
        fks = {r[3]: f"{r[2]}.{r[4]}" for r in cur.execute(f"PRAGMA foreign_key_list({q})")}
        colunas = []
        for _cid, cnome, ctipo, _nn, _dflt, pk in cur.execute(f"PRAGMA table_info({q})").fetchall():
            col = {"nome": cnome, "tipo": ctipo or "", "pk": bool(pk), "fk": fks.get(cnome),
                   "descricao": descr.get(nome.lower(), {}).get(cnome.lower(), ""),
                   "valores": None}
            if (ctipo or "").upper() in ("TEXT", "") or "CHAR" in (ctipo or "").upper():
                n = cur.execute(f'SELECT COUNT(DISTINCT "{cnome}") FROM {q}').fetchone()[0]
                if 1 < n <= ch["max_valores_distintos"]:
                    vals = cur.execute(
                        f'SELECT DISTINCT "{cnome}" FROM {q} WHERE "{cnome}" IS NOT NULL '
                        f'ORDER BY 1 LIMIT {ch["max_valores_distintos"]}').fetchall()
                    col["valores"] = [nfc(v[0])[:ch["max_chars_valor"]] for v in vals]
            colunas.append(col)
        exemplo = cur.execute(f"SELECT * FROM {q} LIMIT {ch['linhas_exemplo']}").fetchall()
        n_linhas = cur.execute(f"SELECT COUNT(*) FROM {q}").fetchone()[0]
        tabelas.append({"nome": nome, "ddl": nfc(ddl or ""), "colunas": colunas,
                        "n_linhas": n_linhas,
                        "exemplo": [[nfc(v)[:ch["max_chars_valor"]] for v in r] for r in exemplo]})
    con.close()
    return {"db_id": db_id, "fonte": str(db), "tabelas": tabelas}


def main(cfg: dict | None = None) -> Path:
    cfg = cfg or config.carregar()
    base = config.bird_dir(cfg)
    esquemas = [esquema_base(config.db_path(base, d), d, cfg) for d in cfg["dados"]["bases"]]
    out = config.caminho(cfg["dados"]["processed_dir"]) / "esquema.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(esquemas, ensure_ascii=False, indent=1), encoding="utf-8")
    n_t = sum(len(e["tabelas"]) for e in esquemas)
    print(f"Esquema de {len(esquemas)} bases ({n_t} tabelas) -> {out}")
    return out


if __name__ == "__main__":
    main()
