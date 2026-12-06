"""Frente C, medición C17: pipeline/fetch.py::cese_cumplido (base e956bd923) deja de buscar una plataforma cesada.
Pregunta 1: si no dejara de buscar Terra, el 2026-12-02 daría None: se vería. Pregunta 2: control positivo: Aqua (sin
cese anunciado) tiene que dar None siempre, y Terra el 2026-12-01 00:00 también None (ese día se busca entero, S209).
"""
import sys
from datetime import datetime, timezone
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, "D:/vrp-trabajo/temporales/s213-audit/main")
from pipeline.fetch import cese_cumplido
U = lambda *a: datetime(*a, tzinfo=timezone.utc)
casos = [("MODIS_TERRA", U(2026,12,1,0)), ("MODIS_TERRA", U(2026,12,2,0)), ("MODIS_AQUA", U(2027,6,1)),
         ("VIIRS_SNPP", U(2026,11,3)), ("VIIRS_NOAA20", U(2027,6,1)), ("Terra", U(2026,12,2)), ("terra", U(2026,12,2))]
r = {}
for p, d in casos:
    try:
        r[(p, d)] = cese_cumplido(p, d)
    except Exception as e:
        r[(p, d)] = f"EXC {type(e).__name__}: {e}"
    print(f"{p:14s} {d:%Y-%m-%d %H:%M} -> {r[(p, d)]}")
ok = r[("MODIS_AQUA", U(2027,6,1))] is None
print("CONTROL", "OK" if ok else "FALLIDO")
sys.exit(0 if ok else 2)
