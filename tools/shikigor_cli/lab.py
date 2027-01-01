"""Local-only launchers for the same Shiki module used by the web workspace."""

import base64
import json
import shutil
import subprocess
import sysconfig
import tempfile
from pathlib import Path


def b64(data):
    return base64.b64encode(data).decode("ascii")


def assets(work):
    root = Path(__file__).resolve().parents[2]
    src = root / "docs/assets"
    if not (src / "lab.html").exists():
        root = Path(sysconfig.get_path("data")) / "share/shikigor"
        src = root / "lab"
    for path in src.glob("lab*"):
        if path.is_file():
            shutil.copyfile(path, work / path.name)
    compiled = src / "shiki.mjs"
    if compiled.exists():
        shutil.copyfile(compiled, work / "shiki.mjs")
    else:
        if not shutil.which("shiki"):
            raise ValueError("Install the release wheel or put Shiki 0.14.3 on PATH")
        subprocess.run(
            [
                "shiki",
                "build",
                root / "examples/web",
                "--target",
                "js",
                "--frontend",
                "stage0",
                "-o",
                work / "shiki.mjs",
            ],
            cwd=work,
            check=True,
            capture_output=True,
        )


def offline(work, job):
    def read(name):
        return (work / name).read_text(encoding="utf-8")

    def module(name):
        return "data:text/javascript;base64," + b64((work / name).read_bytes())

    worker = (
        read("lab-worker.mjs")
        .replace("./shiki.mjs", module("shiki.mjs"))
        .replace("./lab-engine.mjs", module("lab-engine.mjs"))
    )
    data = {"worker": b64(worker.encode()), "job": b64(job)}
    script = (
        read("lab-engine.mjs")
        + "\n"
        + read("lab-ui.mjs")
        .split("\n", 1)[1]
        .replace("const embedded = null;", "const embedded=" + json.dumps(data) + ";")
    )
    # Document content only occurs inside base64 strings, never as markup.
    html = read("lab.html").replace(
        '<link rel="stylesheet" href="lab.css">',
        "<style>" + read("lab.css") + "</style>",
    )
    return html.replace(
        '<script type="module" src="lab-ui.mjs"></script>',
        '<script type="module">' + script + "</script>",
    )


def workspace(src, dst, entry, encoding, execute, waves):
    ext = src.suffix.lower()[1:]
    if ext not in ("pxp", "pxt", "ipf", "ibw", "itx"):
        raise ValueError("expected IPF, ITX, IBW, PXP or PXT")
    if waves and ext != "ipf":
        raise ValueError("--wave requires an IPF source")
    if src.stat().st_size + sum(w.stat().st_size for w in waves) > 16 * 1024 * 1024:
        raise ValueError("workspace input exceeds 16 MiB")
    if dst.exists():
        raise ValueError("output already exists")
    if not execute and dst.suffix.lower() not in (".html", ".htm"):
        raise ValueError("expected HTML output")
    raw = src.read_bytes()
    data = raw.decode(encoding).lstrip("\ufeff") if ext in ("ipf", "itx") else b64(raw)
    job = json.dumps(
        {
            "input": data,
            "format": ext,
            "entry": entry,
            "actions": "",
            "name": src.name,
            "inputs": ",".join(b64(w.read_bytes()) for w in waves),
        }
    ).encode()
    with tempfile.TemporaryDirectory() as d:
        work = Path(d)
        assets(work)
        if not execute:
            with dst.open("x", encoding="utf8") as f:
                f.write(offline(work, job))
            return {"file": str(dst)}
        if not shutil.which("node"):
            raise ValueError("run requires Node.js 22 or later")
        try:
            result = subprocess.run(
                ["node", "--max-old-space-size=1024", work / "lab-node.mjs"],
                input=job,
                cwd=work,
                capture_output=True,
                timeout=30,
                check=False,
            )
        except subprocess.TimeoutExpired as e:
            raise ValueError("execution timed out") from e
        if result.returncode:
            raise ValueError(result.stderr.decode("utf8", "replace")[:400])
        state = json.loads(result.stdout)
        dst.mkdir()
        for i, wave in enumerate(state["waves"]):
            payload = wave.pop("file")
            if payload:
                wave["path"] = f"wave-{i + 1}.ibw"
                (dst / wave["path"]).write_bytes(
                    base64.b64decode(payload, validate=True)
                )
        (dst / "result.json").write_text(
            json.dumps(state, ensure_ascii=False, indent=2), encoding="utf8"
        )
        return {
            "steps": state["steps"],
            "output": state["output"],
            "answer": state["answer"],
            "warnings": state["warnings"],
            "waves": [w["name"] for w in state["waves"]],
            "windows": [w["id"] for w in state["windows"]],
        }
