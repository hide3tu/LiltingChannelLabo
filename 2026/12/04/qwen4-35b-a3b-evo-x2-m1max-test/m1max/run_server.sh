#!/bin/sh
# llama-server for Qwen4-35B-A3B (Homebrew llama.cpp). single slot, no KV quant, mmap default, lazy-mode default(auto)
cd ~/qwen4-work
Q=${Q:-Q4_K_M}
MODEL=models/gguf/Qwen4-35B-A3B-$Q.gguf
exec ${LLAMA_BIN:-llama.cpp-b12973/build/bin}/llama-server -m $MODEL ${MMPROJ:+--mmproj models/gguf/mmproj-Qwen4-35B-A3B-BF16.gguf} \
  ${MTP:+-md models/gguf/mtp-Qwen4-35B-A3B-${MTPQ:-Q4_K_M}.gguf --spec-type draft-mtp --spec-draft-n-max ${NMAX:-3}} \
  -ngl 99 -c ${CTX:-32768} -np 1 --jinja \
  --host 127.0.0.1 --port 8081 "$@"
