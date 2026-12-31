"""Generate a reproducible synthetic experiment for the interactive guide."""

import tempfile
import struct
from pathlib import Path
import numpy as np
from shikigor_cli.binary import write_wave


def record(tag, data=b""):
    return struct.pack("<HHI", tag, 0, len(data)) + data


def demo():
    with tempfile.TemporaryDirectory() as t:
        folder = Path(t)
        x, y = np.mgrid[-2:2:48j, -2:2:40j]
        z = np.stack(
            [
                np.sin(3 * x + i * 0.6)
                * np.cos(2 * y)
                * np.exp(-0.38 * (x * x + y * y))
                for i in range(6)
            ],
            axis=2,
        )
        u = np.linspace(0, 12, 256)
        out = record(9, b"Measurements".ljust(32, b"\0"))
        for name, a in [
            ("transient", np.exp(-u * 0.18) * np.sin(5 * u)),
            ("field", z[:, :, 0]),
            ("volume", z),
        ]:
            write_wave(folder / name, a.astype("f4"), name)
            out += record(3, (folder / name).read_bytes())
        return out + record(10)


if __name__ == "__main__":
    Path("docs/samples/lab.pxp").write_bytes(demo())
