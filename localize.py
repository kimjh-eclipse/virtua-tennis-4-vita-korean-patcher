"""Apply Korean strings and render Hangul glyphs into the Vita font bank."""

import hashlib
import mmap
import re
import struct
from collections import Counter, defaultdict
from io import BytesIO

from PIL import Image, ImageDraw, ImageFont

from formats import decode, entries, entry, inline, read, refwrite, sto, var

APP = "MIDDLE/Text/ENG/"
FONT = "MIDDLE/Font/NewRodin_EFIGS.sfo"
OFFSETS = struct.Struct(">III")
GLYPH = struct.Struct(">HHBBBBBBH")
FORMAT = struct.Struct(">4I")
CONTROL = re.compile(rb"%[1-9][0-9]*|%[dsfn]|[$](?!n)[A-Za-z0-9]")
HANGUL = re.compile("[가-힣]")


def text_slots(root, permissive=False):
    result = {}
    for group, attrs, ks in root[2][0][2]:
        if group != b"G" and (not (permissive and group == b"<BAD_REF_94>")):
            continue
        g = dict(attrs).get(b"v")
        if not g:
            continue
        rows = []
        for tag, attrs, parts in ks:
            if tag != b"K":
                continue
            v = dict(attrs).get(b"v")
            for child, attr, _ in parts:
                if child == b"L":
                    for index, (k, s) in enumerate(attr):
                        if k == b"v":
                            rows.append((v, s, attr, index))
        result[g] = rows
    return result


def slots_common(root):
    for tag, attrs, children in root[2][0][2]:
        for ctag, pairs, _ in children:
            if ctag == b"D":
                for i, (k, s) in enumerate(pairs):
                    if k == b"v":
                        yield (pairs, i, s)


def has_korean(s):
    return bool(HANGUL.search(s.decode("utf-8", "ignore")))


def valid(en, ko):
    if not has_korean(ko) or Counter(CONTROL.findall(en)) != Counter(
        CONTROL.findall(ko)
    ):
        return False
    for term in (b"Kinect", b"Windows", b"Xbox", b"PlayStation", b"Nintendo", b"Wii"):
        if term in ko and term not in en:
            return False
    return True


def encode_sto(tree):
    seen = Counter()

    def collect(x):
        tag, attrs, children = x
        seen[tag] += 1
        for k, v in attrs:
            seen[k] += 1
            seen[v] += 1
        for child in children:
            collect(child)

    collect(tree)
    d = bytearray()
    offsets = {}
    for s, count in seen.items():
        if not s or count > 1:
            offsets[s] = len(d)
            d.extend(s + b"\x00")
    body = bytearray()
    attrs_n = nodes_n = inline_n = 0

    def symbol(s):
        nonlocal inline_n
        if s in offsets:
            body.extend(refwrite(offsets[s]))
        else:
            inline_n += len(s) + 1
            body.extend(inline(s))

    def walk(x):
        nonlocal attrs_n, nodes_n
        tag, attrs, children = x
        nodes_n += 1
        attrs_n += len(attrs)
        symbol(tag)
        body.extend(var(len(attrs)))
        for k, v in attrs:
            symbol(k)
            symbol(v)
        body.extend(var(len(children)))
        for child in children:
            walk(child)

    walk(tree)
    final = b"XML2" + FORMAT.pack(attrs_n, nodes_n, len(d), inline_n) + d + body
    assert sto(final) == tree
    return final


def literal_apz(b):
    packed = b"".join(
        (
            bytes([len(b[i : i + 128]) - 1]) + b[i : i + 128]
            for i in range(0, len(b), 128)
        )
    )
    final = struct.pack(">II", len(b), len(packed)) + packed
    assert decode(final) == b
    return final


def translation_data(m, es, z):
    tables = {}
    candidates = {}
    memory = defaultdict(Counter)
    for k, e in es.items():
        if (
            not k.startswith(APP)
            or not k.endswith(".sto")
            or k.endswith("TEMPLATE.sto")
        ):
            continue
        a = sto(decode(entry(m, e)))
        tables[k] = a
        apz = next(
            (n for n in z.namelist() if n.endswith("_" + k[-7:-4] + ".apz")), None
        )
        if apz is None:
            continue
        b = sto(decode(z.read(apz)), True)
        local = text_slots(a)
        pc = text_slots(b, True)
        for group, rows in local.items():
            others = pc.get(group, [])
            if not others:
                continue
            keyed = {
                v: s
                for v, s, _, _ in others
                if v is not None and (not v.startswith(b"<BAD_REF_"))
            }
            aligned = (
                len(rows) == len(others)
                and sum((v == u for (v, *_), (u, *__) in zip(rows, others)))
                >= len(rows) * 0.65
            )
            for pos, (version, old, attrs, i) in enumerate(rows):
                ko = keyed.get(version, b"")
                if not ko and aligned:
                    u, s, *_ = others[pos]
                    if u is not None and u.startswith(b"<BAD_REF_"):
                        ko = s
                if valid(old, ko):
                    candidates[k, group, version] = ko
                    memory[old][ko] += 1
    return (tables, candidates, memory)


def build_text(m, es, z, translations):
    tables, candidates, memory = translation_data(m, es, z)
    changes = {}
    characters = set()
    for name, tree in tables.items():
        changed = 0
        if name.endswith("TR_COMMON.sto"):
            rows = ((b"", b"", s, a, i) for a, i, s in slots_common(tree))
        else:
            rows = ((group, *row) for group, r in text_slots(tree).items() for row in r)
        for group, version, old, attrs, i in rows:
            characters.update(HANGUL.findall(old.decode("utf-8", "ignore")))
            prior = memory[old].most_common(2)
            common = (
                prior[0][0]
                if prior and (len(prior) == 1 or prior[0][1] > prior[1][1])
                else None
            )
            ko = translations.get(hashlib.sha256(old.strip()).hexdigest())
            if ko is None and name.endswith("TR_MNU.sto"):
                ko = common
            if ko is None:
                ko = (
                    candidates.get((name, group, version))
                    if not name.endswith("TR_MNU.sto")
                    else None
                )
            ko = ko or common
            if ko and valid(old, ko):
                attrs[i] = (b"v", ko)
                characters.update((c for c in ko.decode() if "가" <= c <= "힣"))
                changed += 1
        if changed:
            changes[name] = literal_apz(encode_sto(tree))
    return (changes, characters)


def load_font_bank(raw):
    sheets, exponent, nfonts = raw[:3]
    pos = 3
    faces = []
    pages = []
    for i in range(nfonts):
        end = pos + 1 + raw[pos]
        name = raw[pos:end]
        params = raw[end : end + 3]
        count, last = struct.unpack_from(">HH", raw, end + 3)
        start = end + 7
        fallback = raw[start : start + 10]
        glyphs = []
        for j in range(count - 1):
            point = start + 10 + j * 12
            code = struct.unpack_from(">H", raw, point)[0]
            glyphs.append(
                GLYPH.unpack(raw[point + 2 : point + 12] + struct.pack(">H", code))
            )
        faces.append((name, params, last, glyphs, fallback))
        pos = start + 10 + 12 * (count - 1)
    for _ in range(sheets):
        length = struct.unpack_from(">I", raw, pos)[0]
        pos += 4
        sgt = raw[pos : pos + length]
        pos += length
        assert sgt[:4] == b"SGT "
        w, h = struct.unpack_from(">HH", sgt, 4)
        pixel_count = w * h
        if sgt[12]:
            pixels = decode(struct.pack(">I", pixel_count // 2) + sgt[13:])
        else:
            pixels = sgt[13:]
        assert len(pixels) * 2 == pixel_count
        grayscale = bytes((k for b in pixels for k in ((b >> 4) * 17, (b & 15) * 17)))
        pages.append(Image.frombytes("L", (w, h), grayscale))
    assert pos == len(raw)
    return (faces, pages)


def build_font(original, ttf, chars):
    faces, old_pages = load_font_bank(decode(original))
    size = 2048
    atlas = Image.new("L", (size, size))
    atlases = [atlas]
    prior = {}
    x = y = line = 0
    for page, img in enumerate(old_pages):
        atlas.paste(img, (x, 0))
        prior[page] = x
        x += img.width
        line = max(line, img.height)
    output = bytearray([1, 11, len(faces)])
    for name, p, last, old_glyphs, fallback in faces:
        fontsize = p[2]
        font = ImageFont.truetype(BytesIO(ttf), size=fontsize + 1)
        font.set_variation_by_name("SemiBold" if b"_EB_" in name else "Medium")
        mapping = {}
        for (
            ox,
            oy,
            old_page,
            w,
            h,
            bearing_x,
            bearing_y,
            advance,
            codepoint,
        ) in old_glyphs:
            mapping[codepoint] = (
                ox + prior[old_page],
                oy,
                0,
                w,
                h,
                bearing_x,
                bearing_y,
                advance,
                codepoint,
            )
        for char in sorted(chars):
            left, top, right, bottom = font.getbbox(char, anchor="ls")
            w = right - left
            h = bottom - top
            if x + w + 2 > size:
                x = 0
                y += line + 2
                line = 0
            if y + h + 2 > size:
                atlas = Image.new("L", (size, size))
                atlases.append(atlas)
                x = y = line = 0
            tile = Image.new("L", (w, h))
            ImageDraw.Draw(tile).text(
                (-left, -top), char, fill=255, font=font, anchor="ls"
            )
            atlas.paste(tile, (x, y))
            mapping[ord(char)] = (
                x,
                y,
                len(atlases) - 1,
                w,
                h,
                max(0, left),
                max(0, -top),
                round(font.getlength(char)),
                ord(char),
            )
            x += w + 2
            line = max(line, h)
        output.extend(name + p + struct.pack(">HH", len(mapping) + 1, last))
        fb = bytearray(fallback)
        ox, oy, op = struct.unpack_from(">HHB", fb)
        struct.pack_into(">HHB", fb, 0, ox + prior[op], oy, 0)
        output.extend(fb)
        for code, record in sorted(mapping.items()):
            data = GLYPH.pack(*record)
            output.extend(data[-2:] + data[:-2])
    output[0] = len(atlases)
    for atlas in atlases:
        stride = atlas.tobytes()
        sgt = b"SGT " + struct.pack(">HH", size, size) + b"\x01\x02\x00\x00\x00"
        sgt += bytes((a & 240 | b >> 4 for a, b in zip(stride[::2], stride[1::2])))
        output.extend(struct.pack(">I", len(sgt)) + sgt)
    parsed, _ = load_font_bank(output)
    assert all(
        (
            {ord(c) for c in chars} <= {d[-1] for d in glyphs}
            for _, _, _, glyphs, _ in parsed
        )
    )
    return literal_apz(output)


def rebuild(source, target, reference, translations):
    with source.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m:
        toc_pos = struct.unpack_from(">I", m, len(m) - 4)[0]
        toc = bytearray(read(m, toc_pos))
        es = entries(m)
        content, chars = build_text(m, es, reference, translations)
        content[FONT] = build_font(
            entry(m, es[FONT]),
            reference.read("PatchData/runtime/VT4_KoreanFont.ttf"),
            chars,
        )
        with target.open("xb") as out:
            remaining = toc_pos
            while remaining:
                chunk = f.read(min(16 * 1024 * 1024, remaining))
                if not chunk:
                    raise IOError("Unexpected end of archive")
                out.write(chunk)
                remaining -= len(chunk)
            for name, b in content.items():
                old_off, old_len, old_raw = es[name]
                record = OFFSETS.pack(old_off, old_len, old_raw)
                anchor = record + b"\x00" + name.encode() + b"\x00"
                idx = toc.index(anchor)
                OFFSETS.pack_into(toc, idx, out.tell(), len(b), len(b))
                out.write(b)
            after = out.tell()
            out.write(literal_apz(toc))
            out.write(struct.pack(">I", after))
    with target.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m:
        patched = entries(m)
        assert set(patched) == set(es)
        assert all((entry(m, patched[name]) == blob for name, blob in content.items()))
