"""Uso desde la carpeta del kit: python tools/reconstruir_015.py /ruta/arnis-linux
Solo para RECONSTRUIR en una carpeta nueva. --plan imprime el plan sin escribir."""

import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config"
m = json.loads((CONFIG / "arnis_one_world.json").read_text())
lat = math.radians(m["origin_lat"])
a = 6371000 * 0.5 * math.cos(lat)


def lon(x):
    return m["origin_lon"] + math.degrees(x / a)


def phi(z):
    return math.degrees(math.atan(math.sinh(math.asinh(math.tan(lat)) - z / a)))


def bounds(d):
    return d["min_x"], d["min_z"], d["max_x"] + 1, d["max_z"] + 1


def args(d):
    if d["id"] <= 2:
        return (
            (CONFIG / ["mundo.txt", "torreforta.txt"][d["id"] - 1]).read_text().split()
        )
    l, t, r, b = bounds(d)
    box = f"{phi(b - 3)},{lon(l + 3)},{phi(t + 3)},{lon(r - 3)}"
    return ["--bbox=" + box, *(CONFIG / "torreforta.txt").read_text().split()[3:]]


if __name__ == "__main__":
    if len(sys.argv) == 1 or sys.argv[1] == "--plan":
        for d in m["areas"]:
            print(d["id"], *args(d))
        sys.exit()
    import nbtlib as n

    exe = Path(sys.argv[1]).resolve()
    w = Path("CatalunyaCraft")
    if w.exists():
        sys.exit("Ya existe una carpeta CatalunyaCraft. No se toca.")
    if "arnis 3.6.0" not in subprocess.check_output([exe, "--version"], text=True):
        sys.exit("Usa Arnis 3.6.0")
    for d in m["areas"]:
        if shutil.disk_usage(".").free < 5e9:
            sys.exit("Espacio insuficiente para el margen de trabajo")
        subprocess.run(
            [exe, *args(d), "--output-dir=" + str(Path.cwd())],
            check=True,
            env=dict(os.environ, RAYON_NUM_THREADS="4"),
        )
        assert bounds(
            json.loads((w / "arnis_one_world.json").read_text())["areas"][-1]
        ) == bounds(d)
    shutil.copytree(ROOT / "datapacks/viajes", w / "datapacks/viajes")
    for file in ("LEEME.txt", "Metro.txt", "Ruta-marina.txt"):
        shutil.copy(ROOT / "docs" / file, w / file)
    f = n.load(w / "level.dat")
    D = f["Data"]
    D["LevelName"] = n.String("CatalunyaCraft 0.15 | Barcelona")
    D["DataPacks"]["Enabled"].append(n.String("file/viajes"))
    D["BorderCenterX"] = n.Double(19712)
    D["BorderCenterZ"] = n.Double(81920)
    for key in ("BorderSize", "BorderSizeLerpTarget"):
        D[key] = n.Double(47584)
    D["BorderSizeLerpTime"] = n.Long(0)
    D["allowCommands"] = n.Byte(1)
    D["GameRules"]["spawnRadius"] = n.String("0")
    for k in ("mayfly", "flying", "invulnerable", "instabuild"):
        D["Player"]["abilities"][k] = n.Byte(0)
    for i, (k, v) in enumerate(zip("XYZ", [42825, -1787, 68310])):
        D["Spawn" + k] = n.Int(v)
        D["Player"]["Pos"][i] = n.Double(v + (0.5 if i != 1 else 0))
    f.save()
    print(
        "Antes de distribuir, revisa las carreteras y los destinos. Las rampas requieren validación manual tras regenerar."
    )
    subprocess.run([sys.executable, str(ROOT / "tools/comprobar.py")], check=True)
    print(
        "Revalida posiciones de aparición y funciones antes de jugar. Los datos pueden cambiar."
    )
