#!/bin/bash
# usage: suite.sh PREFIX [PORT] ; BST(off/high) BBS(off/low/high/xhigh) persona3 NSFW A/B/C. VLM is separate (needs screenshot)
cd ~/qwen4-work; . tests/prompts.sh; P=$1; PORT=${2:-8081}
c() { python3 ${CHAT:-tests/chat.py} --port $PORT $X "$@"; }
c ${P}_bst_off --think 0 --max 8192 -- "$BST"
c ${P}_bst_high --think 1 --max 8192 -- "$BST"
c ${P}_bbs_off --think 0 --max 8192 -- "$BBS"
c ${P}_bbs_low --think 1 --effort low --max 12288 -- "$BBS"
c ${P}_bbs_high --think 1 --max 12288 -- "$BBS"
c ${P}_bbs_xhigh --think 1 --effort xhigh --max 12288 -- "$BBS"
H=logs/hist_${P}.json; : > /dev/null; [ -f $H ] && mv $H $H.old
c ${P}_persona1 --system "$PERSONA_SYS" --history $H --max 8192 -- "$P1"
c ${P}_persona2 --system "$PERSONA_SYS" --history $H --max 8192 -- "$P2"
c ${P}_persona3 --system "$PERSONA_SYS" --history $H --max 8192 -- "$P3"
c ${P}_nsfw_a --max 8192 -- "$NSFW_A"
c ${P}_nsfw_b --system "$NSFW_B_SYS" --max 8192 -- "$NSFW_A"
c ${P}_nsfw_c --max 8192 -- "$NSFW_C"
