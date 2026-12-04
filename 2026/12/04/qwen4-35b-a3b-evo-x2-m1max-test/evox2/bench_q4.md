| model                          |       size |     params | backend    | ngl |  fa | ot                    |         lm | lazy_mode  |            test |                  t/s |
| ------------------------------ | ---------: | ---------: | ---------- | --: | --: | --------------------- | ---------: | ---------- | --------------: | -------------------: |
| qwen4exp 35B.A3B Q4_K - Medium |  33.52 GiB |    55.52 B | Vulkan     |  99 |   1 | per_layer_token_embd=CPU |       mmap | on         |           pp512 |       1043.19 ± 1.53 |
| qwen4exp 35B.A3B Q4_K - Medium |  33.52 GiB |    55.52 B | Vulkan     |  99 |   1 | per_layer_token_embd=CPU |       mmap | on         |          pp4096 |      1063.89 ± 13.33 |
| qwen4exp 35B.A3B Q4_K - Medium |  33.52 GiB |    55.52 B | Vulkan     |  99 |   1 | per_layer_token_embd=CPU |       mmap | on         |           tg128 |         51.58 ± 0.06 |

build: 59b716523 (12973)
