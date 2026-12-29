"""Aplica PREREGISTRO.md. Uso: python evaluar.py CARPETA_CON_RES [--objetivos F] [--poblacion F]. Escrito antes de bajar un gránulo.
Brazos (reglas.py): banda a (hoy, 31 en todo), h (NTI con la 32, temperatura aparente con la 31) o p (32 en todo, el paper) y lado de la caja 5, 7 o 9; "c" es la caja candidata del volcán."""
import argparse
import json
import math
from pathlib import Path

A = Path(__file__).resolve().parent
CAJA7 = ("Chaiten", "Copahue")
ONCE = ("Chaiten", "Copahue", "Isluga", "Lascar", "Lastarria", "Llaima", "NevadosDeChillan", "PlanchonPeteroa", "PuyehueCordonCaulle", "Tupungatito", "Villarrica")
TOPE_NUEVAS = 0.01     # cota superior del 95 % para las quietas que se encienden de nuevo
MIN_DISC = 6           # discordantes mínimos para decidir una variante de la banda 32
VENTAJA = 2            # aciertos netos que la híbrida tiene que sacarle a la del paper para quedarse
NOMBRE = {"h": "híbrida (NTI 32, temperatura 31)", "p": "del paper (32 en todo)", "a": "de hoy (31)"}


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
        self.leidas, self.pob, self.res = {i for i in self.O if i in res}, pob, res

    def b(self, i, brazo):
        """El brazo de una pasada. "hc" es la banda h con la caja candidata del volcán; un brazo que reglas.py no calculó (sr_, n_) es igual al normal."""
        x, c = self.R[i]["brazos"], "7" if self.O[i]["volcan"] in CAJA7 else "5"
        k = brazo.replace("c", c) if brazo[-1] == "c" else brazo
        if k not in x and k[:3] in ("sr_", "n_a", "n_h", "n_p"):
            k = k[-1] + ("5" if k[-1] == "a" else c)
        return x[k]

    def mw(self, i, brazo):
        return self.b(i, brazo)["mw"]

    def ids(self, f):
        return [i for i in self.R if f(self.O[i], self.R[i])]

    def acierta(self, i, brazo, por_celda=False):
        """Tabla de 2026: la cifra. Archivo: la misma máscara (número de celdas y radiancia caliente a 0,2 %); para la caja, número de celdas y la misma celda más caliente."""
        o, x = self.O[i], self.b(i, brazo)
        if "mirova_npix" not in o:
            return calza(x["mw"], o["mirova_mw"])
        if x["npix"] != o["mirova_npix"]:
            return False
        if por_celda and o.get("dx") is not None:
            return x["celda"] == [25 - round(o["dy"]), 25 + round(o["dx"])]
        return abs(x["l_hot"] / o["mirova_l_hot"] - 1) < 0.002

    def comparar(self, nom, ids, a, b, por_celda=False, mudo=False):
        """a es la referencia y b el candidato. Devuelve (gana, pierde, alertas de 1 MW o más que se veían y dejan de verse)."""
        c = [i for i in ids if self.O[i]["mirova_mw"] > 0]
        ka, kb = {i for i in c if self.acierta(i, a, por_celda)}, {i for i in c if self.acierta(i, b, por_celda)}
        g, p = kb - ka, ka - kb
        perd = [i for i in c if self.O[i]["mirova_mw"] >= 1 and self.mw(i, a) > 0 and self.mw(i, b) <= 0]
        if not mudo:
            print(f"  {nom}: con calor {len(c)}, aciertan {a} {len(ka)} y {b} {len(kb)}, gana {len(g)}, pierde {len(p)}, p {signos(len(g), len(p)):.2g}; de 1 MW o más perdidas {len(perd)}")
            for i in sorted(p)[:12] + perd:
                o = self.O[i]
                print("     en contra:", i, o["volcan"], o["hora_utc"], o["sensor"][6:], "MIROVA", round(o["mirova_mw"], 3), o.get("mirova_npix", ""), a, self.mw(i, a), self.b(i, a)["npix"], b, self.mw(i, b), self.b(i, b)["npix"])
        return len(g), len(p), len(perd)

    def quietas(self, nom, ids, a, b, peso=None):
        """Pasadas con MIROVA en 0. Devuelve (estado, nuevas): bien, mal o corta (ninguna nueva, pero muy pocas pasadas para acotar)."""
        ea, eb = {i for i in ids if self.mw(i, a) > 0}, {i for i in ids if self.mw(i, b) > 0}
        nue, n = sorted(eb - ea), len(ids)
        c = cota(len(nue), n)
        est = "mal" if len(eb) > len(ea) or (nue and c >= TOPE_NUEVAS) else "corta" if c >= TOPE_NUEVAS else "bien"
        tot = "" if not peso else f"; llevadas al total de {peso}: {a} {len(ea) * peso / max(n, 1):.0f}, {b} {len(eb) * peso / max(n, 1):.0f}"
        print(f"  {nom}: {n} quietas, encendidas {a} {len(ea)} y {b} {len(eb)}, nuevas {len(nue)} (cota 95 % {100 * c:.2f} %), apagadas {len(ea - eb)}{tot}",
              [(i, self.O[i]["volcan"], self.O[i]["hora_utc"], self.mw(i, b), self.b(i, b)["dmax"]) for i in nue])
        return est, len(nue)


def evaluar(B):
    n = len(B.O)
    print(f"medidas {len(B.R)} de {n}; el volcán no quedó en la franja o sin dato: {len(B.sin_medir)}; sin bajar: {n - len(B.leidas)}")
    pr = [i for i in B.R if B.R[i].get("produccion") is not None]
    ig = sum(abs(B.R[i]["produccion"] - B.mw(i, "a5")) <= 2e-3 for i in pr)
    print(f"CONTROL a5 (lo de hoy, en el recorte) = producción sobre el gránulo entero: {ig} de {len(pr)}")
    for g in ("A", "B"):
        q = [i for i in B.O if B.O[i]["grupo"] == g]
        if q and len([i for i in q if i in B.leidas]) < 0.95 * len(q):
            print(f"DETENIDO: el grupo {g} tiene menos de 95 % bajado. No se lee nada más.")
            return None
    if not pr or ig < 0.99 * len(pr):
        print("DETENIDO: el control falla. No se lee nada más.")
        return None
    V = {}
    calor = lambda o: o["estrato"] in ("calor", "archivo")  # noqa: E731
    terra = lambda o: "TERRA" in o["sensor"]  # noqa: E731
    anio = lambda o: int(o["hora_utc"][:4])  # noqa: E731
    quieta = lambda o: o["grupo"] == "A" and o["estrato"].startswith("quieta")  # noqa: E731

    print("== 1a. NTI CON LA BANDA 32, DE NOCHE: dos variantes (decide Terra de noche, 2022 a 2026; referencia ac, la banda de hoy con la caja candidata)")
    S = B.ids(lambda o, r: calor(o) and terra(o) and r["dia"] == 0)
    AQ = B.ids(lambda o, r: calor(o) and not terra(o) and r["dia"] == 0)
    QT = B.ids(lambda o, r: o["estrato"] == "quieta" and o["turno"] == "Tn" and r["dia"] == 0)
    QN = B.ids(lambda o, r: quieta(o) and r["dia"] == 0)
    for x in ("h", "p"):
        print(f" variante {x}, {NOMBRE[x]}")
        B.comparar("sola, contra lo de hoy", S, "a5", x + "5", mudo=True)
        g, p, perd = B.comparar("con la caja puesta", S, "ac", x + "c")
        for a in (2022, 2023, 2024, 2025, 2026):
            B.comparar(f"   año {a}", [i for i in S if anio(B.O[i]) == a], "ac", x + "c", mudo=True)
        g2, p2, _ = B.comparar("2024 a 2026", [i for i in S if anio(B.O[i]) >= 2024], "ac", x + "c", mudo=True)
        for a, b in ((0, 35), (35, 50), (50, 90)):
            B.comparar(f"   mira {a} a {b}", [i for i in S if a <= B.R[i]["z"] < b], "ac", x + "c", mudo=True)
        pa = B.comparar("Aqua de noche (informa; no puede perder una de 1 MW o más)", AQ, "ac", x + "c")[2]
        est, _ = B.quietas("noches quietas de Terra, la muestra al azar", QT, "ac", x + "c", B.pob["quietas_total"]["Tn"])
        B.quietas("noches quietas de Aqua, la muestra al azar (informa)", B.ids(lambda o, r: o["estrato"] == "quieta" and o["turno"] == "An" and r["dia"] == 0), "ac", x + "c")
        B.quietas("todas las noches quietas, también las que venían en el mismo gránulo (informa)", QN, "ac", x + "c")
        if perd or pa or est == "mal" or p > g or g2 < p2 or (g + p >= MIN_DISC and signos(g, p) >= 0.05):
            V[f"banda 32 de noche, {x}"] = "NO CUMPLE"
        elif g + p < MIN_DISC or est == "corta":
            V[f"banda 32 de noche, {x}"] = "SIN DATO"
        else:
            V[f"banda 32 de noche, {x}"] = "CUMPLE"
        print(f"  VEREDICTO banda 32 de noche, variante {x}:", V[f"banda 32 de noche, {x}"])
    gh, gp, _ = B.comparar("frente a frente: h contra p, Terra de noche", S, "pc", "hc")
    B.comparar("frente a frente: h contra p, Aqua de noche (informa)", AQ, "pc", "hc", mudo=True)
    B.quietas("frente a frente en las noches quietas (informa)", QN, "pc", "hc")
    cumple = [x for x in ("h", "p") if V[f"banda 32 de noche, {x}"] == "CUMPLE"]
    if len(cumple) == 2:
        X = "h" if gh - gp >= VENTAJA else "p"
    else:
        X = cumple[0] if cumple else None
    V["variante elegida"] = X
    print("  VARIANTE ELEGIDA:", "ninguna CUMPLE" if X is None else f"{X}, {NOMBRE[X]}" + ("" if len(cumple) < 2 else f" (la híbrida saca {gh - gp} aciertos netos; necesitaba {VENTAJA})"))
    W = X or "a"   # con qué banda se sigue: la elegida, o la de hoy si ninguna CUMPLE

    print(f"== 1b. LA BANDA 32 DE DÍA, variante {X or 'h y p (ninguna elegida: sólo informa)'} (sólo pide no dañar: si no CUMPLE, de día queda la banda 31)")
    S = B.ids(lambda o, r: calor(o) and r["dia"] == 1 and r["sunglint"] >= 12)
    q = B.ids(lambda o, r: o["estrato"] == "quieta" and o["turno"][1] == "d" and r["dia"] == 1 and r["sunglint"] >= 12)
    for x in ([X] if X else ["h", "p"]):
        g, p, perd = B.comparar(f"alertas de día, variante {x}", S, "ac", x + "c")
        for nom, f in (("Terra", terra), ("Aqua", lambda o: not terra(o))):
            B.comparar(f"   {nom}", [i for i in S if f(B.O[i])], "ac", x + "c", mudo=True)
        est, nue = B.quietas("quietas de día, la muestra al azar", q, "ac", x + "c")
        ap = sum(B.mw(i, "ac") > 0 >= B.mw(i, x + "c") for i in q)
        print(f"  contando también las quietas: gana {g + ap}, pierde {p + nue}")
        if X:
            V["banda 32 de día"] = "NO CUMPLE" if perd or est == "mal" or p + nue > g + ap else "SIN DATO" if g + p + ap + nue == 0 else "CUMPLE"
            print("  VEREDICTO banda 32 de día:", V["banda 32 de día"])

    print(f"== 2. CAJA SENSIBLE, volcán por volcán (de noche, los dos satélites, escenas completas; con la banda {W})")
    otras = 0
    for v in ONCE:
        S = B.ids(lambda o, r: o["volcan"] == v and o["estrato"] in ("calor", "archivo", "caja_borde", "caja_dentro") and r["dia"] == 0)
        B.comparar(f"{v}, 7 x 7 sola contra lo de hoy", S, "a5", "a7", por_celda=True, mudo=True)
        g, p, perd = B.comparar(f"{v}, de 5 x 5 a 7 x 7", S, W + "5", W + "7", por_celda=True)
        borde = [i for i in S if B.O[i].get("dx") is not None and max(abs(round(B.O[i]["dx"])), abs(round(B.O[i]["dy"]))) >= 3]
        if borde:
            B.comparar(f"   {v}, las que MIROVA puso a 3 celdas o más", borde, W + "5", W + "7", por_celda=True)
        Q = B.ids(lambda o, r: o["volcan"] == v and quieta(o) and r["dia"] == 0)
        est, nue = B.quietas(f"   {v}, noches quietas", Q, W + "5", W + "7")
        B.quietas(f"   {v}, días quietos (informa)", B.ids(lambda o, r: o["volcan"] == v and quieta(o) and r["dia"] == 1 and r["sunglint"] >= 12), W + "5", W + "7")
        g9, p9, _ = B.comparar(f"   {v}, de 7 x 7 a 9 x 9 (informa)", S, W + "7", W + "9", por_celda=True)
        _, n9 = B.quietas(f"   {v}, noches quietas, de 7 x 7 a 9 x 9 (informa)", Q, W + "7", W + "9")
        minimo = 3 if v in CAJA7 else 5   # fuera de los dos candidatos se pide más: son nueve volcanes mirados sin hipótesis previa
        if perd or nue or p > g or (p and signos(g, p) >= 0.05):
            x = "NO CUMPLE"
        elif g < minimo or est == "corta":
            x = "SIN DATO" if g + p < minimo or est == "corta" else "NO CUMPLE"
        else:
            x = "CUMPLE"
        V[f"caja 7x7 {v}"] = x
        otras += nue if v not in CAJA7 else 0
        print(f"  VEREDICTO caja 7 x 7 en {v}: {x}" + ("" if v in CAJA7 else " (no era candidato: si CUMPLE, se propone aparte)")
              + (f" | la de 9 x 9 gana {g9} y no pierde ni enciende: se propone aparte" if g9 >= 3 and not p9 and not n9 else ""))
    print(f"  fuera de Chaitén y Copahue, noches quietas que la caja de 7 x 7 enciende de nuevo: {otras}")

    print("== 3. SIN EL CORTE POR REFLEJO SOLAR (informa, no decide)")
    G = B.ids(lambda o, r: r["dia"] == 1 and r["sunglint"] < 12 and o["grupo"] in ("A", "B"))
    for nom, f in (("Terra", terra), ("Aqua", lambda o: not terra(o))):
        c = [i for i in G if f(B.O[i]) and B.O[i]["mirova_mw"] > 0]
        z = [i for i in G if f(B.O[i]) and B.O[i]["mirova_mw"] == 0 and B.O[i]["estrato"] != "sin_fila"]
        for b in ("sr_a", "sr_" + W):
            enc = [i for i in z if B.mw(i, b) > 0]
            print(f"  {nom}, {b}: MIROVA alertó en {len(c)}; aparecen {sum(B.mw(i, b) > 0 for i in c)}; aciertan {sum(B.acierta(i, b) for i in c)} | MIROVA en 0: {len(z)}; se encienden {len(enc)}, de ellas a 5 km o menos del centro {sum(B.b(i, b)['dmax'] <= 5 for i in enc)}")
        for i in c:
            o = B.O[i]
            print("     ", o["volcan"], o["hora_utc"], "reflejo", B.R[i]["sunglint"], "MIROVA", round(o["mirova_mw"], 2), "a", o.get("dist_km"), "km | sin corte, banda de hoy", B.mw(i, "sr_a"), "banda", W, B.mw(i, "sr_" + W), "a", B.b(i, "sr_" + W)["dmax"])
        for i in [i for i in z if B.mw(i, "sr_" + W) > 0 or B.mw(i, "sr_a") > 0]:
            o = B.O[i]
            print("      encendida con MIROVA en 0:", o["volcan"], o["hora_utc"], "reflejo", B.R[i]["sunglint"], "sin corte, banda de hoy", B.mw(i, "sr_a"), "banda", W, B.mw(i, "sr_" + W), "a", B.b(i, "sr_" + W)["dmax"], "km")

    print("== 4. 2024 Y 2025 CONTRA EL ARCHIVO DE MIROVA (decide sólo si la banda 32 se aplica a esa historia)")
    H = B.ids(lambda o, r: o["estrato"] == "archivo" and anio(o) >= 2024)
    for nom, S in (("Terra de noche", [i for i in H if terra(B.O[i]) and B.R[i]["dia"] == 0]), ("Aqua de noche", [i for i in H if not terra(B.O[i]) and B.R[i]["dia"] == 0]), ("de día", [i for i in H if B.R[i]["dia"] == 1])):
        for b in ("a5", "hc", "pc"):
            k = [i for i in S if B.acierta(i, b)]
            f = sum(abs(B.b(i, b)["l_bk"] / B.O[i]["mirova_l_bk"] - 1) < 0.005 for i in k if B.O[i]["mirova_l_bk"] > 0)
            print(f"  {nom}, {b}: misma máscara {len(k)} de {len(S)}; de ésas, mismo fondo a 0,5 % {f}; cifra a 1 % {sum(calza(B.mw(i, b), B.O[i]['mirova_mw']) for i in S)}; vistas {sum(B.mw(i, b) > 0 for i in S)}")
    S = [i for i in H if terra(B.O[i]) and B.R[i]["dia"] == 0]
    for x in ("h", "p"):
        g, p, perd = B.comparar(f"variante {x}, Terra de noche de 2024 y 2025", S, "ac", x + "c")
        V[f"banda 32 en 2024-2025, {x}"] = "NO CUMPLE" if perd or p >= g > 0 or p > g else "SIN DATO" if g + p < 3 else "CUMPLE"
        print(f"  VEREDICTO banda 32 en 2024 y 2025, variante {x}:", V[f"banda 32 en 2024-2025, {x}"])
    z = B.ids(lambda o, r: o["estrato"] == "sin_fila")
    print(f"  noches de Terra de 2025 sin fila en el archivo: {len(z)}; encendidas a5 {sum(B.mw(i, 'a5') > 0 for i in z)}, hc {sum(B.mw(i, 'hc') > 0 for i in z)}, pc {sum(B.mw(i, 'pc') > 0 for i in z)}")

    print("== 5. SE INFORMA, NO DECIDE")
    for i in B.ids(lambda o, r: o["estrato"] == "costura"):
        o, u = B.O[i], B.res[i].get("unidos")
        print("  costura", o["volcan"], o["hora_utc"], "MIROVA", o["mirova_mw"], "a", o.get("dist_km"), "km | un solo gránulo: sin dato", B.R[i]["sin_dato"], "a5", B.mw(i, "a5"), W + "c", B.mw(i, W + "c"),
              "| los dos unidos:", "sin medir" if not u or not u.get("brazos") else ("sin dato", u["sin_dato"], "a5", u["brazos"]["a5"], W + "5", u["brazos"][W + "5"]))
    D = B.ids(lambda o, r: r["dia"] == 1 and r["sunglint"] >= 12 and (o["mirova_mw"] > 0 or o["estrato"] == "marca"))
    tabla = {}
    for i in D:
        o, m = B.O[i], B.res[i].get("marca") or {}
        if o["mirova_mw"] > 0:
            de_dia, de_noche = any(B.acierta(i, b) for b in ("a5", "hc", "pc")), any(B.acierta(i, b) for b in ("n_a", "n_h", "n_p"))
            rama = "día" if de_dia else "noche" if de_noche else "ninguna"
        else:
            rama = "calló y de noche alertaría" if B.mw(i, "n_a") > 0 else "calló"
        k = (rama, str(m.get("daynight")), str(m.get("catalogo")))
        tabla[k] = tabla.get(k, 0) + 1
        if rama == "noche" or (o["estrato"] == "marca" and o["mirova_mw"] > 0):
            print("  de día,", o["volcan"], o["hora_utc"], o["sensor"][6:], "cenit del Sol", B.R[i]["cenit_sol"], "MIROVA", round(o["mirova_mw"], 2), "| umbral de día", B.mw(i, "a5"), "de noche", B.mw(i, "n_a"),
                  "| rama", rama, "| marca del archivo", m.get("daynight"), "catálogo", m.get("catalogo"), "barridos día y noche", m.get("barridos_dia"), m.get("barridos_noche"))
    print("  pasadas de día: (rama que reproduce a MIROVA, marca del archivo, marca del catálogo) -> cuántas")
    for k in sorted(tabla):
        print("     ", k, tabla[k])
    inv = B.ids(lambda o, r: "sm_a5" in r["brazos"] and (calor(o) or quieta(o) or o["estrato"].startswith("caja_")))
    c = [i for i in inv if B.O[i]["mirova_mw"] > 0]
    print(f"  escenas con media grilla vacía o más (hoy se descartan): {len(inv)}; MIROVA alertó en {len(c)}; sin descartarlas aciertan, por celda: "
          + ", ".join(f"sm_{b} {sum(B.acierta(i, 'sm_' + b, por_celda=True) for i in c)}" for b in ("a5", "h5", "h7", "p5", "p7"))
          + f"; con MIROVA en 0 se encienden sm_a5 {sum(B.O[i]['mirova_mw'] == 0 and B.mw(i, 'sm_a5') > 0 for i in inv)}, sm_{W if W != 'a' else 'h'}5 {sum(B.O[i]['mirova_mw'] == 0 and B.mw(i, 'sm_' + (W if W != 'a' else 'h') + '5') > 0 for i in inv)}")
    for i in c:
        o = B.O[i]
        print("     ", o["volcan"], o["hora_utc"], "MIROVA", round(o["mirova_mw"], 2), o.get("mirova_npix"), "celdas | sin dato", B.R[i]["sin_dato"], {b: (B.mw(i, "sm_" + b), B.b(i, "sm_" + b)["npix"]) for b in ("a5", "h5", "h7", "p5", "p7")})
    hu = B.ids(lambda o, r: (calor(o) or quieta(o) or o["estrato"].startswith("caja_")) and "anulada_hueco" in B.b(o["id"], W + "c"))
    c = [i for i in hu if B.O[i]["mirova_mw"] > 0]
    print(f"  escenas en que todas las alertadas quedan pegadas a un hueco de datos (hoy no se miden), banda {W}: {len(hu)}; MIROVA alertó en {len(c)}; MIROVA en 0: {len(hu) - len(c)}")
    for i in c:
        o = B.O[i]
        print("     ", o["volcan"], o["hora_utc"], "MIROVA", round(o["mirova_mw"], 2), o.get("mirova_npix"), "celdas | habría dado (MW, celdas, radiancia, celda)", B.b(i, W + "c")["anulada_hueco"])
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
