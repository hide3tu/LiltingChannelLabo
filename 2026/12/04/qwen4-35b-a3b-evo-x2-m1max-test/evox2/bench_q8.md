| model                          |       size |     params | backend    | ngl |  fa | ot                    |         lm | lazy_mode  |            test |                  t/s |
| ------------------------------ | ---------: | ---------: | ---------- | --: | --: | --------------------- | ---------: | ---------- | --------------: | -------------------: |
| qwen4exp 35B.A3B Q8_0          |  55.31 GiB |    55.52 B | Vulkan     |  99 |   1 | per_layer_token_embd=CPU |       mmap | on         |           pp512 |        970.60 ± 9.77 |
| qwen4exp 35B.A3B Q8_0          |  55.31 GiB |    55.52 B | Vulkan     |  99 |   1 | per_layer_token_embd=CPU |       mmap | on         |          pp4096 |       1045.60 ± 0.85 |
| qwen4exp 35B.A3B Q8_0          |  55.31 GiB |    55.52 B | Vulkan     |  99 |   1 | per_layer_token_embd=CPU |       mmap | on         |           tg128 |         40.35 ± 0.02 |

build: 59b716523 (12973)
