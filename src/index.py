"""Embeddings + índice vetorial.

* Três variantes de embeddings (config.yaml): e5 com prefixos, e5 sem prefixos, bge-m3.
  Os vetores saem sempre normalizados (‖v‖ = 1), para que cosseno = produto interno
  [S02·d16, d23].
* Os vetores vão para o Qdrant embutido (pasta data/index/qdrant, sem servidor nem
  Docker), com o payload do chunk para filtrar por base (db_id) e apagar por doc_id
  [S02·d24]. Também se guardam em .npy para a curva do HNSW (eval/curva_ef.py).

Uso: python -m src.index [--variantes e5_com_prefixos bge_m3]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time

import numpy as np

from . import config
from .chunk import ler_chunks


# ---------------------------------------------------------------- embedders
class Embedder:
    dim: int

    def __init__(self, spec: dict, batch: int = 16):
        self.spec, self.batch = spec, batch
        self.pq, self.pp = spec.get("prefixo_query", ""), spec.get("prefixo_passage", "")

    def _encode(self, textos: list[str]) -> np.ndarray:
        raise NotImplementedError

    def passagens(self, textos: list[str]) -> np.ndarray:
        return self._norm(self._encode([self.pp + t for t in textos]))

    def consultas(self, textos: list[str]) -> np.ndarray:
        return self._norm(self._encode([self.pq + t for t in textos]))

    @staticmethod
    def _norm(v: np.ndarray) -> np.ndarray:
        v = np.asarray(v, dtype="float32")
        return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-12)

    def n_tokens(self, textos: list[str]) -> list[int] | None:
        return None


class STEmbedder(Embedder):
    """sentence-transformers em CPU (o Python do servidor não usa a GPU)."""

    def __init__(self, spec, batch=16, max_tokens=512):
        super().__init__(spec, batch)
        from sentence_transformers import SentenceTransformer
        import torch
        torch.set_num_threads(4)                      # limite de 4 núcleos por aluno
        self.m = SentenceTransformer(spec["modelo"], device="cpu")
        self.m.max_seq_length = max_tokens
        self.dim = self.m.get_sentence_embedding_dimension()

    def _encode(self, textos):
        return self.m.encode(textos, batch_size=self.batch, normalize_embeddings=True,
                             show_progress_bar=False)

    def n_tokens(self, textos):
        tok = self.m.tokenizer
        return [len(tok(self.pp + t, add_special_tokens=True)["input_ids"]) for t in textos]


class OllamaEmbedder(Embedder):
    """bge-m3 servido pelo Ollama da UC (corre na GPU)."""

    def __init__(self, spec, batch=16):
        super().__init__(spec, batch)
        from langchain_ollama import OllamaEmbeddings
        self.m = OllamaEmbeddings(model=spec["modelo"], base_url=config.ollama_url())
        self.dim = len(self.m.embed_query("teste"))

    def _encode(self, textos):
        out = []
        for i in range(0, len(textos), self.batch):
            out += self.m.embed_documents(textos[i:i + self.batch])
        return np.array(out)


class HashEmbedder(Embedder):
    """Embedder determinístico de saco de palavras (só para testes sem rede nem Ollama)."""

    def __init__(self, spec=None, batch=16, dim=256):
        super().__init__(spec or {}, batch)
        self.dim = dim

    def _encode(self, textos):
        import re
        v = np.zeros((len(textos), self.dim), dtype="float32")
        for i, t in enumerate(textos):
            for w in re.findall(r"[a-z0-9]+", t.lower().replace("_", " ")):
                h = int(hashlib.md5(w.encode()).hexdigest(), 16)
                v[i, h % self.dim] += 1.0 if (h >> 8) % 2 else -1.0
        return v


def criar_embedder(cfg: dict, variante: str) -> Embedder:
    spec = cfg["embeddings"]["variantes"][variante]
    b = cfg["embeddings"]["batch"]
    if spec["tipo"] == "sentence_transformers":
        return STEmbedder(spec, b, cfg["embeddings"]["max_tokens"])
    if spec["tipo"] == "ollama":
        return OllamaEmbedder(spec, b)
    if spec["tipo"] == "hash":
        return HashEmbedder(spec, b)
    raise ValueError(f"tipo de embedder desconhecido: {spec['tipo']}")


# ---------------------------------------------------------------- Qdrant
_CLIENTES: dict = {}


def cliente(cfg: dict):
    """Um só cliente por pasta: o Qdrant embutido bloqueia a pasta a um cliente por processo."""
    from qdrant_client import QdrantClient
    pasta = config.caminho(cfg["dados"]["index_dir"]) / "qdrant"
    pasta.mkdir(parents=True, exist_ok=True)
    chave = str(pasta.resolve())
    if chave not in _CLIENTES:
        _CLIENTES[chave] = QdrantClient(path=chave)
        import atexit
        atexit.register(_CLIENTES[chave].close)   # fecha antes do fim do Python (sem avisos)
    return _CLIENTES[chave]


def nome_colecao(cfg: dict, variante: str) -> str:
    return f"{cfg['indice']['colecao_prefixo']}_{variante}"


def _id(doc_id: str) -> int:
    return int(hashlib.sha256(doc_id.encode()).hexdigest()[:15], 16)


def indexar(cfg: dict, variante: str, cli=None, embedder: Embedder | None = None) -> dict:
    from qdrant_client import models as qm
    chunks = ler_chunks(cfg)
    emb = embedder or criar_embedder(cfg, variante)
    t0 = time.perf_counter()
    E = emb.passagens([c["texto"] for c in chunks])
    dt = time.perf_counter() - t0
    cli = cli or cliente(cfg)
    col = nome_colecao(cfg, variante)
    if cli.collection_exists(col):
        cli.delete_collection(col)
    h = cfg["indice"]["hnsw"]
    cli.create_collection(
        col, vectors_config=qm.VectorParams(size=E.shape[1], distance=qm.Distance.COSINE),
        hnsw_config=qm.HnswConfigDiff(m=h["M"], ef_construct=h["ef_construction"]))
    cli.upsert(col, points=[qm.PointStruct(id=_id(c["doc_id"]), vector=E[i].tolist(), payload=c)
                            for i, c in enumerate(chunks)])
    pasta = config.caminho(cfg["dados"]["index_dir"])
    np.save(pasta / f"{variante}.npy", E)
    (pasta / f"{variante}.ids.json").write_text(json.dumps([c["doc_id"] for c in chunks]))
    info = {"variante": variante, "chunks": len(chunks), "dim": int(E.shape[1]),
            "segundos_embeddings": round(dt, 1)}
    toks = emb.n_tokens([c["texto"] for c in chunks])
    if toks:
        lim = cfg["embeddings"]["max_tokens"]
        info["tokens_medios"] = round(float(np.mean(toks)), 1)
        info["chunks_truncados"] = int(sum(t > lim for t in toks))   # perguntam o bloco B [S02·d27]
    print(json.dumps(info, ensure_ascii=False))
    return info


def apagar_documento(cfg: dict, doc_id: str, variantes: list[str] | None = None, cli=None) -> int:
    """Direito ao apagamento (RGPD): remove o chunk de todas as coleções."""
    from qdrant_client import models as qm
    cli = cli or cliente(cfg)
    n = 0
    for v in variantes or list(cfg["embeddings"]["variantes"]):
        col = nome_colecao(cfg, v)
        if cli.collection_exists(col):
            cli.delete(col, points_selector=qm.FilterSelector(filter=qm.Filter(must=[
                qm.FieldCondition(key="doc_id", match=qm.MatchValue(value=doc_id))])))
            n += 1
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variantes", nargs="*")
    a = ap.parse_args()
    cfg = config.carregar()
    cli = cliente(cfg)
    for v in a.variantes or list(cfg["embeddings"]["variantes"]):
        try:
            indexar(cfg, v, cli)
        except Exception as e:                     # ex.: sem acesso ao Hugging Face
            print(f"[aviso] variante {v} falhou: {type(e).__name__}: {e}")


if __name__ == "__main__":
    main()
