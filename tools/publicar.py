#!/usr/bin/env python3
"""CatalunyaCraft · GitHub Releases sin LFS. Python 3.11+ y GitHub CLI."""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

ROOT = Path(os.environ.get("CC_HOME", Path.home() / "CatalunyaCraft")).expanduser()
LIMIT = 1_900_000_000
INDEX = "CatalunyaCraft-indice.json"
MARK = "CatalunyaCraft-Dev | Distribución en partes v1"
FILES = {
    "level.dat",
    "icon.png",
    "LEEME.txt",
    "Ruta-marina.txt",
    "Metro.txt",
    "metadata.json",
    "arnis_one_world.json",
    "REVISAR-UNIONES.txt",
}
DIRS = {"data", "region", "datapacks", "arnis_one_world"}


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def inputs(root):
    check(
        not (root / "session.lock").exists(),
        "Usa el mundo recién generado, antes de abrirlo en Minecraft.",
    )
    for f in ("level.dat", "arnis_one_world.json", "datapacks", "region", "data"):
        check((root / f).exists(), "Falta " + f)
    check(any((root / "region").glob("r.*.mca")), "Faltan regiones")

    def walk(p):
        for name in sorted(os.listdir(p)):
            f = p / name
            if p == root and name not in FILES | DIRS:
                continue
            if p == root / "data" and not re.fullmatch(
                r"map_\d+\.dat|idcounts\.dat", name
            ):
                continue
            if p == root / "region" and not re.fullmatch(r"r\.-?\d+\.-?\d+\.mca", name):
                continue
            check(
                not f.is_symlink() and not name.startswith(".") and "\\" not in name,
                "Revisa " + str(f),
            )
            if f.is_dir():
                yield from walk(f)
            else:
                check(f.is_file(), "Entrada no válida")
                yield f

    yield from walk(root)


def build(world, tmp, limit=LIMIT):
    src = iter(inputs(world))
    p = next(src, None)
    i = 0
    while p is not None:
        i += 1
        check(i <= 999, "Más de 999 partes. Divide en varias versiones.")
        name = f"CatalunyaCraft-{i:03}.zip"
        out = tmp / name
        count = total = central = 0
        with zipfile.ZipFile(out, "x", zipfile.ZIP_DEFLATED) as z:
            while p is not None:
                st = p.stat()
                size = st.st_size
                rel = "CatalunyaCraft-Completo/" + p.relative_to(world).as_posix()
                length = len(rel.encode())
                # Margen para la expansión de DEFLATE y el directorio central.
                if (
                    count >= 40000
                    or z.fp.tell() + central + size + size // 500 + 2 * length + 4096
                    >= limit
                ):
                    check(count > 0, "Archivo individual demasiado grande " + str(p))
                    break
                info = zipfile.ZipInfo(rel, (2020, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o100644 << 16
                with p.open("rb") as f, z.open(info, "w") as dst:
                    shutil.copyfileobj(f, dst, 1024 * 1024)
                check(
                    p.stat().st_mtime_ns == st.st_mtime_ns and info.file_size == size,
                    "El mundo está cambiando",
                )
                central += length + 46
                count += 1
                total += size
                p = next(src, None)
        check(out.stat().st_size < limit, "Parte demasiado grande")
        yield (
            out,
            dict(
                nombre=name,
                bytes=out.stat().st_size,
                original=total,
                archivos=count,
                sha256=digest(out),
            ),
        )
        out.unlink()


def gh(*args):
    return subprocess.check_output(
        ["gh", *args],
        text=True,
        env=dict(os.environ, GH_HOST="github.com", GH_PROMPT_DISABLED="0"),
    )


def pages(path):
    return [
        json.loads(x)
        for x in gh(
            "api", path + "?per_page=100", "--paginate", "--jq", ".[] | @json"
        ).splitlines()
        if x.strip()
    ]


def draft(repo, tag):
    endpoint = "repos/" + repo + "/releases"
    for r in pages(endpoint):
        if r["tag_name"] == tag:
            check(
                r["draft"] and MARK in (r["body"] or ""),
                "Etiqueta ocupada. Usa otra versión.",
            )
            return endpoint + "/" + str(r["id"])
    body = (
        MARK
        + "\nMinecraft Java 1.21.4 · escala 1:2. Descarga el índice y todas las partes. Datos © colaboradores de OpenStreetMap, https://www.openstreetmap.org/copyright. Consulta LEEME.txt."
    )
    r = json.loads(
        gh(
            "api",
            endpoint,
            "-X",
            "POST",
            "-f",
            "tag_name=" + tag,
            "-f",
            "name=CatalunyaCraft " + tag,
            "-f",
            "body=" + body,
            "-F",
            "draft=true",
        )
    )
    check(r["draft"], "La versión debe estar en borrador")
    return endpoint + "/" + str(r["id"])


def remote(path):
    return {a["name"]: a for a in pages(path + "/assets")}


def send(repo, tag, path, assets, p, h):
    for attempt in range(4):
        try:
            if p.name not in assets:
                check(
                    json.loads(gh("api", path))["draft"],
                    "El borrador ya está publicado",
                )
                gh("release", "upload", tag, str(p), "-R", "github.com/" + repo)
                assets.update(remote(path))
            a = assets.get(p.name)
            if a is None:
                raise OSError("Subida sin confirmar")
            check(
                a["size"] == p.stat().st_size and a.get("digest") == "sha256:" + h,
                "No coincide la huella de "
                + p.name
                + ". No se sobrescribe. Revisa el borrador.",
            )
            print("Verificado en GitHub", p.name, flush=True)
            return
        except (OSError, subprocess.CalledProcessError):
            if attempt == 3:
                raise
            time.sleep(10 * (attempt + 1))
            assets.update(remote(path))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("accion", choices=["calcular", "subir", "verificar"])
    parser.add_argument("--mundo", type=Path, default=ROOT / "CatalunyaCraft-Completo")
    parser.add_argument("--trabajo", type=Path, default=ROOT / "publicacion")
    parser.add_argument("--repo")
    parser.add_argument("--tag")
    args = parser.parse_args()
    folder = args.trabajo.resolve()
    world = args.mundo.resolve()
    if args.accion == "verificar":
        for a in json.loads((folder / INDEX).read_text())["partes"]:
            check(
                re.fullmatch(r"CatalunyaCraft-\d{3}\.zip", a["nombre"]),
                "Nombre no válido",
            )
            check(
                digest(folder / a["nombre"]) == a["sha256"],
                "Parte incorrecta " + a["nombre"],
            )
        print("Todas las huellas coinciden.")
        return
    check(world.is_dir(), "No encuentro el mundo terminado en " + str(world))
    check(
        not folder.is_relative_to(world), "Elige una carpeta temporal fuera del mundo"
    )
    folder.mkdir(parents=True, exist_ok=True)
    check(
        shutil.disk_usage(folder).free > LIMIT + 300_000_000,
        "Reserva al menos 2,2 GB libres.",
    )
    upload = args.accion == "subir"
    if upload:
        check(
            re.fullmatch(r"[\w.-]+/[\w.-]+", args.repo or "")
            and re.fullmatch(r"[a-zA-Z0-9][\w.-]*", args.tag or ""),
            "Indica --repo usuario/repo --tag v1.0",
        )
        check(shutil.which("gh"), "Instala GitHub CLI y ejecuta gh auth login")
        print("Destino en borrador", args.repo, args.tag)
        path = draft(args.repo, args.tag)
        assets = remote(path)
    parts = []
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        for p, a in build(world, Path(temp)):
            print(p.name, round(a["bytes"] / 1e6, 2), "MB", flush=True)
            if upload:
                send(args.repo, args.tag, path, assets, p, a["sha256"])
            parts.append(a)
        idx = Path(temp) / INDEX
        idx.write_text(json.dumps({"partes": parts}, indent=2) + "\n")
        if upload:
            check(
                set(assets) <= {a["nombre"] for a in parts} | {INDEX},
                "Archivos adicionales en el borrador",
            )
            send(args.repo, args.tag, path, assets, idx, digest(idx))
        idx.replace(folder / INDEX)
    print(
        len(parts),
        "ZIP y un índice.",
        len(parts) + 1,
        "archivos.",
        round(sum(a["bytes"] for a in parts) / 1e9, 3),
        "GB comprimidos",
    )
    if upload:
        print("Subida verificada. La versión sigue en borrador.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("Interrumpido. Repite el comando para continuar.")
    except Exception as e:
        sys.exit("Detenido. " + str(e))
