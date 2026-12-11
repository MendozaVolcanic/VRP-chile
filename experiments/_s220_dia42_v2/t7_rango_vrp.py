# -*- coding: utf-8 -*-
"""S220 día en los 42: rango de VRP de las alertas con que se midió la sensibilidad de la vara y de las que decidieron.

POR QUÉ (verificador de #1306, g1): la sensibilidad 27 de 27 se midió con las alertas diurnas publicadas de Chillán;
si esas alertas son mucho más fuertes que las de los 42, no dice cuán sensible es la vara para alertas débiles. Este
script da el rango de VRP de cada grupo desde juicio.json. Uso: python -I t7_rango_vrp.py (cwd con juicio.json)
"""
import io
import json
import statistics
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
J = json.load(open("juicio.json", encoding="utf-8"))
dec = [a for a in J["alertas"] if not a["terra"]]
grupos = {
    "Chillán publicadas (sensibilidad)": J["chillan"],
    "Chillán juzgadas (CONFIRMADA o FALSA)": [a for a in J["chillan"] if a["etiqueta"] in ("CONFIRMADA", "FALSA")],
    "42: CERCANAS": [a for a in dec if a["estrato"] == "CERCANA"],
    "42: LEJANAS": [a for a in dec if a["estrato"] == "LEJANA"],
    "42: FALSAS": [a for a in dec if a["etiqueta"] == "FALSA"],
}
for n, g in grupos.items():
    v = sorted(a["vrp_mw"] for a in g)
    print(f"{n}: N={len(v)} VRP de {v[0]:.2f} a {v[-1]:.2f} MW, mediana {statistics.median(v):.2f}; "
          f"bajo 2 MW: {sum(1 for x in v if x < 2)}")
