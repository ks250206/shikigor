import { columns } from "./lab-engine.mjs";
const embedded = null;
const $ = (id) => document.getElementById(id);
function node(tag, label, cls) {
  const el = document.createElement(tag);
  if (label != null) el.textContent = label;
  if (cls) el.className = cls;
  return el;
}
function button(label, on) {
  const el = node("button", label);
  el.onclick = on;
  return el;
}
const color = ["#007b71", "#e46331", "#7353ac", "#3572aa", "#b03c71"];
const fmt = (x) =>
  typeof x === "number" && Number.isFinite(x) ? String(Number(x.toPrecision(6))) : String(x);
let input,
  format,
  actions = "",
  state,
  worker,
  timer,
  serial = 0,
  inputs = "",
  lastJob;
const links = [];
const decode = (s) => new TextDecoder().decode(Uint8Array.from(atob(s), (c) => c.charCodeAt(0)));
function encode(buffer) {
  let str = "";
  const arr = new Uint8Array(buffer);
  for (let i = 0; i < arr.length; i += 8192)
    str += String.fromCharCode(...arr.subarray(i, i + 8192));
  return btoa(str);
}
function run(next = "") {
  clearTimeout(timer);
  worker?.terminate();
  $("error").textContent = "";
  $("status").textContent = "計算中…";
  const src = embedded
    ? URL.createObjectURL(new Blob([decode(embedded.worker)], { type: "text/javascript" }))
    : new URL("./lab-worker.mjs", import.meta.url);
  worker = new Worker(src, { type: "module" });
  function finish() {
    clearTimeout(timer);
    worker.terminate();
    if (embedded) URL.revokeObjectURL(src);
  }
  function fail(msg) {
    finish();
    $("error").textContent = msg;
    $("status").textContent = "処理を停止しました";
  }
  worker.onerror = (e) => fail(e.message || "Worker error");
  worker.onmessage = ({ data }) => {
    if (data.error) return fail(data.error);
    finish();
    state = data;
    actions = next;
    $("status").textContent =
      state.waves.length +
      " Waves · " +
      state.windows.length +
      " Windows · " +
      state.steps +
      " steps";
    try {
      render();
    } catch (e) {
      fail(e.message);
    }
  };
  timer = setTimeout(() => fail("30 秒の制限を超えました"), 30000);
  lastJob = {
    input: $("editor").hidden ? input : $("code").value,
    format,
    entry: $("entry").value,
    actions: next,
    inputs,
  };
  worker.postMessage(lastJob);
}
function add(cmd) {
  run(actions + "\n" + cmd);
}
function choose(filename, source, entry, attached = "") {
  clearResults();
  actions = "";
  inputs = attached;
  $("waveInput").value = "";
  format = filename.split(".").at(-1).toLowerCase();
  $("name").textContent = filename;
  input = source;
  $("waveBox").hidden = format !== "ipf";
  $("editor").hidden = !["ipf", "itx"].includes(format);
  $("code").value = $("editor").hidden ? "" : input;
  $("entry").value = entry;
  run();
}
async function openFile(name, file) {
  const id = ++serial;
  try {
    const source = file || (await fetch("../samples/" + name));
    if (source.ok === false) throw Error("ファイルを開けません");
    if (file?.size > 2097152) throw Error("ブラウザの上限は 2 MiB です");
    const raw = await source.arrayBuffer();
    if (id !== serial) return;
    choose(
      name,
      /\.(ipf|itx)$/i.test(name)
        ? new TextDecoder("utf-8", { fatal: true }).decode(raw)
        : encode(raw),
      name === "bench.ipf" ? "Demo" : "",
    );
  } catch (e) {
    $("error").textContent = e.message;
  }
}
function grid(win) {
  const data = win.traces.flatMap((t) => columns(state, t.y, true)).slice(0, 64);
  const div = node("div", null, "scroll");
  if (!data.length) return node("p", "参照可能な Wave がありません");
  const table = node("table"),
    head = node("tr");
  head.append(node("th", "Point"));
  for (const c of data) head.append(node("th", c.name + (c.w.unit ? " (" + c.w.unit + ")" : "")));
  table.append(head);
  div.append(table);
  const count = Math.max(...data.map((c) => c.n));
  let start = 0;
  function page() {
    table.replaceChildren(head);
    for (let i = start; i < Math.min(count, start + 200); i++) {
      const row = node("tr");
      row.append(node("td", i));
      for (const c of data) row.append(node("td", i < c.n ? fmt(c.w.values[c.offset + i]) : ""));
      table.append(row);
    }
    div.scrollTop = 0;
  }
  page();
  if (count > 200) {
    const wrap = node("div");
    wrap.append(
      div,
      button("前の行", () => {
        start = Math.max(0, start - 200);
        page();
      }),
      button("次の行", () => {
        if (start + 200 < count) start += 200;
        page();
      }),
    );
    return wrap;
  }
  return div;
}
function graph(win, mini) {
  const wrap = node("div"),
    canvas = node("canvas"),
    legend = node("div", null, "legend"),
    status = node("div", "", "readout");
  const ctx = canvas.getContext("2d");
  canvas.width = 900;
  canvas.height = 460;
  wrap.append(canvas);
  if (!mini) wrap.append(status, legend);
  const curves = [];
  for (const t of win.traces) {
    const y = columns(state, t.y)[0],
      x = t.x && columns(state, t.x)[0];
    if (!y || (t.x && !x) || y.w.kind === 0) continue;
    const at = (i) => [
      Number(x ? x.w.values[x.offset + i] : y.w.origin + y.w.step * i),
      Number(y.w.values[y.offset + i]),
    ];
    const series = {
      ...t,
      ycol: y,
      n: Math.min(y.n, x ? x.n : y.n),
      at,
      color: color[curves.length % color.length],
      width: 2.5,
    };
    for (const spec of win.styles) {
      for (const m of spec.matchAll(
        /(rgb|lsize|mode)(?:\(([^)]+)\))?\s*=\s*(\([^)]+\)|[\d.]+)/gi,
      )) {
        if (m[2] && m[2].toLowerCase() !== y.w.name.toLowerCase()) continue;
        if (m[1].toLowerCase() === "rgb")
          series.color =
            "rgb(" +
            m[3]
              .slice(1, -1)
              .split(",")
              .map((v) => Math.round(+v / 257))
              .join(",") +
            ")";
        else if (m[1].toLowerCase() === "mode") series.mode = Number(m[3]);
        else series.width = Math.min(12, Number(m[3]) * 2);
      }
    }
    curves.push(series);
    const toggle = button(t.y, () => {
      series.hidden = !series.hidden;
      toggle.classList.toggle("muted", series.hidden);
      paint();
    });
    toggle.style.borderLeftColor = series.color;
    legend.append(toggle);
  }
  if (!curves.length) return node("p", "参照可能な数値 Wave がありません");
  const L = 108,
    R = 872,
    T = 24,
    B = 382;
  let xmin = Infinity,
    xmax = -Infinity,
    ymin = Infinity,
    ymax = -Infinity;
  for (const line of curves) {
    for (let i = 0; i < line.n; i++) {
      const [x, y] = line.at(i);
      if (!Number.isFinite(x) || !Number.isFinite(y)) continue;
      xmin = Math.min(x, xmin);
      xmax = Math.max(x, xmax);
      ymin = Math.min(y, ymin);
      ymax = Math.max(y, ymax);
    }
  }
  if (!Number.isFinite(xmin)) return node("p", "有限のデータがありません");
  const image = curves.find((c) => c.image)?.ycol.w;
  if (image) {
    xmin = 0;
    xmax = image.shape[0] - 1 || 1;
    ymin = 0;
    ymax = image.shape[1] - 1 || 1;
  }
  const pad = image ? 0 : (ymax - ymin) * 0.06 || 1;
  const base = win.axes.bottom || [xmin, xmax === xmin ? xmin + 1 : xmax];
  let [a, b] = base;
  const [c, d] = win.axes.left || [ymin - pad, ymax + pad];
  const X = (x) => L + ((x - a) * (R - L)) / (b - a),
    Y = (y) => B - ((y - c) * (B - T)) / (d - c);
  function paint() {
    ctx.clearRect(0, 0, 900, 460);
    ctx.fillStyle = "#33565e";
    ctx.font = "18px system-ui";
    ctx.strokeStyle = "#dce7ea";
    ctx.lineWidth = 1;
    for (let i = 0; i <= 5; i++) {
      const f = i / 5,
        x = L + f * (R - L),
        y = B - f * (B - T);
      ctx.beginPath();
      ctx.moveTo(x, T);
      ctx.lineTo(x, B);
      ctx.moveTo(L, y);
      ctx.lineTo(R, y);
      ctx.stroke();
      ctx.textAlign = "right";
      ctx.fillText(fmt(c + f * (d - c)), L - 8, y + 6, 69);
      ctx.textAlign = "center";
      ctx.fillText(fmt(a + f * (b - a)), x, B + 24, 92);
    }
    ctx.fillText(win.labels.bottom || curves[0].ycol.w.xunit, (L + R) / 2, 442);
    ctx.save();
    ctx.translate(20, (T + B) / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.fillText(win.labels.left || curves[0].ycol.w.unit, 0, 0);
    ctx.restore();
    ctx.save();
    ctx.beginPath();
    ctx.rect(L, T, R - L, B - T);
    ctx.clip();
    for (const s of curves) {
      if (s.hidden) continue;
      if (s.image) {
        const w = s.ycol.w,
          [nx, ny] = w.shape;
        if (!ny) continue;
        let min = Infinity,
          max = -Infinity;
        for (let i = 0; i < nx * ny; i++) {
          min = Math.min(min, w.values[i]);
          max = Math.max(max, w.values[i]);
        }
        for (let j = 0; j < ny; j++)
          for (let i = 0; i < nx; i++) {
            const v = (w.values[i + j * nx] - min) / (max - min || 1);
            ctx.fillStyle = "hsl(" + (245 - 210 * v) + " 68% " + (27 + 40 * v) + "%)";
            ctx.fillRect(
              L + (i * (R - L)) / nx,
              B - ((j + 1) * (B - T)) / ny,
              Math.ceil((R - L) / nx),
              Math.ceil((B - T) / ny),
            );
          }
        continue;
      }
      ctx.strokeStyle = ctx.fillStyle = s.color;
      ctx.lineWidth = s.width;
      ctx.beginPath();
      let start = true;
      for (let i = 0; i < s.n; i++) {
        const [x, y] = s.at(i);
        if (!Number.isFinite(x) || !Number.isFinite(y)) {
          start = true;
          continue;
        }
        if (start) ctx.moveTo(X(x), Y(y));
        else ctx.lineTo(X(x), Y(y));
        if (s.mode === 3 || s.mode === 4 || s.n === 1) ctx.fillRect(X(x) - 3, Y(y) - 3, 6, 6);
        start = false;
      }
      if (s.mode !== 3) ctx.stroke();
    }
    ctx.restore();
  }
  paint();
  function mouseX(e) {
    return ((e.offsetX * 900) / canvas.clientWidth - L) / (R - L);
  }
  canvas.onpointermove = (e) => {
    const value = a + mouseX(e) * (b - a);
    const readings = [];
    for (const s of curves) {
      if (s.hidden) continue;
      if (s.image) {
        const w = s.ycol.w,
          i = Math.round(value),
          j = Math.round(
            ((B - (e.offsetY * 460) / canvas.clientHeight) / (B - T)) * (w.shape[1] - 1),
          );
        if (i >= 0 && j >= 0 && i < w.shape[0] && j < w.shape[1])
          readings.push(w.name + " [" + i + "," + j + "] " + fmt(w.values[i + j * w.shape[0]]));
        continue;
      }
      let best = Infinity,
        pair;
      for (let i = 0; i < s.n; i++) {
        const v = s.at(i),
          delta = Math.abs(value - v[0]);
        if (delta < best) {
          best = delta;
          pair = v;
        }
      }
      if (pair) readings.push(s.y + " [" + fmt(pair[0]) + "] " + fmt(pair[1]));
    }
    status.textContent = readings.join(" · ");
  };
  canvas.onwheel = (e) => {
    if (image || (!e.ctrlKey && !e.shiftKey)) return;
    e.preventDefault();
    const center = a + mouseX(e) * (b - a),
      scale = e.deltaY < 0 ? 0.8 : 1.25;
    if (Math.abs(b - a) * scale < 1e-12) return;
    a = center + (a - center) * scale;
    b = center + (b - center) * scale;
    paint();
  };
  canvas.ondblclick = () => {
    [a, b] = base;
    paint();
  };
  return wrap;
}
const nums = (s) =>
  String(s || "")
    .replace(/[{}]/g, "")
    .split(",")
    .map(Number);
const px = (n) => Math.min(5000, Math.max(0, n || 0)) + "px";
function position(el, [x, y, w, h]) {
  Object.assign(el.style, { left: px(x), top: px(y), width: px(w), height: px(h) });
}
function decorated(win, layout) {
  const container = node("div", null, layout ? "sheet" : "controls-area");
  const W = layout ? 612 : Math.min(3000, Math.abs(win.box?.[2] - win.box?.[0]) || 400);
  const H = layout ? 792 : Math.min(2000, Math.abs(win.box?.[3] - win.box?.[1]) || 210);
  container.style.width = px(W);
  container.style.height = px(H);
  const svgTag = (type) => document.createElementNS("http://www.w3.org/2000/svg", type);
  const svg = svgTag("svg");
  svg.setAttribute("width", W);
  svg.setAttribute("height", H);
  container.append(svg);
  for (const d of win.drawings) {
    const [x, y, x2, y2] = d.args.split(",").map(Number);
    const shape = svgTag(d.op === "drawline" ? "line" : d.op === "drawrect" ? "rect" : "text");
    const attr =
      d.op === "drawline"
        ? { x1: x, y1: y, x2, y2, stroke: "#345b66" }
        : d.op === "drawrect"
          ? { x, y, width: x2 - x, height: y2 - y, fill: "none", stroke: "#345b66" }
          : { x, y, fill: "#345b66" };
    if (d.op === "drawtext") shape.textContent = d.args.match(/"(.*)"/)?.[1];
    for (const [k, v] of Object.entries(attr)) shape.setAttribute(k, v);
    svg.append(shape);
  }
  for (const control of win.controls) {
    const label = control.title ?? control.key;
    const cb = (...args) => {
      if (!control.proc || !/^\w+$/.test(control.proc)) return;
      const encoded = [control.key, ...args].map((arg) => JSON.stringify(arg)).join(",");
      add(control.proc + "(" + encoded + ")");
    };
    let el = node("label", label);
    if (control.op === "button") {
      el = button(label, () => cb());
      el.disabled = !control.proc;
    } else if (control.op === "popupmenu") {
      const select = node("select");
      for (const v of (control.value || control.popvalue || "").split(";").filter(Boolean))
        select.append(node("option", v));
      select.selectedIndex = Number(control.mode || 1) - 1;
      select.onchange = () => cb(select.selectedIndex + 1, select.value);
      el.append(select);
    } else if (["checkbox", "slider", "setvariable"].includes(control.op)) {
      const field = node("input");
      field.type =
        control.op === "checkbox" ? "checkbox" : control.op === "slider" ? "range" : "number";
      const bound = state.variables.find(
        (v) => v.name.toLowerCase() === (control.value || "").replace(/^root:/i, "").toLowerCase(),
      );
      const [min, max, step] = nums(control.limits);
      if (Number.isFinite(max)) {
        field.min = min;
        field.max = max;
        field.step = step || 1;
      }
      field.value = Number(bound?.value ?? control.value) || 0;
      field.checked = Number(bound?.value ?? control.value) === 1;
      field.style.maxWidth = "100%";
      field.onchange = () => {
        if (bound && !control.proc && /^[a-z_]\w*$/i.test(bound.name))
          add(bound.name + "=" + Number(control.op === "checkbox" ? field.checked : field.value));
        else if (control.op === "checkbox") cb(Number(field.checked));
        else if (control.op === "slider") cb(Number(field.value), 2);
        else cb(Number(field.value), field.value, "");
      };
      el.append(field);
    }
    if (control.disable === "1") el.hidden = true;
    el.title = control.proc || control.key;
    position(el, [...nums(control.pos), ...nums(control.size)]);
    container.append(el);
  }
  for (const { target, rect } of win.objects) {
    const ref = state.windows.find((w) => w.id.toLowerCase() === target.toLowerCase());
    const el = node("div");
    if (ref?.type === "Graph") el.append(graph(ref, true));
    else if (ref?.type === "Table") el.append(grid(ref));
    else el.textContent = target + " · unresolved";
    const [x, y, r, b] = rect;
    position(el, [x, y, r - x, b - y]);
    container.append(el);
  }
  return container;
}
function clearResults() {
  for (const name of ["desk", "tabs", "output", "diagnostics"]) $(name).replaceChildren();
  $("report").querySelector("summary").textContent = "診断とウィンドウ命令";
  $("files").replaceChildren();
  for (const url of links) URL.revokeObjectURL(url);
  links.length = 0;
}
function render() {
  clearResults();
  const desk = $("desk"),
    tabs = $("tabs");
  let drag;
  for (const w of state.windows.slice(0, 64)) {
    const pane = node("article", null, w.type.toLowerCase());
    if (state.windows.length === 1) pane.classList.add("alone");
    pane.dataset.window = w.id;
    const bar = node("div", null, "bar"),
      body = node("div", null, "inside");
    const enlarge = button("↔", () => pane.classList.toggle("full"));
    enlarge.title = "幅を切り替え";
    const hide = button("−", () => (body.hidden = !body.hidden));
    hide.title = "折りたたむ";
    bar.append(node("b", w.title), node("small", w.type), enlarge, hide);
    bar.draggable = true;
    bar.ondragstart = () => {
      drag = pane;
    };
    pane.ondragover = (e) => e.preventDefault();
    pane.ondrop = (e) => {
      e.preventDefault();
      if (drag && drag !== pane) desk.insertBefore(drag, pane);
    };
    pane.append(bar, body);
    desk.append(pane);
    try {
      if (w.type === "Graph") body.append(graph(w, false));
      else if (w.type === "Table") body.append(grid(w));
      else if (w.type === "Panel" || w.type === "Layout")
        body.append(decorated(w, w.type === "Layout"));
      for (const note of w.notes) body.append(node("p", note));
    } catch (e) {
      body.append(node("p", e.message));
    }
    tabs.append(
      button(w.id, () => {
        body.hidden = false;
        pane.scrollIntoView({ block: "nearest" });
      }),
    );
  }
  for (const [i, w] of state.waves.entries()) {
    const link = node("a", "↓ " + w.name + " · " + w.shape.join(" × "));
    link.download = "wave-" + (i + 1) + ".ibw";
    const job = lastJob;
    link.href = "#";
    link.onclick = (e) => {
      e.preventDefault();
      link.textContent = "変換中…";
      const src = embedded
        ? URL.createObjectURL(new Blob([decode(embedded.worker)], { type: "text/javascript" }))
        : new URL("./lab-worker.mjs", import.meta.url);
      const exportWorker = new Worker(src, { type: "module" });
      const finish = (err) => {
        clearTimeout(limit);
        exportWorker.terminate();
        if (embedded) URL.revokeObjectURL(src);
        link.textContent = "↓ " + w.name + " · " + w.shape.join(" × ");
        if (err) $("error").textContent = err;
      };
      const limit = setTimeout(() => finish("変換の時間制限を超えました"), 30000);
      exportWorker.onerror = (e) => finish(e.message);
      exportWorker.onmessage = ({ data }) => {
        const file = data.waves?.[i]?.file;
        if (!file) return finish(data.error || data.warnings?.at(-1) || "変換できません");
        const url = URL.createObjectURL(
          new Blob([Uint8Array.from(atob(file), (c) => c.charCodeAt(0))]),
        );
        links.push(url);
        link.href = url;
        link.onclick = null;
        finish();
        link.click();
      };
      exportWorker.postMessage({ ...job, selection: i });
    };
    $("files").append(link);
  }
  $("output").textContent = [...state.output, "→ " + state.answer].join("\n");
  $("output").scrollTop = $("output").scrollHeight;
  $("diagnostics").textContent = [...state.warnings, ...state.events].join("\n");
  $("report").querySelector("summary").textContent =
    "診断 " + state.warnings.length + " 件 · ウィンドウ命令 " + state.events.length + " 件";
}
$("shell").onsubmit = (e) => {
  e.preventDefault();
  if ($("command").value) {
    add($("command").value);
    $("command").value = "";
  }
};
$("run").onclick = () => run();
$("example").onchange = (e) => openFile(e.target.value);
$("input").onchange = (e) => {
  const f = e.target.files[0];
  if (f) openFile(f.name, f);
};
$("waveInput").onchange = async (e) => {
  const files = [...e.target.files];
  if (files.reduce((n, f) => n + f.size, 0) > 2097152) {
    $("error").textContent = "Wave の上限は合計 2 MiB です";
    return;
  }
  const id = ++serial;
  const loaded = await Promise.all(files.map(async (f) => encode(await f.arrayBuffer())));
  if (id !== serial) return;
  clearResults();
  actions = "";
  inputs = loaded.join(",");
  run();
};
if (embedded) {
  $("example").hidden = true;
  const task = JSON.parse(decode(embedded.job));
  choose(task.name, task.input, task.entry, task.inputs);
} else openFile("bench.ipf");
