"""Inert HTML snapshots of experiment windows. Never follow file references."""

import base64
import io
import re
import subprocess
import sys
from html import escape
from itertools import zip_longest

import numpy as np

from .binary import array, exact, records
from .notebooks import book, view
from .scripts import outline


def native(source, app):
    """Delegate trusted documents to a user-selected copy of Igor Pro."""
    path = source.resolve(strict=True)
    if not path.is_file() or path.suffix.lower() not in {
        ".pxp",
        ".pxt",
        ".uxp",
        ".uxt",
        ".ibw",
        ".itx",
        ".ipf",
        ".ihf",
        ".ifn",
    }:
        raise ValueError("expected an Igor document")
    app = app.resolve(strict=True)
    if sys.platform == "darwin" and app.suffix.lower() == ".app":
        args = ["/usr/bin/open", "-a", str(app), str(path)]
    else:
        args = [str(app), str(path)]
    proc = subprocess.Popen(args)
    return {"submitted": str(path), "pid": proc.pid}


def series(token, waves, path, matrix=False):
    name = (
        token.split("[")[0]
        .strip()
        .replace("'", "")
        .lower()
        .removeprefix("root:")
        .lstrip(":")
    )
    candidates = [v for k, v in waves if k == name or k.endswith(":" + name)]
    if len(candidates) != 1:
        raise ValueError("missing or ambiguous wave " + token)
    meta = candidates[0]
    a = array(path, meta)
    indexes = re.findall(r"\[([^\]]*)\]", token)
    if token.count("[") != len(indexes) or len(indexes) > a.ndim:
        raise ValueError("invalid slice")
    ix = tuple(slice(None) if i in ("", "*") else int(i) for i in indexes)
    a = a[ix]
    if not a.size or not a.ndim:
        raise ValueError("empty or scalar selection")
    if a.ndim > 2 or (a.ndim > 1 and not matrix):
        raise ValueError("select a column or a plane")
    return a, meta


def arguments(args):
    return (
        re.sub(r"^(?:\s*/\w+(?:=(?:\([^)]*\)|[^ /]+))?)*", "", args)
        .strip()
        .split(" as ")[0]
    )


def snapshot(win, waves, path, report):
    table = win["type"].lower() == "table"
    columns = {}
    if not table:
        from matplotlib.figure import Figure

        fig = Figure(figsize=(7, 3.6), layout="constrained")
        ax = fig.subplots()
        ax.grid(alpha=0.18)
        ax.set_axisbelow(True)
        drawn = False
    for c in win["commands"]:
        op = c["op"].lower()
        args = arguments(c["args"])
        try:
            if op in (
                "edit",
                "appendtotable",
                "display",
                "appendtograph",
                "appendimage",
            ):
                pair = re.split(r"\s+vs\s+", args, flags=re.IGNORECASE, maxsplit=1)
                for token in pair[0].split(","):
                    token = token.strip()
                    if not token:
                        continue
                    try:
                        a, meta = series(
                            token, waves, path, table or op == "appendimage"
                        )
                        if table:
                            if a.shape[0] > 500 or a.ndim == 2 and a.shape[1] > 32:
                                report.append(
                                    "table preview limited to 500 rows and 32 columns per wave"
                                )
                            for i, y in enumerate(
                                a[:500].reshape(len(a[:500]), -1).T[:32]
                            ):
                                columns[token + (f"[{i}]" if a.ndim > 1 else "")] = y
                        elif op == "appendimage":
                            if a.ndim != 2:
                                raise ValueError("expected a matrix")
                            sample = a[
                                :: max(1, (a.shape[0] + 1023) // 1024),
                                :: max(1, (a.shape[1] + 1023) // 1024),
                            ]
                            ax.imshow(
                                abs(sample.T) if np.iscomplexobj(sample) else sample.T,
                                origin="lower",
                                aspect="auto",
                            )
                            drawn = True
                        else:
                            step = max(1, (len(a) + 19999) // 20000)
                            if step > 1:
                                report.append("subsampled " + token)
                            if len(pair) == 2:
                                x, _ = series(pair[1], waves, path)
                                if len(x) != len(a):
                                    raise ValueError("axis length mismatch")
                                x = x[::step]
                            else:
                                x = meta["origin"][0] + meta["step"][0] * np.arange(
                                    0, len(a), step
                                )
                            y = a[::step]
                            if np.iscomplexobj(y):
                                y = np.abs(y)
                                report.append("magnitude of " + token)
                            ax.plot(x, y, label=token)
                            drawn = True
                    except (ValueError, IndexError, OverflowError) as err:
                        report.append(str(err))
            elif not table and op in ("label", "setaxis"):
                axis, value = re.split(r"[,\s]+", args, maxsplit=1)
                if axis.lower() not in ("left", "bottom"):
                    raise ValueError("unsupported axis")
                horizontal = axis.lower() == "bottom"
                if op == "label":
                    (ax.set_xlabel if horizontal else ax.set_ylabel)(value.strip('"'))
                elif not c["args"].lower().startswith("/a"):
                    lo, hi = map(float, value.split(","))
                    (ax.set_xlim if horizontal else ax.set_ylim)(lo, hi)
            elif not table and op == "legend" and ax.lines:
                ax.legend()
            else:
                report.append(c["op"])
        except (ValueError, IndexError, OverflowError) as err:
            report.append(f"line {c['line']} {err}")
    if table:
        if not columns:
            return ""
        heads = "".join(f"<th>{escape(k)}</th>" for k in columns)
        rows = "".join(
            "<tr>" + "".join("<td>" + escape(str(v)) + "</td>" for v in row) + "</tr>"
            for row in zip_longest(*columns.values(), fillvalue="")
        )
        return f"<table><tr>{heads}</tr>{rows}</table>"
    if not drawn:
        return ""
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110)
    return (
        '<img alt="Graph" src="data:image/png;base64,'
        + base64.b64encode(buf.getvalue()).decode()
        + '">'
    )


# Old Layout/Append statements store their rectangle next to the object name.
COORD = r"([-+.\d]+)\s*,\s*([-+.\d]+)"
BOX = COORD + r"\s*,\s*" + COORD
CONTROL = re.compile(
    r"\bpos=\{" + COORD + r"\}.*?\bsize=\{" + COORD + r"\}", re.IGNORECASE
)
SHAPE = re.compile(BOX)
TEXT = re.compile(COORD + r'\s*,\s*"(.*)"')


def drawing(op, args):
    if op == "drawtext":
        if not (m := TEXT.fullmatch(args)):
            return ""
        x, y = map(float, m.group(1, 2))
        return f'<span style="position:absolute;left:{x}px;top:{y - 14}px;white-space:pre">{escape(m[3])}</span>'
    if op in ("drawline", "drawrect"):
        if not (m := SHAPE.fullmatch(args)):
            return ""
        x, y, a, b = map(float, m.groups())
        if op == "drawline":
            shape = f'<line x1="{x}" y1="{y}" x2="{a}" y2="{b}"/>'
        else:
            shape = f'<rect x="{min(x, a)}" y="{min(y, b)}" width="{abs(a - x)}" height="{abs(b - y)}"/>'
        return (
            '<svg width="100%" height="100%" style="position:absolute;pointer-events:none" stroke="#617780" fill="none">'
            + shape
            + "</svg>"
        )
    if not (m := CONTROL.search(args)):
        return ""
    x, y, w, h = map(float, m.groups())
    title = re.search(r'\btitle="([^"]*)"', args, re.IGNORECASE)
    label = title[1] if title else args.split(",")[0]
    if op == "checkbox":
        label = ("☑ " if re.search(r"value=\s*1\b", args) else "☐ ") + label
    if op == "popupmenu":
        label += " ▾"
    return f'<span class="control {op}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px">{escape(label)}</span>'


def layout(win, previews, report):
    parts = []
    panel = win["type"].lower() == "panel"
    if panel:
        report.append("static controls only")
    for c in win["commands"]:
        op = c["op"].lower()
        args = c["args"]
        if op in ("newlayout", "newpanel"):
            continue
        if op not in ("layout", "append", "appendtolayout", "appendlayoutobject"):
            graphic = drawing(op, args)
            if graphic:
                parts.append(graphic)
            elif op in ("drawtext", "drawrect", "drawline"):
                report.append("unresolved " + op)
            continue
        modern = re.search(
            r"/R=\(([-.\d, ]+)\).*?\s+(?:Graph|Table)\s+(\S+)", args, re.IGNORECASE
        )
        old = re.search(r"(?:^|\s)([\w:]+)\(([-.\d, ]+)\)", args)
        if modern:
            coords, name = modern.groups()
        elif old:
            name, coords = old.groups()
        elif op == "layout":
            continue
        else:
            report.append(c["op"] + " " + args)
            continue
        if not previews.get(name.lower()):
            report.append("missing layout object " + name)
            continue
        try:
            l, t, r, b = map(float, coords.split(","))
            if not (0 <= l < r <= 10000 and 0 <= t < b <= 10000):
                raise ValueError()
        except ValueError:
            report.append("invalid layout rectangle")
            continue
        parts.append(
            f'<div style="position:absolute;left:{l}px;top:{t}px;width:{r - l}px;height:{b - t}px">{previews[name.lower()]}</div>'
        )
    return '<section class="sheet">' + "".join(parts) + "</section>" if parts else ""


def experiment(src, encoding):
    waves = []
    scripts = []
    with src.open("rb") as f:
        for r in records(src, encoding):
            if r.superseded:
                continue
            if r.wave:
                waves.append((":".join((*r.folders, r.wave["name"])).lower(), r.wave))
            if r.kind in (4, 5):
                f.seek(r.offset)
                scripts.append(exact(f, r.length).decode(encoding))
    windows = [win for script in scripts for win in outline(script)["windows"]]
    previews = {}
    results = []
    parts = []
    import matplotlib as mpl

    with mpl.rc_context({"text.parse_math": False, "text.usetex": False}):
        for win in sorted(windows, key=lambda w: (w["type"] or "").lower() == "layout"):
            name = win["name"]
            kind = (win["type"] or "").lower()
            report = []
            html = ""
            if kind in ("graph", "table"):
                html = snapshot(win, waves, src, report)
            elif kind in ("layout", "panel"):
                html = layout(win, previews, report)
            previews[name.lower()] = html
            results.append(
                {"name": name, "kind": kind, "rendered": bool(html), "notes": report}
            )
            parts.append(
                "<h2>"
                + escape(name)
                + "</h2>"
                + (html or "<p>Source only</p>")
                + "<p>"
                + escape(" · ".join(report))
                + "</p>"
            )
    for script in scripts:
        parts.append(
            "<details><summary>Igor source</summary><pre>"
            + escape(script)
            + "</pre></details>"
        )
    return (
        "<p>Static preview of supported commands. See source for full styles and logic.</p>"
        + "".join(parts),
        results,
    )


def render(src, dst, encoding, legacy):
    if src.suffix.lower() in (".ihf", ".ifn"):
        doc = book(src.read_bytes(), legacy)
        body = view(doc)
        report = {"paragraphs": len(doc["paragraphs"]), "topics": len(doc["topics"])}
    elif src.suffix.lower() in (".pxp", ".pxt"):
        body, report = experiment(src, encoding)
    else:
        raise ValueError("expected IFN, IHF, PXP or PXT")
    title = escape(src.name)
    with dst.open("x", encoding="utf8") as f:
        f.write("""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'">
<style>body{font:16px/1.5 system-ui;max-width:60rem;margin:auto;padding:2rem;color:#143b42}p,pre{white-space:pre-wrap;overflow-wrap:anywhere}td,th{padding:.4em;border-bottom:1px solid #bad1d5;text-align:right}img{max-width:100%;max-height:100%}.control{font-size:12px;position:absolute;border:1px solid #90a8b5;background:white;overflow:hidden;white-space:nowrap;text-align:center}.groupbox{background:transparent}.button{background:#d5edf0;border-radius:4px}.sheet{position:relative;height:792px;overflow:auto;background:#eef6f7}.sheet div{background:white;overflow:auto}a{color:#006e74}</style>""")
        f.write(f"<title>{title}</title><h1>{title}</h1>{body}")
    return report
