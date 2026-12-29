"""Aplica la regla de PREREGISTRO.md. Uso:
  python evaluar.py A CARPETA_RES            res_*.json de correr.py
  python evaluar.py B CARPETA_RECORTES       recortes-* del reproceso compartido de los 42 (mide aquí, sin NASA)"""
import collections as C
import json
import math
import sys
from pathlib import Path

import numpy as np

T_HOT, T_BK = .002, .0005


def signos(g, p):
    n = g + p
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(g, p) + 1)) / 2 ** n) if n else 1.0


def celdas(o, b):
    """Las mismas celdas: cuántas son, que esté la más caliente de MIROVA y su radiancia, a 0,2 %."""
    return b["npix"] == o["npix"] and b["l_hot"] is not None and ("fila" not in o or [o["fila"], o["col"]] in b["celdas"]) \
        and abs(b["l_hot"] - o["l_hot"]) <= T_HOT * o["l_hot"]


def fondo(o, b):
    """Además, el fondo que MIROVA restó, a 0,05 %."""
    return celdas(o, b) and abs(b["l_bk"] - o["l_bk"]) <= T_BK * o["l_bk"]


def comparar(nombre, O, R, a, b, acierta, minimo, solo_dano=False):
    """solo_dano: pasadas donde no se espera ganancia; NO si pierde tres más de las que gana, y si no, CUMPLE."""
    ids = [o for o in O if (R.get(str(o["id"])) or {}).get("brazos")]
    G = [o for o in ids if acierta(o, R[str(o["id"])]["brazos"][b]) and not acierta(o, R[str(o["id"])]["brazos"][a])]
    P = [o for o in ids if acierta(o, R[str(o["id"])]["brazos"][a]) and not acierta(o, R[str(o["id"])]["brazos"][b])]
    grandes = [o for o in ids if o["mw"] >= 1 and R[str(o["id"])]["brazos"][a]["npix"] and not R[str(o["id"])]["brazos"][b]["npix"]]
    na, nb = (sum(acierta(o, R[str(o["id"])]["brazos"][x]) for o in ids) for x in (a, b))
    porvol = {}
    for o in ids:
        c = porvol.setdefault(o["volcan"], C.Counter())
        c["n"] += 1
        c["gana"] += o in G
        c["pierde"] += o in P
    malo = [v for v, c in porvol.items() if c["pierde"] - c["gana"] >= 3]
    p = signos(len(G), len(P))
    if grandes or malo or (len(P) > len(G) and p < .05) or (solo_dano and len(P) - len(G) >= 3):
        ver = "NO"
    elif solo_dano:
        ver = "CUMPLE" if len(ids) >= .9 * len(O) else "SIN DATO"
    elif len(ids) < .9 * len(O) or len(G) + len(P) < minimo:
        ver = "SIN DATO"
    else:
        ver = "CUMPLE" if len(G) > len(P) and p < .05 else "SIN DATO"
    print(f"{nombre}: {len(ids)} de {len(O)}; aciertan {a} {na} y {b} {nb}; gana {len(G)}, pierde {len(P)}, p {p:.2g}; de 1 MW o más perdidas {len(grandes)}; {ver}")
    print("   ", {v: dict(c) for v, c in sorted(porvol.items())})
    for o in P:
        print("    pierde", o["volcan"], o["hora_utc"], o["npix"], R[str(o["id"])]["brazos"][a]["npix"], R[str(o["id"])]["brazos"][b]["npix"])
    return ver


def parte_a(O, R):
    franja, resto = [o for o in O if o["grupo"] == "franja"], [o for o in O if o["grupo"] in ("comun", "foco_grande")]
    gana = comparar("CAJA, franja nueva", franja, R, "hoy", "caja", celdas, 6)
    dano = comparar("CAJA, daño en la zona común y los focos grandes", resto, R, "hoy", "caja", celdas, 6, solo_dano=True)
    v = {"caja": "NO" if "NO" in (gana, dano) else gana if dano == "CUMPLE" else dano,
         "fondo": comparar("FONDO DESDE EL SUR (4 celdas o más)", [o for o in O if o["grupo"] == "foco_grande"], R, "caja", "caja_fondo", fondo, 6)}
    m = [o for o in O if o["grupo"] == "modis"]
    v["banda32"] = comparar("BANDA 32 DE NOCHE (Terra)", m, R, "hoy", "todo", celdas, 6)
    return v


def parte_b(carpeta):
    from medir import medir
    N, L, vistos = C.defaultdict(C.Counter), [], set()
    for f in sorted(Path(carpeta).rglob("*.npz")):
        fam, vol = f.name.split("__")[0], f.parent.name
        if (vol, f.name) in vistos:      # el mismo recorte en dos intentos
            continue
        vistos.add((vol, f.name))
        with np.load(f) as z:
            d = {k: z[k] for k in z.files}
        r = medir({k[4:]: v for k, v in d.items() if k.startswith("rad_")}, d["lat"], d["lon"], {k[4:]: v for k, v in d.items() if k.startswith("ang_")}, vol, fam, int(d["linea0"]))
        if r is None:
            continue
        a, b, n = r["hoy"], r["todo"], N[fam]
        n["pasadas"] += 1
        n["calor"] += a["npix"] > 0
        n["nuevas"] += b["npix"] > 0 and a["npix"] == 0
        n["apagadas"] += a["npix"] > 0 and b["npix"] == 0
        n["apagadas_1MW"] += a["mw"] >= 1 and b["npix"] == 0
        n["cambia_cifra"] += abs(a["mw"] - b["mw"]) > .005 and a["npix"] > 0 and b["npix"] > 0
        if a["celdas"] != b["celdas"] or abs(a["mw"] - b["mw"]) > .005:
            L.append((vol, f.name, a["npix"], a["mw"], b["npix"], b["mw"], b["celdas"][:4]))
    for k, n in N.items():
        print(k, dict(n))
    for x in L:
        print("   ", *x)
    v3, md = N["VIIRS375"], N["MODIS"]
    malo = v3["nuevas"] > 3 or md["nuevas"] >= 2 or sum(n["apagadas_1MW"] for n in N.values()) > 0
    ver = "NO" if malo else "CUMPLE" if v3["pasadas"] >= 400 and md["pasadas"] >= 150 else "SIN DATO"
    print("PARTE B:", ver)
    return ver


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1] == "A":
        R = {}
        for f in Path(sys.argv[2]).rglob("res_*.json"):
            R.update(json.loads(f.read_text(encoding="utf-8")))
        print(parte_a(json.loads((Path(__file__).resolve().parent / "objetivos.json").read_text(encoding="utf-8")), R))
    else:
        parte_b(sys.argv[2])
