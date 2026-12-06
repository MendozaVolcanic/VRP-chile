# vb_s5_test1_via.py (verificador B, S213). Hallazgo 403: en produccion (records via_codigo_mirova=True de
# data/mirova_equivalent en e956bd923) el test absoluto NTI > u_abs (Test 1 del paper) es alerta directa.
# Medida: por familia de sensor, records via con diag_codigo_mirova.n_abs > 0 (celdas alertadas por NTI absoluto),
# cuantos de ellos tienen vrp_mw > 0, y cuantos records via con vrp_mw>0 tienen n_abs>0 y n_p1+n_p2 == 0 (alerta SOLO por Test 1).
# P1: si el Test 1 no detectara en la via, n_abs seria siempre 0 o sus celdas nunca llegarian a vrp. Control positivo: n_p1>0 (contextual) se ve igual.
# P2: n_abs ausente (None) se cuenta aparte: no es lo mismo que 0.
import json, sys, glob, os, collections
base = sys.argv[1]
c = collections.defaultdict(collections.Counter)
ej = []
for f in sorted(glob.glob(os.path.join(base, "data", "mirova_equivalent", "*.json"))):
    d = json.load(open(f, encoding="utf-8")); v = d["volcano"]
    for r in d["records"]:
        if not r.get("via_codigo_mirova"): continue
        s = r.get("sensor", "")
        fam = "MODIS" if s.upper().startswith("MODIS") else ("V750" if s.endswith("_750") else "V375")
        g = r.get("diag_codigo_mirova") or {}
        na, n1, n2 = g.get("n_abs"), g.get("n_p1"), g.get("n_p2")
        c[fam]["via"] += 1
        if na is None: c[fam]["n_abs_ausente"] += 1; continue
        if na > 0: c[fam]["n_abs>0"] += 1
        if na > 0 and (r.get("vrp_mw") or 0) > 0: c[fam]["n_abs>0 y vrp>0"] += 1
        if (n1 or 0) > 0: c[fam]["n_p1>0"] += 1
        if (r.get("vrp_mw") or 0) > 0: c[fam]["vrp>0"] += 1
        if (r.get("vrp_mw") or 0) > 0 and na > 0 and (n1 or 0) == 0 and (n2 or 0) == 0:
            c[fam]["vrp>0 alertada SOLO por Test 1 (n_p1=n_p2=0)"] += 1
            if len(ej) < 6: ej.append((v, s, r["datetime_utc"], na, r.get("vrp_mw")))
for k in sorted(c): print(k, dict(c[k]))
print("ejemplos solo-Test1:", ej)
