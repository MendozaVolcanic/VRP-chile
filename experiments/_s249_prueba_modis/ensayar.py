"""Ensayo local del guion y del evaluador, sin NASA.
Uso: python ensayar.py CARPETA_ENSAYO [L1B.hdf GEO.hdf]   (CARPETA_ENSAYO: la que deja probar_viejos.py; el par de archivos, un gránulo MODIS ya bajado)
Controles: con los recortes viejos las dos variantes de la banda 32 CUMPLEN de noche y de día NO (pierden la alerta conocida de 2,78 MW); con los brazos cambiados NO CUMPLEN; con brazos iguales, SIN DATO;
con datos incompletos o producción distinta se DETIENE; una alerta fuerte perdida, una quieta de más o una noche quieta encendida por la caja se notan; una caja que gana 3 y no enciende nada CUMPLE;
la híbrida sólo se elige si le saca dos aciertos netos a la del paper."""
import contextlib
import copy
import io
import json
import sys
import tempfile
from pathlib import Path

import numpy as np

import evaluar as E


def correr_eval(O, S, mudo=True):
    b = io.StringIO()
    with contextlib.redirect_stdout(b if mudo else sys.stdout):
        v = E.evaluar(E.Banco(O, S, {"quietas_total": {"Tn": 3445, "An": 3608, "Td": 3544, "Ad": 3722}}))
    return v, b.getvalue()


def guion(l1b, geo, ver):
    """leer_granulo, marcas, recortar, procesar, guardar y unir sobre un gránulo real."""
    import correr
    import reglas as R
    G = correr.leer_granulo(l1b, geo)
    m = correr.marcas(l1b)
    ver(f"marcas del archivo leídas: {m}", m["daynight"] in ("Day", "Night", "Both") and m["barridos_dia"] is not None and "error" not in m)
    dentro = []
    for v in E.ONCE:
        z = correr.recortar(G, v)
        if z is not None and R.medir(z, v):
            dentro.append(v)
    ver(f"el gránulo cubre volcanes de los once: {dentro}", len(dentro) > 0)
    with tempfile.TemporaryDirectory() as t:
        for j, v in enumerate(dentro[:3]):
            o = dict(id=10 * j, volcan=v, sensor="MODIS_AQUA")
            r = correr.procesar(o, G, Path(t), Path(l1b).name)
            ver(f"{v}: a5 en el recorte = producción sobre el gránulo entero ({r['brazos']['a5']['mw']}, {r['produccion']})", r["produccion"] is not None and abs(r["produccion"] - r["brazos"]["a5"]["mw"]) <= 2e-3)
            q = R.medir(dict(np.load(Path(t) / f"n_{o['id']:05d}.npz")), v)
            ver(f"{v}: el recorte guardado (bandas 21, 22, 31 y 32) repite los {len(r['brazos'])} brazos", set(q["brazos"]) == set(r["brazos"]) and all(abs(q["brazos"][b]["mw"] - r["brazos"][b]["mw"]) <= 2e-3 and q["brazos"][b]["npix"] == r["brazos"][b]["npix"] for b in r["brazos"]))
            z = correr.recortar(G, v)
            f = int(z["linea"][z["linea"].shape[0] // 2, 0]) // 10 * 10   # corte en un múltiplo de 10 líneas que pasa por el volcán, como entre dos gránulos
            a, b = {k: x[:f] for k, x in G.items()}, {k: x[f:] for k, x in G.items()}
            u = R.medir(correr.recortar(correr.unir(a, b), v), v)
            zb = correr.recortar(b, v)
            solo = R.medir(zb, v) if zb is not None else None
            ver(f"{v}: dos mitades unidas dan lo mismo que el gránulo entero, y una mitad sola deja la grilla incompleta", u["brazos"] == r["brazos"] and (solo is None or solo["sin_dato"] > u["sin_dato"]))


def main():
    car = Path(sys.argv[1])
    O = [o for f in sorted(car.glob("obj_*.json")) for o in json.loads(f.read_text(encoding="utf-8"))]
    S = {int(k): v for f in sorted(car.glob("res_*.json")) for k, v in json.loads(f.read_text(encoding="utf-8")).items()}
    ok = []

    def ver(nom, c):
        ok.append(bool(c))
        print("BIEN" if c else "MAL ", nom, flush=True)
    if len(sys.argv) > 3:
        guion(sys.argv[2], sys.argv[3], ver)
    v, _ = correr_eval(O, S)
    ver("cohorte vieja tal cual (4 noches quietas de Terra): la híbrida queda SIN DATO, no CUMPLE, y no se elige ninguna", v["banda 32 de noche, h"] == "SIN DATO" and v["variante elegida"] is None)
    # la cohorte nueva trae 600 noches quietas de Terra: se repiten las viejas hasta pasar de ahí
    for o in [x for x in O if x["estrato"] == "quieta" and x["turno"] == "Tn"]:
        for k in range(1, 151):
            O.append(dict(o, id=o["id"] + 10000 * k + 3))
            S[o["id"] + 10000 * k + 3] = dict(S[o["id"]], produccion=None)
    v, txt = correr_eval(O, S)
    print(txt)
    ver("cohorte vieja: de noche la híbrida CUMPLE; la del paper NO, porque con la caja de 7 x 7 pierde Chaitén 2026-11-19 (1,07 MW); queda la híbrida", v["banda 32 de noche, h"] == "CUMPLE" and v["banda 32 de noche, p"] == "NO CUMPLE" and v["variante elegida"] == "h")
    ver("cohorte vieja: banda 32 de día NO CUMPLE (pierde Nevados de Chillán 2026-11-07 12:15, 2,78 MW)", v["banda 32 de día"] == "NO CUMPLE")
    ver("cohorte vieja: la caja de 7 x 7 en Nevados de Chillán NO CUMPLE y en ningún volcán CUMPLE (faltan noches quietas)", v["caja 7x7 NevadosDeChillan"] == "NO CUMPLE" and not any(x == "CUMPLE" for k, x in v.items() if k.startswith("caja")))
    print("   variante elegida con la cohorte vieja:", v["variante elegida"])
    X = copy.deepcopy(S)
    for r in X.values():
        b = r.get("brazos")
        if b:
            for l in "579":
                b["a" + l], b["h" + l] = b["h" + l], b["a" + l]
            if r.get("produccion") is not None:
                r["produccion"] = b["a5"]["mw"]
    w = correr_eval(O, X)[0]
    ver("la banda de hoy y la híbrida cambiadas: la variante h NO CUMPLE", w["banda 32 de noche, h"] == "NO CUMPLE")
    X = copy.deepcopy(S)
    for r in X.values():
        if r.get("brazos"):
            r["brazos"] = {k: {a: x for a, x in r["brazos"]["a5"].items() if a != "anulada_hueco"} for k in r["brazos"]}
    w = correr_eval(O, X)[0]
    ver("brazos iguales: todo SIN DATO y ninguna variante elegida", {x for k, x in w.items() if k != "variante elegida"} == {"SIN DATO"} and w["variante elegida"] is None)
    X = copy.deepcopy(S)
    for r in X.values():
        b = r.get("brazos")
        if b:
            for l in "579":
                b["p" + l] = b["h" + l]
    IGUALES = X
    ver("híbrida y del paper iguales (empate): queda la del paper", correr_eval(O, X)[0]["variante elegida"] == "p")
    ver("faltan 10 % de las pasadas: se detiene", correr_eval(O, {i: S[i] for i in S if i % 10 != 1})[0] is None)
    X = copy.deepcopy(S)
    for i in X:
        if X[i].get("produccion") is not None and i % 50 == 0:
            X[i]["produccion"] += 1
    ver("producción distinta en 1 de 5: se detiene", correr_eval(O, X)[0] is None)
    D = {o["id"]: o for o in O}
    f = next(i for i, o in D.items() if o["mirova_mw"] >= 1 and "AQUA" in o["sensor"] and o["turno"] == "An" and o["volcan"] not in E.CAJA7 and S[i].get("brazos") and S[i]["brazos"]["a5"]["mw"] > 0)
    X = copy.deepcopy(IGUALES)
    X[f]["brazos"]["h5"] = dict(X[f]["brazos"]["h5"], mw=0.0, npix=0)
    w = correr_eval(O, X)[0]
    ver("una alerta de 1 MW o más perdida en Aqua de noche con la híbrida: h NO CUMPLE y queda la del paper", w["banda 32 de noche, h"] == "NO CUMPLE" and w["variante elegida"] == "p")
    z = [i for i, o in D.items() if o["estrato"] == "quieta" and o["turno"] == "Tn" and o["volcan"] not in E.CAJA7 and S[i].get("brazos") and S[i]["brazos"]["a5"]["mw"] == 0]
    X = copy.deepcopy(IGUALES)
    X[z[0]] = copy.deepcopy(X[z[0]])
    for b in ("h5", "p5"):
        X[z[0]]["brazos"][b] = dict(X[z[0]]["brazos"][b], mw=0.1, npix=1, dmax=1.0)
    w = correr_eval(O, X)[0]
    ver("una noche quieta de Terra encendida de más: la banda 32 de noche NO CUMPLE en las dos variantes", w["banda 32 de noche, h"] == w["banda 32 de noche, p"] == "NO CUMPLE")
    # la caja: tres alertas de Chaitén que sólo acierta la caja mayor y 300 noches quietas sin encender
    O2, X = copy.deepcopy(O), copy.deepcopy(S)
    base = next(i for i, o in D.items() if o["volcan"] == "Chaiten" and S[i].get("brazos"))
    cero = dict(mw=0.0, npix=0, l_hot=0.0, l_bk=0.0, dmax=None, celda=None)
    foco = dict(mw=1.066, npix=2, l_hot=0.39, l_bk=0.33, dmax=3.61, celda=[27, 22])
    for k in range(303):
        j = 900000 + k
        O2.append(dict(id=j, grupo="A", estrato="calor" if k < 3 else "quieta_caja", volcan="Chaiten", sensor="MODIS_TERRA", turno="Tn", hora_utc="2026-01-01 02:00", mirova_mw=1.07 if k < 3 else 0.0))
        b = {a + l: (foco if k < 3 and l in "79" else cero) for a in "ahp" for l in "579"}
        X[j] = dict(z=10.0, dia=0, cenit_sol=140.0, sunglint=140.0, sin_dato=0, linea=1000, brazos=b, produccion=None, marca={})
    ver("caja: gana 3, no pierde y 300 noches quietas sin encender: CUMPLE en Chaitén", correr_eval(O2, X)[0]["caja 7x7 Chaiten"] == "CUMPLE")
    X2 = copy.deepcopy(X)
    for a in "ahp":
        X2[900010]["brazos"][a + "7"] = dict(mw=0.2, npix=1, l_hot=0.1, l_bk=0.09, dmax=3.0, celda=[25, 28])
    ver("caja: lo mismo con una noche quieta encendida: NO CUMPLE en Chaitén", correr_eval(O2, X2)[0]["caja 7x7 Chaiten"] == "NO CUMPLE")
    ver("cota binomial: 0, 1 y 2 de 600; 0 de 299", [round(100 * E.cota(k, 600), 2) for k in (0, 1, 2)] == [0.5, 0.79, 1.05] and E.cota(0, 299) < 0.01 <= E.cota(0, 298))
    print(sum(ok), "de", len(ok))
    return 0 if all(ok) else 1


if __name__ == "__main__":
    sys.exit(main())
