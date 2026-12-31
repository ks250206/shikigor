"""Cross-check a separate Shiki consumer with igor2 and igorwriter."""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import igorwriter
import numpy as np
from igor2 import binarywave, packed

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples/exchange"


def run(work):
    subprocess.run(["shiki", "run", str(work), "--frontend", "stage0",
                    "--policy", str(work / "policy.json")], cwd=work, check=True)


with tempfile.TemporaryDirectory() as folder:
    work = Path(folder)
    shutil.copytree(EXAMPLE, work, dirs_exist_ok=True, ignore=shutil.ignore_patterns(
        "*.ibw", "*.pxp", "*.itx", ".shiki*", "shiki.lock"))
    (work / "shiki.toml").write_text((EXAMPLE / "shiki.toml").read_text().replace("../..", ROOT.as_posix()))
    run(work)
    wave = binarywave.load(work / "current.ibw")["wave"]
    np.testing.assert_array_equal(wave["wData"], [[1, -1], [2, -2], [3, -3]])
    assert wave["wave_header"]["sfA"][0] == 0.25
    assert wave["note"].decode() == "測定 A"
    assert wave["labels"][1] == [b"run", b"A", b"B"]
    assert b"current" in packed.load(work / "run.pxp")[1]["root"][b"run"]
    rows = (work / "current.itx").read_text().split("BEGIN\n")[1].split("END")[0]
    np.testing.assert_array_equal(np.fromstring(rows, sep=" "), [1, -1, 2, -2, 3, -3])

    matrix = np.array([[1., 2., 3.], [4., 5., 6.]])
    other = igorwriter.IgorWave(matrix, name="external")
    other.save_itx(str(work / "external.itx"))
    other.save(str(work / "external.ibw"))
    program = """import shikigor.ibw as ibw
import shikigor.itx as itx
import shikigor.packed as p
import shikigor.variables as v
import std.fs

async fn check_archive(path: String, n: Int) -> Result[Unit,String] effects { Async, FileSystem } {
  let raw = (await fs.read_bytes(path))?
  let a = p.decode(raw)?
  if p.encode(a)? != raw { return Err("record mismatch "+path) }
  let entries = p.waves(a)?
  if entries.len() != n { return Err("wave count "+path) }
  for r in a.records {
    if r.kind == 1 {
      let table = v.decode_with(r.data,a.big,"latin1")?
      if table.system.len() > 100 { return Err("system variables") }
    }
  }
  Ok(())
}

async fn main() -> Result[Unit,String] effects { Async, FileSystem } {
  let x = (await ibw.load("external.ibw"))?
  let xs = (await itx.load("external.itx"))?
  if x.real != [1.0,4.0,2.0,5.0,3.0,6.0] || xs[0].real != x.real { return Err("matrix order") }
  for version in [1,2,3] {
    let y = (await ibw.load("current.ibw"))?
    let series = wave.series("old",y.real)
    (await fs.write_bytes(version.to_string()+".ibw",ibw.encode_legacy(series,version,true)?))?
  }
"""
    program = "import shikigor.wave as wave\n" + program
    if os.environ.get("IGOR_FIXTURES"):
        fixtures = Path(os.environ["IGOR_FIXTURES"])
        for f in fixtures.glob("*.ibw"):
            shutil.copy(f, work)
            program += f'  let sample = (await ibw.load("{f.name}"))?\n'
            if f.name == "text3.ibw":
                program += '  if sample.text != ["cat","dog","fish","tiger","wolf","shark"] { return Err("text order") }\n'
            if f.name == "mac-version3Dependent.ibw":
                program += '  if sample.shape != [10] || sample.formula.trim() != "K0" || !sample.real.is_empty() { return Err("dependency") }\n'
        for name, n in [("packed-byteorder.pxt", 1), ("polar-graphs-demo.pxp", 8),
                        ("igor8-long-folder-names.pxp", 24), ("igor8-real-long-wave-sanitized.pxp", 1)]:
            shutil.copy(fixtures / name, work)
            program += f'  (await check_archive("{name}",{n}))?\n'
    (work / "src/main.shiki").write_text(program + "  Ok(())\n}\n")
    run(work)
    for version in [1, 2, 3]:
        old = binarywave.load(work / f"{version}.ibw")["wave"]
        np.testing.assert_array_equal(old["wData"], [1, 2, 3, -1, -2, -3])
print("Interoperability checks passed")
