"""Lector de superficies Java 1.21.4 y comprobación de costuras."""

import gzip
import struct
import zlib

from verificar import chunks

ROAD = {
    "gray_concrete_powder",
    "gray_concrete",
    "cyan_terracotta",
    "black_concrete",
    "light_gray_concrete",
    "smooth_stone",
}


def decode(b, offsets=None):
    pos = 0

    def take(n):
        nonlocal pos
        if n < 0 or pos + n > len(b):
            raise ValueError("NBT truncado")
        pos += n
        return b[pos - n : pos]

    def num(n):
        return int.from_bytes(take(n), "big", signed=True)

    def string():
        return take(int.from_bytes(take(2), "big")).decode("utf8", "replace")

    def item(t):
        if t == 1:
            return num(1)
        if t in (2, 3, 4, 5, 6):
            return take((0, 1, 2, 4, 8, 4, 8)[t])
        if t in (7, 11, 12):
            data = take(num(4) * {7: 1, 11: 4, 12: 8}[t])
            if offsets is not None:
                offsets[id(data)] = pos - len(data)
            return data
        if t == 8:
            return string()
        if t == 9:
            k = num(1)
            return [item(k) for _ in range(num(4))]
        if t == 10:
            d = {}
            while k := num(1):
                key = string()
                d[key] = item(k)
            return d
        raise ValueError("Tipo NBT incorrecto")

    if take(3) != b"\x0a\0\0":
        raise ValueError("Cabecera NBT")
    return item(10)


def surface(raw, side):
    t = decode(raw)
    sec = {s["Y"]: s["block_states"] for s in t["sections"] if "block_states" in s}
    h = t["Heightmaps"]["WORLD_SURFACE"]

    def at(data, i, bits):
        w = 64 // bits
        return (struct.unpack_from(">Q", data, 8 * (i // w))[0] >> (bits * (i % w))) & (
            (1 << bits) - 1
        )

    result = []
    for j in range(16):
        i = {"N": j, "S": 240 + j, "W": 16 * j, "E": 16 * j + 15}[side]
        y = at(h, i, 12) - 2033
        st = sec[y // 16]
        pal = st["palette"]
        k = (
            0
            if len(pal) == 1
            else at(st["data"], y % 16 * 256 + i, max(4, (len(pal) - 1).bit_length()))
        )
        result.append((y, pal[k]["Name"].split(":")[-1]))
    return result


def edge(path, s):
    _, rx, rz, _ = path.name.split(".")
    out = []
    with path.open("rb") as f:
        hdr = f.read(4096)
        for j in range(32):
            i = {"N": j, "S": 992 + j, "W": 32 * j, "E": 32 * j + 31}[s]
            off = int.from_bytes(hdr[4 * i : 4 * i + 3], "big")
            if not off:
                out.extend([None] * 16)
                continue
            f.seek(off * 4096)
            size = int.from_bytes(f.read(4), "big")
            raw = {1: gzip.decompress, 2: zlib.decompress, 3: bytes}[f.read(1)[0]](
                f.read(size - 1)
            )
            verifypos(raw, int(rx) * 32 + i % 32, int(rz) * 32 + i // 32)
            out.extend(surface(raw, s))
    return out


def verifypos(raw, x, z):
    for k, v in [(b"xPos", x), (b"zPos", z)]:
        if b"\x03\x00\x04" + k + struct.pack(">i", v) not in raw:
            raise ValueError(("Coordenadas incorrectas", x, z))


GROUND = {
    "grass_block",
    "dirt",
    "coarse_dirt",
    "stone",
    "gravel",
    "sand",
    "snow_block",
    "podzol",
    "andesite",
    "granite",
    "diorite",
}


def review(p, regions, strict=False):
    _, sx, sz, _ = p.name.split(".")
    x, z = int(sx), int(sz)
    found = []
    for side, op, dx, dz in [
        ("N", "S", 0, -1),
        ("W", "E", -1, 0),
        ("S", "N", 0, 1),
        ("E", "W", 1, 0),
    ]:
        q = regions / f"r.{x + dx}.{z + dz}.mca"
        if not q.exists():
            continue
        if strict and side in ("W", "N"):
            continue
        a, b = edge(p, side), edge(q, op)
        reports = []
        length = 0
        run = 0
        sign = 0
        for i, (l, r) in enumerate(zip(a, b)):
            if l is None or r is None:
                if strict:
                    raise ValueError(f"Hueco en {p} {side}")
                length = run = sign = 0
                continue
            delta = abs(l[0] - r[0])
            length = length + 1 if delta > 2 else 0
            kind = (
                "agua"
                if l[1] == r[1] == "water"
                else "calzada"
                if l[1] in ROAD and r[1] in ROAD
                else ""
            )
            direction = (r[0] > l[0]) - (r[0] < l[0])
            ground = l[1] in GROUND and r[1] in GROUND
            if direction != sign:
                run = 0
            sign = direction
            run = run + 1 if direction and ground else 0
            if (
                kind == "agua"
                and delta
                or kind == "calzada"
                and delta > 1
                or length == 12
                or run == 24
                or (ground and delta >= 4)
            ):
                if ground:
                    kind = "terreno"
                X = x * 512 + (i if dz else 512 if dx > 0 else 0)
                Z = z * 512 + (i if dx else 512 if dz > 0 else 0)
                reports.append([kind or "desnivel prolongado", X, Z, delta])
        found.append([side, len(reports), reports])
    return found


def fill(old, new):
    # Conserva registro comprimido y fecha de cada chunk original.
    a = old.read_bytes()
    b = new.read_bytes()
    out = bytearray(8192)
    for i in range(0, 4096, 4):
        src = a if any(a[i : i + 4]) else b
        addr = int.from_bytes(src[i : i + 4], "big")
        start = 4096 * (addr >> 8)
        n = addr & 255
        if not n or start < 8192 or start + n * 4096 > len(src):
            raise ValueError("Sector inválido")
        out[i : i + 4] = ((len(out) // 4096) * 256 + n).to_bytes(4, "big")
        out[4096 + i : 4100 + i] = src[4096 + i : 4100 + i]
        out.extend(src[start : start + n * 4096])
    new.write_bytes(out)


def internal(old, new):
    """Uniones que pasan por dentro de una región parcial de la base Q."""
    with old.open("rb") as f:
        header = struct.unpack(">1024I", f.read(4096))
    results = []
    for x, z, b in chunks(new.parent.parent):
        i = (z % 32) * 32 + x % 32
        if not header[i]:
            continue
        for dx, dz, k, op in [
            (1, 0, "E", "W"),
            (-1, 0, "W", "E"),
            (0, 1, "S", "N"),
            (0, -1, "N", "S"),
        ]:
            if not (0 <= x % 32 + dx < 32 and 0 <= z % 32 + dz < 32):
                continue
            j = i + dx + 32 * dz
            if header[j]:
                continue
            with new.open("rb") as f:
                f.seek(j * 4)
                f.seek(int.from_bytes(f.read(3), "big") * 4096)
                size = int.from_bytes(f.read(4), "big")
                other = {1: gzip.decompress, 2: zlib.decompress, 3: bytes}[
                    f.read(1)[0]
                ](f.read(size - 1))
            verifypos(b, x, z)
            verifypos(other, x + dx, z + dz)
            for h, (a, c) in enumerate(zip(surface(b, k), surface(other, op))):
                delta = abs(a[0] - c[0])
                if delta > 1 and (
                    (a[1] in ROAD and c[1] in ROAD) or a[1] == c[1] == "water"
                ):
                    results.append(
                        [
                            "agua" if a[1] == "water" else "calzada",
                            16 * x + (h if dz else 16 if dx > 0 else 0),
                            16 * z + (h if dx else 16 if dz > 0 else 0),
                            delta,
                        ]
                    )
    return ["interior", len(results), results[:25]]


def smooth(p, regions):
    # Ajusta rampas sobre suelo continuo y pavimento nuevo sin alterar la base.
    # No altera el tamaño de las paletas, fachadas, agua o chunks ya entregados.
    _, rx, rz, _ = p.name.split(".")
    rx, rz = int(rx), int(rz)
    asphalt = {
        "gray_concrete_powder",
        "cyan_terracotta",
        "gray_concrete",
        "white_concrete",
    }
    proposals = []
    for side, op, dx, dz in [
        ("N", "S", 0, -1),
        ("W", "E", -1, 0),
        ("S", "N", 0, 1),
        ("E", "W", 1, 0),
    ]:
        other = regions / f"r.{rx + dx}.{rz + dz}.mca"
        if not other.exists():
            continue
        a, b = edge(p, side), edge(other, op)
        for i in range(6, 506):
            if not b[i]:
                continue
            slope = b[i][0] - a[i][0]
            if a[i][1] in GROUND and b[i][1] in GROUND:
                if not 2 <= abs(slope) <= 6:
                    continue
                if any(
                    not b[j]
                    or a[j][1] not in GROUND
                    or b[j][1] not in GROUND
                    or abs(b[j][0] - a[j][0] - slope) > 1
                    for j in range(i - 3, i + 4)
                ):
                    continue
                proposals.append(
                    (
                        i if dz else 511 if dx > 0 else 0,
                        i if dx else 511 if dz > 0 else 0,
                        dx,
                        dz,
                        b[i][0],
                        True,
                        1 if slope > 0 else -1,
                    )
                )
                continue
            if not 2 <= slope <= 4:
                continue
            if any(
                not b[j]
                or a[j][1] not in asphalt
                or b[j][1] not in asphalt
                or abs(a[j][0] - a[i][0]) > 1
                or abs(b[j][0] - b[i][0]) > 1
                for j in (i - 1, i, i + 1)
            ):
                continue
            x = i if dz else 511 if dx > 0 else 0
            z = i if dx else 511 if dz > 0 else 0
            proposals.append((x, z, dx, dz, b[i][0], False, 1))
    if not proposals:
        return 0
    data = p.read_bytes()
    cache = {}

    def read_at(arr, i, bits):
        w = 64 // bits
        return (struct.unpack_from(">Q", arr, 8 * (i // w))[0] >> (bits * (i % w))) & (
            (1 << bits) - 1
        )

    def change(raw, off, arr, i, bits, val):
        w = 64 // bits
        shift = bits * (i % w)
        at = off[id(arr)] + 8 * (i // w)
        old = struct.unpack_from(">Q", raw, at)[0]
        struct.pack_into(
            ">Q", raw, at, (old & ~(((1 << bits) - 1) << shift)) | (val << shift)
        )

    def prepare(x, z, target, natural, direction):
        idx = (z // 16) * 32 + x // 16
        if idx not in cache:
            start = int.from_bytes(data[4 * idx : 4 * idx + 3], "big") * 4096
            if data[start + 4] != 2:
                return
            raw = zlib.decompress(
                data[
                    start + 5 : start
                    + 4
                    + int.from_bytes(data[start : start + 4], "big")
                ]
            )
            off = {}
            t = decode(raw, off)
            cache[idx] = (bytearray(raw), off, t)
        raw, off, t = cache[idx]
        if t.get("isLightOn", 1):
            return
        col = z % 16 * 16 + x % 16
        hm = t["Heightmaps"]
        h = read_at(hm["WORLD_SURFACE"], col, 12) - 2033
        if any(read_at(arr, col, 12) != h + 2033 for arr in hm.values()):
            return
        if (target - h) * direction < 0 or abs(target - h) > (5 if natural else 3):
            return
        section = next(
            (
                k["block_states"]
                for k in t["sections"]
                if k["Y"] == h // 16 and "block_states" in k
            ),
            None,
        )
        if not section or "data" not in section:
            return
        pal = section["palette"]
        bits = max(4, (len(pal) - 1).bit_length())
        arr = section["data"]
        block = read_at(arr, (h % 16) * 256 + col, bits)
        if pal[block]["Name"].split(":")[-1] not in (GROUND if natural else asphalt):
            return
        edits = []
        for y in range(h + 1, target + 1) if direction > 0 else range(target, h + 1):
            st = next(
                (
                    k["block_states"]
                    for k in t["sections"]
                    if k["Y"] == y // 16 and "block_states" in k
                ),
                None,
            )
            if not st or "data" not in st:
                return
            ids = [p["Name"] for p in st["palette"]]
            width = max(4, (len(ids) - 1).bit_length())
            loc = y % 16 * 256 + col
            previous = ids[read_at(st["data"], loc, width)]
            if direction > 0 and previous != "minecraft:air":
                return
            if direction < 0 and previous.split(":")[-1] not in GROUND:
                return
            material = "minecraft:air" if y > target else pal[block]["Name"]
            if material not in ids:
                return
            edits.append((st["data"], loc, width, ids.index(material)))
        return idx, col, h, target, edits

    changed = set()
    cnt = 0
    for x, z, dx, dz, start, natural, direction in proposals:
        seq = []
        for j in range(6 if natural else 4):
            q = prepare(
                x - j * dx, z - j * dz, start - direction * (1 + j), natural, direction
            )
            if not q:
                break
            if q[2] == q[3]:
                for idx, col, h, target, edits in seq:
                    raw, off, t = cache[idx]
                    for arr, loc, bits, block in edits:
                        change(raw, off, arr, loc, bits, block)
                    for heights in t["Heightmaps"].values():
                        change(raw, off, heights, col, 12, target + 2033)
                    changed.add(idx)
                    cnt += 1
                break
            seq.append(q)
    if not changed:
        return 0
    out = bytearray(data[:8192])
    for i in range(1024):
        k = 4 * i
        addr = int.from_bytes(data[k : k + 4], "big")
        if i in changed:
            b = zlib.compress(cache[i][0])
            rec = struct.pack(">IB", len(b) + 1, 2) + b
            rec += bytes(-len(rec) % 4096)
        else:
            at = (addr >> 8) * 4096
            rec = data[at : at + (addr & 255) * 4096]
        if not 0 < len(rec) // 4096 < 256:
            raise ValueError("Longitud de chunk inválida")
        out[k : k + 4] = ((len(out) // 4096) * 256 + len(rec) // 4096).to_bytes(
            4, "big"
        )
        out.extend(rec)
    p.write_bytes(out)
    return cnt
