"""Gera as folhas de KPIs das duas empresas FICTÍCIAS usadas como exemplo (dados sintéticos, RGPD).

As duas folhas são de propósito diferentes, para o agente ter de se adaptar:
  empresa_a_loja.xlsx   loja online; colunas «Indicador | Perspetiva | Valor atual | Meta 2026 |
                        Peso (%) | Sentido | Unidade»; aba «Perfil».
  empresa_b_fabrica.csv fábrica; separador «;», vírgula decimal, colunas «KPI | Área | Resultado 2025 |
                        Objetivo | Ponderação» (SEM sentido nem unidade); perfil em empresa_b_fabrica.perfil.csv.

Uso: python data/kpi/gerar_exemplos.py
"""
import csv
from pathlib import Path

AQUI = Path(__file__).resolve().parent

A_KPIS = [  # indicador, perspetiva, atual, meta, peso, sentido, unidade
    ("Taxa de conversão", "Clientes", 1.8, 2.5, 15, "Maior é melhor", "%"),
    ("Valor médio da encomenda", "Financeiro", 42, 50, 10, "Maior é melhor", "€"),
    ("Custo de aquisição de cliente (CAC)", "Financeiro", 28, 20, 15, "Menor é melhor", "€"),
    ("Taxa de devoluções", "Processos", 9, 6, 10, "Menor é melhor", "%"),
    ("Net Promoter Score (NPS)", "Clientes", 31, 45, 15, "Maior é melhor", "pontos"),
    ("Taxa de recompra a 12 meses", "Clientes", 22, 30, 10, "Maior é melhor", "%"),
    ("Margem bruta", "Financeiro", 38, 40, 10, "Maior é melhor", "%"),
    ("Prazo médio de entrega", "Processos", 3.2, 2.0, 10, "Menor é melhor", "dias"),
    ("Horas de formação por trabalhador", "Pessoas", 14, 20, 5, "Maior é melhor", "h/ano"),
]
A_PERFIL = [
    ("Empresa", "LojaVerde Online (fictícia)"),
    ("Setor", "Comércio eletrónico de produtos ecológicos"),
    ("Dimensão", "Pequena empresa, 25 trabalhadores"),
    ("Prioridade estratégica", "Crescimento: ganhar e fidelizar clientes"),
    ("Nota alvo", 80),
]

B_KPIS = [  # KPI, área, resultado, objetivo, ponderação  (sem sentido: o agente deduz)
    ("OEE (eficácia global do equipamento)", "Processos", "61", "75", "20"),
    ("Taxa de defeitos", "Processos", "3,4", "2,0", "15"),
    ("Entregas a tempo (OTD)", "Clientes", "88", "95", "15"),
    ("Rotação de stock", "Financeiro", "5,5", "7,0", "10"),
    ("Absentismo", "Pessoas", "6,1", "4,0", "10"),
    ("Acidentes de trabalho com baixa", "Pessoas", "4", "1", "10"),
    ("Consumo de energia por tonelada", "Processos", "0,62", "0,55", "10"),
    ("Margem EBITDA", "Financeiro", "9,5", "12,0", "10"),
]
B_PERFIL = [
    ("Empresa", "Metalúrgica Lusa (fictícia)"),
    ("Setor", "Indústria metalomecânica, peças por encomenda"),
    ("Dimensão", "Média empresa, 180 trabalhadores"),
    ("Prioridade", "Reduzir custos e melhorar a qualidade"),
    ("Meta global", "85"),
]


def empresa_a(caminho: Path):
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "KPIs 2026"
    ws.append(["Painel de indicadores — LojaVerde Online"])
    ws.append([])
    ws.append(["Indicador", "Perspetiva", "Valor atual", "Meta 2026", "Peso (%)", "Sentido", "Unidade"])
    for r in A_KPIS:
        ws.append(list(r))
    wp = wb.create_sheet("Perfil")
    for r in A_PERFIL:
        wp.append(list(r))
    wb.save(caminho)


def empresa_b(caminho: Path):
    with open(caminho, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["KPI", "Área", "Resultado 2025", "Objetivo", "Ponderação"])
        w.writerows(B_KPIS)
    with open(caminho.with_suffix(".perfil.csv"), "w", newline="", encoding="utf-8") as f:
        csv.writer(f, delimiter=";").writerows(B_PERFIL)


if __name__ == "__main__":
    empresa_a(AQUI / "empresa_a_loja.xlsx")
    empresa_b(AQUI / "empresa_b_fabrica.csv")
    print("Escrito em", AQUI)
