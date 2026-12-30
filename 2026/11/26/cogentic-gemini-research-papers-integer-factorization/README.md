# Cogenticの架空プレイ論文の構成 A_d を組んで回す

Google Researchの [cogentic_research_papers](https://github.com/google-research/google-research/tree/4a7bc8ab0bc7/cogentic_research_papers) にある「Polynomial Dimension Dependence for Fictitious Play Convergence」の定理1を確かめる。論文の行列 $A_d$ を定義どおりに有理数・整数で厳密に組み、同時架空プレイ（定義1、辞書順のタイブレーク）を回す。

記事: [JA](https://www.lilting.ch/articles/cogentic-gemini-research-papers-integer-factorization) / [EN](https://www.lilting.ch/en/articles/cogentic-gemini-research-papers-integer-factorization)

## 実行方法

Python 3（標準ライブラリだけ）。手元ではPython 3.14.4、M4 Mac mini。

```sh
python3 run_d1.py                       # d=1（RPS＋ブートストラップ戦略）。0.2秒ほど
python3 build_check.py 2                # A_2 を組み、補題の等式を確かめる（3, 4 も可）
python3 run_dN.py 2 20000000 200000     # d=2。44秒ほど
python3 run_dN.py 3 10000000 200000     # d=3。85秒ほど
python3 run_dN.py 4 3000000 200000      # d=4。3分半ほど
python3 summarize.py 2 3 4              # results/summary.txt の元
python3 indep_check.py                  # fp_core.py の2人版シミュレーターで d=2, 3 を別に確認
```

`run_dN.py d R T2` の R は1人版で進める区間の数、T2 は1手ずつの2人版のラウンド数。`results/` に記事に使ったときの出力を置いた。

## ファイル

| ファイル | 中身 |
|---|---|
| `fp_core.py` | 定義1の同時架空プレイ（2人版、1手ずつ）と定義3のブートストラップ |
| `run_d1.py` | d=1 |
| `construct.py` | 定義4〜13と定義3。`check_level()` で補題7〜9、11、13、15、18、20〜26の等式を確かめる |
| `sim_event.py` | 同じ手が続く区間をまとめて進める1人版の厳密シミュレーター。区間の境目ごとに同点を判定 |
| `run_dN.py` | d≥2の構成、2人版と1人版の実行、論文の定数 $T_0(d)$・$\kappa_d$、補題30の式の評価、予測状態から始める区間の確認 |

`construct.py`、`sim_event.py`、`run_dN.py`、`build_check.py`、`summarize.py` はClaude Codeのサブエージェントが論文から実装した。

## 結果

| d | 行列 | t≥2の同点 | 双対ギャップ（回せた範囲） | $k_0(d)$ | $T_0(d)$ |
|---|---|---|---|---|---|
| 1 | 4×4 | 0回 | 傾き −0.513 | - | - |
| 2 | 17×17 | 0回 | ほぼ $2/T$ | 約 $10^{28.7}$ | 約 $10^{63}$ |
| 3 | 34×34 | 0回 | ほぼ $2/T$ | 約 $10^{120.5}$ | 約 $10^{371}$ |
| 4 | 55×55 | 0回 | ほぼ $2/T$ | 約 $10^{771.4}$ | 約 $10^{3100}$ |

定理1のギャップの下界 $\kappa_d T^{-1/(d+1)}$ は $T \ge T_0(d)$ での主張で、回せた範囲（$10^{14}$ ラウンドまで）はそれよりはるかに手前。

## 分かっていないこと

- 傾き −1/(d+1) は補題30の式を評価して出したもので、シミュレーションでは確かめていない
- 予測状態から始める区間の確認は、その時点の状態が論文の予測どおりという前提つき
