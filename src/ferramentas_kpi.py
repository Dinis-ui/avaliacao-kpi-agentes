"""Ferramentas do projeto (diapositivos S06): ler a folha de KPIs de uma empresa, avaliá-la e
pesquisar no RAG como melhorar cada indicador.

Quatro ferramentas, cada uma com as quatro partes da S06 (nome, descrição, parâmetros, validação):
  listar_folhas()                  que empresas há em data/kpi/
  ler_folha(ficheiro)              KPIs e perfil da empresa (cada empresa chama as colunas de outra forma)
  avaliar_empresa(ficheiro)        nota de cada KPI, nota final e o que melhorar primeiro (só Python)
  pesquisar_kpi(consulta, k)       excertos dos documentos sobre KPIs recolhidos pelo scraper (RAG)

Segurança mínima (S06): só leitura (as folhas nunca são alteradas), entradas validadas (só nomes de
ficheiros que existem na pasta, nada de «../»), limites (k <= 8, texto dos excertos cortado) e erros
com uma mensagem que diz como corrigir o pedido.
"""
from __future__ import annotations

import csv
import re
import unicodedata
from pathlib import Path

from . import config

PASTA = config.RAIZ / "data" / "kpi"
EXTENSOES = (".xlsx", ".csv")
MAX_K = 8
MAX_CHARS_EXCERTO = 700

# Nomes que cada coluna pode ter (exemplos das duas folhas: «Valor 2025» e «Resultado 2025»).
SINONIMOS = {
    "indicador": ["indicador", "kpi", "metrica", "nome"],
    "atual": ["valor atual", "atual", "real", "resultado", "valor"],
    "meta": ["meta", "objetivo", "alvo", "target"],
    "peso": ["peso", "ponderacao"],
    "sentido": ["sentido"],
    "unidade": ["unidade"],
    "categoria": ["perspetiva", "categoria", "area"],
}
OBRIGATORIOS = ("indicador", "atual", "meta")

# Quando a folha não diz o sentido: estas palavras indicam «menor é melhor».
MENOR_E_MELHOR = ["divida", "emiss", "custo", "defeit", "devolu", "reclama", "atraso", "prazo",
                  "absentismo", "acidente", "desperdicio", "consumo", "erro", "falha"]

# Palavras do perfil -> perspetiva prioritária (o perfil muda a ORDEM do que melhorar, não a nota).
PRIORIDADES = {
    "Financeiro": ["financeir", "rentab", "lucro", "divida", "custo"],
    "Clientes": ["cliente", "vendas", "crescer", "crescimento"],
    "Sustentabilidade": ["renovav", "emiss", "sustentab", "descarboniz", "clima"],
    "Expansão": ["loja", "expans", "abertura", "remodela"],
    "Acionistas": ["acionista", "dividend"],
    "Processos": ["eficien", "qualidade", "processo"],
    "Pessoas": ["pessoas", "talento", "seguranca"],
}
FATOR_PRIORIDADE = 1.5


# ------------------------------------------------------------------ auxiliares (não são ferramentas)

def normalizar(s) -> str:
    """Sem acentos, minúsculas, só letras, números e espaços."""
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9%]+", " ", s)).strip()


def para_numero(v):
    """'12,5' -> 12.5; '-0,3' -> -0.3; 5 -> 5.0; vazio -> None."""
    if v is None or v == "":
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = re.sub(r"[^0-9,.\-]", "", str(v))
    if "," in s and "." in s:            # 1.234,5
        s = s.replace(".", "").replace(",", ".")
    s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def caminho_folha(ficheiro: str) -> Path:
    """Valida o nome do ficheiro: só ficheiros da pasta data/kpi/, sem caminhos."""
    nome = str(ficheiro or "").strip()
    if not nome or "/" in nome or "\\" in nome or ".." in nome:
        raise ValueError(f"Nome de ficheiro inválido: «{ficheiro}». Use só o nome, por exemplo "
                         f"um de: {', '.join(listar_folhas()['folhas'])}")
    p = PASTA / nome
    if p.suffix.lower() not in EXTENSOES or nome.endswith(".perfil.csv") or not p.exists():
        raise ValueError(f"A folha «{nome}» não existe. Folhas disponíveis: "
                         f"{', '.join(listar_folhas()['folhas'])}")
    return p


def _linhas(p: Path) -> tuple[list[list], list[list]]:
    """Linhas da folha de KPIs e linhas do perfil (aba «Perfil» ou ficheiro <nome>.perfil.csv)."""
    if p.suffix.lower() == ".xlsx":
        from openpyxl import load_workbook
        wb = load_workbook(p, data_only=True, read_only=True)
        abas = [n for n in wb.sheetnames if not normalizar(n).startswith("perfil")]
        perfil = [n for n in wb.sheetnames if normalizar(n).startswith("perfil")]
        kpis = [list(r) for r in wb[abas[0]].iter_rows(values_only=True)]
        return kpis, [list(r) for r in wb[perfil[0]].iter_rows(values_only=True)] if perfil else []

    def ler_csv(q: Path) -> list[list]:
        texto = q.read_text(encoding="utf-8-sig")
        sep = ";" if ";" in texto.splitlines()[0] else ","     # em Portugal o Excel grava com «;»
        return [r for r in csv.reader(texto.splitlines(), delimiter=sep)]
    perfil = p.with_name(p.stem + ".perfil.csv")
    return ler_csv(p), ler_csv(perfil) if perfil.exists() else []


def mapear_colunas(cabecalho: list) -> dict:
    """campo -> índice da coluna. Nome igual vence «começa por»: «Objetivo» vence «Origem do objetivo»."""
    candidatos = []
    for j, h in enumerate(cabecalho):
        n = normalizar(h)
        for campo, nomes in SINONIMOS.items():
            for s in nomes:
                if n == s:
                    candidatos.append((2, campo, j))
                elif n.startswith(s + " "):
                    candidatos.append((1, campo, j))
    mapa, usadas = {}, set()
    for _, campo, j in sorted(candidatos, key=lambda c: -c[0]):
        if campo not in mapa and j not in usadas:
            mapa[campo], _ = j, usadas.add(j)
    return mapa


def ler_sentido(v) -> str | None:
    n = normalizar(v)
    if n.startswith("menor"):
        return "menor"
    if n.startswith("maior"):
        return "maior"
    return None


def deduzir_sentido(nome: str) -> str:
    n = normalizar(nome)
    return "menor" if any(re.search(rf"\b{p}", n) for p in MENOR_E_MELHOR) else "maior"


def prioridades_do_perfil(texto: str) -> list[str]:
    n = normalizar(texto)
    return [cat for cat, palavras in PRIORIDADES.items() if any(p in n for p in palavras)]


def atingimento(atual: float, meta: float, sentido: str) -> float:
    """0 = nada, 1 = meta cumprida. Passar a meta não compensa outros KPIs."""
    if (sentido == "maior" and atual >= meta) or (sentido == "menor" and atual <= meta):
        return 1.0
    if meta <= 0 or atual <= 0:        # metas ou valores negativos/zero: ou cumpre ou não
        return 0.0
    a = atual / meta if sentido == "maior" else meta / atual
    return max(0.0, min(1.0, a))


# ------------------------------------------------------------------ ferramentas

def listar_folhas() -> dict:
    """Lista as folhas de KPIs das empresas que se podem avaliar.

    Args:
        (sem parâmetros)
    """
    folhas = sorted(p.name for p in PASTA.iterdir()
                    if p.suffix.lower() in EXTENSOES and not p.name.endswith(".perfil.csv"))
    return {"folhas": folhas}


def ler_folha(ficheiro: str) -> dict:
    """Lê a folha de KPIs de uma empresa: o perfil e, para cada KPI, o valor atual, a meta, o peso e o sentido.

    Args:
        ficheiro: nome da folha em data/kpi (ex.: edp_kpis_2025.xlsx); ver listar_folhas.
    """
    p = caminho_folha(ficheiro)
    linhas, linhas_perfil = _linhas(p)
    i = next((i for i, r in enumerate(linhas)
              if sum(1 for c in r if c not in (None, "") and para_numero(c) is None) >= 3), None)
    if i is None:
        raise ValueError(f"A folha «{p.name}» não tem uma linha de cabeçalho (>= 3 colunas com nome).")
    cabecalho = linhas[i]
    mapa = mapear_colunas(cabecalho)
    falta = [c for c in OBRIGATORIOS if c not in mapa]
    if falta:
        raise ValueError(f"Não encontrei as colunas {falta} nos cabeçalhos {cabecalho}.")

    def celula(r, campo):
        j = mapa.get(campo)
        return r[j] if j is not None and j < len(r) else None

    kpis, avisos = [], []
    for r in linhas[i + 1:]:
        nome = str(celula(r, "indicador") or "").strip()
        atual, meta = para_numero(celula(r, "atual")), para_numero(celula(r, "meta"))
        if not nome:
            continue
        if atual is None or meta is None:
            avisos.append(f"KPI «{nome}» ignorado: falta o valor atual ou a meta.")
            continue
        deduzido = []
        peso = para_numero(celula(r, "peso"))
        if peso is None:
            peso = 1.0
            deduzido.append("peso")
        sentido = ler_sentido(celula(r, "sentido"))
        if sentido is None:
            sentido = deduzir_sentido(nome)
            deduzido.append("sentido")
        kpis.append({"nome": nome, "atual": atual, "meta": meta, "peso": peso, "sentido": sentido,
                     "unidade": str(celula(r, "unidade") or "").strip(),
                     "categoria": str(celula(r, "categoria") or "Outros").strip(), "deduzido": deduzido})
    perfil = {str(r[0]).strip(): str(r[1]).strip() for r in linhas_perfil
              if len(r) >= 2 and r[0] not in (None, "") and r[1] not in (None, "")}
    texto_prioridade = next((v for k, v in perfil.items() if normalizar(k).startswith("prioridade")), "")
    return {"ficheiro": p.name, "perfil": perfil,
            "prioridades_do_perfil": prioridades_do_perfil(texto_prioridade),
            "colunas": {c: str(cabecalho[j]) for c, j in mapa.items()}, "kpis": kpis, "avisos": avisos}


def avaliar_empresa(ficheiro: str) -> dict:
    """Avalia a empresa: nota de 0 a 100 de cada KPI, nota final e a ordem do que melhorar (de acordo com o perfil).

    Args:
        ficheiro: nome da folha em data/kpi (ex.: jeronimo_martins_kpis_2025.csv); ver listar_folhas.
    """
    f = ler_folha(ficheiro)
    total = sum(k["peso"] for k in f["kpis"]) or 1.0
    itens = []
    for k in f["kpis"]:
        a = atingimento(k["atual"], k["meta"], k["sentido"])
        peso = k["peso"] / total
        fator = FATOR_PRIORIDADE if k["categoria"] in f["prioridades_do_perfil"] else 1.0
        falta = (k["meta"] - k["atual"]) if k["sentido"] == "maior" else (k["atual"] - k["meta"])
        itens.append({**{c: k[c] for c in ("nome", "categoria", "atual", "meta", "unidade", "sentido")},
                      "nota": round(100 * a, 1), "cumpre_meta": a >= 1.0,
                      "falta": round(max(0.0, falta), 4),
                      "pontos_perdidos": round(100 * peso * (1 - a), 1),
                      "prioridade": round(peso * (1 - a) * fator, 4)})
    nota_final = round(sum(100 * k["peso"] / total * atingimento(k["atual"], k["meta"], k["sentido"])
                           for k in f["kpis"]), 1)
    ordem = sorted((i for i in itens if not i["cumpre_meta"]), key=lambda i: (-i["prioridade"], i["nome"]))
    return {"ficheiro": f["ficheiro"], "empresa": f["perfil"].get("Empresa", f["ficheiro"]),
            "nota_final": nota_final, "kpis_na_meta": sum(i["cumpre_meta"] for i in itens),
            "n_kpis": len(itens), "prioridades_do_perfil": f["prioridades_do_perfil"],
            "melhorar_primeiro": [i["nome"] for i in ordem], "kpis": itens}


def pesquisar_kpi(consulta: str, k: int = 4) -> dict:
    """Pesquisa nos documentos sobre indicadores-chave de desempenho (KPI) recolhidos da web e devolve excertos com fonte.

    Args:
        consulta: o que procurar, em poucas palavras (ex.: como reduzir a dívida líquida).
        k: número de excertos a devolver, de 1 a 8.
    """
    consulta = str(consulta or "").strip()
    if not consulta:
        raise ValueError("A consulta está vazia: diga o que procurar.")
    if len(consulta) > 300:
        raise ValueError("A consulta é longa demais (máx. 300 caracteres): use poucas palavras.")
    if not 1 <= int(k) <= MAX_K:
        raise ValueError(f"k tem de estar entre 1 e {MAX_K}.")
    resultados = procurar(consulta, int(k))
    return {"consulta": consulta, "excertos": [
        {"n": n, "titulo": c.get("titulo", ""), "url": c.get("url", ""),
         "texto": c.get("texto", "").split("\n", 1)[-1][:MAX_CHARS_EXCERTO],
         "score": round(float(c.get("score", 0)), 3)}
        for n, c in enumerate(resultados, 1)]}


_RAG = {}


def procurar(consulta: str, k: int) -> list[dict]:
    """O RAG do bloco C: coleção web_<variante> (src/web_docs.py), com o embedder do config.yaml."""
    from . import web_docs
    from .index import cliente, criar_embedder
    if not _RAG:
        cfg = config.carregar()
        variante = (cfg.get("kpi") or {}).get("variante") or next(iter(cfg["embeddings"]["variantes"]))
        _RAG.update(cfg=cfg, variante=variante, cli=cliente(cfg), emb=criar_embedder(cfg, variante))
        if not _RAG["cli"].collection_exists(web_docs.nome_colecao(cfg, variante)):
            _RAG.clear()
            raise ValueError("O índice dos documentos KPI não existe: correr primeiro "
                             "python -m src.web_docs preparar e python -m src.web_docs indexar")
    return web_docs.procurar(_RAG["cfg"], _RAG["variante"], consulta, k, cli=_RAG["cli"], embedder=_RAG["emb"])
