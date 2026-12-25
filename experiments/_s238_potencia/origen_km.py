"""S238: desde qué celda de su grilla mide MIROVA la Distancia_km que publica (D15). Sólo mide.

POR QUÉ: MIROVA no publica qué celdas alertó. Si se conoce la celda desde la que mide, su distancia dice qué celda
alertada quedó más lejos, y eso permite explicar por qué dos potencias difieren.
Cómo: en los pares de la misma pasada con potencia igual (3 % o menos) se supone que los dos alertaron las mismas celdas.
Se busca, entre las celdas ENTERAS a 6 o menos del centro, la que hace que la distancia a nuestra celda alertada más
lejana iguale la publicada. Se ajusta con la mitad de los pares y se prueba en la otra mitad. Control: distancias barajadas.
Entrada: pares_iguales.json (junto a este guion). Uso: python origen_km.py > origen_km_salida.txt
"""
import json
import random
from collections import defaultdict
from pathlib import Path

PASO = {"MODIS": 1.0, "VIIRS375": 0.375, "VIIRS750": 0.75}
TOL = 0.02
ORIGEN = {"MODIS": (25, 25), "VIIRS375": (67, 66), "VIIRS750": (33, 33)}  # fila 0 = norte, desde cero
random.seed(238)


def lejana(cel, o, paso):
    return max(((f - o[0]) ** 2 + (c - o[1]) ** 2) ** 0.5 for f, c in cel) * paso


def ajustar(pares, paso, centro):
    cand = [(centro + i, centro + j) for i in range(-6, 7) for j in range(-6, 7)]
    n = {o: sum(abs(lejana(p["celdas"], o, paso) - p["km"]) < TOL for p in pares) for o in cand}
    m = max(n.values())
    return sorted(o for o in cand if n[o] == m), m


def main():
    g = defaultdict(list)
    for p in json.loads((Path(__file__).parent / "pares_iguales.json").read_text(encoding="utf-8")):
        g[(p["sensor"], p["volcan"])].append(p)
    tot = defaultdict(lambda: [0, 0, 0, 0])
    print("sensor volcan | pares | origen (fila, columna) | calzan | mitad de prueba | control barajado")
    for (s, v), L in sorted(g.items()):
        paso, centro = PASO[s], {"MODIS": 25, "VIIRS375": 67, "VIIRS750": 33}[s]
        o, m = ajustar(L, paso, centro)
        if len(L) < 6:
            print(f"{s} {v} | {len(L)} | sin juzgar (menos de 6 pares)")
            continue
        X = L[:]
        random.shuffle(X)
        a, b = X[::2], X[1::2]
        oa = ajustar(a, paso, centro)[0][0]
        pr = sum(abs(lejana(p["celdas"], oa, paso) - p["km"]) < TOL for p in b)
        km = [p["km"] for p in L]
        random.shuffle(km)
        mb = ajustar([dict(p, km=k) for p, k in zip(L, km)], paso, centro)[1]
        t = tot[s]
        t[0] += len(L); t[1] += m; t[2] += len(b); t[3] += pr
        print(f"{s} {v} | {len(L)} | {o if len(o) < 4 else str(len(o)) + ' empatadas'} | {m} | {pr} de {len(b)} | {mb}")
    for s, t in tot.items():
        print(f"TOTAL {s}: calzan {t[1]} de {t[0]}; en la mitad de prueba {t[3]} de {t[2]}")
    # Con una sola celda de origen por sensor, para todos los volcanes: ¿la distancia es la de la celda más lejana o la
    # de la más caliente? Sólo sirven los pares en que las dos quedan a distinta distancia.
    print("sensor | todos los pares con el mismo origen | en los que separan: más lejana / más caliente")
    for s, o in ORIGEN.items():
        L = [p for (a, _), q in g.items() if a == s for p in q]
        lej = [abs(lejana(p["celdas"], o, PASO[s]) - p["km"]) < TOL for p in L]
        cal = [abs(lejana([p["caliente"]], o, PASO[s]) - p["km"]) < TOL for p in L]
        sep = [i for i, p in enumerate(L) if abs(lejana(p["celdas"], o, PASO[s]) - lejana([p["caliente"]], o, PASO[s])) > 2 * TOL]
        print(f"{s} {o} | {sum(lej)} de {len(L)} | {sum(lej[i] for i in sep)} / {sum(cal[i] for i in sep)} de {len(sep)}")


if __name__ == "__main__":
    main()
