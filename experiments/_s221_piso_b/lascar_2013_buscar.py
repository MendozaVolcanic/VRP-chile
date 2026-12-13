"""S221: escenas Landsat de Láscar entre abril y mayo de 2013 (caso publicado por Layana et al. 2020, p. 24, Fig. 10).

POR QUÉ: el piso B se compara con lo que publicó su autora (372 W m-2 sr-1 um-1 en SWIR1 el 2013-04-28; 193 en
SWIR2 el 2013-05-14). El paper no dice el sensor; en esas fechas operaban ETM+ (Landsat 7) y OLI (Landsat 8). Se
listan las dos colecciones de USGS M2M (Colección 2, nivel 1) para saber qué escenas existen.

Uso: python experiments/_s221_piso_b/lascar_2013_buscar.py RUTA_ENV [DESDE HASTA]  (archivo con USGS_USERNAME y USGS_M2M_TOKEN;
los valores nunca se imprimen). Salida: lascar_2013_buscar_salida.txt (se escribe a mano con tee).
"""
import os
import sys
from pathlib import Path

DESDE, HASTA = "2013-03-01", "2013-06-30"
RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))


def cargar_env(ruta):
    for linea in Path(ruta).read_text(encoding="utf-8").splitlines():
        if "=" in linea and not linea.lstrip().startswith("#"):
            k, v = linea.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


def main():
    global DESDE, HASTA
    cargar_env(sys.argv[1])
    if len(sys.argv) > 3:
        DESDE, HASTA = sys.argv[2], sys.argv[3]
    from swir import lector_landsat as L
    from swir.recorte import contiene, limites_latlon
    from swir.volcanes import por_nombre
    v = por_nombre("Lascar")
    print(f"Lascar centro de caja: lat {v['lat']} lon {v['lon']} semilado {v['semilado_km']} km")
    with L.ClienteM2M() as cli:
        for ds in ("landsat_etm_c2_l1", "landsat_ot_c2_l1"):
            lon0, lat0, lon1, lat1 = limites_latlon(v["lat"], v["lon"], v["semilado_km"])
            filtro = {"acquisitionFilter": {"start": DESDE, "end": HASTA},
                      "spatialFilter": {"filterType": "mbr", "lowerLeft": {"latitude": lat0, "longitude": lon0},
                                        "upperRight": {"latitude": lat1, "longitude": lon1}}}
            r = cli._post("scene-search", {"datasetName": ds, "maxResults": 1000, "sceneFilter": filtro,
                                           "metadataType": "full"}) or {}
            res = sorted(r.get("results", []), key=lambda e: e.get("displayId", "").split("_")[3])
            print(f"\n== {ds}: {len(res)} escenas {DESDE} a {HASTA} que tocan la caja")
            for e in res:
                did = e.get("displayId", "")
                dn = L._metadato(e, "Day/Night Indicator")
                cont = contiene(e["spatialCoverage"], v["lon"], v["lat"]) if e.get("spatialCoverage") else None
                print(f"{did}  nube_escena={e.get('cloudCover')}  dia_noche={dn}  contiene_volcan={cont}")


if __name__ == "__main__":
    main()
