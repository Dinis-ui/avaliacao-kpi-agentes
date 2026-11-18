---
id: S02-bi-encoder-infonce
titulo: Bi-encoder e aprendizagem contrastiva (InfoNCE)
bloco: C
autor: 56356
fontes: [S02·d16, S02·d17]
conceitos_relacionados: [similaridade do cosseno, negativos difíceis, reranking, cross-encoder]
---
## Definição (2–3 frases)
Um bi-encoder codifica a pergunta e a passagem separadamente, cada uma no seu vetor, e compara-os pela semelhança do cosseno [S02·d16]. É treinado com aprendizagem contrastiva: a perda InfoNCE aproxima os pares relevantes (pergunta, passagem certa) e afasta as restantes passagens do mesmo lote [S02·d16]. Como as passagens são codificadas sem ver a pergunta, os vetores podem ser calculados uma vez, offline, e guardados num índice.

## Fórmula ou algoritmo
ℒ = −(1/B) Σᵢ log [ exp(sim(qᵢ,pᵢ)/τ) ⁄ Σⱼ exp(sim(qᵢ,pⱼ)/τ) ] [S02·d16]

- B: tamanho do lote; pᵢ é o positivo de qᵢ e os outros pⱼ do lote servem de negativos.
- τ: temperatura (0,1 no exemplo) [S02·d17].
- É uma entropia cruzada sobre um softmax de logits sim/τ, em que a classe certa é o positivo.

## Exemplo resolvido (refeito em Python, com o código)
Valores do diapositivo: P(positivo | q₁) = 0,992 com logits 8; 3; 1; perda de q₁ = 0,008; perda de q₃ = 0,318 com negativo difícil a 0,5 contra positivo a 0,6 [S02·d17]. A linha de q₂ não vem no diapositivo, por isso escolhi uma.

```python
import numpy as np
S = np.array([[0.8, 0.3, 0.1],    # q1
              [0.2, 0.7, 0.1],    # q2 (escolha minha)
              [0.1, 0.5, 0.6]])   # q3: negativo difícil
def infonce(S, tau=0.1):
    z = S / tau
    P = np.exp(z - z.max(1, keepdims=True)); P /= P.sum(1, keepdims=True)
    return P, -np.log(np.diag(P))
P, perdas = infonce(S)
print(P[0, 0], perdas[0], perdas[2])   # 0.992  0.008  0.318
```
Alargamento (secção 2 de `exemplo_resolvido/bloco_c.py`): com τ = 0,05 a perda de q₁ é praticamente 0 e q₃ fica com 100% da perda do lote; com τ = 1 a perda de q₁ sobe para 0,74. O gradiente em relação aos logits é P − 1[j = i]: o negativo difícil de q₃ recebe 0,268, contra 0,007 no maior negativo de q₁.

## Quando usar / quando não usar
- Usar o bi-encoder na 1.ª fase da recuperação, sobre muitos documentos, porque os vetores são pré-calculados [S03·d7].
- Não esperar dele a ordenação fina: para isso há o cross-encoder, que lê o par pergunta–passagem com atenção cruzada (bloco D) [S03·d7].

## Erro típico
Achar que o InfoNCE «ensina factos». Ensina uma geometria: o que fica perto do quê. Se o domínio tiver vocabulário que o modelo nunca viu (nomes de colunas como `A11` ou `frequency`), a geometria pode não ajudar.

## Ligação ao meu projeto
O e5 e o bge-m3 que uso são bi-encoders treinados contrastivamente. As perguntas do BIRD falam em «clientes de Praga» e o esquema diz `district.A3`: o bi-encoder só aproxima os dois se a descrição da coluna estiver no chunk. Por isso os meus chunks juntam o DDL às descrições do `database_description/` do BIRD.

## Pergunta tipo exame + resposta
**Num lote com τ = 0,1, a perda de q₁ é 0,008 e a de q₃ é 0,318. Porque é que o treino «se concentra» em q₃?** O gradiente nos logits é Pᵢⱼ − 1[j = i]. Para q₁, P do positivo já é 0,992 e os negativos têm P quase nula, logo quase não há gradiente. Para q₃ o negativo difícil tem P = 0,268, que é o empurrão que o afasta. Quase toda a aprendizagem do lote vem dos negativos difíceis [S02·d17].
