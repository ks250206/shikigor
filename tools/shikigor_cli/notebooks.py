"""Structural reader for the indexed IFN/IHF paragraph store."""

import struct
from html import escape


def book(raw, legacy="mac_roman"):
    if len(raw) < 602:
        raise ValueError("short notebook header")
    e = "<" if raw[0] else ">"

    def read(pos, fmt="I"):
        return struct.unpack_from(e + fmt, raw, pos)[0]

    v = read(0, "H")
    if v not in (1, 2):
        raise ValueError("unsupported notebook version")
    enc = "utf-8" if v == 2 else legacy
    index, size, styles, width, pos, length = struct.unpack_from(e + "6I", raw, 422)
    if (
        pos < 602
        or pos + length != index
        or index + size != styles
        or styles + width > len(raw)
        or width % 122
        or size % 4
    ):
        raise ValueError("invalid notebook directory")
    rulers = {
        read(i, "H"): raw[i + 2 : i + 34].split(b"\0")[0].decode(enc)
        for i in range(styles, styles + width, 122)
    }
    paragraphs = []
    topics = []
    for i in range(index, styles, 4):
        entry = read(i)
        if pos + 6 > index or entry & 0xFFFFFFF != pos:
            raise ValueError("invalid paragraph offset")
        n, extra, flags = struct.unpack_from(e + "3H", raw, pos)
        attrs = pos + 6 + n + n % 2
        if extra % 18 or attrs + extra > index:
            raise ValueError("invalid paragraph length")
        ruler = (flags & 16383) >> 2
        style = rulers.get(ruler, "")
        text = raw[pos + 6 : pos + 6 + n].decode(enc)
        runs = list(struct.iter_unpack(e + "9H", raw[attrs : attrs + extra]))
        if (
            style.lower().startswith("subtopic")
            or style.lower() in ("topic", "operation", "function")
            or text.startswith("•")
        ):
            topics.append(len(paragraphs))
        paragraphs.append(
            {
                "offset": pos,
                "length": n,
                "index_flags": entry >> 28,
                "flags": flags,
                "ruler": ruler,
                "style": style,
                "text": text,
                "runs": runs,
            }
        )
        pos = attrs + extra
    if pos != index:
        raise ValueError("unindexed paragraph data")
    return {
        "version": v,
        "encoding": enc,
        "rulers": rulers,
        "topics": topics,
        "paragraphs": paragraphs,
    }


def replace(raw, legacy, index, value, fixed=False):
    """Match notebook.edit, keeping all unmodified objects in the byte image."""
    doc = book(raw, legacy)
    paragraphs = doc["paragraphs"]
    if not 0 <= index < len(paragraphs):
        raise ValueError("unknown paragraph")
    p = paragraphs[index]
    e = "<" if raw[0] else ">"

    def get(at):
        return struct.unpack_from(e + "I", raw, at)[0]

    head = bytearray(raw[:602])

    def put(at, n):
        struct.pack_into(e + "I", head, at, n)

    start = p["offset"]
    old = raw[start + 6 : start + 6 + p["length"]]
    value = value.replace("\r\n", "\r").replace("\n", "\r")
    if old.endswith(b"\r") and not value.endswith("\r"):
        value += "\r"
    data = value.encode(doc["encoding"])
    if old == data:
        return raw
    if b"\0" in data or len(data) > 16777216:
        raise ValueError("invalid notebook text")

    def boundary(at):
        while doc["version"] == 2 and 0 < at < len(data) and 128 <= data[at] < 192:
            at -= 1
        return at

    if fixed:
        if len(data) != len(old):
            raise ValueError("paragraph size changed")
        for a, b in zip(old, data):
            if a != b and (
                min(a, b) < 32
                or (doc["version"] == 2 and (128 <= a < 192) != (128 <= b < 192))
            ):
                raise ValueError("control character or UTF-8 boundary changed")
        return raw[: start + 6] + data + raw[start + 6 + len(old) :]
    prefix = 0
    while prefix < min(len(old), len(data)) and old[prefix] == data[prefix]:
        prefix += 1
    prefix = boundary(prefix)
    suffix = 0
    while (
        prefix + suffix < min(len(old), len(data))
        and old[-suffix - 1] == data[-suffix - 1]
    ):
        suffix += 1
    while suffix and boundary(len(data) - suffix) != len(data) - suffix:
        suffix -= 1
    if any(
        x < 32 and x not in (9, 13)
        for arr in [old, data]
        for x in arr[prefix : len(arr) - suffix]
    ):
        raise ValueError("cannot change an object marker")
    mapped = []
    for at, *fields in p["runs"]:
        if at > len(old):
            raise ValueError("invalid format run")
        if at > prefix:
            if at >= len(old) - suffix:
                at += len(data) - len(old)
            else:
                at = prefix + (at - prefix) * (len(data) - prefix - suffix) // (
                    len(old) - prefix - suffix
                )
        mapped.append((boundary(at), fields))
    ends = [i + 1 for i, x in enumerate(data) if x == 13]
    if not data.endswith(b"\r") or not old.endswith(b"\r"):
        ends.append(len(data))
    if len(ends) > 65535 or len(ends) > 1 and p["index_flags"]:
        raise ValueError("cannot split an anchored paragraph")
    ix, styles = get(422), get(430)
    end = paragraphs[index + 1]["offset"] if index + 1 < len(paragraphs) else ix
    chunk = bytearray()
    offsets = bytearray(raw[ix : ix + 4 * index])
    pos = run = 0
    for j, stop in enumerate(ends):
        n = stop - pos
        if n > 65535:
            raise ValueError("paragraph exceeds 65535 bytes")
        attrs = {}
        if j and run:
            attrs[0] = mapped[run - 1][1]
        while run < len(mapped) and (mapped[run][0] < stop or j == len(ends) - 1):
            at, fields = mapped[run]
            if not pos <= at <= stop:
                raise ValueError("invalid format offset")
            attrs[at - pos] = fields
            run += 1
        if len(attrs) * 18 > 65535:
            raise ValueError("too many format runs")
        offsets.extend(
            struct.pack(e + "I", (p["index_flags"] << 28) + start + len(chunk))
        )
        chunk.extend(struct.pack(e + "3H", n, 18 * len(attrs), p["flags"]))
        chunk.extend(data[pos:stop])
        if n % 2:
            chunk.append(0)
        for at, fields in attrs.items():
            chunk.extend(struct.pack(e + "9H", at, *fields))
        pos = stop
    delta = len(chunk) - (end - start)
    shift = delta + (len(ends) - 1) * 4
    if ix + delta >= 1 << 28:
        raise ValueError("notebook offset overflow")
    cache, size = get(530), get(534)
    if size and (cache < styles + get(434) or cache + size > len(raw)):
        raise ValueError("bad help index")
    for at in (430, 446, 458, 466, 474, 482, 490, 498, 506, 514, 522, 538, 546, 554):
        addr = get(at)
        if not addr:
            continue
        if not styles <= addr <= len(raw) or cache < addr < cache + size:
            raise ValueError("invalid notebook section")
        put(at, addr + shift - (size if addr >= cache + size else 0))
    put(530, 0)
    put(534, 0)
    put(422, ix + delta)
    put(442, ix + delta - get(438))
    count = len(paragraphs) + len(ends) - 1
    put(426, 4 * count)
    if len(ends) > 1:
        put(22, count)
    if len(old) != len(data) or len(ends) > 1:
        head[146:194] = bytes(48)
    for i in range(index + 1, len(paragraphs)):
        offsets.extend(struct.pack(e + "I", get(ix + 4 * i) + delta))
    tail = raw[styles:cache] + raw[cache + size :] if size else raw[styles:]
    out = bytes(head) + raw[602:start] + chunk + raw[end:ix] + offsets + tail
    book(out, legacy)
    return out


def view(doc):
    topics = set(doc["topics"])
    toc = []
    parts = []
    for i, p in enumerate(doc["paragraphs"]):
        text = escape(p["text"].rstrip("\r"))
        style = escape(p["style"])
        tag = "p"
        if i in topics:
            tag = "h3" if style.lower().startswith("subtopic") else "h2"
            toc.append(f'<li><a href="#p{i}">{text}</a></li>')
        elif "code" in style.lower():
            tag = "pre"
        parts.append(f'<{tag} id="p{i}" title="{style}">{text}</{tag}>')
    return "<nav><ol>" + "".join(toc) + "</ol></nav>" + "".join(parts)
