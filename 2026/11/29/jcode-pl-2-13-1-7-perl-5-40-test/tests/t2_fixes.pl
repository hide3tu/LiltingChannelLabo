# T2: 2.13 -> 2.13.1.7 の修正点を1つずつ再現する。引数: jcode.plのパス
use strict; use warnings; use JSON::PP;
my $lib = shift; { no warnings; require $lib; }
my $J = JSON::PP->new->canonical;
sub out { print $J->encode({version=>$jcode::version, @_}), "\n" }
sub hx { unpack 'H*', $_[0] }
no warnings;

# (a) jcode::tr のキャッシュがオプションを見ない
{ my $s1 = "abcabc"; my $n1 = jcode::tr(\$s1, 'abc', 'X');
  my $s2 = "abcabc"; my $n2 = jcode::tr(\$s2, 'abc', 'X', 'd');
  out(test=>'a_tr_cache_opt', no_opt=>$s1, with_d=>$s2, expected_with_d=>'XX', ok=>($s2 eq 'XX' ? 1:0)); }

# (b) _jis2sjis: JIS X 0212 を含む行の戻り値
{ local $_ = "z" x 50;
  my $s = "\e\$(D\x30\x21\x30\x22\e(B"; my $n = jcode::jis2sjis(\$s);
  out(test=>'b_jis2sjis_0212', out_hex=>hx($s), n=>$n, expected_n=>4, ok=>($n == 4 ? 1:0)); }

# (c) ドキュメントの関数名
out(test=>'c_flush_names', has_flush=>(defined(&jcode::flush)?1:0), has_flushcache=>(defined(&jcode::flushcache)?1:0));

# (e) Shift JIS 第1バイトの範囲
for my $c (["\x93\xfa",'0208 日'], ["\x87\x40",'NEC13区 (1)'], ["\xed\x40",'NEC選定IBM拡張'], ["\xf0\x40",'外字 F040'], ["\xfb\xfc",'IBM拡張 髙'], ["\xfc\x4b",'IBM拡張 末尾']) {
  my ($b, $label) = @$c;
  my $g = jcode::getcode(\(my $t = $b));
  my $e = $b; jcode::sjis2euc(\$e);
  my $j = $b; jcode::sjis2jis(\$j);
  out(test=>'e_sjis_lead', label=>$label, in_hex=>hx($b), getcode=>$g, sjis2euc=>hx($e), sjis2jis=>hx($j));
}
# (e2) EUCの1文字を getcode に渡したときの判定（94x94全位置）
{ my %t; for my $r (1..94) { for my $c (1..94) { my $s = chr(0xa0+$r).chr(0xa0+$c); my $g = jcode::getcode(\$s); $t{defined $g ? $g : 'undef'}++; } }
  out(test=>'e2_getcode_single_euc_8836', %t); }
{ my %t; for my $l (0x81..0x9f, 0xe0..0xef) { for my $c (0x40..0x7e, 0x80..0xfc) { my $s = chr($l).chr($c); my $g = jcode::getcode(\$s); $t{defined $g ? $g : 'undef'}++; } }
  out(test=>'e2_getcode_single_sjis_81-9f_e0-ef', %t); }
