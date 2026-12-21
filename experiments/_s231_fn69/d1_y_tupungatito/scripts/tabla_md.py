# -*- coding: utf-8 -*-
"""Tabla Markdown de las 69 D1 con causa y certeza, desde d1_clasificadas.csv y posthoc_k2 (sin transcribir a mano)."""
import sys, io, csv, collections
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
CSV, OUT = sys.argv[1:3]
u = list(csv.DictReader(open(CSV, encoding='utf-8')))
ORIGEN = {("Lascar", "VIIRS_NOAA21", "2026-09-04 05:24"), ("PlanchonPeteroa", "VIIRS_NOAA21_750", "2026-08-15 05:06")}
NOMBRE = {"NevadosDeChillan": "Nevados de Chillán", "PuyehueCordonCaulle": "Cordón Caulle", "PlanchonPeteroa": "Planchón-Peteroa",
          "Lascar": "Láscar", "Chaiten": "Chaitén"}
def sensor(s):
    sat = s.split("_")[1] if "_" in s else s
    sat = {"NOAA20": "NOAA-20", "NOAA21": "NOAA-21", "SNPP": "Suomi NPP", "TERRA": "Terra", "AQUA": "Aqua"}.get(sat, sat)
    return sat + (" MODIS" if "MODIS" in s else (" V750" if s.endswith("750") else " V375"))
def causa(x):
    c, m = x["cat"], x["margen"]
    k = (x["vol"], x["sensor"], x["dt"])
    if c == "K1":
        return "K1 D-9 (VIIRS 375 de 0,05 MW o menos)", "CONFIRMADO (regla)"
    if c == "K2":
        if k in ORIGEN:
            return "K2 origen de la distancia: el cúmulo es cumbre desde (X0, Y0) y lejano desde el cráter; record anterior al 9-dic", "CONFIRMADO (compatible, A107)"
        return "K2 posición radiante: un píxel lejano nuestro (%s km desde X0,Y0) que MIROVA no alertó es el más radiante" % x["dpx_desde_centro"].split(";")[-1], "CONFIRMADO (compatible, A107)"
    if c == "K4":
        return "K4 píxel de MIROVA fuera del 7 x 7 del cráter (rango %s km); el record no lo mide" % x["rango7x7"], "SIN DATO (pide el gránulo)"
    if c == "K5":
        d = "de día, " if x["dia"] == "1" else ""
        paso = 1.0 if "MODIS" in x["sensor"] else (0.75 if x["sensor"].endswith("750") else 0.375)
        if abs(float(x["d_celda"]) - float(x["mir_dist"])) > paso:
            return "K5 borde de umbral: %scota del %d %%; la celda no está a la distancia de MIROVA" % (d, round(float(m) * 100)), "SOSPECHA sin respaldo del record (verificador V2)"
        return "K5 borde de umbral: %svimos la celda al %s %% del umbral" % (d, ("%.1f" % (float(m) * 100)).replace(".", ",")), "SOSPECHA fuerte"
    if c == "K6":
        return "K6 calor débil bajo umbral (%d %%)" % round(float(m) * 100), "SOSPECHA"
    if c == "K7":
        return "K7 nada en la mitad medida (celda al %d %%); grilla partida entre dos gránulos, %s celdas sin dato" % (round(float(m) * 100), x["celdas_sin_dato"]), "SIN DATO (verificador V3)"
lin = ["| # | Volcán | Satélite y sensor | Hora UTC | MIROVA (MW) | Dist. MIROVA (km) | Píx. nuestros | Causa | Certeza | Grilla incompleta | Cenit (°) |",
       "|---|---|---|---|---|---|---|---|---|---|---|"]
for i, x in enumerate(u, 1):
    c, cert = causa(x)
    lin.append("| %d | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
        i, NOMBRE.get(x["vol"], x["vol"]), sensor(x["sensor"]), x["dt"], x["mir_mw"].replace(".", ","),
        x["mir_dist"].replace(".", ","), x["npix"], c.replace(".", ","), cert,
        "sí (%s)" % x["celdas_sin_dato"] if (x["celdas_sin_dato"] not in ("", "0", "None")) else "no",
        str(round(float(x["z"]))) if x["z"] else ""))
cnt = collections.Counter()
for x in u:
    c = x["cat"]
    if c == "K2":
        c = "K2 origen" if (x["vol"], x["sensor"], x["dt"]) in ORIGEN else "K2 posición radiante"
    cnt[c] += 1
lin += ["", "Conteo: " + ", ".join("%s %d" % kv for kv in sorted(cnt.items())) + " (total %d)" % len(u)]
open(OUT, "w", encoding="utf-8").write("\n".join(lin) + "\n")
print("\n".join(lin[-1:]))
