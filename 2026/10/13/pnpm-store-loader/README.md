# pnpm Store Loaderの隔離環境テスト

2026年10月13日の実験用スナップショット。記事: [JA](https://www.lilting.ch/articles/pnpm-store-loader) / [EN](https://www.lilting.ch/en/articles/pnpm-store-loader)

macOS ARM64用。既存のNode.js、pnpm、ブログの依存ディレクトリを変更せず、別ディレクトリに配布バイナリ、ストア、キャッシュ、試験用プロジェクトを作る。OSの権限制限を行うサンドボックスではない。

## 実行

Python 3.12以上とネットワーク接続を使う。WORKには新規の作業ディレクトリを指定する。

```sh
python3 bootstrap.py /absolute/path/to/WORK
python3 runner.py /absolute/path/to/WORK tools
python3 runner.py /absolute/path/to/WORK simple
python3 runner.py /absolute/path/to/WORK native
python3 bootstrap.py /absolute/path/to/WORK --node-version 24.18.0 --toolchain-file toolchain-node24.json
python3 runner.py /absolute/path/to/WORK native24
```

`simple`はnanoid 5.1.5、picocolors 1.1.1を使用する。ESM、CommonJS、JSON import、通常のファイルAPI、直接node起動とpreload付き起動を比べる。

`native`はNode.js 26.10.0、`native24`はNode.js 24.18.0でsharp 0.34.5とbetter-sqlite3 12.6.2を比べる。後者は`SHARP_IGNORE_GLOBAL_LIBVIPS=1`を設定し、ホストのlibvipsを検出してソースビルドに切り替わることを避ける。

インストールスクリプトの許可対象はsharpとbetter-sqlite3のみ。失敗するケースも実験の一部なので、各コマンドの終了コードは`WORK/results.jsonl`で確認する。標準出力・エラー・macOSの`time -l`による計測値は`WORK/logs/`へ保存する。既存ログと同じラベルでは再実行しない。

## ブログのコピー

`blog.py`は指定したブログからsrc、public、scripts、testsと必要な設定だけをコピーする。元のnode_modulesや環境設定ファイルはコピーしない。コピー内のビルド承認は`allowBuilds`へ移し、依存バージョンは元のlockfileを使う。

```sh
python3 blog.py /absolute/path/to/WORK /absolute/path/to/LiltingChannelWeb isolated prepare
python3 blog.py /absolute/path/to/WORK /absolute/path/to/LiltingChannelWeb isolated install
python3 blog.py /absolute/path/to/WORK /absolute/path/to/LiltingChannelWeb isolated test
python3 blog.py /absolute/path/to/WORK /absolute/path/to/LiltingChannelWeb isolated build
```

`isolated`を`loaded`、`native-excluded`、`astro-excluded`に替えると、各条件を別のコピーへ作成する。ブログのコピーは非公開の作業資材で、このディレクトリには含めない。

## 計測の範囲

速度比較を目的にホストの負荷やOSキャッシュを制御した実験ではない。インストールはストアを共有して順番に実施するため、初回とキャッシュ利用時の時間をそのまま速度比として扱わない。`seconds`はPython側の待機を含み、`time_real_seconds`は取得できた場合のコマンド実時間。`max_rss_bytes`はmacOS timeの最大常駐メモリ値で、プロセスツリー全体の同時使用量を合算した値ではない。

## 今回の結果

| ケース | 結果 |
|---|---|
| 小さなJS依存、Node.js 26.10.0 | isolated / loadedともにESM、CommonJS、JSON import成功 |
| loadedの仮想パスをfsで読む | ENOENT。picocolors除外で成功 |
| Node.js 26.10.0のネイティブ依存 | 通常配置でもインストール失敗。loaderの評価と分離 |
| Node.js 24.18.0のネイティブ依存 | sharp・better-sqlite3除外で画像8×8、SQL結果42 |
| ブログ isolated | テスト51件、DEVブラウザ表示、5,861ページのビルド成功 |
| ブログ loaded、5パッケージ除外 | tsconfigとViteのpackage.jsonの読み込みで停止 |
| ブログ loaded、さらにastro除外 | 41テスト成功。残りはbetter-sqlite3の解決、DEVとビルドはastro/configの解決で停止 |
| 同じastro除外構成からpnpm exec node | astro/configとbetter-sqlite3の両方を利用できた |

5パッケージはsharp、better-sqlite3、esbuild、vitest、tesseract.js。ブログ全条件でtesseract.jsのビルドを明示的に拒否した。初回は判断が未指定だったため通常配置でもインストールが止まっている。除外設定とビルド承認は別の操作になる。

`results/commands.jsonl`に失敗を含む実行記録、`results/layouts.json`に配置の集計、対応する`.log`に出力を保存した。`$WORK`、`$SOURCE`、`$NODE22`、`$PLAYWRIGHT`はローカルパスの置換記号。ブログ全体の生成ログとHTMLは同梱していない。

```sh
python3 blog.py /absolute/path/to/WORK /absolute/path/to/LiltingChannelWeb astro-excluded resolver
python3 dev_probe.py /absolute/path/to/WORK isolated --port 4461 --playwright-path /path/to/playwright
python3 export_results.py /absolute/path/to/WORK
```

DEV確認では指定ポートが空いていることを先に確認する。Astro 7がバックグラウンド化した場合も、確認用コピーの`astro dev stop`で停止する。既存ブログのDEVサーバーには触れない。
