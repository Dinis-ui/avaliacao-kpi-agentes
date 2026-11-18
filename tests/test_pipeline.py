import json

import numpy as np
import pytest

from src import chunk, config, ingest
from src.generate import SQLInseguro, executar, extrair_sql, responder, verificar_sql
from src.index import apagar_documento, cliente, indexar
from src.retrieve import Recuperador


class LLMFalso:
    def __init__(self, resposta):
        self.resposta = resposta

    def invoke(self, msgs):
        class M:
            content = self.resposta
        return M()


@pytest.fixture()
def indexado(cfg):
    ingest.main(cfg)
    chunk.main(cfg)
    cli = cliente(cfg)
    indexar(cfg, "hash", cli)
    return cfg, cli


def test_chunks_tem_metadados(indexado):
    cfg, _ = indexado
    cs = chunk.ler_chunks(cfg)
    obrig = {"doc_id", "fonte", "pagina", "seccao", "data_versao", "acesso", "hash", "texto"}
    assert all(obrig <= set(c) for c in cs)
    tipos = {c["tipo"] for c in cs}
    assert tipos == {"tabela", "valores"}
    regiao = next(c for c in cs if c["seccao"] == "customers.region")
    assert "Norte" in regiao["texto"] and "região do cliente" in regiao["texto"]  # CSV latin-1


def test_vetores_normalizados(indexado):
    cfg, _ = indexado
    E = np.load(config.caminho(cfg["dados"]["index_dir"]) / "hash.npy")
    assert np.allclose(np.linalg.norm(E, axis=1), 1, atol=1e-5)


def test_recuperacao_e_filtro(indexado):
    cfg, cli = indexado
    rec = Recuperador(cfg, "hash", cli)
    r = rec("orders status cancelled", "loja")
    assert "loja.orders" in r.tabelas[:2]
    assert len(r.tabelas) <= cfg["recuperacao"]["k_tabelas"]
    assert rec("orders", "outra_base").chunks == []        # filtro por db_id


def test_apagar_rgpd(indexado):
    cfg, cli = indexado
    rec = Recuperador(cfg, "hash", cli)
    assert any(c["doc_id"] == "loja/customers.region" for c in rec("region Norte", "loja").chunks)
    apagar_documento(cfg, "loja/customers.region", cli=cli)
    assert all(c["doc_id"] != "loja/customers.region" for c in rec("region Norte", "loja").chunks)


def test_guarda_sql():
    assert verificar_sql("SELECT 1;") == "SELECT 1"
    for mau in ["DROP TABLE x", "SELECT 1; DELETE FROM x", "UPDATE t SET a=1",
                "SELECT a FROM t WHERE b = 'V"]:          # aspas por fechar (TokenError)
        with pytest.raises(SQLInseguro):
            verificar_sql(mau)
    assert extrair_sql("<think>hmm</think>```sql\nSELECT 2;\n```") == "SELECT 2"


def test_responder_ponta_a_ponta(indexado):
    cfg, cli = indexado
    rec = Recuperador(cfg, "hash", cli)
    llm = LLMFalso("```sql\nSELECT COUNT(*) FROM orders WHERE status = 'cancelled'\n```")
    r = responder(cfg, rec, llm, "orders cancelled count", "loja")
    assert isinstance(r["resultado"], list) and r["resultado"][0][0] > 0
    r = responder(cfg, rec, LLMFalso("```sql\nDELETE FROM orders\n```"), "orders", "loja")
    assert str(r["resultado"]).startswith("ERRO")


def test_so_leitura(cfg):
    db = config.db_path(config.bird_dir(cfg), "loja")
    import sqlite3
    with pytest.raises(sqlite3.Error):
        executar(db, "INSERT INTO orders VALUES (999, 1, '2025-01-01', 'paid')")
