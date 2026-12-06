"""Sega LZSS archives and XML2 text tables used by the Vita edition."""

import collections
import struct


def decode(b):
    n, c = struct.unpack_from(">II", b)
    assert c == len(b) - 8
    o = bytearray()
    i = 8
    while i < len(b):
        x = b[i]
        i += 1
        if x < 128:
            o.extend(b[i : i + x + 1])
            i += x + 1
        else:
            d = (x >> 4 & 7) * 256 + b[i] + 1
            k = (x & 15) + 3
            i += 1
            assert d <= len(o)
            if d >= k:
                o.extend(o[len(o) - d : len(o) - d + k])
            else:
                for _ in range(k):
                    o.append(o[-d])
    assert len(o) == n, (len(o), n)
    return bytes(o)


def read(m, offset):
    n, c = struct.unpack_from(">II", m, offset)
    return decode(m[offset : offset + c + 8])


def entries(m):
    t = read(m, struct.unpack_from(">I", m, len(m) - 4)[0])
    n = struct.unpack_from(">I", t)[0]
    p = 4
    es = {}
    for i in range(n):
        off, sz, raw = struct.unpack_from(">III", t, p)
        nul = t.index(0, p + 13)
        name = t[p + 13 : nul].decode("ascii")
        es[name] = (off, sz, raw)
        p = nul + 1
    assert p == len(t)
    return es


def entry(m, e):
    off, sz, raw = e
    b = m[off : off + (sz & 2147483647)]
    return decode(b) if sz >> 31 else b


def var(value):
    result = bytearray()
    while value >= 128:
        result.append(128 | value & 127)
        value >>= 7
    result.append(value)
    return bytes(result)


def refwrite(value):
    return bytes([value]) if value < 64 else bytes([64 | value & 63]) + var(value >> 6)


def inline(value):
    length = len(value) + 1
    if length < 64:
        return bytes([0x80 | length]) + value
    return bytes([0xC0 | (length & 63)]) + var(length >> 6) + value


def sto(blob, permissive=False):
    hdr = struct.unpack_from(">4I", blob, 4)
    n = hdr[2]
    d = blob[20 : 20 + n]
    p = 20 + n
    counts = collections.Counter()

    def integer():
        nonlocal p
        v = shift = 0
        while True:
            x = blob[p]
            p += 1
            v |= (x & 127) << shift
            shift += 7
            if x < 128:
                return v

    def string():
        nonlocal p
        x = blob[p]
        p += 1
        n = x & 63
        if x & 64:
            n |= integer() << 6
        if x & 128:
            if n == 134217727:
                return b""
            if n > len(blob) - p + 1:
                raise ValueError((hex(p), x, n, blob[p - 12 : p + 30]))
            s = blob[p : p + n - 1]
            p += n - 1
            counts["inline_num"] += 1
            counts["inline_bytes"] += n
        else:
            nul = b"\x00"
            assert permissive or (n < len(d) and (n == 0 or d[n - 1 : n] == nul)), (
                hex(p),
                x,
                n,
                d[n - 3 : n + 30],
                blob[p - 12 : p + 30],
            )
            s = (
                d[n : d.index(nul, n)]
                if n < len(d) and (n == 0 or d[n - 1 : n] == nul)
                else b"<BAD_REF_" + str(n).encode() + b">"
            )
            counts["ref_count"] += 1
            counts["ref_bytes"] += len(s) + 1
        return s

    def node():
        tag = string()
        num = integer()
        counts["nodes"] += 1
        counts["attrs"] += num
        assert num < 20, (hex(p), num)
        attrs = [(string(), string()) for _ in range(num)]
        children = integer()
        assert children < 20000, (hex(p), children)
        return (tag, attrs, [node() for _ in range(children)])

    root = node()
    assert p == len(blob), (p, len(blob))
    if (counts["attrs"], counts["nodes"], counts["inline_bytes"]) != (
        hdr[0],
        hdr[1],
        hdr[3],
    ):
        if not permissive:
            raise ValueError("XML2 allocation metadata does not match its contents")
    return root
