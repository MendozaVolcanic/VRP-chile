"""Aplica PREREGISTRO.md. Uso: python evaluar.py CARPETA_CON_RES. Escrito antes de tener resultados."""
import json
import math
import sys
from pathlib import Path

A = Path(__file__).resolve().parent
O = {o["id"]: o for o in json.loads((A / "objetivos.json").read_text(encoding="utf-8"))}
YA = set(json.loads((A / "ya_vistas.json").read_text()))
PESO = {("dia", "VIIRS375"): (46, 3012), ("dia", "VIIRS750"): (31, 3154), ("noche", "VIIRS375"): (740, 5377), ("noche", "VIIRS750"): (518, 7658)}   # tamaño real de cero_cerca y cero_lejos
R = {}
for p in Path(sys.argv[1]).rglob("res_*.json"):
    R.update({int(k): v for k, v in json.loads(p.read_text(encoding="utf-8")).items()})
print("medidas", len(R), "de", len(O))
ig = [abs(R[i]["metros"]["mw"] - O[i]["nuestro_mw"]) <= 0.01 * max(O[i]["nuestro_mw"], 0.1) for i in R]
print(f"CONTROL metros = publicado: {sum(ig)} de {len(ig)} ({sum(ig) / len(ig):.3f})")
if sum(ig) < 0.95 * len(ig):
    sys.exit("control fallado: no se lee nada más")


def signos(g, p):
    n = g + p
    return min(1.0, 2 * sum(math.comb(n, k) for k in range(min(g, p) + 1)) / 2 ** n) if n else 1.0


def grupo(ids, luz, banda):
    S = [i for i in ids if O[i]["luz"] == luz and O[i]["banda"] == banda]
    al = [i for i in S if O[i]["mirova_mw"] > 0]
    ok = {b: {i for i in al if abs(R[i][b]["mw"] - O[i]["mirova_mw"]) <= max(0.01 * O[i]["mirova_mw"], 0.01)} for b in ("metros", "grados", "inverso")}
    g, p = len(ok["grados"] - ok["metros"]), len(ok["metros"] - ok["grados"])
    f = {b: len(x) / len(al) for b, x in ok.items()}
    ve = {b: {i for i in al if O[i]["mirova_mw"] >= 1 and R[i][b]["mw"] > 0 and R[i][b]["clase"] == "summit"} for b in ok}
    mas = {}
    for b in ok:
        t = 0
        for e, N in (("de_mas", None), ("cero_cerca", PESO[luz, banda][0]), ("cero_lejos", PESO[luz, banda][1])):
            T = [i for i in S if O[i]["estrato"] == e]
            k = sum(R[i][b]["mw"] > 0 and R[i][b]["clase"] == "summit" for i in T)
            t += k * ((N / len(T)) if N and T else 1)
        mas[b] = round(t, 1)
    c1, c2, c3, c4 = f["grados"] - f["metros"] >= 0.10 and signos(g, p) < 0.01, len(ve["grados"]) >= len(ve["metros"]), mas["grados"] <= mas["metros"], f["grados"] > f["inverso"]
    print(f"{luz} {banda}: alertas {len(al)}, calzan {({b: round(x, 3) for b, x in f.items()})} gana {g} pierde {p} p {signos(g, p):.2g} | >=1 MW vistas {({b: len(x) for b, x in ve.items()})}"
          f" | de más (con peso) {mas} | 1 {c1} 2 {c2} 3 {c3} 4 {c4}")
    for i in sorted(ve["metros"] - ve["grados"]):
        print("   SE PIERDE", O[i]["volcan"], O[i]["hora_utc"], O[i]["sensor"], O[i]["mirova_mw"], R[i])
    return c1, c2 and c3 and c4


for nom, ids in (("DECIDE, sin las ya vistas", [i for i in R if i not in YA]), ("INFORMA, todas", list(R))):
    print("==", nom)
    G = [grupo(ids, luz, b) for luz in ("dia", "noche") for b in ("VIIRS375", "VIIRS750")]
    print("VEREDICTO:", "CUMPLE" if all(x[1] for x in G) and sum(x[0] for x in G) >= 3 else "NO CUMPLE")
