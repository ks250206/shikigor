# IFN ノートブックと IHF ヘルプ

最初に Shiki で作成したヘルプを表示します。ファイルはブラウザ内で処理します。段落を選んで「3 rows」を「4 rows」に変えると、元のファイルと同じ長さのコピーをダウンロードできます。

<div id="book">
<label>IFN / IHF <input type="file" id="bookfile" accept=".ifn,.ihf"></label>
<label>旧形式 <select id="legacy"><option>mac_roman</option><option>shift_jis</option><option>windows-1252</option><option>latin1</option></select></label>
<output id="feedback" aria-live="polite"></output>
<input type="search" id="query" placeholder="本文を検索" aria-label="本文を検索">
<label><input type="checkbox" id="heads"> 見出しのみ</label> <span id="count"></span>
<div id="reading"></div>
<label>段落 <input readonly size="4" id="para"></label>
<input id="replace" aria-label="置換する段落の本文">
<button id="update" disabled>コピーを作る</button>
<a id="exportBook" hidden>保存する</a>
</div>
<script type="module" src="../assets/book.mjs"></script>

[測定ログ IFN](samples/log.ifn) · [Shiki が出力した IHF](samples/guide.ihf) · [Igor 10.05 でコンパイルした IHF](samples/compiled.ihf)

入力は 2 MiB、処理時間は 30 秒までです。検索は全段落が対象です。各コピーには原本への 1 回の編集だけを反映します。複数箇所を編集する場合は保存したコピーを再度開きます。既存の画像やリンク先の位置を維持するため、編集ではバイト数、制御文字の位置、UTF-8 の文字境界を固定します。コンパイル済みのヘルプは目次が古くなるため、見出しの変更には新規作成を推奨します。

## 新規作成と再保存

~~~text
import shikigor.notebook as nb

async fn main() -> Result[Unit, String] effects { Async, FileSystem } {
  let doc = nb.create([
    nb.Section { title: "測定条件", body: "電流\n単位 mA" },
    nb.Section { title: "結果", body: "試料 A" },
  ])?
  await nb.save("report.ifn", doc)
}
~~~

新規作成は UTF-8 の本文と Topic ルーラーの見出しに対応します。長さの異なる文章もこの方法で作成できます。IHF は拡張子を .ihf にして保存し、Igor で初回にコンパイルします。Wine 上での注意点は[実機検証の記録](restore.md)を参照してください。

`nb.load(path)` と `nb.decode(raw)` は形式 v1・v2 の段落、位置、ルーラー、文字書式のラン、原本 raw を返します。v1 の既定は MacRoman です。`nb.decode_with(raw,"shift_jis")` で変更できます。v2 は UTF-8 として読みます。混在する文字コードや別形式の埋め込みオブジェクトの意味までは解釈しません。`nb.topics(doc)` は見出し候補の段落番号、`nb.text(doc)` は改行を LF に揃えた本文を返します。

`nb.edit(doc,1,"Reading: 25\r")` には元の末尾の CR も渡します。番号は 0 始まりです。編集しない場合は `nb.save` が原本をそのまま出力します。未知の領域を保持します。書式情報は構造解析用で、ビューアと HTML は本文と見出しを中心に表示します。

## CLI で調べる

~~~sh
shikigor validate docs/samples/log.ifn
shikigor tree docs/samples/compiled.ihf
shikigor info docs/samples/guide.ihf
shikigor render docs/samples/guide.ihf help.html
shikigor edit docs/samples/log.ifn updated.ifn --paragraph 1 --text 'Reading: 25'
~~~

CLI は末尾の CR を自動で補います。生成した HTML の目次から各見出しに移動できます。数 MiB の資料には CLI または examples/notebook の Native 実行を推奨します。
