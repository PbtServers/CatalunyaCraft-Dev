#!/usr/bin/env python3
"""Generación por regiones, aislada de las partidas jugables. Python 3.11+."""

import argparse
import fcntl
import gzip
import json
import math
import os
import platform
import re
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.request
from pathlib import Path

from instalar import run, sha
from verificar import chunks

HERE = Path(__file__).resolve().parent
CONFIG = HERE / "config"
FRESH = "--desde-cero" in sys.argv
ROOT = (
    Path(os.environ.get("CC_HOME", Path.home() / "CatalunyaCraft"))
    .expanduser()
    .resolve()
)
ZIP = ROOT / "paquetes"
BIN_ROOT = ROOT
if FRESH:
    ROOT = ROOT / "desde-cero"
WORK = ROOT / "avance"
EXE = BIN_ROOT / "bin" / "arnis-linux"
ARCHIVE = "https://github.com/louis-e/arnis/releases/download/v3.6.0/arnis-linux.tar.gz"
SHA_TAR = "a4c84ba1a036f003fa8d9f5ecda8f7a04635a609a4cc63425455f4249dce8c82"
SHA_BIN = "82a045d8bf933ddcb72f814be4928636d748d68b57395b5cf38ff00246736645"
WORLD = "arnis_one_world.json"
COUNT = "data/idcounts.dat"
LIMIT = "datapacks/viajes/data/catalunya/function/limite.mcfunction"

FLAGS = "--scale=0.5 --height-multiplier=1 --ground-level=64 --one-world --world-name=CatalunyaCraft --christmas off --mode=geo-terrain --caves --interior --gamemode=survival --map-preview --signage=full --threads=1 --ram-budget-mb=2048".split()


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def index(v):
    return json.loads(gzip.decompress((CONFIG / f"indice{v}.json.gz").read_bytes()))


def read(p):
    return json.loads(p.read_bytes())


def put(p, b):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b)


def save(p, obj):
    put(p, json.dumps(obj, indent=2, ensure_ascii=False).encode())


def space(gb):
    require(
        shutil.disk_usage(ROOT).free >= gb * 10**9,
        f"Se necesitan al menos {gb} GB libres para esta operación.",
    )


def memory():
    return (
        int(re.search(r"MemAvailable:\s+(\d+)", Path("/proc/meminfo").read_text())[1])
        // 1024
    )


def binary():
    require(platform.machine() == "x86_64", "Este paquete es para Linux x86_64.")
    if not EXE.exists():
        EXE.parent.mkdir(exist_ok=True)
        print("Descargando Arnis 3.6.0 de GitHub...")
        with tempfile.TemporaryDirectory(dir=EXE.parent) as temp:
            arc = Path(temp) / "arnis.tar.gz"
            with urllib.request.urlopen(ARCHIVE, timeout=90) as s, arc.open("wb") as f:
                shutil.copyfileobj(s, f)
            require(
                sha(arc) == SHA_TAR,
                "La descarga de Arnis no coincide con la versión esperada.",
            )
            exe = Path(temp) / "arnis-linux"
            with tarfile.open(arc) as t:
                put(exe, t.extractfile("arnis-linux").read())
            require(sha(exe) == SHA_BIN, "Ejecutable incorrecto.")
            exe.chmod(0o755)
            exe.rename(EXE)
    require(sha(EXE) == SHA_BIN, "Revisa el ejecutable de Arnis.")
    require(
        "3.6.0" in subprocess.check_output([EXE, "--version"], text=True),
        "Versión incorrecta.",
    )


def counter(p):
    return struct.unpack(
        ">I",
        re.search(
            b"\x03\x00\x03map(.{4})", gzip.decompress((p / COUNT).read_bytes()), re.S
        )[1],
    )[0]


def box(m, b):
    x, z, u, v = b
    lat = math.radians(m["origin_lat"])
    a = 6371000 * 0.5 * math.cos(lat)
    lon = lambda x: m["origin_lon"] + math.degrees(x / a)
    phi = lambda z: math.degrees(
        math.atan(math.sinh(math.asinh(math.tan(lat)) - z / a))
    )
    return f"{phi(v - 3)},{lon(x + 3)},{phi(z + 3)},{lon(u - 3)}"


def rect(d):
    return d["min_x"], d["min_z"], d["max_x"] + 1, d["max_z"] + 1


def phase():
    log = ROOT / "arnis.log"
    if not log.exists():
        return "Preparando Arnis"
    with log.open("rb") as f:
        f.seek(max(0, log.stat().st_size - 16384))
        steps = re.findall(rb"\[([1-7]b?)/7\]", f.read())
    return {
        "1": "Datos geográficos",
        "2": "Lectura del mapa",
        "3": "Relieve",
        "4": "Edificios y vías",
        "5": "Generación",
        "6": "Terreno",
        "6b": "Cuevas",
        "7": "Guardado",
    }.get(steps[-1].decode() if steps else "", "Preparando Arnis")


import signal

from uniones import fill, internal, review, smooth, verifypos

PLAN = read(CONFIG / "plan.json")
W = WORK / ("CatalunyaCraft" if FRESH else "CatalunyaCraft-0.15")
FINAL = ROOT / "CatalunyaCraft-Completo"
TOTAL = len(PLAN) * 1024
BASE = 962801
ST = WORK / "estado.json"
TX = WORK / "pendiente"
PAUSE = ROOT / "PAUSA"
LIMIT_BYTES = 500_000_000_000


def atomic(p, b):
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=p.parent, prefix=".cc-")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(b)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, p)
    finally:
        Path(tmp).unlink(missing_ok=True)


def write(p, d):
    atomic(p, json.dumps(d, ensure_ascii=False).encode())


def region(x, z):
    return f"region/r.{x}.{z}.mca"


def filled(p):
    if not p.exists():
        return 0
    with p.open("rb") as f:
        b = f.read(4096)
    require(len(b) == 4096, "Cabecera incompleta")
    return sum(bool(k) for k in struct.unpack(">1024I", b))


def fresh_start():
    """Construye la primera área en una carpeta temporal sin tocar una instalación Q."""
    if not W.exists():
        space(4)
        binary()
        require(memory() >= 2600, "Cierra aplicaciones antes de crear Esterri.")
        with tempfile.TemporaryDirectory(dir=WORK) as tmp:
            args = (CONFIG / "esterri.txt").read_text().split()[:3]
            print(
                "Creando Esterri d’Àneu · 4.096 chunks iniciales. Consulta",
                ROOT / "arnis.log",
                flush=True,
            )
            with (ROOT / "arnis.log").open("w") as log:
                proc = subprocess.Popen(
                    [EXE, *args, *FLAGS, "--output-dir=" + tmp],
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    env=dict(os.environ, RAYON_NUM_THREADS="1", MALLOC_ARENA_MAX="2"),
                )
                start = time.monotonic()
                try:
                    while proc.poll() is None:
                        require(
                            memory() >= 800 and time.monotonic() - start < 7200,
                            "Pausa por memoria o tiempo.",
                        )
                        time.sleep(2)
                    require(
                        proc.returncode == 0, "Fallo al crear Esterri. Revisa arnis.log"
                    )
                finally:
                    if proc.poll() is None:
                        proc.kill()
                        proc.wait()
            w = Path(tmp) / "CatalunyaCraft"
            prepare_seed(w)
            w.rename(W)
    initialize_seed()


def prepare_seed(w):
    base = read(w / WORLD)
    original = read(CONFIG / WORLD)
    for k in ("origin_lat", "origin_lon", "scale", "elevation"):
        require(base[k] == original[k], "Geometría inesperada en " + k)
    require(
        len(base["areas"]) == 1 and rect(base["areas"][0]) == (-512, -512, 512, 512),
        "Límites de Esterri incorrectos.",
    )
    require(
        (w / "datapacks/arnis_tall/pack.mcmeta").exists(),
        "Falta el datapack de altura.",
    )
    raw = gzip.decompress((w / "level.dat").read_bytes())
    marker = b"\x09\x00\x07Enabled\x08"
    require(raw.count(marker) == 1, "Lista NBT de datapacks desconocida.")
    i = raw.index(marker) + len(marker)
    n = int.from_bytes(raw[i : i + 4], "big")
    key = b"file/viajes"
    if key not in raw:
        raw = raw[:i] + struct.pack(">IH", n + 1, len(key)) + key + raw[i + 4 :]
    atomic(w / "level.dat", gzip.compress(raw))
    shutil.copytree(HERE / "datapacks/viajes", w / "datapacks/viajes")
    for f in ("Metro.txt", "Ruta-marina.txt", "LEEME.txt"):
        shutil.copyfile(HERE / "docs" / f, w / f)
    (w / "session.lock").unlink(missing_ok=True)
    require(counter(w) >= 0, "Sin contador de mapas.")


def initialize_seed():
    original = {}
    seen = set()
    for x, z, b in chunks(W):
        verifypos(b, x, z)
        seen.add((x, z))
    require(
        seen == {(x, z) for x in range(-32, 32) for z in range(-32, 32)},
        "Esterri incompleto",
    )
    for f in W.rglob("*"):
        if f.is_file():
            original[f.relative_to(W).as_posix()] = [sha(f), f.stat().st_size]
    todo = [[x, z, name, filled(W / region(x, z))] for x, z, name in PLAN]
    todo = [j for j in todo if j[3] < 1024]
    require(
        sum(1024 - j[3] for j in todo) + len(seen) == TOTAL,
        "El plan no cubre toda la base",
    )
    write(WORK / "original.json", {"files": original})
    write(WORK / "cola.json", todo)
    write(WORK / "base.json", read(W / WORLD))
    write(
        ST,
        dict(
            i=0,
            chunks=len(seen),
            size=sum(v[1] for v in original.values()),
            count=len(todo),
            maps=counter(W),
        ),
    )
    print("Esterri verificado.", len(seen), "chunks iniciales.", flush=True)


def prepare():
    if ST.exists():
        return
    if FRESH:
        return fresh_start()
    m = index(15)
    missing = [p["zip"] for p in m["parts"] if not (ZIP / p["zip"]).is_file()]
    if missing and not W.exists():
        raise ValueError("Faltan en " + str(ZIP) + "\n" + "\n".join(missing))
    if not W.exists():
        print(
            "Instalando los 17 ZIP A–Q en una carpeta nueva. Los originales se conservan.",
            flush=True,
        )
        require(run(ZIP, WORK, m), "Base incompleta")
    else:
        require(
            all(sha(W / p) == v[0] for p, v in m["files"].items()),
            "La carpeta inicial no coincide con Q.",
        )
    counts = {
        region(x, z): filled(W / region(x, z))
        for x, z, _ in PLAN
        if (W / region(x, z)).exists()
    }
    require(sum(counts.values()) == BASE and len(counts) == 966, "Base Q incorrecta.")
    todo = [
        [x, z, name, counts.get(region(x, z), 0)]
        for x, z, name in PLAN
        if counts.get(region(x, z), 0) < 1024
    ]
    save(WORK / "cola.json", todo)
    save(WORK / "base.json", read(W / WORLD))
    write(
        ST,
        dict(
            i=0,
            chunks=BASE,
            size=sum(v[1] for v in m["files"].values()),
            count=len(todo),
            maps=counter(W),
        ),
    )


def label(st, todo):
    n = st["chunks"]
    i = st["i"]
    text = f"Plan geográfico {100 * n / TOTAL:.4f} % · {n:,}/{TOTAL:,} chunks · {i}/{len(todo)} regiones adicionales guardadas"
    if i < len(todo):
        x, z, name, _ = todo[i]
        text += f"\nZona {i + 1} · {name} (aprox.) · X {512 * x}..{512 * x + 511} Z {512 * z}..{512 * z + 511}"
    return text


def replay():
    if not TX.exists():
        return
    rec = read(TX / "registro.json")
    for name, digest in rec["files"].items():
        src = TX / "archivos" / name
        dst = W / name
        if src.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.replace(src, dst)
        require(sha(dst) == digest, "Error de integridad en " + name)
    write(WORK / "registro" / f"{rec['state']['i']:06}.json", rec)
    write(ST, rec["state"])
    with tempfile.TemporaryDirectory(dir=WORK) as tmp:
        TX.rename(Path(tmp) / "aplicada")


def one(st, job, base):
    x, z, name, existing = job
    path = region(x, z)
    require(filled(W / path) == existing, "Región imprevista. No se sobrescribe.")
    require(counter(W) == st["maps"], "Contador de señalización inconsistente.")
    space(4)
    require(memory() >= 2600, "Se necesitan 2600 MiB disponibles.")
    start = time.monotonic()
    with tempfile.TemporaryDirectory(prefix=".generando-", dir=WORK) as tmp:
        tmp = Path(tmp)
        w = tmp / "CatalunyaCraft"
        (w / "region").mkdir(parents=True)
        m = base.copy()
        anchor = base["areas"][0]
        if -2 <= x < 2 and -2 <= z < 2:
            anchor = (
                base["areas"][1]
                if len(base["areas"]) > 1
                else read(WORK / "registro/000001.json")["area"]
            )
            anchor = dict(anchor, id=1)
        m["areas"] = [anchor]
        save(w / WORLD, m)
        for f in (COUNT, "level.dat", "metadata.json"):
            put(w / f, (W / f).read_bytes())
        bounds = (x * 512, z * 512, x * 512 + 512, z * 512 + 512)
        bbox = box(m, bounds)
        s, l, t, r = map(float, bbox.split(","))
        print(
            f"GPS {(s + t) / 2:.5f}, {(l + r) / 2:.5f} · {shutil.disk_usage(ROOT).free / 1e9:.1f} GB libres",
            flush=True,
        )
        with (ROOT / "arnis.log").open("w") as log:
            proc = subprocess.Popen(
                [EXE, "--bbox=" + bbox, *FLAGS, "--output-dir=" + str(tmp)],
                stdout=log,
                stderr=subprocess.STDOUT,
                env=dict(os.environ, RAYON_NUM_THREADS="1", MALLOC_ARENA_MAX="2"),
            )
            try:
                last = ""
                tick = 0
                while proc.poll() is None:
                    if time.monotonic() - start > 1800:
                        raise RuntimeError("Tiempo máximo de zona alcanzado.")
                    cur = phase()
                    if last != cur or time.monotonic() - tick > 30:
                        tick = time.monotonic()
                        last = cur
                        print(
                            f"  {cur} · {int(tick - start)} s · {memory()} MiB disponibles",
                            flush=True,
                        )
                    require(memory() >= 800, "Memoria disponible insuficiente.")
                    time.sleep(1)
                require(proc.returncode == 0, "Arnis falló. Consulta arnis.log")
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
        new = read(w / WORLD)
        a = new["areas"][-1]
        require(
            rect(a) == bounds
            and new["elevation"] == m["elevation"]
            and new["scale"] == 0.5,
            "Geometría inesperada.",
        )
        require(
            list((w / "region").glob("*.mca")) == [w / path], "Regiones inesperadas."
        )
        maps = {int(p.stem[4:]) for p in (w / "data").glob("map_*.dat")}
        require(
            counter(w) >= st["maps"]
            and maps == set(range(st["maps"] + 1, counter(w) + 1)),
            "Conflicto de mapas.",
        )
        require(
            not any((W / f"data/map_{j}.dat").exists() for j in maps), "Mapa repetido."
        )
        print("  Revisando chunks y uniones...", flush=True)
        if not existing:
            fixes = smooth(w / path, W / "region")
            if fixes:
                print("  Columnas de terreno o calzada ajustadas", fixes, flush=True)
        n = 0
        for cx, cz, raw in chunks(w):
            verifypos(raw, cx, cz)
            for ref in re.findall(b"\x03\x00\x10minecraft:map_id(.{4})", raw, re.S):
                require(int.from_bytes(ref, "big") in maps, "Señal sin mapa.")
            n += 1
        require(n == 1024, "Región incompleta.")
        if existing:
            fill(W / path, w / path)
        report = review(w / path, W / "region")
        if existing:
            report.append(internal(W / path, w / path))
        a["id"] = base["next_area_id"] + st["i"]
        src = w / a["preview"]
        a["preview"] = f"arnis_one_world/previews/area-{a['id']}.png"
        dest = tmp / "tx" / "archivos"
        items = {path: w / path, COUNT: w / COUNT, a["preview"]: src}
        items.update({f"data/map_{j}.dat": w / f"data/map_{j}.dat" for j in maps})
        size = st["size"]
        hashes = {}
        for key, f in items.items():
            size += f.stat().st_size - (
                (W / key).stat().st_size if (W / key).exists() else 0
            )
            hashes[key] = sha(f)
            (dest / key).parent.mkdir(parents=True, exist_ok=True)
            f.rename(dest / key)
        require(size < LIMIT_BYTES - 100_000_000, "Tope de 500 GB del mundo.")
        state = dict(
            i=st["i"] + 1,
            chunks=st["chunks"] + 1024 - existing,
            size=size,
            count=st["count"],
            maps=counter(dest),
        )
        save(
            tmp / "tx" / "registro.json",
            dict(state=state, files=hashes, area=a, edges=report),
        )
        (tmp / "tx").rename(TX)
        replay()
        print(
            f"  Guardada en {time.monotonic() - start:.1f} s · {sum(v for _, v, _ in report)} avisos visuales · {100 * state['chunks'] / TOTAL:.4f} %",
            flush=True,
        )
        return state


def borders():
    # Rectángulo global suficiente para la cuadrícula completa y los TP.
    raw = gzip.decompress((W / "level.dat").read_bytes())
    for key, value in [
        ("BorderSize", 150000),
        ("BorderSizeLerpTarget", 150000),
        ("BorderCenterX", 25000),
        ("BorderCenterZ", 51000),
    ]:
        k = b"\x06" + len(key).to_bytes(2, "big") + key.encode()
        require(raw.count(k) == 1, "Falta " + key)
        j = raw.index(k) + len(k)
        raw = raw[:j] + struct.pack(">d", value) + raw[j + 8 :]
    atomic(W / "level.dat", gzip.compress(raw))
    folder = (W / LIMIT).parent
    for p in folder.glob("*.mcfunction"):
        text = p.read_text()
        if "worldborder center " not in text:
            continue
        text = re.sub(
            "(?m)^worldborder center .*", "worldborder center 25000 51000", text
        )
        text = re.sub("(?m)^worldborder set .*", "worldborder set 150000", text)
        text = re.sub(
            "(?m)^# Borde global.*", "# Borde global de Catalunya completa.", text
        )
        text = re.sub(
            "(?m)^# Zona aislada.*",
            "# Esterri conectado con el resto del terreno.",
            text,
        )
        atomic(p, text.encode())
    rows = {}
    for x, z, _ in PLAN:
        rows.setdefault(z, []).append(x)
    cmds = []
    for z, cols in sorted(rows.items()):
        cols.sort()
        first = last = cols[0]
        for x in cols[1:] + [10**9]:
            if x != last + 1:
                cmds.append(
                    f"execute if entity @s[x={first * 512},y=-2032,z={z * 512},dx={(last - first + 1) * 512 - 1},dy=4063,dz=511] run return 1"
                )
                first = x
            last = x
    cmds.append("function catalunya:regreso")
    atomic(folder / "dentro.mcfunction", ("\n".join(cmds) + "\n").encode())
    atomic(
        W / LIMIT,
        b"execute as @a at @s if dimension minecraft:overworld run function catalunya:dentro\n",
    )


def finish(st):
    require(
        st["chunks"] == TOTAL and st["i"] == st["count"], "Faltan zonas para terminar."
    )
    print(
        "Revisión final de regiones, mapas y uniones. Puede tardar horas.", flush=True
    )
    m = read(WORK / "base.json")
    inside = []
    for i in range(1, st["count"] + 1):
        rec = read(WORK / "registro" / f"{i:06}.json")
        for k, digest in rec["files"].items():
            if k != COUNT:
                require(sha(W / k) == digest, "Daño en " + k)
        m["areas"].append(rec["area"])
        for side, n, points in rec["edges"]:
            if side == "interior":
                for point in points:
                    inside.append(
                        [
                            region(
                                rec["area"]["min_x"] // 512, rec["area"]["min_z"] // 512
                            ),
                            side,
                            n,
                            *point,
                        ]
                    )
    require(counter(W) == st["maps"], "Contador de mapas incorrecto.")
    require(
        len(list((W / "region").glob("*.mca"))) == len(PLAN),
        "Número de regiones anómalo.",
    )
    # Las regiones originales completas y sus datos de señalización se mantienen.
    base = read(WORK / "original.json") if FRESH else index(15)
    changed = {region(x, z) for x, z, _, prev in read(WORK / "cola.json") if prev}
    for path, (digest, _) in base["files"].items():
        if path not in changed and (
            path.startswith("region/") or path.startswith("data/map_")
        ):
            require(sha(W / path) == digest, "Archivo original alterado " + path)
    import csv

    warnings = len(inside)
    with (ROOT / "uniones.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["región", "lado", "avisos", "muestra", "X", "Z", "salto"])
        writer.writerows(inside)
        for i, (x, z, _) in enumerate(PLAN):
            p = W / region(x, z)
            require(filled(p) == 1024, "Hueco en " + p.name)
            for side, n, points in review(p, W / "region", True):
                warnings += n
                for point in points:
                    writer.writerow([p.name, side, n, *point])
            if i % 100 == 0:
                print(
                    f"Uniones {100 * i / len(PLAN):.2f} % · {i}/{len(PLAN)}", flush=True
                )
    m["next_area_id"] = len(m["areas"]) + 1
    write(W / WORLD, m)
    meta = read(W / "metadata.json")
    for k, target, op in [
        ("min_x", "minMcX", min),
        ("max_x", "maxMcX", max),
        ("min_z", "minMcZ", min),
        ("max_z", "maxMcZ", max),
        ("min_lon", "minGeoLon", min),
        ("max_lon", "maxGeoLon", max),
        ("min_lat", "minGeoLat", min),
        ("max_lat", "maxGeoLat", max),
    ]:
        meta[target] = op(a[k] for a in m["areas"])
    write(W / "metadata.json", meta)
    borders()
    atomic(W / "LEEME.txt", (HERE / "docs/LEEME.txt").read_bytes())
    require(not FINAL.exists(), "El destino ya existe.")
    if warnings:
        msg = f"Terreno ensamblado. {warnings} avisos de uniones pendientes de revisión visual. Consulta uniones.csv. Los edificios y acantilados pueden producir avisos legítimos."
        atomic(W / "REVISAR-UNIONES.txt", msg.encode())
        print(msg, flush=True)
    W.rename(FINAL)
    print("Mundo ensamblado en", FINAL, flush=True)


def worker(single=False):
    if FINAL.exists():
        print("Ya existe", FINAL)
        return
    prepare()
    replay()
    st = read(ST)
    todo = read(WORK / "cola.json")
    base = read(WORK / "base.json")
    require(len(todo) == st["count"], "Plan modificado.")
    if st["i"] < len(todo):
        binary()
    start = time.monotonic()
    history = read(WORK / "tiempos.json") if (WORK / "tiempos.json").exists() else []
    while st["i"] < len(todo):
        if PAUSE.exists():
            print("En pausa.")
            return
        print(label(st, todo), flush=True)
        st = one(st, todo[st["i"]], base)
        history = (history + [time.monotonic() - start + 5])[-100:]
        write(WORK / "tiempos.json", history)
        hours = sum(history) / len(history) * (len(todo) - st["i"]) / 3600
        print(
            f"Estimación según las últimas regiones {hours:.1f} horas de generación pendientes, sin revisión final.",
            flush=True,
        )
        if single:
            return
    finish(st)


def main():
    for d in (ROOT, WORK, ZIP):
        d.mkdir(parents=True, exist_ok=True)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "accion",
        nargs="?",
        default="iniciar",
        metavar="acción",
        help="iniciar, prueba, estado, avisos, lista, pausar o plan",
    )
    parser.add_argument(
        "--desde-cero",
        action="store_true",
        help="Generación independiente sin la base A–Q",
    )
    parser.add_argument(
        "--continuar", action="store_true", help="Reanudar el modo seleccionado"
    )
    action = parser.parse_args().accion
    if action == "plan":
        print(len(PLAN), "regiones ·", TOTAL, "chunks · escala 1:2")
        print("Salida", FINAL)
        print("Modo", "desde cero" if FRESH else "base Q")
        return
    if action == "estado":
        if FINAL.exists():
            print("100 % · Mundo terminado", FINAL)
        elif ST.exists():
            st = read(ST)
            print(label(st, read(WORK / "cola.json")))
            print(
                f"{st['size'] / 1e9:.2f} GB lógicos del mundo. {shutil.disk_usage(ROOT).free / 1e9:.1f} GB libres."
            )
            print(
                "Pausa solicitada"
                if PAUSE.exists()
                else "Última fase registrada · " + phase()
            )
        else:
            print("Preparación de Esterri" if FRESH else "Preparación de A–Q", ROOT)
        return
    if action == "pausar":
        PAUSE.touch()
        print("Se detendrá después de la región actual.")
        return
    if action == "avisos":
        if not ST.exists():
            print("Sin regiones nuevas.")
            return
        for i in range(1, read(ST)["i"] + 1):
            rec = read(WORK / "registro" / f"{i:06}.json")
            for side, n, points in rec["edges"]:
                if n:
                    print(i, side, n, "avisos. Muestra", points)
        return
    if action == "lista":
        for p in index(15)["parts"]:
            print(p["zip"])
        return
    if action == "_worker":
        if not ST.exists():
            prepare()
            return
        worker(True)
        return
    require(
        action in ("prueba", "iniciar"), "Usa iniciar, prueba, estado, lista o pausar."
    )
    with (ROOT / ".supervisor").open("a") as lock:
        supervise(lock, action)


def supervise(lock, action):
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    if FINAL.exists():
        print("Mundo ensamblado", FINAL)
        return
    if not FRESH and not ST.exists() and not W.exists():
        missing = [p for p in read(CONFIG / "paquetes.json") if not (ZIP / p).is_file()]
        require(
            not missing,
            "Guarda sin descomprimir en " + str(ZIP) + "\n" + "\n".join(missing),
        )
    PAUSE.unlink(missing_ok=True)
    if action == "prueba":
        worker(True)
        return
    delay = 60
    while not PAUSE.exists():
        if memory() < 2600:
            print(
                f"En espera. Hay {memory()} MiB disponibles, mínimo 2600 MiB.",
                flush=True,
            )
            time.sleep(30)
            continue
        before = read(ST)["i"] if ST.exists() else -1
        child = subprocess.Popen(
            [
                sys.executable,
                "-u",
                str(HERE / "catalunya.py"),
                "_worker",
                *(["--desde-cero"] if FRESH else []),
            ],
            start_new_session=True,
            pass_fds=(lock.fileno(),),
        )
        try:
            rc = child.wait()
        finally:
            try:
                os.killpg(child.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            child.wait()
        if rc == 0:
            if FINAL.exists() or PAUSE.exists():
                return
            delay = 60
            print("Procesos cerrados. Descanso de 5 s antes de repetir.", flush=True)
            time.sleep(5)
            continue
        if ST.exists() and read(ST)["i"] > before:
            delay = 60
        print(
            f"Fallo {rc} · reintento en {delay} s desde la primera región pendiente.",
            flush=True,
        )
        for _ in range(delay):
            if PAUSE.exists():
                return
            time.sleep(1)
        delay = min(delay * 2, 900)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("Interrumpido. Vuelve a lanzar el script para continuar.")
    except BlockingIOError:
        sys.exit("Ya hay un proceso en ejecución.")
    except Exception as e:
        sys.exit("Proceso detenido. " + str(e))
