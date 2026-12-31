const root = document.querySelector("#converter");
const file = root.querySelector("input");
const text = root.querySelector("textarea");
const link = root.querySelector("a");
const status = root.querySelector("output");
const limit = 128 * 1024;
let worker, timer, url;
function report(message, error = false) {
  status.dataset.error = String(error);
  status.textContent = message;
}
function clear() {
  worker?.terminate();
  clearTimeout(timer);
  if (url) URL.revokeObjectURL(url);
  link.hidden = true;
}
function convert(input, binary) {
  clear();
  if (input.length > (binary ? 2 * limit : limit)) return report("入力が上限を超えました。", true);
  report("変換中…");
  worker = new Worker(new URL("./worker.mjs", import.meta.url), {type: "module"});
  timer = setTimeout(() => {clear(); report("処理時間を超えました。CLI で実行してください。", true);}, 15000);
  worker.onerror = () => {clear(); report("変換モジュールを読み込めませんでした。", true);};
  worker.onmessage = ({data: {result, error}}) => {
    clear();
    if (error) return report("変換できませんでした。 " + error, true);
    if (binary) text.value = result;
    const content = binary ? result : Uint8Array.from(atob(result), c => c.charCodeAt(0));
    const blob = new Blob([content], {type: binary ? "text/plain;charset=utf-8" : "application/octet-stream"});
    url = URL.createObjectURL(blob);
    link.href = url;
    link.download = binary ? "wave.itx" : "wave.ibw";
    link.textContent = link.download + " を保存";
    link.hidden = false;
    report("変換しました。出力 " + blob.size.toLocaleString("ja-JP") + " バイト");
  };
  worker.postMessage({input, binary});
}
file.onchange = async () => {
  const f = file.files[0];
  if (!f) return;
  clear();
  file.value = "";
  if (f.size > limit) return report("ファイルの上限は 128 KiB です。", true);
  try {
    if (f.name.toLowerCase().endsWith(".ibw")) {
      let raw = "";
      for (const b of new Uint8Array(await f.arrayBuffer())) raw += String.fromCharCode(b);
      convert(btoa(raw), true);
    } else {
      text.value = new TextDecoder("utf-8", {fatal:true}).decode(await f.arrayBuffer());
      report("ITX を読み込みました。内容を確認して変換してください。");
    }
  } catch { report("ファイルを読み込めませんでした。文字コードを確認してください。", true); }
};
text.oninput = () => {clear(); report("編集中");};
root.querySelector("button").onclick = () => convert(text.value, false);
root.querySelector("#sample").onclick = () => {clear(); text.value = text.defaultValue; report("例に戻しました。");};
