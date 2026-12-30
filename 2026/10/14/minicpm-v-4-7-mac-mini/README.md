# MiniCPM-V 4.7をM4 Mac miniで動かす比較実験

M4・16GiB・macOS 26.5.2で実施。記事は `draft: true`、実験資材はローカル作成のみで未コミット・未プッシュ。

記事: [JA](https://www.lilting.ch/articles/minicpm-v-4-7-mac-mini) / [EN](https://www.lilting.ch/en/articles/minicpm-v-4-7-mac-mini)

## 結果

LES用分割版の35B-A3BがこのMac miniで動いた。MBPへの移動は行っていない。
一式16,623,585,508バイト（43ファイル）を内蔵SSDに保存し、公式エンジンのMetalバックエンドで推論した。

| 項目 | 手元での結果 |
|---|---|
| テキスト課題の最大RSS | 3.52〜3.53GB |
| テキストの生成速度 | 7.6〜8.0 tokens/s（CLI表示） |
| 画像課題の最大RSS | 4.60〜4.61GB |
| 画像の生成速度 | 5.8〜6.0 tokens/s（CLI表示） |
| コード生成、各3回 | MiniCPM-VとQwen3.8 Maxは各23/24。Sol・Opus・DeepSeekは各24/24 |
| イベント集計と資料照合 | 全モデルで正解 |
| 表の画像、各3回 | MiniCPM-V・Qwen3.5・Solとも全行転記に成功。合計計算はMiniCPM-VとQwenが0/3、Solが3/3 |

1GBは10億バイト。RSSを公式iPhone公称値3GBと同じ指標として扱わない。
DSparkなし、キャッシュ幅16・先読み8で測定した。通常の全重み入りQ4版は実行していない。

## 追加検証

元の表のMiniCPM-Vは、thinking onのテキスト・JSONで各3/3正答、画像で1/3。新しい10枚は転記が全条件10/10、合計はMiniCPM-Vのoff 4/10・on 3/10、Qwenのoff 2/10・on 10/10、Sol medium 10/10だった。MiniCPM-Vのonは9/10で思考終了マーカーが出ておらず、値の一致と出力形式は分けて記録した。

[入力形式・thinking・数字を変えた10問・DSparkの追加検証](additional/)を同じディレクトリへ追加した。元の比較結果はそのまま保持している。上の画像比較はthinking offの結果。

DSparkのテキスト3回では、生成速度が7.36 ± 0.23から8.05 ± 0.14 tokens/s、最大RSSが4.40〜4.46から5.52〜5.53GBへ変化した。画像のDSpark経路は位置不整合エラーで速度比較から除外。精度の追加試験は `additional/summary.json`、DSparkは `additional/dspark-summary.json` を参照。

## 内容

| ファイル | 内容 |
|---|---|
| `setup.sh` / `requirements.txt` | エンジンと分割版モデルを固定リビジョンで準備する手順 |
| `environment.json` | マシン、CLIバージョン、リビジョン、モデルの各ファイルサイズ |
| `run_probe.py` | llama-cli、Codex、Claude、ModelScope APIを呼び分ける。生回答・時間・プロセスRSSを保存 |
| `prompt-text.txt` | 前回の記事から引き継いだ3課題。採点対象外だった設問Dは削除 |
| `prompt-vision.txt` / `vision-table.png` | 画像用の質問と全モデル共通の入力PNG |
| `vision-table.svg` | 入力画像を生成した元の図。モデルには渡していない |
| `expected-vision.json` / `input-manifest.json` | 固定正解と入力ファイルのSHA-256 |
| `score_code_legacy.py` | 前回の24ケースを含む採点コード。`check_code`などを再利用 |
| `score.py` / `code-review.json` | 回答を抽出し、目視確認済みコードのハッシュが一致したものだけ実行 |
| `results.jsonl` / `runs/` | 1行1試行の記録と生ログ、回答JSON、生成コード |
| `scores.json` | 全試行の個別採点。パイロットの保存失敗も保持 |
| `summarize.py` / `summary.json` / `summary.csv` | 本測定を集計。平均・標本標準偏差と全試行値 |
| `validation/` | 公式画像例とPythonの巨大整数例の補助確認 |
| `source-manifest.json` | 外部出典と保存した原文のハッシュ |

## 再実行

`setup.sh` は内蔵SSDの `~/.cache/lilting-experiments/` を既定の保存先にする。
既存の比較結果を上書きしないので、新しい試行番号を指定する。

```bash
sh setup.sh
MINICPM_WORK="$HOME/.cache/lilting-experiments/minicpm-v47-runtime"
MINICPM_PYTHON="$MINICPM_WORK/venv/bin/python"
MINICPM_BINARY="$MINICPM_WORK/llama.cpp-omni/build/bin/llama-cli"

# 短い起動確認
"$MINICPM_PYTHON" run_probe.py minicpm --task smoke --trial 10 \
  --binary "$MINICPM_BINARY" --context 2048 --max-tokens 32 --timeout 180

# テキスト課題。GPUを使う試行は1つずつ実行する
"$MINICPM_PYTHON" run_probe.py minicpm --task text --trial 10 \
  --binary "$MINICPM_BINARY" --max-tokens 3072

# 同じPNGの画像課題
"$MINICPM_PYTHON" run_probe.py minicpm --task vision --trial 10 \
  --binary "$MINICPM_BINARY" --max-tokens 1024

# ログイン済みのCLI / 自分のModelScope認証を使用
"$MINICPM_PYTHON" run_probe.py sol --trial 10
"$MINICPM_PYTHON" run_probe.py opus --trial 10
"$MINICPM_PYTHON" run_probe.py qwen --trial 10 --max-tokens 3072
"$MINICPM_PYTHON" run_probe.py deepseek --trial 10 --max-tokens 3072
"$MINICPM_PYTHON" run_probe.py qwen-vl --task vision --trial 10 --max-tokens 1024
```

ModelScopeは `MODELSCOPE_API_KEY`、未設定時のみ `~/.qwen/auth.json` の `qwen-ambassador.key` を読み取る。
APIキーは保存・表示しない。Qwen-Ambassador名義のモデルはアカウントの利用権限に依存する。

`run_probe.py` は各試行でプロセスを起動し直す。OSのファイルキャッシュは消さない。
MiniCPM-Vのseedは `41 + trial`、temperatureは0.2。APIも0.2で、CLIのSol/Opusはmedium。
CLIの内部プロンプト、推論量、出力上限はAPIと一致しない。時間は起動・ロード・通信を含む壁時計時間で、モデルだけの速度順位には使わない。

## 採点の再計算

```bash
# 回答JSONと生成コードを取り出す。コードは実行しない
"$MINICPM_PYTHON" score.py
# 生成コードを確認し、確認したファイルのSHA-256をcode-review.jsonへ追加してから実行
"$MINICPM_PYTHON" score.py --run-code-reviewed
"$MINICPM_PYTHON" summarize.py
```

既存15回答のコードは目視確認済み。新しい回答はレビューとハッシュ追加を行うまで採点実行されない。
`score_code_legacy.py` の構文検査だけを安全な実行環境とは見なさない。
本測定はテキストが5モデル×3試行、画像が3モデル×3試行。単一の小課題の反復であり、一般的な性能ベンチマークではない。

## 途中で起きたこと

`minicpm-text-1` はモデルが回答を完了した後、CLIのプロンプト省略表示に不正なUTF-8が含まれ、記録スクリプトが読み取りに失敗した。
生ログと失敗記録はそのまま保持し、`read_text(errors="replace")` にした上で `minicpm-text-2`〜`4` を本測定として実行した。
モデル・プロンプト・推論設定を変えていない。元の1試行は集計から除外し、モデルの能力エラーとして数えない。

公式画像例は、公式の `refract.png` と質問 `What causes this phenomenon?` をGGUF CLIへ送った補助確認。
Transformersの公式コードをそのまま実行したものではない。出力上限256トークンで文章の途中で終了したため、比較の採点・速度表には含めていない。

最初のビルドでは `llama-server` ターゲットが存在せず停止した。公式forkの `llama-cli` を使うことで実行できた。
エンジン本体に修正は入れていない。

## 公開状態

記事の公開予定日は2026年10月14日。実験は10月13日に実施したため、実行日時と生ログ中のコマンドには13日の記録が残る。全ジョブ終了後に公開日別ディレクトリへ移動し、生ログの過去の絶対パスは改変していない。

文体チェックは依頼により省略。出典照合とDEVのHTML・ブラウザ表示はブログ側の `work/minicpm-v47-20261013/` に記録。
公開時はこのディレクトリをGitHubへ反映し、記事の本文リンクとルートIndexのローカルプレビューURLを公開URLへ差し替える。
