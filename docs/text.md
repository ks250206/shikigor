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
- X SetDimLabel、X Note、X Note/K（本文なしで消去）、X SetFormula に対応します。数式は文字列で保持します。
- /R は実数指定、/O は同名 Wave を置換します。大文字と小文字を同一視します。多次元 Wave は 1 ブロックに 1 本です。
- X NewDataFolder/O/S、SetDataFolder、Duplicate/O、Rename、KillWaves/Z の静的な参照に対応します。フォルダを含む Wave 名は trial:current のように保持します。空のフォルダや変数の評価は対象外です。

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

文字コードは `utf-8`、`shift_jis`、`windows-1252`、`mac_roman`、`latin1` です。IBW v5・v7 は `ibw.decode(raw)` が名前、単位、注記、次元ラベル、テキスト本体の符号化情報を個別に読み取ります。Igor のコード 1〜4 に対応し、コード 0 は UTF-8 扱いです。旧ファイルの明示指定には `ibw.decode_with(raw,"shift_jis")`、出力には `ibw.encode_order_with(x,false,"shift_jis")` を使います。Latin-1 はコード 0 で書きます。

## X 命令の確認

`itx.inspect(source)` は元の source、解析済み waves、未適用の命令がある行の commands と、命令ごとの statements を返します。各命令には 1 始まりの line、source、applied、error があります。引用符内の // やセミコロンは本文に残します。未対応の命令が後続の値を変更する場合、解析した値は Igor での最終結果と異なります。

`itx.decode` は未適用の命令をエラーにします。どちらも WAVES 宣言やデータ部分の破損はエラーです。waves からの再出力では未知の命令が消えるため、原文を保つ場合は source を保存してください。対応する X 行と表示命令は [runtime.exchange](runtime.md) で記述順に実行できます。外部の手続きや XOP を使う場合は [Igor 本体との連携](restore.md) を利用できます。
