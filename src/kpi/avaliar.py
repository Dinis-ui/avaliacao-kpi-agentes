"""Nota da empresa a partir dos KPIs. Só Python: o LLM nunca calcula nem altera números.

Atingimento de um KPI (0 = nada, 1 = meta cumprida):
  maior é melhor:  atual / meta
  menor é melhor:  meta / atual        (meta 0: 1 se atual <= 0, senão 0)
limitado a [0, 1]; passar a meta não compensa outros KPIs.

Nota do KPI = 100 × atingimento.   Nota final = média das notas pesada pelos pesos da folha.

Prioridade de melhoria = peso normalizado × lacuna (1 − atingimento) × fator do perfil,
com fator = `fator_prioridade` (1,5 por omissão) se a perspetiva do KPI é prioritária no perfil.
O perfil muda a ORDEM do que melhorar, não a nota (a nota é a da folha da empresa).

Plano para a nota alvo: percorre os KPIs por prioridade e, um a um, põe-nos na meta até a
nota final chegar à nota alvo. Diz quantos e quais chegam.
"""
from __future__ import annotations

from .folha import KPI, Folha


def atingimento(k: KPI) -> float:
    if k.sentido == "menor":
        if k.meta <= 0:
            a = 1.0 if k.atual <= k.meta else 0.0
        else:
            a = k.meta / k.atual if k.atual > 0 else 1.0
    else:
        if k.meta == 0:
            a = 1.0 if k.atual >= 0 else 0.0
        else:
            a = k.atual / k.meta
    return max(0.0, min(1.0, a))


def falta(k: KPI) -> float:
    """Quanto falta, na unidade do KPI, para chegar à meta (0 se já chegou)."""
    d = (k.meta - k.atual) if k.sentido == "maior" else (k.atual - k.meta)
    return max(0.0, d)


def _nota(itens: list[dict], ating: dict[str, float]) -> float:
    return sum(i["peso_norm"] * 100 * ating[i["nome"]] for i in itens)


def avaliar(folha: Folha, fator_prioridade: float = 1.5, nota_alvo: float | None = None) -> dict:
    total = sum(k.peso for k in folha.kpis) or 1.0
    prio = set(folha.perfil.get("prioridades") or [])
    itens = []
    for k in folha.kpis:
        a = atingimento(k)
        pn = k.peso / total
        fator = fator_prioridade if k.categoria in prio else 1.0
        itens.append({
            "nome": k.nome, "categoria": k.categoria, "unidade": k.unidade, "sentido": k.sentido,
            "atual": k.atual, "meta": k.meta, "peso": k.peso, "peso_norm": round(pn, 4),
            "atingimento": round(a, 4), "nota": round(100 * a, 1), "falta": round(falta(k), 4),
            "lacuna": round(1 - a, 4), "prioritario_no_perfil": fator > 1,
            "prioridade": round(pn * (1 - a) * fator, 4),
            "pontos_perdidos": round(100 * pn * (1 - a), 2),   # quanto sobe a nota final se cumprir a meta
            "deduzido": list(k.deduzido),
        })
    ating = {i["nome"]: i["atingimento"] for i in itens}
    final = round(_nota(itens, ating), 1)
    ordem = sorted(itens, key=lambda i: (-i["prioridade"], i["nome"]))

    por_cat: dict[str, list] = {}
    for i in itens:
        por_cat.setdefault(i["categoria"], []).append(i)
    categorias = {c: round(sum(i["peso_norm"] * i["nota"] for i in l) / sum(i["peso_norm"] for i in l), 1)
                  for c, l in por_cat.items() if sum(i["peso_norm"] for i in l) > 0}

    alvo = nota_alvo if nota_alvo is not None else folha.perfil.get("nota_alvo")
    plano = None
    if alvo is not None:
        sim, passos = dict(ating), []
        nota = final
        for i in ordem:
            if nota >= alvo:
                break
            if i["lacuna"] <= 0:
                continue
            sim[i["nome"]] = 1.0
            nota = round(_nota(itens, sim), 1)
            passos.append({"kpi": i["nome"], "nota_depois": nota})
        plano = {"nota_alvo": alvo, "atingida_ja": final >= alvo, "passos": passos,
                 "atingivel": nota >= alvo}
    return {"nota_final": final, "por_categoria": categorias, "kpis": itens,
            "prioridades": [i["nome"] for i in ordem if i["lacuna"] > 0],
            "plano": plano, "perfil": folha.perfil, "fator_prioridade": fator_prioridade}
