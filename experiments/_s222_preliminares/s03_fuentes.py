# -*- coding: utf-8 -*-
"""S222 preliminares, paso 3: fuentes fijas, nulo espacial y estacionalidad.

Entrada: salidas/det_publicadas.csv (s02), datos/volcanoes.yaml.

1. Fuentes fijas por volcan: se toma la publicada con mas noches distintas a R_FIJA km de su maximo; sus miembros (maximos a
   R_FIJA km o menos) forman la fuente 1; se sacan y se repite (hasta 3 fuentes, con 3 noches o mas cada una).
   Por fuente: centro (mediana lat/lon), distancia al punto del volcan, noches, primera y ultima, familias, VRP mediana,
   fraccion sobre agua, meses (dic-mar contra resto) y ano.
2. Nulo espacial (Monte Carlo, NSIM simulaciones, semilla fija): las mismas detecciones (con su noche) en posiciones
   uniformes. Dos variantes: (a) cuadrado de +-2,625 km (caja sensible de VIIRS 750: 7 x 7 celdas de 750 m; la de MODIS
   es 5 x 5 km y la C13 de V375 se aproxima igual); (b) disco de 5 km (radio publicado). Estadistico: maximo de noches
   distintas a R_FIJA km de una deteccion. p = fraccion de simulaciones con maximo >= observado.
   OJO: el ruido real no es uniforme (terreno, nieve, emisividad): pasar el nulo dice "no es ruido independiente
   repartido al azar", NO dice "es calor volcanico" (S221 busqueda ciega: un sesgo de terreno replica en cualquier
   particion de noches).
Salidas: salidas/fuentes.csv, salidas/nulo.csv, salidas/s03_salida.txt
"""
import math, os, sys, io
import numpy as np
import pandas as pd
import yaml

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "salidas")
VOL = {v["name"]: v for v in yaml.safe_load(open(os.path.join(BASE, "datos", "volcanoes.yaml"), encoding="utf-8"))["volcanoes"]}
R_FIJA = 1.0
NSIM = 2000
SEMILLA = 222


def hav(a1, o1, a2, o2):
    r = math.pi / 180
    x = np.sin((a2 - a1) * r / 2) ** 2 + np.cos(a1 * r) * np.cos(a2 * r) * np.sin((o2 - o1) * r / 2) ** 2
    return 2 * 6371.0 * np.arcsin(np.sqrt(x))


def xy(v, lat, lon):
    """km este/norte respecto del punto del volcan (aprox. plana, suficiente a <10 km)."""
    lat0, lon0 = VOL[v]["lat"], VOL[v]["lon"]
    return (np.asarray(lon) - lon0) * 111.32 * math.cos(math.radians(lat0)), (np.asarray(lat) - lat0) * 111.32


def max_rec(x, y, noches_codes):
    dx = x[:, None] - x[None, :]; dy = y[:, None] - y[None, :]
    M = (dx * dx + dy * dy) <= R_FIJA ** 2
    best = 0
    for i in range(len(x)):
        n = len(np.unique(noches_codes[M[i]]))
        if n > best:
            best = n
    return best


def nulo(n_det, noches_codes, rng, forma):
    res = np.empty(NSIM, dtype=int)
    for s in range(NSIM):
        if forma == "caja":
            x = rng.uniform(-2.625, 2.625, n_det); y = rng.uniform(-2.625, 2.625, n_det)
        else:
            r = 5.0 * np.sqrt(rng.uniform(0, 1, n_det)); t = rng.uniform(0, 2 * np.pi, n_det)
            x, y = r * np.cos(t), r * np.sin(t)
        res[s] = max_rec(x, y, noches_codes)
    return res


def main():
    d = pd.read_csv(os.path.join(OUT, "det_publicadas.csv"))
    rng = np.random.default_rng(SEMILLA)
    filas = []
    nulos = []
    lineas = [f"R_FIJA={R_FIJA} km; NSIM={NSIM}; semilla={SEMILLA}"]
    for (grupo, v), g in d.groupby(["grupo", "volcan"]):
        g = g.reset_index(drop=True)
        codes = pd.factorize(g.noche)[0]
        x, y = xy(v, g.pico_lat.to_numpy(), g.pico_lon.to_numpy())
        obs = max_rec(x, y, codes)
        # nulo (para controles con miles de detecciones se omite: no hace falta y es caro)
        if len(g) <= 400:
            ncaja = nulo(len(g), codes, rng, "caja"); ndisco = nulo(len(g), codes, rng, "disco")
            p_caja = float((ncaja >= obs).mean()); p_disco = float((ndisco >= obs).mean())
            q_caja = int(np.percentile(ncaja, 99)); q_disco = int(np.percentile(ndisco, 99))
        else:
            p_caja = p_disco = float("nan"); q_caja = q_disco = -1
        # fuentes
        resto = g.copy()
        k = 0
        while len(resto) and k < 3:
            la, lo = resto.pico_lat.to_numpy(), resto.pico_lon.to_numpy()
            mejor_i, mejor_n, mejor_m = None, 0, None
            for i in range(len(resto)):
                m = hav(la[i], lo[i], la, lo) <= R_FIJA
                n = resto.noche[m].nunique()
                if n > mejor_n:
                    mejor_i, mejor_n, mejor_m = i, n, m
            if mejor_n < 3:
                break
            k += 1
            mem = resto[mejor_m]
            clat, clon = float(mem.pico_lat.median()), float(mem.pico_lon.median())
            dctr = float(hav(VOL[v]["lat"], VOL[v]["lon"], clat, clon))
            disp = float(np.median(hav(clat, clon, mem.pico_lat.to_numpy(), mem.pico_lon.to_numpy())))
            verano = int(mem.mes.isin([12, 1, 2, 3]).sum())
            filas.append(dict(grupo=grupo, volcan=v, fuente=k, n_det=len(mem), noches=mem.noche.nunique(),
                              frac_de_publicadas=round(len(mem) / len(g), 2), lat=round(clat, 5), lon=round(clon, 5),
                              dist_punto_km=round(dctr, 2), dispersion_mediana_km=round(disp, 2),
                              primera=mem.noche.min(), ultima=mem.noche.max(),
                              noches_2025=int(mem[mem.noche < "2026"].noche.nunique()),
                              noches_2026=int(mem[mem.noche >= "2026"].noche.nunique()),
                              dic_mar=verano, abr_nov=len(mem) - verano,
                              familias=",".join(f"{a}:{b}" for a, b in mem.familia.value_counts().items()),
                              vrp_mediana=round(mem.vrp_mw.median(), 3), vrp_max=round(mem.vrp_mw.max(), 3),
                              dT_mediana=round(mem.dT_pico_k.median(), 1), frac_1pix=round((mem.n_pix == 1).mean(), 2),
                              sobre_agua=int(mem.sobre_agua.fillna(0).sum()),
                              frac_agua_mediana=round(mem.frac_agua.median(), 2) if mem.frac_agua.notna().any() else None,
                              rep_ind=int((mem.n_ind_rep > 0).sum()), rep_banda=int((mem.n_banda_rep > 0).sum()),
                              cenit_mediano=round(mem.cenit.median(), 1)))
            resto = resto[~mejor_m].reset_index(drop=True)
        nulos.append(dict(grupo=grupo, volcan=v, n_det=len(g), noches=g.noche.nunique(), max_rec_obs=obs,
                          p_caja=p_caja, p99_caja=q_caja, p_disco=p_disco, p99_disco=q_disco, n_fuentes_3n=k))
        lineas.append(f"{grupo:10s} {v:22s} N={len(g):4d} noches={g.noche.nunique():4d} max_rec_obs={obs:4d} "
                      f"nulo_caja p99={q_caja:3d} p={p_caja:.4f} | nulo_disco p99={q_disco:3d} p={p_disco:.4f} | fuentes>=3n: {k}")
    pd.DataFrame(nulos).to_csv(os.path.join(OUT, "nulo.csv"), index=False)
    F = pd.DataFrame(filas)
    F.to_csv(os.path.join(OUT, "fuentes.csv"), index=False)
    with open(os.path.join(OUT, "s03_salida.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n\nFUENTES (3 noches o mas a 1 km)\n")
        with pd.option_context("display.width", 300, "display.max_columns", 40, "display.max_rows", 200):
            f.write(F.to_string(index=False))
    print(open(os.path.join(OUT, "s03_salida.txt"), encoding="utf-8").read())


if __name__ == "__main__":
    main()
