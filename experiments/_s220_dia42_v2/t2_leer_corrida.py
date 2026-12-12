# -*- coding: utf-8 -*-
"""S220 día en los 42: lee los artefactos del brazo B, controles 6.1 y 6.2 del preregistro, alertas y puntos SWIR.

POR QUÉ: adapta t2 de S219 (experiments/_s219_ab_dia42/t2_leer_corrida.py) al preregistro S220: tres semanas (W1 en
los 42, W2 y W3 en los 12), más de un trozo por volcán, distancia de cada alerta al centro del volcán y su estrato
(CERCANA a 5 km o menos, LEJANA más), records de MODIS_TERRA aparte (Terra cesó el 2026-12-01), noche de W1 contra
data/sombra_34 y de W2 y W3 contra data/historia_34, y el control de Chillán de S219 sin cambio de criterio en la
semana de control. Sólo cuenta; el juicio contra SWIR es de t3_juzgar.py. Escribe alertas_diurnas.json y puntos.json
(lo que t5_swir_puntos.py tiene que mirar).

Anexo 11 del preregistro: si se da el juicio.json de S219 (cuarto argumento), sus 17 alertas diurnas se agregan como
«s219_alertas» (ids s_...) para re-juzgarlas con la vara nueva; informativo, no entra en las reglas.

Uso: python -I t2_leer_corrida.py <raiz_worktree> <carpeta_artefactos> <carpeta_ref> [<juicio_s219.json>]
"""
import io
import json
import math
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
RAIZ, ART, REF = (Path(a) for a in sys.argv[1:4])
sys.path.insert(0, str(RAIZ))
import yaml  # noqa: E402

from pipeline.store import _solar_elevation  # noqa: E402

DOCE = ["Guallatiri", "Irruputuncu", "Ollague", "SanPedro", "SanJose", "LagunaDelMaule", "NevadoDeLongavi",
        "Callaqui", "CarranLosVenados", "MacaCay", "Osorno", "Hudson"]
TREINTA = ["AntillancaCasablanca", "Antuco", "ApagadoHualaihue", "Calbuco", "CerroAzulQuizapu", "CorcovadoYanteles",
           "DescabezadoGrande", "Fui", "Hornopiren", "Huequi", "Lanin", "Lautaro", "Lonquimay", "Maipo", "Melimoyu",
           "Mentolat", "Michinmahuida", "MochoChoshuenco", "MonteBurney", "Parinacota", "PuntiagudoCordonCenizos",
           "Quetrupillan", "Reclus", "Socompa", "Sollipulli", "Taapaca", "Tinguiririca", "Tolhuaca", "Yanteles",
           "YateHornopiren"]
SEMANAS = {"W1": ("2026-11-19", "2026-11-25"), "W2": ("2026-06-18", "2026-06-24"), "W3": ("2026-03-17", "2026-03-23")}
CONTROL = ("2026-11-26", "2026-12-02")
SENS = ("2026-11-19", "2026-12-02")   # preregistro 6.4: W1 más la semana de control
CORTE_KM = 5.0
CHILLAN = "NevadosDeChillan"
cat = {v["name"]: v for v in yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]}


def semanas_de(vol):
    return ["W1", "W2", "W3"] if vol in DOCE else ["W1"]


def fecha(r):
    return datetime.strptime(r["datetime_utc"][:16].replace("T", " "), "%Y-%m-%d %H:%M")


def es_dia(vol, r):
    return _solar_elevation(float(cat[vol]["lat"]), float(cat[vol]["lon"]), fecha(r)) > 0


def semana(r):
    d = r["datetime_utc"][:10]
    return next((w for w, (a, b) in SEMANAS.items() if a <= d <= b), None)


def clave(r):
    return (r["sensor"], r["datetime_utc"][:16].replace("T", " "))


def alerta(r):
    return (r.get("vrp_mw") or 0) > 0


def km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(h))


def posicion(r):
    lat = r.get("final_hotspot_lat") if r.get("final_hotspot_lat") is not None else r.get("hotspot_lat")
    lon = r.get("final_hotspot_lon") if r.get("final_hotspot_lon") is not None else r.get("hotspot_lon")
    return lat, lon


def cargar(vol):
    """Records del brazo B de un volcán, juntando sus trozos (un trozo por job; el último intento de cada uno)."""
    por_trozo = {}
    for f in sorted(ART.glob(f"trozo-{vol}-*/{vol}.json")):
        nombre = f.parent.name                       # trozo-<vol>-<idx>-<ini>_<fin>-intento-<n>
        base, _, intento = nombre.rpartition("-intento-")
        if base not in por_trozo or int(intento) > int(por_trozo[base][0]):
            por_trozo[base] = (intento, f)
    recs = {}
    for _, f in por_trozo.values():
        for r in json.loads(f.read_text(encoding="utf-8"))["records"]:
            recs[clave(r)] = r
    return list(recs.values()), sorted(por_trozo)


salida = {"alertas_diurnas": [], "por_volcan": {}, "control_noche": {}, "control_chillan": {},
          "chillan_alertas_publicadas": []}
print("== Brazo B por volcán y semana (records dentro de las semanas del preregistro)")
print(f"{'volcan':24s} {'sem':3s} {'rec':>4s} {'noche':>5s} {'dia':>4s} {'alN':>4s} {'alD':>4s} {'alD>=1':>6s}  dia por sensor")
tot = Counter()
for vol in DOCE + TREINTA:
    recs, trozos = cargar(vol)
    esperados = 2 if vol in DOCE else 1
    if len(trozos) != esperados:
        print(f"{vol:24s} SIN DATO: {len(trozos)} trozos de {esperados}")
    salida["por_volcan"][vol] = {"trozos": trozos}
    pub_s = json.loads((REF / "sombra_34" / f"{vol}.json").read_text(encoding="utf-8"))["records"]
    pub_h = (json.loads((REF / "historia_34" / f"{vol}.json").read_text(encoding="utf-8"))["records"]
             if vol in DOCE else [])
    for w in semanas_de(vol):
        rw = [r for r in recs if semana(r) == w]
        dia = [r for r in rw if es_dia(vol, r)]
        noche = [r for r in rw if not es_dia(vol, r)]
        ad = [r for r in dia if alerta(r)]
        an = [r for r in noche if alerta(r)]
        c = Counter(r["sensor"] for r in dia)
        print(f"{vol:24s} {w:3s} {len(rw):4d} {len(noche):5d} {len(dia):4d} {len(an):4d} {len(ad):4d} "
              f"{sum(1 for r in ad if r['vrp_mw'] >= 1):6d}  {dict(sorted(c.items()))}")
        tot.update({"rec": len(rw), "noche": len(noche), "dia": len(dia), "alN": len(an), "alD": len(ad)})
        salida["por_volcan"][vol][w] = {"records": len(rw), "noche": len(noche), "dia": len(dia),
                                        "alertas_noche": len(an), "alertas_dia": len(ad), "dia_por_sensor": dict(c)}
        for r in ad:
            lat, lon = posicion(r)
            d = km(float(cat[vol]["lat"]), float(cat[vol]["lon"]), lat, lon)
            salida["alertas_diurnas"].append({
                "volcan": vol, "semana": w, "sensor": r["sensor"], "datetime_utc": r["datetime_utc"],
                "vrp_mw": r["vrp_mw"], "lat": lat, "lon": lon, "dist_km": round(d, 3),
                "estrato": "CERCANA" if d <= CORTE_KM else "LEJANA", "terra": r["sensor"] == "MODIS_TERRA",
                "n_anomalous_pixels": r.get("n_anomalous_pixels"),
                "elev_solar": round(_solar_elevation(float(cat[vol]["lat"]), float(cat[vol]["lon"]), fecha(r)), 2)})
        # ---- 6.2 noche contra lo publicado (informativo)
        if w == "W1":
            ini_sombra = min((r["datetime_utc"][:10] for r in pub_s), default="9999")
            if ini_sombra > SEMANAS["W1"][0]:
                salida["control_noche"][f"{vol}|{w}"] = {"sin_publicado": f"sombra desde {ini_sombra}"}
                continue
            pub = pub_s
        else:
            pub = pub_h
        pubn = {clave(r): r for r in pub if semana(r) == w and not es_dia(vol, r)}
        bn = {clave(r): r for r in noche}
        pares = set(pubn) & set(bn)
        me = sum(1 for k in pares if alerta(pubn[k]) == alerta(bn[k]))
        mv = sum(1 for k in pares if abs((pubn[k]["vrp_mw"] or 0) - (bn[k]["vrp_mw"] or 0))
                 <= 0.001 * max(abs(pubn[k]["vrp_mw"] or 0), 1e-9) or (pubn[k]["vrp_mw"] or 0) == (bn[k]["vrp_mw"] or 0))
        salida["control_noche"][f"{vol}|{w}"] = {
            "fuente": "sombra_34" if w == "W1" else "historia_34", "pub": len(pubn), "B": len(bn), "pares": len(pares),
            "mismo_estado": me, "mismo_vrp": mv, "solo_pub": len(set(pubn) - set(bn)), "solo_B": len(set(bn) - set(pubn)),
            "difieren": [[k[0], k[1], pubn[k]["vrp_mw"], bn[k]["vrp_mw"]] for k in sorted(pares)
                         if alerta(pubn[k]) != alerta(bn[k])]}
print(f"TOTAL {dict(tot)}")
salida["totales"] = dict(tot)

print("\n== Alertas diurnas por semana, estrato y sensor (Terra aparte)")
cc = Counter((a["semana"], a["estrato"], "TERRA" if a["terra"] else "decide") for a in salida["alertas_diurnas"])
for k in sorted(cc):
    print("  ", k, cc[k])
print("   por sensor:", dict(Counter(a["sensor"] for a in salida["alertas_diurnas"])))

print("\n== Control 6.2: noche del brazo B contra lo publicado (informativo)")
cn = defaultdict(Counter)
for k, c in salida["control_noche"].items():
    if "sin_publicado" in c:
        print(f"{k:30s} sin control: {c['sin_publicado']}")
        continue
    print(f"{k:30s} {c['fuente']:11s} pub={c['pub']:3d} B={c['B']:3d} pares={c['pares']:3d} mismo_estado={c['mismo_estado']:3d} "
          f"mismo_vrp={c['mismo_vrp']:3d} solo_pub={c['solo_pub']:2d} solo_B={c['solo_B']:2d} difieren={c['difieren'][:4]}")
    cn[c["fuente"]].update({x: c[x] for x in ("pub", "B", "pares", "mismo_estado", "mismo_vrp", "solo_pub", "solo_B")})
for f, c in cn.items():
    print(f"TOTAL {f}: {dict(c)}  mismo estado = {c['mismo_estado'] / c['pares'] if c['pares'] else float('nan'):.4f}  "
          f"mismo vrp = {c['mismo_vrp'] / c['pares'] if c['pares'] else float('nan'):.4f}  (informativo, 0,95)")
salida["control_noche_total"] = {f: dict(c) for f, c in cn.items()}

# ---- 6.1 Chillán contra lo publicado (criterios de S219 sin cambio)
print("\n== Control 6.1: Chillán, brazo B contra data/mirova_equivalent publicado (diurnos de la semana de control)")
recs, trozos = cargar(CHILLAN)
pub = json.loads((REF / "NevadosDeChillan_publicado.json").read_text(encoding="utf-8"))["records"]
enc = lambda r: CONTROL[0] <= r["datetime_utc"][:10] <= CONTROL[1]  # noqa: E731
if len(trozos) != 1:
    print("SIN DATO", trozos)
    salida["control_chillan"] = {"sin_dato": trozos, "pasa": False}
else:
    pubd = {clave(r): r for r in pub if enc(r) and es_dia(CHILLAN, r)}
    bd = {clave(r): r for r in recs if enc(r) and es_dia(CHILLAN, r)}
    pares = sorted(set(pubd) & set(bd))
    sat = {k for k in pares if (pubd[k].get("regimen") or {}).get("perfil") == "_s172_retro_s218sat"}
    evalua = [k for k in pares if k not in sat]
    estado = sum(1 for k in evalua if alerta(pubd[k]) == alerta(bd[k]))
    razones = [bd[k]["vrp_mw"] / pubd[k]["vrp_mw"] for k in evalua if alerta(pubd[k]) and alerta(bd[k])]
    med = statistics.median(razones) if razones else float("nan")
    c1 = len(pares) / len(pubd) if pubd else float("nan")
    c2 = estado / len(evalua) if evalua else float("nan")
    ok = c1 >= 0.95 and c2 >= 0.95 and 0.99 <= med <= 1.01
    print(f"diurnos publicados={len(pubd)} diurnos B={len(bd)} pares={len(pares)} (criterio 1: {c1:.4f} >= 0,95)")
    print(f"pares del reproceso de saturacion S218 (excluidos de 2 y 3) = {len(sat)}")
    print(f"mismo estado de alerta = {estado} de {len(evalua)} (criterio 2: {c2:.4f} >= 0,95)")
    print(f"pares con alerta en los dos = {len(razones)}; mediana razon B/publicado = {med:.4f} (criterio 3: 0,99 a 1,01)")
    for k in pares:
        p, b = pubd[k], bd[k]
        if alerta(p) != alerta(b) or (alerta(p) and alerta(b) and abs(b["vrp_mw"] / p["vrp_mw"] - 1) > 0.01) or k in sat:
            print(f"   {k} pub={p['vrp_mw']} B={b['vrp_mw']} perfil_pub={(p.get('regimen') or {}).get('perfil')}"
                  f"{' [S218 sat]' if k in sat else ''}")
    for k in sorted(set(pubd) - set(bd)):
        print(f"   sin par en B: {k} pub={pubd[k]['vrp_mw']}")
    for k in sorted(set(bd) - set(pubd)):
        print(f"   sin par publicado: {k} B={bd[k]['vrp_mw']}")
    print(f"CONTROL 6.1: {'PASA' if ok else 'NO PASA'}")
    salida["control_chillan"] = {"pub": len(pubd), "B": len(bd), "pares": len(pares), "sat_s218": len(sat),
                                 "mismo_estado": estado, "evaluados": len(evalua), "mediana_razon": med,
                                 "n_razones": len(razones), "pasa": ok}
# ---- 6.4 alertas diurnas publicadas de Chillán para la sensibilidad de la vara
for r in pub:
    if SENS[0] <= r["datetime_utc"][:10] <= SENS[1] and es_dia(CHILLAN, r) and alerta(r):
        lat, lon = posicion(r)
        salida["chillan_alertas_publicadas"].append({"volcan": CHILLAN, "sensor": r["sensor"],
                                                      "datetime_utc": r["datetime_utc"], "vrp_mw": r["vrp_mw"],
                                                      "lat": lat, "lon": lon})
print(f"alertas diurnas publicadas de Chillán {SENS[0]} a {SENS[1]}: {len(salida['chillan_alertas_publicadas'])}")

# ---- ids y puntos para la vara
puntos = []
def pid(prefijo, a):
    """Id estable (volcán, sensor, minuto): permite juntar corridas SWIR parciales sin que cambien los ids."""
    return f"{prefijo}_{a['volcan']}_{a['sensor']}_{a['datetime_utc'][:16].replace('-', '').replace(' ', '').replace('T', '').replace(':', '')}"


for a in salida["alertas_diurnas"]:
    a["id"] = pid("a", a)
for a in salida["chillan_alertas_publicadas"]:
    a["id"] = pid("c", a)
salida["s219_alertas"] = []
if len(sys.argv) > 4:
    for i, a in enumerate(json.loads(Path(sys.argv[4]).read_text(encoding="utf-8"))["alertas"]):
        d = km(float(cat[a["volcan"]]["lat"]), float(cat[a["volcan"]]["lon"]), a["lat"], a["lon"])
        salida["s219_alertas"].append({"id": pid("s", a), "volcan": a["volcan"], "semana": "S219", "sensor": a["sensor"],
                                       "datetime_utc": a["datetime_utc"], "vrp_mw": a["vrp_mw"], "lat": a["lat"],
                                       "lon": a["lon"], "dist_km": round(d, 3),
                                       "estrato": "CERCANA" if d <= CORTE_KM else "LEJANA",
                                       "terra": a["sensor"] == "MODIS_TERRA", "etiqueta_s219": a["etiqueta"]})
assert len({a["id"] for a in salida["alertas_diurnas"] + salida["chillan_alertas_publicadas"] + salida["s219_alertas"]}) == \
    len(salida["alertas_diurnas"]) + len(salida["chillan_alertas_publicadas"]) + len(salida["s219_alertas"]), "ids repetidos"
for a in salida["alertas_diurnas"] + salida["chillan_alertas_publicadas"] + salida["s219_alertas"]:
    puntos.append({"id": a["id"], "volcan": a["volcan"], "fecha": a["datetime_utc"][:10], "lat": a["lat"], "lon": a["lon"]})
Path("alertas_diurnas.json").write_text(json.dumps(salida, indent=1, ensure_ascii=False), encoding="utf-8")
Path("puntos.json").write_text(json.dumps({"puntos": puntos}, indent=1, ensure_ascii=False), encoding="utf-8")
print(f"\nescrito alertas_diurnas.json ({len(salida['alertas_diurnas'])} alertas diurnas de los 42) y puntos.json "
      f"({len(puntos)} puntos)")
