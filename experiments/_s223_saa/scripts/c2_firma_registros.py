# -*- coding: utf-8 -*-
"""S223 SAA: firmas físicas de las alertas aisladas de un píxel, sólo con los records (sin bajar nada).

POR QUÉ cada firma:
- Posición. Un destello de la SAA cae en cualquier píxel: dentro de la caja C13 (13 x 13 celdas de 375 m centrada en el
  cráter) se reparte parejo. El calor volcánico se concentra en el cráter. Se compara la distancia al cráter de las
  aisladas con la de una posición al azar en la caja y con la de las alertas de varios píxeles.
- Satélite. Los tres VIIRS tienen detectores distintos y la misma órbita: el calor real no distingue satélite; el ruido
  de partículas puede.
- Lado del barrido. La SAA es más intensa hacia el este de Chile (su centro está sobre Sudamérica oriental y el
  Atlántico; región de 110° O a 11° E, ATBD p. PDF 6). Cuando el satélite pasa al este del volcán (acimut del sensor
  hacia el este) está más metido en la anomalía que cuando pasa al oeste, sobre el Pacífico. El calor real no depende
  de ese lado salvo por el cenit, que se controla aparte.
- Latitud. La tasa de aisladas por pasada en función de la latitud del volcán.
Salida: firma_registros.json y la consola (firma_registros_salida.txt).
Uso: python -I c2_firma_registros.py <carpeta ruido_saa>
"""
import collections, io, json, math, os, random, sys

# (la consola utf-8 la deja c1_candidatas al importarse)
B = sys.argv[1]
sys.path.insert(0, os.path.join(B, "scripts"))
sys.argv = [sys.argv[0], B]
import c1_candidatas as C  # noqa: E402  (cargar, noche, alerta, V375)

PASO = 0.375
LAT = {}


def lat_volcanes():
    import re
    txt = open(os.path.join(B, "grillas_mirova_main.yaml"), encoding="utf-8").read()
    for m in re.finditer(r"^\s+(\w+):\s+\{.*?centro_lat:\s*([-\d.]+),\s*centro_lon:\s*([-\d.]+)", txt, re.M):
        LAT[m.group(1)] = (float(m.group(2)), float(m.group(3)))


def dist_azar(n=200000, semilla=1):
    """Distancia al centro de una celda al azar de la caja C13 (offsets -6..6 celdas), dentro de cada celda al azar."""
    rnd = random.Random(semilla)
    out = []
    for _ in range(n):
        i, j = rnd.randint(-6, 6), rnd.randint(-6, 6)
        out.append(math.hypot(i * PASO, j * PASO))
    return out


def frac(xs, lim):
    xs = [x for x in xs if x is not None]
    return sum(x <= lim for x in xs) / max(len(xs), 1), len(xs)


def main():
    lat_volcanes()
    al = json.load(open(os.path.join(B, "candidatas.json"), encoding="utf-8"))["alertas"]
    c2 = [a for a in al if a["c2"]]
    c1n = [a for a in al if a["c1"] and not a["c2"]]
    multi = [a for a in al if (a["n_px"] or 0) >= 3]
    az = dist_azar()
    print("== 1. Posición dentro de la caja C13 (distancia del píxel alertado al cráter, km)")
    for nom, xs in (("al azar en la caja", az), ("aisladas un píxel (c2)", [a["dist_km"] for a in c2]),
                    ("un píxel con par (c1 no c2)", [a["dist_km"] for a in c1n]),
                    ("tres píxeles o más (máximo)", [a["dist_km"] for a in multi])):
        f05, n = frac(xs, 0.5)
        f1, _ = frac(xs, 1.0)
        f2, _ = frac(xs, 2.0)
        print(f"  {nom:30s} n={n:6d}  <=0,5 km {f05:5.3f}  <=1 km {f1:5.3f}  <=2 km {f2:5.3f}")
    print("  aisladas por grupo y franja de latitud:")
    grupos = collections.defaultdict(list)
    for a in c2:
        la = LAT.get(a["vol"], (None,))[0]
        franja = "norte (>-28)" if la > -28 else ("centro (-28 a -39)" if la > -39 else "sur (<-39)")
        grupos[franja].append(a["dist_km"])
    for k, xs in sorted(grupos.items()):
        f1, n = frac(xs, 1.0)
        print(f"    {k:22s} n={n:5d} <=1 km {f1:5.3f}")

    print("== 2 a 4. Tasa de aisladas por 1000 pasadas nocturnas, por satélite, lado del barrido y franja")
    vols = C.cargar()
    pas = collections.Counter()
    ais = collections.Counter()
    clave_c2 = {(a["vol"], a["sat"], a["t"]) for a in c2}
    for vol, (grupo, R) in vols.items():
        la = LAT.get(vol, (None,))[0]
        franja = "norte" if la > -28 else ("centro" if la > -39 else "sur")
        for r in R:
            if r.get("sensor") not in C.V375 or not C.noche(r):
                continue
            vaz = r.get("sensor_azimuth_deg")
            vza = r.get("sensor_zenith_deg") or 0
            lado = "sin dato" if vaz is None else ("este" if 0 < vaz < 180 else "oeste")
            zona = "cenit<30" if vza < 30 else ("30-50" if vza < 50 else ">=50")
            k = (r["sensor"], franja, lado, zona)
            pas[k] += 1
            if (vol, r["sensor"], r["datetime_utc"][:16]) in clave_c2:
                ais[k] += 1

    def tabla(eje):
        P, A = collections.Counter(), collections.Counter()
        for k in pas:
            P[eje(k)] += pas[k]
            A[eje(k)] += ais[k]
        for e in sorted(P):
            print(f"    {str(e):40s} pasadas {P[e]:6d} aisladas {A[e]:5d} tasa {1000 * A[e] / P[e]:6.2f}")
        return {str(e): [P[e], A[e]] for e in P}

    res = {}
    print("  por satélite y franja:")
    res["sat_franja"] = tabla(lambda k: (k[0], k[1]))
    print("  por lado del barrido y franja (acimut del sensor: este = el satélite está al este del volcán):")
    res["lado_franja"] = tabla(lambda k: (k[1], k[2]))
    print("  por lado, franja y cenit:")
    res["lado_franja_cenit"] = tabla(lambda k: (k[1], k[2], k[3]))
    print("  por satélite:")
    res["sat"] = tabla(lambda k: k[0])
    json.dump(res, open(os.path.join(B, "firma_registros.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
