"""Agente de KPIs: leitura de folhas diferentes, nota em Python, perfil, RAG e ciclo de correção.
Sem rede nem Ollama: LLM falso e embedder de hash."""
import json
import sys
from pathlib import Path

import pytest

from src.kpi import agente as ag
from src.kpi import avaliar as av
from src.kpi import folha as fl

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "data" / "kpi"))
import gerar_exemplos  # noqa: E402


class Resp:
    def __init__(self, content):
        self.content = content


class LLMFalso:
    """Devolve as respostas da lista por ordem e guarda as conversas recebidas."""
    def __init__(self, respostas):
        self.respostas, self.recebido = list(respostas), []

    def invoke(self, msgs):
        self.recebido.append(msgs)
        return Resp(self.respostas.pop(0))


@pytest.fixture()
def exemplos(tmp_path):
    gerar_exemplos.empresa_a(tmp_path / "a.xlsx")
    gerar_exemplos.empresa_b(tmp_path / "b.csv")
    return tmp_path


def test_numeros_em_formatos_portugueses():
    assert fl.para_numero("12,5 %") == 12.5
    assert fl.para_numero("1.234,5") == 1234.5
    assert fl.para_numero("€ 30") == 30.0
    assert fl.para_numero("") is None


def test_le_duas_folhas_diferentes(exemplos):
    a = fl.ler(exemplos / "a.xlsx")
    b = fl.ler(exemplos / "b.csv")
    assert a.mapeamento["atual"] == "Valor atual" and a.mapeamento["meta"] == "Meta 2026"
    assert b.mapeamento["atual"] == "Resultado 2025" and b.mapeamento["meta"] == "Objetivo"
    assert b.mapeamento["peso"] == "Ponderação" and "sentido" not in b.mapeamento
    assert len(a.kpis) == 9 and len(b.kpis) == 8
    assert a.perfil["nota_alvo"] == 80 and b.perfil["nota_alvo"] == 85
    assert a.perfil["prioridades"] == ["Clientes", "Financeiro"]
    assert b.perfil["prioridades"] == ["Financeiro", "Processos"]
    sentidos = {k.nome: k.sentido for k in b.kpis}                # deduzidos pelo nome
    assert sentidos["Taxa de defeitos"] == "menor" and sentidos["Absentismo"] == "menor"
    assert sentidos["OEE (eficácia global do equipamento)"] == "maior"   # «cac» de eficácia não conta
    assert all("sentido" in k.deduzido for k in b.kpis)


def test_nota_calculada_a_mao(tmp_path):
    f = tmp_path / "x.csv"
    f.write_text("Indicador;Atual;Meta;Peso;Sentido\nVendas;80;100;3;maior\nCustos;50;40;1;menor\n"
                 "Extra;120;100;1;maior\n", encoding="utf-8")
    r = av.avaliar(fl.ler(f))
    # Vendas 0,8; Custos 40/50 = 0,8; Extra 1,2 -> limitado a 1. (3*80 + 1*80 + 1*100) / 5 = 84
    assert r["nota_final"] == 84.0
    assert r["prioridades"] == ["Vendas", "Custos"]             # Extra já cumpre
    assert [i["falta"] for i in r["kpis"]] == [20, 10, 0]


def test_perfil_muda_a_ordem_mas_nao_a_nota(exemplos):
    a = fl.ler(exemplos / "a.xlsx")
    r1 = av.avaliar(a)
    a.perfil["prioridades"] = ["Processos"]
    r2 = av.avaliar(a)
    assert r1["nota_final"] == r2["nota_final"]
    assert r1["prioridades"][0] != r2["prioridades"][0]
    assert r2["prioridades"][0] in ("Prazo médio de entrega", "Taxa de devoluções")


def test_plano_para_nota_alvo(exemplos):
    r = av.avaliar(fl.ler(exemplos / "a.xlsx"))
    assert r["plano"]["passos"] and r["plano"]["passos"][-1]["nota_depois"] >= 80
    assert r["plano"]["atingivel"]


def test_colunas_desconhecidas_pedem_llm_e_corrigem(tmp_path):
    f = tmp_path / "estranha.csv"
    f.write_text("Medida;Hoje;Quero chegar a;Importância\nClientes novos;40;50;2\nReclamações;12;8;1\n",
                 encoding="utf-8")
    llm = LLMFalso([
        json.dumps({"indicador": "Medida", "atual": "Agora", "meta": "Quero chegar a"}),   # errado
        json.dumps({"indicador": "Medida", "atual": "Hoje", "meta": "Quero chegar a", "peso": "Importância"}),
    ])
    with pytest.raises(ValueError):
        fl.ler(f)                                               # sem LLM não percebe
    folha = fl.ler(f, llm)
    assert folha.mapeamento["atual"] == "Hoje" and len(llm.recebido) == 2
    assert "não existe" in llm.recebido[1][0][1]                # o erro foi devolvido ao LLM
    assert {k.nome: k.sentido for k in folha.kpis}["Reclamações"] == "menor"


FONTES = [
    {"doc_id": "web/d1#0", "titulo": "Como aumentar o NPS", "url": "https://ex.org/nps",
     "texto": "Como aumentar o NPS\nInquéritos após a compra e resposta em 48 horas aumentam a satisfação.",
     "score": 0.8},
    {"doc_id": "web/d2#0", "titulo": "Reduzir o CAC", "url": "https://ex.org/cac",
     "texto": "Reduzir o CAC\nProgramas de referência baixam o custo de aquisição de cliente.", "score": 0.7},
]


def procurar_falso(pergunta, k):
    return FONTES[:k]


def _resposta(kpis, acao="Fazer inquéritos após a compra.", fontes=("F1",)):
    return json.dumps({"recomendacoes": [
        {"kpi": k, "diagnostico": "Está abaixo da meta.", "acoes": [{"acao": acao, "fontes": list(fontes)}]}
        for k in kpis]}, ensure_ascii=False)


def test_agente_ciclo_de_correcao(exemplos):
    cfg = {"kpi": {"n_recomendacoes": 2}}
    pedidos = ["Net Promoter Score (NPS)", "Custo de aquisição de cliente (CAC)"]
    llm = LLMFalso([
        _resposta(["NPS"]),                                                   # nome errado
        _resposta(pedidos, acao="Subir o NPS para 70 em 2 meses."),           # 70 inventado
        _resposta(pedidos, acao="Responder em 48 horas e criar programa de referência.", fontes=("F1", "F2")),
    ])
    res = ag.AgenteKPI(cfg, llm, procurar_falso).correr(exemplos / "a.xlsx")
    v = res["verificacao"]
    assert v["passou"] and v["tentativas"] == 3
    erros = [p["erros"] for p in res["traco"] if p["passo"] == "gerar+verificar"]
    assert any("não está na lista" in e for e in erros[0])
    assert any("70" in e for e in erros[1])                                 # número inventado apanhado
    assert [r["kpi"] for r in res["recomendacoes"]] == pedidos
    assert set(res["fontes"]) == {"F1", "F2"}
    md = ag.relatorio_md(res)
    assert "Nota final: 73,5" in md and "https://ex.org/nps" in md


def test_agente_retira_o_que_continua_errado(exemplos):
    cfg = {"kpi": {"n_recomendacoes": 1, "max_tentativas": 2}}
    ruim = _resposta(["Net Promoter Score (NPS)"], fontes=("F9",))
    llm = LLMFalso([ruim, ruim])
    res = ag.AgenteKPI(cfg, llm, procurar_falso).correr(exemplos / "a.xlsx")
    assert not res["verificacao"]["passou"] and res["recomendacoes"] == []


def test_so_nota_sem_llm(exemplos):
    res = ag.AgenteKPI({}, None, None).correr(exemplos / "b.csv", so_nota=True)
    assert res["recomendacoes"] == [] and res["avaliacao"]["nota_final"] > 0


def test_com_rag_de_verdade(cfg, tmp_path, exemplos):
    """Usa web_docs (coleção web_hash) como base de conhecimento do agente."""
    from src import web_docs
    from src.index import cliente
    pasta = tmp_path / "raw" / "web" / "kpi"
    pasta.mkdir(parents=True)
    docs = [{"id": "n1", "url": "https://ex.org/nps", "titulo": "NPS", "sha256": "1", "tema": "kpi",
             "texto": "O net promoter score NPS mede a lealdade dos clientes. Inquéritos e seguimento."},
            {"id": "c1", "url": "https://ex.org/cac", "titulo": "CAC", "sha256": "2", "tema": "kpi",
             "texto": "O custo de aquisição de cliente CAC desce com marketing de referência."}]
    (pasta / "documentos.jsonl").write_text("\n".join(json.dumps(d) for d in docs), encoding="utf-8")
    cfg["web"] = {"raw_dir": str(tmp_path / "raw" / "web")}
    web_docs.preparar(cfg)
    cli = cliente(cfg)
    web_docs.indexar(cfg, "hash", cli)
    procurar = lambda q, k: web_docs.procurar(cfg, "hash", q, k, cli=cli)   # noqa: E731
    cfg["kpi"] = {"n_recomendacoes": 1, "k_fontes": 2}
    llm = LLMFalso([_resposta(["Net Promoter Score (NPS)"], acao="Fazer inquéritos e seguimento.")])
    res = ag.AgenteKPI(cfg, llm, procurar).correr(exemplos / "a.xlsx")
    assert res["verificacao"]["passou"]
    assert "https://ex.org/nps" in [f["url"] for f in res["fontes"].values()]
