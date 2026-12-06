"""Frente C, medición C07: huecos en el listado público de LANCE de MYD021KM (MODIS Aqua, NRT, colección 61), días
337 a 340 de 2026 (3 al 6 de diciembre), bajado en esta sesión el 2026-12-06 11:52 UTC (hora del servidor en
D:/vrp-trabajo/temporales/s213-audit/c/lance/h<dia>.txt). Cuatro llamadas, sin credencial y sin reintentos.

Pregunta 1: si Aqua tuviera huecos y el instrumento no los viera, la lista de huecos saldría vacía también en los días
338 y 339, ya reportados con huecos en el bloque S213: se vería. Pregunta 2: si el listado viniera vacío (instrumento
muerto), el número de gránulos sería 0 y el script sale con código 2. Control positivo: los días 338 y 339 deben
mostrar huecos que cubran 07:30-09:20 y 06:30-10:00 UTC respectivamente.
Denominador: gránulos de 5 minutos por día (288 en un día completo). Un hueco es una separación de más de 5 min
entre gránulos consecutivos.
"""
import json, sys
sys.stdout.reconfigure(encoding='utf-8')
D = "D:/vrp-trabajo/temporales/s213-audit/c/lance/"
total = 0
for dia in (337, 338, 339, 340):
    c = json.load(open(f"{D}d{dia}.json", encoding="utf-8"))["content"]
    hh = sorted({int(x["name"].split(".")[2]) for x in c if x["name"].endswith(".hdf")})
    total += len(hh)
    mins = [h // 100 * 60 + h % 100 for h in hh]
    huecos = [(a, b) for a, b in zip(mins, mins[1:]) if b - a > 5]
    f = lambda m: f"{m//60:02d}:{m%60:02d}"
    print(f"día {dia}: {len(hh)} gránulos, primero {f(mins[0])}, último {f(mins[-1])}")
    for a, b in huecos:
        print(f"   hueco {f(a+5)} a {f(b)} UTC ({b-a-5} min sin gránulo)")
if total == 0:
    sys.exit(2)
