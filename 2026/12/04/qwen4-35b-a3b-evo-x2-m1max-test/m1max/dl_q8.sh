#!/bin/sh
# wait for Q4_K_M hf download to finish, then fetch Q8_0 + MTP Q8_0
cd ~/qwen4-work/models/gguf
while pgrep -f "hf download ggml-org/Qwen4-35B-A3B-GGUF --include Qwen4-35B-A3B-Q4_K_M" >/dev/null; do sleep 15; done
hf download ggml-org/Qwen4-35B-A3B-GGUF --include "Qwen4-35B-A3B-Q8_0.gguf" --include "mtp-Qwen4-35B-A3B-Q8_0.gguf" --local-dir . 2>&1 | tail -3
ls -la
