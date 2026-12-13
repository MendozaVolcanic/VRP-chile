# -*- coding: utf-8 -*-
"""Búsqueda ciega v2 de calor persistente débil bajo el umbral (S221).

Reglas: PREREGISTRO.md de esta carpeta (escrito antes de bajar o calcular nada de Lastarria y Copahue). Este archivo
sólo implementa esas reglas; su sha256 queda anotado en el preregistro antes de correr en Lastarria o Copahue y se
imprime al inicio de cada salida.

POR QUÉ dos bandas: un foco chico y caliente dentro del píxel sube BT(I04) y también BT(I05), I04 más; un contraste de
superficie sube I04 con I05 igual o más fría, y un calentamiento parejo sube las dos casi igual. S = mín(mX, m5) sólo
es grande en el primer caso. POR QUÉ el cenit: un foco chico pesa menos en los píxeles grandes del borde del barrido,
así que un campo real da más exceso con cenit bajo (R > 0). POR QUÉ el umbral desde el cuerpo del nulo: así el número
de celdas nulas sobre el umbral es una medición, no un número fijado por construcción como el percentil del v1.

Reusa sin modificar: remuestrear_grilla, radiancia_a_temperatura, grilla_del_volcan y celda_de de la copia de
pipeline/mirova_v750_codigo.py en D:/vrp-trabajo/temporales/s220/senal_persistente/datos/.

Uso: python -I ciega2.py <Volcan>      (Lastarria, Copahue, o PuyehueCordonCaulle para la prueba de código)
Escribe ciega2_<Volcan>_salida.txt, ciega2_<Volcan>_resumen.json y ciega2_<Volcan>_celdas.npz en esta carpeta.
"""
import glob, hashlib, importlib.util, io, json, math, os, sys, time, warnings
from datetime import datetime, timedelta
import numpy as np
from scipy import ndimage
from scipy.stats import norm

AQUI = os.path.dirname(os.path.abspath(__file__))
SHA = hashlib.sha256(open(os.path.abspath(__file__), "rb").read()).hexdigest()
spec = importlib.util.spec_from_file_location("mvc", "D:/vrp-trabajo/temporales/s220/senal_persistente/datos/mirova_v750_codigo.py")
mvc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mvc)

VENTANA = ("2025-12-15", "2026-05-31")      # noches locales, inclusive (preregistro §1)
PASO_KM = 0.375
AREA_CELDA_KM2 = PASO_KM ** 2
NIVELES = [  # (dist_min, dist_max, dz, dpend, dorient or None)  preregistro §4
    (4.0, 12.0, 100.0, 5.0, 45.0),
    (4.0, 16.0, 200.0, 8.0, 67.5),
    (3.0, 20.0, 300.0, 12.0, 90.0),
    (3.0, 25.0, 500.0, 15.0, None),
]
N_CTRL_MIN, N_CTRL_MAX, SEMILLA = 20, 300, 2026
N_PAS_MIN, N_GRUPO_MIN, CENIT_CORTE = 60, 20, 40.0
NUBE_K = 8.0
REC = "C:/Users/nmend/vrp-recortes/ciega_v2"
AREAS = "D:/vrp-trabajo/temporales/s221/areas"
SV = "D:/vrp-trabajo/temporales/s220/senal_persistente/sopas_viirs"

# Calor conocido: (nombre, lat, lon, radio_km). Preregistro §2. El cráter va aparte con su radio.
CONF = {
    "Lastarria": {
        "recortes": f"{REC}/Lastarria", "dem": f"{AQUI}/dem_Lastarria.npz", "agua": f"{AQUI}/agua_Lastarria.geojson",
        "bosque": f"{AREAS}/vegetacion/Lastarria.geojson",
        "crater": ("Crater", -25.168, -68.507, 3.0),
        "conocidos": [("Campo1", -25.1548, -68.5215, 0.4), ("T1", -25.15458, -68.52189, 0.4), ("T2", -25.1552, -68.5213, 0.4),
                      ("T3", -25.1556, -68.5194, 0.4), ("T4", -25.1537, -68.5233, 0.4),
                      ("CeldaPersistenteSinFuente", -25.160, -68.515, 0.4)],
        "positivos": {"Campo1": (-25.1548, -68.5215)},
        "informativos": {"Crater": (-25.168, -68.507), "CeldaPersistenteSinFuente": (-25.160, -68.515)},
    },
    "Copahue": {
        "recortes": f"{REC}/Copahue", "dem": f"{AQUI}/dem_Copahue.npz", "agua": f"{AQUI}/agua_Copahue.geojson",
        "bosque": f"{AREAS}/vegetacion/Copahue.geojson",
        "crater": ("Crater", -37.856, -71.183, 4.0),
        "conocidos": [("TermasDeCopahue", -37.8205, -71.0977, 0.45), ("LasMaquinas", -37.8344, -71.0842, 0.35),
                      ("LasMaquinitas", -37.8195, -71.0888, 0.25), ("Anfiteatro", -37.8183, -71.1142, 0.3),
                      ("ChanchoCo_est1", -37.828, -71.159, 1.0), ("ChanchoCo_est2", -37.822, -71.146, 1.0),
                      ("Callaqui", -37.93, -71.45, 3.0)],
        "positivos": {"LasMaquinas": (-37.8344, -71.0842), "TermasDeCopahue": (-37.8205, -71.0977)},
        "informativos": {"LasMaquinitas": (-37.8195, -71.0888), "Anfiteatro": (-37.8183, -71.1142), "Crater": (-37.856, -71.183)},
    },
    # Sólo prueba de código sobre datos ya vistos (recortes de ±12 km del piloto v1); no es evidencia.
    "PuyehueCordonCaulle": {
        "recortes": f"{SV}/recortes", "dem": f"{SV}/dem_grilla375.npz",
        "agua": f"{AREAS}/datos/agua/PuyehueCordonCaulle.geojson", "bosque": f"{AREAS}/vegetacion/PuyehueCordonCaulle.geojson",
        "crater": ("Crater2011", -40.525499, -72.146137, 2.2),
        "conocidos": [("LasSopas", -40.4954, -72.1608, 0.5), ("LosVenados", -40.4724, -72.1947, 0.6),
                      ("Trahuilco", -40.4521, -72.2547, 0.3), ("Dorsch4", -40.5359, -72.1493, 0.5),
                      ("ElAzufral", -40.5456, -72.1710, 0.85), ("Foco1", -40.53, -72.145, 0.4), ("Foco2", -40.55, -72.17, 0.4)],
        "positivos": {"LasSopas": (-40.495410, -72.160323), "ElAzufral": (-40.5456, -72.1710)},
        "informativos": {"Crater2011": (-40.525499, -72.146137), "LosVenados": (-40.47244, -72.19473)},
    },
}


def noche_de(t):
    return (datetime.strptime(str(t)[:16], "%Y-%m-%dT%H:%M") - timedelta(hours=12)).date()


def poligonos(ruta, LATC, LONC):
    from matplotlib.path import Path as MP
    gj = json.load(open(ruta, encoding="utf-8"))
    dentro = np.zeros(LATC.shape, bool)
    pts = np.column_stack([LONC.ravel(), LATC.ravel()])
    for f in gj["features"]:
        g = f["geometry"]
        for anillos in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]):
            m = MP(np.asarray(anillos[0])).contains_points(pts)
            for h in anillos[1:]:
                m &= ~MP(np.asarray(h)).contains_points(pts)
            dentro |= m.reshape(LATC.shape)
    return dentro


def dist_km(lat, lon, p):
    return np.hypot((lat - p[0]) * 111.2, (lon - p[1]) * 111.2 * math.cos(math.radians(p[0])))


def main():
    volcan = sys.argv[1]
    C = CONF[volcan]
    SAL = io.open(os.path.join(AQUI, f"ciega2_{volcan}_salida.txt"), "w", encoding="utf-8")

    def log(*a):
        print(*a, file=SAL, flush=True)
        print(*a, flush=True)

    t_ini = time.time()
    log(f"ciega2.py sha256 {SHA}")
    log(f"volcán {volcan}; ventana {VENTANA}; {datetime.utcnow().isoformat(timespec='seconds')}Z")
    G = mvc.grilla_del_volcan(volcan, paso_m=375.0)
    DEM = np.load(C["dem"])
    ELEV, LATC, LONC = DEM["elev"], DEM["lat"], DEM["lon"]
    n = ELEV.shape[0]
    assert ELEV.shape == (G["n"], G["n"])
    # pendiente y orientación (filas de norte a sur; orientación = rumbo hacia donde baja la ladera, 0 = norte)
    gfila, gx = np.gradient(ELEV, 375.0)
    gn = -gfila
    PEND = np.degrees(np.arctan(np.hypot(gx, gn)))
    ORIENT = (np.degrees(np.arctan2(-gx, -gn)) + 360) % 360
    AGUA = poligonos(C["agua"], LATC, LONC)
    AGUA_M = ndimage.binary_dilation(AGUA, structure=np.ones((3, 3), bool), iterations=2)
    BOSQUE = poligonos(C["bosque"], LATC, LONC) if os.path.exists(C["bosque"]) else np.zeros(LATC.shape, bool)
    cr_nom, cr_lat, cr_lon, cr_R = C["crater"]
    d_crater = dist_km(LATC, LONC, (cr_lat, cr_lon))
    d_borde = np.full(LATC.shape, np.inf)          # distancia al borde (punto más radio) del calor conocido más cercano
    for nom, la, lo, r in C["conocidos"]:
        d_borde = np.minimum(d_borde, dist_km(LATC, LONC, (la, lo)) - r)
    elegible_ctrl = np.isfinite(ELEV) & ~AGUA_M & (d_borde >= 1.5) & (d_crater >= cr_R + 1.0)
    nulo_geo = (d_borde >= 3.0) & (d_crater >= cr_R + 3.0) & ~AGUA_M
    log(f"grilla {n} x {n}; agua {int(AGUA.sum())} celdas, margen {int(AGUA_M.sum())}; bosque {int(BOSQUE.sum())}; "
        f"elegibles como control {int(elegible_ctrl.sum())}; nulo geográfico {int(nulo_geo.sum())}")

    # ---- controles por niveles (preregistro §4)
    II, JJ = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")
    fi, fj = II.ravel(), JJ.ravel()
    E, P, O, B = ELEV.ravel(), PEND.ravel(), ORIENT.ravel(), BOSQUE.ravel()
    EL = elegible_ctrl.ravel()
    N = n * n
    rng = np.random.default_rng(SEMILLA)
    CI = -np.ones((N, N_CTRL_MAX), np.int32)
    NCTRL = np.zeros(N, int)
    NIVEL = np.zeros(N, int)            # 0 = sin controles
    for c in range(N):
        if not np.isfinite(E[c]):
            continue
        d = PASO_KM * np.hypot(fi - fi[c], fj - fj[c])
        base = EL & (B == B[c])
        for lv, (dmin, dmax, dz, dp, dor) in enumerate(NIVELES, 1):
            m = base & (d >= dmin) & (d <= dmax) & (np.abs(E - E[c]) <= dz) & (np.abs(P - P[c]) <= dp)
            if dor is not None and P[c] >= 5.0:
                da = np.abs(O - O[c]) % 360
                m &= np.minimum(da, 360 - da) <= dor
            idx = np.flatnonzero(m)
            if len(idx) >= N_CTRL_MIN:
                if len(idx) > N_CTRL_MAX:
                    idx = np.sort(rng.choice(idx, N_CTRL_MAX, replace=False))
                CI[c, :len(idx)] = idx
                NCTRL[c] = len(idx)
                NIVEL[c] = lv
                break
    log(f"controles: por nivel {[int((NIVEL == k).sum()) for k in range(5)]} (índice 0 = sin controles); "
        f"mediana de controles {np.median(NCTRL[NIVEL > 0]):.0f}; {time.time() - t_ini:.0f} s")
    PAD = CI < 0
    CIc = np.where(PAD, 0, CI)

    # ---- pasadas de la ventana
    arch = sorted(glob.glob(os.path.join(C["recortes"], "*.npz")))
    sel = []
    for a in arch:
        z = np.load(a)
        nch = noche_de(z["t"]).isoformat()
        if VENTANA[0] <= nch <= VENTANA[1]:
            sel.append((a, nch, str(z["plat"]), float(z["bytes_leidos"]) if "bytes_leidos" in z else np.nan,
                        float(z["segundos"]) if "segundos" in z else np.nan))
    NP = len(sel)
    log(f"recortes en la ventana: {NP} de {len(arch)}")
    D4 = np.full((N, NP), np.nan, np.float32)
    D5 = np.full((N, NP), np.nan, np.float32)
    DX = np.full((N, NP), np.nan, np.float32)
    ZEN = np.full((N, NP), np.nan, np.float32)
    plat = np.array([s[2] for s in sel])
    for j, (a, nch, pl, _, _) in enumerate(sel):
        z = np.load(a)
        L4, L5 = mvc.remuestrear_grilla(z["lat"], z["lon"], z["I04_rad"], z["I05_rad"], G)
        zen, _ = mvc.remuestrear_grilla(z["lat"], z["lon"], z["sensor_zenith"], z["sensor_zenith"], G)
        b4 = mvc.radiancia_a_temperatura(L4, mvc.LAMBDA_I4).ravel()
        b5 = mvc.radiancia_a_temperatura(L5, mvc.LAMBDA_I5).ravel()
        x = b4 - b5
        v5 = np.where(PAD, np.nan, b5[CIc])
        with np.errstate(invalid="ignore"), warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            med5 = np.nanmedian(v5, axis=1)
            fin = np.isfinite(v5)
            okc = fin & (v5 >= med5[:, None] - NUBE_K)
            nfin = fin.sum(1)
            frac = np.where(nfin > 0, okc.sum(1) / np.maximum(nfin, 1), 0.0)
            valida = (NIVEL > 0) & np.isfinite(b5) & np.isfinite(b4) & (b5 >= med5 - NUBE_K) & (frac >= 0.5) & (nfin >= 10)
            m4 = np.nanmedian(np.where(okc, b4[CIc], np.nan), axis=1)
            m5 = np.nanmedian(np.where(okc, v5, np.nan), axis=1)
            mx = np.nanmedian(np.where(okc, x[CIc], np.nan), axis=1)
        D4[valida, j] = (b4 - m4)[valida]
        D5[valida, j] = (b5 - m5)[valida]
        DX[valida, j] = (x - mx)[valida]
        ZEN[:, j] = zen.ravel()
        if j % 50 == 0:
            log(f"  pasada {j + 1} de {NP} ({time.time() - t_ini:.0f} s)")

    # ---- apilado (preregistro §3)
    val = np.isfinite(DX)
    baja = val & (ZEN <= CENIT_CORTE)
    alta = val & (ZEN > CENIT_CORTE)
    with np.errstate(invalid="ignore", divide="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        nval, nbaja, nalta = val.sum(1), baja.sum(1), alta.sum(1)
        M4, M5, MX = np.nanmean(D4, 1), np.nanmean(D5, 1), np.nanmean(DX, 1)
        MXb = np.nanmean(np.where(baja, DX, np.nan), 1)
        MXa = np.nanmean(np.where(alta, DX, np.nan), 1)
        MX20 = np.nanmean(np.where(plat[None, :] == "VJ1", DX, np.nan), 1)
        MX21 = np.nanmean(np.where(plat[None, :] == "VJ2", DX, np.nan), 1)
    S = np.minimum(MX, M5)
    R = MXb - MXa
    sin_ctrl = np.isfinite(E) & (NIVEL == 0)
    analiz = (NIVEL > 0) & (nval >= N_PAS_MIN) & (nbaja >= N_GRUPO_MIN) & (nalta >= N_GRUPO_MIN)
    pocas = (NIVEL > 0) & ~analiz
    AG, AGM = AGUA.ravel(), AGUA_M.ravel()
    nulo = analiz & nulo_geo.ravel() & ~AG
    prueba = analiz & ~nulo_geo.ravel() & ~AG
    Nn, Np = int(nulo.sum()), int(prueba.sum())
    log(f"celdas: sin controles {int(sin_ctrl.sum())}; pocas pasadas {int(pocas.sum())}; analizables {int(analiz.sum())}; "
        f"nulo {Nn}; región de prueba {Np}; agua analizable {int((analiz & AG).sum())}")
    # dónde están las no analizables respecto del calor conocido
    cerca = (d_borde.ravel() < 3.0) | (d_crater.ravel() < cr_R + 3.0)
    log(f"  no analizables cerca del calor conocido (< 3 km): sin controles {int((sin_ctrl & cerca).sum())}, "
        f"pocas pasadas {int((pocas & cerca).sum())}")

    # ---- umbral desde el cuerpo del nulo (preregistro §6)
    def umbral(v):
        med = float(np.median(v))
        mad = float(np.median(np.abs(v - med)))
        z = float(norm.ppf(1 - 0.1 / len(v)))
        return med + z * 1.4826 * mad, med, mad, z

    T, medS, madS, zT = umbral(S[nulo])
    cand = analiz & (S > T) & (R > 0) & ~AG
    log(f"umbral T = {T:.3f} K (mediana {medS:+.3f}, MAD {madS:.3f}, z {zT:.2f}); máximo de S en el nulo {np.max(S[nulo]):+.3f} K")
    log(f"candidatas: {int(cand.sum())} celdas; en el nulo {int((cand & nulo).sum())}; en la región de prueba {int((cand & prueba).sum())}")
    nulo_sobreT = int((nulo & (S > T)).sum())
    log(f"celdas nulas con S > T (sin pedir R): {nulo_sobreT}; esperado con el cuerpo del nulo: 0,1")

    # sitios 8-conexos
    CG = cand.reshape(n, n)
    lab, nlab = ndimage.label(CG, structure=np.ones((3, 3), int))
    sitios = []
    for k in range(1, nlab + 1):
        cel = np.flatnonzero(lab.ravel() == k)
        pico = cel[np.argmax(S[cel])]
        sitios.append((cel, pico))
    sitios.sort(key=lambda s: -S[s[1]])
    sit_nulo = [s for s in sitios if nulo[s[0]].any()]
    area_nulo = Nn * AREA_CELDA_KM2
    area_prueba = Np * AREA_CELDA_KM2
    dens = len(sit_nulo) / area_nulo * 1000 if area_nulo else float("nan")
    log(f"sitios: {len(sitios)}; con alguna celda en el nulo {len(sit_nulo)}; área del nulo {area_nulo:.0f} km², "
        f"densidad {dens:.2f} sitios por 1.000 km²; área de prueba {area_prueba:.0f} km², falsos esperados en la región de "
        f"prueba {dens * area_prueba / 1000:.2f}")
    # por nivel de controles
    for k in range(1, 5):
        mk = nulo & (NIVEL == k)
        log(f"  nivel {k}: {int(mk.sum())} celdas nulas, {int((mk & cand).sum())} candidatas")

    # comparación con el estadístico del v1 (mX sólo, mismo método de umbral; no decide)
    T1, _, _, _ = umbral(MX[nulo])
    c1 = analiz & (MX > T1) & ~AG
    lab1, nl1 = ndimage.label(c1.reshape(n, n), structure=np.ones((3, 3), int))
    s1n = sum(1 for k in range(1, nl1 + 1) if nulo[lab1.ravel() == k].any())
    log(f"comparación v1 (mX sólo, umbral {T1:.3f} K): celdas nulas sobre el umbral {int((c1 & nulo).sum())}, sitios con "
        f"celda nula {s1n}, sitios totales {nl1}")

    # ---- controles positivos e informativos (preregistro §7)
    S_nulo = np.sort(S[nulo])
    def control(nom, q, decide):
        f, k = mvc.celda_de(G, *q)
        vec = [(f + a) * n + (k + b) for a in (-1, 0, 1) for b in (-1, 0, 1) if 0 <= f + a < n and 0 <= k + b < n]
        vec = np.array(vec)
        hit = bool(cand[vec].any())
        c0 = f * n + k
        va = vec[analiz[vec]]
        mejor = int(va[np.argmax(S[va])]) if len(va) else None
        if hit:
            estado = "SALE"
        elif not analiz[c0]:
            estado = "NO evaluable (celda del punto no analizable)"
        else:
            estado = "NO sale"
        out = {"nombre": nom, "decide": decide, "estado": estado, "celda": [int(f), int(k)],
               "celda_analizable": bool(analiz[c0]), "nivel": int(NIVEL[c0]), "n_validas": int(nval[c0])}
        for etiqueta, cc in (("punto", c0), ("mejor_vecindario", mejor)):
            if cc is None or not np.isfinite(S[cc]):
                continue
            out[etiqueta] = {"S": round(float(S[cc]), 3), "R": round(float(R[cc]), 3), "m4": round(float(M4[cc]), 3),
                             "m5": round(float(M5[cc]), 3), "mX": round(float(MX[cc]), 3),
                             "mX_baja": round(float(MXb[cc]), 3), "mX_alta": round(float(MXa[cc]), 3),
                             "nulas_con_S_mayor_o_igual": int(len(S_nulo) - np.searchsorted(S_nulo, S[cc], side="left")),
                             "supera_max_nulo": bool(S[cc] > S_nulo[-1]), "candidata": bool(cand[cc])}
        log(f"  {nom}{'' if decide else ' (informativo)'}: {estado}; " + json.dumps({k2: out[k2] for k2 in ("punto", "mejor_vecindario") if k2 in out}, ensure_ascii=False))
        return out

    log("\nControles positivos (vecindario 3 x 3):")
    ctrl_pos = [control(nm, q, True) for nm, q in C["positivos"].items()]
    log("Informativos:")
    ctrl_inf = [control(nm, q, False) for nm, q in C["informativos"].items()]

    # ---- sitios con marcas (preregistro §8)
    lat, lon = LATC.ravel(), LONC.ravel()
    res = []
    log("\nSitios candidatos (ordenados por S del pico):")
    for cel, pk in sitios:
        dd = {nm: float(dist_km(lat[pk], lon[pk], (la, lo)) - r) for nm, la, lo, r in C["conocidos"]}
        dd[cr_nom] = float(d_crater.ravel()[pk] - cr_R)
        cerc = min(dd, key=dd.get)
        o = float(O[pk]); p = float(P[pk])
        s = {"lat": round(float(lat[pk]), 5), "lon": round(float(lon[pk]), 5), "celdas": int(len(cel)),
             "en_nulo": bool(nulo[cel].any()), "S": round(float(S[pk]), 3), "R": round(float(R[pk]), 3),
             "m4": round(float(M4[pk]), 3), "m5": round(float(M5[pk]), 3), "mX": round(float(MX[pk]), 3),
             "mX_baja": round(float(MXb[pk]), 3), "mX_alta": round(float(MXa[pk]), 3),
             "mX_NOAA20": round(float(MX20[pk]), 3), "mX_NOAA21": round(float(MX21[pk]), 3),
             "n_validas": int(nval[pk]), "n_baja": int(nbaja[pk]), "n_alta": int(nalta[pk]),
             "nivel_controles": int(NIVEL[pk]), "n_controles": int(NCTRL[pk]), "alt_m": round(float(E[pk])),
             "pendiente_deg": round(p, 1), "orientacion_deg": round(o), "pendiente_mayor_25": bool(p > 25),
             "ladera_norte": bool(p > 5 and (o >= 315 or o <= 45)), "ladera_oeste": bool(p > 5 and 225 <= o < 315),
             "bosque": bool(B[pk]), "agua_750m": bool(AGM[pk]), "conocido_mas_cercano": cerc,
             "dist_borde_km": round(dd[cerc], 2), "celdas_ij": [[int(fi[c]), int(fj[c])] for c in cel]}
        res.append(s)
        log("  " + json.dumps({k2: v for k2, v in s.items() if k2 != "celdas_ij"}, ensure_ascii=False))

    # ---- éxito (preregistro §7), calculado aquí sólo como ayuda; la lectura la hace el verificador
    log(f"\nTiempo de análisis: {time.time() - t_ini:.0f} s")
    bl = np.array([s[3] for s in sel]); sg = np.array([s[4] for s in sel])
    disco = sum(os.path.getsize(s[0]) for s in sel)
    log(f"Costo de los recortes usados: {np.nansum(bl) / 1e9:.2f} GB leídos por red ({np.nanmean(bl) / 1e6:.1f} MB por pasada), "
        f"{np.nanmean(sg):.1f} s por pasada (tiempo de cada hilo), {disco / 1e6:.0f} MB en disco ({disco / max(NP, 1) / 1e6:.2f} MB por pasada)")
    json.dump({"sha256": SHA, "volcan": volcan, "ventana": VENTANA, "n_pasadas": NP,
               "n_sin_controles": int(sin_ctrl.sum()), "n_pocas_pasadas": int(pocas.sum()), "n_analizables": int(analiz.sum()),
               "n_nulo": Nn, "n_prueba": Np, "umbral_T": T, "mediana_S_nulo": medS, "mad_S_nulo": madS, "z": zT,
               "max_S_nulo": float(np.max(S[nulo])), "n_candidatas": int(cand.sum()), "n_cand_nulo": int((cand & nulo).sum()),
               "n_nulo_sobre_T_sin_R": nulo_sobreT, "n_sitios": len(sitios), "n_sitios_nulo": len(sit_nulo),
               "area_nulo_km2": area_nulo, "area_prueba_km2": area_prueba, "densidad_sitios_por_1000km2": dens,
               "falsos_esperados_prueba": dens * area_prueba / 1000,
               "v1_comparacion": {"umbral": T1, "celdas_nulas": int((c1 & nulo).sum()), "sitios_nulo": s1n, "sitios": nl1},
               "controles_positivos": ctrl_pos, "informativos": ctrl_inf, "sitios": res,
               "costo": {"gb_leidos": float(np.nansum(bl) / 1e9), "mb_por_pasada": float(np.nanmean(bl) / 1e6),
                         "s_por_pasada_hilo": float(np.nanmean(sg)), "mb_disco": disco / 1e6}},
              open(os.path.join(AQUI, f"ciega2_{volcan}_resumen.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    np.savez_compressed(os.path.join(AQUI, f"ciega2_{volcan}_celdas.npz"), lat=lat, lon=lon, S=S, R=R, M4=M4, M5=M5, MX=MX,
                        MXb=MXb, MXa=MXa, MX20=MX20, MX21=MX21, nval=nval, nbaja=nbaja, nalta=nalta, nivel=NIVEL,
                        nctrl=NCTRL, analiz=analiz, nulo=nulo, prueba=prueba, cand=cand, agua=AG, agua_m=AGM, bosque=B,
                        sin_ctrl=sin_ctrl, pocas=pocas, elev=E, pend=P, orient=O, n=n)


if __name__ == "__main__":
    main()
