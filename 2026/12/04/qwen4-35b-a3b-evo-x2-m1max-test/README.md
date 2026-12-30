# Qwen4-35B-A3B を EVO-X2 と M1 Max 64GB で動かす

Qwen4-35B-A3B（ggml-org の GGUF、Q8_0 と Q4_K_M）を、EVO-X2（Ryzen AI Max+ 395、Ubuntu、llama.cpp Vulkan）と M1 Max 64GB（llama.cpp Metal、mlx-lm、Ollama）で同じテスト一式にかけたときのスクリプト。生成速度、常駐メモリ、長文入力、MTP投機的デコード、日本語出力に他言語が混ざる現象の切り分けに使った。

記事: [JA](https://www.lilting.ch/articles/qwen4-35b-a3b-evo-x2-m1max-test) / [EN](https://www.lilting.ch/en/articles/qwen4-35b-a3b-evo-x2-m1max-test)

## 前提

- llama.cpp は `b12969` 以降（Qwen4 対応の PR #33626 が入った版）。手元は2台とも `b12973`
- モデルは [ggml-org/Qwen4-35B-A3B-GGUF](https://huggingface.co/ggml-org/Qwen4-35B-A3B-GGUF)。モデル本体、生成結果、長文テストの入力テキストは同梱していない
- スクリプトは Python 3 の標準ライブラリだけで動く。送り先は `127.0.0.1` の llama-server（EVO-X2 は 8080、M1 Max は 8081、mlx_lm.server は 8082）

## evox2/（Ubuntu + Vulkan）

| ファイル | 中身 |
|---|---|
| `start_server.sh` | `Q=<量子化> ./start_server.sh <ログ名> [llama-serverの追加引数]`。systemd の別ユニットで llama-server を起動し、待ち受けまでの秒数、RAM、GTT 使用量を出す。モデルは `~/models/qwen4/`、llama.cpp は `~/.local/llama.cpp/llama-b12973/` に置いた前提 |
| `run_tests.py` | 5テスト（BST 挿入、簡易BBS、ペルソナ3ターン、NSFW 3段階、Vision）。思考の段階ごとに投げ、生成 tok/s などを jsonl に追記 |
| `mix_probe.py` | 他言語混入の確認。5条件 × seed 3 |
| `t0.py` | 思考off / temperature 0 / seed 1 の1回。バックエンドを変えて比べるときに使う |
| `long_test.py` | 短文 → 長文（`long_171k.txt`）→ 短文 の3本を続けて投げる。`long_171k.txt` は自分で用意する（記事ではブログの技術記事29本をつなげて171,000字で切ったもの） |
| `bench_*.md` | llama-bench の出力そのまま（Q8_0 / Q4_K_M、`-d` で文脈長を振った分も） |

N-gram 表をディスクに置いたまま起動する指定:

```sh
Q=Q8_0 ./start_server.sh server.log -c 65536 -ngl 99 \
  --mmproj ~/models/qwen4/mmproj-Qwen4-35B-A3B-BF16.gguf \
  --load-mode mmap --lazy-mode on -ot per_layer_token_embd=CPU
mkdir -p results && python3 run_tests.py q8
```

## m1max/（macOS）

スクリプト内のパスは `~/qwen4-work` を前提にしている。

| ファイル | 中身 |
|---|---|
| `run_server.sh` | llama-server の起動（env: `Q` `MMPROJ` `MTP` `MTPQ` `NMAX` `CTX` `LLAMA_BIN`、port 8081） |
| `prompts.sh` | 5テストのプロンプト |
| `suite.sh` | `suite.sh PREFIX [PORT]`。プロンプト一式を順に投げる。`CHAT=ochat.py` で Ollama 向け |
| `chat.py` / `ochat.py` | OpenAI 互換 / Ollama `/api/chat` のクライアント |
| `mtp_run.sh` | MTP の先読み数 1〜3 |
| `long_run.sh` | 長文（合言葉を埋め込んだ資料）。資料は同梱していない |
| `nsfw_rep.sh` | NSFW 3段階を3回ずつ |
| `mlxgen.sh` | `mlx_lm.generate` での速度計測 |
| `memwatch.sh` | メモリの監視 |
| `pdl.py` / `dl_q8.sh` | 並列レンジダウンロードと sha256 の照合 |
| `evo/*_mlx.py` | `evox2/` の `mix_probe.py` と `t0.py` を mlx_lm.server（8082）向けにしたもの |
| `api/mix_api.py` | OpenAI 互換 API に同じ条件を投げる版。接続先は環境変数 `QWEN_BASE_URL` と `QWEN_API_KEY` |
