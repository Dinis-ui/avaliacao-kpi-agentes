"""Desenha a arquitetura da equipa (S08): escreve docs/grafo_<proj>.md com a figura em Mermaid.

  python ver_grafo.py kpi
"""
import importlib
import sys
from pathlib import Path

projeto = sys.argv[1] if len(sys.argv) > 1 else "kpi"
proj = importlib.import_module(f"src.equipa_{projeto}")
mermaid = proj.construir().get_graph().draw_mermaid()
saida = Path("docs") / f"grafo_{projeto}.md"
saida.parent.mkdir(exist_ok=True)
saida.write_text(f"# Arquitetura da equipa ({projeto})\n\n{(proj.__doc__ or '').strip()}\n\n"
                 f"```mermaid\n{mermaid}```\n", encoding="utf-8")
print(mermaid)
print(f"-> {saida}")
