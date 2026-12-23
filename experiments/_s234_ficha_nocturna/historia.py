"""S234. Carga histórica de la ficha nocturna, una sola vez y en local.

Uso: python experiments/_s234_ficha_nocturna/historia.py <carpeta landsat_noche de S232> <.env con USGS> <VRP_GLOBAL_ARCHIVE_2025.csv>
1. Siembra las noches de Villarrica que S232 ya leyó, desde sus recortes locales (no gasta cuota de USGS).
2. Pide a USGS las que faltan, por tramos y con una sola sesión a la vez. Antes de cada tramo mira que no corran
   laboratorio-nhi.yml ni swir-diario.yml (comparten la cuenta); si corren, espera. Ante el límite de USGS, para.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from swir import noche_landsat as nl  # noqa: E402
from swir.lector_landsat import ClienteM2M, describir_id  # noqa: E402

TRAMOS = [("2022-09-02", "2023-04-30"), ("2023-05-01", "2024-12-31"), ("2025-01-01", "2025-06-30"), ("2025-07-01", "2025-12-31"),
          ("2026-01-01", "2026-04-30"), ("2026-05-01", "2026-08-31"), ("2026-09-01", "2026-12-23")]


def sembrar(c, cfg):
    geo, carpeta = nl.cargar_geometria(), RAIZ / nl.SALIDA
    serie = nl.leer_serie(carpeta); ya = {t["id"] for t in serie["tomas"]}
    for p in sorted((c / "recortes").glob("*.npz")):
        if p.stem in ya:
            continue
        d, i = np.load(p), describir_id(p.stem); f = p.stem.split("_")[3]
        t = nl.armar_toma(p.stem, i["plataforma"].lower(), i["categoria"], f"{f[:4]}-{f[4:6]}-{f[6:]}T{str(d['hora'])[:8]}Z",
                          nl.medir(d["b7"], d["b10"], geo))
        nl.guardar_recortes(d["b7"], geo, carpeta, p.stem); serie["tomas"].append(t)
    nl.cerrar(cfg, serie, carpeta, RAIZ, sys.argv[3])
    print("sembradas", len(serie["tomas"]), flush=True)


def ocupado():
    for wf in ("laboratorio-nhi.yml", "swir-diario.yml"):
        r = subprocess.run(["gh", "run", "list", "--workflow", wf, "-L", "5", "--json", "status", "-R", "MendozaVolcanic/VRP-chile"],
                           capture_output=True, text=True, check=True)
        if any(x["status"] != "completed" for x in json.loads(r.stdout)):
            return wf
    return None


def main():
    cfg = nl.cargar_config(); sembrar(Path(sys.argv[1]), cfg)
    for linea in open(sys.argv[2], encoding="utf-8"):
        if "=" in linea and not linea.lstrip().startswith("#"):
            k, v = linea.strip().split("=", 1); os.environ.setdefault(k.strip(), v.strip().strip("\"'"))
    for a, b in TRAMOS:
        while (w := ocupado()):
            print("espera:", w, flush=True); time.sleep(60)
        with ClienteM2M() as cli:
            rc = nl.correr(cfg, a, b, RAIZ, cli)
        print("tramo", a, b, "rc", rc, flush=True)
        if "RATE_LIMIT" in (RAIZ / nl.SALIDA / "serie.json").read_text(encoding="utf-8").upper():
            print("límite de USGS: se detiene"); return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
