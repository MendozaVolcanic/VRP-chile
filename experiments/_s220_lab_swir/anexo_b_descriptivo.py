# -*- coding: utf-8 -*-
"""Anexo B (S220): análisis DESCRIPTIVO y POSTERIOR al resultado de la vía rápida. No cambia el veredicto del anexo A.

POR QUÉ. La segunda verificación de #1304 mostró que la lectura del anexo A exageraba: muchas unidades juzgadas tienen
q = 0 (ese día el SWIR no veía ninguna fuente en la región), así que no informan; y en Chillán la vara ve la fuente
casi sólo desde octubre. Este script pone esos números con su salida, y los sha256 de los insumos SWIR de la corrida.

Uso: python experiments/_s220_lab_swir/anexo_b_descriptivo.py <resultado_via_rapida.json> <carpeta swir_s2> <sha swir>
  <sha swir>: el commit cuyo swir/ corrió la descarga (el código de la capa no cambió entre main y esa rama).
"""
import collections
import hashlib
import json
import math
import subprocess
import sys
from datetime import date
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ROOT = AQUI.parents[1]
sys.path.insert(0, str(AQUI))
import evaluar_swir as V  # noqa: E402


def fisher_una_cola(a, n1, b, n2):
    """P(X <= a) con X hipergeométrica: a confirmadas de n1 en S contra b de n2 en A (¿S confirma menos?)."""
    tot, k = n1 + n2, a + b
    den = math.comb(tot, n1)
    return sum(math.comb(k, x) * math.comb(tot - k, n1 - x) for x in range(0, a + 1)) / den


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    res = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    swir = Path(sys.argv[2])
    sha = sys.argv[3]
    an = V.anclas()
    print("== 1. unidades juzgadas e informativas (q > 0)")
    tabla = {}
    for clase, clave in (("S", "unidades_S"), ("A", "unidades_A")):
        for vol in ("NevadosDeChillan", "Villarrica"):
            jz = [x for x in res[clave] if x["vol"] == vol and x["etiqueta"] != V.SIN_DATO]
            inf = [x for x in jz if x["q"] and x["q"] > 0]
            q0 = [x for x in jz if not x["q"]]
            c = sum(x["etiqueta"] == V.CONFIRMADA for x in jz)
            ci = sum(x["etiqueta"] == V.CONFIRMADA for x in inf)
            c0 = sum(x["etiqueta"] == V.CONFIRMADA for x in q0)
            tabla[(clase, vol)] = (len(jz), c, len(inf), ci)
            print("  %s %-17s juzgadas %2d (confirmadas %2d) | q = 0: %2d (confirmadas %d) | informativas %2d "
                  "(confirmadas %2d)" % (clase, vol, len(jz), c, len(q0), c0, len(inf), ci))
    print("\n== 2. Villarrica, S contra A (Fisher de una cola: ¿S confirma menos que producción?; posterior)")
    j_s, c_s, ji_s, ci_s = tabla[("S", "Villarrica")]
    j_a, c_a, ji_a, ci_a = tabla[("A", "Villarrica")]
    print("  informativas: S %d de %d contra A %d de %d, p %.3f" % (ci_s, ji_s, ci_a, ji_a,
                                                                 fisher_una_cola(ci_s, ji_s, ci_a, ji_a)))
    print("  todas las juzgadas: S %d de %d contra A %d de %d, p %.3f" % (c_s, j_s, c_a, j_a,
                                                                       fisher_una_cola(c_s, j_s, c_a, j_a)))
    print("  con la regla de unidades informativas, el conjunto (Villarrica) tendría J_inf %d < J_MIN %d: SIN PODER"
          % (ji_s, V.J_MIN) if ji_s < V.J_MIN else "  J_inf %d" % ji_s)
    print("\n== 3. FALSAS de S a menos de 1 km del cráter")
    for x in res["unidades_S"]:
        if x["etiqueta"] != V.FALSA:
            continue
        d = float(V.E._hav_km(x["lat"], x["lon"], an[x["vol"]][0], an[x["vol"]][1]))
        if d < 1.0:
            print("  %-17s %s %-8s a %.2f km, q %.3f" % (x["vol"], x["noche"], x["b"], d, x["q"]))
    print("\n== 4. Chillán por mes: escenas Sentinel 2 con píxel caliente en la región nula / escenas legibles; "
          "S juzgadas; A confirmadas")
    esc = V.cargar_escenas(swir, ("NevadosDeChillan",))["NevadosDeChillan"]
    lat0, lon0, rk = an["NevadosDeChillan"]
    h = V.LADO_CAJA_SENSIBLE_KM / 2.0
    por_mes = collections.defaultdict(lambda: [0, 0])
    for e in esc:
        if e["error"] is not None:
            continue
        m = e["fecha"].strftime("%Y-%m")
        por_mes[m][1] += 1
        if len(e["calientes"]):
            x, y = V._km_xy(e["calientes"][:, 0], e["calientes"][:, 1], lat0, lon0)
            por_mes[m][0] += bool(((abs(x) <= h) & (abs(y) <= h) & (x ** 2 + y ** 2 <= rk ** 2)).any())
    s_mes = collections.Counter(x["noche"][:7] for x in res["unidades_S"]
                                if x["vol"] == "NevadosDeChillan" and x["etiqueta"] != V.SIN_DATO)
    a_mes = collections.Counter(x["noche"][:7] for x in res["unidades_A"]
                                if x["vol"] == "NevadosDeChillan" and x["etiqueta"] == V.CONFIRMADA)
    for m in sorted(por_mes):
        print("  %s  %2d / %2d   S juzgadas %d   A confirmadas %d" % (m, por_mes[m][0], por_mes[m][1], s_mes[m],
                                                                     a_mes[m]))
    print("\n== 5. sha256 de los insumos SWIR de la corrida")
    for vol in ("NevadosDeChillan", "Villarrica"):
        ruta = swir / vol / "escenas.json"
        print("  escenas.json %-17s %s" % (vol, hashlib.sha256(ruta.read_bytes()).hexdigest()))
    arbol = subprocess.run(["git", "rev-parse", "%s:swir" % sha], capture_output=True, text=True,
                           cwd=str(ROOT)).stdout.strip()
    print("  código swir/ del commit %s: árbol git %s" % (sha[:9], arbol))
    for f in ("correr.py", "lector_s2.py", "detector_piso_a.py", "registro.py", "escena.py", "recorte.py"):
        b = subprocess.run(["git", "show", "%s:swir/%s" % (sha, f)], capture_output=True, cwd=str(ROOT)).stdout
        print("  swir/%-20s %s" % (f, hashlib.sha256(b.replace(b"\r\n", b"\n")).hexdigest()))


if __name__ == "__main__":
    main()
