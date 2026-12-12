# -*- coding: utf-8 -*-
"""Vía rápida del segundo intento (anexo A del preregistro S220): evidencia SECUNDARIA, retrospectiva.

POR QUÉ. La prospectiva del preregistro tarda unos cuatro meses. La vía rápida juzga con la misma vara las noches
«sólo laboratorio» que ya existen (brazo _s196_lab_p250 contra el brazo sin zona, del mismo trabajo y los mismos
gránulos, 2026-02-15 a 2026-11-26) en Nevados de Chillán y Villarrica, con la historia de Sentinel 2 de la capa SWIR
corrida aparte para esa ventana. Esas noches ya se miraron con NHI en el primer intento: por eso es secundaria.

QUÉ HACE. `armar`: junta los dos brazos de las tres fuentes (la unión de las tandas t1 a t10, del 2026-03-01 al 11-23,
y las ramas de t11 y t12) y comprueba que el brazo p250 armado es, clave por clave, el que juzgó NHI. `evaluar`: las
mismas piezas del evaluador sellado `evaluar_swir.py` (sin cambiar ninguna), con la ventana del anexo; mismo orden de
controles y mismas reglas que `evaluar_swir.veredicto`, salvo C3 (la producción publicada de esos meses se reprocesó
después; el brazo sin zona es la producción de noche de ese código) y salvo Planchón-Peteroa (fuera del anexo). Luego
aplica la regla de lectura secundaria del anexo §A.6.

Uso:
  python experiments/_s220_lab_swir/via_rapida.py armar --union-t10 <dir> --lab-completo <dir> --salida <dir>
  python experiments/_s220_lab_swir/via_rapida.py evaluar --brazos <dir> --swir <dir> --out r.json
Las ramas de t11 y t12 se bajan antes: git fetch origin "+refs/heads/s196-lab-piso/*:refs/remotes/origin/s196-lab-piso/*"
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import evaluar_swir as V  # noqa: E402

INICIO, FIN = "2026-02-15", "2026-11-26"
VOLCANES = ("NevadosDeChillan", "Villarrica")
BRAZOS = {"lab": "_s196_lab_p250", "prod": "_s196_lab_sinzona"}
EXTRAS = {"46013914740": ("2026-02-15", "2026-02-28"), "46013941632": ("2026-11-24", "2026-11-26")}
T10 = ("2026-03-01", "2026-11-23")
IGNORAR = {"processed_utc", "first_processed_utc"}

LECTURA = {
    V.CUMPLE: "EVIDENCIA SECUNDARIA A FAVOR: lo que el laboratorio agrega coincide con una fuente de alta temperatura "
              "más que el azar y en la mayoría de los casos. No enciende nada por sí sola; se presenta a Nicolás con la "
              "prospectiva como confirmación limpia.",
    V.SENAL_PARCIAL: "EVIDENCIA SECUNDARIA MIXTA: hay calor real entre lo agregado, pero menos de la mitad se confirma. "
                     "No encender; la prospectiva sigue siendo la que decide.",
    V.NO_CUMPLE: "EVIDENCIA SECUNDARIA EN CONTRA: con poder, lo agregado no coincide con fuentes calientes más que el "
                 "azar. Recomendación: no gastar la prospectiva en estos dos volcanes salvo que Nicolás quiera la "
                 "confirmación limpia.",
    V.SIN_PODER: "NO CONTESTA: noches juzgables insuficientes; queda la prospectiva.",
    V.VARA_INSENSIBLE: "NO CONTESTA: la vara no confirma lo que publica producción; la prospectiva con esta vara "
                       "tampoco serviría en estos volcanes.",
    V.INVALIDO: "NO CONTESTA: falla un control del instrumento; buscar la causa antes de leer nada.",
}


def _sin(r):
    return {k: v for k, v in r.items() if k not in IGNORAR}


def _git_json(run, brazo, vol):
    ruta = "experiments/_s196_lab_piso/salidas/%s/%s/%s.json" % (run, brazo, vol)
    out = subprocess.run(["git", "show", "origin/s196-lab-piso/%s:%s" % (run, ruta)], capture_output=True,
                         cwd=str(AQUI.parents[1]))
    if out.returncode:
        raise SystemExit("falta %s en la rama de %s" % (ruta, run))
    d = json.loads(out.stdout.decode("utf-8"))
    return d["records"] if isinstance(d, dict) else d


def armar(union_t10, lab_completo, salida):
    """Une T10 + t11 + t12 por brazo y volcán, con chequeos; devuelve (conteos, problemas)."""
    problemas, conteos = [], {}
    for clave, brazo in BRAZOS.items():
        for vol in VOLCANES:
            recs = {}
            d = json.loads((Path(union_t10) / brazo / ("%s.json" % vol)).read_text(encoding="utf-8"))["records"]
            fuentes = [(T10, d)] + [((a, b), _git_json(run, brazo, vol)) for run, (a, b) in EXTRAS.items()]
            for (a, b), lista in fuentes:
                for r in lista:
                    t = (r.get("datetime_utc") or "")[:10]
                    if not (a <= t <= b):
                        continue        # cada fuente aporta sólo su ventana
                    k = (r.get("sensor"), r.get("datetime_utc"))
                    if k in recs and _sin(recs[k]) != _sin(r):
                        problemas.append("%s/%s %s repetida con contenido distinto" % (brazo, vol, k))
                    recs[k] = r
            orden = [recs[k] for k in sorted(recs, key=lambda z: (z[1] or "", z[0] or ""))]
            (Path(salida) / brazo).mkdir(parents=True, exist_ok=True)
            (Path(salida) / brazo / ("%s.json" % vol)).write_text(json.dumps({"records": orden}, ensure_ascii=False),
                                                                    encoding="utf-8")
            conteos["%s/%s" % (brazo, vol)] = len(orden)
            if clave == "lab":   # el p250 armado tiene que ser el que juzgó NHI (lab_p250_completo), en la ventana
                ref = json.loads((Path(lab_completo) / ("%s.json" % vol)).read_text(encoding="utf-8"))["records"]
                ref = {(r.get("sensor"), r.get("datetime_utc")): _sin(r) for r in ref
                       if INICIO <= (r.get("datetime_utc") or "")[:10] <= FIN}
                if ref != {k: _sin(v) for k, v in recs.items() if INICIO <= k[1][:10] <= FIN}:
                    problemas.append("%s: el p250 armado no es el lab_p250_completo de la vara NHI" % vol)
    for vol in VOLCANES:
        kl = [json.loads((Path(salida) / b / ("%s.json" % vol)).read_text(encoding="utf-8"))["records"]
              for b in BRAZOS.values()]
        if {(r["sensor"], r["datetime_utc"]) for r in kl[0]} != {(r["sensor"], r["datetime_utc"]) for r in kl[1]}:
            problemas.append("%s: los dos brazos no tienen las mismas pasadas" % vol)
    return conteos, problemas


def evaluar_ventana(noches, esc, an, inicio, fin, volcanes, replicas_nulo=V.N_REPLICAS_NULO):
    """El veredicto de `evaluar_swir.veredicto` con la ventana y los volcanes del anexo (sin C3 ni Planchón-Peteroa)."""
    cob = V.cobertura(noches, volcanes)
    fuente, n_fuente = V.volcanes_con_fuente({v: esc[v] for v in volcanes}, an, inicio, fin)
    candidatos = [v for v in volcanes if v in fuente]
    c1 = V.control_nulo(noches, esc, an, candidatos, replicas=replicas_nulo)
    sens_u = V.juzgar_unidades(V.unidades(noches, ("A",), volcanes), esc, an)
    c2 = {}
    for v in volcanes:
        r = V.prueba([x for x in sens_u if x["vol"] == v])
        r["pasa"] = bool(r["J"] >= V.N_MIN_SENS and r["prop"] is not None and r["prop"] >= V.SENS_MIN)
        r["estado"] = "pasa" if r["pasa"] else ("sin poder" if r["J"] < V.N_MIN_SENS else "insensible")
        c2[v] = r
    votan = [v for v in candidatos if c2[v]["pasa"]]
    sens_sin_poder = [v for v in candidatos if c2[v]["estado"] == "sin poder"]
    positivo = V.prueba([x for x in sens_u if x["vol"] in votan])
    s_u = V.juzgar_unidades(V.unidades(noches, ("S",), volcanes), esc, an)
    conj = V.prueba([x for x in s_u if x["vol"] in votan])
    por_vol = {v: V.prueba([x for x in s_u if x["vol"] == v]) for v in volcanes}
    if not cob["pasa"] or not c1["pasa"]:
        ver = V.INVALIDO
    elif not candidatos:
        ver = V.VARA_INSENSIBLE
    elif not votan and sens_sin_poder:
        ver = V.SIN_PODER
    elif not votan or positivo["p"] is None or positivo["p"] >= V.ALFA:
        ver = V.VARA_INSENSIBLE
    else:
        ver = V.decidir(conj)
    return {"veredicto": ver, "lectura": LECTURA[ver], "votan": votan, "conjunto": conj,
            "por_volcan_descriptivo": por_vol, "escenas_con_fuente": n_fuente,
            "controles": {"cobertura": cob, "C1_nulo": c1, "C2_sensibilidad": c2, "C2_positivo": positivo},
            "nulo_temporal_informativo": V.nulo_temporal(noches, esc, an, votan),
            "unidades_S": s_u, "unidades_A": sens_u}


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a1 = sub.add_parser("armar")
    a1.add_argument("--union-t10", required=True)
    a1.add_argument("--lab-completo", required=True)
    a1.add_argument("--salida", required=True)
    a2 = sub.add_parser("evaluar")
    a2.add_argument("--brazos", required=True)
    a2.add_argument("--swir", required=True)
    a2.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "armar":
        conteos, problemas = armar(a.union_t10, a.lab_completo, a.salida)
        print(json.dumps({"conteos": conteos, "problemas": problemas}, ensure_ascii=False, indent=1))
        return 2 if problemas else 0
    coords = V.coords_volcanes()
    rl, cl = V.leer_pasadas(Path(a.brazos) / BRAZOS["lab"], INICIO, FIN, VOLCANES, coords)
    rp, cp = V.leer_pasadas(Path(a.brazos) / BRAZOS["prod"], INICIO, FIN, VOLCANES, coords)
    noches = V.E.clasificar_noches(V.publicar(rl, cl), V.publicar(rp, cp))
    esc = V.cargar_escenas(a.swir, VOLCANES)
    res = evaluar_ventana(noches, esc, V.anclas(), INICIO, FIN, VOLCANES)
    res["meta"] = {"ventana": [INICIO, FIN], "volcanes": VOLCANES, "brazos": BRAZOS}
    Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    resumen = {k: res[k] for k in ("veredicto", "lectura", "votan", "conjunto", "escenas_con_fuente")}
    resumen["por_volcan"] = {v: {k: r[k] for k in ("J", "C", "F", "prop", "q_medio", "p")}
                             for v, r in res["por_volcan_descriptivo"].items()}
    resumen["sensibilidad"] = {v: {k: r[k] for k in ("J", "C", "F", "prop", "estado")}
                               for v, r in res["controles"]["C2_sensibilidad"].items()}
    resumen["C1"] = res["controles"]["C1_nulo"]
    resumen["C2_positivo"] = {k: res["controles"]["C2_positivo"][k] for k in ("J", "C", "prop", "q_medio", "p")}
    resumen["cobertura"] = res["controles"]["cobertura"]
    resumen["nulo_temporal_informativo"] = res["nulo_temporal_informativo"]
    resumen["clases"] = {v: dict(__import__("collections").Counter(i["clase"] for (vv, _), i in noches.items()
                                                                       if vv == v)) for v in VOLCANES}
    print(json.dumps(resumen, ensure_ascii=False, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
