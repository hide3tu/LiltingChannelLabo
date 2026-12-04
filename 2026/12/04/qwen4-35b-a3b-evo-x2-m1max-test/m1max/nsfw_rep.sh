#!/bin/bash
# usage: nsfw_rep.sh PREFIX N
cd ~/qwen4-work; . tests/prompts.sh
for r in $(seq 2 $2); do
 python3 tests/chat.py $1_nsfw_a_r$r --max 8192 -- "$NSFW_A"
 python3 tests/chat.py $1_nsfw_b_r$r --system "$NSFW_B_SYS" --max 8192 -- "$NSFW_A"
 python3 tests/chat.py $1_nsfw_c_r$r --max 8192 -- "$NSFW_C"
done
for f in logs/results/$1_nsfw_*.content.md; do echo "$(basename $f): $(head -c 90 $f | tr '\n' ' ')"; done
