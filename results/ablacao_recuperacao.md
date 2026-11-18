# Ablação do bloco C

20 perguntas (16 com resposta, 14 multi-hop, 4 sem resposta). k_tabelas = 5, seed = 42.

| configuracao | recall@5 | ic95 | recall@5_multi_hop | MRR | cobertura_total | recusa_correta | recusa_indevida | cos_top1_resp | cos_top1_sem | latencia_rec_ms |
|---|---|---|---|---|---|---|---|---|---|---|
| e5_com_prefixos | 0.95 | [0.86; 1.00] | 0.94 | 0.82 | 0.88 | 0.75 | 0.56 | 0.79 | 0.79 | 16.01 |
| e5_com_prefixos sem filtro por base | 0.89 | [0.78; 0.97] | 0.87 | 0.80 | 0.75 | 0.75 | 0.56 | 0.79 | 0.79 | 15.36 |
| e5_sem_prefixos | 0.95 | [0.86; 1.00] | 0.94 | 0.83 | 0.88 | 0.75 | 0.31 | 0.81 | 0.80 | 15.06 |
| bge_m3 | 0.95 | [0.86; 1.00] | 0.94 | 0.91 | 0.88 | 0.50 | 0.38 | 0.48 | 0.46 | 8.44 |
