| model                          |       size |     params | backend    | ngl |  fa | ot                    |         lm | lazy_mode  |            test |                  t/s |
| ------------------------------ | ---------: | ---------: | ---------- | --: | --: | --------------------- | ---------: | ---------- | --------------: | -------------------: |
| qwen4exp 35B.A3B Q8_0          |  55.31 GiB |    55.52 B | Vulkan     |  99 |   1 | per_layer_token_embd=CPU |       mmap | on         |            tg32 |         40.21 ± 0.07 |
| qwen4exp 35B.A3B Q8_0          |  55.31 GiB |    55.52 B | Vulkan     |  99 |   1 | per_layer_token_embd=CPU |       mmap | on         |   tg32 @ d16384 |         36.36 ± 2.22 |
| qwen4exp 35B.A3B Q8_0          |  55.31 GiB |    55.52 B | Vulkan     |  99 |   1 | per_layer_token_embd=CPU |       mmap | on         |   tg32 @ d32768 |         36.27 ± 0.57 |
| qwen4exp 35B.A3B Q8_0          |  55.31 GiB |    55.52 B | Vulkan     |  99 |   1 | per_layer_token_embd=CPU |       mmap | on         |   tg32 @ d65536 |         33.97 ± 0.71 |
| qwen4exp 35B.A3B Q8_0          |  55.31 GiB |    55.52 B | Vulkan     |  99 |   1 | per_layer_token_embd=CPU |       mmap | on         |  tg32 @ d131072 |         30.66 ± 1.09 |

build: 59b716523 (12973)
