# -*- coding: utf-8 -*-
"""S223 SAA: separa las alertas aisladas de un píxel (c2) por recurrencia del lugar y arma la muestra cruda.

POR QUÉ. Un destello de la SAA no vuelve al mismo lugar; un foco o un efecto de terreno sí. Una aislada es «de lugar
recurrente» si otra alerta nocturna V375 del mismo volcán, en otra pasada, tuvo un píxel alertado a una celda o menos
(3 x 3; la interpolación a la grilla puede correr un píxel una celda). Si no, es «de lugar único» (compatible con
destello). Sólo las de lugar único pueden ser SAA; las recurrentes son calor o terreno, no partículas.

Muestra para leer el crudo (c4/c6), semilla fija 20261214:
  U  120 aisladas de lugar único (60 de los 11 y 60 de los 32 si alcanzan)
  R   40 aisladas de lugar recurrente
  P   40 control positivo: alertas de 3 píxeles o más y 1 MW o más, en el píxel más caliente (calor conocido)
  X   todas las aisladas de 1 MW o más (alertas protegidas que el filtro podría tocar)
  S   40 de un píxel pero con par (M13 de la vía o pasada vecina con alerta): el filtro de NASA mira cada pasada sola,
      así que también las toca
  D   30 de dos píxeles: la interpolación a la grilla puede partir un píxel crudo en dos celdas
Salida: clases.json (cada aislada con su clase) y muestra.json (entrada de c4/c7).
Uso: python -I c5_clases_y_muestra.py <carpeta ruido_saa>
"""
import collections, json, os, random, sys

B = sys.argv[1]
sys.path.insert(0, os.path.join(B, "scripts"))
import c1_candidatas as C  # noqa: E402  (también deja la consola en utf-8)

SEMILLA = 20261214


def main():
    al = json.load(open(os.path.join(B, "candidatas.json"), encoding="utf-8"))["alertas"]
    vols = C.cargar()
    # celdas alertadas por volcán y pasada (todas las alertas nocturnas V375 con píxeles)
    celdas = collections.defaultdict(lambda: collections.defaultdict(set))
    mas_caliente = {}
    for vol, (grupo, R) in vols.items():
        for r in R:
            if r.get("sensor") not in C.V375 or not C.noche(r) or not C.alerta(r):
                continue
            k = (r["sensor"], r["datetime_utc"][:16])
            ap = [p for p in (r.get("anomaly_pixels") or []) if p.get("fila") is not None]
            for p in ap:
                celdas[vol][(p["fila"], p["col"])].add(k)
            if ap:
                mas_caliente[(vol,) + k] = max(ap, key=lambda p: p.get("bt_k") or 0)
    clases = []
    for a in al:
        if not a["c2"]:
            continue
        k = (a["sat"], a["t"])
        otras = set()
        if a["fila"] is not None:
            for di in (-1, 0, 1):
                for dj in (-1, 0, 1):
                    otras |= celdas[a["vol"]].get((a["fila"] + di, a["col"] + dj), set())
        otras.discard(k)
        a2 = dict(a)
        a2["recurrente"] = len(otras) > 0
        a2["n_otras_pasadas_mismo_lugar"] = len(otras)
        clases.append(a2)
    json.dump(clases, open(os.path.join(B, "clases.json"), "w", encoding="utf-8"), ensure_ascii=False)
    cnt = collections.Counter((a["grupo"], a["recurrente"]) for a in clases)
    print("aisladas por grupo y recurrencia:", dict(cnt))
    d_u = sorted(a["dist_km"] for a in clases if not a["recurrente"] and a["dist_km"] is not None)
    d_r = sorted(a["dist_km"] for a in clases if a["recurrente"] and a["dist_km"] is not None)
    for nom, d in (("únicas", d_u), ("recurrentes", d_r)):
        print(f"  distancia al cráter {nom}: n={len(d)} mediana {d[len(d) // 2]:.2f} km; <=2,5 km {sum(x <= 2.5 for x in d) / len(d):.3f}")

    rnd = random.Random(SEMILLA)
    U11 = [a for a in clases if not a["recurrente"] and a["grupo"] == "11"]
    U32 = [a for a in clases if not a["recurrente"] and a["grupo"] == "32"]
    Rr = [a for a in clases if a["recurrente"]]
    P = [a for a in al if (a["n_px"] or 0) >= 3 and (a["vrp_mw"] or 0) >= 1]
    X = [a for a in clases if (a["vrp_mw"] or 0) >= 1]
    sel = []

    def item(a, estrato, px=None):
        lat, lon = (px["lat"], px["lon"]) if px else (a["lat"], a["lon"])
        return {"id": f"{estrato}_{a['vol']}_{a['sat'][6:]}_{a['t'].replace(' ', 'T').replace(':', '')}", "estrato": estrato,
                "vol": a["vol"], "grupo": a["grupo"], "sat": a["sat"], "t": a["t"], "lat": lat, "lon": lon,
                "vrp_mw": a["vrp_mw"], "dist_km": a["dist_km"], "recurrente": a.get("recurrente")}

    for a in rnd.sample(U11, min(60, len(U11))) + rnd.sample(U32, min(60, len(U32))):
        sel.append(item(a, "U"))
    for a in rnd.sample(Rr, min(40, len(Rr))):
        sel.append(item(a, "R"))
    for a in rnd.sample(P, min(40, len(P))):
        sel.append(item(a, "P", mas_caliente.get((a["vol"], a["sat"], a["t"]))))
    S = [a for a in al if a["c1"] and not a["c2"]]
    D = [a for a in al if a["n_px"] == 2]
    for a in rnd.sample(S, min(40, len(S))):
        sel.append(item(a, "S"))
    for a in rnd.sample(D, min(30, len(D))):
        sel.append(item(a, "D", mas_caliente.get((a["vol"], a["sat"], a["t"]))))
    ya = {x["id"][2:] for x in sel}
    for a in X:
        it = item(a, "X")
        if it["id"][2:] not in ya:
            sel.append(it)
    json.dump(sel, open(os.path.join(B, "muestra.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("muestra:", dict(collections.Counter(x["estrato"] for x in sel)), "poblaciones: U11", len(U11), "U32", len(U32),
          "R", len(Rr), "P", len(P), "X", len(X), "S", len(S), "D", len(D))


if __name__ == "__main__":
    main()
