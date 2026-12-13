# -*- coding: utf-8 -*-
"""Costo medido de bajar recortes VIIRS 375 de la grilla completa: Lastarria en este computador contra Copahue en
GitHub Actions (run 49072297431), desde bajar_resumen.json y los segundos por pasada guardados en cada recorte.
Proyección a los 11 Tier A con el ritmo medido (una ventana de verano y otoño por volcán).
Uso: python -I costo2.py -> costo2_salida.txt"""
import glob, io, json, os
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
REC = "C:/Users/nmend/vrp-recortes/ciega_v2"
sal = io.open(os.path.join(AQUI, "costo2_salida.txt"), "w", encoding="utf-8")
def log(*a):
    print(*a, file=sal, flush=True); print(*a, flush=True)
fila = {}
for v, donde in (("Lastarria", "este computador, 4 procesos (más 9 pasadas de un primer intento con 4 hilos)"), ("Copahue", "GitHub Actions ubuntu-latest, 4 procesos")):
    r = json.load(open(f"{REC}/{v}/bajar_resumen.json", encoding="utf-8"))
    sg = [float(np.load(f)["segundos"]) for f in glob.glob(f"{REC}/{v}/*.npz") if "segundos" in np.load(f)]
    bl = [float(np.load(f)["bytes_leidos"]) for f in glob.glob(f"{REC}/{v}/*.npz")]
    n = r["ok"] + r["fuera"] + r["error"]
    fila[v] = r
    log(f"{v} ({donde}): {r['pasadas']} pasadas en CMR, {r['ok']} recortes nuevos, {r['fuera']} fuera, {r['error']} errores, {r['ya']} ya estaban; "
        f"{r['bytes_leidos'] / 1e9:.1f} GB leídos en esta corrida ({r['mb_por_pasada']:.1f} MB por pasada); reloj {r['segundos_reloj'] / 60:.1f} min "
        f"({r['s_reloj_por_pasada']:.1f} s de reloj por pasada); por pasada y proceso mediana {np.median(sg):.0f} s (p10 {np.percentile(sg, 10):.0f}, "
        f"p90 {np.percentile(sg, 90):.0f}); disco {r['mb_disco_npz']:.0f} MB ({r['mb_disco_npz'] / max(r['ok'] + r['ya'], 1):.2f} MB por recorte)")
pasadas_media = np.mean([fila[v]["pasadas"] for v in fila])
for v in fila:
    s = fila[v]["s_reloj_por_pasada"]
    log(f"Proyección a 11 Tier A con el ritmo de {v}: {11 * pasadas_media:.0f} pasadas, {11 * pasadas_media * s / 3600:.1f} h de reloj, "
        f"{11 * pasadas_media * 35 / 1e3:.0f} GB de red, {11 * pasadas_media * 0.37:.0f} MB de disco (pasadas por volcán: media de los dos, {pasadas_media:.0f})")
