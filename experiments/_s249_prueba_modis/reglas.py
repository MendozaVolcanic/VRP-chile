"""Las reglas candidatas de MODIS (S249), con los números congelados de PREREGISTRO.md. No toca producción.

POR QUÉ: el detector compara el brillo en 4 micrones con el térmico (NTI). Coppola et al. (2016) calculan el NTI con la banda 32
(12,02 um) y sacan la temperatura del suelo de la 31 (11,03 um); la vía usa la 31 en las dos cosas (D20). Cerca del cráter MIROVA
acepta contrastes más chicos que lejos, y el tamaño de esa caja sensible cambia de un volcán a otro. Y el reflejo del Sol: la vía
anula la pasada bajo 12 grados en los tres sensores, y el archivo de MIROVA muestra que en MODIS no lo hace.
Cada brazo es una combinación de esas piezas. El remuestreo, las filas repetidas, el fondo y la suma son los de pipeline/mirova_v750_codigo.py."""
import os
import sys
from pathlib import Path

os.environ.setdefault("VRP_PROFILE", "mirova_equivalent")
RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
import numpy as np  # noqa: E402
import yaml  # noqa: E402

import pipeline.mirova_v750_codigo as MV  # noqa: E402
from pipeline.process_modis import merge_mir_bands  # noqa: E402

FAM = MV.FAMILIAS["MODIS"]
LAM_B32 = 12.02                      # banda 32 de MODIS, la del NTI de Coppola et al. (2016) y de Wright et al. (2002)
CAJA7 = ("Chaiten", "Copahue")       # volcanes candidatos a la caja sensible de 7 x 7
N = MV.n_celdas(FAM["paso_m"])       # 51
CAJA = {k: MV.caja_roi("def", n=N, lado_sensible=k, lado_anillo=FAM["lado_anillo"], paso_m=FAM["paso_m"]) for k in (5, 7, 9)}
# Bandas: "a" la de hoy (31 en todo); "h" híbrida (NTI con la 32, temperatura aparente con la 31); "p" la del paper (32 en todo).
# Brazos de toda pasada: banda y lado de la caja, a5 (lo de hoy) ... p9. Los demás sólo cuando cambian algo, con la caja candidata del volcán en h y p:
#   sr_a, sr_h, sr_p   sin corte por reflejo (si el reflejo es menor que 12 grados)
#   n_a, n_h, n_p      umbral de noche a la fuerza y sin corte (si la pasada es de día)
#   sm_a5, sm_h5, sm_h7, sm_p5, sm_p7   sin descartar la escena con media grilla vacía ni por alertadas pegadas a un hueco (si se descartó por la primera)
BANDAS, LADOS = ("a", "h", "p"), (5, 7, 9)
VOLC = {v["name"]: v for v in yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]}


def grilla(volcan):
    return MV.grilla_del_volcan(volcan, paso_m=FAM["paso_m"], clave_roi=FAM["clave_roi"])


def _umbral(mu, sd, s, piso):
    x = mu + s * sd
    return piso if np.isnan(x) else max(x, piso)


def _pasada(nti, excl, zona, excluidos, par, bt_app, l_app):
    """contextualDetectionPass del .m (como MV._pasada_contextual), con la temperatura aparente y su banda térmica aparte."""
    s1, s2, n1, n2, e1, e2 = par
    pob = nti.copy()
    pob[excluidos] = np.nan
    loc = MV._media_3x3_omitnan(pob)
    loc[excl] = np.nan
    c = pob - loc
    with np.errstate(invalid="ignore"):
        c[c < -0.1] = np.nan
    mu, sd = MV._mean_omitnan(c), MV._std_omitnan(c)
    un = np.where(zona == 2, _umbral(mu, sd, s2, n2), _umbral(mu, sd, s1, n1))
    esp = MV.temperatura_a_radiancia(bt_app, FAM["lam_mir"])
    with np.errstate(invalid="ignore", divide="ignore"):
        ne = (esp - l_app) / (esp + l_app)
    ne[excluidos] = np.nan
    ne[excl] = np.nan
    ok = np.isfinite(ne) & np.isfinite(pob)
    if ok.sum() < 3:
        return np.zeros(nti.shape, bool)
    eti = pob - np.polyval(np.polyfit(ne[ok], pob[ok], 2), ne)
    ce = eti - MV._media_3x3_omitnan(eti)
    ce[excl] = np.nan
    mu, sd = MV._mean_omitnan(ce), MV._std_omitnan(ce)
    ue = np.where(zona == 2, _umbral(mu, sd, s2, e2), _umbral(mu, sd, s1, e1))
    with np.errstate(invalid="ignore"):
        return (c > un) & (ce > ue) & np.isfinite(zona)


def detectar(mir, t_nti, lam_nti, t_app, lam_app, box, dayflag, sunglint, media=True):
    """MIROVA_VIIRS750_hotspot_detection.m con el NTI sobre t_nti (banda 31 o 32) y la temperatura aparente sobre t_app (banda 31 o 32).
    Con las dos en la 31 y media = True es MV.detectar_mirova celda por celda (probar_viejos.py lo comprueba)."""
    mir = np.asarray(mir, float)
    vacio = np.zeros(mir.shape, bool)
    if not np.isfinite(sunglint) or sunglint < 12:
        return vacio
    t = np.array(t_nti, float)
    box = np.array(box, float)
    box[:, [0, -1]] = np.nan
    box[[0, -1], :] = np.nan
    excl = np.isnan(box)
    bt = MV.radiancia_a_temperatura(t, lam_nti)
    with np.errstate(invalid="ignore", divide="ignore"):
        t[bt <= 200] = np.nan
        nti = (mir - t) / (mir + t)
    if media and np.isnan(nti).sum() >= np.floor(nti.size / 2):
        return vacio
    nti[excl] = np.nan
    bt_app = MV.radiancia_a_temperatura(np.array(t_app, float), lam_app)
    with np.errstate(invalid="ignore"):
        bt_app[bt_app <= 200] = np.nan
    l_app = np.array(t_nti, float)
    l_app[np.isnan(bt_app)] = np.nan
    k1, par = (-0.7, (10, 5, 0.02, 0.003, 0.01, 0.003)) if dayflag == 0 else (-0.5, (15, 15, 0.02, 0.02, 0.02, 0.02))
    with np.errstate(invalid="ignore"):
        absol = nti > k1
    p1 = _pasada(nti, excl, box, absol, par, bt_app, l_app)
    return absol | p1 | _pasada(nti, excl, box, absol | p1, par, bt_app, l_app)


def potencia(mir, m, hueco=True):
    """La suma de producción (procesar_grilla): fondo de las vecinas. Si todas las alertadas están pegadas a un hueco de datos, producción da la escena
    por no medida (S192): aquí queda en 0 y lo que habría sumado va en "anulada_hueco". Con hueco = False esa regla no se aplica."""
    cero = dict(mw=0.0, npix=0, l_hot=0.0, l_bk=0.0, dmax=None, celda=None)
    n = int(m.sum())
    if n == 0:
        return cero
    v = MV.vrp_mirova(mir, m, coef=FAM["coef"], fondo_vecinas=True)
    f, c = np.nonzero(m)
    i = int(np.nanargmax(mir[m]))
    c0 = (N - 1) / 2
    r = dict(mw=round(float(v["VRP_MW"]), 4), npix=n, l_hot=round(v["L_hot"], 6), l_bk=round(v["L_bk"], 6), dmax=round(float(np.hypot(f[i] - c0, c[i] - c0)), 2),
             celda=[int(f[i]), int(c[i])])   # la alertada más caliente: fila (0 = norte) y columna
    if hueco and MV.vrp_mirova(mir, m, coef=FAM["coef"])["n_sin_fondo"] == n:
        return dict(cero, anulada_hueco=[r["mw"], n, r["l_hot"], r["celda"]])
    return r


def medir(z, volcan):
    """Todos los brazos de una pasada, desde el recorte nativo (lat_mxd03, lon_mxd03, b21, b22, b31, b32, linea y los cuatro ángulos).
    None si la vía no la procesaría (volcán fuera de la franja o sin ángulos)."""
    g = grilla(volcan)
    lat, lon = np.asarray(z["lat_mxd03"], float), np.asarray(z["lon_mxd03"], float)
    d = MV._haversine(lat, lon, g["centro_lat"], g["centro_lon"])
    sel = np.isfinite(d) & (d < MV.RADIO_RECORTE_KM)
    if sel.sum() < 100:
        return None
    i0 = np.unravel_index(np.nanargmin(np.where(sel, d, np.inf)), d.shape)
    if d[i0] > FAM["dist_max_centro_km"]:
        return None
    geo = {k: float(np.asarray(z[k])[i0]) for k in ("sensor_zenith", "sensor_azimuth", "solar_zenith", "solar_azimuth")}
    if MV.angulos_invalidos_de(geo):
        return None
    dia = 0 if geo["solar_zenith"] > 90 else 1
    sg = MV.sunglint_deg(geo["sensor_zenith"], geo["solar_zenith"], geo["sensor_azimuth"], geo["solar_azimuth"])
    mir = merge_mir_bands(np.asarray(z["b21"], np.float64), np.asarray(z["b22"], np.float64), True)
    b31, b32 = np.asarray(z["b31"], np.float64), np.asarray(z["b32"], np.float64)
    if min((sel & np.isfinite(x)).sum() for x in (mir, b31, b32)) < MV.MIN_PX_TRIANGULAR:
        return None
    k0, k1 = np.flatnonzero(sel.any(axis=0))[[0, -1]]
    lat_r = lat.copy()
    lat_r[:, k0:k1 + 1][MV.filas_repetidas_modis(lat[:, k0:k1 + 1], int(np.asarray(z["linea"])[0, 0]))] = np.nan
    M, T31 = MV.remuestrear_grilla(lat_r, lon, mir, b31, g, en_grados=True)
    T32 = MV.remuestrear_grilla(lat_r, lon, b32, b32, g, en_grados=True)[0]
    with np.errstate(invalid="ignore", divide="ignore"):
        invalida = bool(np.isnan((M - T31) / (M + T31)).sum() >= np.floor(M.size / 2))
    memo, out = {}, {}

    def brazo(nombre, banda, lado, df, s, media=True):
        if banda == "a" and media:
            m = MV.detectar_mirova(M, T31, CAJA[lado], df, s, lam_mir=FAM["lam_mir"], lam_tir=FAM["lam_tir"])
        else:
            tn, ln = (T31, FAM["lam_tir"]) if banda == "a" else (T32, LAM_B32)
            ta, la = (T32, LAM_B32) if banda == "p" else (T31, FAM["lam_tir"])
            m = detectar(M, tn, ln, ta, la, CAJA[lado], df, s, media=media)
        k = (m.tobytes(), media)
        if k not in memo:
            memo[k] = potencia(M, m, hueco=media)   # los brazos sm_ no descartan la escena por ninguna de las dos reglas
        out[nombre] = memo[k]

    cand = 7 if volcan in CAJA7 else 5
    for b in BANDAS:
        for lado in LADOS:
            brazo(f"{b}{lado}", b, lado, dia, sg)
        if dia == 1 and sg < 12:
            brazo(f"sr_{b}", b, 5 if b == "a" else cand, dia, 90.0)
        if dia == 1:
            brazo(f"n_{b}", b, 5 if b == "a" else cand, 0, 90.0)
    if invalida:
        for b, lado in (("a", 5), ("h", 5), ("h", 7), ("p", 5), ("p", 7)):
            brazo(f"sm_{b}{lado}", b, lado, dia, sg, media=False)
    return {"z": round(geo["sensor_zenith"], 2), "dia": dia, "cenit_sol": round(geo["solar_zenith"], 2), "sunglint": round(sg, 2), "sin_dato": int(np.isnan(M).sum()),
            "linea": int(np.asarray(z["linea"])[i0]), "brazos": out}


def produccion(rad, lat, lon, ang, volcan, sensor):
    """La vía de producción sobre el gránulo entero, para el control."""
    v = VOLC[volcan]
    r = MV.calcular_vrp_granulo(rad, lat, lon, ang, volcan, v.get("vent_lat", v["lat"]), v.get("vent_lon", v["lon"]), v.get("inner_radius_km"), sensor, familia="MODIS")
    return None if r is None else float(r.get("vrp_mw") or 0.0)
