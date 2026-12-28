"""Pruebas locales. No descargan ni modifican el mundo."""

import contextlib
import hashlib
import io
import struct
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import catalunya as c
from uniones import fill, review


class Test(unittest.TestCase):
    def setUp(self):
        stream = contextlib.redirect_stdout(io.StringIO())
        stream.__enter__()
        self.addCleanup(stream.__exit__, None, None, None)

    def test_origen(self):
        template = c.read(c.CONFIG / c.WORLD)
        self.assertEqual(len(template["areas"]), 31)
        self.assertEqual(template["scale"], 0.5)
        limits = list(
            map(
                float,
                (c.CONFIG / "esterri.txt")
                .read_text()
                .split()[0]
                .split("=")[1]
                .split(","),
            )
        )
        self.assertAlmostEqual((limits[0] + limits[2]) / 2, template["origin_lat"])
        self.assertAlmostEqual((limits[1] + limits[3]) / 2, template["origin_lon"])

    def test_viajes(self):
        import re

        folder = c.HERE / "datapacks/viajes/data/catalunya/function"
        links = set()
        for f in folder.glob("ayuda*.mcfunction"):
            links.update(re.findall(r"/function catalunya:([a-z0-9_]+)", f.read_text()))
        for name in links:
            self.assertTrue((folder / (name + ".mcfunction")).is_file(), name)
        self.assertEqual(len([s for s in links if not s.startswith("ayuda")]), 54)

    def test_desde_cero_aislado(self):
        import os
        import subprocess
        import sys

        with tempfile.TemporaryDirectory() as d:
            for args, path in [
                ([], Path(d)),
                (["--desde-cero"], Path(d) / "desde-cero"),
            ]:
                output = subprocess.check_output(
                    [sys.executable, str(c.HERE / "catalunya.py"), "plan", *args],
                    env=dict(os.environ, CC_HOME=d),
                    text=True,
                )
                self.assertIn(str(path / "CatalunyaCraft-Completo"), output)
                self.assertFalse((path / "avance/estado.json").exists())

    def test_cola_desde_cero(self):
        # La primera zona ocupa exactamente cuatro regiones. Ningún hueco ni doble conteo.
        grid = {(x, z) for x, z, _ in c.PLAN}
        seed = {(x, z) for x in (-1, 0) for z in (-1, 0)}
        self.assertTrue(seed <= grid)
        self.assertEqual(len(grid - seed) * 1024 + 4096, c.TOTAL)
        self.assertEqual(len(grid - seed), 32677)

    def test_recuperar_commit(self):
        # Simula un cierre tras mover un archivo, antes de actualizar el contador de avance.
        from contextlib import ExitStack

        with tempfile.TemporaryDirectory() as d, ExitStack() as stack:
            root = Path(d)
            for k, v in dict(
                WORK=root,
                ST=root / "estado.json",
                TX=root / "pendiente",
                W=root / "mundo",
            ).items():
                stack.enter_context(patch.object(c, k, v))
            c.put(c.W / "a", b"antes")
            c.put(c.TX / "archivos" / "b", b"despues")
            c.write(
                c.TX / "registro.json",
                dict(
                    state=dict(i=2),
                    files={"a": c.sha(c.W / "a"), "b": c.sha(c.TX / "archivos" / "b")},
                ),
            )
            c.replay()
            c.replay()
            self.assertEqual((c.W / "b").read_bytes(), b"despues")
            self.assertEqual(c.read(c.ST)["i"], 2)
            self.assertFalse(c.TX.exists())

    def test_base(self):
        m = c.index(15)
        self.assertEqual(
            [p["zip"] for p in m["parts"]], c.read(c.CONFIG / "paquetes.json")
        )
        files = [k for p in m["parts"] for k in p["files"]]
        self.assertEqual(set(files), set(m["files"]))
        self.assertEqual(len(files), len(set(files)))
        self.assertEqual(len(m["parts"]), 17)
        cells = {(x, z) for x, z, _ in c.PLAN}
        self.assertEqual(len(cells), 32681)
        self.assertEqual(len(cells), len(c.PLAN))
        self.assertTrue(
            all(
                25000 - 75000 <= x * 512
                and (x + 1) * 512 <= 25000 + 75000
                and 51000 - 75000 <= z * 512
                and (z + 1) * 512 <= 51000 + 75000
                for x, z in cells
            )
        )
        self.assertTrue(
            {k for k in files if k.startswith("region/")}
            <= {c.region(x, z) for x, z in cells}
        )

    def test_montaje(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            z = root / "Q.zip"
            b = b"contenido"
            with zipfile.ZipFile(z, "w") as f:
                f.writestr("Q/archivo", b)
            m = dict(
                name="base",
                files={"archivo": [hashlib.sha256(b).hexdigest(), len(b)]},
                parts=[dict(zip=z.name, prefix="Q", files=["archivo"], sha=c.sha(z))],
            )
            with patch("instalar.shutil.disk_usage") as space:
                space.return_value.free = 10**10
                self.assertTrue(c.run(root, root, m))
            self.assertEqual((root / "base/archivo").read_bytes(), b)

    def test_avisos(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "r.1.0.mca").touch()
            for material, diff in [
                ("water", 1),
                ("grass_block", 1),
                ("gray_concrete_powder", 3),
            ]:
                with patch(
                    "uniones.edge",
                    side_effect=[[(10, material)] * 512, [(10 + diff, material)] * 512],
                ):
                    self.assertTrue(review(root / "r.0.0.mca", root, True)[0][1] > 0)

    def test_herencia(self):
        with tempfile.TemporaryDirectory() as d:
            old = Path(d) / "q"
            new = Path(d) / "n"
            header = b"".join(struct.pack(">I", 256 * (2 + i) + 1) for i in range(1024))
            old.write_bytes(header[:4] + bytes(8188) + b"Q" * 4096)
            new.write_bytes(header + bytes(4096) + b"N" * 4194304)
            fill(old, new)
            self.assertEqual(c.filled(new), 1024)
            self.assertEqual(new.read_bytes()[8192:12288], b"Q" * 4096)

    def test_supervisor(self):
        with tempfile.TemporaryDirectory() as d:
            from contextlib import ExitStack

            root = Path(d)
            with ExitStack() as stack:
                for k, v in dict(
                    ROOT=root,
                    WORK=root / "avance",
                    ZIP=root / "paquetes",
                    ST=root / "st",
                    W=root / "w",
                    FINAL=root / "fin",
                    PAUSE=root / "pausa",
                ).items():
                    stack.enter_context(patch.object(c, k, v))
                c.W.mkdir()
                stack.enter_context(patch.object(c.sys, "argv", ["catalunya.py"]))
                stack.enter_context(patch.object(c, "memory", return_value=4000))
                stack.enter_context(patch.object(c.os, "killpg"))
                calls = stack.enter_context(patch.object(c.subprocess, "Popen"))
                calls.return_value.wait.side_effect = [-9, -9, 0, 0]

                def tick(n):
                    if n == 5:
                        c.PAUSE.touch()

                stack.enter_context(patch.object(c.time, "sleep", side_effect=tick))
                c.main()
                self.assertEqual(calls.call_count, 2)


if __name__ == "__main__":
    unittest.main()
