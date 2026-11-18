"""Lê config.yaml e resolve caminhos. Tudo o que muda numa ablação vive no YAML."""
from __future__ import annotations

import os
import random
from pathlib import Path

import numpy as np
import yaml

RAIZ = Path(__file__).resolve().parent.parent


def carregar(caminho: str | Path | None = None) -> dict:
    caminho = Path(caminho or os.getenv("RAG_CONFIG", RAIZ / "config.yaml"))
    with open(caminho, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    fixar_seed(cfg.get("seed", 42))
    return cfg


def fixar_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    os.environ.setdefault("PYTHONHASHSEED", str(seed))


def caminho(rel: str | Path) -> Path:
    p = Path(rel)
    return p if p.is_absolute() else RAIZ / p


def ollama_url() -> str:
    """$OLLAMA_HOST pode vir sem esquema (ex.: 127.0.0.1:11435)."""
    url = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
    if not url.startswith("http"):
        url = "http://" + url
    return url.rstrip("/")


def bird_dir(cfg: dict) -> Path:
    """Devolve a pasta do BIRD que tem dev.json e dev_databases/.

    Com bird_dir: auto procura dentro de $MEIC_DADOS (só leitura). Os dados nunca
    são copiados para a home.
    """
    valor = cfg["dados"].get("bird_dir", "auto")
    if valor and valor != "auto":
        p = Path(os.path.expandvars(os.path.expanduser(valor)))
        if not (p / "dev.json").exists():
            raise FileNotFoundError(f"Não encontrei {p}/dev.json")
        return p
    raiz = Path(os.getenv("MEIC_DADOS", ""))
    if not raiz.is_dir():
        raise FileNotFoundError("Defina $MEIC_DADOS ou ponha dados.bird_dir em config.yaml")
    for dev_json in sorted(raiz.rglob("dev.json")):
        if (dev_json.parent / "dev_databases").is_dir():
            return dev_json.parent
    raise FileNotFoundError(f"Não encontrei dev.json com dev_databases/ dentro de {raiz}")


def db_path(base_bird: Path, db_id: str) -> Path:
    return base_bird / "dev_databases" / db_id / f"{db_id}.sqlite"


def limiar(cfg: dict, variante: str) -> float:
    lim = cfg["recuperacao"]["limiar_recusa"]
    if isinstance(lim, (int, float)):
        return float(lim)
    return float(lim.get(variante, lim.get("padrao", 0.5)))
