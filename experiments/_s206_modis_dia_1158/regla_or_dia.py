"""S206, issue #1158: ¿MIROVA combina los umbrales contextuales de MODIS de día con «o» (texto de Coppola 2016a) o con el
máximo (código de VIIRS 750, lo que hace la vía)?

Para cada pasada MODIS DIURNA (dayflag 1) de la vía en los 11 Tier A desde 2026-10-31 12:35 UTC (inicio de MODIS de día,
meta.franjas.dia_desde_utc de comparacion_via_k.json), toma la celda decisiva del record (contraste c_nti, c_eti contra
los umbrales u = max(C1, mu + C2 sd) del .m) y pregunta si alertaría con la regla «o»: c > C1 (0,02 de día) en NTI y
en ETI. Cruza con la tabla de MIROVA (registro_vrp_consolidado.csv de Mirova-v1, el canal más creíble): alerta = fila
ALERTA_TERMICA con VRP > 0 en la misma pasada (minuto) y sensor MODIS.

LÍMITE: la celda decisiva es la más cercana a alertar con la regla del máximo; con la regla «o» podría alertar otra
celda. Por eso «o dispara en la decisiva» es una COTA INFERIOR de las pasadas que alertarían con «o».
Entradas: los JSON de data/mirova_equivalent de origin/main copiados en esta carpeta, y el CSV de Mirova-v1.
Salida: tabla en pantalla y regla_or_dia.json."""
import csv, io, json, sys
from datetime import datetime
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
AQUI = r"D:\vrp-trabajo\temporales\s206\i1158"
TIER_A = ['Lascar', 'Isluga', 'Lastarria', 'Tupungatito', 'PlanchonPeteroa', 'NevadosDeChillan', 'Copahue', 'Llaima',
          'Villarrica', 'PuyehueCordonCaulle', 'Chaiten']
NOMBRE_MV1 = {"Lascar": "Lascar", "Isluga": "Isluga", "Lastarria": "Lastarria", "Tupungatito": "Tupungatito",
              "PlanchonPeteroa": "PlanchonPeteroa", "NevadosDeChillan": "Nevados de Chillan", "Copahue": "Copahue",
              "Llaima": "Llaima", "Villarrica": "Villarrica", "PuyehueCordonCaulle": "Puyehue-Cordon Caulle",
              "Chaiten": "Chaiten"}
DESDE = "2026-10-31 12:35"
C1 = 0.02

mv1 = {}
nombres = set()
for f in csv.DictReader(open(AQUI + r"\mv1_registro_vrp_consolidado.csv", encoding="utf-8", newline="")):
    nombres.add(f["Volcan"])
    if f["Sensor"] != "MODIS":
        continue
    mv1[(f["Volcan"], f["Fecha_Satelite_UTC"][:16])] = (f["Tipo_Registro"], float(f["VRP_MW"] or 0))

filas = []
for v in TIER_A:
    nom = NOMBRE_MV1[v]
    if nom not in nombres:
        cand = [n for n in nombres if n.replace("-", " ").replace("ó", "o").lower().startswith(nom.split()[0].lower()[:5])]
        print("AVISO nombre", v, "no está tal cual en Mirova-v1; candidatos:", cand)
    for x in json.load(open(f"{AQUI}\\{v}.json", encoding="utf-8"))["records"]:
        if not x.get("via_codigo_mirova") or not x["sensor"].startswith("MODIS") or x["datetime_utc"][:16] < DESDE:
            continue
        dg = x.get("diag_codigo_mirova") or {}
        if dg.get("dayflag") != 1:
            continue
        cd = (dg.get("s1") or {}).get("celda_decisiva") or {}
        pub = bool(x.get("vrp_mw")) and x.get("distance_class") == "summit"
        ref = mv1.get((nom, x["datetime_utc"][:16]))
        mir_alerta = None if ref is None else (ref[0].startswith("ALERTA") and ref[1] > 0)
        o_dispara = (cd.get("c_nti") is not None and cd["c_nti"] > C1 and cd.get("c_eti") is not None and cd["c_eti"] > C1)
        filas.append({"volcan": v, "pasada": x["datetime_utc"][:16], "sensor": x["sensor"], "publica_via": pub,
                      "vrp_via": x.get("vrp_mw"), "mirova_alerta": mir_alerta, "vrp_mirova": None if ref is None else ref[1],
                      "o_dispara_decisiva": o_dispara, "c_nti": cd.get("c_nti"), "c_eti": cd.get("c_eti"),
                      "u_nti": cd.get("u_nti"), "margen_max": cd.get("margen"), "motivo_vacio": dg.get("motivo_vacio")})

json.dump(filas, open(AQUI + r"\regla_or_dia.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
con_ref = [f for f in filas if f["mirova_alerta"] is not None]
print("pasadas MODIS diurnas de la vía desde", DESDE, ":", len(filas), "; con fila de MIROVA en la tabla:", len(con_ref))
for nombre, cond in (("MIROVA alerta", lambda f: f["mirova_alerta"]), ("MIROVA sin alerta", lambda f: not f["mirova_alerta"])):
    g = [f for f in con_ref if cond(f)]
    print(f"\n{nombre}: {len(g)}")
    print("  la vía publica (regla del máximo):", sum(f["publica_via"] for f in g))
    print("  «o» dispara en la celda decisiva (cota inferior):", sum(f["o_dispara_decisiva"] for f in g))
    print("  «o» dispara y la vía no publica:", sum(f["o_dispara_decisiva"] and not f["publica_via"] for f in g))
print("\nMIROVA alerta y la vía no publica:")
for f in con_ref:
    if f["mirova_alerta"] and not f["publica_via"]:
        print(" ", f["volcan"], f["pasada"], f["sensor"], "MIROVA", f["vrp_mirova"], "c_nti", f["c_nti"], "c_eti", f["c_eti"],
              "u_nti", f["u_nti"], "margen", f["margen_max"], "o:", f["o_dispara_decisiva"], "motivo", f["motivo_vacio"])
por_volcan = {}
for f in con_ref:
    if f["o_dispara_decisiva"] and not f["mirova_alerta"]:
        por_volcan[f["volcan"]] = por_volcan.get(f["volcan"], 0) + 1
print("\n«o» dispara y MIROVA sin alerta, por volcán:", por_volcan)
