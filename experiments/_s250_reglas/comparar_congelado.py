# -*- coding: utf-8 -*-
"""S250: el código de pipeline/ con las reglas encendidas da lo mismo que los reglas.py congelados de la prueba sellada, y con
todas apagadas da el mismo record, byte a byte, que el código anterior. Sobre recortes reales, sin NASA.

POR QUÉ dos procesos. El congelado importa el pipeline de SU worktree. Si los dos corrieran juntos compartirían módulo y la
comparación sería del código consigo mismo. Cada modo escribe un JSON y `comparar` los lee.
LAS DOS PREGUNTAS. (1) ¿Dan igual? Celdas iguales y potencia a 0,001 MW en cada brazo. (2) ¿Puede fallar? Se informa en cuántas
pasadas cada brazo difiere del de hoy: si fuera 0, la igualdad no probaría nada.

Los recortes no están en git (C:/vrp-trabajo/temporales/s249/f375/rec y C:/vrp-trabajo/temporales/s248/{modis,m2025,mneg}).
Uso: python comparar_congelado.py nuevo|congelado|anterior v375|v750|modis RAIZ_DEL_CODIGO SALIDA.json [TROZO N]   (IDS=todas o IDS=3,18,...: otras pasadas VIIRS)
     python comparar_congelado.py nuevo_b v375 ...   (piso de día y cajas de tres volcanes; se compara con los res_viejos_*.json)
     python comparar_congelado.py comparar SALIDA_A.json SALIDA_B.json"""
import glob
import json
import os
import re
import sys
from collections import Counter, defaultdict

os.environ["VRP_PROFILE"] = "mirova_equivalent"
sys.dont_write_bytecode = True
T = "C:/vrp-trabajo/temporales/"
W = "C:/vrp-trabajo/worktrees/"
OBJ_V = W + "s248-triangulos/experiments/_s247_triangulacion/objetivos.json"
MOD = {"26": (T + "s248/modis", W + "s247-probe-bowtie/experiments/_s247_bowtie_modis/objetivos.json"),
       "25": (T + "s248/m2025", W + "s248-modis/experiments/_s248_fondo_modis/objetivos.json"),
       "neg": (T + "s248/mneg", W + "s248-modis/experiments/_s248_modis_completo/objetivos.json")}
BASE = os.environ.get("BASE")   # contra qué brazo se cuenta lo que mueve cada uno; por omisión, el de hoy
APAG = dict(ENABLE_V375_TECHO_367K=False, ENABLE_V375_CAJA_CENTRO=False, ENABLE_V375_CAJA_7KM=False, ENABLE_V375_CAJA_CAULLE=False,
            ENABLE_V375_DIA_20_15=False, ENABLE_V375_PISO_DIA_004=False, ENABLE_V375_SIN_CORTE_REFLEJO=False,
            MODIS_BANDA32_NOCHE="apagada", MODIS_BANDA32_DIA="apagada", ENABLE_MODIS_CAJA_PROPIA=False, ENABLE_MODIS_SIN_CORTE_REFLEJO=False)
te, ca, di = dict(ENABLE_V375_TECHO_367K=True), dict(ENABLE_V375_CAJA_CENTRO=True), dict(ENABLE_V375_DIA_20_15=True)
V375 = {"hoy": {}, "techo": te, "caja": ca, "dia": di, "tres": {**te, **ca, **di}}
# Segunda prueba (reglas_b.py, rama s250-prueba-v375b): sus brazos llevan las tres de arriba puestas
pi, pr = dict(ENABLE_V375_PISO_DIA_004=True), dict(ENABLE_V375_CAJA_7KM=True, ENABLE_V375_CAJA_CAULLE=True)
V375B = {"hoy": {}, "tres": V375["tres"], "piso": {**V375["tres"], **pi}, "cajas": {**V375["tres"], **pr}, "todo": {**V375["tres"], **pi, **pr}}
B = {"a": "apagada", "h": "hibrida", "p": "paper"}


def pasadas(sensor):
    """[(clave, archivo, volcán, sensor)]"""
    if sensor != "modis":
        O = {o["id"]: o for o in json.load(open(OBJ_V, encoding="utf-8"))}
        R = {int(re.search(r"v_(\d+)", f)[1]): f for f in glob.glob(T + "s249/f375/rec/**/v_*.npz", recursive=True)}
        todas = [(str(i), R[i], O[i]["volcan"], O[i]["sensor"]) for i in sorted(R) if i in O and O[i]["banda"] == "VIIRS" + sensor[1:]]
        if os.environ.get("IDS"):      # «todas» o una lista: la muestra de abajo no trae ninguna pasada que la caja de 14 mueva
            return [p for p in todas if os.environ["IDS"] == "todas" or p[0] in os.environ["IDS"].split(",")]
        return muestra(todas) if sensor == "v375" else todas
    out = []
    for c, (rec, obj) in MOD.items():
        O = {o["id"]: o for o in json.load(open(obj, encoding="utf-8"))}
        for f in glob.glob(rec + "/**/n_*.npz", recursive=True):
            i = int(re.search(r"n_(\d+)", f)[1])
            if i in O:
                out.append((f"{c}_{i}", f, O[i]["volcan"], O[i]["sensor"]))
    return sorted(out)


def muestra(todas, tope=30):
    """VIIRS 375 tarda varios segundos por brazo: todas las saturadas y hasta `tope` de cada caso difícil y del resto."""
    import numpy as np
    n, out = Counter(), []
    for p in todas:
        z = np.load(p[1])
        c = z["lat"].shape[0] // 2, z["lat"].shape[1] // 2
        tipos = [t for t, si in (("sat", z["saturado_mir"].any()), ("dia", float(z["ang_solar_zenith"][c]) < 90), ("borde", float(z["ang_sensor_zenith"][c]) > 55),
                                 (p[2], p[2] in ("PuyehueCordonCaulle", "Tupungatito"))) if si] or ["resto"]
        if "sat" in tipos or any(n[t] < tope for t in tipos):
            n.update(tipos)
            out.append(p)
    return out


def leer(f, sensor):
    import numpy as np
    z = dict(np.load(f))
    if sensor != "modis":
        ang = {k[4:]: z.pop(k) for k in list(z) if k[:4] == "ang_"}
        return z, z.pop("lat"), z.pop("lon"), ang, 0
    from pipeline.process_modis import merge_mir_bands
    rad = {"MIR": merge_mir_bands(np.asarray(z["b21"], float), np.asarray(z["b22"], float), True), "TIR": z["b31"], "TIR32": z["b32"]}
    return rad, z["lat_mxd03"], z["lon_mxd03"], {k: z[k] for k in ("sensor_zenith", "sensor_azimuth", "solar_zenith", "solar_azimuth")}, \
        int(z["linea"][0, 0])


def una_nuestra(sensor, p, brazos):
    import yaml
    import pipeline.mirova_v750_codigo as MV
    import pipeline.profile as P
    clave, f, volcan, nombre = p
    V = {v["name"]: v for v in yaml.safe_load(open("volcanoes.yaml", encoding="utf-8"))["volcanoes"]}[volcan]
    rad, la, lo, ang, linea0 = leer(f, sensor)
    fam = "MODIS" if sensor == "modis" else "VIIRS" + sensor[1:]
    out = {}
    for b, flags in brazos.items():
        for k, x in flags.items():
            setattr(P, k, x)
        r = MV.calcular_vrp_granulo(dict(rad), la, lo, ang, volcan, V.get("vent_lat", V["lat"]), V.get("vent_lon", V["lon"]),
                                    V["inner_radius_km"], nombre, familia=fam, linea0=linea0)
        out[b] = r
    return out


def corto(r):
    return None if r is None else {"mw": max(r["vrp_mw"] or 0, 0), "npix": r["n_anomalous_pixels"], "reglas": r["diag_codigo_mirova"].get("reglas_mirova")}


def main():
    modo, sensor, raiz, salida = sys.argv[1:5]
    k, n = (int(sys.argv[5]), int(sys.argv[6])) if len(sys.argv) > 5 else (0, 1)
    os.chdir(raiz)
    sys.path.insert(0, raiz)
    out = {}
    P = pasadas(sensor)[k::n]
    if modo == "congelado":
        carpeta = f"{raiz}/experiments/_s249_prueba_{sensor}"
        sys.path.insert(0, carpeta)
        import reglas as R
        assert os.path.normcase(R.MV.__file__).startswith(os.path.normcase(os.path.abspath(raiz))), R.MV.__file__
    for p in P:
        if modo == "congelado":
            import numpy as np
            if sensor == "modis":
                r = R.medir(dict(np.load(p[1])), p[2])
            else:
                rad, la, lo, ang, _ = leer(p[1], sensor)
                r = R.medir({q: rad[q] for q in ("I04", "I05", "saturado_mir")}, la, lo, ang, p[2])
            out[p[0]] = None if r is None else {"dia": r["dia"], "sg": r["sunglint"], "z": r["z"], "sat": r.get("n_sat"), "volcan": p[2],
                                                "b": {b: {"mw": x["mw"], "npix": x["npix"]} for b, x in r["brazos"].items()}}
        elif modo == "anterior" or modo == "identidad":
            import pipeline.mirova_v750_codigo as MV
            MV.GENERAR_MINIATURA = MV.GUARDAR_GRILLA = True
            r = una_nuestra(sensor, p, {"hoy": {}})["hoy"]
            out[p[0]] = json.dumps(r, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
        else:
            import pipeline.reglas_mirova as RG
            if sensor == "v375":
                out[p[0]] = {b: corto(r) for b, r in una_nuestra(sensor, p, {b: {**APAG, **f} for b, f in (V375B if modo == "nuevo_b" else V375).items()}).items()}
                continue
            nt = lambda b: dict(MODIS_BANDA32_NOCHE=B[b], MODIS_BANDA32_DIA=B[b])  # noqa: E731
            r = {}
            real = RG.cajas()
            RG.cajas = lambda: {**real, "MODIS": {"enable_modis_caja_propia": {"por_defecto": {"semiancho_m": 3500}}}}   # los brazos de 7 miden la caja de 7 en todos los volcanes
            r.update(una_nuestra(sensor, p, {f"{b}7": {**APAG, **nt(b), "ENABLE_MODIS_CAJA_PROPIA": True} for b in B}))
            RG.cajas = lambda: real                                    # y éstos, con las cajas de grillas_mirova.yaml
            r.update(una_nuestra(sensor, p, {f"{b}5": {**APAG, **nt(b)} for b in B}))
            r.update(una_nuestra(sensor, p, {f"sr_{b}": {**APAG, **nt(b), "ENABLE_MODIS_CAJA_PROPIA": b != "a", "ENABLE_MODIS_SIN_CORTE_REFLEJO": True}
                                             for b in B}))
            out[p[0]] = {b: corto(x) for b, x in r.items()}
    json.dump(out, open(salida, "w"))
    print(modo, sensor, len(out))


def comparar(ra, rb):
    A, C = json.load(open(ra)), json.load(open(rb))
    assert A.keys() == C.keys() and A
    if isinstance(next(iter(A.values())), str):
        mal = [k for k in A if A[k] != C[k]]
        print("records idénticos byte a byte:", len(A) - len(mal), "de", len(A), mal[:5])
        return bool(mal)
    n, mal, mueve, tipos = Counter(), defaultdict(list), Counter(), Counter()
    for k, c in C.items():
        if c is None:
            n["fuera de la franja"] += 1
            if any(x is not None for x in A[k].values()):
                mal["fuera"].append(k)
            continue
        tipos.update({"día": c["dia"], "saturadas": bool(c["sat"]), "borde (cenit > 55)": c["z"] > 55, "reflejo < 12": c["dia"] and c["sg"] < 12,
                      "Caulle": c["volcan"] == "PuyehueCordonCaulle", "Tupungatito": c["volcan"] == "Tupungatito",
                      "Chaitén o Copahue": c["volcan"] in ("Chaiten", "Copahue")})
        hoy = c["b"][BASE or ("hoy" if "hoy" in c["b"] else "a5")]
        for b in A[k]:
            if b not in c["b"]:
                continue
            x, y = A[k][b], c["b"][b]
            n[b] += 1
            mueve[b] += (y["mw"], y["npix"]) != (hoy["mw"], hoy["npix"])
            if x is None or x["npix"] != y["npix"] or abs(x["mw"] - max(y["mw"], 0)) > 1e-3:
                mal[b].append((k, x, y))
    print("pasadas:", len(C), dict(tipos), "| fuera de la franja:", n.pop("fuera de la franja", 0))
    for b in n:
        print(f"{b:6s} iguales {n[b] - len(mal[b])} de {n[b]}; distintas de {BASE or 'hoy'}: {mueve[b]}", mal[b][:4])
    return any(mal.values())


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(comparar(*sys.argv[2:4]) if sys.argv[1] == "comparar" else main())
