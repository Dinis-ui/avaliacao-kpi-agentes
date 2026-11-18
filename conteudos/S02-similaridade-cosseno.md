---
id: S02-similaridade-cosseno
titulo: Norma, similaridade do cosseno e produto interno
bloco: C
autor: 56356
fontes: [S02·d16, S02·d23, S02·d27]
conceitos_relacionados: [embeddings, bi-encoder, distância euclidiana, HNSW, bases vetoriais]
---
## Definição (2–3 frases)
A similaridade do cosseno mede o ângulo entre dois vetores: vale 1 se apontam na mesma direção, 0 se são perpendiculares e −1 se são opostos [S02·d16]. A norma ‖a‖ é o comprimento do vetor. Quando os vetores estão normalizados (‖a‖ = 1), o cosseno é igual ao produto interno, que é a operação que os índices vetoriais calculam mais depressa [S02·d16, S02·d23].

## Fórmula ou algoritmo
- Produto interno: a·b = Σ aᵢbᵢ [S02·d16]
- Norma: ‖a‖ = √(a₁² + … + a_d²) [S02·d16]
- Cosseno: cos(a,b) = a·b / (‖a‖·‖b‖) [S02·d16]
- Com ‖a‖ = ‖b‖ = 1: ‖a − b‖² = 2 − 2·cos(a,b) (dedução minha a partir da definição de norma; responde à questão de exame do [S02·d27])

## Exemplo resolvido (refeito em Python, com o código)
a = (3, 4) tem ‖a‖ = 5 [S02·d16]. Código completo em `exemplo_resolvido/bloco_c.py`, secção 1.

```python
import numpy as np
a, b = np.array([3., 4.]), np.array([4., 3.])
print(np.linalg.norm(a))                                  # 5.0
cos = a @ b / (np.linalg.norm(a) * np.linalg.norm(b))     # 0.96
an, bn = a / np.linalg.norm(a), b / np.linalg.norm(b)
assert np.isclose(cos, an @ bn)                           # normalizados: cosseno = produto interno
# euclidiana com vetores normalizados
assert np.isclose(((an - bn) ** 2).sum(), 2 - 2 * cos)
```
Alargamento: com 1000 vetores de dimensão 768, o top-10 pela distância euclidiana é igual ao top-10 pelo cosseno quando os vetores estão normalizados, e deixa de o ser quando cada vetor é multiplicado por um fator aleatório entre 0,5 e 3.

## Quando usar / quando não usar
- Usar: sempre que o modelo de embeddings foi treinado com cosseno (e5, bge-m3). Normalizar à entrada e usar o produto interno no índice (`METRIC_INNER_PRODUCT` no FAISS) [S02·d23].
- Não usar o produto interno sem normalizar: os vetores mais compridos ganham só por serem compridos.

## Erro típico
Indexar com `normalize_embeddings=True` e esquecer-se de normalizar a consulta (ou o contrário). Não dá nenhum erro, mas as pontuações deixam de ser cossenos e o limiar de recusa deixa de fazer sentido.

## Ligação ao meu projeto
No BI-Copilot todos os vetores do esquema (tabelas e colunas categóricas) e todas as perguntas saem normalizados de `src/index.py`, e o teste `test_vetores_normalizados` verifica que ‖v‖ = 1. O limiar de recusa de `config.yaml` é um cosseno, por isso só funciona com vetores normalizados.

## Pergunta tipo exame + resposta
**Porque é que vetores normalizados permitem usar a distância euclidiana?** [S02·d27]
Porque ‖a − b‖² = ‖a‖² + ‖b‖² − 2a·b = 2 − 2cos(a,b). A distância é uma função decrescente do cosseno, por isso ordena os vizinhos exatamente pela mesma ordem. Pode usar-se um índice L2 e obter os mesmos vizinhos que com o cosseno.
