"""S254: rehace la etapa 2 (enero a agosto de 2026) desde sus recortes, trozo por trozo, sin llenar el disco.

Por cada trozo: baja su artefacto de recortes (ya hecho en GitHub, no toca NASA), lo mide con _s172_retro_s251 (todo) y con el
brazo b750, guarda en D: sólo los recortes que piden las condiciones A y B (Suomi 375 y todo 750) y borra el resto. No publica
ni escribe en data/. Retomable: salta los trozos con LISTO.

Uso: python lote.py 1 3 5 ...
"""
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
T = Path("C:/vrp-trabajo/temporales/s254/etapa2")
D = Path("D:/claude/vrp-chile/vrp-trabajo/s254_etapa2/rec")
RUN = "52588700314"
GUARDAR = re.compile(r"^(VIIRS375__VNP02IMG|VIIRS750__)")
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8", "OMP_NUM_THREADS": "1"}


def corre(args, log):
    with open(log, "w", encoding="utf-8") as fh:
        return subprocess.run(args, cwd=RAIZ, env=ENV, stdout=fh, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL).returncode


def main(ids):
    for n in ids:
        if (T / "listo" / n).exists():
            continue
        libre = min(shutil.disk_usage(x).free for x in ("C:/", "D:/")) / 1e9
        if libre < 3.5:
            sys.exit(f"PARO: quedan {libre:.1f} GB")
        orig, = (T / "orig").glob(f"compartido-{n}-*")
        rec, t0 = T / "rec" / n, time.time()
        shutil.rmtree(rec, ignore_errors=True)
        for intento in range(3):
            rc = corre(["gh", "run", "download", RUN, "--repo", "MendozaVolcanic/VRP-chile",
                        "-n", orig.name.replace("compartido", "recortes"), "-D", str(rec)], T / "log" / f"bajar{n}.txt")
            if rc == 0:
                break
            shutil.rmtree(rec, ignore_errors=True)
        if rc:
            print(f"{n}: no bajó", flush=True)
            continue
        codigos = {}
        for brazo, guion in (("main", "scripts/rehacer_desde_recortes.py"), ("b750", "experiments/_s254_etapa2/b750.py")):
            salida = T / brazo / n
            shutil.rmtree(salida, ignore_errors=True)
            extra = ["--profile", "_s172_retro_s251"] if brazo == "main" else []
            codigos[brazo] = corre([sys.executable, guion, *extra, "--recortes", str(rec), "--original", str(orig),
                                    "--salida", str(salida), "--procesos", "2"], T / "log" / f"{brazo}{n}.txt")
        for f in rec.rglob("*.npz"):
            if GUARDAR.match(f.name):
                destino = D / n / f.parent.name / f.name
                destino.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(f, destino)
        shutil.rmtree(rec)
        if codigos["main"] in (0, 3) and codigos["b750"] in (0, 3):
            (T / "listo" / n).touch()
        print(f"{time.strftime('%H:%M:%S', time.gmtime())}Z trozo {n} {codigos} {time.time() - t0:.0f} s libre {libre:.1f} GB", flush=True)


if __name__ == "__main__":
    for d in ("listo", "log", "rec", "main", "b750"):
        (T / d).mkdir(parents=True, exist_ok=True)
    main(sys.argv[1:])
