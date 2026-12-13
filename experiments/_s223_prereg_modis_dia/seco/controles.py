"""Controles de la regla de lectura (A110): reescriben la hora del tablero en copias de la corrida en seco a_14d y
ajustan resumen.json a esas copias, para que la regla vea exactamente lo que se quiere probar.
  const_X: diferencia fija X h en todas las pareadas (prueba los comparadores).
  nulo_ruido_aqua: diferencias reales de los días sólo-Aqua (2026-12-02 a 12-12) centradas en su mediana: mismo
    ruido real entre días, efecto cero. Dice si con ese ruido la regla puede llegar a EMPATE en 9 a 10 días."""
import csv, json, os, shutil, statistics, subprocess, sys
P = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(P, "a_14d_1129_1212")
WT = "D:/vrp-trabajo/worktrees/s223_prereg_modis_dia"
def es_par(r): return r["b"] == "MODIS" and r["franja"] == "dia" and r["h_mirova"] and r["h_tablero"]
def correr(nombre, desde, f):
    d = os.path.join(P, "control_" + nombre); os.makedirs(d, exist_ok=True)
    shutil.copy(os.path.join(SRC, "registro_vrp_consolidado.csv"), d)
    rows = [r for r in csv.DictReader(open(os.path.join(SRC, "pasadas.csv"), encoding="utf-8")) if r["acq"][:10] >= desde]
    sel = [r for r in rows if es_par(r) and r["acq"][:10] >= desde]
    f(sel)
    with open(os.path.join(d, "pasadas.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    res = json.load(open(os.path.join(SRC, "resumen.json"), encoding="utf-8"))
    difs = [float(r["h_tablero"]) - float(r["h_mirova"]) for r in rows if es_par(r) and r["acq"][:10] >= desde]
    res["grupos"]["MODIS|dia"]["diferencia_tablero_menos_mirova"] = {"n": len(difs), "mediana_h": round(statistics.median(difs), 2),
        "p90_h": round(statistics.quantiles(difs, n=10)[8], 2)}
    json.dump(res, open(os.path.join(d, "resumen.json"), "w", encoding="utf-8"))
    subprocess.run([sys.executable, os.path.join(os.path.dirname(P), "leer_prereg.py"), "--out", d, "--repo", WT,
                    "--desde", desde, "--hasta", "2026-12-12", "--sin-control-pages"], capture_output=True, check=True)
    v = json.load(open(os.path.join(d, "veredicto.json"), encoding="utf-8"))
    print(nombre, v["veredicto"], v.get("mediana_h"), v.get("ic90_h"), v["n_pareadas"], v["n_dias_con_pareadas"])
def const(x):
    def f(sel):
        for r in sel: r["h_tablero"] = str(float(r["h_mirova"]) + x)
    return f
def centrar(sel):
    m = statistics.median(float(r["h_tablero"]) - float(r["h_mirova"]) for r in sel)
    for r in sel: r["h_tablero"] = str(float(r["h_tablero"]) - m)
for n, x in (("const_0h", 0.0), ("const_mas_1h", 1.0), ("const_menos_1h", -1.0)):
    correr(n, "2026-11-29", const(x))
correr("nulo_ruido_aqua", "2026-12-02", centrar)
