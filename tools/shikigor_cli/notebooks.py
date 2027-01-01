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


def replace(raw, legacy, index, value):
    doc = book(raw, legacy)
    if not 0 <= index < len(doc["paragraphs"]):
        raise ValueError("unknown paragraph")
    p = doc["paragraphs"][index]
    start = p["offset"] + 6
    end = start + p["length"]
    data = (value + ("\r" if p["text"].endswith("\r") else "")).encode(doc["encoding"])
    if len(data) != p["length"]:
        raise ValueError("paragraph size changed")
    for a, b in zip(raw[start:end], data):
        if a != b and (
            min(a, b) < 32
            or (doc["version"] == 2 and (128 <= a < 192) != (128 <= b < 192))
        ):
            raise ValueError("control character or UTF-8 boundary changed")
    return raw[:start] + data + raw[end:]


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
