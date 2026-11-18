# Checklist de entrega do bloco C (56356)

| Entregável (guia, secção 6) | Estado | Onde |
|---|---|---|
| Conteúdo estruturado, um Markdown por conceito, tudo citado | Feito | `conteudos/` (10 conceitos) |
| Exemplo resolvido que refaz as contas e mostra os valores dos diapositivos | Feito, com `assert` | `exemplo_resolvido/bloco_c.py` e `.ipynb` |
| RAG mínimo com a estrutura 3.1, config.yaml, seed fixa, README < 10 comandos | Feito, corrido no servidor da UC (13/11/2026) | `src/`, `config.yaml`, `README.md` |
| testset.jsonl com perguntas anotadas (+ 4 sem resposta) | Feito | `eval/testset.jsonl`, `eval/sem_resposta.jsonl` |
| Tabela de métricas com baseline e variações | Feito | `results/ablacao*.md`, `results/ablacao.csv` |
| Curva recall do índice vs. ef_search no meu índice | Feito | `results/curva_ef_search_e5_com_prefixos.{csv,png}` |
| Diapositivos (máx. 10) com infografia do RAG e resultados reais | Feito | `apresentacao/bloco_c_56356.pdf` |
| Pergunta à turma com a resposta | Feito | `conteudos/pergunta_turma.md` |
| Declaração de uso de IA generativa | Feito | `DECLARACAO_IA.md` e diapositivos |
| Vídeo de reserva da demonstração | Feito | entregue em separado |

Resultados obtidos no servidor da UC a 13/11/2026 (`limiar_recusa = 0.0`).
