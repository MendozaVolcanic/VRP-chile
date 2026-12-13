"""S221: corre el piso B TAL COMO ESTÁ EN PRODUCCIÓN sobre las escenas OLI de Láscar de abril a junio de 2013.

POR QUÉ: compararlo con lo publicado por Layana et al. 2020 (p. 24 y Fig. 10: 372 W m-2 sr-1 um-1 en SWIR1 el
2013-04-28 y 193 en SWIR2 el 2013-05-14). Usa el mismo camino que el flujo diario: swir.lector_landsat.leer (lectura
por ventana de la caja de 10 km) y swir.correr.procesar (piso A y luego piso B con la máscara del piso A).
Además guarda los arreglos recortados en un .npz por escena (fuera del repo) para medir variantes sin volver a bajar.

Uso: python experiments/_s221_piso_b/lascar_2013_correr.py RUTA_ENV CARPETA_NPZ [ID_ESCENA ...]
"""
import json
import os
import sys
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

ESCENAS = [
    "LC08_L1TP_232076_20130402_20200912_02_T1",
    "LC08_L1TP_233076_20130412_20200913_02_T1",
    "LC08_L1TP_233076_20130428_20200912_02_T1",
    "LC08_L1TP_233076_20130514_20200913_02_T1",
    "LC08_L1TP_233076_20130530_20200913_02_T1",
    "LC08_L1TP_233076_20130615_20200912_02_T1",
]


def cargar_env(ruta):
    for linea in Path(ruta).read_text(encoding="utf-8").splitlines():
        if "=" in linea and not linea.lstrip().startswith("#"):
            k, v = linea.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


def main():
    cargar_env(sys.argv[1])
    carpeta = Path(sys.argv[2])
    carpeta.mkdir(parents=True, exist_ok=True)
    ids = sys.argv[3:] or ESCENAS
    from swir import correr, detector_piso_a, lector_landsat as L
    from swir.volcanes import por_nombre
    v = por_nombre("Lascar")
    with L.ClienteM2M() as cli:
        crudas = {e["id_escena"]: e for e in L.buscar(v, "2013-03-25", "2013-06-30", cliente=cli)}
        for did in ids:
            item = crudas[did]
            esc = L.leer(item, v, cliente=cli)
            reg = correr.procesar(esc, v)
            masc = detector_piso_a.ejecutar(esc.nir, esc.swir1, esc.swir2, esc.valido).caliente
            np.savez_compressed(
                carpeta / f"{did}.npz", nir=esc.nir, swir1=esc.swir1, swir2=esc.swir2, rad_nir=esc.rad_nir,
                rad_swir1=esc.rad_swir1, rad_swir2=esc.rad_swir2, tir_rad=esc.tir_rad, sat_nir=esc.saturado_nir,
                sat_swir1=esc.saturado_swir1, sat_swir2=esc.saturado_swir2, nube=esc.nube, valido=esc.valido,
                caliente_piso_a=masc, pixel_m=esc.pixel_m, plataforma=esc.plataforma,
                meta=json.dumps(esc.meta, default=str))
            a, b = reg["piso_a"] or {}, reg["piso_b"] or {}
            print(f"\n== {did} ({esc.fecha_utc}) elev_sol={esc.meta['SUN_ELEVATION']:.2f}")
            print(f"calidad: {json.dumps(reg['calidad'])}")
            print(f"piso A: n_pix_alerta={a.get('n_pix_alerta')}")
            for banda in ("swir1", "swir2", "tir"):
                print(f"piso B {banda}: {json.dumps(b.get(banda))}")
            print(f"piso B n_pix_dudosos_planck={b.get('n_pix_dudosos_planck')} advertencias={b.get('advertencias')}")


if __name__ == "__main__":
    main()
