# vb_s2_dia_historia.py (verificador frente B, S213)
# Mide: de las pasadas MODIS diurnas (solar_zenith_deg < 90, que coincide con dayflag=1 del .m) de data/mirova_equivalent
# en e956bd923, cuantas hay por fecha de pasada y por fecha de first_processed_utc/processed_utc/regimen, y cuantas alertas.
# P1: si el barrido del 2026-11-30 NO hubiera publicado dia en historia, las diurnas con datetime<2026-11-21 y
#     first_processed >= 2026-11-30 serian 0. Control positivo: las diurnas con datetime >= 2026-11-21 SI existen (NRT).
# P2: se imprimen n por celda; un 0 se lee junto a su denominador (diurnas totales).
# "alerta" = vrp_mw > 0 (campo del record); tambien se cuenta primary_cluster no nulo. Denominador: MODIS dia (sz<90).
import json, sys, glob, os, collections
base = sys.argv[1]
rows = []
for f in sorted(glob.glob(os.path.join(base, "data", "mirova_equivalent", "*.json"))):
    d = json.load(open(f, encoding="utf-8")); v = d["volcano"]
    for r in d["records"]:
        s = r.get("sensor", "")
        if not s.upper().startswith("MODIS"): continue
        sz = r.get("solar_zenith_deg")
        if sz is None or sz >= 90: continue
        rows.append((v, s, r["datetime_utc"], r.get("first_processed_utc") or r.get("processed_utc") or "", r.get("processed_utc") or "",
                     (r.get("regimen") or {}).get("origen"), (r.get("regimen") or {}).get("perfil"), r.get("vrp_mw") or 0,
                     r.get("primary_cluster") is not None, r.get("product_version"), sz))
print("MODIS diurnas (sz<90) total", len(rows))
def en(ini, fin): return [x for x in rows if ini <= x[2][:10] <= fin]
for etq, ini, fin in [("antes_31oct", "0000", "2026-10-30"), ("31oct_a_21nov(incl)", "2026-10-31", "2026-11-21"),
                      ("22nov_en_adelante", "2026-11-22", "9999")]:
    s = en(ini, fin)
    print(etq, "n", len(s), "vrp>0", sum(1 for x in s if x[7] > 0), "primary_cluster", sum(1 for x in s if x[8]))
# por fecha de first_processed (dia)
c = collections.Counter(); ca = collections.Counter()
for x in en("2026-10-31", "2026-11-21"):
    c[x[3][:10]] += 1
    if x[7] > 0: ca[x[3][:10]] += 1
print("31oct-21nov por fecha de first_processed:", dict(sorted(c.items())))
print("  de ellas vrp>0:", dict(sorted(ca.items())))
co = collections.Counter((x[5], x[6]) for x in en("2026-10-31", "2026-11-21")); print("origen/perfil:", dict(co))
cp = collections.Counter(x[9] for x in en("2026-10-31", "2026-11-21")); print("product_version:", dict(cp))
print("diurnas por datetime fuera de la ventana 31oct-21nov y antes de 21nov:")
for x in sorted(rows):
    if x[2][:10] < "2026-10-31": print("  ", x[:4], x[7], round(x[10], 2))
print("alertas diurnas 31oct-21nov:")
for x in sorted(en("2026-10-31", "2026-11-21"), key=lambda t: t[2]):
    if x[7] > 0: print("  ", x[0], x[1], x[2], "vrp", x[7], "fp", x[3])
