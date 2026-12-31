# ITX と文字コード

## 2 本の Wave を一度に読む

同じ型の 1 次元 Wave を列ごとに並べた Igor Text の例です。1 本の多次元 Wave を書く場合は、[行と列の例](samples/current.itx) のように形状を明示します。

~~~text
IGOR
WAVES/D time,signal
BEGIN
0.0  1.5
0.5  NaN
1.0  1.8
END
X SetScale d,0,0,"s",time
X SetScale d,0,0,"V",signal
X Note signal,"2 点目は欠測"
~~~

次のコードで読み込み、2 本目を IBW に保存します。

~~~text
import shikigor.itx as itx
import shikigor.ibw as ibw

async fn main() -> Result[Unit, String] effects { Async, FileSystem } {
  let xs = (await itx.load("measurement.itx"))?
  if xs.len() != 2 { return Err("expected two waves") }
  await ibw.save("signal.ibw", xs[1])
}
~~~

逆方向は `itx.save("out.itx", [x, y])` で保存します。各 Wave は個別の WAVES ブロックになります。

## 解釈する構文

- IGOR、WAVES、BEGIN、END と複数ブロック、空行、行頭の // コメント。改行は CR、LF、CRLF に対応します。
- [型フラグ](binary.md)、複素数の /C、形状の /N=(行,列,層,チャンク)。形状を省略すると 1 次元、型省略時は単精度です。複素数は実部・虚部の順に 2 値を並べます。
- 空白、タブ、カンマ区切り。欠測には NaN を書きます。空欄を欠測として補いません。テキストは二重引用符で囲み、タブ、改行、引用符、バックスラッシュをエスケープします。
- X SetScale/P は原点と間隔、/I は両端を含む範囲、フラグなしは右端を含まない範囲です。軸は x、y、z、t、データ単位は d を使います。
- X SetDimLabel、X Note、X Note/K（本文あり）、X SetFormula に対応します。数式やコマンドを実行しません。未対応命令があるとエラーです。グラフ表示やフォルダ操作を含むファイルはデータ部分を別に書き出してください。

出力は UTF-8 と LF です。重複名、NUL、名前中の単一引用符や改行などは拒否します。ITX に変換すると IBW のタイムスタンプは失われます。コメントや書式を含めて保持する場合は document を使います。

## 日本語の旧ファイル

IPF プロシージャ、プレーンテキストの UXP・UXT、書き出した履歴などを行末も含めて文字列として扱えます。関連フォルダの探索やスクリプトの解釈は行いません。

~~~text
import shikigor.document as doc
import shikigor.itx as itx

async fn main() -> Result[Unit, String] effects { Async, FileSystem } {
  let source = (await doc.load("old.itx", "shift_jis"))?
  let xs = itx.decode(source)?
  await itx.save("new.itx", xs)
}
~~~

文字コードの指定は `utf-8`、`shift_jis`、`windows-1252`、`latin1` です。自動推測はしません。日本語の古い IBW には `ibw.decode_with(raw, "shift_jis")`、出力には `ibw.encode_order_with(x, false, "shift_jis")` を使います。1 ファイルの中で文字コードが混在するケースには対応していません。

## 未対応の X 命令を残す

`itx.inspect(source)` は未対応の X 命令がある行を commands に記録し、元の文字列 source と解析した waves を返します。厳密な変換には decode を使います。inspect でも、未知の WAVES 型や対応する命令の引数が不正な場合は失敗します。/O は新しい名前の宣言時に受け付けますが、重複名での上書きはしません。X Note/K で注記を消去できます。waves を再エンコードしても未対応の命令は復元されません。
