| model                          |       size |     params | backend    | ngl |  fa | ot                    |         lm | lazy_mode  |            test |                  t/s |
| ------------------------------ | ---------: | ---------: | ---------- | --: | --: | --------------------- | ---------: | ---------- | --------------: | -------------------: |
| qwen4exp 35B.A3B Q4_K - Medium |  33.52 GiB |    55.52 B | Vulkan     |  99 |   1 | per_layer_token_embd=CPU |       mmap | on         |            tg32 |         51.98 ± 0.40 |
| qwen4exp 35B.A3B Q4_K - Medium |  33.52 GiB |    55.52 B | Vulkan     |  99 |   1 | per_layer_token_embd=CPU |       mmap | on         |   tg32 @ d16384 |         47.45 ± 0.33 |
| qwen4exp 35B.A3B Q4_K - Medium |  33.52 GiB |    55.52 B | Vulkan     |  99 |   1 | per_layer_token_embd=CPU |       mmap | on         |   tg32 @ d32768 |         44.84 ± 0.37 |
| qwen4exp 35B.A3B Q4_K - Medium |  33.52 GiB |    55.52 B | Vulkan     |  99 |   1 | per_layer_token_embd=CPU |       mmap | on         |   tg32 @ d65536 |         41.26 ± 0.72 |
| qwen4exp 35B.A3B Q4_K - Medium |  33.52 GiB |    55.52 B | Vulkan     |  99 |   1 | per_layer_token_embd=CPU |       mmap | on         |  tg32 @ d131072 |         34.97 ± 1.14 |

build: 59b716523 (12973)
