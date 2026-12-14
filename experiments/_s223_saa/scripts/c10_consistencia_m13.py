# -*- coding: utf-8 -*-
"""S223 SAA, POST HOC (no estaba en el preregistro): ¿recibe M13 lo que el calor real le tiene que dar?

POR QUÉ. El filtro de NASA pide que el M13 del píxel supere en 1 K a TODOS sus vecinos. En el censo falló igual en las
aisladas de lugar único (U) que en el calor débil que se repite junto al cráter (R, S): con focos débiles el M13 de
750 m no alcanza a destacar 1 K sobre un vecino de terreno. Pero hay una cuenta física más fina. El píxel M13 contiene
al píxel I4 (cada M es 2 x 2 I en el mismo gránulo), así que si el exceso de I4 es calor real, el M13 tiene que recibir
al menos esa radiancia repartida en 4 veces el área: dL13_esperado = k x dL4 / 4, con k = B(4,05 µm, T) / B(3,74 µm, T)
de la fuente, que va de ~0,97 a 1000 K a ~1,4 a 400 K (Planck); se usa k = 0,9 como cota baja. Un destello de
partículas sube sólo el detector de I4 y deja el M13 en su fondo: cociente observado/esperado cerca de 0.
Cociente r = dL13_obs / dL13_esp, con dL13_obs = L13(objetivo) - L13(mediana de sus 8 vecinos) y dL4 = L4(objetivo) -
L4(mediana de sus 8 vecinos); radiancias por Planck en la longitud de onda central (I4 3,74 µm; M13 4,05 µm) desde la
temperatura de brillo. Sólo se calcula r si dL4 es claro (dT4 >= 5 K), para no dividir ruido por ruido.
Uso: python -I c10_consistencia_m13.py <carpeta censo> <carpeta recortes>
"""
import collections, glob, io, json, os, sys
import numpy as np

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
B, REC = sys.argv[1], sys.argv[2]
C1, C2 = 1.191042e8, 14387.77
K_MIN = 0.9


def planck(lam, T):
    return C1 / lam ** 5 / (np.exp(C2 / (lam * T)) - 1.0)


def nb8(A, i, j):
    return np.delete(A[i - 1:i + 2, j - 1:j + 2].astype(np.float64).ravel(), 4)


med = json.load(open(os.path.join(B, "crudo_medidas.json"), encoding="utf-8"))
out = []
for f in med["filas"]:
    if f.get("dT4") is None or f["dT4"] < 5:
        continue
    z = np.load(os.path.join(REC, f["id"] + ".npz"))
    I4, M13 = z["I04_bt"], z["M13_bt"]
    i, j = f["i"], f["j"]
    f0, c0 = int(z["f0"]), int(z["c0"])
    mi, mj = (f0 + i) // 2 - f0 // 2, (c0 + j) // 2 - c0 // 2
    if mi < 1 or mj < 1 or mi >= M13.shape[0] - 1 or mj >= M13.shape[1] - 1 or not np.isfinite(M13[mi, mj]):
        continue
    dL4 = planck(3.74, I4[i, j]) - planck(3.74, np.nanmedian(nb8(I4, i, j)))
    dL13 = planck(4.05, M13[mi, mj]) - planck(4.05, np.nanmedian(nb8(M13, mi, mj)))
    esp = K_MIN * dL4 / 4.0
    out.append({"id": f["id"], "estrato": f["estrato"], "vol": f["vol"], "dT4": f["dT4"], "dT5": f["dT5"],
                "dM13": f["dM13"], "r": float(dL13 / esp), "dL4": float(dL4), "vrp_mw": f.get("vrp_mw")})
json.dump(out, open(os.path.join(B, "consistencia_m13.json"), "w", encoding="utf-8"), ensure_ascii=False)
print("r = M13 observado / M13 mínimo esperado si el exceso de I4 fuera calor (dT4 >= 5 K)")
por = collections.defaultdict(list)
for x in out:
    por[x["estrato"]].append(x["r"])
for e in ("U", "R", "S", "D", "P"):
    xs = np.array(por[e])
    if not len(xs):
        continue
    q = np.round(np.percentile(xs, [10, 25, 50, 75, 90]), 2)
    print(f"  {e}: n={len(xs):4d} cuantiles 10/25/50/75/90 {q}  r<0,3: {np.mean(xs < 0.3):.3f}  r<0,5: {np.mean(xs < 0.5):.3f}")
