import json
import os
import subprocess
import tempfile
from pathlib import Path
import numpy as np
from hypothesis import given, settings, strategies as st
from shikigor_cli.binary import header, array, write_wave, records, pack, unpack
from shikigor_cli.convert import convert

root = Path(__file__).resolve().parents[1]
samples = root / "docs/samples"


def cli(*args, code=0):
    p = subprocess.run(["shikigor", *args], capture_output=True, text=True)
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
