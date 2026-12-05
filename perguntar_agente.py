"""Pergunta ao agente único (S08, a baseline): mostra a trajetória e regista-a em logs/trajetorias.jsonl.

  python perguntar_agente.py kpi "Qual é a nota final da EDP e o que deve melhorar primeiro?"
"""
import importlib
import sys

from src.agente import correr_agente, registar

if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    projeto, pergunta = sys.argv[1], " ".join(sys.argv[2:])
    proj = importlib.import_module(f"src.agente_{projeto}")
    r = correr_agente(pergunta, proj.FERRAMENTAS, proj.SISTEMA)
    print(f"Pergunta: {pergunta}")
    for p in r["trajetoria"]:
        if p["pensamento"]:
            print(f"  [{p['passo']}] pensa: {p['pensamento'][:150]}")
        print(f"  [{p['passo']}] ação: {p['ferramenta']}({p['argumentos']})")
        print(f"      observação: {p['observacao'][:200]}")
    print(f"Resposta ({r['parou']}, {r['n_passos']} passos, {r['segundos']} s): {r['resposta']}")
    print(f"-> {registar(r, projeto)}")
