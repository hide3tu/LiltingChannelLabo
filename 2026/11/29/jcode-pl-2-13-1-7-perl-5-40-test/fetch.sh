#!/bin/bash
# tecolicom/jcode.pl から jcode.pl 10本と pkf を src/ に取ってくる（このリポジトリには同梱していない）
set -e
cd "$(dirname "$0")"
REV=45cd771046d94dc923c75a13ba68f716df8c157b
mkdir -p src results
for f in jcode.pl jcode.pl-2.0 jcode.pl-2.3 jcode.pl-2.6 jcode.pl-2.8 jcode.pl-2.9 jcode.pl-2.10 jcode.pl-2.11 jcode.pl-2.13 jcode.pl-2.13.1.7 pkf pkf-1.8 pkf-2.0 pkf-2.1; do
  curl -fsSL "https://raw.githubusercontent.com/tecolicom/jcode.pl/$REV/$f" -o "src/$f"
done
# 2.13 の defined %hash を2か所だけ外した版（Perl 5.22以降で読み込めるようにする最小の変更）
sed -e '684s/defined %z2h_euc/%z2h_euc/' -e '693s/defined %z2h_sjis/%z2h_sjis/' src/jcode.pl-2.13 > src/jcode.pl-2.13-nodefined
ls -la src
