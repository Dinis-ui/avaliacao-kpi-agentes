"""Ferramentas comuns (diapositivos S06): o modelo, as opções e o pedido de JSON validado com Pydantic.

pedir_json segue o exemplo «pedir_json: validar e tentar outra vez» da S06:
  1. o esquema Pydantic vai em format= (o Ollama obriga o modelo a devolver esse JSON);
  2. model_validate_json valida os tipos; validar() aplica as regras do projeto;
  3. se falhar, o erro volta ao modelo, que tenta outra vez (no máximo 3 tentativas);
  4. depois disso, um ValueError claro em vez de dados errados.
"""
from __future__ import annotations

import os

from pydantic import BaseModel, ValidationError

MODELO = os.getenv("MODELO", "qwen3:8b")
OPCOES = {"temperature": 0, "seed": 42}          # S06: temperatura 0 e seed 42


def pedir_json(sistema: str, texto: str, Modelo: type[BaseModel], validar=None,
               tentativas: int = 3, modelo: str | None = None) -> BaseModel:
    """Pede ao modelo um objeto do tipo Modelo; valida e, se falhar, mostra o erro e tenta outra vez.

    Args:
        sistema: instruções do sistema.
        texto: o pedido (com os dados).
        Modelo: classe Pydantic com os campos e os tipos esperados.
        validar: função opcional objeto -> texto do erro ("" se estiver certo).
        tentativas: número máximo de tentativas (por omissão 3).
        modelo: nome do modelo no Ollama (por omissão MODELO).
    """
    import ollama
    modelo = modelo or MODELO
    mensagens = [{"role": "system", "content": sistema}, {"role": "user", "content": texto}]
    erro = ""
    for _ in range(tentativas):
        r = ollama.chat(model=modelo, think=False, format=Modelo.model_json_schema(),
                        options=OPCOES, messages=mensagens)
        conteudo = r["message"]["content"]
        try:
            objeto = Modelo.model_validate_json(conteudo)
            erro = validar(objeto) if validar else ""
            if not erro:
                return objeto
        except ValidationError as e:
            erro = "; ".join(f"{'.'.join(str(p) for p in x['loc'])}: {x['msg']}" for x in e.errors()[:5])
        mensagens += [{"role": "assistant", "content": conteudo},
                      {"role": "user", "content": f"A resposta não é válida ({erro}). "
                                                  "Corrige e responde só com o JSON."}]
    raise ValueError(f"O modelo não devolveu um JSON válido em {tentativas} tentativas: {erro}")
