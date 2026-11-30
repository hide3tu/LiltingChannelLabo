#!/bin/bash
# T1: 各版を今のPerlで読み込めるか。引数: 出力jsonl
cd "$(dirname "$0")/.."
out=results/t1_load.jsonl; : > $out
for v in 2.0 2.3 2.6 2.8 2.9 2.10 2.11 2.13 2.13-nodefined 2.13.1.7; do
  f=$PWD/src/jcode.pl-$v
  err=$(perl -e 'require $ARGV[0]; my $s="\xc6\xfc\xcb\xdc"; my $c=jcode::convert(\$s,"sjis"); print "ver=$jcode::version in=$c out=",unpack("H*",$s),"\n"' "$f" 2>&1)
  rc=$?
  warn=$(perl -w -e 'require $ARGV[0]; my $s="\xc6\xfc\xcb\xdc"; jcode::convert(\$s,"sjis");' "$f" 2>&1 | wc -l)
  lines=$(wc -l < "$f")
  perl -MJSON::PP -e 'print JSON::PP->new->canonical->encode({version=>$ARGV[0],rc=>$ARGV[1]+0,output=>$ARGV[2],warn_lines=>$ARGV[3]+0,lines=>$ARGV[4]+0,perl=>"$^V"}),"\n"' "$v" "$rc" "$(echo "$err" | sed "s#$PWD/##g" | head -3)" "$warn" "$lines" >> $out
done
cat $out
