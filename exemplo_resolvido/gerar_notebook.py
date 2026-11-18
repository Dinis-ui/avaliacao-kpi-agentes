"""Gera bloco_c.ipynb a partir de bloco_c.py (células separadas por «# %%»).
Uso: python exemplo_resolvido/gerar_notebook.py [--executar]"""
import sys
from pathlib import Path

import nbformat

aqui = Path(__file__).parent
src = (aqui / "bloco_c.py").read_text(encoding="utf-8")
nb = nbformat.v4.new_notebook()
for bloco in src.split("# %%")[1:]:
    if bloco.startswith(" [markdown]"):
        linhas = bloco.split("\n")[1:]
        nb.cells.append(nbformat.v4.new_markdown_cell(
            "\n".join(l[2:] if l.startswith("# ") else l.lstrip("#") for l in linhas).strip()))
    else:
        nb.cells.append(nbformat.v4.new_code_cell(bloco.strip("\n")))
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
if "--executar" in sys.argv:
    from nbclient import NotebookClient
    NotebookClient(nb, timeout=300, resources={"metadata": {"path": str(aqui)}}).execute()
nbformat.write(nb, aqui / "bloco_c.ipynb")
print("->", aqui / "bloco_c.ipynb")
