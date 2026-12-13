"""S221: corre el piso B de producción en las fechas con valor publicado en Layana et al. 2020 (además de Láscar 2013).

POR QUÉ: un solo caso no basta para hablar de concordancia. El paper publica radiancias SWIR1 y SWIR2 con fecha para
Villarrica (p. 20, Fig. 7) y para Láscar en 2015, 2016 y 2019 (p. 24, Fig. 10). Se buscan en USGS M2M las escenas
OLI (Colección 2, nivel 1) de cada fecha que contienen al volcán y se corren con swir.correr.procesar, igual que el
flujo diario; los arreglos recortados se guardan en .npz fuera del repo.

Uso: python experiments/_s221_piso_b/casos_publicados_correr.py RUTA_ENV CARPETA_NPZ VOLCAN FECHA [FECHA ...]
(FECHA en AAAA-MM-DD).
"""
import json
import os
import sys
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))


def cargar_env(ruta):
    for linea in Path(ruta).read_text(encoding="utf-8").splitlines():
        if "=" in linea and not linea.lstrip().startswith("#"):
            k, v = linea.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


def guardar(carpeta, esc, masc):
    np.savez_compressed(
        carpeta / f"{esc.id_escena}.npz", nir=esc.nir, swir1=esc.swir1, swir2=esc.swir2, rad_nir=esc.rad_nir,
        rad_swir1=esc.rad_swir1, rad_swir2=esc.rad_swir2, tir_rad=esc.tir_rad, sat_nir=esc.saturado_nir,
        sat_swir1=esc.saturado_swir1, sat_swir2=esc.saturado_swir2, nube=esc.nube, valido=esc.valido,
        caliente_piso_a=masc, pixel_m=esc.pixel_m, plataforma=esc.plataforma, meta=json.dumps(esc.meta, default=str))


def main():
    cargar_env(sys.argv[1])
    carpeta = Path(sys.argv[2])
    carpeta.mkdir(parents=True, exist_ok=True)
    volcan, fechas = sys.argv[3], sys.argv[4:]
    from swir import correr, detector_piso_a, lector_landsat as L
    from swir.volcanes import por_nombre
    v = por_nombre(volcan)
    print(f"{volcan}: centro de caja lat {v['lat']} lon {v['lon']} semilado {v['semilado_km']} km")
    with L.ClienteM2M() as cli:
        for f in fechas:
            items = L.buscar(v, f, f, cliente=cli)
            if not items:
                print(f"\n== {f}: sin escena OLI de Colección 2 nivel 1 que contenga al volcán")
                continue
            for item in items:
                try:
                    esc = L.leer(item, v, cliente=cli)
                except Exception as exc:  # una escena que no se lee no tumba las demás; se informa
                    print(f"\n== {item['id_escena']}: NO SE LEYÓ ({type(exc).__name__}: {exc})")
                    continue
                reg = correr.procesar(esc, v)
                masc = detector_piso_a.ejecutar(esc.nir, esc.swir1, esc.swir2, esc.valido).caliente
                guardar(carpeta, esc, masc)
                a, b = reg["piso_a"] or {}, reg["piso_b"] or {}
                print(f"\n== {esc.id_escena} ({esc.fecha_utc}) elev_sol={esc.meta['SUN_ELEVATION']:.2f}")
                print(f"calidad: {json.dumps(reg['calidad'])}")
                print(f"piso A: n_pix_alerta={a.get('n_pix_alerta')}")
                for banda in ("swir1", "swir2", "tir"):
                    print(f"piso B {banda}: {json.dumps(b.get(banda))}")
                print(f"piso B n_pix_dudosos_planck={b.get('n_pix_dudosos_planck')} "
                      f"advertencias={b.get('advertencias')}")


if __name__ == "__main__":
    main()
