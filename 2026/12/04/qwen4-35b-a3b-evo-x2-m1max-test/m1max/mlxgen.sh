#!/bin/bash
cd ~/qwen4-work; . tests/prompts.sh
G=(.venv-mlx/bin/python -m mlx_lm.generate --model models/mlx-4bit --temp 1.0 --top-p 0.95 --top-k 20 --seed 1)
"${G[@]}" --chat-template-config '{"enable_thinking": false}' --max-tokens 8192 -p "$BST" > logs/mlxgen_bst_off.log 2>&1
"${G[@]}" --chat-template-config '{"enable_thinking": false}' --max-tokens 8192 -p "$BBS" > logs/mlxgen_bbs_off.log 2>&1
"${G[@]}" --max-tokens 12288 -p "$BBS" > logs/mlxgen_bbs_high.log 2>&1
for f in bst_off bbs_off bbs_high; do echo "== $f"; grep -E "Prompt:|Generation:|Peak memory" logs/mlxgen_$f.log; done
