# %% [markdown]
# # Bloco C — exemplos resolvidos, refeitos em numpy
# Embeddings, índices vetoriais e bases vetoriais (Semana 2).
# Cada secção recalcula um número dos diapositivos, confirma-o com `assert` e depois
# alarga o exemplo (outro parâmetro, outro caso), como pede a grelha de avaliação.
# Corre em CPU, em menos de um minuto: `python exemplo_resolvido/bloco_c.py`

# %%
import time

import numpy as np

np.random.seed(42)
np.set_printoptions(precision=3, suppress=True)

# %% [markdown]
# ## 1. Norma, cosseno e produto interno [S02·d16]
# cos(a,b) = a·b / (‖a‖·‖b‖). Com vetores normalizados, o cosseno é só o produto interno.

# %%
a = np.array([3.0, 4.0])
print("‖a‖ =", np.linalg.norm(a))                        # 5
assert np.linalg.norm(a) == 5

def cosseno(x, y):
    return x @ y / (np.linalg.norm(x) * np.linalg.norm(y))

b = np.array([4.0, 3.0])
an, bn = a / np.linalg.norm(a), b / np.linalg.norm(b)
print(f"cos(a,b) = {cosseno(a, b):.4f} | produto interno normalizado = {an @ bn:.4f}")
assert np.isclose(cosseno(a, b), an @ bn)

# %% [markdown]
# ### Alargamento: porque é que, normalizados, a distância euclidiana serve? [S02·d27]
# ‖a − b‖² = ‖a‖² + ‖b‖² − 2 a·b = 2 − 2 cos(a,b). A distância é uma função decrescente
# do cosseno, logo **a ordem dos vizinhos é a mesma**. Verificação com 1000 vetores de
# dimensão 768 (a do e5-base):

# %%
X = np.random.normal(size=(1000, 768)).astype("float32")
X /= np.linalg.norm(X, axis=1, keepdims=True)
q = X[0] + 0.5 * np.random.normal(size=768).astype("float32") / np.sqrt(768)
q /= np.linalg.norm(q)
d2 = ((X - q) ** 2).sum(axis=1)
cos = X @ q
assert np.allclose(d2, 2 - 2 * cos, atol=1e-4)
assert (np.argsort(d2)[:10] == np.argsort(-cos)[:10]).all()
print("top-10 por distância euclidiana == top-10 por cosseno:", np.argsort(d2)[:10])
# Sem normalizar, a identidade falha: um vetor comprido fica «longe» mesmo na mesma direção.
Y = X * np.random.uniform(0.5, 3, size=(1000, 1)).astype("float32")
print("Sem normalizar, top-10 coincide?",
      (np.argsort(((Y - q) ** 2).sum(1))[:10] == np.argsort(-(Y @ q))[:10]).all())

# %% [markdown]
# ## 2. InfoNCE num lote pequeno [S02·d16, d17]
# ℒ = −(1/B) Σᵢ log [ exp(sim(qᵢ,pᵢ)/τ) ⁄ Σⱼ exp(sim(qᵢ,pⱼ)/τ) ], τ = 0,1.
# Linha i da matriz S = semelhanças de qᵢ com as 3 passagens do lote; o positivo está na
# diagonal. As linhas de q₁ (0,8; 0,3; 0,1 → logits 8; 3; 1) e de q₃ (negativo difícil
# 0,5 contra positivo 0,6) são as do diapositivo; a linha de q₂ é escolha minha.

# %%
tau = 0.1
S = np.array([[0.8, 0.3, 0.1],     # q1: positivo bem separado
              [0.2, 0.7, 0.1],     # q2: (escolha minha)
              [0.1, 0.5, 0.6]])    # q3: negativo difícil p2 = 0,5 vs positivo 0,6

def infonce(S, tau):
    logits = S / tau
    logits = logits - logits.max(axis=1, keepdims=True)      # estabilidade numérica
    P = np.exp(logits) / np.exp(logits).sum(axis=1, keepdims=True)
    perdas = -np.log(np.diag(P))
    return P, perdas

P, perdas = infonce(S, tau)
print("logits de q1:", S[0] / tau)
print(f"P(positivo | q1) = {P[0, 0]:.3f}   perda q1 = {perdas[0]:.3f}   perda q3 = {perdas[2]:.3f}")
print(f"perda média do lote = {perdas.mean():.3f}")
assert round(P[0, 0], 3) == 0.992 and round(perdas[0], 3) == 0.008 and round(perdas[2], 3) == 0.318

# %% [markdown]
# ### Alargamento 1: o efeito da temperatura τ
# τ pequeno afia a distribuição: o positivo bem separado fica com perda quase nula e o
# negativo difícil domina o gradiente. τ grande achata tudo.

# %%
for t in [0.05, 0.1, 0.2, 0.5, 1.0]:
    _, pe = infonce(S, t)
    print(f"τ = {t:<4}  perda q1 = {pe[0]:.4f}  perda q3 = {pe[2]:.4f}  "
          f"q3 pesa {pe[2] / pe.sum():.0%} da perda do lote")

# %% [markdown]
# ### Alargamento 2: gradiente em relação aos logits
# ∂ℒᵢ/∂zᵢⱼ = Pᵢⱼ − 1[j = i]. O negativo difícil de q₃ recebe um empurrão ~40× maior do
# que os negativos de q₁: «o treino concentra-se nos negativos difíceis» [S02·d17].

# %%
G = P - np.eye(3)
print("gradiente nos logits (linhas = consultas):\n", G)
print(f"empurrão no negativo difícil de q3: {G[2, 1]:.3f} vs. maior negativo de q1: {G[0, 1]:.5f}")

# %% [markdown]
# ## 3. Custo da pesquisa exata [S02·d20]
# Comparar a consulta com os N vetores custa O(N·d).

# %%
N, d = 10**6, 768
print(f"N·d = {N * d:.1e} multiplicações por consulta")      # 7,7e8
assert np.isclose(N * d, 7.7e8, rtol=0.01)
print(f"log2(N) ≈ {np.log2(N):.0f} passos")                  # ~20

# %% [markdown]
# ## 4. Memória de um índice e Product Quantization [S02·d20, d21]

# %%
N, d = 10_000_000, 768
bytes_float = N * d * 4
bytes_pq = N * 96
print(f"sem compressão: {bytes_float / 1e9:.1f} GB | PQ a 96 bytes: {bytes_pq / 1e9:.2f} GB | "
      f"fator {bytes_float / bytes_pq:.0f}×")
assert round(bytes_float / 1e9, 1) == 30.7 and round(bytes_pq / 1e9, 2) == 0.96
assert bytes_float / bytes_pq == 32
print("cada vetor: 768 × 4 =", 768 * 4, "bytes -> 96 subvetores × 1 byte = 96 bytes")

# %% [markdown]
# ### Alargamento: outros modelos e o custo extra do HNSW
# O HNSW guarda os vetores completos **e** as ligações do grafo: na camada 0 cada nó tem
# até 2·M vizinhos (ids de 4 bytes no FAISS). bge-m3 tem dimensão 1024.

# %%
for nome, dim in [("multilingual-e5-base", 768), ("bge-m3", 1024)]:
    for M in (16, 32):
        vet = N * dim * 4
        grafo = N * 2 * M * 4
        print(f"{nome:<22} M={M:<3} vetores {vet / 1e9:5.1f} GB + grafo {grafo / 1e9:4.2f} GB")
print("O limite por aluno no servidor da UC é 4 GB: 10 M vetores só cabem com PQ.")

# %% [markdown]
# ### Verificação com FAISS: o código PQ ocupa mesmo 96 bytes

# %%
try:
    import faiss
    faiss.omp_set_num_threads(4)
    Xt = np.random.normal(size=(10_000, 768)).astype("float32")
    pq = faiss.IndexPQ(768, 96, 8)          # 96 subvetores, 8 bits cada
    pq.train(Xt)
    print("faiss.IndexPQ code_size =", pq.code_size, "bytes por vetor")
    assert pq.code_size == 96
except ImportError:
    print("faiss não instalado; saltar")

# %% [markdown]
# ## 5. Custo de uma consulta IVF [S02·d22]
# 10⁶ vetores em 1000 células de ~1000; com nprobe = 10 compara-se com os 1000
# centróides e com os ~10 000 vetores das 10 células.

# %%
def comparacoes_ivf(N, n_list, nprobe):
    return n_list + nprobe * N / n_list

N = 10**6
c = comparacoes_ivf(N, 1000, 10)
print(f"{c:,.0f} comparações; {N / c:.0f}× menos do que a pesquisa exata")
assert c == 11_000 and round(N / c) == 91      # o diapositivo arredonda para ~90×

# Questão tipo exame [S02·d27]: 2000 células e nprobe = 20
f = 20 / 2000
print(f"2000 células, nprobe = 20 -> {f:.1%} da coleção ({f * N:,.0f} vetores) + 2000 centróides")

# %% [markdown]
# ### Alargamento: o número ótimo de células e o preço em recall
# Com nprobe fixo, o custo n_list + nprobe·N/n_list é mínimo em n_list = √(nprobe·N).
# O preço: se o vizinho verdadeiro estiver numa célula não visitada, perde-se. Medição
# real com FAISS em 100 000 vetores agrupados.

# %%
for npb in (1, 10, 50):
    nl = int(np.sqrt(npb * N))
    print(f"nprobe = {npb:<3} n_list ótimo ≈ {nl:5d} -> {comparacoes_ivf(N, nl, npb):8,.0f} comparações")

try:
    import faiss
    rng = np.random.default_rng(42)
    centros = rng.normal(size=(200, 64)).astype("float32")
    Xc = (centros[rng.integers(0, 200, 100_000)] + 0.6 * rng.normal(size=(100_000, 64))).astype("float32")
    Xc /= np.linalg.norm(Xc, axis=1, keepdims=True)
    Qc = Xc[rng.integers(0, len(Xc), 200)] + 0.05 * rng.normal(size=(200, 64)).astype("float32")
    Qc /= np.linalg.norm(Qc, axis=1, keepdims=True)
    exato = faiss.IndexFlatIP(64); exato.add(Xc)
    _, V = exato.search(Qc, 10)
    quant = faiss.IndexFlatIP(64)
    ivf = faiss.IndexIVFFlat(quant, 64, 316, faiss.METRIC_INNER_PRODUCT)   # √(N) ≈ 316 células
    ivf.train(Xc); ivf.add(Xc)
    for npb in (1, 2, 5, 10, 20, 50):
        ivf.nprobe = npb
        _, I = ivf.search(Qc, 10)
        rec = np.mean([len(set(I[i]) & set(V[i])) / 10 for i in range(len(Qc))])
        print(f"IVF nprobe = {npb:<3} recall do índice@10 = {rec:.3f}  "
              f"comparações ≈ {comparacoes_ivf(len(Xc), 316, npb):7,.0f}")
except ImportError:
    pass

# %% [markdown]
# ## 6. HNSW: recall do índice vs. ef_search [S02·d20, d22]
# Aqui com vetores sintéticos; a curva do **meu** índice (esquema BIRD com e5 / bge-m3)
# sai de `python eval/curva_ef.py` e vai para `results/curva_ef_search_*.png`.

# %%
try:
    import faiss
    for M in (4, 32):
        h = faiss.IndexHNSWFlat(64, M, faiss.METRIC_INNER_PRODUCT)
        h.hnsw.efConstruction = 200
        h.add(Xc)
        for ef in (16, 32, 64, 128, 256):
            h.hnsw.efSearch = ef
            t0 = time.perf_counter()
            _, I = h.search(Qc, 10)
            ms = 1000 * (time.perf_counter() - t0) / len(Qc)
            rec = np.mean([len(set(I[i]) & set(V[i])) / 10 for i in range(len(Qc))])
            print(f"HNSW M = {M:<3} ef_search = {ef:<4} recall@10 = {rec:.3f}  {ms:.3f} ms/consulta")
except ImportError:
    pass
print("\nTodos os valores dos diapositivos foram reproduzidos.")
