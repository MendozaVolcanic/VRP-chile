# -*- coding: utf-8 -*-
"""Frente B, S213: resumen de las citas archivo:línea NO CUMPLE de base_inventario.csv (salida de 02 sobre e956bd923).
Separa las que citan archivos locales de documentacion/ (fuera de git por .gitignore; existen en el disco del
computador de Nicolás) de las que citan código del repo y apuntan a una línea que ya no tiene el símbolo nombrado.
Pregunta 1: una cita corrida sale NO CUMPLE con la distancia al símbolo. Pregunta 2: el autotest de 02 (02_autotest_
salida.txt) demuestra que una cita falsa sale NO CUMPLE."""
import csv, io, sys, re
from collections import Counter
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
LOCAL = re.compile(r"sp426|coppola2024_chapter|BIBLIOGRAPHY_SYNTHESIS|documentacion/")
filas = [r for r in csv.DictReader(open("base_inventario.csv", encoding="utf-8")) if r["tipo"] == "CITA"]
c = Counter()
for r in filas:
    doc = "pipeline/*.py" if r["doc"].startswith("pipeline/") else r["doc"]
    clase = r["veredicto"]
    if clase == "NO CUMPLE":
        clase = "NO CUMPLE (archivo local fuera de git)" if LOCAL.search(r["afirmacion"]) else "NO CUMPLE (código corrido)"
    c[(doc, clase)] += 1
for k in sorted(c):
    print(k, c[k])
print("\ncitas de código corridas:")
for r in filas:
    if r["veredicto"] == "NO CUMPLE" and not LOCAL.search(r["afirmacion"]):
        print(f"  {r['doc']}:{r['linea']} -> {r['afirmacion']} | {r['detalle'][:150]}")
