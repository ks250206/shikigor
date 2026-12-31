"""Run on Unix with /usr/bin/time -v for whole-process RSS measurements."""

import sys
import tempfile
import time
from pathlib import Path
import resource
import numpy as np
from shikigor_cli.binary import write_wave, header, array

n = int(sys.argv[1]) if len(sys.argv) > 1 else 16_777_216
with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "wave.ibw"
    start = time.perf_counter()
    write_wave(path, np.broadcast_to(np.array(3.0), (n,)))
    written = time.perf_counter()
    meta = header(path)
    indexed = time.perf_counter()
    values = array(path, meta)[-1024:].copy()
    end = time.perf_counter()
    assert np.all(values == 3.0)
    print(
        f"{n:,} float64 samples, write {written - start:.4f} s, header {(indexed - written) * 1000:.3f} ms, last 1024 {(end - indexed) * 1000:.3f} ms, peak RSS {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss} (KiB Linux / bytes macOS)"
    )
