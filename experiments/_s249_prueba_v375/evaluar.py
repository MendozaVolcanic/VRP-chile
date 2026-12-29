"""Aplica PREREGISTRO.md. Uso: python evaluar.py CARPETA_CON_RES [--objetivos F] [--poblacion F]. Escrito antes de bajar un gránulo."""
import argparse
import json
import math
from pathlib import Path

A = Path(__file__).resolve().parent
CENTRO = {"NevadosDeChillan", "Lascar", "Lastarria", "Copahue", "Isluga", "Villarrica", "PlanchonPeteroa", "Llaima"}
MIN_DISCORDANTES = {"techo": 3, "caja": 6, "dia": 6}
TOPE_NUEVAS = 0.01     # cota superior del 95 % para las quietas que se encienden de nuevo


def calza(x, m):
    return abs(x - m) <= max(0.01 * m, 0.0101)


def signos(g, p):
    n = g + p
    return min(1.0, 2 * sum(math.comb(n, k) for k in range(min(g, p) + 1)) / 2 ** n) if n else 1.0


def cota(k, n):
    """Cota superior binomial exacta de una cola, 95 %."""
    if n == 0:
        return 1.0
    a, b = 0.0, 1.0
    for _ in range(60):
        q = (a + b) / 2
        if sum(math.comb(n, j) * q ** j * (1 - q) ** (n - j) for j in range(k + 1)) > 0.05:
            a = q
        else:
            b = q
    return b


class Banco:
    def __init__(self, objetivos, res, pob):
        self.O = {o["id"]: o for o in objetivos}
        self.R = {i: r for i, r in res.items() if i in self.O and r.get("brazos")}
        self.sin_medir = [i for i in self.O if i in res and not res[i].get("brazos")]
        self.leidas, self.pob = {i for i in self.O if i in res}, pob

    def mw(self, i, b):
        return self.R[i]["brazos"][b]["mw"]

    def ids(self, f):
        return [i for i in self.R if f(self.O[i], self.R[i])]

    def pesos(self, l):
        n = len(self.ids(lambda o, r: o["grupo"] == "A" and o["estrato"] == "quieta" and o["luz"] == l and "SNPP" not in o["sensor"]))
        return n, (self.pob["quietas_total"][f"NOAA {l}"] / n if n else 0)

    def comparar(self, nom, ids, a, b):
        """a es la referencia y b el candidato."""
        c = [i for i in ids if self.O[i]["mirova_mw"] > 0]
        M = lambda i: self.O[i]["mirova_mw"]  # noqa: E731
        ka, kb = {i for i in c if calza(self.mw(i, a), M(i))}, {i for i in c if calza(self.mw(i, b), M(i))}
        g, p = kb - ka, ka - kb
        perd = [i for i in c if M(i) >= 1 and self.mw(i, a) > 0 and self.mw(i, b) <= 0]
        print(f"  {nom}: con calor {len(c)}, calzan {a} {len(ka)} y {b} {len(kb)}, gana {len(g)}, pierde {len(p)}, p {signos(len(g), len(p)):.2g}; de 1 MW o más perdidas {len(perd)}")
        for i in sorted(p)[:15] + perd:
            print("     en contra:", i, self.O[i]["volcan"], self.O[i]["hora_utc"], self.O[i]["sensor"], self.O[i]["luz"], "MIROVA", M(i), a, self.mw(i, a), b, self.mw(i, b))
        return len(g), len(p), len(perd)

    def quietas(self, a, b, luces=("noche", "dia")):
        """bien, mal o corta (ninguna nueva, pero muy pocas pasadas para acotar)."""
        estado, tot_a, tot_b = "bien", 0.0, 0.0
        for l in luces:
            ids = self.ids(lambda o, r: o["grupo"] == "A" and o["estrato"] == "quieta" and o["luz"] == l and "SNPP" not in o["sensor"])
            n, w = self.pesos(l)
            ea, eb = {i for i in ids if self.mw(i, a) > 0}, {i for i in ids if self.mw(i, b) > 0}
            nue = eb - ea
            tot_a, tot_b = tot_a + w * len(ea), tot_b + w * len(eb)
            if cota(len(nue), n) >= TOPE_NUEVAS:
                estado = "corta" if not nue and estado != "mal" else "mal"
            print(f"  quietas de {l}: {n}, encendidas {a} {len(ea)} y {b} {len(eb)}, nuevas {len(nue)} (cota 95 % {100 * cota(len(nue), n):.2f} %), apagadas {len(ea - eb)}", [(i, self.O[i]["volcan"], self.O[i]["hora_utc"], self.mw(i, b)) for i in sorted(nue)])
        print(f"  llevadas al total de pasadas quietas: {a} {tot_a:.0f}, {b} {tot_b:.0f}")
        return estado if tot_b <= tot_a else "mal"

    def veredicto(self, regla, g, p, perd, quietas, alfa=0.05, extra=True):
        if perd or quietas == "mal" or p > g:
            v = "NO CUMPLE"
        elif g + p < MIN_DISCORDANTES.get(regla, 6) or quietas == "corta":
            v = "SIN DATO"
        elif regla == "techo":
            v = "CUMPLE" if p == 0 and g >= 3 else ("CUMPLE" if signos(g, p) < alfa else "NO CUMPLE")
        else:
            v = "CUMPLE" if signos(g, p) < alfa and extra else "NO CUMPLE"
        print(f"  VEREDICTO {regla}: {v}")
        return v


def evaluar(B):
    n = len(B.O)
    print(f"medidas {len(B.R)} de {n}; el volcán no quedó en la franja o sin dato: {len(B.sin_medir)}; sin bajar: {n - len(B.leidas)}")
    pr = [i for i in B.R if B.R[i].get("produccion") is not None]
    ig = sum(abs(B.R[i]["produccion"] - B.mw(i, "hoy")) <= 2e-3 for i in pr)
    print(f"CONTROL hoy = producción: {ig} de {len(pr)}")
    for g in ("A", "B"):
        q = [i for i in B.O if B.O[i]["grupo"] == g]
        if q and len([i for i in q if i in B.leidas]) < 0.95 * len(q):
            print(f"DETENIDO: el grupo {g} tiene menos de 95 % bajado. No se lee nada más.")
            return None
    if not pr or ig < 0.99 * len(pr):
        print("DETENIDO: el control falla. No se lee nada más.")
        return None
    noaa = lambda o: o["grupo"] == "A" and "SNPP" not in o["sensor"]  # noqa: E731
    V = {}
    print("== TECHO (NOAA, pasadas con muestra saturada; las otras dos reglas puestas)")
    S = B.ids(lambda o, r: noaa(o) and r["n_sat"] > 0)
    B.comparar("sola", S, "hoy", "techo")
    V["techo"] = B.veredicto("techo", *B.comparar("con las otras", S, "caja_dia", "tres"), B.quietas("caja_dia", "tres"))
    print("== CAJA (NOAA, noche, ocho volcanes con la caja al centro)")
    S = B.ids(lambda o, r: noaa(o) and o["luz"] == "noche" and o["volcan"] in CENTRO)
    B.comparar("sola", S, "hoy", "caja")
    r = B.comparar("con las otras", S, "techo_dia", "tres")
    g, p, _ = B.comparar("sin Chillán", [i for i in S if B.O[i]["volcan"] != "NevadosDeChillan"], "techo_dia", "tres")
    V["caja"] = B.veredicto("caja", *r, B.quietas("techo_dia", "tres"), extra=g >= p)
    print("== DÍA (NOAA, de día, todos los volcanes)")
    S = B.ids(lambda o, r: noaa(o) and o["luz"] == "dia")
    B.comparar("sola", S, "hoy", "dia")
    r = B.comparar("con las otras", S, "techo_caja", "tres")
    F = [i for i in S if B.O[i]["volcan"] != "NevadosDeChillan"]
    g, p, _ = B.comparar("fuera de Chillán", F, "techo_caja", "tres")
    B.comparar("fuera de Chillán, a más de 5 km", [i for i in F if (B.O[i].get("dist_km") or 0) > 5], "techo_caja", "tres")
    qd = B.quietas("techo_caja", "tres", ("dia",))
    n, w = B.pesos("dia")
    Z = B.ids(lambda o, r: noaa(o) and o["luz"] == "dia" and o["estrato"] == "quieta")
    ap, en = sum(B.mw(i, "techo_caja") > 0 >= B.mw(i, "tres") for i in Z), sum(B.mw(i, "tres") > 0 >= B.mw(i, "techo_caja") for i in Z)
    print(f"  aciertos contando también las quietas: gana {r[0] + ap}, pierde {r[1] + en}")
    V["dia"] = B.veredicto("dia", r[0] + ap, r[1] + en, r[2], qd, extra=g >= p)
    print("== LAS TRES JUNTAS (NOAA, noche y día)")
    S = B.ids(lambda o, r: noaa(o))
    r = B.comparar("todas", S, "hoy", "tres")
    for l in ("noche", "dia"):
        B.comparar(l, [i for i in S if B.O[i]["luz"] == l], "hoy", "tres")
    for a, b in ((0, 40), (40, 55), (55, 90)):
        B.comparar(f"mira {a} a {b}", [i for i in S if a <= B.R[i]["z"] < b], "hoy", "tres")
    V["tres"] = B.veredicto("tres", *r, B.quietas("hoy", "tres"), alfa=0.01)
    print("== SE INFORMA, NO DECIDE")
    for v in ("PuyehueCordonCaulle", "Chaiten"):
        S = B.ids(lambda o, r: noaa(o) and o["volcan"] == v and o["luz"] == "noche")
        B.comparar(v + ", caja candidata", S, "tres", "tres_informa")
        z = [i for i in S if B.O[i]["mirova_mw"] == 0]
        print("     quietas", len(z), "encendidas tres", sum(B.mw(i, "tres") > 0 for i in z), "candidata", sum(B.mw(i, "tres_informa") > 0 for i in z))
    B.comparar("Suomi NPP", B.ids(lambda o, r: o["grupo"] == "A" and "SNPP" in o["sensor"]), "hoy", "tres")
    print("  sin 375 de MIROVA en toda la pasada:", len(B.ids(lambda o, r: bool(o.get("mirova_sin_375")))))
    C = B.ids(lambda o, r: o["grupo"] == "B" and o["mirova_mw"] > 0)
    if C:
        print("== 2024 Y 2025 (contra el archivo de MIROVA; decide sólo sobre esa historia)")
        N = [i for i in C if "NOAA20" in B.O[i]["sensor"]]
        S = [i for i in N if B.R[i]["n_sat"] > 0]
        V["techo 2024-2025"] = B.veredicto("techo", *B.comparar("techo, saturadas NOAA-20", S, "caja_dia", "tres"), "bien")
        S = [i for i in N if B.O[i]["luz"] == "noche" and B.O[i]["volcan"] in CENTRO]
        V["caja 2024-2025"] = B.veredicto("caja", *B.comparar("caja, NOAA-20 de noche", S, "techo_dia", "tres"), "bien")
        for b in ("hoy", "tres"):
            k = sum(B.R[i]["brazos"][b]["npix"] == B.O[i]["mirova_npix"] for i in S)
            h = sum(abs(B.R[i]["brazos"][b]["l_hot"] / B.O[i]["mirova_l_hot"] - 1) < 1e-3 for i in S)
            print(f"     {b}: mismo número de celdas {k} y misma radiancia caliente {h} de {len(S)}")
        for i in C:
            if B.R[i]["n_sat"]:
                b, o = B.R[i]["brazos"], B.O[i]
                print("     saturada", o["volcan"], o["hora_utc"], o["sensor"], "celdas", o["mirova_npix"], b["caja_dia"]["npix"], b["tres"]["npix"], "L MIROVA", round(o["mirova_l_hot"], 3), "con 4,65933", round(b["caja_dia"]["l_hot"], 3), "con 4,54325", round(b["tres"]["l_hot"], 3))
        z = B.ids(lambda o, r: o["grupo"] == "B" and o["estrato"] == "sin_fila")
        print("  NOAA-20 de noche sin fila en el archivo:", len(z), "encendidas hoy", sum(B.mw(i, "hoy") > 0 for i in z), "tres", sum(B.mw(i, "tres") > 0 for i in z))
        B.comparar("Caulle y Chaitén, NOAA-20", [i for i in N if B.O[i]["volcan"] not in CENTRO], "tres", "tres_informa")
        B.comparar("Suomi NPP", [i for i in C if "SNPP" in B.O[i]["sensor"]], "hoy", "tres")
    print("RESUMEN", V)
    return V


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("carpeta")
    ap.add_argument("--objetivos", default=str(A / "objetivos.json"))
    ap.add_argument("--poblacion", default=str(A / "poblacion.json"))
    a = ap.parse_args()
    res = {}
    for f in sorted(Path(a.carpeta).rglob("res_*.json")):
        res.update({int(k): v for k, v in json.loads(f.read_text(encoding="utf-8")).items()})
    evaluar(Banco(json.loads(Path(a.objetivos).read_text(encoding="utf-8")), res, json.loads(Path(a.poblacion).read_text(encoding="utf-8"))))
