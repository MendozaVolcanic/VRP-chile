# -*- coding: utf-8 -*-
"""S230, laboratorio (perfil experimental): recortes Sentinel-2 L1C de Cordón Caulle con las clases NHI por píxel.

POR QUÉ: el VRP nocturno de VIIRS (píxel de 375 m) no separa los campos geotermales chicos. Sentinel-2 tiene píxel de
20 m en B8A, B11 y B12, pero es de día: mide luz solar reflejada más la emisión de lo caliente. A 2,2 µm la emisión de un
suelo a ~100 °C es despreciable frente a la luz reflejada (Planck), así que el NHI sólo puede marcar superficies
de cientos de grados (lava, fumarolas muy calientes, incendios) o falsos positivos de reflectancia (nieve, nube,
superficies brillantes). Se mide igual en las cinco zonas y en discos de control del flanco para separar una cosa de
la otra.

Método NHI: el de la herramienta NHI de Genzano et al. 2020 (Remote Sens. 12:3232) para Sentinel-2, copiado de su
fuente GEE v1.5 (D:/vrp-trabajo/temporales/citas_repos/NHI-v1/nhi_tool_source.js, funciones radiance, TEST_MISS_REG,
NHI_SWIR_S2, NHI_SWNIR_S2, EXTREME_PIXEL_S2), sobre radiancia TOA (W m-2 sr-1 um-1) del L1C:
  NHI_SWIR = (L2200 - L1600)/(L2200 + L1600); NHI_SWNIR = (L1600 - L800)/(L1600 + L800); MR = (L2200 - L800)/(L2200 + L800)
  A (NHI_SWIR_S2):  NHI_SWIR > 0 y no B y L2200 > 2 y L703 < 90 y MR > -0,6
  B (NHI_SWNIR_S2): NHI_SWNIR > 0 y L800 > 10 y L2200 > 2 y L703 < 70 y MR > -0,3
  C (EXTREME_PIXEL_S2): no A y no B y L1600 >= 70 y L703 < 70
Clases de intensidad (inferidas, no leídas de una fuente: la leyenda de la lámina de referencia dice «low-medium, high,
extreme» y el NHI de Marchese et al. 2019 asocia NHI_SWIR a calor de menor temperatura y NHI_SWNIR a mayor):
  1 = baja-media (A), 2 = alta (B), 3 = extrema (C).
Diferencia con la herramienta: en GEE el ángulo solar es el medio de la tesela; aquí el interpolado en la caja
(swir/lector_s2.py); el efecto en cos(cenit) es de décimas de grado.

Uso: python -I bajar_nhi.py <carpeta_salida> <desde AAAA-MM-DD> <hasta> [procesos]
"""
import io, json, os, sys, time, traceback
from concurrent.futures import ProcessPoolExecutor
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
VOLCAN = {"nombre": "PuyehueCordonCaulle", "lat": -40.498, "lon": -72.200, "semilado_km": 7.0}  # cubre las 5 zonas
# Control positivo: S2_VOLCAN='{"nombre": "Villarrica", "lat": ..., "lon": ..., "semilado_km": 2}' (JSON) cambia la caja.
if os.environ.get("S2_VOLCAN"):
    VOLCAN = json.loads(os.environ["S2_VOLCAN"])


def nhi_clases(L703, L800, L1600, L2200):
    with np.errstate(invalid="ignore", divide="ignore"):
        swir = (L2200 - L1600) / (L2200 + L1600)
        swnir = (L1600 - L800) / (L1600 + L800)
        mr = (L2200 - L800) / (L2200 + L800)
        B = (swnir > 0) & (L800 > 10) & (L2200 > 2) & (L703 < 70) & (mr > -0.3)
        A = (swir > 0) & ~B & (L2200 > 2) & (L703 < 90) & (mr > -0.6)
        C = ~A & ~B & (L1600 >= 70) & (L703 < 70)
    c = np.zeros(L800.shape, np.uint8)
    c[A] = 1
    c[B] = 2
    c[C] = 3
    return c


def una(args):
    item, out = args
    from swir import lector_s2 as L
    dest = os.path.join(out, item["id_escena"] + ".npz")
    if os.path.exists(dest):
        return item["id_escena"], "ya", 0
    t = time.time()
    for k in range(3):
        try:
            e = L.leer(item, VOLCAN)
            m = e.meta
            cl = nhi_clases(m["rad_rededge"], e.rad_nir, e.rad_swir1, e.rad_swir2)
            cl[~e.valido] = 0
            np.savez_compressed(dest + ".tmp.npz", clase=cl, valido=e.valido,
                                nube=e.nube if e.nube is not None else np.zeros(cl.shape, bool),
                                rad703=m["rad_rededge"].astype(np.float32), rad800=e.rad_nir.astype(np.float32),
                                rad1600=e.rad_swir1.astype(np.float32), rad2200=e.rad_swir2.astype(np.float32),
                                sat1600=e.saturado_swir1, sat2200=e.saturado_swir2,
                                transform=np.array(e.transform), crs=e.crs, fecha_utc=e.fecha_utc,
                                plataforma=e.plataforma, zenit_sol=m["zenit_sol_deg"], baseline=m["baseline"],
                                frac_nieve_caja=np.nan if m["frac_nieve_caja"] is None else m["frac_nieve_caja"])
            os.replace(dest + ".tmp.npz", dest)
            return item["id_escena"], f"ok {cl.shape} A {int((cl == 1).sum())} B {int((cl == 2).sum())} C {int((cl == 3).sum())}", time.time() - t
        except Exception as ex:
            msg = f"ERROR {type(ex).__name__}: {str(ex)[:200]}"
            if "fuera de la huella" in str(ex):
                return item["id_escena"], msg, time.time() - t
            time.sleep(10 * (k + 1))
    return item["id_escena"], msg, time.time() - t


def main():
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
    from swir import lector_s2 as L
    out, desde, hasta = sys.argv[1], sys.argv[2], sys.argv[3]
    npro = int(sys.argv[4]) if len(sys.argv) > 4 else 4
    lim = int(os.environ.get("S2_MAX", "100000"))
    os.makedirs(out, exist_ok=True)
    items = L.buscar(VOLCAN, desde, hasta)[:lim]
    json.dump([{k: v for k, v in i.items() if k != "geometria"} for i in items],
              open(os.path.join(out, "_items.json"), "w", encoding="utf-8"), indent=0)
    print(f"{len(items)} tomas {desde} a {hasta}; {npro} procesos", flush=True)
    log = io.open(os.path.join(out, "_bajar_log.txt"), "a", encoding="utf-8")
    with ProcessPoolExecutor(max_workers=npro) as ex:
        for i, msg, dt in ex.map(una, [(it, out) for it in items], chunksize=1):
            s = f"{time.strftime('%H:%M:%S')} {i} {msg} {dt:.0f} s"
            print(s, flush=True)
            print(s, file=log, flush=True)


if __name__ == "__main__":
    main()
