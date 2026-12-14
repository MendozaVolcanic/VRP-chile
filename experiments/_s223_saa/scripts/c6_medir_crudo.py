# -*- coding: utf-8 -*-
"""S223 SAA: mide en el crudo (recortes de c7_leer_nodd.py) lo fijado en PREREGISTRO.md y extrapola a las poblaciones.

POR QUÉ cada medida (PREREGISTRO.md):
- dT4 = I4 - mediana de los 8 vecinos: cuánto sobresale el píxel en el infrarrojo medio (un destello: 15 a 30 K,
  Schroeder 2014 p. PDF 4).
- dT4min = I4 - máximo de los 8 vecinos: positivo si es un máximo aislado (un destello es de UN píxel).
- dT5 = I5 - mediana de los 8 vecinos: el destello no toca I5; el calor real y el terreno tibio sí.
- dM13 = M13 del píxel M que lo contiene - máximo de sus 8 vecinos M13: el filtro de NASA (1 K Schroeder p. PDF 7;
  2 K ATBD p. PDF 12).
- Nulo (A110): 20 puntos al azar por recorte, a 4 píxeles I (1,5 km) o más del objetivo, con la misma selección.
Uso: python -I c6_medir_crudo.py <carpeta ruido_saa> <carpeta recortes>
Salida: crudo_medidas.json, crudo_resumen.json y la consola.
"""
import collections, glob, io, json, math, os, random, sys
import numpy as np

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
B, REC = sys.argv[1], sys.argv[2]
SEMILLA = 20261214
UMB_S, UMB_A = 1.0, 2.0
DT5_PLANO = 0.5


def nb8(A, i, j):
    v = A[i - 1:i + 2, j - 1:j + 2].astype(np.float64).ravel()
    return np.delete(v, 4)


def medir_en(z, i0, j0):
    """Selecciona el píxel objetivo en la ventana 5 x 5 alrededor de (i0, j0) y devuelve sus medidas, o None."""
    I4, I5, M13 = z["I04_bt"], z["I05_bt"], z["M13_bt"]
    n, m = I4.shape
    mejor = None
    for i in range(i0 - 2, i0 + 3):
        for j in range(j0 - 2, j0 + 3):
            if i < 1 or j < 1 or i >= n - 1 or j >= m - 1 or not np.isfinite(I4[i, j]):
                continue
            v = nb8(I4, i, j)
            if np.isfinite(v).sum() < 6:
                continue
            d = I4[i, j] - np.nanmedian(v)
            if mejor is None or d > mejor[0]:
                mejor = (d, i, j)
    if mejor is None:
        return None
    d4, i, j = mejor
    v4 = nb8(I4, i, j)
    v5 = nb8(I5, i, j)
    f0, c0 = int(z["f0"]), int(z["c0"])
    mi, mj = (f0 + i) // 2 - f0 // 2, (c0 + j) // 2 - c0 // 2
    if mi < 1 or mj < 1 or mi >= M13.shape[0] - 1 or mj >= M13.shape[1] - 1:
        dm = None
    else:
        vm = nb8(M13, mi, mj)
        dm = float(M13[mi, mj] - np.nanmax(vm)) if np.isfinite(M13[mi, mj]) and np.isfinite(vm).any() else None
    return {"i": i, "j": j, "I4": float(I4[i, j]), "dT4": float(d4), "dT4min": float(I4[i, j] - np.nanmax(v4)),
            "dT5": float(I5[i, j] - np.nanmedian(v5)) if np.isfinite(I5[i, j]) else None, "dM13": dm}


def wilson(k, n, z=1.96):
    if n == 0:
        return (None, None)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (round(c - h, 3), round(c + h, 3))


def main():
    muestra = {x["id"]: x for x in json.load(open(os.path.join(B, "muestra.json"), encoding="utf-8"))}
    rnd = random.Random(SEMILLA)
    filas, nulos = [], []
    for p in sorted(glob.glob(os.path.join(REC, "*.npz"))):
        idn = os.path.basename(p)[:-4]
        if idn not in muestra:
            continue
        z = np.load(p)
        i0, j0 = int(z["f_obj"]) - int(z["f0"]), int(z["c_obj"]) - int(z["c0"])
        r = medir_en(z, i0, j0)
        it = muestra[idn]
        fila = {**{k: it[k] for k in ("id", "estrato", "vol", "grupo", "sat", "t", "vrp_mw", "dist_km")},
                "d_obj_km": float(z["d_obj_km"]), "vza": float(np.nanmean(z["vzaM"])) if "vzaM" in z.files else None}
        if r:
            fila.update(r)
            n, m = z["I04_bt"].shape
            for _ in range(20):
                for _intento in range(50):
                    a, b = rnd.randint(3, n - 4), rnd.randint(3, m - 4)
                    if math.hypot(a - r["i"], b - r["j"]) >= 4:
                        break
                q = medir_en(z, a, b)
                if q and q["dM13"] is not None:
                    q["id"] = idn
                    q["estrato"] = it["estrato"]
                    nulos.append(q)
        filas.append(fila)
    json.dump({"filas": filas, "nulos": nulos}, open(os.path.join(B, "crudo_medidas.json"), "w", encoding="utf-8"),
              ensure_ascii=False)

    def resumen(xs, nom):
        xs = [x for x in xs if x.get("dM13") is not None]
        n = len(xs)
        if not n:
            print(f"  {nom}: sin datos")
            return {}
        fs = sum(x["dM13"] < UMB_S for x in xs)
        fa = sum(x["dM13"] < UMB_A for x in xs)
        ds = sum(x["dM13"] < UMB_S and x.get("dT5") is not None and abs(x["dT5"]) < DT5_PLANO and x["dT4min"] > 0 for x in xs)
        med = lambda k: float(np.median([x[k] for x in xs if x.get(k) is not None]))
        out = {"n": n, "falla_1K": fs, "falla_1K_ic95": wilson(fs, n), "falla_2K": fa, "falla_2K_ic95": wilson(fa, n),
               "destello": ds, "destello_ic95": wilson(ds, n), "med_dT4": med("dT4"), "med_dT4min": med("dT4min"),
               "med_dT5": med("dT5"), "med_dM13": med("dM13")}
        print(f"  {nom:26s} n={n:4d} falla1K {fs:4d} ({fs / n:5.3f} {wilson(fs, n)}) falla2K {fa / n:5.3f} "
              f"destello {ds / n:5.3f} {wilson(ds, n)} | med dT4 {out['med_dT4']:5.1f} dT4min {out['med_dT4min']:5.1f} "
              f"dT5 {out['med_dT5']:5.2f} dM13 {out['med_dM13']:5.2f}")
        return out

    print("== Medidas en el crudo por estrato (falla = NO pasa el filtro M13 de NASA)")
    R = {}
    por = collections.defaultdict(list)
    for f in filas:
        por[f["estrato"]].append(f)
        if f["estrato"] == "U":
            por["U" + f["grupo"]].append(f)
        if (f.get("vrp_mw") or 0) >= 1 and f["estrato"] in ("U", "R", "X", "S"):
            por["protegidas_aisladas"].append(f)
    for k in ("U", "U11", "U32", "R", "S", "D", "P", "X", "protegidas_aisladas"):
        R[k] = resumen(por.get(k, []), k)
    print("== Nulo (puntos al azar en los mismos recortes, misma selección)")
    R["nulo"] = resumen(nulos, "nulo todos")
    R["nulo_en_U"] = resumen([x for x in nulos if x["estrato"] == "U"], "nulo en recortes U")
    R["nulo_en_P"] = resumen([x for x in nulos if x["estrato"] == "P"], "nulo en recortes P")
    print("== Lista de protegidas aisladas (1 MW o más)")
    for f in por.get("protegidas_aisladas", []):
        print(f"   {f['id']:55s} vrp {f['vrp_mw']} dT4 {f.get('dT4')} dT5 {f.get('dT5')} dM13 {f.get('dM13')}")
    sin = [f["id"] for f in filas if f.get("dM13") is None]
    print("sin medida dM13:", len(sin), sin[:10])
    json.dump(R, open(os.path.join(B, "crudo_resumen.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
