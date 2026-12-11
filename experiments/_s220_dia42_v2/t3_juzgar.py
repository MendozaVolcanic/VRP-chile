# -*- coding: utf-8 -*-
"""S220 día en los 42: juicio de cada alerta diurna contra Sentinel-2 y Landsat (piso A) y reglas R0 a R6.

POR QUÉ: aplica literal la vara del preregistro S220 (secciones 5 y 7). Disco de 3 km en torno a la alerta, escenas
de la fecha UTC de la alerta o la siguiente, caja de 4 km de semilado centrada en la alerta (t5_swir_puntos.py).
CONFIRMADA con >= 1 píxel caliente del piso A en el disco en cualquier escena; FALSA si no y alguna escena tiene el
disco limpio (>= 95 % del área del disco con dato válido, máscara de nube presente y <= 10 % de nube entre los
válidos); si no, SIN DATO con su causa. El área del disco se cuenta con el píxel de cada escena (20 m S2, 30 m
Landsat). En las LEJANAS la CONFIRMADA se parte en CONF_VOLC (a <= 3 km del centro de algún volcán de volcanoes.yaml)
y CONF_OTRA. Después, las reglas en orden y la prueba de fragilidad (SIN DATO por nube o borde contadas como FALSAS).

Entradas (cwd): alertas_diurnas.json (t2) y la carpeta swir/ con los índices y npz de t5 (todos los shards y los dos
sensores). Uso: python -I t3_juzgar.py <raiz_worktree>
"""
import io
import json
import math
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import yaml
from pyproj import Transformer

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
RAIZ = Path(sys.argv[1])
R_KM, MIN_VALIDO, MAX_NUBE, ATRIB_KM = 3.0, 0.95, 0.10, 3.0
MIN_J, MIN_P = 5, 0.5
cat = yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]

A = json.loads(Path("alertas_diurnas.json").read_text(encoding="utf-8"))
IDX = defaultdict(dict)          # punto -> {(sensor, escena): reg}
BUSQ = defaultdict(dict)         # punto -> {sensor: ok/error}
CARPETA = Path("swir")
for f in sorted(CARPETA.rglob("indice_*.json")):
    sensor = f.stem.split("_")[1]
    for pid, d in json.loads(f.read_text(encoding="utf-8")).items():
        BUSQ[pid][sensor] = d.get("busqueda_ok", False)
        for clave, reg in d.get("escenas", {}).items():
            reg = dict(reg, _dir=str(f.parent))
            IDX[pid][(sensor, clave)] = reg
SENSORES_CORRIDOS = sorted({f.stem.split("_")[1] for f in CARPETA.rglob("indice_*.json")})
_cache = {}


def km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(h))


def volcan_cercano(lat, lon):
    d, n = min((km(float(v["lat"]), float(v["lon"]), lat, lon), v["name"]) for v in cat)
    return n, d


def medir_disco(reg, lat, lon):
    ruta = Path(reg["_dir"]) / reg["npz"]
    if ruta not in _cache:
        _cache[ruta] = dict(np.load(ruta))
    z = _cache[ruta]
    t = z["transform"]
    x, y = Transformer.from_crs("EPSG:4326", reg["crs"], always_xy=True).transform(lon, lat)
    alto, ancho = z["valido"].shape
    cx = t[0] + (np.arange(ancho) + 0.5) * t[1]
    cy = t[3] + (np.arange(alto) + 0.5) * t[5]
    disco = (cx[None, :] - x) ** 2 + (cy[:, None] - y) ** 2 <= (R_KM * 1000) ** 2
    val = z["valido"] & disco
    nv = int(val.sum())
    hot = int((z["caliente"] & disco).sum())
    nube_frac = (float((z["nube"] & val).sum() / nv) if nv else None) if z["nube"].size else None
    n_disco = math.pi * (R_KM * 1000) ** 2 / (abs(t[1]) * abs(t[5]))
    frac_val = nv / n_disco
    limpia = frac_val >= MIN_VALIDO and nube_frac is not None and nube_frac <= MAX_NUBE
    return {"frac_valido": round(frac_val, 4), "frac_nube": None if nube_frac is None else round(nube_frac, 4),
            "hot": hot, "limpia": bool(limpia)}


def juzgar(a):
    d = date.fromisoformat(a["datetime_utc"][:10])
    fechas = {d.isoformat(), (d + timedelta(days=1)).isoformat()}
    esc = []
    for (sensor, clave), reg in IDX.get(a["id"], {}).items():
        f = (reg.get("fecha_utc") or reg.get("fecha_busqueda") or "")[:10]
        if f not in fechas:
            continue
        if not reg.get("ok"):
            esc.append({"sensor": sensor, "id": clave, "fecha": f, "error": reg.get("error")})
            continue
        m = medir_disco(reg, a["lat"], a["lon"])
        m.update(sensor=sensor, id=clave, fecha=reg["fecha_utc"])
        esc.append(m)
    if any(e.get("hot", 0) >= 1 for e in esc):
        et, causa = "CONFIRMADA", None
    elif any(e.get("limpia") and e.get("hot", 1) == 0 for e in esc):
        et, causa = "FALSA", None
    else:
        et = "SIN DATO"
        ok = [e for e in esc if "error" not in e]
        causa = "nube_o_borde" if ok else ("error" if esc else "sin_escena")
    if et == "CONFIRMADA" and a.get("estrato") == "LEJANA":
        n, dv = volcan_cercano(a["lat"], a["lon"])
        a["volcan_mas_cercano"], a["dist_volcan_mas_cercano_km"] = n, round(dv, 3)
        et = "CONF_VOLC" if dv <= ATRIB_KM else "CONF_OTRA"
    return et, causa, esc


def wilson(k, n, z=1.6449):
    if not n:
        return None
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return round(c - h, 3), round(c + h, 3)


def listar(lista, titulo):
    print(f"\n== {titulo}")
    for a in lista:
        et, causa, esc = juzgar(a)
        a["etiqueta"], a["causa_sin_dato"], a["escenas"] = et, causa, esc
        res = "; ".join(f"{e['sensor']} {str(e['fecha'])[:16]} " + (f"ERROR {str(e.get('error'))[:50]}" if "error" in e else
                        f"val={e['frac_valido']:.2f} nube={e['frac_nube']} hot={e['hot']} limpia={e['limpia']}")
                        for e in sorted(esc, key=lambda e: str(e["fecha"]))) or "sin escena esos dos días"
        extra = (f" d={a['dist_km']:.2f} km {a['estrato']} {a['semana']}" if "dist_km" in a else "")
        print(f"{a['id']} {a['volcan']:17s} {a['sensor']:17s} {a['datetime_utc'][:16]} vrp={a['vrp_mw']:8.3f}{extra}"
              f" -> {et}{' (' + causa + ')' if causa else ''}"
              f"{' [cercano: ' + a['volcan_mas_cercano'] + ' ' + str(a['dist_volcan_mas_cercano_km']) + ' km]' if a.get('volcan_mas_cercano') else ''}"
              f"\n      SWIR: {res}")


print("sensores SWIR con índice:", SENSORES_CORRIDOS)
for s in ("s2", "landsat"):
    fallas = sum(1 for d in BUSQ.values() if d.get(s) is False)
    print(f"   {s}: puntos con búsqueda fallida = {fallas}; puntos con búsqueda = {sum(1 for d in BUSQ.values() if s in d)}")
listar(A["alertas_diurnas"], "Alertas diurnas del brazo B en los 42 (W1, W2, W3)")
listar(A["chillan_alertas_publicadas"], "Sensibilidad de la vara: alertas diurnas publicadas de Chillán (6.4)")
listar(A.get("s219_alertas", []), "Anexo 11 (informativo): las alertas de S219 con la vara nueva")

dec = [a for a in A["alertas_diurnas"] if not a["terra"]]
cer = [a for a in dec if a["estrato"] == "CERCANA"]
lej = [a for a in dec if a["estrato"] == "LEJANA"]


def conteo(lista):
    return Counter(a["etiqueta"] for a in lista)


def tabla(lista, nombre):
    c = conteo(lista)
    sd = Counter(a["causa_sin_dato"] for a in lista if a["etiqueta"] == "SIN DATO")
    print(f"   {nombre}: N={len(lista)} {dict(c)} SIN DATO por causa {dict(sd)}")


print("\n== Tablas")
tabla(dec, "conjunto que decide (sin Terra)")
tabla(cer, "  CERCANAS")
tabla(lej, "  LEJANAS")
tabla([a for a in A["alertas_diurnas"] if a["terra"]], "MODIS_TERRA (no decide)")
tabla([a for a in dec if a["vrp_mw"] >= 1], "1 MW o más (no decide)")
for w in ("W1", "W2", "W3"):
    for e in ("CERCANA", "LEJANA"):
        tabla([a for a in dec if a["semana"] == w and a["estrato"] == e], f"{w} {e}")
for s in sorted({a["sensor"] for a in dec}):
    for e in ("CERCANA", "LEJANA"):
        tabla([a for a in dec if a["sensor"] == s and a["estrato"] == e], f"{s} {e}")
print("\n== Por volcán (conjunto que decide)")
pv = defaultdict(lambda: defaultdict(Counter))
for a in dec:
    pv[a["volcan"]][a["estrato"]][a["etiqueta"]] += 1
for v in sorted(pv):
    print(f"   {v:24s} CERCANA {dict(pv[v]['CERCANA'])}  LEJANA {dict(pv[v]['LEJANA'])}")
s219 = A.get("s219_alertas", [])
tabla([a for a in s219 if a["estrato"] == "CERCANA"], "Anexo 11, S219 CERCANAS (informativo)")
tabla([a for a in s219 if a["estrato"] == "LEJANA"], "Anexo 11, S219 LEJANAS (informativo)")
for a in s219:
    print(f"   {a['id']} {a['volcan']:14s} {a['datetime_utc'][:16]} d={a['dist_km']:6.2f} S219={a['etiqueta_s219']:10s} S220={a['etiqueta']}")
cch = conteo(A["chillan_alertas_publicadas"])
J_ch = cch["CONFIRMADA"] + cch["FALSA"]
sens = cch["CONFIRMADA"] / J_ch if J_ch else None
print(f"\nsensibilidad Chillán = {cch['CONFIRMADA']} / {J_ch} = {sens}  ({dict(cch)})")


def reglas(cer, lej, nube_es_falsa=False):
    def et(a):
        if nube_es_falsa and a["etiqueta"] == "SIN DATO" and a["causa_sin_dato"] == "nube_o_borde":
            return "FALSA"
        return a["etiqueta"]
    cn = Counter(et(a) for a in cer)
    cf = Counter(et(a) for a in lej)
    Cn, Fn = cn["CONFIRMADA"], cn["FALSA"]
    Jn = Cn + Fn
    pn = Cn / Jn if Jn else None
    Cv, Co, Ff = cf["CONF_VOLC"], cf["CONF_OTRA"], cf["FALSA"]
    Jf = Cv + Co + Ff
    pf = Cv / Jf if Jf else None
    ctrl = (A.get("control_chillan") or {}).get("pasa")
    est = {"Cn": Cn, "Fn": Fn, "Sn": cn["SIN DATO"], "Jn": Jn, "pn": pn, "Cv": Cv, "Co": Co, "Ff": Ff,
           "Sf": cf["SIN DATO"], "Jf": Jf, "pf": pf, "wilson_pn": wilson(Cn, Jn), "wilson_pf": wilson(Cv, Jf)}
    if not ctrl:
        return "R0", "no recomendar: el brazo B no reproduce el día de producción en Chillán", est
    if J_ch < MIN_J or sens is None or sens < MIN_P:
        return "R1", "no recomendar con esta vara: sensibilidad en Chillán bajo 0,5 o menos de 5 juzgadas", est
    if not cer and not lej:
        return "R2", "no encender: ninguna alerta diurna en el conjunto que decide", est
    if Jn < MIN_J:
        return "R3", "no encender por ahora: falta evidencia cercana (menos de 5 cercanas juzgadas)", est
    if pn < MIN_P:
        malos = {a["volcan"] for a in cer + lej if et(a) in ("FALSA", "CONF_OTRA")}
        cand = sorted(v for v in {a["volcan"] for a in cer}
                      if sum(1 for a in cer if a["volcan"] == v and et(a) == "CONFIRMADA") >= 2 and v not in malos)
        return "R4", ("no encender el día en los 42, tampoco con corte"
                      + (f"; candidatos uno por uno con corte de 5 km: {', '.join(cand)}" if cand else "")), est
    con_mal = sorted({a["volcan"] for a in cer + lej if et(a) in ("FALSA", "CONF_OTRA")})
    if Jf >= MIN_J and pf >= MIN_P:
        return "R5", "encender el día en los 42 (brazo B)" + (f"; con FALSA o CONF_OTRA en {', '.join(con_mal)}" if con_mal else ""), est
    return "R6", ("encender el día sólo con el corte de 5 km (brazo C); exige implementar el corte"
                  + (f"; con FALSA en {', '.join(con_mal)}" if con_mal else "")), est


r, rec, est = reglas(cer, lej)
r2, rec2, est2 = reglas(cer, lej, nube_es_falsa=True)
print(f"\n== Reglas: {est}")
print(f"control 6.1 pasa={(A.get('control_chillan') or {}).get('pasa')}; J_ch={J_ch}; sensibilidad={sens}")
print(f"REGLA {r}: {rec}")
print(f"\n== Fragilidad (SIN DATO por nube_o_borde contadas como FALSAS): {est2}")
print(f"REGLA {r2}: {rec2}")
print("RECOMENDACIÓN " + ("ROBUSTA (la regla no cambia)" if r2 == r else f"FRÁGIL (cambia de {r} a {r2})"))
Path("juicio.json").write_text(json.dumps({"alertas": A["alertas_diurnas"], "chillan": A["chillan_alertas_publicadas"],
                                           "s219": s219,
                                           "estadisticos": est, "estadisticos_fragilidad": est2, "sensibilidad": sens,
                                           "J_ch": J_ch, "regla": r, "recomendacion": rec, "regla_fragilidad": r2,
                                           "recomendacion_fragilidad": rec2}, indent=1, ensure_ascii=False, default=str),
                               encoding="utf-8")
