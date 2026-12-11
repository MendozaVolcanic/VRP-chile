# -*- coding: utf-8 -*-
"""S219 A/B del día en los 42: juicio de cada alerta diurna contra Sentinel-2 (piso A) y OVDAS, y reglas R0 a R4.

POR QUÉ: aplica literal la vara del preregistro (secciones 4, 5 y 7): disco de 3 km en torno a la posición de la
alerta; escenas S2 de la fecha UTC de la alerta o la siguiente; CONFIRMADA si hay >= 1 píxel caliente del piso A en el
disco o reporte OVDAS; FALSA si no, y alguna escena está limpia en el disco (>= 95 % del disco con dato válido, máscara
de nube presente y <= 10 % de nube); si no, SIN DATO. La fracción de dato válido se mide contra el área completa del
disco (pi 3^2 km^2 en píxeles de 20 m), así que un disco que se sale de la caja de 10 km de semilado no está limpio.

Entradas: alertas_diurnas.json (t2), swir_s2/indice.json y sus npz (t1), ovdas.json (lista de confirmaciones OVDAS,
[] si no hay). Uso: python -I t3_juzgar.py
"""
import io
import json
import math
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

import numpy as np
from pyproj import Transformer

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
R_KM, MIN_VALIDO, MAX_NUBE = 3.0, 0.95, 0.10
PIX_M = 20.0
N_DISCO = math.pi * (R_KM * 1000) ** 2 / PIX_M ** 2

A = json.loads(Path("alertas_diurnas.json").read_text(encoding="utf-8"))
IDX = json.loads(Path("swir_s2/indice.json").read_text(encoding="utf-8"))
OV = json.loads(Path("ovdas.json").read_text(encoding="utf-8")) if Path("ovdas.json").exists() else []
ov_set = {(o["volcan"], o["fecha"]) for o in OV}
_cache = {}


def escena(nombre_npz):
    if nombre_npz not in _cache:
        _cache[nombre_npz] = dict(np.load(Path("swir_s2") / nombre_npz))
    return _cache[nombre_npz]


def medir_disco(reg, lat, lon):
    z = escena(reg["npz"])
    t = z["transform"]
    x, y = Transformer.from_crs("EPSG:4326", reg["crs"], always_xy=True).transform(lon, lat)
    alto, ancho = z["valido"].shape
    cx = t[0] + (np.arange(ancho) + 0.5) * t[1]
    cy = t[3] + (np.arange(alto) + 0.5) * t[5]
    d2 = (cx[None, :] - x) ** 2 + (cy[:, None] - y) ** 2
    disco = d2 <= (R_KM * 1000) ** 2
    val = z["valido"] & disco
    nv = int(val.sum())
    hot = int((z["caliente"] & disco).sum())
    if z["nube"].size:
        nube_frac = float((z["nube"] & val).sum() / nv) if nv else None
    else:
        nube_frac = None
    frac_val = nv / N_DISCO
    limpia = frac_val >= MIN_VALIDO and nube_frac is not None and nube_frac <= MAX_NUBE
    return {"frac_valido": round(frac_val, 4), "frac_nube": None if nube_frac is None else round(nube_frac, 4),
            "hot": hot, "limpia": limpia}


def juzgar(a):
    d = date.fromisoformat(a["datetime_utc"][:10])
    fechas = {d.isoformat(), (d + timedelta(days=1)).isoformat()}
    escenas = []
    for clave, reg in (IDX.get(a["volcan"]) or {}).items():
        if clave.startswith("_") or reg.get("fecha_utc", "")[:10] not in fechas:
            continue
        if not reg.get("ok"):
            escenas.append({"id": clave, "fecha": reg.get("fecha_utc"), "error": reg.get("error")})
            continue
        m = medir_disco(reg, a["lat"], a["lon"])
        m.update(id=clave, fecha=reg["fecha_utc"])
        escenas.append(m)
    ovdas = (a["volcan"], a["datetime_utc"][:10]) in ov_set
    if ovdas or any(e.get("hot", 0) >= 1 for e in escenas):
        etiqueta = "CONFIRMADA"
    elif any(e.get("limpia") and e.get("hot", 1) == 0 for e in escenas):
        etiqueta = "FALSA"
    else:
        etiqueta = "SIN DATO"
    return etiqueta, escenas, ovdas


def tabla(lista, titulo):
    print(f"\n== {titulo}")
    cuenta = Counter()
    por_vol = defaultdict(Counter)
    for a in lista:
        et, esc, ov = juzgar(a)
        a["etiqueta"], a["escenas"], a["ovdas"] = et, esc, ov
        cuenta[et] += 1
        por_vol[a["volcan"]][et] += 1
        resumen = "; ".join(f"{e['fecha'][:16]} " + (f"ERROR {str(e.get('error'))[:60]}" if "error" in e else
                            f"val={e['frac_valido']:.2f} nube={e['frac_nube']} hot={e['hot']} limpia={e['limpia']}")
                            for e in sorted(esc, key=lambda e: e["fecha"] or "")) or "sin escena S2 esos dos días"
        print(f"{a['volcan']:17s} {a['sensor']:17s} {a['datetime_utc'][:16]} vrp={a['vrp_mw']:8.3f} "
              f"pos=({a['lat']:.4f},{a['lon']:.4f}) clase={a.get('distance_class')} -> {et} {'(OVDAS)' if ov else ''}\n"
              f"      S2: {resumen}")
    print(f"TOTAL {titulo}: {dict(cuenta)}")
    for v, c in sorted(por_vol.items()):
        print(f"   {v:17s} {dict(c)}")
    return cuenta, por_vol


c12, pv12 = tabla(A["alertas_diurnas"], "Alertas diurnas del brazo B en los 12")
sub = [a for a in A["alertas_diurnas"] if a["vrp_mw"] >= 1]
print(f"   subconjunto de 1 MW o más (no decide): {dict(Counter(a['etiqueta'] for a in sub))}")
cch, _ = tabla(A.get("chillan_alertas_publicadas", []), "Sensibilidad de la vara: alertas diurnas publicadas de Chillán")
jz = cch["CONFIRMADA"] + cch["FALSA"]
sens = cch["CONFIRMADA"] / jz if jz else None
print(f"sensibilidad Chillán = {cch['CONFIRMADA']} / {jz} = {sens}")

# ---- Reglas del preregistro, sección 7
C, F, S = c12["CONFIRMADA"], c12["FALSA"], c12["SIN DATO"]
N = C + F + S
ctrl = (A.get("control_chillan") or {}).get("pasa")
print(f"\n== Reglas: C={C} F={F} S={S} N={N}; control 6.1 pasa={ctrl}; sensibilidad={sens}")
if not ctrl:
    regla, rec = "R0", "no recomendar: el brazo B no reproduce el día de producción en Chillán"
elif N == 0:
    regla, rec = "R1", "no encender por ahora: ninguna alerta diurna en los 12"
elif sens is None or sens < 0.5:
    regla, rec = "R1b", "no recomendar con esta vara: sensibilidad del SWIR en Chillán bajo 50 % o sin dato"
elif F >= 3:
    con_f = sorted(v for v, c in pv12.items() if c["FALSA"] > 0)
    buenos = sorted(v for v, c in pv12.items() if c["CONFIRMADA"] >= 1 and c["FALSA"] == 0)
    if len(con_f) <= 2 and buenos:
        regla, rec = "R2", f"encender sólo en: {', '.join(buenos)}"
    else:
        regla, rec = "R2", "no encender en los 42"
elif C >= 1 and F <= C and S <= N / 2:
    con_f = sorted(v for v, c in pv12.items() if c["FALSA"] > 0)
    regla, rec = "R3", "encender en los 42" + (f" (con falsas en {', '.join(con_f)})" if con_f else "")
else:
    regla, rec = "R4", "no encender por ahora: falta evidencia (sólo falsas o más de la mitad SIN DATO)"
print(f"REGLA {regla}: {rec}")
Path("juicio.json").write_text(json.dumps({"alertas": A["alertas_diurnas"], "chillan": A.get("chillan_alertas_publicadas", []),
                                           "C": C, "F": F, "S": S, "sensibilidad": sens, "regla": regla,
                                           "recomendacion": rec}, indent=1, ensure_ascii=False, default=str),
                               encoding="utf-8")
