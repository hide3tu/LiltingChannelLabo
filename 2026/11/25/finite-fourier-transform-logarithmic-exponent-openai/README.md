# 有限フーリエ変換の対数指数1/2の論文の予測式を検算する

OpenAIの「[The logarithmic exponent of finite Fourier transforms](https://github.com/openai/math/tree/main/preprints/The-logarithmic-exponent-of-finite-Fourier-transforms-November-24-2026)」（2026年11月24日付）の第4節「Prediction and exact spectral repair」に書かれた予測の式を、全部の組み合わせを数えるか厳密に計算して確かめる。乱数は使わない。

記事: [JA](https://www.lilting.ch/articles/finite-fourier-transform-logarithmic-exponent-openai)（ドラフト）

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
