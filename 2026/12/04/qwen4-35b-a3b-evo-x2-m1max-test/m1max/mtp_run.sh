#!/bin/bash
# usage: mtp_run.sh PREFIX ; runs BST off/high, BBS off/high and prints draft stats
cd ~/qwen4-work; . tests/prompts.sh; P=$1
run() { python3 tests/chat.py ${P}_$1 --think $2 ${3:+--effort $3} --max $4 -- "$5"
  python3 -c "import json;t=json.load(open('logs/results/${P}_$1.json'))['response'].get('timings',{});print('   ',{k:v for k,v in t.items() if 'draft' in k})"; }
run bst_off 0 "" 8192 "$BST"
run bst_high 1 "" 8192 "$BST"
run bbs_off 0 "" 8192 "$BBS"
run bbs_high 1 "" 12288 "$BBS"
