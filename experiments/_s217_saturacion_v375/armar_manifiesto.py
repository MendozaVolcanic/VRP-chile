# Manifiesto de la medición A116: gránulos V375 candidatos a I04 saturado (t_max >= 330 K o px_saturados_crater > 0)
# de los 11 Tier A desde 2026-11-10, más 24 controles al azar (semilla 217). Por gránulo, todos los Tier A con record.
import json, random, sys, collections
sys.stdout.reconfigure(encoding="utf-8")
filas = json.load(open("D:/vrp-trabajo/temporales/s217/saturacion/records_v375_30d.json"))
por_gran = collections.defaultdict(list)
for f in filas:
    por_gran[f["granule"]].append(f)
cand = sorted({f["granule"] for f in filas if (f["tmax"] or 0) >= 330 or (f["sat"] or 0) > 0})
resto = sorted(set(por_gran) - set(cand))
random.seed(217)
ctrl = sorted(random.sample(resto, 24))
man = []
for rol, lista in (("candidato", cand), ("control", ctrl)):
    for g in lista:
        man.append({"granule": g, "rol": rol,
                    "volcanes": [{"volcan": f["volcan"], "dt": f["dt"], "vrp_publicado": f["vrp"], "tmax": f["tmax"],
                                  "sat_publicado": f["sat"]} for f in por_gran[g]]})
print(len(cand), "candidatos,", len(ctrl), "controles,", sum(len(m["volcanes"]) for m in man), "pares volcan-granulo")
json.dump(man, open(sys.argv[1], "w", encoding="utf-8"), indent=1, ensure_ascii=False)
