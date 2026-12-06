# -*- coding: utf-8 -*-
"""Frente D, S213. Sobre los records etiquetados de d01 (base e956bd923, 2026-11-06..12-05, nocturnos):
(A) Publicaciones VIIRS 375 por tramo de magnitud publicada (disp) y etiqueta: ¿la sobrepublicacion cae bajo el umbral
    D-9 (0,05 MW), que el proyecto usa para leer a MIROVA como «no vio nada»? Simetria: el tablero publica lo nuestro
    bajo ese umbral.
(B) Pares de borde de granulo: record nuestro invalido (escena_invalida) con fila de MIROVA RUTINA pareada, y un record
    valido del mismo sensor a 6 min (+-1) que publica. Es la pasada que MIROVA leyo en el granulo equivocado.
P1 (A): control positivo, las pasadas pos tambien se reparten por tramo (si todo cayera en un tramo, el corte no
    discrimina). P1 (B): se cuentan tambien los pares cuyo vecino valido NO publica (el caso sin consecuencia).
P2: denominadores impresos."""
import csv, collections
from datetime import datetime, timedelta
from pathlib import Path
HERE = Path(__file__).resolve().parent
R = list(csv.DictReader(open(HERE/"d01_salida/records_2026-11-06_2026-12-05.csv", encoding="utf-8")))
def tramo(x):
    x = float(x or 0)
    return "0" if x <= 0 else "<=0,05" if x <= 0.05 + 1e-9 else "0,05-1" if x < 1 else ">=1"
A = collections.Counter()
for r in R:
    if r["b"] == "VIIRS375" and r["escena_invalida"] == "False":
        A[(r["lab"], r["pub"], tramo(r["disp"]) if r["pub"] == "1" else "-")] += 1
print("(A) VIIRS375 nocturno valido: (etiqueta, publica, tramo de lo publicado) -> pasadas")
for k in sorted(A): print("   ", k, A[k])
idx = {(r["vol"], r["sensor"], r["dt"]): r for r in R}
B = collections.Counter(); ej = []
for r in R:
    if r["escena_invalida"] != "True" or "RUTINA" not in (r["ref_tipos"] or ""): continue
    t = datetime.strptime(r["dt"], "%Y-%m-%d %H:%M")
    vec = [idx.get((r["vol"], r["sensor"], (t + timedelta(minutes=m)).strftime("%Y-%m-%d %H:%M"))) for m in (-7,-6,-5,5,6,7)]
    vec = [v for v in vec if v and v["escena_invalida"] == "False"]
    if not vec: B[(r["b"], "sin_vecino_valido")] += 1; continue
    pub = any(v["pub"] == "1" for v in vec)
    B[(r["b"], "vecino_publica" if pub else "vecino_no_publica")] += 1
    if pub: ej.append((r["vol"], r["sensor"], r["dt"], "MIROVA RUTINA aqui;", [(v["dt"], v["lab"], v["disp"]) for v in vec]))
print("(B) records invalidos con fila RUTINA de MIROVA pareada, por vecino valido a 5-7 min:")
for k in sorted(B): print("   ", k, B[k])
for e in ej: print("   ", e)
