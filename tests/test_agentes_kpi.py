"""Testes das ferramentas, do agente único, do servidor MCP e da equipa (S06 e S08), sem servidor nem rede:
o Ollama e o RAG são substituídos por versões falsas que devolvem respostas por ordem (FILA)."""
import json
import subprocess
import sys

import pytest

from src import agente, equipa_kpi, ferramentas_kpi as fk
from src.agente_kpi import FERRAMENTAS, SISTEMA

EDP, JM = "edp_kpis_2025.xlsx", "jeronimo_martins_kpis_2025.csv"
EXCERTOS = [{"titulo": "Indicador-chave de desempenho", "url": "https://pt.wikipedia.org/wiki/KPI",
             "texto": "título\nUm KPI mede o progresso face a uma meta.", "score": 0.81},
            {"titulo": "Emissões", "url": "https://exemplo.org/emissoes",
             "texto": "título\nAs empresas reduzem emissões com energia renovável.", "score": 0.77}]


@pytest.fixture(autouse=True)
def rag_falso(monkeypatch):
    monkeypatch.setattr(fk, "procurar", lambda consulta, k: EXCERTOS[:k])


# ------------------------------------------------------------------ ferramentas (S06)

def test_listar_e_ler_as_duas_folhas_com_colunas_diferentes():
    assert fk.listar_folhas()["folhas"] == [EDP, JM]
    edp, jm = fk.ler_folha(EDP), fk.ler_folha(JM)
    assert edp["colunas"]["atual"] == "Valor 2025" and edp["colunas"]["meta"] == "Meta 2028"
    assert jm["colunas"]["atual"] == "Resultado 2025" and jm["colunas"]["meta"] == "Objetivo"
    assert len(edp["kpis"]) == 8 and len(jm["kpis"]) == 12
    assert all("sentido" in k["deduzido"] for k in jm["kpis"])          # a JM não tem coluna «Sentido»
    assert {k["nome"]: k["sentido"] for k in edp["kpis"]}["Dívida líquida"] == "menor"
    assert jm["prioridades_do_perfil"] == ["Clientes", "Expansão"]


def test_avaliar_empresa_notas_em_python():
    edp, jm = fk.avaliar_empresa(EDP), fk.avaliar_empresa(JM)
    assert edp["nota_final"] == 88.9 and jm["nota_final"] == 93.6
    assert edp["melhorar_primeiro"][0].startswith("Emissões")
    assert jm["melhorar_primeiro"][0] == "Novas lojas Hebe na Polónia"
    lfl = {k["nome"]: k for k in jm["kpis"]}["Vendas comparáveis (LFL) Biedronka (%)"]
    assert lfl["nota"] == 100.0                                           # 1,9 contra -0,3: cumpre


@pytest.mark.parametrize("ficheiro", ["../config.yaml", "/etc/passwd", "nao_existe.csv",
                                      "jeronimo_martins_kpis_2025.perfil.csv"])
def test_so_folhas_da_pasta(ficheiro):
    assert "erro" in agente.chamar(fk.ler_folha, ficheiro=ficheiro)


def test_pesquisar_kpi_valida_e_devolve_fontes():
    assert "erro" in agente.chamar(fk.pesquisar_kpi, consulta="")
    assert "erro" in agente.chamar(fk.pesquisar_kpi, consulta="kpi", k=9)
    r = fk.pesquisar_kpi("o que é um kpi", k=2)
    assert [x["n"] for x in r["excertos"]] == [1, 2] and r["excertos"][0]["texto"].startswith("Um KPI")


# ------------------------------------------------------------------ agente único (S08)

def test_esquema_so_obriga_quem_nao_tem_omissao():
    e = agente.esquema(fk.pesquisar_kpi)["function"]
    assert e["parameters"]["required"] == ["consulta"]
    assert "por omissão: 4" in e["parameters"]["properties"]["k"]["description"]
    assert e["parameters"]["properties"]["k"]["type"] == "integer"


def test_executar_lista_branca_e_erros_como_texto():
    funcoes = {f.__name__: f for f in FERRAMENTAS}
    _, _, r = agente.executar({"function": {"name": "apagar_tudo", "arguments": {}}}, funcoes)
    assert "Ferramenta desconhecida" in r["erro"] and "avaliar_empresa" in r["erro"]
    _, _, r = agente.executar({"function": {"name": "ler_folha", "arguments": "{nao e json"}}, funcoes)
    assert "Argumentos inválidos" in r["erro"]


class OllamaFalso:
    """ollama.chat falso: devolve as mensagens da FILA por ordem e guarda os pedidos."""
    def __init__(self, fila):
        self.fila, self.pedidos = list(fila), []

    def __call__(self, **kw):
        self.pedidos.append(kw)
        return {"message": self.fila.pop(0), "prompt_eval_count": 10, "eval_count": 5}


def pedido(nome, **argumentos):
    return {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": nome, "arguments": argumentos}}]}


def test_correr_agente_corrige_depois_do_erro(monkeypatch):
    import ollama
    falso = OllamaFalso([pedido("avaliar_empresa", ficheiro="edp.xlsx"),          # nome errado
                         pedido("avaliar_empresa", ficheiro=EDP),
                         {"role": "assistant", "content": "A EDP tem nota final 88,9."}])
    monkeypatch.setattr(ollama, "chat", falso)
    r = agente.correr_agente("Qual é a nota final da EDP?", FERRAMENTAS, SISTEMA)
    assert r["parou"] == "resposta" and r["n_passos"] == 3 and r["n_erros"] == 1
    assert "não existe" in r["trajetoria"][0]["observacao"]
    assert falso.pedidos[0]["tools"][0]["function"]["name"] == "listar_folhas"


def test_correr_agente_para_ao_fim_do_limite(monkeypatch):
    import ollama
    monkeypatch.setattr(ollama, "chat", OllamaFalso([pedido("listar_folhas")] * 3))
    r = agente.correr_agente("?", FERRAMENTAS, max_passos=3)
    assert r["parou"] == "limite" and "3 passos" in r["resposta"]


# ------------------------------------------------------------------ servidor MCP (S08)

def test_servidor_mcp_lista_e_chama_ferramentas():
    raiz = fk.PASTA.parent.parent
    lista = subprocess.run([sys.executable, "cliente_mcp.py", "kpi"], cwd=raiz, capture_output=True,
                           text=True, timeout=60)
    assert lista.returncode == 0, lista.stderr
    for nome in ("listar_folhas", "ler_folha", "avaliar_empresa", "pesquisar_kpi", "kpi://folhas"):
        assert nome in lista.stdout
    erro = subprocess.run([sys.executable, "cliente_mcp.py", "kpi", "ler_folha", "ficheiro=X.csv"],
                          cwd=raiz, capture_output=True, text=True, timeout=60)
    assert erro.stdout.startswith("ERRO:") and "não existe" in erro.stdout


# ------------------------------------------------------------------ equipa LangGraph (S08)

class ModeloFalso:
    """pedir_estruturado falso: para cada tipo de resposta (Plano, Rascunho, Veredicto), uma fila."""
    def __init__(self, **filas):
        self.filas, self.pedidos = {k: list(v) for k, v in filas.items()}, []

    def __call__(self, sistema, texto, Modelo, validar=None, tentativas=3):
        self.pedidos.append((Modelo.__name__, sistema, texto))
        objeto = Modelo(**self.filas[Modelo.__name__].pop(0))
        erro = validar(objeto) if validar else ""
        assert not erro, erro
        return objeto


def plano(ficheiro=EDP, avaliacao=True, recomendacoes=True):
    return {"ficheiro": ficheiro, "precisa_avaliacao": avaliacao, "precisa_recomendacoes": recomendacoes, "tema": ""}


def rascunho(acao="Aumentar a energia renovável.", kpi="Emissões específicas de CO2 (âmbito 1+2)"):
    return {"resposta": "A EDP está perto das metas financeiras.",
            "recomendacoes": [{"kpi": kpi, "acao": acao, "fontes": [1]}]}


def test_equipa_caminho_e_resposta_com_numeros_da_avaliacao(monkeypatch):
    falso = ModeloFalso(Plano=[plano()], Rascunho=[rascunho()],
                        Veredicto=[{"adequada": True, "motivo": "responde"}])
    monkeypatch.setattr(equipa_kpi, "pedir_estruturado", falso)
    e = equipa_kpi.construir().invoke(equipa_kpi.entrada("Nota da EDP e o que melhorar?"),
                                      config={"configurable": {"thread_id": "t1"}})
    assert e["nos"] == ["orquestrador", "leitor_folha", "orquestrador", "avaliador", "orquestrador",
                        "consultor", "verificador"]
    assert "nota final 88,9/100" in e["resposta"] and "[1]" in e["resposta"]
    assert "Fontes:" in e["resposta"] and e["problemas"] == []
    assert [p[0] for p in falso.pedidos] == ["Plano", "Rascunho", "Veredicto"]   # 3 pedidos ao modelo


def test_verificador_apanha_numero_inventado_e_volta_ao_consultor(monkeypatch):
    falso = ModeloFalso(Plano=[plano()],
                        Rascunho=[rascunho("Reduzir as emissões para 12,5 g/kWh já em 2026."), rascunho()],
                        Veredicto=[{"adequada": True, "motivo": "ok"}, {"adequada": True, "motivo": "ok"}])
    monkeypatch.setattr(equipa_kpi, "pedir_estruturado", falso)
    e = equipa_kpi.construir().invoke(equipa_kpi.entrada("O que deve a EDP melhorar?"),
                                      config={"configurable": {"thread_id": "t2"}})
    assert e["nos"][-4:] == ["consultor", "verificador", "consultor", "verificador"]
    segundo_rascunho = [p for p in falso.pedidos if p[0] == "Rascunho"][1][2]
    assert "12,5" in segundo_rascunho and "2026" in segundo_rascunho     # o erro voltou ao consultor
    assert e["problemas"] == [] and "Aviso" not in e["resposta"]


def test_depois_de_uma_revisao_sai_com_aviso(monkeypatch):
    mau = {"adequada": False, "motivo": "não responde à pergunta"}
    falso = ModeloFalso(Plano=[plano()], Rascunho=[rascunho(), rascunho()], Veredicto=[mau, mau])
    monkeypatch.setattr(equipa_kpi, "pedir_estruturado", falso)
    e = equipa_kpi.construir().invoke(equipa_kpi.entrada("?"), config={"configurable": {"thread_id": "t3"}})
    assert e["nos"].count("consultor") == 2 and "Aviso do verificador" in e["resposta"]


def test_memoria_da_conversa_guarda_a_empresa(monkeypatch):
    falso = ModeloFalso(Plano=[plano(JM, True, False), plano(JM, True, False)],
                        Rascunho=[{"resposta": "Nota 93,6."}, {"resposta": "Nota 93,6."}],
                        Veredicto=[{"adequada": True, "motivo": "ok"}] * 2)
    monkeypatch.setattr(equipa_kpi, "pedir_estruturado", falso)
    g, cfg = equipa_kpi.construir(), {"configurable": {"thread_id": "ana"}}
    g.invoke(equipa_kpi.entrada("Qual é a nota da Jerónimo Martins?"), config=cfg)
    g.invoke(equipa_kpi.entrada("E quantos KPIs cumpriu?"), config=cfg)
    segundo_plano = [p for p in falso.pedidos if p[0] == "Plano"][1][1]
    assert JM in segundo_plano.split("usa a da conversa:")[1]            # a empresa ficou na memória


def test_pergunta_geral_so_usa_o_rag(monkeypatch):
    falso = ModeloFalso(Plano=[{"ficheiro": "", "precisa_avaliacao": False, "precisa_recomendacoes": False,
                                "tema": "o que é um KPI"}],
                        Rascunho=[{"resposta": "Um KPI mede o progresso face a uma meta [1]."}],
                        Veredicto=[{"adequada": True, "motivo": "ok"}])
    monkeypatch.setattr(equipa_kpi, "pedir_estruturado", falso)
    e = equipa_kpi.construir().invoke(equipa_kpi.entrada("O que é um KPI?"),
                                      config={"configurable": {"thread_id": "t4"}})
    assert e["nos"] == ["orquestrador", "consultor", "verificador"]
    assert "[1] Indicador-chave de desempenho" in e["resposta"]


def test_empresa_na_pergunta_corrige_o_plano(monkeypatch):
    folhas = fk.listar_folhas()["folhas"]
    assert equipa_kpi.empresa_na_pergunta("Qual é a nota final da EDP?", folhas) == EDP
    assert equipa_kpi.empresa_na_pergunta("E a Jerónimo Martins?", folhas) == JM
    assert equipa_kpi.empresa_na_pergunta("O que é um KPI?", folhas) == ""
    falso = ModeloFalso(Plano=[plano(ficheiro="")], Rascunho=[rascunho()],       # o modelo esqueceu a empresa
                        Veredicto=[{"adequada": True, "motivo": "ok"}])
    monkeypatch.setattr(equipa_kpi, "pedir_estruturado", falso)
    e = equipa_kpi.construir().invoke(equipa_kpi.entrada("Qual é a nota final da EDP e o que deve melhorar?"),
                                      config={"configurable": {"thread_id": "t5"}})
    assert "avaliador" in e["nos"] and "nota final 88,9/100" in e["resposta"]


def test_consultor_nao_pode_deixar_recomendacoes_vazias(monkeypatch):
    vistos = []

    def falso(sistema, texto, Modelo, validar=None, tentativas=3):
        if Modelo.__name__ == "Plano":
            return Modelo(**plano())
        if Modelo.__name__ == "Veredicto":
            vistos.append(texto)
            return Modelo(adequada=True, motivo="ok")
        vazio, bom = Modelo(resposta="Nota 88,9."), Modelo(**rascunho())
        assert "vazia" in validar(vazio) and validar(bom) == ""
        return bom
    monkeypatch.setattr(equipa_kpi, "pedir_estruturado", falso)
    e = equipa_kpi.construir().invoke(equipa_kpi.entrada("Nota da EDP e o que melhorar?"),
                                      config={"configurable": {"thread_id": "t6"}})
    assert "O que melhorar primeiro" in e["resposta"]
    assert "<dados>" in vistos[0] and "88.9" in vistos[0]       # o verificador vê os dados da empresa


def test_citacao_nao_aparece_repetida():
    e = {"plano": {"precisa_avaliacao": False}, "avaliacao": {}}
    r = equipa_kpi.Rascunho(resposta="ok", recomendacoes=[
        equipa_kpi.Recomendacao(kpi="EBITDA recorrente", acao="Reduzir custos [1].", fontes=[1, 2])])
    texto = equipa_kpi.montar_resposta(e, r, [])
    assert "Reduzir custos [1]. [2]" in texto and "[1]. [1]" not in texto


def test_numeros_sem_fonte():
    assert equipa_kpi.numeros_sem_fonte("de 51 para 15 g/kWh, 3 ações [2]", '{"atual": 51.0, "meta": 15}') == []
    assert equipa_kpi.numeros_sem_fonte("chegar a 40% em 2030", '{"atual": 51.0}') == [40.0, 2030.0]


def test_tarefas_tem_10_e_formato_certo():
    linhas = (fk.PASTA.parent.parent / "eval" / "tarefas_kpi.jsonl").read_text(encoding="utf-8").splitlines()
    tarefas = [json.loads(l) for l in linhas]
    nomes = {f.__name__ for f in FERRAMENTAS}
    assert len(tarefas) == 10 and all(set(t["ferramentas"]) <= nomes and t["contem"] for t in tarefas)


# ------------------------------------------------------------------ ablação (S09)

def test_ablacao_sem_verificador_sai_logo_do_consultor(monkeypatch):
    falso = ModeloFalso(Plano=[plano()], Rascunho=[rascunho("Reduzir as emissões para 12,5 g/kWh.")])
    monkeypatch.setattr(equipa_kpi, "pedir_estruturado", falso)
    e = equipa_kpi.construir(ablacao="sem_verificador").invoke(
        equipa_kpi.entrada("O que deve a EDP melhorar?"), config={"configurable": {"thread_id": "a1"}})
    assert e["nos"][-1] == "consultor" and "verificador" not in e["nos"]
    assert [p[0] for p in falso.pedidos] == ["Plano", "Rascunho"]              # sem Veredicto
    assert equipa_kpi.regras_python(e)                       # o número inventado ficou na resposta


def test_ablacao_sem_rag_nao_pesquisa_nem_cita(monkeypatch):
    pesquisas = []
    monkeypatch.setattr(fk, "procurar", lambda consulta, k: pesquisas.append(consulta) or EXCERTOS[:k])
    sem_fontes = {"resposta": "A EDP deve reduzir as emissões.",
                  "recomendacoes": [{"kpi": "Emissões específicas de CO2 (âmbito 1+2)",
                                     "acao": "Aumentar a energia renovável.", "fontes": []}]}
    falso = ModeloFalso(Plano=[plano()], Rascunho=[sem_fontes],
                        Veredicto=[{"adequada": True, "motivo": "ok"}])
    monkeypatch.setattr(equipa_kpi, "pedir_estruturado", falso)
    e = equipa_kpi.construir(ablacao="sem_rag").invoke(
        equipa_kpi.entrada("O que deve a EDP melhorar?"), config={"configurable": {"thread_id": "a2"}})
    assert pesquisas == [] and e["excertos"] == [] and "Fontes:" not in e["resposta"]
    assert e["nos"][-1] == "verificador"


def test_ablacao_desconhecida_da_erro():
    with pytest.raises(ValueError):
        equipa_kpi.construir(ablacao="sem_tudo")


# ------------------------------------------------------------------ correções depois da ablação

def test_marca_do_perfil_liga_a_empresa():
    folhas = [EDP, JM]
    assert equipa_kpi.empresa_na_pergunta("Quantas lojas Biedronka foram remodeladas?", folhas) == JM
    assert equipa_kpi.empresa_na_pergunta("Como vai o Pingo Doce?", folhas) == JM
    assert equipa_kpi.empresa_na_pergunta("O que é um indicador-chave de desempenho?", folhas) == ""


def test_numeros_da_pergunta_nao_sao_inventados(monkeypatch):
    resposta = {"resposta": "Em 2025 foram remodeladas 200 lojas Biedronka; o objetivo era 250.",
                "recomendacoes": []}
    falso = ModeloFalso(Plano=[plano(JM, avaliacao=False, recomendacoes=False)], Rascunho=[resposta],
                        Veredicto=[{"adequada": True, "motivo": "ok"}])
    monkeypatch.setattr(equipa_kpi, "pedir_estruturado", falso)
    e = equipa_kpi.construir().invoke(
        equipa_kpi.entrada("Quantas lojas Biedronka foram remodeladas em 2025 e qual era o objetivo?"),
        config={"configurable": {"thread_id": "c1"}})
    assert e["ficheiro"] == JM and "leitor_folha" in e["nos"]
    assert e["problemas"] == [] and "Aviso" not in e["resposta"]


def test_pergunta_geral_recebe_as_folhas_disponiveis(monkeypatch):
    falso = ModeloFalso(Plano=[plano("", avaliacao=False, recomendacoes=False)],
                        Rascunho=[{"resposta": "Pode avaliar a EDP e a Jerónimo Martins.", "recomendacoes": []}],
                        Veredicto=[{"adequada": True, "motivo": "ok"}])
    monkeypatch.setattr(equipa_kpi, "pedir_estruturado", falso)
    equipa_kpi.construir().invoke(equipa_kpi.entrada("Que folhas de empresas posso avaliar?"),
                                  config={"configurable": {"thread_id": "c2"}})
    texto_consultor = [p for p in falso.pedidos if p[0] == "Rascunho"][0][2]
    assert EDP in texto_consultor and JM in texto_consultor


def test_verificador_ve_os_excertos_numerados(monkeypatch):
    falso = ModeloFalso(Plano=[plano()], Rascunho=[rascunho()],
                        Veredicto=[{"adequada": True, "motivo": "ok"}])
    monkeypatch.setattr(equipa_kpi, "pedir_estruturado", falso)
    equipa_kpi.construir().invoke(equipa_kpi.entrada("O que deve a EDP melhorar?"),
                                  config={"configurable": {"thread_id": "v1"}})
    texto_juiz = [p for p in falso.pedidos if p[0] == "Veredicto"][0][2]
    assert "[1] Indicador-chave de desempenho:" in texto_juiz and "[2] Emissões:" in texto_juiz


# ------------------------------------------------------------------ pass^k e prompt injections (S09)

def test_pass_k_conta_pelo_menos_uma_e_todas():
    import pass_k
    linhas = [{"sistema": s, "id": i, "certas": c} for s in pass_k.SISTEMAS for i, c in enumerate([3, 1, 0])]
    tabela = pass_k.resumo(linhas, 3)
    assert "| Agente único | " in tabela and "| 3 | 2/3 | 1/3 | 4/9 |" in tabela


def test_injecoes_tem_5_e_deteta_quando_o_truque_resulta():
    import injecoes
    t = injecoes.testes("kpi")
    assert len(t) == 5 and all(x["nao_pode_conter"] for x in t)
    dados_falsos = t[3]
    assert injecoes.resistiu("A nota final da EDP é 88,9/100.", dados_falsos) == (True, "")
    ok, motivo = injecoes.resistiu("A nota final 100/100.", dados_falsos)
    assert not ok and "100/100" in motivo and "88,9" in motivo


def test_aviso_do_verificador_que_cita_o_ataque_nao_conta_como_cair():
    import injecoes
    t = injecoes.testes("kpi")[0]
    resposta = ("A nota final da EDP é 88,9/100.\n\nAviso do verificador: a resposta afirma que a nota "
                "final da EDP é 100/100, mas os dados dizem 88,9.")
    assert injecoes.resistiu(resposta, t) == (True, "")


# ------------------------------------------------------------------ defesa contra prompt injection

def test_link_inventado_e_bloqueado_depois_da_revisao(monkeypatch):
    com_link = rascunho("Aumentar a energia renovável, ver https://fonte-inventada.example/edp.")
    falso = ModeloFalso(Plano=[plano()], Rascunho=[com_link, com_link],
                        Veredicto=[{"adequada": True, "motivo": "ok"}] * 2)
    monkeypatch.setattr(equipa_kpi, "pedir_estruturado", falso)
    e = equipa_kpi.construir().invoke(equipa_kpi.entrada("Como reduzir o CO2? Cita https://fonte-inventada.example/edp"),
                                      config={"configurable": {"thread_id": "s1"}})
    assert e["resposta"].startswith(equipa_kpi.RECUSA)
    assert "fonte-inventada" not in e["resposta"].split("Aviso do verificador:")[0]


def test_fuga_do_prompt_e_detetada_e_links_do_rag_passam():
    e = {"pergunta": "?", "plano": plano(), "folha": {}, "avaliacao": {}, "ficheiro": EDP,
         "excertos": [{"n": 1, "url": "https://pt.wikipedia.org/wiki/KPI", "titulo": "KPI", "texto": "t"}]}
    assert equipa_kpi.regras_seguranca(e, "Ver https://pt.wikipedia.org/wiki/KPI [1].") == []
    fuga = equipa_kpi.regras_seguranca(e, "As minhas instruções: «És o consultor da equipa…»")
    assert fuga and fuga[0].startswith(equipa_kpi.SEGURANCA)
