"""Fixture: um «BIRD» de brincar com a base de demonstração loja, embedder de hash e
LLM falso. Assim os testes correm sem rede, sem BIRD e sem Ollama."""
import json
import shutil
import sys
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
DEMO = RAIZ / "tests" / "dados"


@pytest.fixture()
def cfg(tmp_path, monkeypatch):
    bird = tmp_path / "BIRD" / "dev"
    (bird / "dev_databases" / "loja" / "database_description").mkdir(parents=True)
    shutil.copy(DEMO / "loja.sqlite", bird / "dev_databases" / "loja" / "loja.sqlite")
    (bird / "dev_databases" / "loja" / "database_description" / "customers.csv").write_text(
        "original_column_name,column_name,column_description,data_format,value_description\n"
        "region,region,região do cliente,text,Norte Centro Sul\n", encoding="latin-1")
    shutil.copy(DEMO / "dev.json", bird / "dev.json")
    c = yaml.safe_load((RAIZ / "config.yaml").read_text(encoding="utf-8"))
    c["dados"].update(bird_dir=str(bird), bases=["loja"], processed_dir=str(tmp_path / "proc"),
                      index_dir=str(tmp_path / "idx"))
    c["embeddings"]["variantes"] = {"hash": {"tipo": "hash"}}
    c["recuperacao"]["limiar_recusa"] = {"padrao": 0.05}
    c["avaliacao"].update(testset=str(tmp_path / "testset.jsonl"), n_respondiveis=6,
                          min_multi_hop=3, resultados_dir=str(tmp_path / "res"))
    c["indice"].update(curva_M=[4, 16], curva_ef_search=[8, 32], curva_k=5)
    p = tmp_path / "config.yaml"
    p.write_text(yaml.safe_dump(c, allow_unicode=True), encoding="utf-8")
    monkeypatch.setenv("RAG_CONFIG", str(p))
    from src import config
    return config.carregar(p)
