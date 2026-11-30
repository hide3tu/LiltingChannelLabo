# T3: Encode とのバイト単位の総当たり突き合わせ。引数: jcode.plのパス, コーパスのディレクトリ
use strict; use warnings; use Encode; use JSON::PP; use Digest::MD5 qw(md5_hex);
my ($lib, $cdir) = @ARGV; { no warnings; require $lib; }
my $J = JSON::PP->new->canonical;
our $VER = do { no warnings; $jcode::version };
sub out { print $J->encode({version=>$VER, @_}), "\n" }
sub hx { unpack 'H*', $_[0] }
sub jc { my ($f, $s) = @_; no strict 'refs'; no warnings; &{"jcode::$f"}(\$s); $s }
sub dec1 { my ($enc, $b) = @_; my $c = $b; my $u = eval { Encode::decode($enc, $c, Encode::FB_CROAK) }; (defined $u && length($u) == 1) ? $u : undef }
sub enc { my ($enc, $u) = @_; my $c = $u; eval { Encode::encode($enc, $c, Encode::FB_CROAK) } }
sub tally { my ($t, $k, $ok, $ex) = @_; $t->{$k}{ok} += $ok ? 1 : 0; $t->{$k}{ng} += $ok ? 0 : 1; push @{$t->{$k}{examples}}, $ex if !$ok && @{$t->{$k}{examples} || []} < 8 }

# --- A: JIS X 0208 の94x94全位置 ---
{ my (%t, $defined, $undefd, $rt_ng, $dig); $dig = ''; $rt_ng = 0;
  for my $r (1..94) { for my $c (1..94) {
    my $euc = chr(0xa0+$r).chr(0xa0+$c);
    my $s = jc('euc2sjis', $euc); my $j = jc('euc2jis', $euc);
    $dig .= $s . $j . jc('sjis2jis', $s) . jc('jis2sjis', $j);
    $rt_ng++ unless jc('sjis2euc', $s) eq $euc && jc('jis2euc', $j) eq $euc;
    my $u = dec1('euc-jp', $euc); $u = undef if defined $u && (enc('euc-jp', $u) // "") ne $euc; # Encodeのeuc-jpは復号専用の位置を持つので往復できる位置だけ数える
    if (!defined $u) { $undefd++; next } $defined++;
    my $ex = sprintf('%02d-%02d U+%04X', $r, $c, ord $u);
    my $rs = enc('shiftjis', $u); my $rc = enc('cp932', $u); my $rj = enc('iso-2022-jp', $u);
    tally(\%t, 'euc2sjis_vs_shiftjis', defined $rs && $s eq $rs, $ex.' jcode='.hx($s).' ref='.(defined $rs ? hx($rs) : 'none'));
    tally(\%t, 'euc2sjis_vs_cp932',    defined $rc && $s eq $rc, $ex.' jcode='.hx($s).' ref='.(defined $rc ? hx($rc) : 'none'));
    tally(\%t, 'euc2jis_vs_iso2022jp', defined $rj && $j eq $rj, $ex.' jcode='.hx($j).' ref='.(defined $rj ? hx($rj) : 'none'));
    if (defined $rs) { tally(\%t, 'sjis2euc', jc('sjis2euc', $rs) eq $euc, $ex);
      tally(\%t, 'sjis2jis', defined $rj && jc('sjis2jis', $rs) eq $rj, $ex); }
    if (defined $rj) { tally(\%t, 'jis2euc', jc('jis2euc', $rj) eq $euc, $ex);
      tally(\%t, 'jis2sjis', defined $rs && jc('jis2sjis', $rj) eq $rs, $ex); }
  } }
  out(section=>'A_jisx0208', defined_in_encode=>$defined, undefined_in_encode=>$undefd, roundtrip_ng_of_8836=>$rt_ng, digest=>md5_hex($dig), result=>\%t); }

# --- B: 半角カナ63文字 ---
{ my %t;
  for my $b (0xa1..0xdf) {
    my $s = chr($b); my $u = dec1('cp932', $s); my $euc = "\x8e".chr($b); my $rj = enc('7bit-jis', $u);
    my $ex = sprintf('%02x U+%04X', $b, ord $u);
    tally(\%t, 'sjis2euc', jc('sjis2euc', $s) eq $euc, $ex); tally(\%t, 'euc2sjis', jc('euc2sjis', $euc) eq $s, $ex);
    tally(\%t, 'sjis2jis_vs_7bitjis', jc('sjis2jis', $s) eq $rj, $ex.' jcode='.hx(jc('sjis2jis', $s)).' ref='.hx($rj));
    tally(\%t, 'euc2jis_vs_7bitjis', jc('euc2jis', $euc) eq $rj, $ex);
    tally(\%t, 'jis2sjis', jc('jis2sjis', $rj) eq $s, $ex); tally(\%t, 'jis2euc', jc('jis2euc', $rj) eq $euc, $ex);
    tally(\%t, 'iso2022jp_can_encode', defined enc('iso-2022-jp', $u), $ex);
    tally(\%t, 'iso2022jp1_can_encode', defined enc('iso-2022-jp-1', $u), $ex);
  }
  out(section=>'B_halfwidth_kana', result=>\%t); }

# --- C: JIS X 0212（補助漢字） ---
{ my (%t, $n); $n = 0;
  for my $r (1..94) { for my $c (1..94) {
    my $euc = "\x8f".chr(0xa0+$r).chr(0xa0+$c); my $u = dec1('euc-jp', $euc); next unless defined $u && (enc('euc-jp', $u) // "") eq $euc; $n++;
    my $ex = sprintf('%02d-%02d U+%04X', $r, $c, ord $u); my $rj = enc('iso-2022-jp-1', $u);
    my $j = jc('euc2jis', $euc);
    tally(\%t, 'euc2jis_vs_iso2022jp1', defined $rj && $j eq $rj, $ex.' jcode='.hx($j).' ref='.(defined $rj ? hx($rj) : 'none'));
    tally(\%t, 'jis2euc_roundtrip', jc('jis2euc', $j) eq $euc, $ex);
    tally(\%t, 'euc2sjis_is_geta', jc('euc2sjis', $euc) eq "\x81\xac", $ex.' jcode='.hx(jc('euc2sjis', $euc)));
  } }
  out(section=>'C_jisx0212', defined_in_encode=>$n, result=>\%t); }

# --- D: CP932 の2バイト全域（機種依存文字を含む） ---
{ my %t;
  my $region = sub { my $l = shift; $l == 0x87 ? 'NEC_row13' : ($l == 0xed || $l == 0xee) ? 'NEC_selected_IBM' : ($l >= 0xf0 && $l <= 0xf9) ? 'gaiji_F0-F9' : $l >= 0xfa ? 'IBM_ext_FA-FC' : 'jisx0208_area' };
  for my $l (0x81..0x9f, 0xe0..0xfc) { for my $c (0x40..0x7e, 0x80..0xfc) {
    my $s = chr($l).chr($c); my $u = dec1('cp932', $s); next unless defined $u;
    my $rg = $region->($l); my $e = jc('sjis2euc', $s); my $back = jc('euc2sjis', $e);
    my $k = $e eq $s ? 'passthrough_unchanged' : do { my $u2 = dec1('euc-jp', $e); !defined $u2 ? 'converted_but_not_in_encode_eucjp' : $u2 eq $u ? 'converted_same_unicode' : 'converted_different_unicode' };
    $t{$rg}{$k}++; $t{$rg}{total}++; $t{$rg}{sjis_euc_sjis_roundtrip_ok}++ if $back eq $s;
    push @{$t{$rg}{examples}}, sprintf('%s U+%04X -> euc %s', hx($s), ord $u, hx($e)) if $k ne 'converted_same_unicode' && @{$t{$rg}{examples} || []} < 6;
  } }
  out(section=>'D_cp932_all_double_byte', result=>\%t); }

# --- E: 実テキスト（記事コーパス）を行単位で ---
if ($cdir) {
  open my $E, '<:raw', "$cdir/corpus.euc" or die; open my $S, '<:raw', "$cdir/corpus.sjis" or die;
  my (%t, $lines);
  while (defined(my $e = <$E>)) { my $s = <$S>; $lines++;
    my $u = Encode::decode('euc-jp', $e); my $rj = Encode::encode('iso-2022-jp', $u); my $r7 = Encode::encode('7bit-jis', $u);
    my $ex = "line $lines";
    tally(\%t, 'euc2sjis', jc('euc2sjis', $e) eq $s, $ex); tally(\%t, 'sjis2euc', jc('sjis2euc', $s) eq $e, $ex);
    my $j = jc('euc2jis', $e);
    tally(\%t, 'euc2jis_vs_iso2022jp', $j eq $rj, $ex.' jcode='.substr(hx($j),0,80).' ref='.substr(hx($rj),0,80));
    tally(\%t, 'euc2jis_vs_7bitjis', $j eq $r7, $ex);
    tally(\%t, 'sjis2jis_vs_7bitjis', jc('sjis2jis', $s) eq $r7, $ex);
    tally(\%t, 'jis2euc', jc('jis2euc', $r7) eq $e, $ex); tally(\%t, 'jis2sjis', jc('jis2sjis', $r7) eq $s, $ex);
    my $a = $e; { no warnings; jcode::convert(\$a, 'sjis'); } tally(\%t, 'convert_auto_euc_to_sjis', $a eq $s, $ex) if $e =~ /[\x80-\xff]/;
    my $b = $s; { no warnings; jcode::convert(\$b, 'euc'); }  tally(\%t, 'convert_auto_sjis_to_euc', $b eq $e, $ex) if $s =~ /[\x80-\xff]/;
  }
  out(section=>'E_corpus_lines', lines=>$lines, result=>\%t);
}
