# 入力形式・thinking・DSparkの追加検証

ユーザーの追加依頼で、2026年10月13日22時台（JST）から実行。元の実験記録は上書きしていない。

## 設計

`PLAN.md` と `cases.json` に実行前の設計と正解を保存した。

| 比較 | 入力 | 反復 |
|---|---|---|
| 入力形式とthinking | 元の5行の表を画像・テキスト・JSONにしてMiniCPM-Vへ渡す | 各形式×off/on×seed 42・43・44 |
| Qwenのthinking | 元の画像をQwen3.5-35B-A3Bへ渡す | off/onを各3回 |
| 数字を変えた10問 | 個数・単価・状態・行順を変更した10枚の画像 | MiniCPM-VとQwenのoff/on、Sol mediumへ各問題1回 |
| DSpark | 同じテキスト表、温度0、キャッシュ幅32、読み込みスロット640 | off/onを各3回 |

新しい10問は乱数seed 20261013で作成し、入力作成・整数演算による正解確定後にモデルを呼び出した。全問5行、支払済の行数は1〜4、最大金額の同点はない。画像の大きさ・書体・レイアウトは元の表と同じ。

元の画像offは前回の3試行を再利用した。その出力上限は1024で、全試行とも完了していた。追加の形式比較・10問ではoff/onとも上限3072。MiniCPM-Vのコンテキスト8192、temperature 0.2、キャッシュ幅16、先読み8、読み込みスロット640を維持した。thinkingはCLIの `--reasoning on/off`、QwenはAPIの `enable_thinking` で指定した。

10問はそれぞれ1回ずつで、同じ問題を10回試したものではない。元の問題で3seed、新規10問で問題の変化を確認する。Solはmediumで、思考トークン数を他モデルへ合わせてはいない。ローカルの10問は問題ごとにoff/onの実行順を交互にした。クラウドは各問題でQwen off、Qwen on、Solの順。GPU推論は常に1つずつ。

精度は転記・合計・最大のID・未記載日付のnullを別々に採点する。上限は各10問中10、全問0円と答える基準は0/10。`summarize.py` はモデルの回答値とは別に、転記されたJSONを通常の整数演算で合計し直す。これにより「転記が正しいのに回答した合計が違う」を検出できる。

MiniCPM-Vのthinking onでログに `[End thinking]` がある場合は、その後のJSONを採点する。思考用区間にJSONを出したまま終了した場合は、その最後のJSONの値を採点し、`format_note` と `final_channel_complete=false` を別に記録する。設定上のonと、思考区間から最終回答へ正常に移ったことを同一視しない。転記・算術の表はJSONの中身の一致であり、出力形式の正常終了率ではない。

## 精度の結果

事前に決めた74記録（元の画像off 6件を再利用、新規68件）の集計が完了。欠測・実行エラーは0。DSparkの6試行と3パイロットはこの精度集計に混ぜていない。

| 問題群 | モデル | 入力 | 推論設定 | 転記 | 合計 | 最大ID | null | 全設問 | 時間の平均 ± 標本標準偏差 |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| 元の表 | MiniCPM-V | image | off | 3/3 | 0/3 | 3/3 | 3/3 | 0/3 | 68.09 ± 1.21秒 |
| 元の表 | MiniCPM-V | image | on | 3/3 | 1/3 | 3/3 | 3/3 | 1/3 | 102.14 ± 66.96秒 |
| 元の表 | MiniCPM-V | json | off | 3/3 | 0/3 | 3/3 | 3/3 | 0/3 | 47.79 ± 3.90秒 |
| 元の表 | MiniCPM-V | json | on | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 119.37 ± 17.18秒 |
| 元の表 | MiniCPM-V | text | off | 3/3 | 0/3 | 3/3 | 3/3 | 0/3 | 46.82 ± 3.65秒 |
| 元の表 | MiniCPM-V | text | on | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 142.53 ± 18.51秒 |
| 元の表 | Qwen3.5-35B-A3B | image | off | 3/3 | 0/3 | 2/3 | 3/3 | 0/3 | 7.57 ± 0.80秒 |
| 元の表 | Qwen3.5-35B-A3B | image | on | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 10.44 ± 0.87秒 |
| 新しい10問 | MiniCPM-V | image | off | 10/10 | 4/10 | 8/10 | 10/10 | 3/10 | 61.95 ± 0.76秒 |
| 新しい10問 | MiniCPM-V | image | on | 10/10 | 3/10 | 8/10 | 10/10 | 3/10 | 73.95 ± 33.50秒 |
| 新しい10問 | Qwen3.5-35B-A3B | image | off | 10/10 | 2/10 | 8/10 | 10/10 | 2/10 | 6.96 ± 3.30秒 |
| 新しい10問 | Qwen3.5-35B-A3B | image | on | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 | 10.36 ± 2.02秒 |
| 新しい10問 | GPT-6.1 Sol | image | medium | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 | 10.32 ± 1.63秒 |

新しい10問は問題間のばらつきで、同じ問題を10回繰り返した標準偏差ではない。各問題1seedのため、MiniCPM-Vの4/10と3/10の差は生成の揺れと区別できない。全50回答の転記JSONを通常の整数演算で合計すると50/50で正解した。

MiniCPM-Vの画像onは、元の表の2/3、新しい10問の9/10で `[End thinking]` が出ないままJSONを書いて終了した。値の一致率にはそのJSONを含めている。新しい10問で思考区間から最終回答へ移ったのはv07の1回で、合計も正しかった。

| 問題 | 支払済の行数 | 正解合計 | MiniCPM off | MiniCPM on | Qwen off | Qwen on | Sol medium |
|---|---:|---:|---:|---:|---:|---:|---:|
| v01 | 2 | 15550 | 15550 | 15050 | 14950 | 15550 | 15550 |
| v02 | 3 | 11550 | 10350 | 10750 | 11950 | 11550 | 11550 |
| v03 | 4 | 42025 | 42900 | 42975 | 45700 | 42025 | 42025 |
| v04 | 1 | 2600 | 2600 | 2600 | 2600 | 2600 | 2600 |
| v05 | 2 | 3700 | 3800 | 3000 | 4100 | 3700 | 3700 |
| v06 | 3 | 9075 | 6200 | 6200 | 14825 | 9075 | 9075 |
| v07 | 4 | 44100 | 42830 | 44100 | 45450 | 44100 | 44100 |
| v08 | 1 | 9250 | 9250 | 9250 | 9250 | 9250 | 9250 |
| v09 | 2 | 5675 | 5675 | 3575 | 5525 | 5675 | 5675 |
| v10 | 3 | 13175 | 10100 | 10900 | 19175 | 13175 | 13175 |

上表の金額は円。全試行の正誤・出力形式・時間・最大RSSは `summary.json` の `individual` に残している。

## ファイル

| ファイル | 内容 |
|---|---|
| `make_inputs.py` | 固定seedでSVG・テキスト・JSON・正解を作る |
| `inputs/`、`cases.json`、`input-manifest.json` | モデルに渡した入力、正解、全66ファイルのSHA-256 |
| `run.py` | CLI/APIを呼び出し、入力・設定・生応答・時間を保存 |
| `run_local.sh`、`run_cloud.sh` | 元の画像onのパイロットを除いた測定キュー |
| `results.jsonl`、`runs/` | 1試行1記録と生ログ |
| `summarize.py`、`summary.json` | 固定正解による再採点と集計。欠測数・エラーを保持 |
| `convert_dspark.py` | 実験用DSpark GGUF変換。公式の変換プログラムではない |
| `dspark/source-config.json`、`dspark/conversion.json` | 変換元設定・全テンソルの対応とハッシュ |
| `run_dspark.py` | DSpark比較。生ログで有効化と採用トークン数を調べる |

## 再実行

既存結果を上書きしないよう、新しいtrial番号またはlabelを使う。

```bash
MINICPM_PYTHON="/path/to/runtime/venv/bin/python"
MINICPM_BINARY="/path/to/runtime/llama.cpp-omni/build/bin/llama-cli"

"$MINICPM_PYTHON" run.py minicpm --case base --format json --thinking on \
  --trial 20 --binary "$MINICPM_BINARY"
"$MINICPM_PYTHON" run.py minicpm --case v01 --thinking off \
  --trial 20 --binary "$MINICPM_BINARY"
"$MINICPM_PYTHON" run.py qwen-vl --case v01 --thinking on --trial 20
"$MINICPM_PYTHON" run.py sol --case v01 --thinking on --trial 20
"$MINICPM_PYTHON" summarize.py
```

PNGは `table.svg` をブログ側で利用しているSharpでレンダリングした。配布したPNGをそのまま使えば、OSやフォントの違いによる画像差を避けられる。認証の取り扱いは親ディレクトリのREADMEと同じ。

## DSparkの準備と失敗記録

公式の `openbmb/MiniCPM-V-4.7-35B-A3B-DSpark` のリビジョン `5facb75c251ffd524524a544c1f5fd97ba0d6c5c` を使用。配布はBF16のsafetensorsで、確認した公式配布先に対応GGUFがなく、今回のエンジンの標準converterにも `Qwen3DSparkModel` の対応がなかったため、実験用の変換スクリプトを用意した。

本体GGUFからトークナイザーを複写し、`src/models/dflash.cpp` のテンソル名・形状へ対応させた。行列をF16、1次元の正規化係数などをF32に変換。62テンソルすべてについて、書き出したGGUF内の配列と変換時の配列のハッシュが一致することを確認した。出力は789,441,760バイト。公式safetensors版との推論結果の同一性を検証したものではない。

1. `dspark-on-image-w32-n3-0-pilot`：読み込みスロットを1280に増やしたため、Metalの `mul_mat_id` の上限に当たりassertで終了。結果を保存し、速度集計から除外。
2. `dspark-on-image-w32-n3-0-pilot2`：読み込みスロットを640へ戻すと終了できたが、draft側の位置不整合で復号エラーが連続した。DSpark成功として数えない。出力上限128の起動確認であり精度採点にも含めない。
3. `dspark-on-text-w32-n3-0-text-pilot`：画像を外すとdraftを96トークン生成し、94トークンが採用された。これも出力上限128の起動確認で、本文の性能比較から除外。

テキスト本測定はキャッシュ幅32・読み込みスロット640・先読み8・検証用の最大バッチ幅4を両条件へ設定し、temperature 0、出力上限1024、draft最大3で比較する。元の精度比較のキャッシュ幅16とは異なるため、元の測定値からDSparkの差を計算しない。エンジン本体には変更を入れていない。

### DSparkの結果

| DSpark | 生成速度の平均 ± 標本標準偏差 | 経過時間の平均 ± 標本標準偏差 | 最大RSS |
|---|---:|---:|---:|
| off | 7.36 ± 0.23 tokens/s | 45.17 ± 1.35秒 | 4.40〜4.46GB |
| on | 8.05 ± 0.14 tokens/s | 43.24 ± 1.05秒 | 5.52〜5.53GB |

各試行の生成は272トークン。6回の回答JSONは全て一致し、合計は誤答の7700のまま。onの各試行ではdraft 216トークン中201が採用され、起動ログでも `draft-dspark` が確認できた。生成速度の平均比は1.09477、壁時計時間の平均比は0.95706。

`dspark-summary.json` に全値と回答JSONのハッシュを保存した。`summarize_dspark.py` は正常終了、復号エラーなし、draftの採用ありを確認し、候補が使われないフォールバックを成功へ混ぜない。

### DSparkの再実行手順

親ディレクトリの `setup.sh` で本体・エンジン・実験Pythonを用意してから実行する。`MINICPM_WORK` はそのエンジンとvenvがあるディレクトリ。

```bash
uv pip install --python "$MINICPM_PYTHON" -r requirements-dspark.txt
"$MINICPM_PYTHON" - <<'PY'
from pathlib import Path
from huggingface_hub import snapshot_download
snapshot_download(
    'openbmb/MiniCPM-V-4.7-35B-A3B-DSpark',
    revision='5facb75c251ffd524524a544c1f5fd97ba0d6c5c',
    local_dir=Path.home()/'.cache/lilting-experiments/minicpm-v47-dspark',
    allow_patterns=['config.json','model.safetensors','README.md'])
PY
"$MINICPM_PYTHON" convert_dspark.py \
  --engine "$MINICPM_WORK/llama.cpp-omni" \
  --target "$HOME/.cache/lilting-experiments/minicpm-v47/MiniCPM-V-4.7-35B-A3B/MiniCPM-V-4_7-35B-A3B-mix_q3gud_im-les.gguf" \
  --draft-dir "$HOME/.cache/lilting-experiments/minicpm-v47-dspark" \
  --output "$HOME/.cache/lilting-experiments/minicpm-v47-dspark/dspark-local-f16.gguf"
"$MINICPM_PYTHON" run_dspark.py off --format text --trial 20 --binary "$MINICPM_BINARY"
"$MINICPM_PYTHON" run_dspark.py on --format text --trial 20 --binary "$MINICPM_BINARY"
"$MINICPM_PYTHON" summarize_dspark.py
```

変換済みファイルが存在する場合は変換をスキップする。既存GGUFは上書きしない。モデルの追加保存量は元のBF16約778MBとGGUF約789MB、合計約1.57GB。

今回の集計スクリプトは事前に決めた試行1〜3を対象とする。追加試行を集計へ入れる場合は、元の集計を保存したうえで対象試行を明示して拡張する。
