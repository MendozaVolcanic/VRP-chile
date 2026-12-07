# S214 (pedido del verificador de #1212): la regla literal del texto de Coppola 2016a, Test 2, «dNTI > C1 o dNTI > mu +
# C2 sd» (y lo mismo en ETI), es un umbral min(C1, mu + C2 sd), no el max del .m. De día C1 = 0,02 y C2 = 15.
# Se corre el .m con ese min sobre las 28 grillas guardadas y se cuenta contra MIROVA (alerta = categorías ambos y
# solo_mirova; sin_tabla fuera). Pregunta (1): puede dar 0 alertas o 28. (2) Reusa _pasada_contextual del port con
# s = 0, que da max(mu, C1); se verifica que en cada pase mu + 15 sd >= C1 (entonces min(C1, mu + 15 sd) = C1) y mu < C1
# (entonces max(mu, C1) = C1), y si no se cumple la pasada se marca.
# Uso: python regla_min_paper.py <artefacto s214>
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from pipeline import mirova_v750_codigo as MV

def detectar_min(gz):
    m13, m15 = gz["m13g"], np.array(gz["m15g"], float)
    box = np.array(gz["box"], float); box[:, [0, -1]] = np.nan; box[[0, -1], :] = np.nan
    m0, m1, m2 = (np.where(box == i, 1.0, np.nan) for i in (0, 1, 2)); excl = np.isnan(box)
    lam_m, lam_t = MV.FAMILIAS["MODIS"]["lam_mir"], MV.FAMILIAS["MODIS"]["lam_tir"]
    bt15 = MV.radiancia_a_temperatura(m15, lam_t); frio = bt15 <= 200; bt15[frio] = np.nan; m15[frio] = np.nan
    nti = (m13 - m15) / (m13 + m15); nti[excl] = np.nan
    absol = nti > -0.5
    ok = True
    p1 = MV._pasada_contextual(nti, bt15, m15, excl, m0, m1, m2, absol, 0, 0, .02, .02, .02, .02, lam_mir=lam_m)
    ctx1 = p1[0] | p1[1] | p1[2]
    p2 = MV._pasada_contextual(nti, bt15, m15, excl, m0, m1, m2, absol | ctx1, 0, 0, .02, .02, .02, .02, lam_mir=lam_m)
    # control con los mismos pases a s = 15 (umbral del .m) para la condición mu + 15 sd >= 0,02
    for p in (p1, p2):
        d = p[3]
        for mu, sd in ((d["mu_nti"], d["sd_nti"]), (d.get("mu_eti", np.nan), d.get("sd_eti", np.nan))):
            if np.isfinite(mu) and not (mu < .02 and mu + 15 * sd >= .02):
                ok = False
    return bool((ctx1 | absol | p2[0] | p2[1] | p2[2]).any()), ok

art = Path(sys.argv[1]); c = {"TP": 0, "FP": 0, "FN": 0, "TN": 0}
for p in json.load(open(art / "s214_grillas.json", encoding="utf-8"))["pasadas"]:
    if p["cat"] == "sin_tabla":
        continue
    v = next(x for x in p["versiones"] if x.get("estado") == "ok")
    al, ok = detectar_min(dict(np.load(art / "grillas" / v["npz"])))
    mir = p["cat"] in ("ambos", "solo_mirova")
    c[("TP" if al else "FN") if mir else ("FP" if al else "TN")] += 1
    print(f"{p['dt']} {p['cat']:11s} alerta_min={al} condicion_min_igual_C1={ok}")
print(c)
