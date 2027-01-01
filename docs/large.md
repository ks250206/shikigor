# 大規模データと CLI

## Shiki から必要な範囲だけを読む

[実行例](https://github.com/ks250206/shikigor/tree/main/examples/index) は run.pxp のレコードを調べ、Wave の途中 2 点だけを読み、原本を別ファイルに抽出します。FileReader と FileWriter は呼び出し側で閉じてください。

~~~text
import std.io
import shikigor.stream as s

async fn read(r: FileReader) -> Result[Array[F64], String] effects { Async, FileSystem } {
  let spans = await s.index(r, false)?
  for entry in spans {
    if entry.kind == 3 && !entry.superseded {
      let x = await s.points(r, entry.offset, 2, 2)?
      return Ok(x.real)
    }
  }
  Err("no active wave")
}
~~~

| API | 読み込む範囲 |
| --- | --- |
| stream.index(r, big) | 8 バイトずつのレコードヘッダ。順序は false が LE、true が BE |
| stream.header(r, offset) | Wave 先頭から最大 384 バイト。v7 の長い名前はヘッダ内の仮名 |
| stream.points(r, offset, start, count) | ヘッダと指定した数値点。行が先に変わる 0 始まりの線形位置 |
| stream.record(r, span) | 選択した Wave 全体。1 回の read_at の上限内で使用 |
| stream.copy(r, out, offset, length) | 指定範囲を 64 KiB ずつコピー |

単独の IBW では offset を 0 とします。points は 1 次元の値を返し、元の軸・単位は持ちません。テキストとデータのない依存 Wave は対象外です。大きい範囲は分割して読みます。信頼できる索引とファイルを組み合わせてください。WASI では位置指定に対応していません。

## マクロと操作可能な HTML

[run と gui の使い方](runtime.md) を参照してください。リリースの wheel にはコンパイル済み Shiki モジュールが入っています。ソースから使う場合は `shiki build examples/web --target js --frontend stage0 -o docs/assets/shiki.mjs` で生成できます。

## 拡張 CLI を導入する

Python 3.10 以降で、リポジトリのルートから実行します。基本機能は NumPy、science オプションは h5py、netCDF4、Matplotlib を使います。ITX の変換には Shiki 0.14.3 も PATH に必要です。

~~~sh
python -m pip install '.[science]'
shikigor info docs/samples/current.ibw
shikigor tree docs/samples/lab.pxp
shikigor validate docs/samples/run.pxp
shikigor extract docs/samples/run.pxp extracted --index 1
shikigor diff docs/samples/current.ibw extracted/000001.ibw
shikigor convert docs/samples/current.ibw current.npy
shikigor convert current.npy current.h5 --key signal
shikigor convert current.h5 current.nc --key signal
shikigor slice current.npy first.npy --rows 0 2
shikigor plot first.npy map.svg
~~~

- info はヘッダ、実験のレコード一覧、再作成手順、スクリプトの定義などを JSON で表示します。tree は有効な Wave のパスとレコード番号を出します。旧文字コードには `--encoding shift_jis` を指定します。
- validate は IBW・PXP・PXT の構造を調べます。破損のすべてを検出するものではありません。diff は数値 IBW のヘッダ主要項目、値、ファイル全体の一致を区別します。バイト単位の差があれば終了コード 1、操作エラーは 2 です。
- extract は出力先を新規作成し、レコード番号ごとの IBW と manifest.json を保存します。番号を省略すると全件を抽出します。`shikigor repair damaged.pxp recovered` は検査を通った Wave を救出します。レコード長が壊れるとそこで停止します。元の実験を書き換えません。
- `shikigor bundle experiment.uxp backup` は引用符付きの LoadWave・LoadData・OpenNotebook・OpenHelp・#include の相対参照をたどります。UXT も指定できます。配下の通常ファイルだけをコピーし、絶対パスや未解決の名前を報告します。動的なパス式、Igor のシンボリックパス、全構文の解決には対応しません。

## 変換時に残る情報

IBW 同士は原本をコピーします。IBW と ITX の直接変換は 1 Wave、UTF-8 です。CSV・TSV・NPY・NetCDF（.nc）・HDF5（.h5、.hdf5）の経由時は **数値と配列を渡し、軸や注記などの Igor 固有情報は渡しません**。テキスト、整数複素数、データなしの依存 Wave は数値変換できません。CSV・TSV はヘッダなしの実数 1〜2 次元です。再読込は倍精度で、単一行・列の次元や巨大整数の精度が失われることがあります。NetCDF は実数に限ります。キーの既定値は wave です。出力には未使用のパスを指定してください。

IBW・NPY の数値領域はメモリマップで参照し、NumPy 配列から IBW へはブロック書き込みします。HDF5・NetCDF の読込など、全件展開する操作もあります。plot は 1 次元を波形、2 次元を画像にし、3 次元以上は `--layer` で層を指定します。4 次元では先頭のチャンクを使います。

## 計測例

Linux x86_64 で `python tests/benchmark.py` を 1 回実行した例です。16,777,216 点の倍精度配列（128 MiB）を定数から作成して書き出し、直後にヘッダと最後の 1,024 点を読みました。書き込み 0.35 秒、ヘッダ 0.23 ms、末尾 0.43 ms、プロセス最大 RSS 約 23 MiB でした。OS キャッシュが効く条件での Python 拡張の値です。Shiki の全件読み込みには適用できません。
