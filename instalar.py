"""Montaje reanudable desde catalunya.py."""

import hashlib
import os
import shutil
import tempfile
import zipfile


def sha(f):
    with f.open("rb") as s:
        return hashlib.file_digest(s, "sha256").hexdigest()


def run(source, folder, manifest):
    end = folder / manifest["name"]
    tmp = folder / (manifest["name"] + ".parcial")
    if end.exists():
        raise SystemExit("Ya existe la partida de destino. Elige otra carpeta.")
    tmp.mkdir(parents=True, exist_ok=True)
    if tmp.is_symlink():
        raise SystemExit("No se permiten enlaces en el destino provisional.")
    complete = set()
    for path in tmp.rglob("*"):
        if path.is_symlink():
            raise SystemExit("Enlace inesperado en el destino.")
        if not path.is_file():
            continue
        name = path.relative_to(tmp).as_posix()
        if name not in manifest["files"] or sha(path) != manifest["files"][name][0]:
            raise SystemExit("Archivo inesperado o alterado. Revisa " + str(path))
        complete.add(name)
    missing = sum(
        size for name, (_, size) in manifest["files"].items() if name not in complete
    )
    if shutil.disk_usage(folder).free < missing + 1_000_000_000:
        raise SystemExit("Espacio insuficiente para el mundo instalado.")
    for part in manifest["parts"]:
        needed = set(part["files"]) - complete
        if not needed:
            continue
        f = source / part["zip"]
        if not f.exists():
            print("Progreso conservado. Falta", f.name, "en", source)
            print("Añade ese paquete y vuelve a ejecutar el instalador.")
            return False
        if sha(f) != part["sha"]:
            raise SystemExit("Descarga dañada o incorrecta. Revisa " + f.name)
        with zipfile.ZipFile(f) as z:
            for name in sorted(needed):
                if (
                    any(v in ("", "..", ".") for v in name.split("/"))
                    or ":" in name
                    or chr(92) in name
                ):
                    raise ValueError(name)
                dst = tmp / name
                dst.parent.mkdir(parents=True, exist_ok=True)
                b = z.read(part["prefix"] + "/" + name)
                if hashlib.sha256(b).hexdigest() != manifest["files"][name][0]:
                    raise ValueError(name)
                with tempfile.NamedTemporaryFile(
                    dir=folder, delete=False, prefix=".instalando-"
                ) as h:
                    h.write(b)
                os.replace(h.name, dst)
                complete.add(name)
        print("Verificado e instalado", f.name, flush=True)
    if complete != set(manifest["files"]):
        raise ValueError("Faltan archivos")
    if end.exists():
        raise FileExistsError(end)
    tmp.rename(end)
    print("Mundo completo en", end)
    return True
