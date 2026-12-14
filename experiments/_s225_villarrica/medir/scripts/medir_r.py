# -*- coding: utf-8 -*-
"""S223, vrp-areas-otros (perfil experimental): VRP nocturna por área, haya o no alerta, en Lastarria y Nevados de
Chillán, con VIIRS 375, VIIRS 750 o MODIS. Es medir.py de pcc-vrp-areas (mismo cálculo por disco, mismo piso, mismo
máximo por noche, misma segunda medida) generalizado a otro volcán y a otro sensor; lo nuevo está en ../METODO.md.
No toca producción: lee recortes bajados aquí, el JSON publicado de la vía y los registros de MIROVA (copias en
../insumos).

Uso: python -I medir_v.py <v375|v750|modis> <Lastarria|NevadosDeChillan>
Salidas en ../salidas/<Volcan>/<sensor>/: pasadas.csv, noches.csv, resumen.json, medir_salida.txt.
"""
import csv, glob, io, json, os, sys
from datetime import datetime, timedelta
import numpy as np
from scipy import ndimage

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import comun_r as C  # noqa: E402   (S224: geometría desde VRP_GEOM)

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
SEN, VOL = sys.argv[1], sys.argv[2]
BASE = os.path.dirname(AQUI)
INS = os.environ.get("VRP_INS", os.path.join(BASE, "insumos"))
REC = os.environ.get("VRP_REC", os.path.join(BASE, "recortes", SEN, VOL))
OUT = os.environ.get("VRP_OUT", os.path.join(BASE, "salidas", VOL, SEN))   # S224: carpeta de salida por corrida
os.makedirs(OUT, exist_ok=True)
NOCHE_INI = os.environ.get("VRP_NOCHE_INI", "2026-11-13")
NOCHE_FIN = os.environ.get("VRP_NOCHE_FIN", "2026-12-13")
G = C.Geo(VOL)
S = C.SENSORES[SEN]
C.configurar(SEN)
SAL = io.open(os.path.join(OUT, "medir_salida.txt"), "w", encoding="utf-8")
SENSOR_VIA = {"v375": ("VIIRS_NOAA20", "VIIRS_NOAA21"), "v750": ("VIIRS_NOAA20_750", "VIIRS_NOAA21_750"),
              "modis": ("MODIS_AQUA", "MODIS_TERRA")}[SEN]
SENSOR_MIROVA = {"v375": "VIIRS375", "v750": "VIIRS", "modis": "MODIS"}[SEN]
VOLCAN_MIROVA = {"Lastarria": "Lastarria", "NevadosDeChillan": "Nevados de Chillan"}.get(VOL, VOL)


def log(*a):
    print(*a, flush=True)
    print(*a, file=SAL, flush=True)


def noche_de(t):
    return (datetime.strptime(str(t)[:16].replace(" ", "T"), "%Y-%m-%dT%H:%M") - timedelta(hours=12)).date().isoformat()


def recortes():
    out = []
    # S224: VRP_REC admite varias carpetas separadas por ';' (Cordón Caulle tiene recortes de S220 y de S223); si un
    # mismo nombre de pasada está en dos, manda la primera carpeta.
    vistos = {}
    for d in REC.split(";"):
        for g in glob.glob(os.path.join(d, "*.npz")):
            if ".tmp" not in g:
                vistos.setdefault(os.path.basename(g), g)
    for f in sorted(vistos.values(), key=os.path.basename):
        b = os.path.basename(f)
        t = b[4:-4]
        t = f"{t[:13]}:{t[13:15]}"
        n = noche_de(t)
        if NOCHE_INI <= n <= NOCHE_FIN:
            out.append((n, t, b[:3], f))
    return out


def cargar(f):
    """Devuelve lat, lon, L_mir, T_mir, T_tir, sat (muestra saturada), zen, n_b21 (MODIS: píxeles con banda 21)."""
    d = np.load(f)
    lat, lon = d["lat"].astype(float), d["lon"].astype(float)
    zen = d["sensor_zenith"].astype(float)
    if SEN == "v375":
        L = d["I04_rad"].astype(float)
        sat = (d["I04_qf"].astype(np.int64) & C.SAT_BIT) != 0
        L[sat] = C.TECHO_I04
        Tm, Tt = d["I04_bt"].astype(float), d["I05_bt"].astype(float)
        usa21 = np.zeros(L.shape, bool)
    elif SEN == "v750":
        L = d["M13_rad"].astype(float)
        sat = (d["M13_qf"].astype(np.int64) & C.SAT_BIT) != 0
        Tm, Tt = d["M13_bt"].astype(float), d["M15_bt"].astype(float)
        usa21 = np.zeros(L.shape, bool)
    else:
        b22, b21 = d["b22_rad"].astype(float), d["b21_rad"].astype(float)
        usa21 = ~np.isfinite(b22) & (np.isfinite(b21) | d["b21_sat"])   # D21: la 21 donde la 22 no es válida
        sat = usa21 & d["b21_sat"]
        b21 = np.where(d["b21_sat"], float(d["techo_b21"]), b21)
        L = np.where(usa21, b21, b22)
        lam = np.where(usa21, 3.929, 3.959)        # BAND21_LAMBDA, BAND22_LAMBDA de process_modis.py
        Tm = C.bt_inv(L, lam)
        Tt = C.bt_inv(d["b31_rad"].astype(float), 11.03)
    return lat, lon, L, Tm, Tt, sat, zen, usa21


def medir_disco(lat, lon, L, excl, cubierto, c_la, c_lo, R, hueco_rel, Tm, Tt):
    """VRP en MW de un área (centro, R, hueco) con fondo = mediana del anillo. None si la pasada no la cubre."""
    if G.dist(c_la, c_lo, G.pt[0], G.pt[1]) + R + C.ANILLO_EXT_KM > cubierto:
        return None
    d = G.dist(lat, lon, c_la, c_lo)
    ok = np.isfinite(L) & np.isfinite(d)
    dentro = ok & G.mascara(lat, lon, c_la, c_lo, R, hueco_rel)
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
    out = {"vrp_mw": float(S["coef"] * exceso.sum()), "fondo_L": fondo, "n_pix": int(dentro.sum()),
           "n_anillo": int(la.size), "exceso_max_L": float(exceso.max()),
           "vrp_max1_mw": float(S["coef"] * exceso.max())}   # S224: el píxel más caliente del área, en MW
    # Segunda medida (cambio declarado 2 de Cordón Caulle): MIR menos la radiancia MIR que predice la banda térmica
    # con el desfase mediano del anillo; un calentamiento parejo se cancela, un foco subpíxel queda.
    k = anillo.copy()
    k[anillo] = L[anillo] <= med + 3 * mad if mad > 0 else True
    k &= np.isfinite(Tt) & np.isfinite(Tm)
    dc = dentro & np.isfinite(Tt)
    if k.sum() >= C.MIN_ANILLO and dc.sum() > 0:
        desfase = float(np.median(Tm[k] - Tt[k]))
        exc_k = L[k] - C.planck(Tt[k] + desfase, S["lam_mir"])
        exc = L[dc] - C.planck(Tt[dc] + desfase, S["lam_mir"]) - np.median(exc_k)
        out["vrp_corr_mw"] = float(S["coef"] * exc.sum())
        out["vrp_corr_max1_mw"] = float(S["coef"] * exc.max())   # S224: el píxel más caliente, segunda medida
        out["desfase_mir_tir_k"] = desfase
        out["dbt_mir_area_k"] = float(np.nanmean(Tm[dentro]) - np.nanmedian(Tm[k]))
        out["dbt_tir_area_k"] = float(np.nanmean(Tt[dentro]) - np.nanmedian(Tt[k]))
    return out


def area_de(lat, lon):
    """Área a la que se atribuye una posición (METODO.md 8): alcance R + 0,75 km; si dos, la de menor d - R."""
    mejor = None
    for clave, nom, la, lo, R, h in G.areas:
        d = float(G.dist(lat, lon, la, lo))
        if d <= R + C.ALCANCE_ALERTA_KM and (mejor is None or d - R < mejor[1]):
            mejor = (clave, d - R)
    return None if mejor is None else mejor[0]


def via():
    """Por noche y área: máximo de vrp_mw de las alertas atribuidas; pasadas nocturnas; y el área de cada pasada."""
    d = json.load(open(os.path.join(INS, f"{VOL}.json"), encoding="utf-8"))
    por, pasadas, area_pasada = {}, {}, {}
    for r in d["records"]:
        if r.get("via_codigo_mirova") is not True or r["sensor"] not in SENSOR_VIA:
            continue
        if not 0 <= int(r["datetime_utc"][11:13]) <= 11:
            continue
        n = noche_de(r["datetime_utc"])
        if not NOCHE_INI <= n <= NOCHE_FIN or (r.get("diag_codigo_mirova") or {}).get("motivo_vacio"):
            continue
        pasadas[n] = pasadas.get(n, 0) + 1
        if not r.get("n_anomalous_pixels") or r.get("final_hotspot_lat") is None:
            continue
        a = area_de(r["final_hotspot_lat"], r["final_hotspot_lon"])
        area_pasada[r["datetime_utc"][:16]] = a or "fuera"
        if a:
            o = por.setdefault((n, a), {"vrp_max": 0.0, "alertas": 0})
            o["alertas"] += 1
            o["vrp_max"] = max(o["vrp_max"], float(r.get("vrp_mw") or 0))
    return por, pasadas, area_pasada


def mirova(area_pasada):
    """Por noche y área: máximo VRP de MIROVA atribuido (METODO.md 8). También lista de alertas sin atribuir."""
    mc = C.VOLCANES[VOL]["mirova_centro"]
    crater = G.areas[0]
    campos = G.areas[1:]
    lim_crater = crater[4] + C.ALCANCE_ALERTA_KM + float(G.dist(mc[0], mc[1], crater[2], crater[3]))
    lim_campo = min(float(G.dist(mc[0], mc[1], a[2], a[3])) - a[4] - C.ALCANCE_ALERTA_KM for a in campos)
    vias = {}
    for t, a in area_pasada.items():
        vias[datetime.strptime(t, "%Y-%m-%d %H:%M")] = a
    por, registros, sin_atribuir = {}, {}, []
    vistos = set()
    for f in ("vivo_registro_vrp_consolidado.csv", "vivo_registro_vrp_ocr.csv"):
        for r in csv.DictReader(open(os.path.join(INS, f), encoding="utf-8")):
            if r["Volcan"] != VOLCAN_MIROVA or r["Sensor"] != SENSOR_MIROVA:
                continue
            t = r["Fecha_Satelite_UTC"]
            if not 0 <= int(t[11:13]) <= 11:
                continue
            n = noche_de(t)
            if not NOCHE_INI <= n <= NOCHE_FIN:
                continue
            registros.setdefault(n, set()).add(t[:16])
            v = float(r["VRP_MW"] or 0)
            if v <= 0 or (t[:16], v) in vistos:
                continue
            vistos.add((t[:16], v))
            tt = datetime.strptime(t[:16], "%Y-%m-%d %H:%M")
            cerca = [a for tv, a in vias.items() if abs((tv - tt).total_seconds()) <= 120]
            if cerca:
                a = cerca[0] if cerca[0] != "fuera" else None
                como = "vía misma pasada"
            else:
                dk = r["Distancia_km"]
                if dk not in ("", None) and float(dk) <= lim_crater and float(dk) < lim_campo:
                    a, como = crater[0], "distancia"
                else:
                    a, como = None, "sin atribuir"
            if a is None:
                sin_atribuir.append({"noche": n, "t": t, "vrp_mw": v, "dist_km": r["Distancia_km"], "como": como})
                continue
            o = por.setdefault((n, a), {"vrp_max": 0.0})
            o["vrp_max"] = max(o["vrp_max"], v)
    return por, {k: len(v) for k, v in registros.items()}, sin_atribuir


def cielo_v375():
    """Etiqueta de cielo por noche de la corrida VIIRS 375 del mismo volcán (METODO.md 7)."""
    f = os.path.join(BASE, "salidas", VOL, "v375", "noches.csv")
    if not os.path.exists(f):
        return {}
    return {r["noche"]: r["nubes"] for r in csv.DictReader(open(f, encoding="utf-8"))}


_DC = os.path.join(BASE, "salidas", VOL, "diag_cielo.json")
SOLO_DMT = bool(json.load(open(_DC))["solo_dmt"]) if os.path.exists(_DC) else False


def main():
    log(f"anillo {C.ANILLO_INT_KM} a {C.ANILLO_EXT_KM} km del borde; margen del calor conocido {C.MARGEN_FONDO_KM} km; "
        f"separación de controles {C.SEP_CTRL_KM} km")
    log(f"cielo: {'sólo I4 - I5 (cambio declarado 1)' if SOLO_DMT else 'regla completa de Cordón Caulle'}")
    polis = C.poligonos_agua(os.path.join(INS, f"{VOL}.geojson"))
    ctrl = {a[0]: G.controles(polis, a[4], C.hueco_relativo(a)) for a in G.areas}
    log(f"{VOL} {S['nombre']}: controles por área (malla {C.MALLA_KM} km, lím {C.LIM_COBERTURA_KM} km): "
        + ", ".join(f"{a[0]} R={a[4]} km: {len(ctrl[a[0]])}" for a in G.areas))
    rec = recortes()
    log(f"pasadas nocturnas en disco, noches {NOCHE_INI} a {NOCHE_FIN}: {len(rec)}")
    filas = []
    n_borde = 0
    for n, t, plat, f in rec:
        if SEN == "modis" and bool(np.load(f).get("borde", False)):
            n_borde += 1     # medio volcán en un gránulo sin su vecino: no se mide (unir_modis.py no lo pudo juntar)
            continue
        lat, lon, L, Tm, Tt, sat, zen, usa21 = cargar(f)
        dd = G.dist(lat, lon, G.pt[0], G.pt[1])
        borde = np.concatenate([dd[0], dd[-1], dd[:, 0], dd[:, -1]])
        cubierto = float(np.nanmin(borde)) if np.isfinite(borde).any() else 0.0
        agua = C.en_agua(polis, np.nan_to_num(lat), np.nan_to_num(lon))
        excl = ndimage.binary_dilation(agua, structure=np.ones((3, 3), bool))
        for _, la, lo, r in G.calor:
            excl |= G.dist(lat, lon, la, lo) < r + C.MARGEN_FONDO_KM
        esc = (dd <= 12) & ~agua & np.isfinite(Tt) & np.isfinite(Tm)
        t_std = float(np.std(Tt[esc])) if esc.sum() > 50 else np.nan
        dmt = float(np.median(Tm[esc] - Tt[esc])) if esc.sum() > 50 else np.nan
        despejada = bool(-1.0 <= dmt <= 1.0 and (t_std >= 2.5 or SOLO_DMT))   # METODO.md, cambio declarado 1
        base = {"noche": n, "t_utc": t, "plat": plat, "cubierto_km": round(cubierto, 2),
                "escena_ttir_std_k": round(t_std, 2), "escena_dmir_tir_k": round(dmt, 2), "despejada_imagen": despejada,
                "escena_ttir_med_k": round(float(np.median(Tt[esc])), 2) if esc.sum() > 50 else None}
        for a in G.areas:
            k, nom, la, lo, R, _ = a
            hr = C.hueco_relativo(a)
            m = medir_disco(lat, lon, L, excl, cubierto, la, lo, R, hr, Tm, Tt)
            dist_c = G.dist(lat, lon, la, lo)
            i = np.unravel_index(np.nanargmin(dist_c), lat.shape)
            dent = G.mascara(lat, lon, la, lo, R, hr)
            filas.append({**base, "tipo": "area", "clave": k, "id": k, "lat": la, "lon": lo, "radio_km": R,
                          "cenit": round(float(zen[i]), 1), "n_sat": int((sat & dent).sum()),
                          "n_banda21": int((usa21 & dent).sum()), **(m or {"vrp_mw": None})})
            for j, (cla, clo) in enumerate(ctrl[k]):
                m = medir_disco(lat, lon, L, excl, cubierto, cla, clo, R, hr, Tm, Tt)
                filas.append({**base, "tipo": "control", "clave": k, "id": f"{k}_c{j:03d}", "lat": cla, "lon": clo,
                              "radio_km": R, "cenit": None,
                              "n_sat": int((sat & G.mascara(lat, lon, cla, clo, R, hr)).sum()), "n_banda21": None,
                              **(m or {"vrp_mw": None})})
    if SEN == "modis":
        log(f"recortes MODIS en el borde de su gránulo sin vecino, no medidos: {n_borde}")
    campos = ["noche", "t_utc", "plat", "tipo", "clave", "id", "lat", "lon", "radio_km", "vrp_mw", "fondo_L", "n_pix",
              "n_anillo", "exceso_max_L", "vrp_max1_mw", "vrp_corr_max1_mw", "vrp_corr_mw", "desfase_mir_tir_k", "dbt_mir_area_k", "dbt_tir_area_k", "cenit",
              "n_sat", "n_banda21", "escena_ttir_std_k", "escena_dmir_tir_k", "escena_ttir_med_k", "despejada_imagen",
              "cubierto_km"]
    with open(os.path.join(OUT, "pasadas.csv"), "w", newline="", encoding="utf-8") as fo:
        w = csv.DictWriter(fo, campos, extrasaction="ignore")
        w.writeheader()
        w.writerows(filas)
    noches = [(datetime.fromisoformat(NOCHE_INI) + timedelta(days=i)).date().isoformat()
              for i in range((datetime.fromisoformat(NOCHE_FIN) - datetime.fromisoformat(NOCHE_INI)).days + 1)]
    if os.environ.get("VRP_SIN_COMPARAR"):
        v_por, v_pas, area_pasada, m_por, m_reg, m_sin = {}, {}, {}, {}, {}, []
    else:
        v_por, v_pas, area_pasada = via()
        m_por, m_reg, m_sin = mirova(area_pasada)
    cielo375 = cielo_v375()
    propias = {}
    for r in filas:
        if r["tipo"] == "area" and r["clave"] == G.areas[0][0]:
            propias.setdefault(r["noche"], []).append(r["despejada_imagen"])
    out = []
    for n in noches:
        cs = propias.get(n, [])
        if SEN == "v375":
            estado = "sin pasada" if not cs else ("despejada" if any(cs) else "nublada")
        else:
            estado = cielo375.get(n, "sin dato")
        out.append({"noche": n, "pasadas": len(cs), "nubes": estado, "pasadas_despejadas_propias": sum(cs)})
    res = {"volcan": VOL, "sensor": SEN, "noches": len(noches), "pasadas": len(rec),
           "controles": {k: len(v) for k, v in ctrl.items()}}
    # ¿el sensor resuelve el área? (METODO.md 5): mediana de n_pix del área en las pasadas válidas >= 3
    resuelve = {}
    for a in G.areas:
        npx = [r["n_pix"] for r in filas if r["tipo"] == "area" and r["clave"] == a[0] and r.get("n_pix")]
        resuelve[a[0]] = {"mediana_n_pix": float(np.median(npx)) if npx else 0.0,
                          "resuelve": bool(npx and np.median(npx) >= C.MIN_PIX_RESUELVE)}
        log(f"{a[1]}: mediana de píxeles del área {resuelve[a[0]]['mediana_n_pix']:.1f}; "
            f"{'lo resuelve' if resuelve[a[0]]['resuelve'] else 'NO lo resuelve (< 3 píxeles)'}")
    res["resuelve"] = resuelve
    for med, suf in (("vrp_mw", ""), ("vrp_corr_mw", "_corr")):
        pn = {}
        for r in filas:
            if r.get(med) is None:
                continue
            o = pn.setdefault((r["id"], r["noche"]), r)
            if r[med] > o[med]:
                pn[(r["id"], r["noche"])] = r
        piso = {}
        for a in G.areas:
            k, nom, R = a[0], a[1], a[4]
            v = np.array([pn[(f"{k}_c{j:03d}", n)][med] for j in range(len(ctrl[k])) for n in noches
                          if (f"{k}_c{j:03d}", n) in pn])
            if v.size == 0:
                piso[k] = None
                log(f"[{med}] piso {nom}: sin valores de control")
                continue
            piso[k] = {"n_valores": int(v.size), "p05": float(np.percentile(v, 5)), "p50": float(np.percentile(v, 50)),
                       "p95": float(np.percentile(v, 95)), "p99": float(np.percentile(v, 99)), "n_controles": len(ctrl[k])}
            log(f"[{med}] piso {nom} (R {R} km): {len(ctrl[k])} controles, {v.size} valores noche-control; "
                f"P5 {piso[k]['p05']:.3f}, P50 {piso[k]['p50']:.3f}, P95 {piso[k]['p95']:.3f}, P99 {piso[k]['p99']:.3f} MW")
        for fila in out:
            n = fila["noche"]
            for a in G.areas:
                k = a[0]
                r = pn.get((k, n))
                ctl = [pn[(f"{k}_c{j:03d}", n)][med] for j in range(len(ctrl[k])) if (f"{k}_c{j:03d}", n) in pn]
                fila[f"{k}{suf}_vrp_mw"] = None if r is None else round(r[med], 4)
                fila[f"{k}{suf}_t_utc"] = None if r is None else r["t_utc"]
                fila[f"{k}{suf}_cenit"] = None if r is None else r["cenit"]
                fila[f"{k}{suf}_n_pix"] = None if r is None else r["n_pix"]
                fila[f"{k}{suf}_n_sat"] = None if r is None else r["n_sat"]
                fila[f"{k}{suf}_saturada"] = None if r is None else bool(r["n_sat"])
                fila[f"{k}{suf}_dbt_mir_k"] = None if r is None or r.get("dbt_mir_area_k") is None else round(r["dbt_mir_area_k"], 2)
                fila[f"{k}{suf}_dbt_tir_k"] = None if r is None or r.get("dbt_tir_area_k") is None else round(r["dbt_tir_area_k"], 2)
                fila[f"{k}{suf}_sobre_ruido"] = None if r is None or piso[k] is None else bool(r[med] > piso[k]["p95"])
                fila[f"{k}{suf}_ctrl_p05"] = round(float(np.percentile(ctl, 5)), 4) if ctl else None
                fila[f"{k}{suf}_ctrl_p95"] = round(float(np.percentile(ctl, 95)), 4) if ctl else None
        res[f"piso{suf}"] = piso
        for a in G.areas:
            k, nom = a[0], a[1]
            v = [f for f in out if f[f"{k}{suf}_vrp_mw"] is not None]
            vns = [f for f in v if not f[f"{k}{suf}_saturada"]]
            sob = [f for f in vns if f[f"{k}{suf}_sobre_ruido"]]
            desp = [f for f in vns if f["nubes"] == "despejada"]
            res[f"{k}{suf}"] = {"noches_con_dato": len(v), "noches_saturadas": len(v) - len(vns),
                                "noches_sobre_ruido_sin_saturar": len(sob),
                                "noches_despejadas_sin_saturar": len(desp),
                                "sobre_ruido_despejadas": int(sum(f[f"{k}{suf}_sobre_ruido"] for f in desp)),
                                "mediana_mw_sin_saturar": float(np.median([f[f"{k}{suf}_vrp_mw"] for f in vns])) if vns else None,
                                "max_mw_sin_saturar": max((f[f"{k}{suf}_vrp_mw"] for f in vns), default=None),
                                "pasadas_area_con_saturacion": sum(1 for r in filas if r["tipo"] == "area" and r["clave"] == k and r["n_sat"])}
            x = res[f"{k}{suf}"]
            log(f"[{med}] {nom}: noches con dato {len(v)} (saturadas {x['noches_saturadas']}); sobre el piso P95 "
                f"{len(sob)} de {len(vns)} sin saturar (despejadas: {x['sobre_ruido_despejadas']} de {len(desp)}); "
                f"mediana {x['mediana_mw_sin_saturar'] if x['mediana_mw_sin_saturar'] is None else round(x['mediana_mw_sin_saturar'], 3)} MW; "
                f"noches sobre el piso: {', '.join(f['noche'][5:] for f in sob)}")
    for fila in out:
        n = fila["noche"]
        fila["via_pasadas"] = v_pas.get(n, 0)
        fila["mirova_pasadas"] = m_reg.get(n, 0)
        for a in G.areas:
            k = a[0]
            fila[f"via_{k}_vrp_max_mw"] = v_por.get((n, k), {}).get("vrp_max", 0.0 if v_pas.get(n) else None)
            fila[f"mirova_{k}_vrp_max_mw"] = m_por.get((n, k), {}).get("vrp_max", 0.0 if m_reg.get(n) else None)
    with open(os.path.join(OUT, "noches.csv"), "w", newline="", encoding="utf-8") as fo:
        w = csv.DictWriter(fo, list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    with open(os.path.join(OUT, "mirova_sin_atribuir.csv"), "w", newline="", encoding="utf-8") as fo:
        w = csv.DictWriter(fo, ["noche", "t", "vrp_mw", "dist_km", "como"])
        w.writeheader()
        w.writerows(m_sin)
    log(f"MIROVA alertas sin atribuir a un área: {len(m_sin)}")
    # control de sentido por área: medida contra la vía y MIROVA las noches en que alertaron en esa área
    for a in G.areas:
        k, nom = a[0], a[1]
        for suf in ("", "_corr"):
            for etiqueta, col in (("vía", f"via_{k}_vrp_max_mw"), ("MIROVA", f"mirova_{k}_vrp_max_mw")):
                al = [f for f in out if (f[col] or 0) > 0 and f[f"{k}{suf}_vrp_mw"] is not None and not f[f"{k}{suf}_saturada"]]
                sin = [f for f in out if f[col] == 0 and f[f"{k}{suf}_vrp_mw"] is not None and not f[f"{k}{suf}_saturada"]]
                c = {"noches_alerta": len(al), "noches_sin_alerta": len(sin),
                     "sobre_piso_con_alerta": int(sum(bool(f[f"{k}{suf}_sobre_ruido"]) for f in al)),
                     "sobre_piso_sin_alerta": int(sum(bool(f[f"{k}{suf}_sobre_ruido"]) for f in sin))}
                if al:
                    ratio = [f[f"{k}{suf}_vrp_mw"] / f[col] for f in al]
                    c.update({"mediana_ratio": float(np.median(ratio)), "min_ratio": float(min(ratio)),
                              "max_ratio": float(max(ratio))})
                res[f"control{suf}_{etiqueta}_{k}"] = c
                log(f"control{suf} {etiqueta} {nom}: {c['noches_alerta']} noches con alerta sin saturar, sobre el piso "
                    f"{c['sobre_piso_con_alerta']}; " + (f"mediana medida/{etiqueta} {c['mediana_ratio']:.2f} "
                    f"({c['min_ratio']:.2f} a {c['max_ratio']:.2f}); " if al else "")
                    + f"sin alerta {c['noches_sin_alerta']}, sobre el piso {c['sobre_piso_sin_alerta']}")
    json.dump(res, open(os.path.join(OUT, "resumen.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
