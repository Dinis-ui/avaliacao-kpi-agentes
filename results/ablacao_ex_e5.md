# Ablação do bloco C

20 perguntas (16 com resposta, 14 multi-hop, 4 sem resposta). k_tabelas = 5, seed = 42.

| configuracao | recall@5 | ic95 | recall@5_multi_hop | MRR | cobertura_total | recusa_correta | recusa_indevida | cos_top1_resp | cos_top1_sem | latencia_rec_ms | EX | recusa_llm_correta | latencia_total_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| e5_com_prefixos | 0.95 | [0.86; 1.00] | 0.94 | 0.82 | 0.88 | 0.75 | 0.56 | 0.79 | 0.79 | 16.00 | 0.38 | 0.25 | 1.31 |
