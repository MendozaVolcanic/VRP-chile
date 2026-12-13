"""S221: variantes del piso B sobre los .npz guardados, para explicar la diferencia con lo publicado por Layana 2020.

POR QUÉ: el piso B de producción difiere del paper en cuatro decisiones declaradas (sin ojo humano, mediana, radiancia
en vez de DN, parámetros atmosféricos fijos). Cada variante cambia UNA de ellas y deja el resto como en producción,
para atribuir la diferencia a la decisión que la causa y no adivinarla.

Variantes (cada una sobre el mismo .npz):
- prod: detector_piso_b.medir con la máscara del piso A (lo que corre a diario).
- zona_R: candidatos = todo píxel válido y sin nube a menos de R km del centroide de la máscara del piso A (emula a
  una persona que marca la zona anómala entera en vez de los píxeles del piso A); fondo = el resto de la caja.
  Si el piso A no marcó nada, se usa el píxel de mayor exceso SWIR2 de la caja como centro (se avisa).
- media: como prod, pero cociente de fondo por media de cocientes (lo que dice el paper, «average»).
- dn: como prod, pero las Ec. 8 a 10 en DN (lo que imprime el paper); la radiancia térmica publicada es ML x DN
  térmico (el offset AL se cancela en la resta de la Ec. 8 sólo si se escala; ver INFORME).
- satcon: candidatos = piso A más los píxeles con bandera de saturación (SWIR1 o SWIR2) 8-conexos a su cúmulo, con
  sat_lmax (el centro de una lava con SWIR reseteado no pasa las pruebas del piso A y una persona sí lo marcaría).
- sat_lmax: como prod, pero todo píxel con bandera de saturación de USGS (QA_RADSAT) en SWIR1 o SWIR2 toma la
  radiancia de saturación de su banda, 65535 x ML + AL (Layana 2020 §2.6, p. 9: «rebuild» del píxel saturado con
  el valor saturado, 65.536 en OLI). El paper lo pide para el píxel que el sensor resetea a cero; aquí se mide qué
  pasa si se aplica a toda bandera de saturación.
Uso: python experiments/_s221_piso_b/variantes.py ARCHIVO.npz [ARCHIVO.npz ...]
"""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from swir import detector_piso_b as B  # noqa: E402


def escena(z):
    meta = json.loads(str(z["meta"]))
    return SimpleNamespace(
        valido=z["valido"], nube=z["nube"], saturado_nir=z["sat_nir"], saturado_swir1=z["sat_swir1"],
        saturado_swir2=z["sat_swir2"], rad_nir=z["rad_nir"], rad_swir1=z["rad_swir1"], rad_swir2=z["rad_swir2"],
        tir_rad=z["tir_rad"], plataforma=str(z["plataforma"]), meta=meta, pixel_m=float(z["pixel_m"])), meta


def resumen(b):
    s1, s2, t = b["swir1"] or {}, b["swir2"] or {}, b["tir"] or {}
    return (f"S1 {s1.get('n_pix')} px {s1.get('radiancia_w_m2_sr_um')} | S2 {s2.get('n_pix')} px "
            f"{s2.get('radiancia_w_m2_sr_um')} | TIR {t.get('n_pix')} px {t.get('radiancia_w_m2_sr_um')} "
            f"Tb {t.get('tb_max_k')} Q {t.get('flujo_radiativo_mw')} MW | dudosos {b.get('n_pix_dudosos_planck')} "
            f"| {','.join(b.get('advertencias') or [])}")


def zona(esc, masc, r_km):
    forma = masc.shape
    yy, xx = np.indices(forma)
    if masc.any():
        cy, cx = yy[masc].mean(), xx[masc].mean()
        aviso = ""
    else:
        e2 = np.where(esc.valido & ~esc.nube, esc.rad_swir2 - esc.rad_nir * np.nanmedian(esc.rad_swir2 / esc.rad_nir), -np.inf)
        cy, cx = np.unravel_index(np.nanargmax(e2), forma)
        aviso = " (sin piso A: centro en el mayor exceso SWIR2)"
    r_pix = r_km * 1000.0 / esc.pixel_m
    return ((yy - cy) ** 2 + (xx - cx) ** 2 <= r_pix ** 2) & esc.valido & ~esc.nube, aviso


def variante_media(esc, masc):
    orig = B.cociente_fondo

    def media(swir, nir, no_termico):
        swir = np.asarray(swir, dtype=np.float64)
        nir = np.asarray(nir, dtype=np.float64)
        sel = np.asarray(no_termico, dtype=bool) & (nir > 0) & np.isfinite(swir) & np.isfinite(nir)
        return float(np.mean(swir[sel] / nir[sel])) if sel.any() else float("nan")
    B.cociente_fondo = media
    try:
        return B.medir(esc, masc)
    finally:
        B.cociente_fondo = orig


def variante_dn(esc, meta, masc):
    """Ec. 8 a 10 en DN: DN = (L - AL) / ML; la radiancia térmica que se publica es ML x DN térmico."""
    ml, al = meta["ML"], meta["AL"]
    dn = {b: (getattr(esc, f"rad_{b}") - al[b]) / ml[b] for b in ("nir", "swir1", "swir2")}
    esc_dn = SimpleNamespace(**{**vars(esc), "rad_nir": dn["nir"], "rad_swir1": dn["swir1"], "rad_swir2": dn["swir2"],
                                "tir_rad": None})
    b = B.medir(esc_dn, masc)
    for banda in ("swir1", "swir2"):
        if b[banda] and b[banda]["radiancia_w_m2_sr_um"] is not None:
            b[banda]["radiancia_w_m2_sr_um"] = round(b[banda]["radiancia_w_m2_sr_um"] * ml[banda], 3)
    return b


def variante_sat_lmax(esc, meta, masc):
    ml, al = meta["ML"], meta["AL"]
    nuevo = {}
    for b, sat in (("swir1", esc.saturado_swir1), ("swir2", esc.saturado_swir2)):
        r = np.array(getattr(esc, f"rad_{b}"), dtype=np.float64)
        r[np.asarray(sat, dtype=bool)] = 65535 * ml[b] + al[b]
        nuevo[f"rad_{b}"] = r
    return B.medir(SimpleNamespace(**{**vars(esc), **nuevo}), masc)


def sat_conexos(esc, masc):
    """Máscara del piso A más los píxeles con bandera de saturación en SWIR1 o SWIR2 8-conexos a ella (iterado)."""
    from scipy import ndimage
    sat = (np.asarray(esc.saturado_swir1, bool) | np.asarray(esc.saturado_swir2, bool)) & esc.valido
    union = np.asarray(masc, bool) | sat
    lab, _ = ndimage.label(union, structure=np.ones((3, 3), dtype=bool))
    ids = np.unique(lab[np.asarray(masc, bool)])
    return np.isin(lab, ids[ids > 0])


def main():
    for ruta in sys.argv[1:]:
        z = np.load(ruta)
        esc, meta = escena(z)
        masc = z["caliente_piso_a"]
        print(f"\n== {Path(ruta).stem}  piso A {int(masc.sum())} px  elev_sol {meta['SUN_ELEVATION']:.2f}")
        print(f"prod      : {resumen(B.medir(esc, masc))}")
        for r in (0.3, 0.5, 1.0):
            m, aviso = zona(esc, masc, r)
            print(f"zona_{r:<4} : {resumen(B.medir(esc, m))}  [{int(m.sum())} cand]{aviso}")
        print(f"media     : {resumen(variante_media(esc, masc))}")
        print(f"dn        : {resumen(variante_dn(esc, meta, masc))}")
        print(f"sat_lmax  : {resumen(variante_sat_lmax(esc, meta, masc))}")
        m3, _ = zona(esc, masc, 0.3)
        print(f"zona+sat  : {resumen(variante_sat_lmax(esc, meta, m3))}  [zona 0,3 km con sat_lmax]")
        mc = sat_conexos(esc, masc)
        print(f"satcon    : {resumen(variante_sat_lmax(esc, meta, mc))}  [{int(mc.sum())} cand: piso A + saturados conexos, sat_lmax]")


if __name__ == "__main__":
    main()
