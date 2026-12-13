#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Baja los despliegues de pages-deploy.yml día por día, para latencia.py --pages (preregistro S223).

POR QUÉ. latencia.py --bajar-pages pide `created>=desde-1` con --paginate, y la API de GitHub entrega como máximo
1000 runs por búsqueda filtrada (verificado 2026-12-13: total_count 1910, devueltos 1000). Al ritmo de ~35 despliegues
por día, una lectura tardía o la extensión perderían los runs más antiguos sin aviso, y `publicado()` asignaría a esas
pasadas un despliegue muy posterior (sesgo hacia ATRAS). Un día trae unos 35 a 60 runs, lejos del tope; aun así se
exige que cada día devuelva exactamente su total_count y menos de 1000, o el script sale con error.

Salida: el mismo formato que latencia.py::bajar_pages (lista de {id, created_at, updated_at, conclusion, head_sha})
y un pages_conteo.json con el conteo por día.
"""
import json
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

REPO = "MendozaVolcanic/VRP-chile"
URL = f"repos/{REPO}/actions/workflows/pages-deploy.yml/runs"
Q = ".workflow_runs[] | {id, created_at, updated_at, conclusion, head_sha}"


def gh(args):
    return subprocess.run(["gh", "api", "-X", "GET", URL] + args, capture_output=True, text=True, check=True).stdout


def main(desde_s, destino):
    d = date.fromisoformat(desde_s) - timedelta(days=1)          # igual que latencia.py: desde menos un día
    hoy = datetime.now(timezone.utc).date()
    runs, conteo = [], {}
    while d <= hoy:
        f = f"created={d.isoformat()}"
        total = int(gh(["-f", f, "-f", "per_page=1", "-q", ".total_count"]).strip())
        filas = [json.loads(l) for l in gh(["-f", f, "-f", "per_page=100", "--paginate", "-q", Q]).splitlines() if l.strip()]
        if total >= 1000 or len(filas) != total:
            sys.exit(f"ERROR {d}: total_count {total}, devueltos {len(filas)}")
        conteo[d.isoformat()] = total
        runs.extend(filas)
        d += timedelta(days=1)
    ids = [r["id"] for r in runs]
    if len(ids) != len(set(ids)):
        sys.exit("ERROR: runs duplicados entre días")
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(runs, indent=0), encoding="utf-8")
    (destino.parent / "pages_conteo.json").write_text(json.dumps({"por_dia": conteo, "total": len(runs)}, indent=1),
                                                       encoding="utf-8")
    print(f"{len(runs)} runs en {len(conteo)} días -> {destino}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
