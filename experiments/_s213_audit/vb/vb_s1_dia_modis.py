# vb_s1_dia_modis.py  (verificador frente B, S213)
# Instrumento: cuenta, sobre data/mirova_equivalent/*.json de e956bd923 (extraido con git archive a --base),
# los records MODIS por (dia/noche segun solar_zenith_deg del propio record y segun diag.dayflag) y por mes.
# Pregunta 1 (si estuviera roto, lo veria?): si el dia MODIS no estuviera encendido, la columna "dia" despues del
#   2026-11-21 seria 0; el control positivo es la columna noche (>0 siempre) y VIIRS dia (debe ser 0 siempre: flag false).
# Pregunta 2 (instrumento muerto?): si el script no leyera datos, el total seria 0 y se imprime el denominador.
# Ventana: todo el archivo base (hasta processed_utc max impreso). Denominador impreso por fila.
import json, sys, glob, os, collections
base = sys.argv[1]
dia_flags = collections.Counter()
tab = collections.defaultdict(lambda: collections.Counter())
maxproc = ""; n_total = 0; n_arch = 0
disc = collections.Counter()
for f in sorted(glob.glob(os.path.join(base, "data", "mirova_equivalent", "*.json"))):
    d = json.load(open(f, encoding="utf-8")); n_arch += 1
    for r in d["records"]:
        n_total += 1
        s = r.get("sensor", "")
        fam = "MODIS" if s.upper().startswith("MODIS") else ("V750" if s.endswith("_750") else "V375")
        dt = r.get("datetime_utc") or ""
        mes = dt[:7]
        sz = r.get("solar_zenith_deg")
        dg = (r.get("diag_codigo_mirova") or {}).get("dayflag")
        maxproc = max(maxproc, r.get("processed_utc") or "")
        if sz is None:
            cl = "sin_sz"
        else:
            cl = "dia" if sz < 90 else ("crep90_108" if sz < 108 else "noche")
        tab[(fam, "<2026-11-21" if dt < "2026-11-21" else ">=2026-11-21")][cl] += 1
        if dg is not None and sz is not None:
            disc[(dg, sz < 90)] += 1   # dayflag del .m es solar_zenith > 90 ? 0 : 1
        if fam == "MODIS" and cl == "dia":
            tab[("MODIS_dia_por_mes", mes)]["n"] += 1
            if (r.get("vrp_mw") or 0) > 0: tab[("MODIS_dia_por_mes", mes)]["con_vrp>0"] += 1
print("archivos", n_arch, "records", n_total, "max processed_utc", maxproc)
for k in sorted(tab, key=str): print(k, dict(tab[k]), "total", sum(tab[k].values()))
print("dayflag vs (sz<90):", dict(disc))
