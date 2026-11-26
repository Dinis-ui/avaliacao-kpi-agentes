# Declaração de uso de IA generativa — bloco C (56356)

| Ferramenta | Finalidade | Partes do trabalho | Como foi verificado |
|---|---|---|---|
| Claude (Anthropic), via claude.ai | Ler o guia e os diapositivos S02/S03, propor a estrutura do repositório, escrever o primeiro rascunho do código, dos ficheiros de `conteudos/`, do exemplo resolvido e dos diapositivos | `src/`, `eval/`, `exemplo_resolvido/`, `conteudos/`, `diapositivos/`; ajudou também a corrigir os erros que apareceram na corrida no servidor (BIRD comprimido, cliente Qdrant repetido, limiar a esconder o EX, erro de tokenização do sqlglot) | Corri os testes (`pytest`), o exemplo resolvido reproduz com `assert` todos os valores dos diapositivos, e corri o pipeline no servidor da UC (resultados em `results/`). Revi cada afirmação contra o diapositivo citado. |
| Claude (Anthropic), via claude.ai | Dados sintéticos: as 4 perguntas sem resposta do conjunto de teste | `eval/sem_resposta.jsonl` | Confirmei nas tabelas das 3 bases que a informação pedida não existe |
| Claude (Anthropic), via claude.ai | Escrever o módulo que lê os documentos do scraper (`recolha_tema.py`), divide em blocos e indexa numa coleção própria | `src/web_docs.py`, `tests/test_web_docs.py`, secção `web:` do `config.yaml` | `pytest` (2 testes novos, sem rede); a confirmar com os dados reais recolhidos |
| qwen3:8b (Ollama, servidor da UC) | Gerar o SQL a partir das tabelas recuperadas | `src/generate.py` em execução | Execution accuracy contra o SQL de referência do BIRD (`eval/run_eval.py --ex`) |
| Claude (Anthropic), via claude.ai | Agente de avaliação de KPIs: primeiro rascunho do código, dos testes e da avaliação preliminar | `src/kpi/`, `tests/test_kpi.py`, `eval/avaliar_kpi.py` | Testes com LLM falso (`pytest tests/test_kpi.py`); confirmar à mão no Excel a nota final das duas folhas; correr no servidor da UC |
| Claude (Anthropic), via claude.ai | Dados sintéticos: as folhas de KPIs das duas empresas fictícias e o gabarito | `data/kpi/` | Confirmar que os valores são plausíveis e que nenhuma empresa real é identificada |
| qwen3:8b (Ollama, servidor da UC) | Escrever as recomendações a partir das fontes recuperadas; identificar colunas desconhecidas | `src/kpi/agente.py`, `src/kpi/folha.py` em execução | Verificação automática (KPIs, fontes, números) e leitura das recomendações pelo estudante |

A parte escrita pelo estudante (o que alterou à mão, o que não aceitou e a confirmação dos resultados) está nos diapositivos.
