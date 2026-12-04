#!/bin/bash
# usage: long_run.sh PREFIX THINK [EFFORT] ; runs needle QA on longctx docs
cd ~/qwen4-work
Q='上の資料について答えて。(1) 資料の途中に埋め込まれた合言葉と内線番号は？ (2) 資料の最初の記事と最後の記事の見出しは？ 箇条書きで短く。'
for s in 30k 60k 120k; do
  python3 tests/chat.py "$1_$s" --think "$2" ${3:+--effort $3} --max 4096 -- "$(cat longctx/doc_$s.txt)

$Q"
  cat "logs/results/$1_$s.content.md"; echo
  tail -1 logs/memwatch-server-q8.log
done
