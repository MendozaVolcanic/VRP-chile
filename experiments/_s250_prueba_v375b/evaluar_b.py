"""Aplica PREREGISTRO.md. Uso: python evaluar_b.py CARPETA_CON_RES [--objetivos F]. Escrito antes de bajar un gránulo y antes de leer la prueba de S249."""
import argparse
import json
import sys
from pathlib import Path

A = Path(__file__).resolve().parent
sys.path.insert(0, str(A.parent / "_s249_prueba_v375"))
from evaluar import calza, cota, signos  # noqa: E402

TOPE = 0.01
CANDIDATOS = ("Chaiten", "Copahue")


def evaluar(O, res):
    O = {o["id"]: o for o in O}
    R = {i: r for i, r in res.items() if i in O and r.get("brazos")}
    leidas = [i for i in O if i in res]
    print(f"objetivos {len(O)}, bajados {len(leidas)}, medidos {len(R)}")
    pr = [i for i in R if R[i].get("produccion") is not None]
    ig = sum(abs(R[i]["produccion"] - R[i]["brazos"]["hoy"]["mw"]) <= 2e-3 for i in pr)
    print(f"CONTROL hoy = produccion: {ig} de {len(pr)}")
    if len(leidas) < 0.95 * len(O) or not pr or ig < 0.99 * len(pr):
        print("DETENIDO: no se lee nada mas")
        return None
    mw = lambda i, b: R[i]["brazos"][b]["mw"]  # noqa: E731
    M = lambda i: O[i]["mirova_mw"]  # noqa: E731
    dist = lambda i, b: abs(R[i]["brazos"][b].get("dmax", -9) - (O[i].get("dist_km") or 0)) <= 0.011  # noqa: E731

    def bien(i, b):
        return calza(mw(i, b), M(i)) if M(i) > 0 else mw(i, b) <= 0

    def sel(f):
        return [i for i in R if f(O[i]) and not O[i].get("mirova_sin_375")]

    def comparar(nom, ids, a, b):
        g, p = [i for i in ids if bien(i, b) and not bien(i, a)], [i for i in ids if bien(i, a) and not bien(i, b)]
        cal = [i for i in ids if M(i) > 0]
        perd = [i for i in cal if M(i) >= 1 and mw(i, a) > 0 and mw(i, b) <= 0]
        nue = [i for i in ids if M(i) == 0 and mw(i, b) > 0 and mw(i, a) <= 0]
        en = [sum(M(i) == 0 and mw(i, x) > 0 for i in ids) for x in (a, b)]
        print(f"  {nom}: con calor {len(cal)}, dan la cifra {a} {sum(bien(i, a) for i in cal)} y {b} {sum(bien(i, b) for i in cal)} (con distancia {sum(bien(i, a) and dist(i, a) for i in cal)} y "
              f"{sum(bien(i, b) and dist(i, b) for i in cal)}); quietas {len(ids) - len(cal)}, encendidas {en[0]} y {en[1]}; gana {len(g)}, pierde {len(p)}, p {signos(len(g), len(p)):.2g}; de 1 MW o mas perdidas {len(perd)}")
        for t, L in (("gana", g), ("pierde", p), ("PERDIDA", perd), ("NUEVA", nue)):
            for i in L[:25]:
                print("     ", t, i, O[i]["volcan"], O[i]["hora_utc"], O[i]["sensor"][6:], O[i]["luz"], "MIROVA", M(i), O[i].get("dist_km"), a, mw(i, a), b, mw(i, b), R[i]["brazos"][b].get("dmax"))
        return len(g), len(p), len(perd), len(nue), en

    def veredicto(nom, r, quietas_ok, minimo):
        g, p, perd, _, en = r
        if perd or en[1] > en[0] or p > g or quietas_ok is False:
            v = "NO CUMPLE"
        elif g + p < minimo or quietas_ok is None:
            v = "SIN DATO"
        else:
            v = "CUMPLE" if (p == 0 and g >= minimo) or signos(g, p) < 0.05 else "NO CUMPLE"
        print(f"  VEREDICTO {nom}: {v}")
        return v

    def cota_noches(vs, a, b):
        z = sel(lambda o: o["estrato"] == "quieta" and o["luz"] == "noche" and o["volcan"] in vs)
        k = sum(mw(i, b) > 0 and mw(i, a) <= 0 for i in z)
        c = cota(k, len(z))
        print(f"  noches quietas {', '.join(vs)}: {len(z)}, nuevas {k}, cota 95 % {100 * c:.2f} %")
        return True if c < TOPE else (None if k == 0 else False)
    V = {}
    dia = sel(lambda o: o["grupo"] == "A" and o["luz"] == "dia")
    print("== PISO DE DIA 0,04 (todas las diurnas; cajas propias puestas)")
    comparar("solo, sin las cajas", dia, "tres", "piso")
    V["piso"] = veredicto("piso", comparar("decide", dia, "cajas", "todo"), True, 4)
    comparar("fuera de Chillan", [i for i in dia if O[i]["volcan"] != "NevadosDeChillan"], "cajas", "todo")
    comparar("informa: 0,04 solo en la caja sensible", dia, "todo", "piso_cerca")
    print("== CAJA DE 7 KM EN CHAITEN Y COPAHUE (noche y dia; piso puesto)")
    A2 = lambda vs, g="A": sel(lambda o: o["grupo"] == g and o["volcan"] in vs)  # noqa: E731
    for v in CANDIDATOS:
        comparar(v, A2((v,)), "piso", "todo")
    V["caja 7 km"] = veredicto("caja 7 km", comparar("decide, los dos juntos", A2(CANDIDATOS), "piso", "todo"), cota_noches(CANDIDATOS, "piso", "todo"), 3)
    print("== CAJA DE CORDON CAULLE")
    C = ("PuyehueCordonCaulle",)
    V["caja Caulle"] = veredicto("caja Caulle", comparar("decide", A2(C), "piso", "todo"), cota_noches(C, "piso", "todo"), 6)
    print("== TODO JUNTO contra lo de hoy, informa")
    comparar("dia", dia, "hoy", "todo")
    comparar("tres volcanes de noche", [i for i in A2(CANDIDATOS + C) if O[i]["luz"] == "noche"], "hoy", "todo")
    print("== 2024 Y 2025, contra el archivo (decide solo sobre esa historia)")
    V["caja Caulle 2024-2025"] = veredicto("caja Caulle 2024-2025", comparar("Caulle", A2(C, "B"), "piso", "todo"), True, 3)
    V["caja 7 km 2024-2025"] = veredicto("caja 7 km 2024-2025", comparar("Chaiten y Copahue", A2(CANDIDATOS, "B"), "piso", "todo"), True, 3)
    print("RESUMEN", V)
    return V


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("carpeta")
    ap.add_argument("--objetivos", default=str(A / "objetivos.json"))
    a = ap.parse_args()
    res = {}
    for f in sorted(Path(a.carpeta).rglob("res_*.json")):
        res.update({int(k): v for k, v in json.loads(f.read_text(encoding="utf-8")).items()})
    evaluar(json.loads(Path(a.objetivos).read_text(encoding="utf-8")), res)
