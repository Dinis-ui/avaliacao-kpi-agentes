"""Cliente MCP (S08): arranca o servidor por stdio, lista as ferramentas e o recurso, e chama uma ferramenta.

  python cliente_mcp.py kpi                                    lista tools e resource
  python cliente_mcp.py kpi avaliar_empresa ficheiro=edp_kpis_2025.xlsx
  python cliente_mcp.py kpi ler_folha ficheiro=X.csv           o erro volta como texto
"""
import asyncio
import json
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


def argumentos(pares: list[str]) -> dict:
    """['ficheiro=a.csv', 'k=3'] -> {'ficheiro': 'a.csv', 'k': 3}"""
    d = {}
    for p in pares:
        chave, valor = p.split("=", 1)
        try:
            d[chave] = json.loads(valor)
        except json.JSONDecodeError:
            d[chave] = valor
    return d


async def principal(projeto: str, ferramenta: str | None, pares: list[str]):
    parametros = StdioServerParameters(command=sys.executable, args=["servidor_mcp.py", projeto])
    async with stdio_client(parametros) as (ler, escrever):
        async with ClientSession(ler, escrever) as sessao:
            info = await sessao.initialize()
            if ferramenta is None:
                print(f"Servidor: {info.serverInfo.name}")
                for t in (await sessao.list_tools()).tools:
                    props = t.inputSchema.get("properties", {})
                    print(f"- {t.name}: {(t.description or '').splitlines()[0][:70]}")
                    print(f"    parâmetros: {list(props)} · obrigatórios: {t.inputSchema.get('required', [])}")
                for r in (await sessao.list_resources()).resources:
                    conteudo = await sessao.read_resource(r.uri)
                    print(f"Recurso {r.uri}:\n{conteudo.contents[0].text}")
                return
            r = await sessao.call_tool(ferramenta, argumentos(pares))
            texto = "\n".join(c.text for c in r.content if hasattr(c, "text"))
            print(("ERRO: " if r.isError else "") + texto)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    asyncio.run(principal(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None, sys.argv[3:]))
