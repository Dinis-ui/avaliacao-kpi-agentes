"""Documentos do scraper (recolha_tema.py) -> chunks -> coleção web_<variante>. Sem rede."""
import json

from src import web_docs
from src.index import cliente


def _docs(cfg, tmp_path):
    pasta = tmp_path / "raw" / "web" / "bi-gestao"
    pasta.mkdir(parents=True)
    kpi = "Um indicador-chave de desempenho (KPI) mede o progresso face a um objetivo. " * 40
    roi = "O retorno do investimento (ROI) compara o lucro com o custo do investimento. " * 5
    docs = [
        {"id": "a1", "url": "https://ex.org/kpi", "titulo": "KPI", "texto": kpi, "sha256": "h1",
         "relevancia": 1.0, "data_recolha": "2026-11-21T10:00:00+00:00", "tema": "bi"},
        {"id": "a2", "url": "https://ex.org/roi", "titulo": "ROI", "texto": roi, "sha256": "h2",
         "relevancia": 0.9, "data_publicacao": "2024-01-01", "tema": "bi"},
        {"id": "a3", "url": "https://ex.org/copia", "titulo": "KPI", "texto": kpi, "sha256": "h1",
         "relevancia": 1.0, "tema": "bi"},                       # duplicado: ignorado
    ]
    (pasta / "documentos.jsonl").write_text("\n".join(json.dumps(d) for d in docs), encoding="utf-8")
    cfg["web"] = {"raw_dir": str(tmp_path / "raw" / "web"), "bloco_chars": 800, "sobreposicao": 100}
    return cfg


def test_dividir_respeita_tamanho():
    texto = "\n\n".join(["Frase curta. " * 20] * 10)
    blocos = web_docs.dividir(texto, 500, 50)
    assert len(blocos) > 3 and all(len(b) <= 500 + 60 for b in blocos)


def test_preparar_indexar_procurar_apagar(cfg, tmp_path):
    cfg = _docs(cfg, tmp_path)
    web_docs.preparar(cfg)
    cs = [json.loads(l) for l in web_docs.caminho_chunks(cfg).read_text(encoding="utf-8").splitlines()]
    obrig = {"doc_id", "fonte", "pagina", "seccao", "data_versao", "acesso", "hash", "texto"}
    assert all(obrig <= set(c) for c in cs)
    assert {c["documento"] for c in cs} == {"a1", "a2"}          # sem o duplicado
    assert sum(c["documento"] == "a1" for c in cs) > 1           # texto longo -> vários blocos
    cli = cliente(cfg)
    web_docs.indexar(cfg, "hash", cli)
    r = web_docs.procurar(cfg, "hash", "retorno do investimento lucro custo", k=3, cli=cli)
    assert r[0]["documento"] == "a2" and r[0]["url"] == "https://ex.org/roi"
    assert web_docs.apagar(cfg, "a2", cli) == 1
    r = web_docs.procurar(cfg, "hash", "retorno do investimento lucro custo", k=50, cli=cli)
    assert all(c["documento"] != "a2" for c in r)
