# jcode.pl 2.13.1.7 を Perl 5.40 で動かして Encode と突き合わせる

2026年11月29日にリリースされた [jcode.pl 2.13.1.7](https://github.com/tecolicom/jcode.pl/releases/tag/2.13.1.7) を、旧版と一緒に今のPerlで読み込み、変換結果をEncodeとバイト単位で比べる。2.13からの修正点の再現、`getcode` の自動判定、速度、昔のCGIの書き方が今どこで止まるかも見る。

記事: [JA](https://www.lilting.ch/articles/jcode-pl-2-13-1-7-perl-5-40-test) / [EN](https://www.lilting.ch/en/articles/jcode-pl-2-13-1-7-perl-5-40-test)

## 実行方法

Perl 5（標準モジュールの Encode、JSON::PP、Digest::MD5、Time::HiRes だけ）と curl、iconv。手元ではUbuntu 26.04のPerl 5.40.1、Encode 3.21。

```sh
./fetch.sh                        # jcode.pl 10本と pkf を src/ に取得、2.13-nodefined を作る
./run_all.sh /path/to/markdown    # T1〜T6 を順に実行、results/ に出力
```

`run_all.sh` の引数は、日本語のMarkdown（`.md`）が入ったディレクトリ。T3〜T5はここから作ったコーパスを使う。記事ではlilting.chの日本語記事（約11MB）を使った。記事本文はこのリポジトリにないので、コーパスに依存する数字（行数、速度）は手元の文書で変わる。JIS X 0208 全区点などの総当たりはコーパスなしで同じ結果になる。

jcode.pl と pkf は同梱していない。`fetch.sh` が [tecolicom/jcode.pl](https://github.com/tecolicom/jcode.pl) の特定コミットから取得する。

## ファイル

| ファイル | 中身 |
|---|---|
| `fetch.sh` | jcode.pl 2.0〜2.13.1.7 と pkf の取得。2.13 の `defined %hash` を2か所外した `jcode.pl-2.13-nodefined` も作る |
| `tests/t1_load.sh` | T1: 各版を今のPerlで `require` できるか |
| `tests/t2_fixes.pl` | T2: 2.13 → 2.13.1.7 の修正点（`tr` のキャッシュ、JIS X 0212を含む行の戻り値、Shift JIS第1バイトの範囲）の再現 |
| `tests/mkcorpus.pl` | コーパス作成。EUC-JPとShift_JISの両方で表せる文字だけに絞る |
| `tests/t3_encode.pl` | T3: JIS X 0208の94×94、半角カナ、JIS X 0212、CP932の2バイト全域、コーパス各行をEncodeと比較 |
| `tests/t4_getcode.pl` | T4: `getcode` の自動判定の正解率（コーパスの行と、乱数で作った文字列） |
| `tests/t5_speed.pl` | T5: EUC-JP → Shift_JIS の速度。jcode.pl 4方式とEncode 2方式 |
| `tests/t6_cgi.sh` | T6: 当時の形のCGIと pkf を今のPerlで実行 |
| `run_all.sh` | 上を順に実行 |

スクリプトはClaude Codeが書いた。

## 復元について

記事の作業フォルダは執筆後に削除していたため、ここにあるスクリプトはClaude Codeのセッションログに残っていた作成コマンドを再実行して復元したもの（2026-11-30）。`tests/` の6本（`t1_load.sh`、`t2_fixes.pl`、`mkcorpus.pl`、`t3_encode.pl`、`t4_getcode.pl`、`t5_speed.pl`）は当時の内容そのまま。T6は当時シェルから直接打ったコマンドを `t6_cgi.sh` にまとめた。`fetch.sh` と `run_all.sh` は、当時のダウンロードと実行の手順を再実行用に書き起こしたもので、iconvコマンドの速度計測は含めていない。

記事に使ったときの出力（`results/`）は残っていない。
