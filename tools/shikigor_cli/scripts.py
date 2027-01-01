"""Static Igor script inspection. Never evaluate procedure or history text."""

import re
import shutil
from pathlib import Path

DECL = re.compile(
    r"^\s*(?:(?:static|threadsafe|override)\s+)*(function|macro|proc|window|structure|menu)(?:/\w+)*\s+([^\s(]+)(?:.*?:\s*(Graph|Table|Layout|Notebook|Panel|Gizmo)\b)?",
    re.IGNORECASE,
)
REF = re.compile(
    r'^\s*(?:X\s+)?(?:LoadWave|LoadData|OpenNotebook|OpenHelp|#include)\b[^"]*"([^"]+)"',
    re.IGNORECASE,
)
COMMAND = re.compile(
    r"^\s*(Display|AppendToGraph|AppendImage|Edit|AppendToTable|NewLayout|AppendLayoutObject|Layout|AppendToLayout|Append|NewPanel|GroupBox|Button|CheckBox|SetVariable|PopupMenu|TitleBox|Slider|ListBox|ValDisplay|DrawLine|DrawRect|DrawText|OpenNotebook|NewNotebook|SetAxis|ModifyGraph|Label|TextBox|Legend|DoWindow|MoveWindow)\b(.*)",
    re.IGNORECASE,
)


def outline(text):
    result = {"definitions": [], "references": [], "windows": [], "topics": []}
    current = None
    for i, line in enumerate(text.splitlines(), 1):
        if m := DECL.match(line):
            kind, name, window = m.groups()
            item = {
                "line": i,
                "kind": kind,
                "name": name.strip('"'),
                "declaration": line,
            }
            result["definitions"].append(item)
            if kind.lower() == "window":
                current = {"name": name, "type": window, "commands": []}
                result["windows"].append(current)
        if re.match(r"^\s*end(?:macro)?\b", line, re.IGNORECASE):
            current = None
        if m := REF.match(line):
            result["references"].append(m.group(1))
        if current is not None and (m := COMMAND.match(line)):
            current["commands"].append(
                {"op": m.group(1), "args": m.group(2).strip(), "line": i}
            )
        if m := re.match(r"^\s*(?:•+|Topic\s*:|#{1,4}\s+)\s*(.+)", line, re.IGNORECASE):
            result["topics"].append({"line": i, "title": m[1]})
    return result


def script(path, encoding):
    raw = path.read_bytes()
    if b"\0" in raw:
        # Opaque formatted notebooks and help files: report readable runs only.
        runs = re.findall(rb"[\x20-\x7e\x80-\xff]{6,}", raw)
        return {
            "format": "binary fragments",
            "size": len(raw),
            "fragments": [s.decode(encoding, "replace") for s in runs],
        }
    return outline(raw.decode(encoding))


def bundle(source, out, encoding):
    """Copy resolvable relative references under a common root. Preserve structure."""
    base = source.resolve().parent
    todo = [source.resolve()]
    files = {}
    missing = []
    while todo:
        p = todo.pop()
        rel = p.relative_to(base)
        if rel in files:
            continue
        files[rel] = p
        if p.suffix.lower() not in (".uxp", ".uxt", ".ipf", ".itx"):
            continue
        for name in script(p, encoding).get("references", []):
            clean = name.replace("\\", "/")
            if clean.startswith(":") and "::" not in clean:
                clean = clean[1:].replace(":", "/")
            target = (p.parent / clean).resolve()
            if (
                Path(clean).is_absolute()
                or ":" in clean
                or not target.is_relative_to(base)
                or not target.is_file()
            ):
                missing.append(name)
            else:
                todo.append(target)
    report = {"files": [str(k) for k in files], "unresolved": missing}
    if out:
        out.mkdir()
        for rel, p in files.items():
            dest = out / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            with p.open("rb") as inp, dest.open("xb") as dst:
                shutil.copyfileobj(inp, dst)
    return report
