"""Qué significa, en temperatura y en MW, cada umbral fijo de la vía «código MIROVA» en cada sensor (frente G, S213).

Uso:  python equivalencias_fisicas.py <raiz_instantanea_main>

Importa pipeline/mirova_v750_codigo.py de la instantánea de main (las mismas funciones de Planck del .m, FAMILIAS y
detectar_mirova), así que el número sale del código de la base y no de una copia. Tres mediciones:

M1. NTI de un cuerpo negro a T en cada par de bandas: el mismo NTI es otra temperatura en cada sensor.
M2. Umbral absoluto u_abs = -0,7 (noche): temperatura de un píxel lleno que lo cruza, y fracción de píxel con lava a
    Th (600, 1000 K) sobre suelo de 270 K que lo cruza, con el VRP de ese píxel en MW (coef de la familia x dL MIR).
M3. Piso contextual n2 = e2 = 0,003 de la región sensible (noche): el menor exceso de un píxel aislado sobre suelo
    uniforme de 270 K que el detector REAL (detectar_mirova, grilla sintética) alerta, buscado por bisección en la
    fracción de lava a 1000 K, y su VRP en MW calculado con vrp_mirova (fondo del .m). Escena sintética: 51 x 51 celdas
    (o el n de la familia), suelo 270 K con ruido gaussiano de 0,3 K en el térmico y en la MIR (sigma no cero, como
    una noche quieta), semilla fija; un único píxel caliente en el centro.

Preguntas del instrumento: (1) si el detector estuviera roto (no alerta nunca), M3 no encontraría umbral y lo diría
(SIN_UMBRAL); (2) si el instrumento estuviera muerto (no importa la vía), el script falla al importar. Control
positivo de M3: con fracción 1 (píxel entero a 1000 K) tiene que alertar; control negativo: con fracción 0 no.
"""
from __future__ import annotations

import io
import json
import sys
from pathlib import Path

import numpy as np

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
raiz = Path(sys.argv[1])
sys.path.insert(0, str(raiz))
from pipeline import mirova_v750_codigo as MV  # noqa: E402

B = MV.temperatura_a_radiancia
T_of = MV.radiancia_a_temperatura
salida = {"modulo": str(Path(MV.__file__).resolve())}


def nti(lm, lt, fam):
    return (lm - lt) / (lm + lt)


def mezcla(f, Th, Tb, lam):
    return f * B(Th, lam) + (1 - f) * B(Tb, lam)


# M1
m1 = {}
for fam, c in MV.FAMILIAS.items():
    m1[fam] = {str(T): round(float(nti(B(T, c["lam_mir"]), B(T, c["lam_tir"]), fam)), 5) for T in (220, 250, 270, 290, 300, 320)}
salida["M1_nti_cuerpo_negro"] = m1

# M2
def biseccion(fun, lo, hi, n=80):
    flo = fun(lo)
    for _ in range(n):
        mid = 0.5 * (lo + hi)
        if (fun(mid) > 0) == (flo > 0):
            lo, flo = mid, fun(mid)
        else:
            hi = mid
    return 0.5 * (lo + hi)


m2 = {}
for fam, c in MV.FAMILIAS.items():
    lm, lt = c["lam_mir"], c["lam_tir"]
    T_lleno = biseccion(lambda T: nti(B(T, lm), B(T, lt), fam) + 0.7, 250, 1500)
    fila = {"T_pixel_lleno_K": round(T_lleno, 1)}
    for Th in (600.0, 1000.0):
        f = biseccion(lambda f: nti(mezcla(f, Th, 270, lm), mezcla(f, Th, 270, lt), fam) + 0.7, 1e-7, 1.0)
        dl = float(mezcla(f, Th, 270, lm) - B(270, lm))
        fila[f"Th{int(Th)}"] = {"fraccion": float(f"{f:.4g}"), "area_m2": round(f * (c["paso_m"] ** 2), 1),
                                "VRP_MW": round(dl * c["coef"], 3)}
    m2[fam] = fila
salida["M2_u_abs_-0.7"] = m2


# M3
def escena(fam, f, Th=1000.0, Tb=270.0, ruido=0.3, semilla=7):
    c = MV.FAMILIAS[fam]
    n = MV.n_celdas(c["paso_m"])
    rng = np.random.default_rng(semilla)
    Tm = Tb + rng.normal(0, ruido, (n, n))
    Tt = Tb + rng.normal(0, ruido, (n, n))
    lm = B(Tm, c["lam_mir"])
    lt = B(Tt, c["lam_tir"])
    k = n // 2
    lm[k, k] = f * B(Th, c["lam_mir"]) + (1 - f) * B(Tm[k, k], c["lam_mir"])
    lt[k, k] = f * B(Th, c["lam_tir"]) + (1 - f) * B(Tt[k, k], c["lam_tir"])
    if fam == "VIIRS375":
        # caja_v375 necesita la grilla real; aquí una caja del mismo tamaño en celdas: C13 al centro, ROI1 42 x 42
        box = np.zeros((n, n))
        h1 = 21
        box[k - h1:k + h1, k - h1:k + h1] = 1
        box[k - 6:k + 7, k - 6:k + 7] = 2
    else:
        box = MV.caja_roi("def", n=n, lado_sensible=c["lado_sensible"], lado_anillo=c["lado_anillo"], paso_m=c["paso_m"])
    return lm, lt, box, k, c


def alerta(fam, f, **kw):
    lm, lt, box, k, c = escena(fam, f, **kw)
    m, d = MV.detectar_mirova(lm, lt, box, 0, 90.0, devolver_diag=True, lam_mir=c["lam_mir"], lam_tir=c["lam_tir"])
    return bool(m[k, k]), m, lm, c, d


m3 = {}
for fam in MV.FAMILIAS:
    pos = alerta(fam, 1.0)[0]
    neg = alerta(fam, 0.0)[0]
    if not pos:
        m3[fam] = {"control_positivo": False, "resultado": "SIN_UMBRAL"}
        continue
    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        if alerta(fam, mid)[0]:
            hi = mid
        else:
            lo = mid
    a, m, lm, c, d = alerta(fam, hi)
    v = MV.vrp_mirova(lm, m, coef=c["coef"])
    p1 = d["pasada1"]
    m3[fam] = {"control_positivo": pos, "control_negativo_sin_alerta": not neg, "fraccion_1000K": float(f"{hi:.4g}"),
               "area_lava_m2": round(hi * c["paso_m"] ** 2, 1), "npix_alertados": int(m.sum()),
               "VRP_MW_vrp_mirova": round(float(v["VRP_MW"]), 4), "u_nti2_p1": round(float(p1["u_nti2"]), 5),
               "u_eti2_p1": round(float(p1.get("u_eti2", float("nan"))), 5), "sd_nti_p1": round(float(p1["sd_nti"]), 6)}
salida["M3_piso_0.003_pixel_aislado_270K"] = m3

# M3b: lo mismo con ruido 0 (sigma = 0: manda el piso puro) y con ruido 1 K (noche movida)
for ruido in (0.0, 1.0):
    r = {}
    for fam in MV.FAMILIAS:
        lo, hi = 0.0, 1.0
        if not alerta(fam, 1.0, ruido=ruido)[0]:
            r[fam] = "SIN_UMBRAL"
            continue
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            if alerta(fam, mid, ruido=ruido)[0]:
                hi = mid
            else:
                lo = mid
        a, m, lm, c, d = alerta(fam, hi, ruido=ruido)
        v = MV.vrp_mirova(lm, m, coef=c["coef"])
        r[fam] = {"fraccion_1000K": float(f"{hi:.4g}"), "VRP_MW": round(float(v["VRP_MW"]), 4),
                  "u_nti2_p1": round(float(d["pasada1"]["u_nti2"]), 5)}
    salida[f"M3_ruido_{ruido}K"] = r

print(json.dumps(salida, ensure_ascii=False, indent=1))
