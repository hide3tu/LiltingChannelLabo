# コーパス作成: リポジトリの日本語記事を EUC-JP / Shift_JIS の両方で表せる文字だけに絞る
use strict; use warnings; use Encode; use File::Find;
my ($root, $outdir) = @ARGV;
my @files; find(sub { push @files, $File::Find::name if /\.md$/ && $File::Find::name !~ m{/en/} }, $root);
@files = sort @files;
open my $U, '>:raw', "$outdir/corpus.utf8" or die; open my $E, '>:raw', "$outdir/corpus.euc" or die; open my $S, '>:raw', "$outdir/corpus.sjis" or die;
my ($lines, $dropped, $chars) = (0,0,0);
for my $f (@files) {
  open my $in, '<:raw', $f or next;
  while (my $l = <$in>) {
    my $u = eval { Encode::decode('UTF-8', $l, Encode::FB_CROAK) }; next unless defined $u;
    my $n0 = length $u;
    my $s = Encode::encode('shiftjis', $u, sub { '' });
    $u = Encode::decode('shiftjis', $s);
    my $e = Encode::encode('euc-jp', $u, sub { '' });
    $u = Encode::decode('euc-jp', $e);
    $s = Encode::encode('shiftjis', $u, sub { '' });
    $dropped += $n0 - length $u; $chars += length $u; $lines++;
    print $U Encode::encode('UTF-8', $u); print $E $e; print $S $s;
  }
}
printf "files=%d lines=%d chars=%d dropped_chars=%d\n", scalar @files, $lines, $chars, $dropped;
