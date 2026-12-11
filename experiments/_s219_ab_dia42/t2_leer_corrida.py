# -*- coding: utf-8 -*-
"""S219 A/B del día en los 42: lee los artefactos del brazo B y aplica los controles 6.1 y 6.2 del preregistro.

POR QUÉ: el preregistro fija qué es una pasada diurna (elevación solar > 0 en el centro del volcán con
pipeline/store.py::_solar_elevation), qué es una alerta (vrp_mw > 0) y cómo se controla el instrumento: Chillán contra lo
publicado en data/mirova_equivalent (6.1) y la noche de los 12 contra data/sombra_34 (6.2). Este script sólo cuenta;
no juzga contra SWIR (eso es t3_juzgar.py). Escribe alertas_diurnas.json para t3.

Uso: python -I t2_leer_corrida.py <raiz_worktree> <carpeta_artefactos_12> <carpeta_artefactos_chillan> <carpeta_ref>
"""
import io
import json
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
RAIZ, ART12, ARTCH, REF = (Path(a) for a in sys.argv[1:5])
sys.path.insert(0, str(RAIZ))
import yaml  # noqa: E402

from pipeline.store import _solar_elevation  # noqa: E402

DOCE = ["Guallatiri", "Irruputuncu", "Ollague", "SanPedro", "SanJose", "LagunaDelMaule", "NevadoDeLongavi",
        "Callaqui", "CarranLosVenados", "MacaCay", "Osorno", "Hudson"]
INI, FIN = "2026-11-26", "2026-12-02"
cat = {v["name"]: v for v in yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]}


def fecha(r):
    return datetime.strptime(r["datetime_utc"][:16].replace("T", " "), "%Y-%m-%d %H:%M")


def es_dia(vol, r):
    return _solar_elevation(float(cat[vol]["lat"]), float(cat[vol]["lon"]), fecha(r)) > 0


def en_semana(r):
    return INI <= r["datetime_utc"][:10] <= FIN


def cargar_artefacto(carpeta, vol):
    hallados = sorted(Path(carpeta).glob(f"trozo-{vol}-*/{vol}.json"))
    if len(hallados) != 1:
        return None, f"{len(hallados)} trozos"
    return json.loads(hallados[0].read_text(encoding="utf-8"))["records"], hallados[0].parent.name


def clave(r):
    return (r["sensor"], r["datetime_utc"][:16].replace("T", " "))


def alerta(r):
    return (r.get("vrp_mw") or 0) > 0


salida = {"alertas_diurnas": [], "por_volcan": {}, "control_noche": {}, "control_chillan": {}}

# ---- Brazo B de los 12
print("== Brazo B, 12 volcanes, semana", INI, "a", FIN)
print(f"{'volcan':18s} {'rec':>4s} {'noche':>5s} {'dia':>4s} {'alN':>4s} {'alD':>4s} {'alD>=1':>6s}  dia por sensor")
tot = Counter()
for vol in DOCE:
    recs, nombre_art = cargar_artefacto(ART12, vol)
    if recs is None:
        print(f"{vol:18s} SIN DATO ({nombre_art})")
        salida["por_volcan"][vol] = {"sin_dato": nombre_art}
        continue
    recs = [r for r in recs if en_semana(r)]
    dia = [r for r in recs if es_dia(vol, r)]
    noche = [r for r in recs if not es_dia(vol, r)]
    ad = [r for r in dia if alerta(r)]
    an = [r for r in noche if alerta(r)]
    c = Counter(r["sensor"] for r in dia)
    print(f"{vol:18s} {len(recs):4d} {len(noche):5d} {len(dia):4d} {len(an):4d} {len(ad):4d} "
          f"{sum(1 for r in ad if r['vrp_mw'] >= 1):6d}  {dict(sorted(c.items()))}")
    tot.update({"rec": len(recs), "noche": len(noche), "dia": len(dia), "alN": len(an), "alD": len(ad),
                "alD1": sum(1 for r in ad if r["vrp_mw"] >= 1)})
    salida["por_volcan"][vol] = {"artefacto": nombre_art, "records": len(recs), "noche": len(noche), "dia": len(dia),
                                 "alertas_noche": len(an), "alertas_dia": len(ad), "dia_por_sensor": dict(c)}
    for r in ad:
        lat = r.get("final_hotspot_lat") if r.get("final_hotspot_lat") is not None else r.get("hotspot_lat")
        lon = r.get("final_hotspot_lon") if r.get("final_hotspot_lon") is not None else r.get("hotspot_lon")
        pc = r.get("primary_cluster") or {}
        salida["alertas_diurnas"].append({
            "volcan": vol, "sensor": r["sensor"], "datetime_utc": r["datetime_utc"], "vrp_mw": r["vrp_mw"],
            "lat": lat, "lon": lon, "distance_class": r.get("distance_class"),
            "centroid_dist_km": pc.get("centroid_dist_km"), "final_hotspot_dist_km": r.get("final_hotspot_dist_km"),
            "n_anomalous_pixels": r.get("n_anomalous_pixels"),
            "elev_solar": round(_solar_elevation(float(cat[vol]["lat"]), float(cat[vol]["lon"]), fecha(r)), 2)})

    # ---- 6.2 noche contra la sombra publicada
    pub = json.loads((REF / "sombra_34" / f"{vol}.json").read_text(encoding="utf-8"))["records"]
    pubn = {clave(r): r for r in pub if en_semana(r) and not es_dia(vol, r)}
    bn = {clave(r): r for r in noche}
    pares = set(pubn) & set(bn)
    mismo_estado = sum(1 for k in pares if alerta(pubn[k]) == alerta(bn[k]))
    mismo_vrp = sum(1 for k in pares if abs((pubn[k]["vrp_mw"] or 0) - (bn[k]["vrp_mw"] or 0))
                    <= 0.001 * max(abs(pubn[k]["vrp_mw"] or 0), 1e-9) or ((pubn[k]["vrp_mw"] or 0) == (bn[k]["vrp_mw"] or 0)))
    salida["control_noche"][vol] = {"pub": len(pubn), "B": len(bn), "pares": len(pares), "mismo_estado": mismo_estado,
                                    "mismo_vrp": mismo_vrp, "solo_pub": len(set(pubn) - set(bn)),
                                    "solo_B": len(set(bn) - set(pubn)),
                                    "difieren": [[k[0], k[1], pubn[k]["vrp_mw"], bn[k]["vrp_mw"]] for k in sorted(pares)
                                                 if alerta(pubn[k]) != alerta(bn[k])]}
print(f"{'TOTAL':18s} {tot['rec']:4d} {tot['noche']:5d} {tot['dia']:4d} {tot['alN']:4d} {tot['alD']:4d} {tot['alD1']:6d}")
salida["totales"] = dict(tot)

print("\n== Control 6.2: noche del brazo B contra data/sombra_34 publicado")
cn = Counter()
for vol, c in salida["control_noche"].items():
    print(f"{vol:18s} pub={c['pub']:3d} B={c['B']:3d} pares={c['pares']:3d} mismo_estado={c['mismo_estado']:3d} "
          f"mismo_vrp={c['mismo_vrp']:3d} solo_pub={c['solo_pub']:2d} solo_B={c['solo_B']:2d} difieren={c['difieren']}")
    cn.update({k: c[k] for k in ("pub", "B", "pares", "mismo_estado", "mismo_vrp", "solo_pub", "solo_B")})
fr = cn["mismo_estado"] / cn["pares"] if cn["pares"] else float("nan")
print(f"TOTAL {dict(cn)}  fraccion mismo estado = {fr:.4f}  mismo vrp = "
      f"{cn['mismo_vrp'] / cn['pares'] if cn['pares'] else float('nan'):.4f}  (umbral informativo 0,95)")
salida["control_noche_total"] = dict(cn)

# ---- 6.1 Chillán contra lo publicado
print("\n== Control 6.1: Chillán, brazo B contra data/mirova_equivalent publicado (diurnos de la semana)")
vol = "NevadosDeChillan"
recs, nombre_art = cargar_artefacto(ARTCH, vol)
if recs is None:
    print("SIN DATO", nombre_art)
    salida["control_chillan"] = {"sin_dato": nombre_art}
else:
    pub = json.loads((REF / "NevadosDeChillan_publicado.json").read_text(encoding="utf-8"))["records"]
    pubd = {clave(r): r for r in pub if en_semana(r) and es_dia(vol, r)}
    bd = {clave(r): r for r in recs if en_semana(r) and es_dia(vol, r)}
    pares = sorted(set(pubd) & set(bd))
    sat = {k for k in pares if ((pubd[k].get("regimen") or {}).get("perfil") == "_s172_retro_s218sat")}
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
    print(f"alertas diurnas publicadas = {sum(alerta(r) for r in pubd.values())}; en B = {sum(alerta(r) for r in bd.values())}")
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
    # alertas diurnas publicadas de Chillán (para la sensibilidad de la vara, preregistro 5.2)
    for r in pubd.values():
        if alerta(r):
            salida.setdefault("chillan_alertas_publicadas", []).append({
                "volcan": vol, "sensor": r["sensor"], "datetime_utc": r["datetime_utc"], "vrp_mw": r["vrp_mw"],
                "lat": r.get("final_hotspot_lat"), "lon": r.get("final_hotspot_lon")})

Path("alertas_diurnas.json").write_text(json.dumps(salida, indent=1, ensure_ascii=False), encoding="utf-8")
print("\nescrito alertas_diurnas.json:", len(salida["alertas_diurnas"]), "alertas diurnas de los 12;",
      len(salida.get("chillan_alertas_publicadas", [])), "alertas diurnas publicadas de Chillán")
