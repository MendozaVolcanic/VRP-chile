# -*- coding: utf-8 -*-
"""S222 preliminares, paso 4: clasificacion a/b/c/d (regla A54) por deteccion publicada nocturna y por volcan, mas el
dia (desde el juicio SWIR de S220) y una mirada a la dependencia con el cenit de las fuentes fijas.

Entradas: salidas/det_publicadas.csv, fuentes.csv, nulo.csv, resumen_volcan.csv, pasadas.csv, pixeles.csv (s01 a s03);
datos/experiments/_s220_dia42_v2/juicio.json (git archive de origin/main).

REGLAS (declaradas antes de leer el resultado por volcan; la evidencia externa esta en EXTERNO con su fuente):
  Por deteccion publicada nocturna, en este orden:
  c-agua   la celda del maximo es agua JRC en 50 % o mas (lago tibio de noche; Coppola et al. 2016a, sp426_5.txt
           l. 689-694, reconoce estas falsas detecciones de < 5 MW en bordes de agua). Calor real del agua, no volcanico,
           y no sirve para vigilar el volcan: se cuenta como artefacto del detector (c).
  c-agua   (v2) tambien todo miembro de una fuente fija cuya fraccion de agua mediana es 0,5 o mas (la orilla del
           mismo lago, aunque la celda de esa pasada tenga menos agua).
  a        miembro de una fuente fija SIGNIFICATIVA (sus noches superan el percentil 99 del nulo de caja de su volcan,
           p99_caja de nulo.csv; v2: el nulo se aplica a cada fuente, no al volcan) cuyo centro cae a 1,5 km o menos
           de un rasgo termico documentado con posicion (EXTERNO.rasgo). Real volcanica probable (campo fumarolico).
  d-fija   miembro de una fuente fija significativa sin rasgo documentado con posicion.
  v2 (tras el verificador Sonnet, verificador/VEREDICTO.md): la v1 heredaba la clase a toda fuente de 3 noches de un
  volcan significativo (Guallatiri fuente 3, 6 noches, salia "a") y dejaba como d-fija la orilla del lago de Carran.
  d-aislada  todo lo demas: deteccion que no forma una fuente fija significativa. No se puede separar de ruido del
           detector ni de calor real debil intermitente (el control Villarrica, lago de lava real, tampoco se replica
           en otra pasada de la misma noche: 0 de 95).
  b        (incendio, geotermia no volcanica, industria): ninguna regla automatica; no hay capa de incendios (FIRMS pide
           MAP_KEY) ni de faenas. Se informa como no aplicable con los datos disponibles.
  Por volcan: la clase de la mayoria de sus publicadas, mas la fraccion de cada clase.
"""
import json, math, os, sys, io
import numpy as np
import pandas as pd

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "salidas")


def dms(g, m, s):
    return -(g + m / 60 + s / 3600)


# Evidencia externa. aster_vtf: columna "Apparent VTF" de Reath et al. 2019, tabla S1
# (documentacion/AVTOD_Reath_2019_SupplementaryS1.md, ASTER 90 m, 2000-2017; "Max Temp Above Background" en K).
# rasgo: posicion de un rasgo termico documentado, sola si la fuente da coordenadas o una posicion relativa a la cumbre
# con coordenadas de cumbre (fuente secundaria: Wikipedia, que cita a GVP; GVP respondio 403 al lector).
EXTERNO = {
    "Irruputuncu": dict(aster_vtf="Y (13,54 K)", rasgo=(dms(20, 43, 55), dms(68, 33, 8)),
                        rasgo_txt="cumbre 20°43'55\"S 68°33'08\"W; crater sur/suroeste de 200 m con fumarolas activas de 83 a 240 °C (Wikipedia, cita GVP)"),
    "Guallatiri": dict(aster_vtf="Y (9,86 K)", rasgo=(dms(18, 25, 25), dms(69, 5, 23)),
                       rasgo_txt="cumbre 18°25'25\"S 69°05'23\"W; campos fumarolicos al W (50 m bajo la cumbre) y al SSW, 83 a 265 °C (Wikipedia)"),
    "Callaqui": dict(aster_vtf="Y (10,63 K)", rasgo=None, rasgo_txt="actividad mayormente fumarolica; posicion de las fumarolas no dada (Wikipedia)"),
    "Ollague": dict(aster_vtf="Y (24,205 K)", rasgo=None, rasgo_txt="fumarola mayor en los domos de la cumbre; cumbre solo al minuto de arco (Wikipedia)"),
    "Parinacota": dict(aster_vtf="Y (9,3 K)"), "SanPedro": dict(aster_vtf="Y (10,75 K)"),
    "Hudson": dict(aster_vtf="Y (54,23 K)"), "Calbuco": dict(aster_vtf="Y (15,41 K)"),
    "CerroAzulQuizapu": dict(aster_vtf="Y (6,67 K)"), "DescabezadoGrande": dict(aster_vtf="Y (12,43 K)"),
    "Lonquimay": dict(aster_vtf="Y (15,47 K)"), "SanJose": dict(aster_vtf="Y (7,7 K)"),
}
ASTER_N = ["LagunaDelMaule", "Tinguiririca", "CarranLosVenados", "MochoChoshuenco", "Osorno", "Antuco", "Lanin",
           "Sollipulli", "Tolhuaca", "Quetrupillan", "Taapaca", "Huequi", "Michinmahuida", "Melimoyu", "Mentolat",
           "MacaCay", "CorcovadoYanteles", "Yanteles", "YateHornopiren", "AntillancaCasablanca", "NevadoDeLongavi",
           "ApagadoHualaihue", "Hornopiren", "Lautaro", "Maipo", "MonteBurney", "PuntiagudoCordonCenizos", "Reclus", "Socompa"]
# Nombres en la tabla S1 que no calzan 1 a 1: "Yate" (YateHornopiren), "Maca" y "Cay" (MacaCay), "Corcavado",
# "Apagado", "Antillanca Group", "Puntiagudo-Cordon Cenzios". Fui no esta en la tabla.
for v in ASTER_N:
    EXTERNO.setdefault(v, dict(aster_vtf="N"))
EXTERNO.setdefault("Fui", dict(aster_vtf="sin fila"))


def hav(a1, o1, a2, o2):
    r = math.pi / 180
    x = np.sin((a2 - a1) * r / 2) ** 2 + np.cos(a1 * r) * np.cos(a2 * r) * np.sin((o2 - o1) * r / 2) ** 2
    return 2 * 6371.0 * np.arcsin(np.sqrt(x))


def main():
    d = pd.read_csv(os.path.join(OUT, "det_publicadas.csv"))
    F = pd.read_csv(os.path.join(OUT, "fuentes.csv"))
    N = pd.read_csv(os.path.join(OUT, "nulo.csv"))
    R = pd.read_csv(os.path.join(OUT, "resumen_volcan.csv"))
    pre = d[d.grupo == "preliminar"].copy()
    sig = set(N[(N.grupo == "preliminar") & (N.p_caja < 0.01)].volcan)
    P99 = N[N.grupo == "preliminar"].set_index("volcan").p99_caja.to_dict()
    lin = []
    # fuentes fijas: distancia al rasgo documentado
    F["dist_rasgo_km"] = np.nan
    for i, f in F.iterrows():
        e = EXTERNO.get(f.volcan, {})
        if e.get("rasgo"):
            F.loc[i, "dist_rasgo_km"] = round(float(hav(e["rasgo"][0], e["rasgo"][1], f.lat, f.lon)), 2)
    # clase por deteccion
    clase = []
    for _, r in pre.iterrows():
        if r.sobre_agua == 1:
            clase.append("c-agua"); continue
        ff = F[(F.grupo == "preliminar") & (F.volcan == r.volcan)]
        miembro = None
        for _, f in ff.iterrows():
            if hav(f.lat, f.lon, r.pico_lat, r.pico_lon) <= 1.0:
                miembro = f; break
        if miembro is not None and pd.notna(miembro.frac_agua_mediana) and miembro.frac_agua_mediana >= 0.5:
            clase.append("c-agua")
        elif miembro is not None and miembro.noches > P99[r.volcan]:
            clase.append("a" if (pd.notna(miembro.dist_rasgo_km) and miembro.dist_rasgo_km <= 1.5) else "d-fija")
        else:
            clase.append("d-aislada")
    pre["clase"] = clase
    pre.to_csv(os.path.join(OUT, "det_publicadas_clasificadas.csv"), index=False)
    # por volcan
    tab = pre.pivot_table(index="volcan", columns="clase", values="vrp_mw", aggfunc="size", fill_value=0)
    for c in ["a", "d-fija", "c-agua", "d-aislada"]:
        if c not in tab:
            tab[c] = 0
    tab = tab[["a", "d-fija", "c-agua", "d-aislada"]]
    tab["publicadas"] = tab.sum(axis=1)
    tab["noches_pub"] = pre.groupby("volcan").noche.nunique()
    rr = R[R.grupo == "preliminar"].set_index("volcan")
    tab["noches_validas"] = rr.noches_validas
    tab["tasa_noches"] = (tab.noches_pub / tab.noches_validas).round(4)
    tab["vrp_mediana"] = pre.groupby("volcan").vrp_mw.median().round(3)
    tab["frac_1pix"] = pre.groupby("volcan").n_pix.apply(lambda s: (s == 1).mean()).round(2)
    tab["rep_ind"] = pre.groupby("volcan").apply(lambda g: f"{int((g.n_ind_rep > 0).sum())}/{int((g.n_ind_disp > 0).sum())}")
    tab["p_caja"] = N[N.grupo == "preliminar"].set_index("volcan").p_caja
    tab["max_noches_1km"] = N[N.grupo == "preliminar"].set_index("volcan").max_rec_obs
    tab["aster_vtf"] = [EXTERNO.get(v, {}).get("aster_vtf", "?") for v in tab.index]
    tab["clase_volcan"] = tab[["a", "d-fija", "c-agua", "d-aislada"]].idxmax(axis=1)
    tab = tab.sort_values("publicadas", ascending=False)
    tab.to_csv(os.path.join(OUT, "clasificacion_volcan.csv"))
    tot = tab[["a", "d-fija", "c-agua", "d-aislada", "publicadas"]].sum()
    lin.append("CLASIFICACION DE LAS PUBLICADAS NOCTURNAS DE LOS PRELIMINARES (reglas en la cabecera)")
    lin.append(f"volcanes con p_caja < 0,01: {sorted(sig)}")
    lin.append("totales: " + ", ".join(f"{k}={int(v)}" for k, v in tot.items()))
    lin.append("fracciones: " + ", ".join(f"{k}={tot[k] / tot['publicadas']:.3f}" for k in ["a", "d-fija", "c-agua", "d-aislada"]))
    noches = pre.groupby("clase").noche.nunique()
    lin.append("noches-volcan por clase: " + ", ".join(f"{k}={int(v)}" for k, v in pre.groupby("clase").apply(lambda g: g[["volcan", "noche"]].drop_duplicates().shape[0]).items()))
    with pd.option_context("display.width", 300, "display.max_columns", 40, "display.max_rows", 200):
        lin.append(tab.to_string())
        lin.append("\nFUENTES FIJAS DE LOS PRELIMINARES CON DISTANCIA AL RASGO DOCUMENTADO")
        lin.append(F[F.grupo == "preliminar"][["volcan", "fuente", "noches", "lat", "lon", "dist_punto_km", "dist_rasgo_km",
                                              "familias", "vrp_mediana", "dT_mediana", "sobre_agua", "cenit_mediano"]].to_string(index=False))
    for v, e in EXTERNO.items():
        if e.get("rasgo_txt"):
            lin.append(f"EXTERNO {v}: {e['rasgo_txt']}")

    # ---- cenit: tasa de deteccion en la fuente 1 por rango de cenit (pasadas V375 validas nocturnas) ----
    P = pd.read_csv(os.path.join(OUT, "pasadas.csv"), low_memory=False,
                    usecols=["grupo", "volcan", "sensor", "familia", "datetime_utc", "dayflag", "valida", "cenit_sensor"])
    X = pd.read_csv(os.path.join(OUT, "pixeles.csv"), low_memory=False)
    lin.append("\nCENIT: deteccion en la fuente 1 (algun pixel V375 a 1 km de su centro) por rango de cenit, pasadas V375 validas nocturnas")
    lin.append("(descriptivo y post hoc; S221 HIPOTESIS_V3: un foco chico pesa menos en los pixeles grandes del borde del barrido)")
    casos = [("preliminar", "Irruputuncu"), ("preliminar", "Guallatiri"), ("preliminar", "Callaqui"), ("preliminar", "CarranLosVenados"),
             ("control", "Lastarria"), ("control", "Villarrica"), ("control", "Lascar")]
    bins = [0, 20, 40, 75]
    for g_, v in casos:
        f1 = F[(F.grupo == g_) & (F.volcan == v) & (F.fuente == 1)].iloc[0]
        pv = P[(P.grupo == g_) & (P.volcan == v) & (P.familia == "V375") & (P.dayflag == 0) & (P.valida == 1)].copy()
        xv = X[(X.grupo == g_) & (X.volcan == v) & (X.sensor.isin(pv.sensor.unique()))]
        xv = xv[hav(f1.lat, f1.lon, xv.lat.to_numpy(), xv.lon.to_numpy()) <= 1.0]
        hit = set(zip(xv.sensor, xv.datetime_utc))
        pv["hit"] = [(s, t) in hit for s, t in zip(pv.sensor, pv.datetime_utc)]
        pv["bin"] = pd.cut(pv.cenit_sensor, bins)
        t = pv.groupby("bin", observed=False).hit.agg(["sum", "size"])
        lin.append(f"{v:18s} " + "  ".join(f"{str(b)}: {int(r_['sum'])}/{int(r_['size'])} = {r_['sum'] / max(1, r_['size']):.3f}" for b, r_ in t.iterrows()))

    # ---- dia (S220) ----
    J = json.load(open(os.path.join(BASE, "datos", "experiments", "_s220_dia42_v2", "juicio.json"), encoding="utf-8"))
    A = pd.DataFrame(J["alertas"])
    lin.append("\nDIA (juicio SWIR de S220, experiments/_s220_dia42_v2/juicio.json; el dia NO se publica en los 42)")
    lin.append(f"alertas diurnas: {len(A)}; por estrato y etiqueta:")
    lin.append(A.groupby(["estrato", "etiqueta"]).size().to_string())
    lin.append("cercanas (<= 5 km) por volcan:")
    lin.append(A[A.estrato == "CERCANA"][["volcan", "sensor", "datetime_utc", "vrp_mw", "dist_km", "etiqueta", "causa_sin_dato"]].to_string(index=False))
    lin.append("lejanas por volcan (n, etiquetas):")
    lin.append(A[A.estrato != "CERCANA"].groupby(["volcan", "etiqueta"]).size().to_string())
    txt = "\n".join(lin)
    open(os.path.join(OUT, "s04_salida.txt"), "w", encoding="utf-8").write(txt)
    print(txt)


if __name__ == "__main__":
    main()
