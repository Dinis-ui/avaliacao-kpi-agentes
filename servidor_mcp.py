"""Servidor MCP do projeto (diapositivos S08, secção 4): as mesmas ferramentas num protocolo padrão.

  python servidor_mcp.py kpi          (normalmente é o cliente que o arranca, por stdio)

Expõe as tools de src/agente_kpi.py (FERRAMENTAS) e um resource só de leitura (a lista das folhas).
Transporte stdio: o cliente fala JSON por stdin/stdout, por isso NADA de print() neste ficheiro.
SDK oficial em Python: pip install "mcp<2".
"""
import importlib
import sys

from mcp.server.fastmcp import FastMCP

projeto = sys.argv[1] if len(sys.argv) > 1 else "kpi"
proj = importlib.import_module(f"src.agente_{projeto}")

servidor = FastMCP(proj.NOME_MCP, instructions=proj.SISTEMA, log_level="WARNING")
for funcao in proj.FERRAMENTAS:          # tools: as mesmas do agente
    servidor.add_tool(funcao)
servidor.resource(proj.URI_RECURSO, description=proj.recurso.__doc__,
                  mime_type="text/plain")(proj.recurso)

if __name__ == "__main__":
    servidor.run()                        # transporte stdio
