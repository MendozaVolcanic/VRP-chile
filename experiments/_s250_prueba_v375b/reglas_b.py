"""Reglas de VIIRS 375 halladas después de sellar la prueba de S249: piso del umbral de día y cajas propias de tres volcanes (S250). No toca producción.

POR QUÉ: de día el detector exige que una celda destaque un número de desviaciones de la escena, con un mínimo fijo. En una tarde despejada y pareja la
desviación es chica y manda ese mínimo: con 0,02 vemos celdas que MIROVA no cuenta. Y donde el foco no está al centro de la grilla (domo de Chaitén, cráter
de Copahue, vent de 2011 de Cordón Caulle), MIROVA mira con sensibilidad una zona más grande o una segunda zona.
Las tres reglas de S249 están puestas en todos los brazos salvo «hoy». Los números están congelados en PREREGISTRO.md."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_s249_prueba_v375"))
import numpy as np  # noqa: E402

import reglas as R  # noqa: E402

MV, FAM = R.MV, R.FAM
PISO_HOY, PISO_NUEVO = 0.02, 0.04
CAJA7KM = ("Chaiten", "Copahue")                         # cuadro de 7 km de lado centrado en (X0, Y0)
CAULLE = (-4000.0, -250.0, 5000.0, 8750.0)               # x e y del centro de la celda respecto de (X0, Y0), m; además del cuadro central de 5 km
# brazo: (piso en la caja, piso lejos, cajas propias)
BRAZOS = {"tres": (.02, .02, False), "piso": (.04, .04, False), "cajas": (.02, .02, True), "todo": (.04, .04, True), "piso_cerca": (.04, .02, True)}


def desplazamientos(volcan):
    g = R.geometria(volcan)[0]
    c = (np.arange(g["n"]) + 0.5) * g["paso"]
    return g["ul_x"] + c - g["x0"], g["ul_y"] - c - g["y0"]


def _cuadro(b, xs, ys, x0, x1, y0, y1):
    b[np.ix_((ys >= y0 - 1e-6) & (ys < y1 - 1e-6), (xs >= x0 - 1e-6) & (xs < x1 - 1e-6))] = 2


def caja(volcan, propias):
    if not propias or volcan not in CAJA7KM + ("PuyehueCordonCaulle",):
        return R.caja(volcan, "tcd")
    xs, ys = desplazamientos(volcan)
    b = np.where(R.geometria(volcan)[1] > 0, 1.0, 0.0)
    h = 3500.0 if volcan in CAJA7KM else 2500.0
    _cuadro(b, xs, ys, -h, h, -h, h)
    if volcan not in CAJA7KM:
        x0, x1, y0, y1 = CAULLE
        b[np.ix_((ys >= y0 - 1) & (ys <= y1 + 1), (xs >= x0 - 1) & (xs <= x1 + 1))] = 2
    return b


def detectar(m13, m15, box, dayflag, sunglint, piso_cerca=PISO_HOY, piso_lejos=PISO_HOY):
    """R.detectar con 20 y 15 desviaciones, y el piso de día propio. Con 0,02 es R.detectar celda por celda; de noche no cambia nada."""
    if dayflag == 0 or (piso_cerca, piso_lejos) == (PISO_HOY, PISO_HOY):
        return R.detectar(m13, m15, box, dayflag, sunglint, R.S_DIA_LEJOS, R.S_DIA_CERCA)
    viejo = MV._pasada_contextual

    def con_piso(nti, bt, l15, excl, z0, z1, z2, fuera, s1, s2, n1, n2, e1, e2, **kw):
        return viejo(nti, bt, l15, excl, z0, z1, z2, fuera, s1, s2, piso_lejos, piso_cerca, piso_lejos, piso_cerca, **kw)
    MV._pasada_contextual = con_piso
    try:
        return R.detectar(m13, m15, box, dayflag, sunglint, R.S_DIA_LEJOS, R.S_DIA_CERCA)
    finally:
        MV._pasada_contextual = viejo


def dist_max(m):
    """La distancia que publica MIROVA: de la celda central a la alertada más lejana, km."""
    f, c = np.nonzero(m)
    return round(float(0.375 * np.hypot(f - 67, c - 66).max()), 2) if len(f) else 0.0


def medir(rad, lat, lon, ang, volcan):
    r = R.medir(rad, lat, lon, ang, volcan)
    if r is None:
        return None
    ok, ok5 = np.isfinite(rad["I04"]) & np.isfinite(lat), np.isfinite(rad["I05"]) & np.isfinite(lat)
    M = R.Malla(lat, lon, ok, volcan)
    m15 = (M if (ok == ok5).all() else R.Malla(lat, lon, ok5, volcan))(rad["I05"])
    m13 = M(MV.saturadas_al_techo(rad["I04"], rad["saturado_mir"], R.TECHO_NUEVO)[0])
    out, memo = {"hoy": dict(r["brazos"]["hoy"])}, {}
    d = MV._haversine(lat, lon, R.geometria(volcan)[0]["centro_lat"], R.geometria(volcan)[0]["centro_lon"])
    i0 = np.unravel_index(np.nanargmin(d), d.shape)
    sg = MV.sunglint_deg(*(float(ang[k][i0]) for k in ("sensor_zenith", "solar_zenith", "sensor_azimuth", "solar_azimuth")))
    for b, (pc, pl, propias) in BRAZOS.items():
        m = detectar(m13, m15, caja(volcan, propias), r["dia"], sg, pc, pl)
        k = m.tobytes()
        if k not in memo:
            mw, a, f = R.potencia(m13, m)
            memo[k] = {"mw": round(mw, 4), "npix": int(m.sum()), "dmax": dist_max(m), "l_hot": round(a, 6), "l_bk": round(f, 6)}
        out[b] = memo[k]
    if abs(out["tres"]["mw"] - r["brazos"]["tres"]["mw"]) > 1e-3:
        raise RuntimeError("el brazo tres no repite a S249")
    return {**{k: r[k] for k in ("z", "dia", "sunglint", "n_sat")}, "brazos": out}
