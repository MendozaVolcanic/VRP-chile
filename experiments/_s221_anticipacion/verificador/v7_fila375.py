# -*- coding: utf-8 -*-
import datetime as dt, json, sys
sys.path.insert(0, r"D:\vrp-trabajo\temporales\s221\anticipacion\verificador")
import v1_recalculo as V
from v6_pasadas_en_tabla import tabla_pasadas
d = V.load("NevadosDeChillan"); tab = tabla_pasadas(d["M"])
def fila(sens, t, fam, tol=3):
    return any(s in fam and abs((t0 - t).total_seconds()) <= tol*60 for s, t0 in tab)
for ts, sens in (("2026-05-14 05:48","N21"),("2026-05-19 05:54","N21"),("2026-05-19 05:06","SNPP"),("2026-09-04 05:30","N21"),("2026-09-05 05:48","SNPP"),("2026-08-31 01:15","TERRA")):
    t = dt.datetime.strptime(ts, "%Y-%m-%d %H:%M")
    print(ts, sens, "fila VIIRS375:", fila(sens, t, ("VIIRS375",)), "| fila VIIRS750:", fila(sens, t, ("VIIRS",)), "| fila MODIS:", fila(sens, t, ("MODIS",)))
