# 有限フーリエ変換の対数指数1/2の論文の予測式を検算する

OpenAIの「[The logarithmic exponent of finite Fourier transforms](https://github.com/openai/math/tree/main/preprints/The-logarithmic-exponent-of-finite-Fourier-transforms-November-24-2026)」（2026年11月24日付）の第4節「Prediction and exact spectral repair」に書かれた予測の式を、全部の組み合わせを数えるか厳密に計算して確かめる。乱数は使わない。

記事: [JA](https://www.lilting.ch/articles/finite-fourier-transform-logarithmic-exponent-openai) / [EN](https://www.lilting.ch/en/articles/finite-fourier-transform-logarithmic-exponent-openai)

## 実行方法

Python 3（標準ライブラリだけ）。手元ではPython 3.14.4、M4 Mac miniで、どの段も2秒以内で終わった。

```sh
python3 repair_check.py stage1   # 論文の m=3 の一次式の例
python3 repair_check.py stage2   # 補題 lem:count-predict の多項式 P_beta が窓の中で積の値に一致するか
python3 repair_check.py stage3   # 窓の幅 D と m の関係、窓の外に出る割合
```

`results/` に、記事に使ったときの出力（JSON）を置いた。

## 各段の中身

| 段 | 確かめること | 方法 |
|---|---|---|
| stage1 | 論文に載っている3つの2値クエリの例。窓 1 ≤ c ≤ 2 で `(-1)^|β| (2c-3)` が `(-1)^|k|` に一致し、窓の外のずらしが論文の例と同じか | k 8通り × β 8通りを全部調べる |
| stage2 | 補題の証明どおりに組み立てた `P_β` が、窓の中では積の値 `z` にちょうど一致し、窓の外では一致しないか | ℓ=2（m=3, 6）、ℓ=3（m=3, 4）で k と β のすべての組み合わせ。論文の窓と、中央の幅2の窓の両方 |
| stage3 | 論文のパラメータ `r, B, u, v` から決まる窓の幅 `D` と、c の取りうる範囲の幅 `m(ℓ-1)` の比較。窓の外に出る割合（厳密値）、Hoeffdingの評価、目標 `1/(2m^3)` を満たす最小の窓の幅 | c の分布を整数で厳密に計算する |

stage2の複素数は浮動小数点で計算し、差が `1e-6` 未満を一致とした。

## 分かっていないこと

`D` は予測の多項式の次数で、論文の構成で実際に使う計算の段数やゲート数ではない。このスクリプトからFFTより何倍速いかは分からない。

## Lean証明の確認（`lean/`）

openai/math コミット `3344da5` の `OAI.LinearAlgebra.FiniteFourier.Main` が、`ComparatorChallenges/ExactFourier.lean` の3定理（`OAI.ExactFourier.main_theorem`、`fourierComplexity`、`batchedFourierComplexity`）を証明しているかを、Comparatorを使わずに項目ごとに確かめたときのスクリプト。M1 Max 64GB、Lean v4.34.1で実行した。

| ファイル | 中身 |
|---|---|
| `trace_imports.py` | 入口のモジュールから `OAI.*` の `import` をたどり、必要なファイルの一覧（`deps.txt`）と外部ライブラリ名（`external.txt`）を出す。`python3 trace_imports.py <openai/math>/lean OAI.LinearAlgebra.FiniteFourier.Main` |
| `lakefile.lean`、`lean-toolchain` | 取り出したファイルをビルドしたプロジェクトの設定。依存は元の `lakefile.lean` と同じコミット・同じ順で宣言した |
| `Axioms.lean` | 3定理の `#print axioms`。`lake env lean Axioms.lean` |
| `CompareChallenge.lean` | チャレンジ側と証明側を別々の環境に読み込み、チャレンジで宣言された定数の種類・宇宙パラメータ・型・定義の中身・帰納型の構成子を比べる。定理は型だけ。`lake env lean --run CompareChallenge.lean <チャレンジ> <証明> <定理名...>` |

手順の概要。

1. `trace_imports.py` で依存を取り出し、`OAI/` と `ComparatorChallenges/ExactFourier.lean` を新しいプロジェクトへコピーする（8,115ファイル、1,010,494行）
2. `lake update` のあと、元のリポジトリの `lean/patches/` から `PrimeNumberTheoremAnd`、`StrongPNT`、`fixed-point-theorems`、`lemmata` の `*-lean4341.patch` を各パッケージで `git apply` する（元の `lakefile.lean` は自動で当てるが、このプロジェクトでは手で当てた）
3. `lake build OAI.LinearAlgebra.FiniteFourier.Main ComparatorChallenges.ExactFourier`
4. `Axioms.lean`、`CompareChallenge.lean` を実行する
5. 比較の検出力の確認として、`sed 's|(1 : ℝ) / (2 : ℕ)|(1 : ℝ) / (3 : ℕ)|g'` でチャレンジの写し `ExactFourierMut.lean` を作り、同じ比較をする
6. `lake env leanchecker --fresh OAI.LinearAlgebra.FiniteFourier.Main`

`results/` の中身。

| ファイル | 中身 |
|---|---|
| `deps.txt`、`external.txt` | 依存するモジュールの一覧と外部ライブラリ名 |
| `build-summary.txt` | ビルドの警告、完了行、時間と最大メモリ（`/usr/bin/time -l`） |
| `slowest-modules.txt` | モジュールごとのビルド時間の上位20件 |
| `axioms.txt` | `#print axioms` の出力 |
| `compare.txt` | 元のチャレンジと書き換えた写しでの比較の出力 |
| `leanchecker-summary.txt` | `leanchecker --fresh` の時間・最大メモリ・終了コード |

| 項目 | 結果 |
|---|---|
| ビルド | 成功。15,427秒、最大メモリ約27.7GB |
| 公理 | 3定理とも `propext`、`Classical.choice`、`Quot.sound` |
| 主張の比較 | カーネルの定数241個すべて一致（コンパイラーだけが使う補助名63個は除外） |
| 書き換えた写し | `FourierComplexityTheorem`、`BatchedFourierComplexityTheorem` の2件が不一致 |
| `leanchecker --fresh` | エラーなし。14,549秒、最大メモリ約36.1GB |
