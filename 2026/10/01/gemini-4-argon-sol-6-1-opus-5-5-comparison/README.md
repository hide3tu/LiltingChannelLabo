# Gemini 4 Argon・GPT-6.1 Sol・Opus 5.5の比較に使った小テスト

2026年10月1日にM4 Mac mini（16 GiB、macOS 26.5.2）から実行。
モデル推論はクラウド側。Gemini 4 ArgonはAGYのモデル一覧にないため未実測。
Gemini 3.8 Flash Highは参考値として別モデルと明記する。

Codex CLI 0.159.2 / Claude Code 2.1.285 / AGY changelog先頭1.2.14。
SolとOpusはmedium、Gemini 3.8 FlashはHigh。各モデル2回、新しい空の一時ディレクトリから起動。
CLI起動から終了までの壁時計時間で、システム指示・通信・推論量の差も含む。

## 再実行

各CLIでログインした状態で、このディレクトリから実行する。

```sh
python3 run_probe.py sol --trial 1
python3 run_probe.py opus --trial 1
python3 run_probe.py gemini38 --trial 1
python3 run_probe.py gemini38 --trial 2
python3 run_probe.py opus --trial 2
python3 run_probe.py sol --trial 2
```

回答のコードを目視確認してから `python3 score_probe.py` を実行する。
採点には標準ライブラリだけを使う。採点前にASTで危険な構文を簡易確認するが、汎用の安全なサンドボックスではない。
保存済みの回答は answers/、24ケースの詳細は scores.json。
rawのセッションIDなどは公開用の資材に含めていない。

## 採点

- コード: 区間統合の24ケース。正常系11、異常系13。入力を変更せず、接する区間を統合しない。巨大整数も正常入力。
- 集計: IDごとに最大versionを選び、同じversionなら到着が後の行を優先。paidだけ通貨別合計。
- 資料照合: A〜Cの3問。

資料照合Dは、初回回答確認後に採点から除外した。
「資料に明記されていない」と「一回では証明できない」の分類が設問で曖昧だった。
Solはnot_stated、OpusとGeminiはcontradictedをそれぞれ2回回答。これは正誤差として集計しない。
最初のAGY呼び出しは `-p` の引数の渡し方を間違えて送信前に失敗。計測から除外し、`--print=...` に直した。

## 結果

SolとOpusは2回とも24/24、Gemini 3.8 Flash Highは2回とも23/24。
Geminiの失敗は `10**400` に対するmath.isfiniteのOverflowError。
集計と資料照合A〜Cは全回答正答。この小テストから一般的な能力の順位は出せない。

記事: [JA](https://www.lilting.ch/articles/gemini-4-argon-sol-6-1-opus-5-5-comparison) / [EN](https://www.lilting.ch/en/articles/gemini-4-argon-sol-6-1-opus-5-5-comparison)
