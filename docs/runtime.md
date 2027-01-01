# Igor Pro なしでマクロと実験を動かす

[実験ワークスペースを開く](assets/lab.html){ .md-button .md-button--primary }

## まず波形を変えてみる

1. 初期表示で [bench.ipf](samples/bench.ipf) の `Demo` が走ります。3 Hz の正弦波と、振幅が時間とともに減衰する信号を 5 ms 間隔で 201 点作ります。
2. **Gain +1** を押すと、パネルから `Boost` と `Recompute` が呼ばれます。ゲインが 2 から 3 に上がり、表とグラフの signal が 1.5 倍になります。reference は同じ値です。
3. 下の入力欄に `Print signal[10],reference[10]` を入れて実行します。**Reset** でゲインを 2 に戻せます。Wave 名のリンクでその時点のデータを IBW に保存できます。
4. 「ソースを編集」で `exp(-2*x)` の 2 箇所を `exp(-5*x)` に変更し、「実行・リセット」を押して減衰を比較してください。追加コマンドと操作履歴はリセットされます。

[電流測定の実験](samples/session.pxp) はサンプル選択欄から開けます。`signal[2][1]=-6` で 3 行目の第 2 系列を更新します。表、グラフ、それらを配置したレイアウトを確認できます。変更はメモリ上の Wave に反映されます。元の PXP やウィンドウの配置は上書きしません。

- タイトルバーをドラッグして並べ替え、右端のボタンで幅の切り替えや折りたたみができます。
- 線グラフにポインターを合わせると座標を読めます。Shift または Ctrl とホイールで拡大縮小し、ダブルクリックで戻します。行列の画像は先頭の面を表示します。
- 表は先頭 64 列を 200 行ずつ、ウィンドウは先頭 64 件を表示します。「診断とウィンドウ命令」に、解釈できなかった処理や元の命令が残ります。

## 手元のファイルを実行する

「開く」で UTF-8 の IPF・ITX、IBW、PXP、PXT を読み込みます。IPF は手続き名または引数を含む式を指定します。空欄なら最初の手続きを引数なしで呼びます。定義のないソースでは本文を実行します。

[検査用 IPF](samples/check.ipf) は引数が必要です。IPF を開いたら実行欄を `ShikigorCheck(current)` に変え、「入力 Wave」で [current.ibw](samples/current.ibw) を選ぶと、値、単位、ラベルなどを検査して `shikigor sample OK` を表示します。入力 Wave は複数選択できます。

ブラウザは選択したファイルをサーバーに送信しません。入力は 2 MiB、追加 IBW は合計 2 MiB までです。計算は Web Worker で実行し、30 秒で打ち切ります。操作のたびに入力からコマンド履歴を再実行するため、長い履歴には時間がかかります。Web と CLI の表示用データは全 Wave 合計 2,097,152 点までです。

## オフラインと CLI

[リリース](https://github.com/ks250206/shikigor/releases/tag/v0.4.0) から単一ファイルの lab.html または Python 用の wheel をダウンロードします。lab.html は実行環境を内蔵しています。ローカルファイルの実行を制限するブラウザでは、専用ディレクトリに置き、`python -m http.server 8000 --bind 127.0.0.1` で配信して `http://127.0.0.1:8000/lab.html` を開きます。

次の例ではリポジトリ直下に wheel を置きます。`run` は Node.js 22 以降を使用します。配布版の `gui` は Python だけで HTML を生成できます。

~~~sh
python -m pip install ./shikigor-0.4.0-py3-none-any.whl
shikigor run docs/samples/bench.ipf results --entry Demo
shikigor run docs/samples/check.ipf checked --wave docs/samples/current.ibw --entry 'ShikigorCheck(current)'
shikigor gui docs/samples/session.pxp session.html
shikigor gui docs/samples/bench.ipf bench.html --entry Demo
~~~

`run` は新しいフォルダに result.json と出力可能な Wave の IBW を書き出します。診断は warnings、IBW のパスは waves の各項目の path にあります。`--wave` は IPF 用で、繰り返し指定できます。CLI の入力は合計 16 MiB までです。`gui` の HTML は元のデータや手続きを含むため、共有範囲に注意してください。

## Shiki から使う

~~~shiki
import shikigor.runtime as rt

fn peak() -> Result[F64, String] {
  let s = rt.run("Make/D/N=5 y=p^2", "", [])?
  let next = rt.execute(s, "WaveStats/Q y\nreturn V_max")?
  Ok(next.answer.n)
}
~~~

`peak()` は 16 を返します。`execute` は成功時に新しいセッションを返すので、失敗しても元のセッションから再開できます。

| API | 動作 |
| --- | --- |
| `rt.init(source, waves)` | IPF の定義と Wave を登録 |
| `rt.run(source, entry, waves)` | 登録後に手続きまたは命令を実行 |
| `rt.execute(session, commands)` | 追加の命令を実行 |
| `rt.exchange(text)` | ITX の Wave 定義と X 行を記述順に実行 |
| `rt.restore(archive, "auto")` | PXP・PXT の Wave・変数を読み、Window を順に再作成 |
| `rt.budget(session, limit)` | 使用ステップをゼロに戻し上限を設定 |

結果の `waves`、`globals`、`output`、`answer` から Wave、グローバル変数、Print の出力、戻り値を参照できます。`events` は表示命令、`diagnostics` は注意点です。[実行例](https://github.com/ks250206/shikigor/tree/main/examples/runtime) は docs/samples を作業ディレクトリにして実行します。

~~~sh
cd docs/samples
shiki run ../../examples/runtime --frontend stage0 --policy policy.json
~~~

## 互換範囲

| 領域 | 実装した主な処理 |
| --- | --- |
| 手続き | Macro、Proc、Function、Window、引数、ローカル変数、Variable/G、Wave、NVAR、Print、Return |
| 制御 | if、elseif、else、for、while、do、break、continue |
| 式 | 四則演算、べき乗、比較、文字列、sin、cos、exp、sqrt、mean、DimSize、DimDelta、DimOffset、WaveUnits、GetDimLabel |
| Wave | Make、Duplicate、添字代入、列指定、p・q・r・s、x、SetScale、WaveStats、Differentiate、Integrate |
| 画面 | グラフ、画像、表、パネル、レイアウト、ノートブック本文、Button、CheckBox、Slider、PopupMenu、SetVariable と旧形式のコールバックの一部 |

Igor 言語の一部を Shiki で解釈します。標準の上限は文と点の処理が 10 万ステップ、呼び出しが 16 階層、表示命令が 4,096 件です。式中のユーザー関数は戻り値だけを利用し、副作用の反映やユーザー関数の入れ子に対応しません。依存式の自動更新、XOP、外部 include の探索、動的 Execute、任意のファイル操作には対応しません。未知の実行命令はエラーになります。

実験の Window 実行が失敗した場合、そのウィンドウだけ元の命令から静的に組み立てて診断を残します。フォント、複数軸、特殊な描画、拡張コントロールなどには再現できない部分があります。複素数の表示には実部を使います。動作の違いが問題になる分析では基準データを使って確認してください。[静的 HTML と Igor 本体での検証記録](restore.md)も参照できます。

## 公式配布ファイルでの検証

Igor Pro 9.05 の Mac 版に含まれる PXP 256 件のうち、2 MiB 以内の 246 件を Shiki の JS 版と画面の解析コードに通しました。246 件すべてで処理が完了し、165 件で診断を記録しました。上限を超えた 10 件は集計対象外です。

| 種類 | 検出したウィンドウ | 表示要素を 1 件以上確認 |
| --- | ---: | ---: |
| グラフ | 376 | 335 |
| 表 | 102 | 91 |
| パネル | 130 | 125 |
| レイアウト | 24 | 20 |
| ノートブック | 6 | 6 |

Wave 参照を解決できた系列、操作部品、描画、本文、配置先のいずれかがある場合を数えました。静的な復元も含みます。Igor の画面との視覚的一致や全操作の成功率は測定していません。手元で JS をビルドした後、`node tests/workspace-corpus.mjs <展開先>` で集計できます。
