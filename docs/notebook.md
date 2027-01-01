# IFN ノートブックと IHF ヘルプ

最初に Shiki で作成したヘルプを表示します。ファイルはブラウザ内で処理します。段落を選んで「3 rows」を「300 rows」に変えたり、改行して新しい段落を足したりできます。

<div id="book">
<label>IFN / IHF <input type="file" id="bookfile" accept=".ifn,.ihf"></label>
<label>旧形式 <select id="legacy"><option>mac_roman</option><option>shift_jis</option><option>windows-1252</option><option>latin1</option></select></label>
<output id="feedback" aria-live="polite"></output>
<input type="search" id="query" placeholder="本文を検索" aria-label="本文を検索">
<label><input type="checkbox" id="heads"> 見出しのみ</label> <span id="count"></span>
<div id="reading"></div>
<label>段落 <input readonly size="4" id="para"></label>
<textarea rows="3" id="replace" aria-label="置換する段落の本文"></textarea>
<button id="update" disabled>コピーに反映</button> <button id="undo" disabled>元に戻す</button>
<a id="exportBook" hidden>保存する</a>
</div>
<script type="module" src="../assets/book.mjs"></script>

[測定ログ IFN](samples/log.ifn) · [Shiki が出力した IHF](samples/guide.ihf) · [Igor 10.05 でコンパイルした IHF](samples/compiled.ihf)

入力と編集後のコピーは 2 MiB、処理時間は 30 秒までです。検索は全段落が対象です。複数箇所を続けて編集できます。「元に戻す」は直前の 1 操作を取り消します。原本は変更しません。

## 長さを変える編集

本文の追記・短縮、日本語への変更、改行による段落分割に対応します。`nb.edit(doc,1,"電流 12 mA\n電圧 3 V")` は 2 段落を作ります。元の段落が CR で終わる場合は省略しても末尾に補います。段落番号は 0 始まりで、分割後は後続番号が変わります。

- 本文長、偶数バイト境界のパディング、段落数、索引、後続セクションの開始位置を再計算します。各段落は符号化後 65,535 バイトまでです。
- 同じ接頭辞と接尾辞の書式位置を維持し、置換区間内の書式位置は長さに比例して移します。UTF-8 では文字の途中を避けます。同じ位置に移った書式は後のランを採用します。視覚的な一致は保証しません。
- 制御文字で表される埋め込みオブジェクトの置換と、アンカー付き段落の分割は拒否します。複雑なファイルは原本を保管してください。
- 変更した IHF は古いコンパイル済み索引を除去します。本文と見出しは shikigor で読めます。Igor 独自のヘルプ検索に登録する場合は Igor 側で再コンパイルします。
- 従来のバイト数と文字境界を変えない編集は `nb.edit_fixed` または CLI の `--fixed` で指定できます。こちらはキャッシュも保持するため、コンパイル済みの見出し変更には使わないでください。

公式配布の IFN 20 件と IHF 122 件の全ファイルで書式付き段落を伸ばして再読込しました。ほかの段落の本文と書式ランを照合しました。2 MiB 以内の 128 件では Shiki の JS 版と Python 版で出力がバイト一致しました。v0.4 の可変長編集結果は Igor 本体で再検証していません。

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

`nb.edit(doc,1,"Reading: 2500 mV\r")` のように末尾の CR を明示しても構いません。編集しない場合は `nb.save` が原本をそのまま出力します。未知の領域を保持します。書式情報は構造解析用で、ビューアと HTML は本文と見出しを中心に表示します。

## CLI で調べる

~~~sh
shikigor validate docs/samples/log.ifn
shikigor tree docs/samples/compiled.ihf
shikigor info docs/samples/guide.ihf
shikigor render docs/samples/guide.ihf help.html
shikigor edit docs/samples/log.ifn updated.ifn --paragraph 1 --text 'Reading: 2500 mV'
~~~

CLI は末尾の CR を自動で補います。生成した HTML の目次から各見出しに移動できます。数 MiB の資料には CLI または examples/notebook の Native 実行を推奨します。
