"""Avaliação preliminar do agente de KPIs (Checkpoint 2).

Mede, para cada folha de exemplo:
  leitura      % de KPIs com sentido e perspetiva iguais ao gabarito (data/kpi/gabarito.json)
  perfil       top-3 de prioridades com o perfil da folha e com um perfil trocado (o perfil tem de mexer na ordem)
  agente (--llm)  passou na verificação? à 1.ª tentativa? n.º de tentativas, erros da 1.ª tentativa,
               ações finais, fontes citadas / recuperadas, latência

Uso:
  python eval/avaliar_kpi.py                    # só leitura + perfil (sem Ollama)
  python eval/avaliar_kpi.py --llm [--variante bge_m3]
Saída: results/kpi/avaliacao_preliminar.{md,csv,jsonl}
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from src import config  # noqa: E402
from src.kpi import avaliar as av  # noqa: E402
from src.kpi import folha as fl  # noqa: E402
from src.kpi.agente import AgenteKPI, criar_llm  # noqa: E402

PERFIL_TROCADO = {"empresa_a_loja.xlsx": ["Processos"], "empresa_b_fabrica.csv": ["Clientes", "Pessoas"]}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--llm", action="store_true")
    ap.add_argument("--variante")
    a = ap.parse_args(argv)
    cfg = config.carregar()
    gab = json.loads((RAIZ / "data/kpi/gabarito.json").read_text(encoding="utf-8"))
    llm = procurar = None
    if a.llm:
        from src.kpi.cli import criar_procurar
        llm = criar_llm(cfg)
        procurar = criar_procurar(cfg, a.variante or (cfg.get("kpi") or {}).get("variante", "bge_m3"))
    linhas = []
    for nome, g in gab.items():
        caminho = RAIZ / "data/kpi" / nome
        f = fl.ler(caminho, llm)
        kp = {k.nome: k for k in f.kpis}
        sent_ok = sum(kp[n].sentido == v["sentido"] for n, v in g.items() if n in kp)
        cat_ok = sum(kp[n].categoria == v["categoria"] for n, v in g.items() if n in kp)
        r1 = av.avaliar(f)
        f.perfil["prioridades"] = PERFIL_TROCADO.get(nome, [])
        r2 = av.avaliar(f)
        linha = {"folha": nome, "kpis_lidos": len(f.kpis), "kpis_gabarito": len(g),
                 "sentido_certo_%": round(100 * sent_ok / len(g), 1),
                 "perspetiva_certa_%": round(100 * cat_ok / len(g), 1),
                 "nota_final": r1["nota_final"],
                 "top3_perfil": "; ".join(r1["prioridades"][:3]),
                 "top3_perfil_trocado": "; ".join(r2["prioridades"][:3]),
                 "perfil_mudou_top3": r1["prioridades"][:3] != r2["prioridades"][:3]}
        if a.llm:
            t = time.time()
            res = AgenteKPI(cfg, llm, procurar).correr(caminho)
            ger = [p for p in res["traco"] if p["passo"] == "gerar+verificar"]
            citadas = {fid for r in res["recomendacoes"] for x in r["acoes"] for fid in x["fontes"]}
            linha.update({
                "verificacao_passou": res["verificacao"]["passou"],
                "passou_1a_tentativa": bool(ger) and not ger[0]["erros"],
                "tentativas": res["verificacao"]["tentativas"],
                "erros_1a_tentativa": " ; ".join(ger[0]["erros"]) if ger else "",
                "kpis_com_recomendacao": len(res["recomendacoes"]),
                "acoes": sum(len(r["acoes"]) for r in res["recomendacoes"]),
                "fontes_citadas": len(citadas), "fontes_recuperadas": len(res["fontes"]),
                "latencia_s": round(time.time() - t, 1)})
            (RAIZ / "results/kpi").mkdir(parents=True, exist_ok=True)
            from src.kpi.agente import relatorio_md
            (RAIZ / "results/kpi" / f"{Path(nome).stem}.md").write_text(relatorio_md(res), encoding="utf-8")
        linhas.append(linha)
        print(json.dumps(linha, ensure_ascii=False))

    out = config.caminho(cfg["avaliacao"]["resultados_dir"]) / "kpi"
    out.mkdir(parents=True, exist_ok=True)
    cols = list(dict.fromkeys(k for l in linhas for k in l))
    with open(out / "avaliacao_preliminar.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, cols)
        w.writeheader()
        w.writerows(linhas)
    with open(out / "avaliacao_preliminar.jsonl", "w", encoding="utf-8") as fh:
        for l in linhas:
            fh.write(json.dumps(l, ensure_ascii=False) + "\n")
    md = ["# Avaliação preliminar do agente de KPIs", "",
          f"Modelo: {cfg['geracao']['modelo']} (temperatura {cfg['geracao']['temperature']}, seed {cfg['seed']}). "
          f"Com LLM: {'sim' if a.llm else 'não'}.", "",
          "| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    md += ["| " + " | ".join(str(l.get(c, "")) for c in cols) + " |" for l in linhas]
    (out / "avaliacao_preliminar.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\nGuardado em {out}/avaliacao_preliminar.{{md,csv,jsonl}}")


if __name__ == "__main__":
    main()
