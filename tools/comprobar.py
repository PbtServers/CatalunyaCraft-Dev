import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import io
import json

import nbtlib as n

from verificar import chunks

root = Path("CatalunyaCraft")
data = n.load(root / "level.dat")
D = data["Data"]
print(D["Player"]["Pos"], D["SpawnX"], D["SpawnY"], D["SpawnZ"])
coords = set()
options = []
for x, z, b in chunks(root):
    coords.add((x, z))
    if abs(x * 16 - 5410) > 18 or abs(z * 16 - 82954) > 18:
        continue
    t = n.File.parse(io.BytesIO(b))
    h = t["Heightmaps"]["WORLD_SURFACE"]
    for i in range(256):
        y = (int(h[i // 5]) >> (12 * (i % 5)) & 4095) - 2032
        j = y - 1
        s = next(a for a in t["sections"] if a["Y"] == j // 16)
        st = s["block_states"]
        pal = st["palette"]
        bits = max(4, (len(pal) - 1).bit_length())
        width = 64 // bits
        l = (j % 16) * 256 + i
        k = (
            (int(st["data"][l // width]) >> (bits * (l % width))) & ((1 << bits) - 1)
            if len(pal) > 1
            else 0
        )
        name = str(pal[k]["Name"])
        if name in [
            "minecraft:gray_concrete_powder",
            "minecraft:smooth_stone",
            "minecraft:gray_concrete",
            "minecraft:dirt_path",
        ]:
            X = x * 16 + i % 16
            Z = z * 16 + i // 16
            options.append(((X - 5410) ** 2 + (Z - 82954) ** 2, X, y, Z, name))
print(sorted(options)[:4], len(coords))
for area in json.loads((root / "arnis_one_world.json").read_text())["areas"]:
    expected = {
        (x, z)
        for x in range(area["min_x"] // 16, area["max_x"] // 16 + 1)
        for z in range(area["min_z"] // 16, area["max_z"] // 16 + 1)
    }
    print(len(expected), len(expected - coords))
    assert not expected - coords
