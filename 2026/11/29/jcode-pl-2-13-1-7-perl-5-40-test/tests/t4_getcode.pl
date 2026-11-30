# T4: getcode の自動判定の精度。引数: jcode.plのパス, コーパスのディレクトリ
use strict; use warnings; use Encode; use JSON::PP;
my ($lib, $cdir) = @ARGV; { no warnings; require $lib; }
my $J = JSON::PP->new->canonical; my $VER = do { no warnings; $jcode::version };
sub out { print $J->encode({version=>$VER, @_}), "\n" }
sub gc { my $s = shift; no warnings; my $g = jcode::getcode(\$s); defined $g ? $g : 'undef' }

# (1) 実テキストの行（日本語を含む行だけ）。行の文字数で分ける
{ open my $E, '<:raw', "$cdir/corpus.euc" or die; open my $S, '<:raw', "$cdir/corpus.sjis" or die; my (%t, @ex);
  while (defined(my $e = <$E>)) { my $s = <$S>; next unless $e =~ /[\x80-\xff]/;
    my $u = Encode::decode('euc-jp', $e); my $nj = () = $u =~ /[^\x00-\x7f]/g;
    my $b = $nj <= 1 ? 'jp1' : $nj <= 3 ? 'jp2-3' : $nj <= 10 ? 'jp4-10' : 'jp11+';
    my ($ge, $gs) = (gc($e), gc($s));
    $t{$b}{euc}{$ge}++; $t{$b}{sjis}{$gs}++;
    push @ex, { as=>'euc', got=>$ge, text=>Encode::encode('UTF-8', substr($u, 0, 40)) } if $ge ne 'euc' && @ex < 40;
    push @ex, { as=>'sjis', got=>$gs, text=>Encode::encode('UTF-8', substr($u, 0, 40)) } if $gs ne 'sjis' && @ex < 40;
  }
  out(test=>'corpus_lines', tally=>\%t, wrong_examples=>\@ex); }

# (2) 乱数で作った n 文字の文字列（seed固定）。当てずっぽうは3択で33.3%
{ srand(20261129);
  my %cls = (
    hiragana => [ map { chr } 0x3041..0x3093 ],
    katakana => [ map { chr } 0x30a1..0x30f6 ],
    kanji_l1 => [ grep { defined } map { my $r = $_; map { my $b = chr(0xa0+$r).chr(0xa0+$_); my $c = $b; my $u = eval { Encode::decode('euc-jp', $c, Encode::FB_CROAK) }; $u } 1..94 } 16..47 ],
    kanji_l2 => [ grep { defined } map { my $r = $_; map { my $b = chr(0xa0+$r).chr(0xa0+$_); my $c = $b; my $u = eval { Encode::decode('euc-jp', $c, Encode::FB_CROAK) }; $u } 1..94 } 48..84 ],
    hankaku_kana => [ map { chr } 0xff66..0xff9f ],
  );
  for my $cn (sort keys %cls) { my $pool = $cls{$cn};
    for my $n (1, 2, 3, 5, 10, 20) { my %t;
      for (1..5000) { my $u = join '', map { $pool->[rand @$pool] } 1..$n;
        $t{euc}{gc(Encode::encode('euc-jp', $u))}++; $t{sjis}{gc(Encode::encode('shiftjis', $u))}++; }
      out(test=>'random', class=>$cn, n_chars=>$n, trials=>5000, tally=>\%t); } } }
