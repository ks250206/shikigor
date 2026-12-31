# Wave ビューア

IBW・PXP・PXT を選択すると、この端末内で Wave を探します。下の例には、減衰振動と二次元の分布、6 層の三次元データが入っています。

<div id="viewer">
<div class="vbar">
<label class="md-button md-button--primary">開く<input id="vfile" type="file" accept=".pxp,.pxt,.ibw" hidden></label>
<button id="demo" class="md-button">例に戻す</button>
<select id="encoding" aria-label="文字コード"><option>utf-8</option><option>shift_jis</option><option>windows-1252</option></select>
</div>
<output id="vstatus" aria-live="polite">読み込み中…</output>
<div id="vlist" aria-label="Wave 一覧"></div>
<div id="panel" hidden>
<div class="vbar"><strong id="vname"></strong><a id="raw" download="selected.ibw">IBW を抽出 ↓</a></div>
<div id="summary"></div>
<div class="vbar">
<select id="mode" aria-label="描画方法"><option value="heat">ヒートマップ</option><option value="surface">3D サーフェス</option></select>
<label>層 <input type="range" id="layer" min="0" value="0"><span id="ln"></span></label>
<label>チャンク <input type="range" id="chunk" min="0" value="0"><span id="cn"></span></label>
<label>回転 <input type="range" id="angle" min="0" max="360" value="35"></label>
</div>
<canvas id="chart" width="960" height="510" aria-label="選択した Wave のプロット"></canvas>
<output id="value"></output>
<details><summary>注記と先頭 100 点</summary><pre id="preview"></pre></details>
</div>
</div>
<script type="module" src="../assets/viewer.mjs"></script>

[実験例をダウンロード](samples/lab.pxp) · [IBW と ITX を変換する](convert.md) · [大規模データの扱い](large.md)

プレビューは 1 Wave あたり 512 KiB までです。上限を超えても IBW の原本を抽出できます。数値は実部と虚部の絶対値の二乗和の平方根（複素数の場合）、または値そのものを描画します。64 ビット整数は表示用のグラフでは丸められることがあります。抽出データには影響しません。3D 表示は選択した面の値を高さに使います。
