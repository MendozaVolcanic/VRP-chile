"""M6 (auditoría S213, frente F): la historia de San Pedro (data/historia_34/SanPedro.json en e956bd923) se procesó
con la grilla anterior a la corrección S190 (19ff4c3c9, centro -21,88/-68,40 a -21,89/-68,39). ¿Cuántas pasadas con
calor cambian de lado de los 5 km de la cumbre (RADIO_CUMBRE_SOMBRA_KM del tablero) si se mide desde el centro nuevo?

Pregunta 1: si la grilla vieja moviera la clasificación, ¿lo vería? Sí: cuenta las pasadas con vrp_mw > 0 cuya posición
publicada queda a <= 5 km de un centro y a > 5 km del otro. Control positivo: con un centro corrido 10 km, la cuenta
tiene que subir. Pregunta 2: instrumento muerto = 0 records leídos; se imprime el total.
Límite: no reprocesa; la detección misma (qué píxeles alertan) también depende de la grilla y eso no se mide aquí.
Uso: git show e956bd923:data/historia_34/SanPedro.json > archivo; python m6_sanpedro_historia.py archivo
"""
import io
import json
import math
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
VIEJO, NUEVO = (-21.88, -68.40), (-21.89, -68.39)


def km(a, b):
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    x = math.radians(b[1] - a[1]) * math.cos((p1 + p2) / 2)
    return 6371.0 * math.hypot(x, p2 - p1)


regs = json.load(open(sys.argv[1], encoding="utf-8"))["records"]
print("records:", len(regs), "| del", min(r["datetime_utc"] for r in regs), "al", max(r["datetime_utc"] for r in regs))
print("separación de los dos centros: %.2f km" % km(VIEJO, NUEVO))
con = [r for r in regs if (r.get("vrp_mw") or 0) > 0 and r.get("final_hotspot_lat") is not None]
print("con vrp_mw > 0 y posición publicada:", len(con))


def cruces(c_alt):
    n, ej = 0, []
    for r in con:
        p = (r["final_hotspot_lat"], r["final_hotspot_lon"])
        a, b = km(VIEJO, p) <= 5, km(c_alt, p) <= 5
        if a != b:
            n += 1
            ej.append((r["datetime_utc"], r["sensor"], round(r["vrp_mw"], 3), round(km(VIEJO, p), 2), round(km(c_alt, p), 2)))
    return n, ej


n, ej = cruces(NUEVO)
print("cambian de lado de los 5 km (viejo contra nuevo):", n)
for e in ej:
    print("   ", e)
dentro_v = sum(1 for r in con if km(VIEJO, (r["final_hotspot_lat"], r["final_hotspot_lon"])) <= 5)
dentro_n = sum(1 for r in con if km(NUEVO, (r["final_hotspot_lat"], r["final_hotspot_lon"])) <= 5)
print("a <= 5 km del centro viejo:", dentro_v, "| del nuevo:", dentro_n)
print("dist publicada (final_hotspot_dist_km) contra la del centro viejo y el nuevo, mediana de |dif| km:")
dv = sorted(abs((r.get("final_hotspot_dist_km") or 0) - km(VIEJO, (r["final_hotspot_lat"], r["final_hotspot_lon"]))) for r in con)
dn = sorted(abs((r.get("final_hotspot_dist_km") or 0) - km(NUEVO, (r["final_hotspot_lat"], r["final_hotspot_lon"]))) for r in con)
print("   viejo %.2f | nuevo %.2f" % (dv[len(dv) // 2], dn[len(dn) // 2]))
n10, _ = cruces((VIEJO[0] - 0.09, VIEJO[1]))
print("CONTROL positivo (centro corrido 10 km al sur): cambian de lado", n10)
