"""Verifica sectores Anvil y mide el espacio. Python 3.10+, sin dependencias."""

import gzip
import zlib


def chunks(world):
    for p in sorted((world / "region").glob("r.*.*.mca")):
        _, rx, rz, _ = p.name.split(".")
        data = p.read_bytes()
        if len(data) < 8192 or len(data) % 4096:
            raise ValueError(p)
        used = {0, 1}
        for i in range(1024):
            addr = int.from_bytes(data[4 * i : 4 * i + 4], "big")
            if not addr:
                continue
            sector, n = addr >> 8, addr & 255
            start = sector * 4096
            ids = set(range(sector, sector + n))
            if not n or used.intersection(ids) or start + 4096 * n > len(data):
                raise ValueError((p, i))
            used.update(ids)
            length = int.from_bytes(data[start : start + 4], "big")
            if not 1 < length <= 4096 * n - 4:
                raise ValueError((p, i))
            buf = data[start + 5 : start + 4 + length]
            raw = {1: gzip.decompress, 2: zlib.decompress, 3: bytes}[data[start + 4]](
                buf
            )
            if raw[:1] != b"\x0a" or b"block_states" not in raw:
                raise ValueError((p, i))
            yield int(rx) * 32 + i % 32, int(rz) * 32 + i // 32, raw
