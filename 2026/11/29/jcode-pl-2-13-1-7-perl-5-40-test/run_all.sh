#!/bin/bash
# 全テストを順に実行する。引数: 日本語Markdownの入ったディレクトリ（T3〜T5のコーパスの元）
set -e
cd "$(dirname "$0")"
ARTICLES=${1:?usage: run_all.sh <日本語Markdownのディレクトリ>}
[ -d src ] || ./fetch.sh
mkdir -p results
bash tests/t1_load.sh
perl tests/mkcorpus.pl "$ARTICLES" results
for v in 2.13-nodefined 2.13.1.7; do perl tests/t2_fixes.pl $PWD/src/jcode.pl-$v; done > results/t2_fixes.jsonl
for v in 2.13-nodefined 2.13.1.7; do perl tests/t3_encode.pl $PWD/src/jcode.pl-$v results; done > results/t3_encode.jsonl
for v in 2.13-nodefined 2.13.1.7; do perl tests/t4_getcode.pl $PWD/src/jcode.pl-$v results; done > results/t4_getcode.jsonl
: > results/t5_speed.jsonl
for run in 1 2 3; do for m in jcode_line_cache jcode_line_nocache jcode_line_convert jcode_whole encode_line encode_whole; do
  perl tests/t5_speed.pl $PWD/src/jcode.pl-2.13.1.7 results $m >> results/t5_speed.jsonl; done; done
bash tests/t6_cgi.sh
ls -la results
