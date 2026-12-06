"""Frente C, medición C13: cruce del año 2026 a 2027 en las funciones de fecha que usan los crons (base e956bd923).
- scripts/ventana_sombra.py::ventana (ventana de 7 días hacia atrás de la sombra) con hoy = 2027-01-02.
- pipeline/lance_respaldo.py: las rutas de LANCE (año, día juliano) para días del 30-dic-2026 al 2-ene-2027,
  armadas igual que el código (dia.year, dia.timetuple().tm_yday).
Pregunta 1: si la ventana o el día juliano se rompieran al cruzar el año, saldrían días faltantes o un 2026/001: se
vería. Pregunta 2: control positivo: la ventana del 2026-12-06 tiene que traer 8 días que terminan en el 6-dic.
"""
import sys, inspect
from datetime import date, timedelta
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, "D:/vrp-trabajo/temporales/s213-audit/main/scripts")
sys.path.insert(0, "D:/vrp-trabajo/temporales/s213-audit/main")
import ventana_sombra as vs
print("firma:", inspect.signature(vs.ventana))
for hoy in (date(2026, 12, 6), date(2027, 1, 2), date(2027, 1, 1)):
    print(hoy, "->", vs.ventana(hoy))
for k in range(4):
    d = date(2026, 12, 30) + timedelta(days=k)
    print(f"{d}: ruta LANCE .../{d.year}/{d.timetuple().tm_yday:03d}")
w = vs.ventana(date(2026, 12, 6))
print("control:", w)
