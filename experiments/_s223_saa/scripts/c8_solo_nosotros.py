# -*- coding: utf-8 -*-
"""S223 SAA: cuántas «sólo nosotros» (la vía publica, MIROVA dice negativo limpio) son alertas de un píxel, por clase.

POR QUÉ. Si una parte de las falsas alarmas frente a MIROVA son destellos de la SAA, se leen distinto: no son calor que
MIROVA no vio, sino ruido de partículas que MIROVA no publicó. Se usa la tabla diaria de la comparación vía, K y MIROVA
(data/audit_continuous/comparacion_via_k.json de origin/main; noche-satélite VIIRS 375 de los 11, desde 2026-03-01;
lab_tabla neg = MIROVA negativo limpio en su tabla; via_pub = la vía publica con el predicado del tablero).
Para cada fila «sólo nosotros» se miran las alertas nocturnas V375 de la vía de esa noche y satélite (candidatas.json,
noche = fecha UTC de la pasada, como scripts/comparacion_via_k.py) y su clase (clases.json).
Uso: python -I c8_solo_nosotros.py <carpeta ruido_saa>
"""
import collections, io, json, os, sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
B = sys.argv[1]
d = json.load(open(os.path.join(B, "comparacion_via_k_main.json"), encoding="utf-8"))
rows = [dict(zip(d["noches"]["campos"], f)) for f in d["noches"]["filas"]]
rows = [r for r in rows if r["b"] == "VIIRS375"]
al = json.load(open(os.path.join(B, "candidatas.json"), encoding="utf-8"))["alertas"]
cl = {(a["vol"], a["sat"], a["t"]): a for a in json.load(open(os.path.join(B, "clases.json"), encoding="utf-8"))}
por_noche = collections.defaultdict(list)
for a in al:
    por_noche[(a["vol"], a["sat"], a["t"][:10])].append(a)


def clase(a):
    if (a["vol"], a["sat"], a["t"]) in cl:
        return "U" if not cl[(a["vol"], a["sat"], a["t"])]["recurrente"] else "R"
    if a["c1"]:
        return "S"
    return "D" if a["n_px"] == 2 else "M"   # M: tres píxeles o más


res = {}
for lab in ("lab_tabla", "lab_comb"):
    pub = [r for r in rows if r["via_pub"] == 1]
    solo = [r for r in pub if r[lab] == "neg"]
    comp = collections.Counter()
    for r in solo:
        cs = sorted({clase(a) for a in por_noche.get((r["vol"], r["sat"], r["noche"]), [])})
        comp["+".join(cs) if cs else "sin alerta nocturna en candidatas"] += 1
    print(f"== {lab}: noche-satélite V375 publicadas por la vía {len(pub)}; «sólo nosotros» {len(solo)}")
    for k, v in comp.most_common():
        print(f"   {k:40s} {v}")
    por_vol = collections.Counter((r["vol"]) for r in solo)
    u_vol = collections.Counter(r["vol"] for r in solo
                                if {clase(a) for a in por_noche.get((r["vol"], r["sat"], r["noche"]), [])} == {"U"})
    print("   por volcán (sólo nosotros / de ellas sólo con aisladas de lugar único):",
          {v: (por_vol[v], u_vol[v]) for v in sorted(por_vol)})
    res[lab] = {"publicadas": len(pub), "solo_nosotros": len(solo), "composicion": dict(comp),
                "por_volcan": {v: [por_vol[v], u_vol[v]] for v in sorted(por_vol)}}
# Para comparar: composición de las publicadas que MIROVA también vio (pos)
comp = collections.Counter()
for r in [r for r in rows if r["via_pub"] == 1 and r["lab_tabla"] == "pos"]:
    cs = sorted({clase(a) for a in por_noche.get((r["vol"], r["sat"], r["noche"]), [])})
    comp["+".join(cs) if cs else "sin alerta nocturna en candidatas"] += 1
print("== publicadas que MIROVA también vio (lab_tabla pos):", sum(comp.values()))
for k, v in comp.most_common(8):
    print(f"   {k:40s} {v}")
res["pos_composicion"] = dict(comp)
json.dump(res, open(os.path.join(B, "solo_nosotros.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
