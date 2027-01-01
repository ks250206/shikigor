"""Optional shikigor command line."""

import argparse
import json
import subprocess
from dataclasses import asdict
from pathlib import Path

import numpy as np

from .binary import array, copy_range, exact, header, pack, records, unpack
from .convert import convert, load, plot
from .lab import workspace
from .notebooks import book, replace
from .render import native, render
from .scripts import bundle, outline, script


def inspect(path, encoding, tree=False):
    ext = path.suffix.lower()
    if ext in (".ihf", ".ifn"):
        data = book(path.read_bytes(), encoding)
        if tree:
            return [
                {"index": i, "title": data["paragraphs"][i]["text"].strip()}
                for i in data["topics"]
            ]
        return data
    if ext == ".ibw":
        return header(path, encoding)
    if ext in (".pxp", ".pxt"):
        result = []
        with path.open("rb") as f:
            for r in records(path, encoding):
                if tree and not r.wave:
                    continue
                item = asdict(r)
                if r.kind in (4, 5) and not r.superseded:
                    f.seek(r.offset)
                    item["script"] = outline(exact(f, r.length).decode(encoding))
                if tree:
                    item = {
                        "index": r.index,
                        "path": list(r.folders) + [r.wave["name"]],
                        "shape": r.wave["shape"],
                    }
                result.append(item)
        return result
    if ext in (".uxp", ".uxt"):
        return bundle(path, None, encoding)
    if ext in (".ipf", ".itx"):
        return script(path, encoding)
    raise ValueError("expected an Igor file")


def extract(src, dst, encoding, index, recover):
    if src.suffix.lower() not in (".pxp", ".pxt"):
        raise ValueError("expected PXP or PXT")
    dst.mkdir()
    names = []
    with src.open("rb") as f:
        for r in records(src, encoding, recover):
            if not r.wave or index is not None and index != r.index:
                continue
            # Never use archive-controlled names as paths.
            fname = f"{r.index:06}.ibw"
            copy_range(f, dst / fname, r.offset, r.length)
            names.append({"file": fname, "folders": r.folders, "name": r.wave["name"]})
    if not names:
        raise ValueError("no matching intact wave")
    with (dst / "manifest.json").open("x") as f:
        json.dump(names, f, ensure_ascii=True, indent=2)
    return names


def main():
    parser = argparse.ArgumentParser(prog="shikigor")
    parser.add_argument("--version", action="version", version="0.4.0")
    sub = parser.add_subparsers(dest="cmd", required=True)
    for cmd in (
        "native",
        "run",
        "gui",
        "render",
        "edit",
        "info",
        "tree",
        "validate",
        "extract",
        "repair",
        "bundle",
        "pack",
        "unpack",
        "convert",
        "plot",
        "diff",
        "slice",
    ):
        p = sub.add_parser(cmd)
        p.add_argument("input", type=Path)
        p.add_argument("--encoding", default=None)
        if cmd == "native":
            p.add_argument("--app", type=Path, required=True)
            p.add_argument(
                "--trust",
                action="store_true",
                required=True,
                help="Allow Igor to run embedded commands in this trusted document",
            )
        if cmd in ("run", "gui"):
            p.add_argument("--entry", default="")
            p.add_argument("--wave", type=Path, action="append", default=[])
        if cmd == "edit":
            p.add_argument("--fixed", action="store_true")
            p.add_argument("--paragraph", type=int, required=True)
            p.add_argument("--text", required=True)
        if cmd not in ("native", "info", "tree", "validate"):
            p.add_argument("output", type=Path)
        if cmd in ("extract", "repair"):
            p.add_argument("--index", type=int)
        if cmd in ("convert", "plot", "slice"):
            p.add_argument("--key", default="wave")
        if cmd == "plot":
            p.add_argument("--layer", type=int, default=0)
        if cmd == "slice":
            p.add_argument(
                "--rows", type=int, nargs=2, required=True, metavar=("START", "STOP")
            )
    args = parser.parse_args()
    src, cmd, encoding = args.input, args.cmd, args.encoding
    legacy = encoding or "mac_roman"
    encoding = encoding or (
        legacy if src.suffix.lower() in (".ihf", ".ifn") else "utf-8"
    )
    dst = getattr(args, "output", None)
    try:
        if cmd == "native":
            result = native(src, args.app)
        elif cmd in ("run", "gui"):
            result = workspace(src, dst, args.entry, encoding, cmd == "run", args.wave)
        elif cmd == "render":
            result = render(src, dst, encoding, legacy)
        elif cmd == "edit":
            updated = replace(
                src.read_bytes(), legacy, args.paragraph, args.text, args.fixed
            )
            with dst.open("xb") as f:
                f.write(updated)
            result = {"paragraph": args.paragraph}
        elif cmd in ("info", "tree"):
            result = inspect(src, encoding, cmd == "tree")
        elif cmd == "validate":
            if src.suffix.lower() not in (".ibw", ".pxp", ".pxt", ".ifn", ".ihf"):
                raise ValueError("validate supports IBW/PXP/PXT/IFN/IHF")
            inspect(src, encoding)
            result = {"structure": "ok"}
        elif cmd in ("repair", "extract"):
            result = extract(src, dst, encoding, args.index, cmd == "repair")
        elif cmd == "pack":
            result = pack(src, dst, encoding)
        elif cmd == "unpack":
            result = unpack(src, dst, encoding)
        elif cmd == "bundle":
            result = bundle(src, dst, encoding)
        elif cmd == "convert":
            return convert(src, dst, args.key, encoding)
        elif cmd == "plot":
            return plot(dst, load(src, args.key, encoding), args.layer)
        elif cmd == "slice":
            from .convert import save

            x = load(src, args.key, encoding)
            start, end = args.rows
            if not 0 <= start < end <= len(x):
                raise ValueError("invalid row range")
            return save(dst, x[start:end], args.key)
        elif cmd == "diff":
            a, b = header(src, encoding), header(dst, encoding)
            different = [k for k in a if a[k] != b[k]]
            x, y = array(src, a), array(dst, b)
            same = x.dtype.kind == y.dtype.kind and np.array_equal(x, y, equal_nan=True)
            with src.open("rb") as f, dst.open("rb") as g:
                identical = all(
                    block == g.read(len(block))
                    for block in iter(lambda: f.read(65536), b"")
                ) and not g.read(1)
            print(
                json.dumps(
                    {
                        "header_changes": different,
                        "equal_samples": same,
                        "identical": identical,
                    }
                )
            )
            return 0 if identical else 1
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (
        OSError,
        ValueError,
        KeyError,
        LookupError,
        RuntimeError,
        ImportError,
        subprocess.CalledProcessError,
    ) as e:
        parser.error(str(e))
