# ブラウザで IBW と ITX を変換する

下の表は 3 行 2 列の電流データです。値を編集して **IBW に変換** を押すと、保存用のリンクが現れます。IBW ファイルを選ぶと自動で ITX に変換します。

<div id="converter">
<label for="source">ファイルを開く（.ibw / .itx）</label>
<input id="source" type="file" accept=".ibw,.itx">
<hr>
<label for="data">Igor Text</label>
<textarea id="data" spellcheck="false" rows="14">
IGOR
WAVES/D/N=(3,2) 'current'
BEGIN
1	-1
2	-2
3	-3

END
X SetScale d,0,0,"mA",'current'
X SetScale/P x,-1,0.25,"s",'current'
X SetScale/P y,0,1,"",'current'
X SetDimLabel 1,-1,'run','current'
X SetDimLabel 1,0,'A','current'
X SetDimLabel 1,1,'B','current'
X Note 'current',"測定 A"
</textarea>
<button type="button" class="md-button md-button--primary">IBW に変換</button>
<button type="button" class="md-button" id="sample">例に戻す</button>
<a hidden class="md-button"></a>
<output aria-live="polite">入力はこのブラウザ内で処理します。</output>
</div>
<script type="module" src="../assets/convert.mjs"></script>

[例の IBW を入手](samples/current.ibw) · [例の ITX を入手](samples/current.itx) · [変換処理のソース](https://github.com/ks250206/shikigor/blob/main/examples/web/src/main.shiki)

## 変換前に確認すること

- ファイルは 128 KiB 以下、入力欄は 131,072 文字相当までです。処理が 15 秒を超えると中断します。
- 文字コードは UTF-8、対象は 1 Wave です。ITX を選ぶと入力欄を置き換えます。複数 Wave や旧文字コードには [Shiki の API](text.md) を使ってください。
- 変換で時刻、形式のバージョン、未知の拡張領域は引き継ぎません。信頼できるデータだけを使い、元ファイルは保管してください。数式は文字列として出力されるため、Igor Pro で開く前に内容を確認してください。
