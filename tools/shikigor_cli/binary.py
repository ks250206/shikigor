"""Read bounded IBW headers and index packed records without reading samples."""

import math
import struct
from dataclasses import dataclass
from pathlib import Path

import numpy as np

TYPES = {
    2: "f4",
    4: "f8",
    8: "i1",
    16: "i2",
    32: "i4",
    72: "u1",
    80: "u2",
    96: "u4",
    128: "i8",
    192: "u8",
    3: "c8",
    5: "c16",
}
CODES = {v: k for k, v in TYPES.items()}


def exact(f, n):
    b = f.read(n)
    if len(b) != n:
        raise ValueError("unexpected EOF")
    return b


def info(f, offset, length, encoding="utf-8"):
    f.seek(offset)
    raw = exact(f, min(384, length))
    if len(raw) < 2:
        raise ValueError("missing version")
    e = ">" if raw[0] == 0 else "<"

    def num(at, fmt="I"):
        return struct.unpack_from(e + fmt, raw, at)[0]

    v = num(0, "H")
    h = {1: 8, 2: 16, 3: 20, 5: 64, 7: 64}.get(v)
    if not h:
        raise ValueError(f"invalid IBW version {v}")
    old = v < 5
    span = h + 126 if old else 384
    if (
        len(raw) < span
        or sum(struct.unpack_from(e + str(span // 2) + "H", raw)) % 65536
    ):
        raise ValueError("IBW checksum or length")
    size = num(2 if old else 4)
    start = h + 110 if old else 384
    nbytes = size - (126 if old else 320)
    n = num(h + 42 if old else 76)
    kind = num(h if old else 80, "H")
    name = raw[h + 6 : h + 26] if old else raw[92:124]
    shape = [n] if old else list(struct.unpack_from(e + "4I", raw, 132))
    while len(shape) > 1 and shape[-1] == 0:
        shape.pop()
    if 0 in shape[1:] or math.prod(shape) != n or nbytes < 0:
        raise ValueError("IBW size / shape mismatch")
    sections = (
        [num(6) if v >= 2 else 0, num(10) if v == 3 else 0]
        if old
        else list(struct.unpack_from(e + "14I", raw, 8))
    )
    if h + size + sum(sections) > length:
        raise ValueError("truncated IBW")
    if v == 7 and sections[12]:
        if sections[12] > 255:
            raise ValueError("long name exceeds 255 bytes")
        f.seek(offset + h + size + sum(sections[:12]))
        name = exact(f, sections[12])
    deferred = v == 3 and nbytes == 0 and sections[1] > 0
    if kind == 0:
        if old or sections[11] != 4 * n:
            raise ValueError("invalid text index")
        f.seek(offset + h + size + sum(sections[:11]))
        prev = 0
        for i in range(0, n, 16384):
            block = np.frombuffer(exact(f, 4 * min(16384, n - i)), dtype=e + "u4")
            if block[0] < prev or np.any(block[1:] < block[:-1]):
                raise ValueError("invalid text offsets")
            prev = int(block[-1])
        if prev != nbytes:
            raise ValueError("text payload mismatch")
    else:
        base = kind & ~1
        if base not in TYPES or kind in [129, 193]:
            raise ValueError("unsupported wave type")
        if (
            not deferred
            and np.dtype(TYPES[base]).itemsize * (1 + (kind & 1)) * n != nbytes
        ):
            raise ValueError("wrong sample count")
    return {
        "version": v,
        "endian": e,
        "name": name.split(b"\0")[0].decode(encoding),
        "kind": kind,
        "shape": shape,
        "data_offset": offset + start,
        "nbytes": nbytes,
        "deferred": deferred,
        "step": [num(h + 48 if old else 148 + 8 * i, "d") for i in range(len(shape))],
        "origin": [num(h + 56 if old else 180 + 8 * i, "d") for i in range(len(shape))],
    }


def header(path, encoding="utf-8"):
    with path.open("rb") as f:
        return info(f, 0, path.stat().st_size, encoding)


def array(path, meta):
    if meta["kind"] not in TYPES or meta["deferred"]:
        raise ValueError(
            "numeric array required, use raw extraction for text, complex integers or deferred waves"
        )
    dtype = meta["endian"] + TYPES[meta["kind"]]
    if not meta["nbytes"]:
        return np.empty(meta["shape"], dtype)
    return np.memmap(
        path,
        dtype,
        mode="r",
        offset=meta["data_offset"],
        shape=tuple(meta["shape"]),
        order="F",
    )


def write_wave(path, a, name="wave"):
    """Stream column-major blocks, including non-contiguous and big-endian inputs."""
    key = a.dtype.str[1:]
    if (
        key not in CODES
        or not 1 <= a.ndim <= 4
        or a.nbytes > 2147483327
        or 0 in a.shape[1:]
    ):
        raise ValueError("unsupported array dtype or dimensions")
    name = name.encode()
    if not 1 <= len(name) <= 31 or b"\0" in name:
        raise ValueError("expected 1..31 byte name")
    b = bytearray(384)
    struct.pack_into("<HHi", b, 0, 5, 0, 320 + a.nbytes)
    struct.pack_into("<iH", b, 76, a.size, CODES[key])
    b[87:90] = bytes([1, 1, 1])
    b[294:296] = bytes([1, 1])
    struct.pack_into("<H", b, 90, 1)
    b[92 : 92 + len(name)] = name
    struct.pack_into("<" + "i" * a.ndim, b, 132, *a.shape)
    struct.pack_into("<4d", b, 148, 1, 1, 1, 1)
    struct.pack_into("<H", b, 2, -sum(struct.unpack("<192H", b)) % 65536)
    with path.open("xb") as f:
        f.write(b)
        for block in np.nditer(
            a,
            flags=["buffered", "external_loop", "zerosize_ok"],
            order="F",
            buffersize=65536,
        ):
            f.write(block.astype("<" + key, copy=False).tobytes())


@dataclass
class Record:
    index: int
    kind: int
    version: int
    superseded: bool
    offset: int
    length: int
    folders: tuple
    endian: str
    wave: dict | None = None
    error: str = ""


def records(path, encoding="utf-8", recover=False, endian=None):
    size = path.stat().st_size
    p = 0
    index = 0
    folders = []
    if not size:
        raise ValueError("empty archive")
    with path.open("rb") as f:
        while p < size:
            f.seek(p)
            if size - p < 8:
                if recover:
                    return
                raise ValueError("truncated header")
            head = exact(f, 8)
            if not endian:
                endian = ">" if head[0] in (0, 128) and head[1] != 0 else "<"
                if struct.unpack_from(endian + "I", head, 4)[0] > size - p - 8:
                    endian = ">" if endian == "<" else "<"
            tag, v, length = struct.unpack(endian + "HHi", head)
            if not 0 <= length <= size - p - 8:
                if recover:
                    return
                raise ValueError(f"invalid record length at {p}")
            kind = tag & 32767
            r = Record(
                index, kind, v, bool(tag & 32768), p + 8, length, tuple(folders), endian
            )
            if not r.superseded:
                try:
                    if kind == 3:
                        r.wave = info(f, r.offset, length, encoding)
                    if kind in (9, 101):
                        if length > 4096:
                            raise ValueError("folder too long")
                        b = exact(f, length)
                        if kind == 101:
                            if (
                                len(b) < 4
                                or int.from_bytes(
                                    b[:4], "little" if endian == "<" else "big"
                                )
                                != len(b) - 4
                            ):
                                raise ValueError("invalid long folder")
                            b = b[4:]
                        folders.append(b.split(b"\0")[0].decode(encoding))
                    if kind == 10:
                        if not folders:
                            raise ValueError("unmatched folder end")
                        folders.pop()
                except ValueError as ex:
                    if not recover:
                        raise
                    r.error = str(ex)
            yield r
            p += 8 + length
            index += 1
    if folders and not recover:
        raise ValueError("unclosed folder")


def copy_range(source, dest, offset, length):
    source.seek(offset)
    with dest.open("xb") as f:
        while length:
            chunk = exact(source, min(length, 1024 * 1024))
            f.write(chunk)
            length -= len(chunk)


def unpack(src, dst, encoding):
    """Save every record including obsolete, unknown and template records."""
    import json

    dst.mkdir()
    manifest = []
    with src.open("rb") as f:
        for r in records(src, encoding):
            f.seek(r.offset - 8)
            head = exact(f, 8)
            ext = "ibw" if r.wave else {4: "recreation", 5: "ipf"}.get(r.kind, "bin")
            name = f"{r.index:06}.{ext}"
            copy_range(f, dst / name, r.offset, r.length)
            manifest.append(
                {
                    "file": name,
                    "header": head.hex(),
                    "kind": r.kind,
                    "version": r.version,
                    "folders": r.folders,
                    "superseded": r.superseded,
                }
            )
    with (dst / "records.json").open("x") as out:
        json.dump({"endian": r.endian, "records": manifest}, out, indent=2)
    return {"records": len(manifest)}


def pack(src, dst, encoding):
    """Rebuild lengths from the edited payloads and keep all other header bits."""
    import json
    import shutil
    import tempfile

    manifest = json.loads((src / "records.json").read_text())
    endian = manifest["endian"]
    if endian not in ["<", ">"]:
        raise ValueError("invalid byte order")
    with tempfile.TemporaryDirectory(dir=dst.parent) as d:
        temp = Path(d) / "packed"
        with temp.open("xb") as out:
            for r in manifest["records"]:
                name = r["file"]
                if (
                    Path(name).name != name
                    or (src / name).is_symlink()
                    or not (src / name).is_file()
                ):
                    raise ValueError("invalid record path")
                size = (src / name).stat().st_size
                head = bytes.fromhex(r["header"])
                if len(head) != 8 or size > 2147483647:
                    raise ValueError("invalid record")
                out.write(head[:4] + struct.pack(endian + "I", size))
                with (src / name).open("rb") as f:
                    shutil.copyfileobj(f, out)
        count = sum(1 for _ in records(temp, encoding, endian=endian))
        with temp.open("rb") as f:
            copy_range(f, dst, 0, temp.stat().st_size)
    return {"records": count}
