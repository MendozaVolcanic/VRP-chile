"""S221: tabla única de los casos publicados por Layana et al. 2020 contra el piso B (producción y variantes).

POR QUÉ: todas las cifras de la comparación del informe y de la ficha salen de aquí (regla del proyecto: ningún
número transcrito a mano). Lee los .npz guardados por lascar_2013_correr.py y casos_publicados_correr.py (escenas OLI
recortadas) y corre swir.detector_piso_b.medir con el código del árbol (S221: banda 10 sin 0,29; el SWIR no cambia).

Valores publicados y su fuente:
- «fig»: barra de la Fig. 10A o 10B (p. 26) medida por digitalizar_fig10.py y fechada por comparar_fig10.py.
- «texto»: cifra con fecha en el texto (p. 20 Villarrica; p. 24 Láscar). El texto de la p. 24 da 372 (SWIR1) el
  2013-04-28 y 193 (SWIR2) el 2013-05-14; la figura pone la barra de 193 el 04-28 y la de SWIR1 recortada (>=249) el
  05-14. Aquí se compara con la figura y se anota el texto.
Variantes: prod (lo que corre), sat (píxeles con bandera de saturación a la radiancia de saturación, Layana §2.6),
satcon (sat más los saturados 8-conexos al piso A como candidatos), zona03 (todo píxel a 0,3 km del piso A como
candidato), media (cociente de fondo por media, como dice el paper) y dn (Ec. 8 a 10 en DN). Ver variantes.py.

Uso: python experiments/_s221_piso_b/tabla_publicados.py CARPETA_NPZ
"""
import math
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI.parents[1]))

import variantes as V  # noqa: E402
from swir import detector_piso_b as B  # noqa: E402

# (volcán, escena, banda, valor publicado, fuente). None = sin valor publicado para esa banda.
CASOS = [
    ("Lascar", "LC08_L1TP_232076_20130402_20200912_02_T1", "swir1", 50.3, "fig"),
    ("Lascar", "LC08_L1TP_232076_20130402_20200912_02_T1", "swir2", 158.9, "fig"),
    ("Lascar", "LC08_L1TP_233076_20130412_20200913_02_T1", "swir1", 0.0, "fig (sin barra)"),
    ("Lascar", "LC08_L1TP_233076_20130412_20200913_02_T1", "swir2", 0.0, "fig (sin barra)"),
    ("Lascar", "LC08_L1TP_233076_20130428_20200912_02_T1", "swir1", 99.2, "fig (texto: 372)"),
    ("Lascar", "LC08_L1TP_233076_20130428_20200912_02_T1", "swir2", 192.7, "fig (texto: 193 el 05-14)"),
    ("Lascar", "LC08_L1TP_233076_20130514_20200913_02_T1", "swir1", 249.0, "fig >=249 recortada (texto: 372 el 04-28)"),
    ("Lascar", "LC08_L1TP_233076_20130514_20200913_02_T1", "swir2", 119.1, "fig (texto: 193)"),
    ("Lascar", "LC08_L1TP_233076_20130530_20200913_02_T1", "swir1", 67.2, "fig"),
    ("Lascar", "LC08_L1TP_233076_20130530_20200913_02_T1", "swir2", 156.2, "fig"),
    ("Lascar", "LC08_L1TP_233076_20130615_20200912_02_T1", "swir1", 0.0, "fig (sin barra)"),
    ("Lascar", "LC08_L1TP_233076_20130615_20200912_02_T1", "swir2", 0.0, "fig (sin barra)"),
    ("Lascar", "LC08_L1TP_233076_20150402_20200909_02_T1", "swir1", 0.0, "texto p. 24"),
    ("Lascar", "LC08_L1TP_233076_20160303_20200907_02_T1", "swir2", 190.0, "texto p. 24"),
    ("Lascar", "LC08_L1TP_233076_20160522_20200906_02_T1", "swir1", 183.0, "texto p. 24"),
    ("Villarrica", "LC08_L1TP_232087_20160616_20200906_02_T1", "swir1", 17.0, "texto p. 20"),
    ("Villarrica", "LC08_L1TP_232087_20160616_20200906_02_T1", "swir2", 49.0, "texto p. 20"),
    ("Villarrica", "LC08_L1TP_232087_20161006_20200906_02_T1", "swir1", 1061.0, "texto p. 20"),
    ("Villarrica", "LC08_L1TP_232087_20161006_20200906_02_T1", "swir2", 634.0, "texto p. 20"),
]


def medir_todo(ruta):
    z = np.load(ruta)
    esc, meta = V.escena(z)
    masc = z["caliente_piso_a"]
    m3, _ = V.zona(esc, masc, 0.3)
    return {"pisoA": int(masc.sum()),
            "prod": B.medir(esc, masc),
            "sat": V.variante_sat_lmax(esc, meta, masc),
            "satcon": V.variante_sat_lmax(esc, meta, V.sat_conexos(esc, masc)),
            "zona03": B.medir(esc, m3),
            "media": V.variante_media(esc, masc),
            "dn": V.variante_dn(esc, meta, masc)}


def valor(b, banda):
    blo = b[banda]
    if blo is None or blo["radiancia_w_m2_sr_um"] is None:
        return None, None
    return blo["radiancia_w_m2_sr_um"], blo["n_pix"]


def main():
    carpeta = Path(sys.argv[1])
    cache = {}
    print(f"{'volcan':10s} {'fecha':10s} {'banda':5s} {'publicado':>9s} {'pisoA':>5s} {'prod (px)':>14s} "
          f"{'sat':>8s} {'satcon':>8s} {'zona03':>8s} {'media':>8s} {'dn':>8s}  fuente")
    razones = {k: {"swir1": [], "swir2": []} for k in ("prod", "sat", "satcon", "zona03", "media", "dn")}
    ceros = []
    for volcan, did, banda, pub, fuente in CASOS:
        if did not in cache:
            cache[did] = medir_todo(carpeta / f"{did}.npz")
        r = cache[did]
        f = did.split("_")[3]
        vals = {k: valor(r[k], banda) for k in ("prod", "sat", "satcon", "zona03", "media", "dn")}
        p, n = vals["prod"]
        tp = "null" if p is None else f"{p:.1f} ({n})"
        print(f"{volcan:10s} {f[:4]}-{f[4:6]}-{f[6:]} {banda:5s} {pub:9.1f} {r['pisoA']:5d} {tp:>14s} "
              + " ".join(f"{'null' if vals[k][0] is None else format(vals[k][0], '.1f'):>8s}"
                         for k in ("sat", "satcon", "zona03", "media", "dn")) + f"  {fuente}")
        if pub == 0.0:
            ceros.append((volcan, f, banda, p))
        elif "recortada" not in fuente:
            for k in razones:
                if vals[k][0] is not None:
                    razones[k][banda].append(vals[k][0] / pub)
    print("\nCasos publicados en cero (sin anomalía): piso B de producción en esas escenas:")
    for volcan, f, banda, p in ceros:
        print(f"  {volcan} {f} {banda}: {p}")
    print("\nRazón piso B / publicado (sin ceros ni la barra recortada), por variante y banda:")
    for k, d in razones.items():
        for banda, xs in d.items():
            if xs:
                mediana = float(np.median(xs))
                err = float(np.median([abs(math.log(x)) for x in xs])) if all(x > 0 for x in xs) else float("nan")
                print(f"  {k:7s} {banda}: n={len(xs)} razones={[round(x, 2) for x in xs]} mediana={mediana:.2f} "
                      f"mediana|ln|={err:.2f}")


if __name__ == "__main__":
    main()
