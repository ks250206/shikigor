"""Array exchange. Dispatch ITX to the same Shiki implementation used by Pages."""

import json
import shutil
import subprocess
import sysconfig
import tempfile
from pathlib import Path

import numpy as np

from .binary import array, header, write_wave


def shiki(source, dest):
    root = Path(__file__).resolve().parents[2]
    if not (root / "src/ibw.shiki").exists():
        root = Path(sysconfig.get_path("data")) / "share/shikigor"
    if not shutil.which("shiki"):
        raise ValueError("ITX conversion requires Shiki 0.14.3 on PATH")
    with tempfile.TemporaryDirectory() as t:
        work = Path(t)
        (work / "src").mkdir()
        (work / "shiki.toml").write_text(
            '[package]\nname="exchange"\nversion="0.2.0"\nedition="2026"\n[dependencies]\nshikigor={path='
            + json.dumps(root.as_posix())
            + "}\n"
        )
        (work / "policy.json").write_text(
            '{"files":{"root":".","allow":["read","create"]}}'
        )
        code = """import shikigor.ibw as b
import shikigor.itx as t
async fn main() -> Result[Unit,String] effects { Async, FileSystem } {
"""
        if source.suffix.lower() == ".itx":
            code += '  let xs = (await t.load("input"))?\n  if xs.len() != 1 { return Err("expected a single wave") }\n  await b.save("output",xs[0])\n'
        else:
            code += '  let x = (await b.load("input"))?\n  await t.save("output",[x])\n'
        (work / "src/main.shiki").write_text(code + "}\n")
        shutil.copyfile(source, work / "input")
        subprocess.run(
            ["shiki", "run", ".", "--frontend", "stage0", "--policy", "policy.json"],
            cwd=work,
            check=True,
        )
        with dest.open("xb") as f, (work / "output").open("rb") as inp:
            shutil.copyfileobj(inp, f)


def load(path, key="wave", encoding="utf-8"):
    ext = path.suffix.lower()
    if ext == ".ibw":
        return array(path, header(path, encoding))
    if ext == ".npy":
        return np.load(path, mmap_mode="r", allow_pickle=False)
    if ext in (".csv", ".tsv"):
        return np.loadtxt(path, delimiter="," if ext == ".csv" else "\t", ndmin=1)
    if ext in (".h5", ".hdf5"):
        import h5py

        with h5py.File(path, "r") as f:
            return f[key][...]
    if ext == ".nc":
        import netCDF4

        with netCDF4.Dataset(path, "r") as f:
            values = f.variables[key][:]
            if np.ma.is_masked(values):
                raise ValueError("fill missing values first")
            return np.asarray(values)
    raise ValueError("unsupported input format")


def save(dest, a, key):
    ext = dest.suffix.lower()
    if ext == ".ibw":
        write_wave(dest, a, key)
    elif ext == ".npy":
        with dest.open("xb") as f:
            np.save(f, a, allow_pickle=False)
    elif ext in (".csv", ".tsv"):
        if a.ndim > 2 or np.iscomplexobj(a):
            raise ValueError("CSV requires 1D or 2D real values")
        with dest.open("x") as f:
            np.savetxt(
                f,
                a,
                delimiter="," if ext == ".csv" else "\t",
                fmt="%d" if a.dtype.kind in "iu" else "%.17g",
            )
    elif ext in (".h5", ".hdf5"):
        import h5py

        with h5py.File(dest, "x") as f:
            f.create_dataset(key, data=a)
    elif ext == ".nc":
        import netCDF4

        if a.dtype.kind not in "iuf":
            raise ValueError("NetCDF requires real values")
        with netCDF4.Dataset(dest, "w", clobber=False) as f:
            dims = []
            for i, size in enumerate(a.shape):
                dims.append("dim" + str(i))
                f.createDimension(dims[-1], size)
            f.createVariable(
                key, a.dtype.newbyteorder("="), tuple(dims), fill_value=False
            )[:] = a
    else:
        raise ValueError("unsupported output format")


def convert(src, dst, key, encoding):
    if dst.exists():
        raise FileExistsError(dst)
    a, b = src.suffix.lower(), dst.suffix.lower()
    if a == b == ".ibw":
        header(src, encoding)
        with src.open("rb") as i, dst.open("xb") as o:
            shutil.copyfileobj(i, o)
    elif {a, b} == {".itx", ".ibw"}:
        shiki(src, dst)
    elif a == ".itx" or b == ".itx":
        with tempfile.TemporaryDirectory() as folder:
            mid = Path(folder) / "temp.ibw"
            convert(src, mid, key, encoding)
            convert(mid, dst, key, encoding)
    else:
        save(dst, load(src, key, encoding), key)


def plot(dest, a, layer):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    if dest.suffix.lower() not in (".svg", ".png", ".pdf"):
        raise ValueError("use PNG, SVG or PDF")
    if np.iscomplexobj(a):
        a = np.abs(a)
    if a.ndim == 4:
        a = a[:, :, :, 0]
    if a.ndim == 3:
        a = a[:, :, layer]
    fig, ax = plt.subplots(figsize=(8, 4.5), layout="constrained")
    if a.ndim == 1:
        ax.plot(a, color="#00796b")
    elif a.ndim == 2:
        fig.colorbar(ax.imshow(a, aspect="auto", origin="lower"), ax=ax)
    else:
        raise ValueError("expected rank 1 to 4")
    with dest.open("xb") as f:
        fig.savefig(f, format=dest.suffix[1:])
    plt.close(fig)
