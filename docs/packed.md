# 実験ファイルと変数

PXP（実験）と PXT（テンプレート）は、レコードの列として扱います。読み取った順序、置換済みフラグ、レコードごとのバージョンと生データを保持します。

## 最初の Wave を抽出する

[サンプルの run.pxp](samples/run.pxp) を作業ディレクトリに置きます。次の例は run フォルダ内の current を取り出します。

~~~text
import shikigor.packed as p
import shikigor.ibw as ibw

async fn main() -> Result[Unit, String] effects { Async, FileSystem } {
  let archive = (await p.load("run.pxp"))?
  let entries = p.waves(archive)?
  if entries.is_empty() { return Err("no waves") }
  await ibw.save("first.ibw", entries[0].value)
}
~~~

各 Entry の `folders` はルートを除いたフォルダ名の配列、`index` は元のレコード位置、`value` は Wave です。置換済みのレコードを抽出対象から外します。同じ名前の Wave はフォルダと合わせて区別してください。

## Wave だけを差し替える

次のコードは上の例で archive と entries を取得し、空でないことを確認した後に使います。他のレコードは元のまま残します。

~~~text
let e = entries[0]
let old = archive.records[e.index]
let data = ibw.encode_order(e.value, archive.big)?
let records = archive.records.set(e.index, p.Record { data, ..old })
await p.save("copy.pxp", p.Archive { records, ..archive })
~~~

`archive.big` はビッグエンディアンなら真です。先頭のレコード型から推定し、長さが合わないときは逆順を試します。特殊な先頭レコードで判別できない場合は `p.decode_order(raw, true)` のように指定します。

## レコードの選び方

| kind | 内容 | 操作 |
| --- | --- | --- |
| 1 | 変数表 | variables.decode と encode |
| 2, 4, 5, 7 | 履歴、再作成手順、プロシージャ、取得履歴 | 生バイト。文字部分は document.decode で確認 |
| 3 | Wave | p.wave_record で作成、ibw.decode で個別抽出 |
| 9, 101 | フォルダ開始 | p.folder が名前の長さに応じて選択 |
| 10 | フォルダ終了 | p.Record { kind: 10, .. } |
| その他 | 画像、設定など | 未解釈のまま保持 |

`import shikigor.variables as v` を追加して、変数を取り出せます。

~~~text
for r in archive.records {
  if r.kind == 1 && !r.superseded {
    let table = v.decode(r.data, archive.big)?
    let system = table.system
    let named = table.items
  }
}
~~~

変数表は v1 と v2 を扱います。system は単精度値の列です。items の各 Variable は name と kind、数値なら real と imag、文字列なら kind が 0 で text を持ちます。v2 の依存式は formula で扱います。再出力は種類別に並べ直し、予約領域をゼロにします。

## 復元の範囲

サンプルの PXP はフォルダと Wave の最小レコード列です。Igor Pro の画面やグラフを含む実験全体の再現は保証しません。レコードを編集しても他のレコード内の参照、依存式、グラフ設定は自動更新されません。生データを維持するには、変更しないレコードを再構築せずにそのまま渡してください。

## 実験を分解して再構築する

[拡張 CLI](large.md) の unpack は PXP または PXT に含まれるすべてのレコードを取り出し、順序とヘッダを records.json に記録します。pack はデータ長を計算し直して組み立てます。

~~~sh
shikigor unpack docs/samples/lab.pxp parts
shikigor pack parts rebuilt.pxp
shikigor validate rebuilt.pxp
~~~

再作成手順は .recreation、プロシージャは .ipf として取り出します。未知の設定や置換済みレコードも残ります。外部サンプル 4 件の無編集での再構築はバイト単位で照合しています。編集した内容と他レコードの整合性は自動では修正しません。

## IPF と再作成手順

`import shikigor.procedure as proc` として `proc.parse(text)` は元の source、includes、関数やウィンドウの items、その他の commands を返します。`proc.scripts(archive, "latin1")` は有効な種別 4・5 を抽出します。items の declaration と body に Timer、Graph、Table、Layout などの再作成命令が含まれることがあります。

CLI の info では Window 宣言に含まれる Display、AppendToGraph、Edit、NewLayout、SetAxis などを位置付きで列挙します。これらは静的な解析結果です。条件コンパイルの評価、マクロの実行、Igor Pro の画面の再現は行いません。

.ifn は書式付きノートブック、.ihf はヘルプです。info はテキストのトピック候補、NUL を含むファイルでは可読な文字列断片を抽出します。書式の構造解析や編集には対応しません。参照先の原本は bundle でバイト単位でコピーできます。
