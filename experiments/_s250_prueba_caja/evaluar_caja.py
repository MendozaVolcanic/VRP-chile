"""Aplica PREREGISTRO.md. Uso: python evaluar_caja.py CARPETA_CON_RES"""
import json
import sys
from pathlib import Path

A = Path(__file__).resolve().parent
sys.path.insert(0, str(A.parent / "_s249_prueba_v375"))
from evaluar import signos  # noqa: E402


def evaluar(O, res):
    O = {o["id"]: o for o in O}
    R = {i: r for i, r in res.items() if i in O and r.get("s249")}
    lei = [i for i in O if i in res]
    pr = [i for i in R if R[i].get("produccion") is not None]
    ig = sum(abs(R[i]["produccion"] - R[i]["s249"]["hoy"]["mw"]) <= 2e-3 for i in pr)
    print(f"objetivos {len(O)}, bajados {len(lei)}, medidos {len(R)}; control {ig} de {len(pr)}")
    if len(lei) < .95 * len(O) or not pr or ig < .99 * len(pr):
        print("DETENIDO")
        return None

    def bien(i, g, b):
        x, o = R[i][g][b], O[i]
        return x["npix"] == o["mirova_npix"] and abs(x["l_hot"] / o["mirova_l_hot"] - 1) <= 2e-3

    def comp(nom, ids, a, b):
        g, p = [i for i in ids if bien(i, *b) and not bien(i, *a)], [i for i in ids if bien(i, *a) and not bien(i, *b)]
        perd = [i for i in ids if O[i]["mirova_mw"] >= 1 and R[i][a[0]][a[1]]["mw"] > 0 and R[i][b[0]][b[1]]["mw"] <= 0]
        print(f"  {nom}: {len(ids)}; aciertan {a[1]} {sum(bien(i, *a) for i in ids)} y {b[1]} {sum(bien(i, *b) for i in ids)}; gana {len(g)}, pierde {len(p)}, p {signos(len(g), len(p)):.2g}")
        for t, L in (("gana", g), ("pierde", p)):
            for i in L[:40]:
                o = O[i]
                print("     ", t, i, o["volcan"], o["hora_utc"], "MIROVA", o["mirova_npix"], round(o["mirova_mw"], 3), o["dist_km"], a[1], R[i][a[0]][a[1]]["npix"], R[i][a[0]][a[1]]["mw"], b[1], R[i][b[0]][b[1]]["npix"], R[i][b[0]][b[1]]["mw"])
        return len(g), len(p), len(perd)
    a, b = ("s249", "techo_dia"), ("s249", "tres")
    todo = list(R)
    g, p, perd = comp("caja 14 x 14, decide", todo, a, b)
    sg, sp, _ = comp("sin Chillan", [i for i in todo if O[i]["volcan"] != "NevadosDeChillan"], a, b)
    for v in sorted({o["volcan"] for o in O.values()}):
        comp(v, [i for i in todo if O[i]["volcan"] == v], a, b)
    comp("2024 y 2025", [i for i in todo if O[i]["hora_utc"] >= "2024"], a, b)
    v = "NO CUMPLE" if perd or p > g else "SIN DATO" if g + p < 6 else "CUMPLE" if signos(g, p) < .05 and sg >= sp else "NO CUMPLE"
    print("  VEREDICTO caja 14 x 14:", v)
    comp("informa: Copahue, de 14 x 14 a 7 km", [i for i in todo if O[i]["volcan"] == "Copahue"], b, ("s250", "cajas"))
    return v


if __name__ == "__main__":
    res = {}
    for f in sorted(Path(sys.argv[1]).rglob("res_*.json")):
        res.update({int(k): v for k, v in json.loads(f.read_text(encoding="utf-8")).items()})
    evaluar(json.loads((A / "objetivos.json").read_text(encoding="utf-8")), res)
