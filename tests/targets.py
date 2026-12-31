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
