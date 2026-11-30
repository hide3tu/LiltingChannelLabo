# T5: EUC-JP -> Shift_JIS の速度（11.2MBの記事コーパス）。引数: jcode.plのパス, コーパスのディレクトリ, 方式
use strict; use warnings; use Encode; use Time::HiRes qw(time); use Digest::MD5 qw(md5_hex); use JSON::PP;
my ($lib, $cdir, $mode) = @ARGV; { no warnings; require $lib; }
open my $E, '<:raw', "$cdir/corpus.euc" or die; my @lines = <$E>; close $E; my $whole = join '', @lines;
no warnings; my $out = ''; my $t0 = time;
if    ($mode eq 'jcode_line_cache')   { jcode::cache();   for (@lines) { my $s = $_; jcode::euc2sjis(\$s); $out .= $s } }
elsif ($mode eq 'jcode_line_nocache') { jcode::nocache(); for (@lines) { my $s = $_; jcode::euc2sjis(\$s); $out .= $s } }
elsif ($mode eq 'jcode_line_convert') { for (@lines) { my $s = $_; jcode::convert(\$s, 'sjis'); $out .= $s } }
elsif ($mode eq 'jcode_whole')        { $out = $whole; jcode::euc2sjis(\$out) }
elsif ($mode eq 'encode_line')        { for (@lines) { my $s = $_; Encode::from_to($s, 'euc-jp', 'shiftjis'); $out .= $s } }
elsif ($mode eq 'encode_whole')       { $out = $whole; Encode::from_to($out, 'euc-jp', 'shiftjis') }
my $sec = time - $t0;
print JSON::PP->new->canonical->encode({mode=>$mode, sec=>sprintf('%.3f', $sec)+0, mb_per_sec=>sprintf('%.1f', length($whole)/1e6/$sec)+0, md5=>md5_hex($out), bytes=>length($whole), jcode=>$jcode::version}), "\n";
