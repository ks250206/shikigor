"""Optional regression suite. Supply an extracted Igor folder of your own."""

import filecmp
import gc
import sys
import tempfile
from collections import Counter
from pathlib import Path

from shikigor_cli.binary import header, pack, unpack
from shikigor_cli.notebooks import book

counts = Counter()
for path in Path(sys.argv[1]).rglob("*"):
    ext = path.suffix.lower()
    if not path.is_file() or ext not in (".ibw", ".pxp", ".ifn", ".ihf"):
        continue
    if ext == ".ibw":
        header(path, "latin1")
    elif ext == ".pxp":
        if "--render" in sys.argv[2:]:
            from shikigor_cli.render import experiment

            _, wins = experiment(path, "latin1")
            for win in wins:
                counts[(win["kind"], win["rendered"])] += 1
            gc.collect()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            unpack(path, root / "parts", "latin1")
            pack(root / "parts", root / "copy.pxp", "latin1")
            assert filecmp.cmp(path, root / "copy.pxp", shallow=False), path
    else:
        doc = book(path.read_bytes())
        counts["paragraphs"] += len(doc["paragraphs"])
        counts["runs"] += sum(len(p["runs"]) for p in doc["paragraphs"])
    counts[ext] += 1
if not counts:
    raise ValueError("No Igor documents found")
print(counts)
