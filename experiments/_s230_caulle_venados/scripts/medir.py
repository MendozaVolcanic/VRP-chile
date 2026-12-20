# -*- coding: utf-8 -*-
"""S223, laboratorio (perfil experimental): VRP nocturna VIIRS 375 por área en Puyehue Cordón Caulle, haya o no alerta.

POR QUÉ: MIROVA y la vía publican un número por pasada y sólo cuando algo cruza el umbral; un campo geotermal débil
vale 0 casi siempre. Aquí cada noche se mide la radiancia I4 en exceso de tres áreas (cráter 2011-2012, El Azufral,
Las Sopas) y de áreas de control del mismo tamaño en el flanco, para separar el calor real del ruido (A110).
El método está escrito en METODO.md (antes de mirar el resultado); este archivo sólo lo implementa. No toca nada de
producción: lee recortes ya bajados, el JSON publicado de la vía y el snapshot de MIROVA.

Uso: python -I medir.py <carpeta_salida>   (período por VRP_NOCHE_INI / VRP_NOCHE_FIN; recortes de diciembre por VRP_REC_DIC)
Entradas fijas (ver METODO.md, Datos): recortes de S220 hasta el 30-nov y de bajar_dic.py desde el 1-dic; insumos en
<carpeta_salida>/insumos (copias de origin/main: agua, JSON de la vía, snapshot de MIROVA; ERA5 y pronóstico de
Open-Meteo).
Salidas en <carpeta_salida>: pasadas.csv (pasada x área o control), noches.csv (lo de la lámina), resumen.json,
medir_salida.txt.
"""
import csv, glob, io, json, os, sys
from datetime import datetime, timedelta
import numpy as np
from scipy import ndimage

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import comun as C  # noqa: E402

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
OUT = sys.argv[1]
BASE = os.environ.get("VRP_BASE", OUT)        # carpeta con insumos/ y los recortes (V750 y MODIS escriben en subcarpetas)
INS = os.path.join(BASE, "insumos")
REC_NOV = "D:/vrp-trabajo/temporales/s220/senal_persistente/sopas_viirs/recortes"
REC_DIC = os.path.join(BASE, "recortes375_dic")
NOCHE_INI = os.environ.get("VRP_NOCHE_INI", "2026-11-13")   # período: METODO.md (los tres meses, cambio 6)
NOCHE_FIN = os.environ.get("VRP_NOCHE_FIN", "2026-12-13")
REC_DIC = os.environ.get("VRP_REC_DIC", REC_DIC)
NUBE_PCT = 80
SAL = io.open(os.path.join(OUT, "medir_salida.txt"), "w", encoding="utf-8")


def log(*a):
    print(*a, flush=True)
    print(*a, file=SAL, flush=True)


def noche_de(t):
    return (datetime.strptime(str(t)[:16].replace(" ", "T"), "%Y-%m-%dT%H:%M") - timedelta(hours=12)).date().isoformat()


def recortes():
    fs = {}
    dirs = {"V375": (REC_NOV, REC_DIC), "V750": (os.path.join(BASE, "recortes750"),),
            "MODIS": (os.path.join(BASE, "recortes_modis"),)}[C.SENSOR]
    dirs = [os.environ.get("VRP_REC_EXTRA", "")] + list(dirs) if os.environ.get("VRP_REC_EXTRA") else dirs
    for d in dirs:
        for f in glob.glob(os.path.join(d, "M*D_*.npz")) + glob.glob(os.path.join(d, "VJ*.npz")):
            fs.setdefault(os.path.basename(f), f)      # el mismo gránulo en las dos carpetas se lee una vez
    out = []
    for b, f in sorted(fs.items()):
        t = b[4:-4]
        t = f"{t[:13]}:{t[13:15]}"
        n = noche_de(t)
        if NOCHE_INI <= n <= NOCHE_FIN:
            out.append((n, t, b[:3], f))
    return out


def medir_disco(lat, lon, L, excl, cubierto, c_la, c_lo, R, corr=False, B4=None, B5=None):
    """VRP en MW de un disco (centro, R) con fondo = mediana del anillo (METODO.md). None si la pasada no lo cubre."""
    if C.dist(c_la, c_lo, C.PT[0], C.PT[1]) + R + C.ANILLO_EXT_KM > cubierto:
        return None
    d = C.dist(lat, lon, c_la, c_lo)
    ok = np.isfinite(L) & np.isfinite(d)
    dentro = ok & (d <= R)
    anillo = ok & (d >= R + C.ANILLO_INT_KM) & (d <= R + C.ANILLO_EXT_KM) & ~excl
    if dentro.sum() == 0 or anillo.sum() < C.MIN_ANILLO:
        return None
    la = L[anillo]
    med = np.median(la)
    mad = np.median(np.abs(la - med)) * 1.4826
    if mad > 0:
        la = la[la <= med + 3 * mad]
    if la.size < C.MIN_ANILLO:
        return None
    fondo = float(np.median(la))
    exceso = L[dentro] - fondo
    out = {"vrp_mw": float(C.COEF_MW * exceso.sum()), "fondo_L": fondo, "n_pix": int(dentro.sum()),
           "n_anillo": int(la.size), "exceso_max_L": float(exceso.max())}
    if corr:
        # Cambio declarado 2 (METODO.md): misma suma sobre L4 menos la radiancia I4 que predice I5. Predicción:
        # B(3,74 um; T_I5 + desfase), con desfase = mediana de (T_I4 - T_I5) en el anillo (de noche I4 sale unos grados
        # más fría que I5 por emisividad y atmósfera). Un calentamiento o enfriamiento parejo del píxel mueve I4 e I5
        # juntos y se cancela; un foco caliente subpíxel sube I4 mucho más que I5 y queda. Predecir con el desfase, y no
        # con B(T_I5) a secas, evita que un área más fría que su anillo gane exceso por la curvatura de Planck.
        k = anillo.copy()
        k[anillo] = L[anillo] <= med + 3 * mad if mad > 0 else True
        k &= np.isfinite(B5) & np.isfinite(B4)
        dc = dentro & np.isfinite(B5)
        if k.sum() >= C.MIN_ANILLO and dc.sum() > 0:
            desfase = float(np.median(B4[k] - B5[k]))
            exc_k = L[k] - C.planck_i4(B5[k] + desfase)
            exc = L[dc] - C.planck_i4(B5[dc] + desfase) - np.median(exc_k)
            out["vrp_corr_mw"] = float(C.COEF_MW * exc.sum())
            out["desfase_i4_i5_k"] = desfase
            out["dbt4_area_k"] = float(np.nanmean(B4[dentro]) - np.nanmedian(B4[k]))
            out["dbt5_area_k"] = float(np.nanmean(B5[dentro]) - np.nanmedian(B5[k]))
    return out


def nubes():
    def carga(f):
        e = json.load(open(os.path.join(INS, f), encoding="utf-8"))["hourly"]
        return {t: c for t, c in zip(e["time"], e["cloud_cover"]) if c is not None}
    return carga("era5_pcc.json"), carga("pronostico_pcc.json")


def hora_era5(t):
    x = datetime.strptime(t[:16], "%Y-%m-%dT%H:%M") + timedelta(minutes=30)
    return x.replace(minute=0).strftime("%Y-%m-%dT%H:00")


VIA_SENSORES = {"V375": ("VIIRS_NOAA20", "VIIRS_NOAA21"), "V750": ("VIIRS_NOAA20_750", "VIIRS_NOAA21_750"),
                "MODIS": ("MODIS_AQUA", "MODIS_TERRA")}[C.SENSOR]
MIROVA_SENSOR = {"V375": "VIIRS375", "V750": "VIIRS", "MODIS": "MODIS"}[C.SENSOR]
HORA_NOCHE_MAX = 11   # pasadas nocturnas sobre Chile entre 00 y 10 UTC (Terra ~01-03, VIIRS ~04-08, Aqua ~06-09)


def via_por_noche():
    d = json.load(open(os.path.join(INS, "PuyehueCordonCaulle.json"), encoding="utf-8"))
    out = {}
    for r in d["records"]:
        if r.get("via_codigo_mirova") is not True or r["sensor"] not in VIA_SENSORES:
            continue
        h = int(r["datetime_utc"][11:13])
        if h >= HORA_NOCHE_MAX:
            continue
        n = noche_de(r["datetime_utc"])
        if not NOCHE_INI <= n <= NOCHE_FIN:
            continue
        if (r.get("diag_codigo_mirova") or {}).get("motivo_vacio"):
            continue
        o = out.setdefault(n, {"vrp_max": 0.0, "pasadas": 0, "alertas": 0})
        o["pasadas"] += 1
        v = float(r.get("vrp_mw") or 0)
        # Sólo alertas ubicadas en el cráter (posición radiante a <= R + 0,75 km del vent): METODO.md, cambio 4.
        hla, hlo = r.get("final_hotspot_lat"), r.get("final_hotspot_lon")
        en_crater = hla is not None and C.dist(hla, hlo, C.AREAS[0][2], C.AREAS[0][3]) <= C.AREAS[0][4] + C.ANILLO_INT_KM
        if r.get("n_anomalous_pixels") and en_crater:
            o["alertas"] += 1
            o["vrp_max"] = max(o["vrp_max"], v)
    return out


def via_fuera_del_crater():
    """Pasadas V375 nocturnas (minuto UTC) en que la vía alertó sólo fuera del cráter (METODO.md, cambio 4b)."""
    d = json.load(open(os.path.join(INS, "PuyehueCordonCaulle.json"), encoding="utf-8"))
    dentro, fuera = set(), set()
    for r in d["records"]:
        if r.get("via_codigo_mirova") is not True or r["sensor"] not in VIA_SENSORES:
            continue
        if not r.get("n_anomalous_pixels") or r.get("final_hotspot_lat") is None:
            continue
        en = C.dist(r["final_hotspot_lat"], r["final_hotspot_lon"], C.AREAS[0][2], C.AREAS[0][3]) <= C.AREAS[0][4] + C.ANILLO_INT_KM
        (dentro if en else fuera).add(r["datetime_utc"][:16])
    return fuera - dentro


def mirova_por_noche():
    out = {}
    lejos = via_fuera_del_crater()
    for f in ("registro_vrp_consolidado.csv", "registro_vrp_ocr.csv"):
        for r in csv.DictReader(open(os.path.join(INS, f), encoding="utf-8")):
            if "aulle" not in r["Volcan"] or r["Sensor"] != MIROVA_SENSOR:
                continue
            t = r["Fecha_Satelite_UTC"]
            if int(t[11:13]) >= HORA_NOCHE_MAX:
                continue
            n = noche_de(t)
            if not NOCHE_INI <= n <= NOCHE_FIN:
                continue
            v = float(r["VRP_MW"] or 0)
            # Distancia_km de MIROVA mide desde el centro de su grilla (-40,59, -72,12); el cráter queda a ~7,6 km y su
            # borde a ~9,8 km. Una alerta a más de 10 km no es del cráter (METODO.md, cambio 4); sin distancia, se deja.
            if v > 0 and r["Distancia_km"] not in ("", None) and float(r["Distancia_km"]) > 10:
                v = 0.0
            if v > 0 and t[:16] in lejos:      # la vía ubica esa misma pasada fuera del cráter
                v = 0.0
            o = out.setdefault(n, {"vrp_max": 0.0, "registros": set()})
            o["registros"].add(t[:16])
            o["vrp_max"] = max(o["vrp_max"], v)
    return {k: {"vrp_max": v["vrp_max"], "pasadas": len(v["registros"])} for k, v in out.items()}


def main():
    polis = C.poligonos_agua(os.path.join(INS, "PuyehueCordonCaulle.geojson"))
    ctrl = {a[0]: C.controles(polis, a[4]) for a in C.AREAS}
    log(f"sensor {C.SENSOR}: coef {C.COEF_MW:.4f} MW por unidad de radiancia; anillo {C.ANILLO_INT_KM} a {C.ANILLO_EXT_KM} km "
        f"del borde; separación de controles {C.SEP_CTRL_KM} km")
    log(f"controles por radio (malla {C.MALLA_KM} km, lim {C.LIM_COBERTURA_KM} km): "
        + ", ".join(f"{k} R={a[4]} km: {len(ctrl[k])}" for k, a in zip(ctrl, C.AREAS)))
    era5, pron = nubes()
    rec = recortes()
    log(f"pasadas nocturnas en disco, noches {NOCHE_INI} a {NOCHE_FIN}: {len(rec)}")
    filas = []
    for n, t, plat, f in rec:
        d = np.load(f)
        lat, lon = d["lat"].astype(float), d["lon"].astype(float)
        zen = d["sensor_zenith"].astype(float)
        L, sat, B4, B5 = C.bandas(d)
        # S230, control positivo (PREREGISTRO.md): VRP_INYECTAR="clave:MW" suma a los píxeles del área un exceso de
        # radiancia parejo que vale exactamente MW en la suma de Wooster. Sin la variable no cambia nada.
        if os.environ.get("VRP_INYECTAR"):
            ki, mwi = os.environ["VRP_INYECTAR"].split(":")
            ai = [a for a in C.AREAS if a[0] == ki][0]
            di = (C.dist(lat, lon, ai[2], ai[3]) <= ai[4]) & np.isfinite(L)
            if di.any():
                L[di] += float(mwi) / (C.COEF_MW * di.sum())
        dd = C.dist(lat, lon, C.PT[0], C.PT[1])
        borde = np.concatenate([dd[0], dd[-1], dd[:, 0], dd[:, -1]])
        cubierto = float(np.nanmin(borde))
        agua = C.en_agua(polis, np.nan_to_num(lat), np.nan_to_num(lon))
        excl = ndimage.binary_dilation(agua, structure=np.ones((3, 3), bool))
        for _, la, lo, r in C.CALOR:
            excl |= C.dist(lat, lon, la, lo) < r + C.MARGEN_FONDO_KM
        # Cielo según la propia imagen (METODO.md, cambio 5): sobre la escena a <= 12 km de Las Sopas, sin agua.
        # Despejado probable si la diferencia I4 - I5 mediana está entre -1 y +1 K (nube alta da I4 - I5 positivo; una
        # capa baja, negativo) y el desvío de T_I5 es >= 2,5 K (el relieve deja ±8 K en noche despejada; una capa de
        # nubes lo borra).
        esc = (dd <= 12) & ~agua & np.isfinite(B5) & np.isfinite(B4)
        t5_std = float(np.std(B5[esc])) if esc.sum() > 50 else np.nan
        d45 = float(np.median(B4[esc] - B5[esc])) if esc.sum() > 50 else np.nan
        despejada = bool(-1.0 <= d45 <= 1.0 and t5_std >= 2.5)
        hh = hora_era5(t)
        cc, fuente = (era5[hh], "era5") if hh in era5 else ((pron[hh], "pronostico") if hh in pron else (None, ""))
        base = {"noche": n, "t_utc": t, "plat": plat, "nube_pct": cc, "nube_fuente": fuente, "cubierto_km": round(cubierto, 2),
                "escena_t5_std_k": round(t5_std, 2), "escena_d45_k": round(d45, 2), "despejada_imagen": despejada}
        for k, nom, la, lo, R in C.AREAS:
            m = medir_disco(lat, lon, L, excl, cubierto, la, lo, R, True, B4, B5)
            i = np.unravel_index(np.nanargmin(C.dist(lat, lon, la, lo)), lat.shape)
            dent = C.dist(lat, lon, la, lo) <= R
            filas.append({**base, "tipo": "area", "clave": k, "id": k, "lat": la, "lon": lo, "radio_km": R,
                          "cenit": round(float(zen[i]), 1), "n_sat": int((sat & dent).sum()), **(m or {"vrp_mw": None})})
            for j, (cla, clo) in enumerate(ctrl[k]):
                m = medir_disco(lat, lon, L, excl, cubierto, cla, clo, R, True, B4, B5)
                filas.append({**base, "tipo": "control", "clave": k, "id": f"{k}_c{j:03d}", "lat": cla, "lon": clo,
                              "radio_km": R, "cenit": None, "n_sat": int((sat & (C.dist(lat, lon, cla, clo) <= R)).sum()),
                              **(m or {"vrp_mw": None})})
    campos = ["noche", "t_utc", "plat", "tipo", "clave", "id", "lat", "lon", "radio_km", "vrp_mw", "fondo_L", "n_pix",
              "n_anillo", "exceso_max_L", "vrp_corr_mw", "desfase_i4_i5_k", "dbt4_area_k", "dbt5_area_k", "cenit", "n_sat", "nube_pct", "nube_fuente", "escena_t5_std_k", "escena_d45_k", "despejada_imagen", "cubierto_km"]
    with open(os.path.join(OUT, "pasadas.csv"), "w", newline="", encoding="utf-8") as fo:
        w = csv.DictWriter(fo, campos, extrasaction="ignore")
        w.writeheader()
        w.writerows(filas)
    # ---- por noche: máximo entre pasadas válidas (METODO.md, Por noche), para las dos medidas:
    # vrp_mw (la preregistrada) y vrp_corr_mw (cambio declarado 2: sin el calentamiento parejo que sube I4 e I5 juntos).
    noches = [(datetime.fromisoformat(NOCHE_INI) + timedelta(days=i)).date().isoformat()
              for i in range((datetime.fromisoformat(NOCHE_FIN) - datetime.fromisoformat(NOCHE_INI)).days + 1)]
    via, mir = via_por_noche(), mirova_por_noche()
    nub = {}
    for r in filas:
        if r["tipo"] == "area" and r["clave"] == "crater":
            nub.setdefault(r["noche"], []).append((r["nube_pct"], r["nube_fuente"], r["despejada_imagen"]))
    NUBES_V375 = {}
    if C.SENSOR != "V375":
        fv = os.environ.get("VRP_NUBES_V375", os.path.join(BASE, "noches.csv"))
        NUBES_V375 = {r["noche"]: r["nubes"] for r in csv.DictReader(open(fv, encoding="utf-8")) if r["nubes"] != "sin pasada"}
        log(f"nubes por noche desde VIIRS 375: {fv} ({len(NUBES_V375)} noches)")
    out = []
    for n in noches:
        cs = nub.get(n, [])
        if not cs:
            estado = "sin pasada"
        elif C.SENSOR != "V375" and n in NUBES_V375:
            estado = NUBES_V375[n]          # cambio 7: la noche según la imagen VIIRS 375 (la regla usa I4 - I5)
        else:
            estado = "despejada" if any(dj for _, _, dj in cs) else "nublada"   # cambio 5: según la imagen
        if not cs:
            era5_estado = "sin pasada"
        elif any(c is None for c, _, _ in cs):
            era5_estado = "sin dato" if all(c is None or c >= NUBE_PCT for c, _, _ in cs) else "despejada o parcial"
        else:
            era5_estado = "nublada" if all(c >= NUBE_PCT for c, _, _ in cs) else "despejada o parcial"
        out.append({"noche": n, "pasadas": len(cs), "nubes": estado, "pasadas_despejadas": sum(dj for _, _, dj in cs),
                    "nubes_era5": era5_estado,
                    "nube_min_pct": min((c for c, _, _ in cs if c is not None), default=None),
                    "nube_fuente": "/".join(sorted({f for _, f, _ in cs if f}))})
    res = {"sensor": C.SENSOR, "noches": len(noches), "pasadas": len(rec)}
    for med, suf in (("vrp_mw", ""), ("vrp_corr_mw", "_corr")):
        pn = {}
        for r in filas:
            if r.get(med) is None:
                continue
            o = pn.setdefault((r["id"], r["noche"]), r)
            if r[med] > o[med]:
                pn[(r["id"], r["noche"])] = r
        piso = {}
        for k, nom, la, lo, R in C.AREAS:
            v = np.array([pn[(f"{k}_c{j:03d}", n)][med] for j in range(len(ctrl[k])) for n in noches
                          if (f"{k}_c{j:03d}", n) in pn])
            piso[k] = {"n_valores": int(v.size), "p05": float(np.percentile(v, 5)), "p50": float(np.percentile(v, 50)),
                       "p95": float(np.percentile(v, 95)), "p99": float(np.percentile(v, 99)), "n_controles": len(ctrl[k])}
            log(f"[{med}] piso {nom} (R {R} km): {len(ctrl[k])} controles, {v.size} valores noche-control; "
                f"P5 {piso[k]['p05']:.2f}, P50 {piso[k]['p50']:.2f}, P95 {piso[k]['p95']:.2f}, P99 {piso[k]['p99']:.2f} MW")
        for fila in out:
            n = fila["noche"]
            for k, nom, la, lo, R in C.AREAS:
                r = pn.get((k, n))
                ctl = [pn[(f"{k}_c{j:03d}", n)][med] for j in range(len(ctrl[k])) if (f"{k}_c{j:03d}", n) in pn]
                fila[f"{k}{suf}_vrp_mw"] = None if r is None else round(r[med], 4)
                fila[f"{k}{suf}_t_utc"] = None if r is None else r["t_utc"]
                fila[f"{k}{suf}_cenit"] = None if r is None else r["cenit"]
                fila[f"{k}{suf}_n_sat"] = None if r is None else r["n_sat"]
                fila[f"{k}{suf}_dbt4_k"] = None if r is None or r.get("dbt4_area_k") is None else round(r["dbt4_area_k"], 2)
                fila[f"{k}{suf}_dbt5_k"] = None if r is None or r.get("dbt5_area_k") is None else round(r["dbt5_area_k"], 2)
                fila[f"{k}{suf}_sobre_ruido"] = None if r is None else bool(r[med] > piso[k]["p95"])
                fila[f"{k}{suf}_ctrl_p05"] = round(float(np.percentile(ctl, 5)), 4) if ctl else None
                fila[f"{k}{suf}_ctrl_p95"] = round(float(np.percentile(ctl, 95)), 4) if ctl else None
        res[f"piso{suf}"] = piso
        for k, nom, *_ in C.AREAS:
            v = [f for f in out if f[f"{k}{suf}_vrp_mw"] is not None]
            sob = [f for f in v if f[f"{k}{suf}_sobre_ruido"]]
            desp = [f for f in v if f["nubes"] != "nublada"]
            res[f"{k}{suf}"] = {"noches_con_dato": len(v), "noches_sobre_ruido": len(sob),
                                "noches_sobre_ruido_no_nubladas": int(sum(f[f"{k}{suf}_sobre_ruido"] for f in desp)),
                                "noches_no_nubladas": len(desp),
                                "mediana_mw": float(np.median([f[f"{k}{suf}_vrp_mw"] for f in v])) if v else None,
                                "max_mw": max((f[f"{k}{suf}_vrp_mw"] for f in v), default=None),
                                "pasadas_con_saturacion": sum(1 for r in filas if r["tipo"] == "area" and r["clave"] == k and r["n_sat"])}
            log(f"[{med}] {nom}: noches con dato {len(v)}; sobre el piso P95 {len(sob)} (no nubladas "
                f"{res[f'{k}{suf}']['noches_sobre_ruido_no_nubladas']} de {len(desp)}); mediana {res[f'{k}{suf}']['mediana_mw']:.2f} MW; "
                f"máximo {res[f'{k}{suf}']['max_mw']:.2f} MW; pasadas con saturación {res[f'{k}{suf}']['pasadas_con_saturacion']}; "
                f"noches sobre el piso: {', '.join(f['noche'][5:] for f in sob)}")
    for fila in out:
        n = fila["noche"]
        fila["via_vrp_max_mw"] = via.get(n, {}).get("vrp_max")
        fila["via_pasadas"] = via.get(n, {}).get("pasadas", 0)
        fila["via_alertas"] = via.get(n, {}).get("alertas", 0)
        fila["mirova_vrp_max_mw"] = mir.get(n, {}).get("vrp_max")
        fila["mirova_pasadas"] = mir.get(n, {}).get("pasadas", 0)
    with open(os.path.join(OUT, "noches.csv"), "w", newline="", encoding="utf-8") as fo:
        w = csv.DictWriter(fo, list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    # control de sentido: cráter contra la vía y MIROVA las noches en que alertaron
    for suf in ("", "_corr"):
        for etiqueta, col in (("vía", "via_vrp_max_mw"), ("MIROVA", "mirova_vrp_max_mw")):
            al = [f for f in out if (f[col] or 0) > 0 and f[f"crater{suf}_vrp_mw"] is not None]
            sin = [f for f in out if f[col] == 0 and f[f"crater{suf}_vrp_mw"] is not None]
            if not al:
                continue
            ratio = [f[f"crater{suf}_vrp_mw"] / f[col] for f in al]
            c = {"noches_alerta": len(al), "crater_sobre_piso": int(sum(f[f"crater{suf}_sobre_ruido"] for f in al)),
                 "mediana_ratio": float(np.median(ratio)), "min_ratio": float(min(ratio)), "max_ratio": float(max(ratio)),
                 "noches_sin_alerta": len(sin), "crater_sobre_piso_sin_alerta": int(sum(f[f"crater{suf}_sobre_ruido"] for f in sin))}
            res[f"control{suf}_{col}"] = c
            log(f"control{suf} {etiqueta}: {c['noches_alerta']} noches con alerta; cráter sobre el piso en {c['crater_sobre_piso']}; "
                f"mediana cráter/{etiqueta} {c['mediana_ratio']:.2f} (rango {c['min_ratio']:.2f} a {c['max_ratio']:.2f}); "
                f"noches con pasadas y sin alerta: {c['noches_sin_alerta']}, cráter sobre el piso en {c['crater_sobre_piso_sin_alerta']}")
    json.dump(res, open(os.path.join(OUT, "resumen.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
