# -*- coding: utf-8 -*-
"""S225 Villarrica (laboratorio, perfil experimental): pruebas del PREREGISTRO.md sobre la salida de medir_r.py.

Fenómeno. Villarrica tiene un lago de lava: una fuente chica y muy caliente en el fondo del cráter. MIROVA publica una
alerta VIIRS 375 sólo cuando su detector la separa del fondo. La medida continua del laboratorio suma cada noche el
exceso a 3,74 µm del círculo sobre el cráter contra su anillo, haya o no alerta, y la compara con discos de control del
mismo tamaño sin calor conocido. La pregunta: ¿esa suma queda sobre el ruido las noches en que MIROVA no publica nada?

Mecanismo (copiado de calibrado.py de S224 radios térmicos, sin cambiar la lógica):
* Por disco (el área y cada control) y noche: el máximo de las pasadas sin muestra saturada en el disco (D38).
* Piso: P95 de todos los valores noche-control de la lectura.
* Controles independientes: voraz por (lat, lon) ordenados, separados >= 2R.
* Prueba calibrada: k = noches sobre el piso; p = (1 + controles independientes con k >= k del área) / (N + 1).
Lo nuevo es la restricción a las noches en que MIROVA calla: el mismo conteo y la misma p, pero sólo sobre esas noches
(el área y los controles en las mismas noches).

MIROVA (tabla publicada; regla D-9): filas de Villarrica, sensor VIIRS375, hora 0 a 11 UTC, noche = fecha de (t - 12
h). Noche «alerta» si alguna fila tiene VRP_MW > 0,05; «calla» si tiene filas y todas <= 0,05; «sin dato» si no tiene
filas (no entra en ninguna de las dos).

Uso: python -I analisis_v.py <pasadas.csv> <registro_vrp_consolidado.csv> <noche_ini> <noche_fin> <salida.json>
"""
import csv, io, json, math, sys
from datetime import datetime, timedelta
import numpy as np, pandas as pd

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
PAS, MIR, INI, FIN, SAL = sys.argv[1:6]
MED = ["vrp_mw", "vrp_corr_mw", "vrp_max1_mw", "vrp_corr_max1_mw"]
ALFA = 0.05 / 4      # cuatro lecturas; la primaria es vrp_mw
D9 = 0.05


def noche_de(t):
    return (datetime.strptime(str(t)[:16].replace(" ", "T"), "%Y-%m-%dT%H:%M") - timedelta(hours=12)).date().isoformat()


noches = [(datetime.fromisoformat(INI) + timedelta(days=i)).date().isoformat()
          for i in range((datetime.fromisoformat(FIN) - datetime.fromisoformat(INI)).days + 1)]

# --- MIROVA por noche
mir_filas = {}
mir_pasadas = []
for r in csv.DictReader(open(MIR, encoding="utf-8")):
    if r["Volcan"] != "Villarrica" or r["Sensor"] != "VIIRS375":
        continue
    t = r["Fecha_Satelite_UTC"]
    if not 0 <= int(t[11:13]) <= 11:
        continue
    n = noche_de(t)
    if not INI <= n <= FIN:
        continue
    v = float(r["VRP_MW"] or 0)
    mir_filas.setdefault(n, []).append(v)
    mir_pasadas.append((t[:16], v, r["Distancia_km"]))
mir = {}
for n in noches:
    vs = mir_filas.get(n)
    mir[n] = "sin dato" if not vs else ("alerta" if max(vs) > D9 else "calla")
mir_max = {n: max(mir_filas[n]) for n in mir_filas}

# --- laboratorio
df = pd.read_csv(PAS)
df = df[df["noche"].between(INI, FIN)]
clave = df["clave"].iloc[0]
R = float(df["radio_km"].iloc[0])
pt = (float(df[df["tipo"] == "area"]["lat"].iloc[0]), float(df[df["tipo"] == "area"]["lon"].iloc[0]))
kx, ky = 111.2 * math.cos(math.radians(pt[0])), 111.2
sat_area = df[(df["tipo"] == "area")]
noches_area_sat = sorted(set(sat_area[sat_area["n_sat"].fillna(0) > 0]["noche"]))
noches_area_todas_sat = sorted(n for n in set(sat_area["noche"])
                               if (sat_area[sat_area["noche"] == n]["n_sat"].fillna(0) > 0).all())
d = df[df["n_sat"].fillna(0) == 0]
ctr = d[d["tipo"] == "control"][["id", "lat", "lon"]].drop_duplicates("id")
eleg = []
for la, lo, i in sorted(zip(ctr["lat"], ctr["lon"], ctr["id"])):
    if all(math.hypot((la - a) * ky, (lo - b) * kx) >= 2 * R for a, b, _ in eleg):
        eleg.append((la, lo, i))
indep = [i for _, _, i in eleg]
desp = df[(df["tipo"] == "area")].groupby("noche")["despejada_imagen"].any().to_dict()

res = {"clave": clave, "radio_km": R, "centro": pt, "alfa": ALFA, "noches": len(noches),
       "controles": int(ctr["id"].nunique()), "controles_independientes": len(indep),
       "mirova": {k: sum(1 for n in noches if mir[n] == k) for k in ("alerta", "calla", "sin dato")},
       "noches_area_con_pasada_saturada": noches_area_sat, "noches_area_todas_saturadas": noches_area_todas_sat,
       "lecturas": {}}


def prueba(nm, piso, conjunto):
    x = nm[nm["noche"].isin(conjunto)]
    kk = x[x["v"] > piso].groupby("id").size()
    k_a = int(kk.get(clave, 0))
    n_a = int((x["id"] == clave).sum())
    kc = np.array([int(kk.get(i, 0)) for i in indep])
    ge = int((kc >= k_a).sum())
    return {"k_area": k_a, "noches_area": n_a, "N": len(kc), "controles_ge": ge, "p": (1 + ge) / (len(kc) + 1),
            "k_ctrl_p50": float(np.median(kc)) if len(kc) else None,
            "k_ctrl_p95": float(np.percentile(kc, 95)) if len(kc) else None,
            "k_ctrl_max": int(kc.max()) if len(kc) else None}


for m in MED:
    nm = d.dropna(subset=[m]).groupby(["id", "noche"])[m].max().reset_index().rename(columns={m: "v"})
    ctrl = nm[nm["id"] != clave]
    piso = float(np.percentile(ctrl["v"], 95))
    area = nm[nm["id"] == clave].set_index("noche")["v"].to_dict()
    calla = [n for n in noches if mir[n] == "calla"]
    alerta = [n for n in noches if mir[n] == "alerta"]
    o = {"piso_p95": piso, "piso_p50": float(np.percentile(ctrl["v"], 50)),
         "mediana_area": float(np.median(list(area.values()))) if area else None,
         "todas": prueba(nm, piso, noches),
         "mirova_calla": prueba(nm, piso, calla),
         "mirova_alerta": prueba(nm, piso, alerta),
         "despejadas": prueba(nm, piso, [n for n in noches if desp.get(n)]),
         "mirova_calla_despejadas": prueba(nm, piso, [n for n in calla if desp.get(n)])}
    # tabla de contingencia noche a noche (sólo noches con dato del laboratorio sin saturar)
    tab = {}
    for n in noches:
        lab = "sin dato" if n not in area else ("sobre" if area[n] > piso else "bajo")
        tab[f"{mir[n]} | {lab}"] = tab.get(f"{mir[n]} | {lab}", 0) + 1
    o["contingencia"] = dict(sorted(tab.items()))
    o["serie"] = [{"noche": n, "area": area.get(n), "mirova": mir[n], "mirova_max": mir_max.get(n),
                   "despejada": bool(desp.get(n, False))} for n in noches]
    res["lecturas"][m] = o
    q = o["mirova_calla"]
    print(f"[{m}] piso P95 {piso:.3f} MW (P50 {o['piso_p50']:.3f}); mediana del área {o['mediana_area']}")
    for k in ("todas", "mirova_calla", "mirova_alerta", "despejadas", "mirova_calla_despejadas"):
        q = o[k]
        print(f"   {k}: área sobre el piso {q['k_area']} de {q['noches_area']} noches; controles independientes {q['N']}, "
              f"con tantas o más {q['controles_ge']} (mediana {q['k_ctrl_p50']}, P95 {q['k_ctrl_p95']}, máx {q['k_ctrl_max']}); "
              f"p calibrado {q['p']:.4f} {'< alfa' if q['p'] < ALFA else '>= alfa'} {ALFA}")
    print(f"   contingencia MIROVA | laboratorio: {o['contingencia']}")

# --- misma pasada: laboratorio contra MIROVA cuando MIROVA alerta (control de sentido)
ar = df[(df["tipo"] == "area")][["t_utc", "vrp_mw", "n_sat"]].copy()
ar["tt"] = pd.to_datetime(ar["t_utc"].str.replace("T", " "))
par = []
for t, v, dk in mir_pasadas:
    if v <= D9:
        continue
    tt = pd.Timestamp(t)
    c = ar[(ar["tt"] - tt).abs() <= pd.Timedelta(minutes=3)]
    if len(c):
        r = c.iloc[0]
        par.append({"t_mirova": t, "mirova_mw": v, "dist_km": dk, "t_lab": r["t_utc"],
                    "lab_mw": None if pd.isna(r["vrp_mw"]) else float(r["vrp_mw"]), "lab_sat": int(r["n_sat"] or 0)})
ok = [p for p in par if p["lab_mw"] is not None and not p["lab_sat"]]
res["misma_pasada"] = {"pares": par, "n_pares": len(par), "n_sin_saturar": len(ok),
                       "mediana_lab_sobre_mirova": float(np.median([p["lab_mw"] / p["mirova_mw"] for p in ok])) if ok else None,
                       "spearman": float(pd.Series([p["lab_mw"] for p in ok]).corr(pd.Series([p["mirova_mw"] for p in ok]),
                                                                                    method="spearman")) if len(ok) > 2 else None}
print(f"misma pasada (MIROVA > {D9} MW): {len(par)} pares, {len(ok)} sin saturar; mediana laboratorio/MIROVA "
      f"{res['misma_pasada']['mediana_lab_sobre_mirova']}; Spearman {res['misma_pasada']['spearman']}")
print(f"MIROVA por noche: {res['mirova']}; noches con alguna pasada saturada en el área: {len(noches_area_sat)}; "
      f"todas saturadas: {len(noches_area_todas_sat)}; controles {res['controles']} (independientes {len(indep)})")
json.dump(res, open(SAL, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
