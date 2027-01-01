"""Run a real packed file through the Shiki reader on three backends."""

import shutil
import subprocess
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
for target in ["interpreter", "native", "wasm"]:
    with tempfile.TemporaryDirectory() as path:
        work = Path(path)
        example = "exchange" if target == "wasm" else "index"
        if example == "index":
            shutil.copy(root / "docs/samples/run.pxp", work)
        shutil.copy(root / "examples/index/policy.json", work)
        subprocess.run(
            [
                "shiki",
                "run",
                root / "examples" / example,
                "--frontend",
                "stage0",
                "--target",
                target,
                "--policy",
                "policy.json",
            ],
            cwd=work,
            check=True,
        )
        assert (
            work / ("copy.ibw" if example == "index" else "current.ibw")
        ).read_bytes() == (root / "docs/samples/current.ibw").read_bytes()
        print(target, "OK", flush=True)

with tempfile.TemporaryDirectory() as path:
    work = Path(path)
    samples = root / "docs/samples"
    shutil.copy(samples / "log.ifn", work)
    for example in ["author", "notebook"]:
        if example == "notebook":
            (work / "books").mkdir()
            for source in (
                work / "edited.ifn",
                work / "guide.ihf",
                samples / "compiled.ihf",
            ):
                shutil.copy(source, work / "books")
        project = root / "examples" / example
        shutil.copy(project / "policy.json", work)
        subprocess.run(
            [
                "shiki",
                "run",
                project,
                "--frontend",
                "stage0",
                "--target",
                "native",
                "--policy",
                "policy.json",
            ],
            cwd=work,
            check=True,
        )
    assert (work / "guide.ihf").read_bytes() == (samples / "guide.ihf").read_bytes()
    assert (work / "edited.ifn").read_bytes() == (
        samples / "log.ifn"
    ).read_bytes().replace(b"Reading: 12", b"Reading: 25")
    print("IFN and IHF OK")

with tempfile.TemporaryDirectory() as path:
    work = Path(path)
    for name in ("current.ibw", "check.ipf", "bench.ipf", "session.pxp"):
        shutil.copy(root / "docs" / "samples" / name, work)
    project = root / "examples/runtime"
    shutil.copy(root / "docs/samples/policy.json", work)
    for target in ("interpreter", "native", "wasm"):
        output = subprocess.check_output(
            [
                "shiki",
                "run",
                project,
                "--frontend",
                "stage0",
                "--target",
                target,
                "--policy",
                "policy.json",
            ],
            cwd=work,
            text=True,
        )
        assert "shikigor sample OK" in output and "Gain" in output, output
        print("Igor-free runtime", target, "OK")
