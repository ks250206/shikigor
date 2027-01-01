import json
import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from hypothesis import given, settings
from hypothesis import strategies as st
from shikigor_cli.binary import array, header, pack, records, unpack, write_wave
from shikigor_cli.convert import convert

root = Path(__file__).resolve().parents[1]
samples = root / "docs/samples"


def cli(*args, code=0):
    p = subprocess.run(["shikigor", *args], capture_output=True, text=True, check=False)
    assert p.returncode == code, (args, p.stdout, p.stderr)
    if p.stdout:
        return json.loads(p.stdout)


@settings(max_examples=60, deadline=None)
@given(
    st.lists(st.integers(1, 6), min_size=1, max_size=4),
    st.sampled_from(["i1", "<u2", ">i4", "i8", "u8", ">f4", "f8", "c8", "c16"]),
)
def prop(shape, dtype):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "wave.ibw"
        a = np.arange(np.prod(shape)).reshape(shape).astype(dtype)
        write_wave(p, a)
        np.testing.assert_array_equal(a, array(p, header(p)))
        data = bytearray(p.read_bytes())
        data[100] ^= 1
        p.write_bytes(data)
        try:
            header(p)
        except ValueError:
            pass
        else:
            raise AssertionError("accepted bad checksum")


prop()
with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    x = samples / "current.ibw"
    a = array(x, header(x))
    for ext in ["csv", "tsv", "npy", "nc", "h5", "itx"]:
        out = d / ("data." + ext)
        b = d / (ext + ".ibw")
        convert(x, out, "wave", "utf-8")
        convert(out, b, "wave", "utf-8")
        np.testing.assert_array_equal(a, array(b, header(b)))
    assert cli("info", x)["shape"] == [3, 2]
    cli("convert", x, d / "preserve.ibw")
    cli("convert", x, d / "preserve.ibw", code=2)
    assert cli("diff", x, d / "preserve.ibw")["identical"]
    assert not cli("diff", x, d / "npy.ibw", code=1)["identical"]
    cli("slice", x, d / "sub.npy", "--rows", "1", "3")
    np.testing.assert_array_equal(np.load(d / "sub.npy"), a[1:])
    cli("plot", x, d / "sample.png")
    assert (d / "sample.png").read_bytes().startswith(b"\x89PNG")
    archive = samples / "run.pxp"
    assert cli("tree", archive)[0]["path"] == ["run", "current"]
    assert cli("validate", archive)["structure"] == "ok"
    cli("extract", archive, d / "extracted", "--index", "1")
    assert (d / "extracted/000001.ibw").read_bytes() == x.read_bytes()
    bad = d / "bad.pxp"
    bad.write_bytes(archive.read_bytes()[:-1])
    cli("validate", bad, code=2)
    cli("repair", bad, d / "partial")
    assert (d / "partial/000001.ibw").read_bytes() == x.read_bytes()
    uxp = d / "example.uxp"
    uxp.write_text('LoadWave "data.ibw"\rLoadWave "../outside.ibw"\r#include "fit.ipf"')
    (d / "fit.ipf").write_text("Window W() : Graph\nDisplay a vs b\nEnd")
    (d / "data.ibw").write_bytes(x.read_bytes())
    assert cli("bundle", uxp, d / "bundle")["unresolved"] == ["../outside.ibw"]
    assert (
        cli("info", d / "bundle/fit.ipf")["windows"][0]["commands"][0]["op"]
        == "Display"
    )
    if os.getenv("IGOR_FIXTURES"):
        fixtures = Path(os.environ["IGOR_FIXTURES"])
        for f in fixtures.glob("*.ibw"):
            header(f)
        for f in fixtures.glob("*.px*"):
            assert list(records(f))
            unpack(f, d / f.stem, "utf-8")
            pack(d / f.stem, d / f.name, "utf-8")
            assert f.read_bytes() == (d / f.name).read_bytes()
print("CLI and 60 randomized array cases OK")

with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    for name in ("compiled.ihf", "guide.ihf"):
        path = samples / name
        assert len(cli("tree", path)) == 2
        assert cli("render", path, d / (name + ".html"))["topics"] == 2
        assert "測定データ" in (d / (name + ".html")).read_text(encoding="utf8")
    log = samples / "log.ifn"
    edit = d / "edit.ifn"
    cli("edit", log, edit, "--paragraph", "1", "--text", "Reading: 25")
    assert cli("info", edit)["paragraphs"][1]["text"] == "Reading: 25\r"
    cli("edit", edit, d / "orig.ifn", "--paragraph", "1", "--text", "Reading: 12")
    assert log.read_bytes() == (d / "orig.ifn").read_bytes()
    cli("edit", log, edit, "--paragraph", "0", "--text", "x", code=2)
    bad = d / "bad.ifn"
    bad.write_bytes(log.read_bytes()[:610])
    cli("validate", bad, code=2)
    session = samples / "session.pxp"
    result = cli("render", session, d / "session.html")
    assert {r["kind"] for r in result if r["rendered"]} == {"graph", "table", "layout"}
    page = (d / "session.html").read_text(encoding="utf8")
    assert "data:image/png;base64," in page and "<td>-3.0</td>" in page
    assert "left:30.0px" in page
    cli("native", session, "--app", "unused", code=2)
    from unittest.mock import patch

    from shikigor_cli.render import native

    with patch("shikigor_cli.render.subprocess.Popen") as start:
        import sys

        native(session, Path(sys.executable))
        start.assert_called_once_with(
            [str(Path(sys.executable).resolve()), str(session.resolve())]
        )
print("Notebook, window and native dispatch checks OK")

from shikigor_cli.render import layout
from shikigor_cli.scripts import outline

panel = outline(
    'Window P() : Panel\rButton OK,pos={4,8},size={50,18},title="<ok>"\rDrawLine 1,2,3,4\rEndMacro'
)["windows"][0]
preview = layout(panel, {}, [])
assert "&lt;ok&gt;" in preview and "<line " in preview and "<ok>" not in preview

with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    output = d / "run"
    task = cli("run", samples / "bench.ipf", output, "--entry", "Demo")
    assert task["windows"] == ["Response", "Readings", "Controls"]
    assert task["output"] == ["Gain\t2"]
    wave = output / "wave-1.ibw"
    x = np.arange(201) * 0.005
    np.testing.assert_allclose(
        array(wave, header(wave)),
        2 * np.sin(2 * np.pi * 3 * x) * np.exp(-2 * x),
        atol=1e-12,
    )
    cli("run", samples / "bench.ipf", output, code=2)
    cli("gui", samples / "session.pxp", d / "session.html")
    assert "const embedded={" in (d / "session.html").read_text(encoding="utf8")
    cli(
        "edit",
        samples / "compiled.ihf",
        d / "new.ihf",
        "--paragraph",
        "1",
        "--text",
        "日本語の長い文章\n2 行目",
    )
    result = cli("info", d / "new.ihf")
    assert result["topics"] == [0, 4] and result["paragraphs"][2]["text"] == "2 行目\r"
    assert (d / "new.ihf").read_bytes()[530:538] == bytes(8)
    cli(
        "edit",
        samples / "log.ifn",
        d / "no.ifn",
        "--paragraph",
        "1",
        "--text",
        "x",
        "--fixed",
        code=2,
    )
    cli("edit", samples / "log.ifn", d / "yes.ifn", "--paragraph", "1", "--text", "x")
    assert cli("info", d / "yes.ifn")["paragraphs"][1]["text"] == "x\r"
    bad = d / "bad.ipf"
    bad.write_text('Macro Demo()\nExecute "Print 1"\nEndMacro')
    cli("run", bad, d / "failed", code=2)
    assert not (d / "failed").exists()
print("Standalone runtime and variable-length edits OK")

with tempfile.TemporaryDirectory() as tmp:
    result = cli(
        "run",
        samples / "check.ipf",
        Path(tmp) / "run",
        "--wave",
        samples / "current.ibw",
        "--entry",
        "ShikigorCheck(current)",
    )
    assert result["output"] == ["shikigor sample OK"]
