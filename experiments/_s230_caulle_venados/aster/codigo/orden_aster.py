# -*- coding: utf-8 -*-
"""S231, cambio declarado (post hoc, después de ver decidir_aster.py): orden de los campos por su píxel más caliente.
POR QUÉ: la regla 3 ordenaba por ΔT medio, pero el ΔT medio de Los Venados es negativo (terreno frío con un foco chico)
y la señal de los cuatro campos está en el píxel más caliente. Comparar ΔT máximo entre discos de distinto radio favorece
al grande (más píxeles, más ocasiones de un máximo alto), así que se usa el exceso sobre el P95 de los controles DEL MISMO
RADIO en la misma escena (ΔT máx - P95) y la fracción de controles bajo el área. Escenas utilizables por los cuatro campos.
Uso: python -I orden_aster.py <decision_aster.json>"""
import io, json, sys
import numpy as np
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
d = json.load(open(sys.argv[1], encoding="utf-8"))
campos = ["azufral", "sopas", "venados", "trahuilco"]
T = {k: {x["escena"]: x for x in d["tabla"][k] if x["util"]} for k in campos}
com = sorted(set.intersection(*[set(v) for v in T.values()]))
gana = {k: 0 for k in campos}
for e in com:
    ex = {k: T[k][e]["dT_max"] - T[k][e]["dT_max_ctrl_p95"] for k in campos}
    gana[max(ex, key=ex.get)] += 1
    print(f"{e[14:18]}-{e[10:12]}-{e[12:14]}", " ".join(f"{k} {ex[k]:+5.1f}" for k in campos))
print(f"{len(com)} escenas comunes; mayor exceso del píxel más caliente sobre el P95 de sus controles: {gana}")
for k in campos:
    ex = [T[k][e]["dT_max"] - T[k][e]["dT_max_ctrl_p95"] for e in com]
    print(f"{k:10s}: mediana del exceso {np.median(ex):+.1f} K (de {min(ex):+.1f} a {max(ex):+.1f}); mediana de dT máx {np.median([T[k][e]['dT_max'] for e in com]):.1f} K")
