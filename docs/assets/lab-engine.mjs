// Only the compiled Shiki interpreter processes Igor instructions. This adapter
// converts its output to presentation data and never evaluates source text.
const text = (s) => new TextDecoder().decode(Uint8Array.from(atob(s), (c) => c.charCodeAt(0)));
export function parseSnapshot(raw) {
  if (raw.startsWith("!")) throw Error(raw.slice(1));
  const state = { variables: [], output: [], events: [], warnings: [], waves: [], windows: [] };
  for (const row of raw.split("\n")) {
    const [kind, a, b, c, d, e, f, g, h, file] = row.split("\t");
    if (kind === "V") state.variables.push({ name: text(a), value: text(b) });
    if (kind === "P") state.output.push(text(a));
    if (kind === "D") state.warnings.push(text(a));
    if (kind === "E") state.events.push(text(a));
    if (kind === "S") {
      state.steps = +a;
      state.answer = text(b);
    }
    if (kind === "W") {
      const shape = b.split(",").map(Number);
      const values =
        shape[0] === 0
          ? []
          : h.split(",").map((v) => (+c === 0 ? text(v) : [128, 192].includes(+c) ? v : Number(v)));
      state.waves.push({
        name: text(a),
        shape,
        kind: +c,
        origin: +d,
        step: +e,
        xunit: text(f),
        unit: text(g),
        values,
        file,
      });
    }
  }
  windows(state);
  return state;
}
function options(raw) {
  const name = raw.match(/(?:^|\s|\/)N=([\w:]+)/i)?.[1];
  const box = raw
    .match(/\/W=\(([^)]*)\)/i)?.[1]
    .split(",")
    .map(Number);
  const data = raw.replace(/^(?:\s*\/\w+(?:=(?:\([^)]*\)|[^ /]+))?)*/, "").trim();
  const title = data.match(/(?:^|\s)as\s+"([^"]*)"/i)?.[1];
  return { name, box, title, args: data.replace(/(?:^|\s)as\s+".*"/i, "").trim() };
}
export function columns(state, spec, table = false) {
  const item = spec
    .trim()
    .replace(/^root:/i, "")
    .replaceAll("'", "");
  const id = item.split("[")[0].replace(/^:/, "").toLowerCase();
  if (!id) return [];
  let list = state.waves.filter((w) => w.name.toLowerCase() === id);
  if (!list.length) list = state.waves.filter((w) => w.name.toLowerCase().endsWith(":" + id));
  if (list.length !== 1) return [];
  const w = list[0],
    n = w.shape[0];
  const indices = [...item.matchAll(/\[([^\]]*)\]/g)].map((m) => m[1]);
  if (!n || indices.length > w.shape.length || (indices[0] && !["*", ""].includes(indices[0])))
    return [];
  let offset = 0,
    stride = n;
  for (let i = 1; i < w.shape.length; i++) {
    const j = indices[i] || "0";
    if (!/^\d+$/.test(j) || +j >= w.shape[i]) return [];
    offset += Number(j) * stride;
    stride *= w.shape[i];
  }
  const count = table && !indices.length ? Math.min(64, w.shape[1] || 1) : 1;
  return Array.from({ length: count }, (_, i) => ({
    name: count === 1 ? spec : spec + "[" + i + "]",
    n,
    w,
    offset: offset + i * n,
  }));
}
function windows(state) {
  const types = {
    display: "Graph",
    edit: "Table",
    newpanel: "Panel",
    newlayout: "Layout",
    layout: "Layout",
    newnotebook: "Notebook",
  };
  let next, win;
  const warn = (message) => {
    if (state.warnings.length < 100) state.warnings.push(message);
  };
  for (const line of state.events) {
    const decl = line.match(/^Window\s+([^\s(]+).*?:\s*(\w+)/i);
    if (decl) {
      next = decl[1];
      win = null;
      continue;
    }
    if (/^end(?:macro)?$/i.test(line)) {
      win = null;
      next = null;
      continue;
    }
    const op = line.match(/^\w+/)?.[0]?.toLowerCase();
    if (!op) continue;
    const raw = line.slice(op.length).trim(),
      { name, box, title, args } = options(raw);
    if (Object.hasOwn(types, op)) {
      const type = types[op];
      const id = next || name || type + state.windows.filter((w) => w.type === type).length;
      win = {
        id,
        type,
        title: title || id,
        box,
        traces: [],
        styles: [],
        axes: {},
        labels: {},
        objects: [],
        controls: [],
        drawings: [],
        notes: [],
        commands: [],
      };
      state.windows.push(win);
      next = null;
    }
    if (op === "killwindow") {
      state.windows = state.windows.filter((w) => w.id.toLowerCase() !== args.toLowerCase());
      win = state.windows.at(-1);
      continue;
    }
    if (op === "dowindow" && /\/F\b/i.test(raw))
      win = state.windows.find((w) => w.id.toLowerCase() === args.toLowerCase());
    if (!win) continue;
    if (win.traces.length >= 256 || win.objects.length >= 256 || win.controls.length >= 512) {
      warn(win.id + " · window element limit");
      continue;
    }
    win.commands.push(line);
    if (op === "dowindow" && /\/C\b/i.test(raw)) win.id = win.title = args;
    else if (["display", "appendtograph", "edit", "appendtotable", "appendimage"].includes(op)) {
      const [ys, x] = args.split(/\s+vs\s+/i);
      for (const token of ys
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean)) {
        if (!columns(state, token).length) warn(win.id + " · unresolved " + token);
        if (x && !columns(state, x).length) warn(win.id + " · unresolved " + x);
        win.traces.push({ y: token, x, image: op === "appendimage" });
      }
    } else if (op === "label") {
      const m = args.match(/^(\w+)\s+"(.*)"/);
      if (m && ["bottom", "left"].includes(m[1].toLowerCase()))
        win.labels[m[1].toLowerCase()] = m[2];
    } else if (op === "setaxis") {
      const [axis, lo, hi] = args.split(/[,\s]+/);
      if (["left", "bottom"].includes(axis) && Number.isFinite(+lo) && Number.isFinite(+hi))
        win.axes[axis] = [+lo, +hi];
    } else if (op === "modifygraph") win.styles.push(args);
    else if (op === "legend") win.legend = true;
    else if (op === "textbox" || op === "notebook") win.notes.push(raw.match(/"(.*)"/)?.[1] || "");
    else if (["appendlayoutobject", "appendtolayout", "append", "layout"].includes(op)) {
      const modern = raw.match(/\/R=\(([-.\d, ]+)\).*?\s+(?:Graph|Table)\s+(\S+)/i);
      const old = raw.match(/(?:^|\s)([\w:]+)\(([-.\d, ]+)\)/);
      if (modern || old)
        win.objects.push({
          target: modern ? modern[2] : old[1],
          rect: (modern ? modern[1] : old[2]).split(",").map(Number),
        });
    } else if (["drawtext", "drawline", "drawrect"].includes(op)) {
      win.drawings.push({ op, args });
    } else if (
      [
        "button",
        "checkbox",
        "setvariable",
        "popupmenu",
        "slider",
        "titlebox",
        "valdisplay",
        "groupbox",
        "listbox",
      ].includes(op)
    ) {
      const key = args.split(",")[0].trim();
      let control = win.controls.find((c) => c.key === key);
      if (!control) {
        control = { key, op };
        win.controls.push(control);
      }
      for (const m of args.matchAll(/,\s*(\w+)\s*=\s*("[^"]*"|\{[^}]*\}|[^,]+)/g)) {
        const k = m[1].toLowerCase();
        if (
          [
            "title",
            "value",
            "proc",
            "pos",
            "size",
            "limits",
            "mode",
            "popvalue",
            "disable",
          ].includes(k)
        )
          control[k] = m[2].trim().replace(/^"|"$/g, "");
      }
    } else if (
      ![
        "newpanel",
        "newlayout",
        "newnotebook",
        "layoutpageaction",
        "modifytable",
        "pauseupdate",
        "silent",
        "setdrawenv",
        "setdrawlayer",
        "dowindow",
      ].includes(op)
    )
      warn(win.id + " · " + op);
  }
  if (!state.windows.length && state.waves.length) {
    state.windows.push({
      id: "Waves",
      title: "Waves",
      type: "Table",
      traces: state.waves.slice(0, 64).map((w) => ({ y: w.name })),
      notes: [],
      commands: [],
    });
  }
}
