# NatuPyの19点と簡易メッシュを動かして見るビューア

[NatuPy](https://github.com/mino-minomushi/NatuPy)（確認したコミットは `dfc65a6`）が返す表面19点を、画面に描いて動かすためのスクリプト。
記事「乳揺れをFEMで解いて1コマ約1ミリ秒の式に落とすNatuPyの中身を読んだ」（ドラフト）で使った。

NatuPy本体はこのフォルダに入っていない。別にcloneして、そのパスを渡す。

```bash
git clone --depth 1 https://github.com/mino-minomushi/NatuPy /tmp/NatuPy

# tkinterの窓でリアルタイム表示（Python標準ライブラリだけ）
uv run --python 3.12 python natupy_viewer.py /tmp/NatuPy
uv run --python 3.12 python natupy_viewer.py /tmp/NatuPy --condition sports --softness 2

# 8秒で閉じて、式・メッシュ・描画の時間の内訳を表示
uv run --python 3.12 python natupy_viewer.py /tmp/NatuPy --seconds 8

# 400 mLの4条件を並べたPNG連番を書き出して動画にする
uv run --python 3.12 --with pillow python natupy_viewer.py /tmp/NatuPy --record rec
ffmpeg -stream_loop 5 -framerate 60 -i rec/f%03d.png -vf scale=960:-2 -c:v libvpx-vp9 -b:v 0 -crf 42 -pix_fmt yuv420p -an run.webm

# 描画なしで、頂点数ごとのメッシュ変形の時間を測る
uv run --python 3.12 --with numpy python natupy_viewer.py /tmp/NatuPy --bench

# 記事の静止図4枚
uv run --python 3.12 --with matplotlib --with pillow python figs.py /tmp/NatuPy out
```

| ファイル | 内容 |
|---|---|
| `natupy_viewer.py` | ビューア本体。窓表示、PNG連番の書き出し、頂点数ごとの計測 |
| `figs.py` | 記事の静止図（19点の配置、片効き拘束の関数、走りの上下幅、N3の波形） |

- 入力はNatuPyの `validation/run_unseen.csv`（調整に使っていない走り、1周期約0.667秒）を60 fps相当の40コマへ線形補間したもの
- 格子はNatuPyに入っているものではなく、19点の立位座標のまわりに張った仮の曲面。頂点への広げ方は `examples/character.py` の `vertex_weights()` と同じ式
- 動画の書き出しにはmacOSのヒラギノフォントのパスを直接指定している
