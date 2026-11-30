#!/bin/bash
# T6: 2000年ごろのCGI風スクリプトと付属の pkf が今のPerlでどこで止まるか。
# 記事の作業時にシェルから直接実行したコマンドを1本にまとめたもの。出力: results/t6_cgi.txt
cd "$(dirname "$0")/.."
mkdir -p tests/t6_cgi && cp src/jcode.pl-2.13.1.7 tests/t6_cgi/jcode.pl && cp src/pkf tests/t6_cgi/pkf && cd tests/t6_cgi && printf '#!/usr/local/bin/perl\n# 2000\xc7\xaf\xa4\xb4\xa4\xed\xa4\xce\xb7\xc7\xbc\xa8\xc8\xc4CGI\xc9\xf7 (EUC\xa4\xc7\xbd\xf1\xa4\xa4\xa4\xc6SJIS\xa4\xc7\xbd\xd0\xa4\xb9)\nrequire \x27jcode.pl\x27;\n$line = "\xc6\xfc\xcb\xdc\xb8\xec\xa4\xce\xbd\xf1\xa4\xad\xb9\xfe\xa4\xdf";\n&jcode\x27convert(*line, \x27sjis\x27);\nprint "Content-type: text/html; charset=Shift_JIS\\n\\n";\nprint "<html><body>$line</body></html>\\n";\n' > bbs.cgi
sed 's#require .jcode.pl.;#require "./jcode.pl";#' bbs.cgi > bbs_fixed.cgi
printf 'require "./jcode.pl";\nmy $line = "\xc6\xfc\xcb\xdc\xb8\xec";\n&jcode\x27convert(*line, "sjis");\nprint unpack("H*", $line), " (my + typeglob)\\n";\nmy $l2 = "\xc6\xfc\xcb\xdc\xb8\xec";\njcode::convert(\\$l2, "sjis");\nprint unpack("H*", $l2), " (my + reference)\\n";\n' > my_glob.pl
{ echo "### 1) perl bbs.cgi"; perl bbs.cgi 2>&1 | iconv -f SHIFT_JIS -t UTF-8 | head -5; echo "rc=${PIPESTATUS[0]}"
echo "### 2) PERL_USE_UNSAFE_INC=1 perl bbs.cgi"; PERL_USE_UNSAFE_INC=1 perl bbs.cgi 2>&1 | iconv -f SHIFT_JIS -t UTF-8; echo "rc=${PIPESTATUS[0]}"
echo "### 3) perl bbs_fixed.cgi (require ./jcode.pl)"; perl bbs_fixed.cgi 2>&1 | iconv -f SHIFT_JIS -t UTF-8
echo "### 4) perl -w bbs_fixed.cgi の警告"; perl -w bbs_fixed.cgi 2>&1 >/dev/null | sort | uniq -c | head
echo "### 5) my変数 + 型グロブ"; perl my_glob.pl 2>&1
echo "### 6) pkf -s (EUC->SJIS)"; printf '\xc6\xfc\xcb\xdc\xb8\xec\n' > in.euc; perl pkf -s in.euc 2>&1 | od -An -tx1 | head -3; echo "--- with -I."; perl -I. pkf -s in.euc 2>&1 | od -An -tx1 | head -3; perl -I. pkf -c in.euc 2>&1 | head -3
echo "### 7) perl -c -w jcode.pl"; perl -w -c jcode.pl 2>&1 | head -8; } 2>&1 | sed "s#$PWD/##g" | tee ../../results/t6_cgi.txt
{ echo "### 6b) pkf 標準出力のみ"; echo -n "no -I: "; perl pkf -s in.euc 2>/dev/null | od -An -tx1; echo "rc=${PIPESTATUS[0]}"; perl pkf -s in.euc 2>&1 >/dev/null | grep -v 'Old package' | cut -c1-80; echo -n "-I.  : "; perl -I. pkf -s in.euc 2>/dev/null | od -An -tx1; echo -n "-I. -c: "; perl -I. pkf -c in.euc 2>/dev/null; echo "警告行数: $(perl -I. pkf -s in.euc 2>&1 >/dev/null | wc -l)"; } | tee -a ../../results/t6_cgi.txt
