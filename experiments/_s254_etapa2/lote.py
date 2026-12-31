"""S254: rehace la etapa 2 (enero a agosto de 2026) desde sus recortes, trozo por trozo, sin llenar el disco.

Por cada trozo: baja su artefacto de recortes (ya hecho en GitHub, no toca NASA), lo mide con _s172_retro_s251 (todo) y con el
brazo b750, guarda en D: sólo los recortes que piden las condiciones A y B (Suomi 375 y todo 750) y borra el resto. No publica
ni escribe en data/. Retomable: salta los trozos con LISTO.

Uso: python lote.py 1 3 5 ...
"""
import json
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
GUARDAR = re.compile(r"^VIIRS375__VNP02IMG")        # condición A; de 750 sólo las pasadas que el brazo b750 cambia
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8", "OMP_NUM_THREADS": "1"}


def corre(args, log):
    with open(log, "w", encoding="utf-8") as fh:
        return subprocess.run(args, cwd=RAIZ, env=ENV, stdout=fh, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL).returncode


def cambiadas_750(n):
    """{(volcán, archivo del recorte)} de las pasadas de 750 m que el recorte al cuadro mueve: se guardan para su control."""
    def carga(brazo):
        o = {}
        for f in (T / brazo / n).glob("compartido-*/*.json"):
            if f.name != "resumen.json":
                for r in json.loads(f.read_text(encoding="utf-8"))["records"]:
                    if r["sensor"].endswith("_750"):
                        o[f.stem, r["datetime_utc"], r["sensor"]] = (r.get("vrp_mw"), r.get("n_anomalous_pixels"), r["granule"])
        return o
    a, b = carga("main"), carga("b750")
    difiere = lambda x, y: x[1] != y[1] or abs((x[0] or 0) - (y[0] or 0)) > 0.002
    return {(k[0], f"VIIRS750__{a[k][2]}.npz") for k in a if k in b and difiere(a[k], b[k])}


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
        for intento in range(8):      # con espera: un corte de red no debe saltarse los trozos que faltan
            rc = corre(["gh", "run", "download", RUN, "--repo", "MendozaVolcanic/VRP-chile",
                        "-n", orig.name.replace("compartido", "recortes"), "-D", str(rec)], T / "log" / f"bajar{n}.txt")
            if rc == 0:
                break
            shutil.rmtree(rec, ignore_errors=True)
            time.sleep(min(30 * 2 ** intento, 600))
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
        cambiadas = cambiadas_750(n)
        for f in rec.rglob("*.npz"):
            if GUARDAR.match(f.name) or (f.parent.name, f.name) in cambiadas:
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
