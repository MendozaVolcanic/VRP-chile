# -*- coding: utf-8 -*-
"""Prueba sintética del analizador: un episodio con rampa de margen conocida y respuestas esperadas a mano."""
import datetime as dt, json, os, shutil, subprocess, sys, tempfile
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import anticipacion as A

tmp = tempfile.mkdtemp()
for d in ("mirova_equivalent", "guardia_k_viirs", "guardia_k_modis", "mirova"):
    os.makedirs(os.path.join(tmp, d))
shutil.copy(os.path.join(AQUI, "datos", "volcanoes.yaml"), tmp)
T0 = dt.date(2026, 5, 1)
prod, rut, mrec = [], [], []
n = dt.date(2026, 1, 10)
while n <= dt.date(2026, 10, 31):
    k = (n - T0).days
    m = 0.3 + 0.03 * ((n.toordinal() * 7919) % 5)          # ruido determinista 0,30 a 0,42
    if -10 <= k <= 40:
        m = min(1.3, 0.5 + 0.08 * (k + 10))                   # rampa: 0,8 en k=-6,25 -> -6; 1,0 en k=-3,75 -> -3
    if dt.date(2026, 1, 20) <= n <= dt.date(2026, 1, 21):
        m = 0.9                                              # falsa alarma corta en tiempo tranquilo (2 noches)
    ts = (dt.datetime.combine(n, dt.time(0, 0)) + dt.timedelta(hours=30)).strftime("%Y-%m-%d %H:%M")  # 06 UTC
    prod.append({"datetime_utc": ts, "solar_zenith_deg": 120, "vrp_mw": 1.0 if m >= 1 else 0,
                 "final_hotspot_dist_km": 0.5, "diag_codigo_mirova": {"s1": {"celda_decisiva": {"margen": m}}}})
    rut.append(ts)
    if 0 <= k <= 40:
        mrec.append({"datetime_utc": ts, "sensor": "VIIRS375", "VRP_MW": 1.0, "distancia_km": 0.5,
                     "source": "consolidado"})
    n += dt.timedelta(days=1)
for v in A.TIER_A:
    json.dump({"records": prod if v == "Villarrica" else []}, open(os.path.join(tmp, "mirova_equivalent", v + ".json"), "w"))
    for d in ("guardia_k_viirs", "guardia_k_modis"):
        json.dump({"records": []}, open(os.path.join(tmp, d, v + ".json"), "w"))
    json.dump({"records": mrec if v == "Villarrica" else [], "pasadas_tabla": {"rutina": {"VIIRS375": rut if v == "Villarrica" else []}}},
              open(os.path.join(tmp, "mirova", v + ".json"), "w"))
ep = os.path.join(tmp, "ep.csv")
open(ep, "w").write("id,volcan,T0,tipo,fuente\nE1,Villarrica,2026-05-01,prueba,sintetica\n")
sal = os.path.join(tmp, "sal")
A.main(tmp, ep, "-", sal)
R = json.load(open(os.path.join(sal, "resultado.json"), encoding="utf-8"))
f = R["episodios"][0]["det"]
def chk(c, msg):
    print(("OK   " if c else "FALLA") + " " + msg); assert c, msg
chk(R["episodios"][0]["primera_MIROVA"] == "2026-05-01", "MIROVA primera = T0")
chk(f["produccion"]["primera"] == "2026-04-28", "produccion primera = T0-3 (margen>=1 en k=-3)")
chk(f["margen>=1.0"]["primera"] == f["produccion"]["primera"], "control margen>=1 igual a produccion")
chk(f["margen>=0.8"]["primera"] == "2026-04-25", "margen>=0,8 primera = T0-6")
chk(f["margen>=0.8"]["antic_sost_dias"] == 6, "anticipacion sostenida 0,8 = 6 noches")
c = R["costos"]["Villarrica"]["det"]["margen>=0.8"]
chk(c["noches_senal"] == 2 and c["cumulos_sostenidos"] == 0, "falsa alarma de 2 noches: 2 noches, 0 cumulos sostenidos")
chk(f["margen>=0.8"]["veredicto"] == "CREIBLE", "veredicto CREIBLE con lambda 0")
chk(R["costos"]["Villarrica"]["n_quietas"] > 0, "hay noches tranquilas")
print("TODAS LAS PRUEBAS PASAN")
