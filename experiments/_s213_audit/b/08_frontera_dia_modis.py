# -*- coding: utf-8 -*-
"""Frente B, S213: la frontera del día MODIS que usa la auditoría semanal, medida con la función del repo.

Lo declarado: ficha SDA v1.71 (historial, l. 139 en e956bd923): «La historia no se reprocesa de día: el NRT procesa
hacia adelante y rellena sólo sus 7 días hacia atrás. La auditoría y las vigilancias cuentan las alertas diurnas de
MIROVA desde el primer registro MODIS diurno publicado». scripts/auto_audit_weekly.py l. 384-393: la frontera es el
primer record MODIS con elevación solar > 0, una sola para los volcanes de VOLS; motivo: sin frontera, las pasadas
diurnas de MIROVA anteriores al encendido contaban como «miramos y no vimos».

Efectivo: se importa auto_audit_weekly desde la instantánea de main (D:\\vrp-trabajo\\temporales\\s213-audit\\main) y
se llama inicio_dia_modis(directorio=<copia de los 11 JSON de e956bd923 en el temporal>). Además se lista, por
volcán, el primer record MODIS con elevación > 0 según la misma _solar_elevation, para ver qué record fija la frontera.

Pregunta 1: si la frontera estuviera corrida, ¿se ve? Sí: sale la fecha y el record que la fija.
Pregunta 2: si el instrumento estuviera muerto, ¿se ve distinto? Sí: None (sin records diurnos) o error de import.
Control positivo: con la frontera fijada a mano al 2026-11-22 (fijar_inicio_dia_modis), una pasada MODIS diurna de
MIROVA del 2026-10-14 13:05 en Chillán (la que cita el comentario de l. 389) debe salir descartada; con la frontera
efectiva, se informa si sale contada.

USO: python 08_frontera_dia_modis.py
"""
import io
import json
import os
import sys
from datetime import datetime, timezone

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
MAIN = r"D:\vrp-trabajo\temporales\s213-audit\main"
DATOS = r"D:\vrp-trabajo\temporales\s213-audit\b\data_base"
os.environ.setdefault("VRP_PROFILE", "mirova_equivalent")
sys.path.insert(0, MAIN)
sys.path.insert(0, os.path.join(MAIN, "scripts"))
os.chdir(MAIN)
import auto_audit_weekly as A  # noqa: E402

print("VOLS de la auditoría:", A.VOLS)
coords = A._coords_por_volcan()
print("\nprimer record MODIS con elevación solar > 0 (regla de la auditoría), por volcán:")
for v in A.VOLS:
    ruta = os.path.join(DATOS, v + ".json")
    if not os.path.exists(ruta) or v not in coords:
        print(" ", v, "SIN DATO")
        continue
    recs = json.load(open(ruta, encoding="utf-8"))["records"]
    lat, lon = coords[v]
    primero = None
    for r in sorted((r for r in recs if str(r.get("sensor", "")).startswith("MODIS")), key=lambda r: r["datetime_utc"]):
        dt = datetime.strptime(r["datetime_utc"], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
        e = A._solar_elevation(lat, lon, dt)
        if e > 0:
            primero = (r["datetime_utc"], round(e, 2), r.get("solar_zenith_deg"),
                       (r.get("diag_codigo_mirova") or {}).get("dayflag"))
            break
    print(" ", v, primero)

ini = A.inicio_dia_modis(directorio=DATOS)
print("\nFRONTERA efectiva inicio_dia_modis(e956bd923) =", ini)

# control positivo
latc, lonc = coords["NevadosDeChillan"]
dt = datetime(2026, 10, 14, 13, 5, tzinfo=timezone.utc)
A.fijar_inicio_dia_modis(datetime(2026, 11, 22, tzinfo=timezone.utc))
print("control: frontera 2026-11-22 -> pasada Chillán 2026-10-14 13:05 descartada por diurna =",
      A.es_pasada_diurna_descartada("MODIS", latc, lonc, dt))
A.fijar_inicio_dia_modis(ini)
print("efectiva: frontera", ini, "-> la misma pasada descartada por diurna =",
      A.es_pasada_diurna_descartada("MODIS", latc, lonc, dt))
