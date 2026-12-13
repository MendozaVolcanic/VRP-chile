# -*- coding: utf-8 -*-
"""S222 preliminares, paso 6: cifras de conjunto que cita el informe (para no transcribir sumas a mano)."""
import os, sys, io
import pandas as pd

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "salidas")
P = pd.read_csv(os.path.join(OUT, "pasadas.csv"), low_memory=False)
d = pd.read_csv(os.path.join(OUT, "det_publicadas_clasificadas.csv"))
pr = P[P.grupo == "preliminar"]
n = pr[pr.dayflag == 0]
lin = []
lin.append(f"pasadas de preliminares (noche y crepusculo): {len(pr)}; nocturnas: {len(n)}; validas nocturnas: {int(n.valida.sum())}")
lin.append(f"periodo: {pr.datetime_utc.min()} a {pr.datetime_utc.max()}")
lin.append(f"pasadas con dayflag 1 en data/: {int((pr.dayflag == 1).sum())}, con deteccion: {int(((pr.dayflag == 1) & (pr.vrp_mw > 0)).sum())}")
det = n[n.vrp_mw > 0]
lin.append(f"detecciones nocturnas (vrp_mw > 0): {len(det)}; publicadas (centroide <= 5 km): {int(det.publicada.sum())}; "
           f"no publicadas (lejanas): {int((det.publicada == 0).sum())}")
lin.append(f"volcanes preliminares: {pr.volcan.nunique()}; con alguna publicada: {d.volcan.nunique()}")
lin.append(f"publicadas por clase: {d.clase.value_counts().to_dict()}")
lin.append(f"VRP total publicado por clase (MW, suma): {d.groupby('clase').vrp_mw.sum().round(2).to_dict()}")
lin.append(f"publicadas de 1 MW o mas por clase: {d[d.vrp_mw >= 1].clase.value_counts().to_dict()}")
nv = d[["volcan", "noche", "clase"]].drop_duplicates()
lin.append(f"noches-volcan con publicada: {d[['volcan', 'noche']].drop_duplicates().shape[0]}")
sin_a = d[~d.volcan.isin(["Irruputuncu", "Guallatiri"])]
lin.append(f"publicadas fuera de Irruputuncu y Guallatiri: {len(sin_a)}; de ellas c-agua {int((sin_a.clase == 'c-agua').sum())}, "
           f"d-fija {int((sin_a.clase == 'd-fija').sum())}, d-aislada {int((sin_a.clase == 'd-aislada').sum())}")
lin.append(f"historia_34: {int((pr.fuente == 'historia_34').sum())} pasadas; sombra_34: {int((pr.fuente == 'sombra_34').sum())} pasadas")
txt = "\n".join(lin)
open(os.path.join(OUT, "s06_salida.txt"), "w", encoding="utf-8").write(txt)
print(txt)

# cifras agregadas que cita el informe (secciones 1, 4.4 y 5)
lin2 = []
dd = d[d.clase.str.startswith("d")]
lin2.append(f"clase d (d-aislada + d-fija): {len(dd)} de {len(d)} = {len(dd) / len(d):.3f}")
g = d[~d.volcan.isin(["Irruputuncu", "Guallatiri", "CarranLosVenados", "LagunaDelMaule", "Callaqui", "Ollague"])]
lin2.append(f"publicadas de los volcanes d restantes (sin Irruputuncu, Guallatiri, Carran, Maule, Callaqui, Ollague): {len(g)} en {g.volcan.nunique()} volcanes")
big = d[(d.clase == "d-aislada") & (d.vrp_mw >= 1)]
lin2.append(f"d-aislada >= 1 MW: {len(big)}; con cenit >= 45: {int((big.cenit >= 45).sum())}; n_pix {int(big.n_pix.min())} a {int(big.n_pix.max())}; "
            f"dT {big.dT_pico_k.min():.1f} a {big.dT_pico_k.max():.1f} K (sin dato en {int(big.dT_pico_k.isna().sum())}); "
            f"pasadas independientes validas esa noche {int(big.n_ind_disp.min())} a {int(big.n_ind_disp.max())}; con replica independiente {int((big.n_ind_rep > 0).sum())}")
txt2 = "\n".join(lin2)
open(os.path.join(OUT, "s06_salida.txt"), "a", encoding="utf-8").write("\n" + txt2)
print(txt2)
