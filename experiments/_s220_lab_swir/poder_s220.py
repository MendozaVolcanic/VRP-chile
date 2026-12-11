# -*- coding: utf-8 -*-
"""Análisis de poder del segundo intento (S220), con marginales solamente: nunca cruza el laboratorio con el SWIR.

POR QUÉ. El preregistro tiene que decir, antes de correr, cuántas noches «sólo laboratorio» juzgadas se pueden esperar
y qué potencia tiene la regla CUMPLE con ellas. Versión 2 (S220 g3, verificador de #1304): la primera suponía que la
vara ve todo el calor real (sensibilidad 1) y medía q con un disco fijo de 1 km. Aquí:
  (1) tasa de noches S por volcán: del primer intento (brazo p250 contra producción, 2026-02-15 a 11-26, sin MODIS
      diurno; `experiments/_s196_lab_piso/resultado_nhi_s203_sin_modis_diurno_r6.json`). Sólo el conteo de noches.
  (2) SENSIBILIDAD MEDIDA de la vara y q REAL: la vara del evaluador sellado (radio por sensor y cenit, regla g1 de
      elegibilidad) aplicada a lo que publica PRODUCCIÓN de noche en `data/mirova_equivalent` de main, del 2026-11-10
      al día anterior a la última escena, contra la capa `data/swir` del mismo commit. Es el control C2 medido sobre
      producción, no sobre el laboratorio.
  (3) elegibilidad de una noche: fracción de noches con una fecha de escenas pareable que tiene una escena limpia
      que contiene un disco del radio mediano de producción en el cráter; con todas las escenas y sólo con Sentinel 2
      (la vía rápida no tiene Landsat).
Potencia: si una fracción f de lo que agrega el laboratorio es calor que la vara puede ver, cada unidad juzgada se
confirma con probabilidad pi = f s + (1 - f) q (s sensibilidad medida, q nulo medio). CUMPLE exige p < 0,05 contra q y
al menos la mitad confirmada.

Uso: python experiments/_s220_lab_swir/poder_s220.py <sha de main para data/mirova_equivalent y data/swir>
(salida: poder_s220_salida.txt, al lado). Necesita node para el predicado del tablero.
"""
import io
import json
import math
import subprocess
import sys
import tempfile
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
ROOT = AQUI.parents[1]
sys.path.insert(0, str(AQUI))
import evaluar_swir as V  # noqa: E402

VOTANTES = ("NevadosDeChillan", "Villarrica")


def potencia(J, s, q, f):
    if J <= 0:
        return 0.0
    cmin = next((k for k in range(J + 1) if V.p_poisson_binomial(k, [q] * J) < V.ALFA), None)
    if cmin is None:
        return 0.0
    c = max(cmin, math.ceil(V.PROP_MIN_CONFIRMADAS * J))
    pi = f * s + (1 - f) * q
    return sum(math.comb(J, k) * pi ** k * (1 - pi) ** (J - k) for k in range(c, J + 1))


def main():
    sha = sys.argv[1]
    out = io.StringIO()

    def p(*a):
        print(*a)
        print(*a, file=out)

    p("commit de main usado para data/mirova_equivalent y data/swir: %s" % sha)
    clases = json.loads((ROOT / "experiments/_s196_lab_piso/resultado_nhi_s203_sin_modis_diurno_r6.json")
                        .read_text(encoding="utf-8"))["clases_por_volcan"]
    esc = V.cargar_escenas_commit(sha, V.VOLCANES_ZONA_A)
    an = V.anclas()
    ultimo = max(e["fecha"] for lst in esc.values() for e in lst)
    ini = date(2026, 11, 10)
    fin = ultimo - timedelta(days=1)
    fuente, n_fuente = V.volcanes_con_fuente(esc, an, ini.isoformat(), fin.isoformat())
    p("ventana: noches %s a %s; escenas con píxel caliente del piso A en la región nula: %s" % (ini, fin, n_fuente))
    p("volcanes con fuente: %s" % sorted(fuente))

    # (2) sensibilidad medida sobre producción publicada
    tmp = Path(tempfile.mkdtemp(prefix="prod_"))
    for vol in VOTANTES:
        r = subprocess.run(["git", "show", "%s:data/mirova_equivalent/%s.json" % (sha, vol)], capture_output=True,
                           cwd=str(ROOT))
        (tmp / ("%s.json" % vol)).write_bytes(r.stdout)
    coords = V.coords_volcanes()
    rp, cp = V.leer_pasadas(tmp, ini.isoformat(), fin.isoformat(), VOTANTES, coords)
    V.publicar(rp, cp)
    noches = V.E.clasificar_noches(rp, [dict(x) for x in rp])     # producción contra sí misma: clase A si publica
    ua = V.juzgar_unidades(V.unidades(noches, ("A",), VOTANTES), esc, an)
    med = {}
    p("\n== (2) la vara sobre lo que publica producción de noche (control C2 medido en producción)")
    p("%-17s %5s %5s %5s %7s %7s %8s" % ("volcán", "A", "J", "C", "s", "q", "radio_md"))
    for vol in VOTANTES:
        u = [x for x in ua if x["vol"] == vol]
        r = V.prueba(u)
        radios = [x["radio_km"] for x in u]
        med[vol] = {"s": r["prop"], "q": r["q_medio"], "J": r["J"], "n": len(u),
                    "radio": float(np.median(radios)) if radios else 0.77}
        p("%-17s %5d %5d %5d %7s %7s %8.2f" % (vol, len(u), r["J"], r["C"], r["prop"], r["q_medio"], med[vol]["radio"]))

    # (3) elegibilidad por noche con el radio mediano de producción, todas las escenas y sólo Sentinel 2
    noches_v = [ini + timedelta(days=k) for k in range((fin - ini).days + 1)]
    p("\n== (3) elegibilidad por noche y unidades S esperadas")
    tasa = {}
    for vol in VOTANTES:
        c = clases[vol]
        obs = sum(n for k, n in c.items() if k in ("S", "N", "A", "P"))
        tasa[vol] = c.get("S", 0) / obs
        lat0, lon0, _ = an[vol]
        for etiqueta, filtro in (("todas", lambda e: True), ("solo_S2", lambda e: str(e["id"]).startswith("S2"))):
            por_fecha = defaultdict(list)
            for e in esc[vol]:
                if e["error"] is None and filtro(e):
                    por_fecha[e["fecha"]].append(e)
            n_el = 0
            for d in noches_v:
                for k in V.ORDEN_FECHAS:
                    f = d + timedelta(days=k)
                    if por_fecha.get(f):
                        n_el += V.elegible(lat0, lon0, med[vol]["radio"], por_fecha[f])
                        break
            med[vol]["e_" + etiqueta] = n_el / len(noches_v)
        p("%-17s tasa S %.3f | elegibilidad todas %.3f, sólo Sentinel 2 %.3f | S elegibles por día %.4f"
          % (vol, tasa[vol], med[vol]["e_todas"], med[vol]["e_solo_S2"], tasa[vol] * med[vol]["e_todas"]))

    d_lim = (date.fromisoformat(V.FECHA_LIMITE) - date.fromisoformat(V.VENTANA_INICIO)).days + 1
    p("\n== potencia de CUMPLE (pi = f s + (1 - f) q); columnas f = 0,4 / 0,5 / 0,6 / 0,8")
    for titulo, conj in (("vota sólo Chillán", ("NevadosDeChillan",)), ("votan Chillán y Villarrica", VOTANTES)):
        dia = sum(tasa[v] * med[v]["e_todas"] for v in conj)
        J_esp = d_lim * dia
        s = sum(med[v]["s"] * tasa[v] * med[v]["e_todas"] for v in conj) / dia
        q = sum(med[v]["q"] * tasa[v] * med[v]["e_todas"] for v in conj) / dia
        p("%s: s %.3f, q %.3f; %.4f unidades por día; a la fecha límite (%d noches) J esperado %.1f"
          % (titulo, s, q, dia, d_lim, J_esp))
        for J in sorted({8, 10, 15, 20, int(J_esp)}):
            p("   J %2d: %s" % (J, " / ".join("%.2f" % potencia(J, s, q, f) for f in (0.4, 0.5, 0.6, 0.8))))
    # vía rápida: noches S del primer intento con elegibilidad sólo Sentinel 2
    p("\n== vía rápida (anexo A): noches S del 2026-02-15 al 11-26, sólo Sentinel 2")
    J_vr = 0.0
    for v in VOTANTES:
        j = clases[v].get("S", 0) * med[v]["e_solo_S2"]
        J_vr += j
        p("%-17s noches S %d, elegibilidad sólo Sentinel 2 %.3f, J esperado %.1f" % (v, clases[v].get("S", 0),
                                                                                  med[v]["e_solo_S2"], j))
    s = sum(med[v]["s"] * clases[v].get("S", 0) * med[v]["e_solo_S2"] for v in VOTANTES) / J_vr
    q = sum(med[v]["q"] * clases[v].get("S", 0) * med[v]["e_solo_S2"] for v in VOTANTES) / J_vr
    p("J esperado %.1f; s %.3f, q %.3f" % (J_vr, s, q))
    for J in sorted({8, 10, 15, int(J_vr)}):
        p("   J %2d: %s" % (J, " / ".join("%.2f" % potencia(J, s, q, f) for f in (0.4, 0.5, 0.6, 0.8))))
    # (4) S220, segunda verificación de #1304: J_MIN y la mitad cuentan sólo unidades informativas (q > 0). Fracción de
    # noches elegibles en que la fecha pareada muestra algún píxel caliente en la región nula (la condición de q > 0),
    # medida en la capa; sensibilidad de la vara en unidades informativas de producción, medida en la vía rápida
    # (control C2 del anexo A, lo que producción publica, nunca el laboratorio).
    p("\n== (4) prospectiva con J_MIN sobre unidades informativas (q > 0)")
    vr = json.loads((AQUI / "resultado_via_rapida.json").read_text(encoding="utf-8"))
    h = V.LADO_CAJA_SENSIBLE_KM / 2.0
    for vol in VOTANTES:
        lat0, lon0, rk = an[vol]
        por_fecha = defaultdict(list)
        for e in esc[vol]:
            if e["error"] is None:
                por_fecha[e["fecha"]].append(e)
        n_el = n_inf = 0
        for d in noches_v:
            for k in V.ORDEN_FECHAS:
                f = d + timedelta(days=k)
                if por_fecha.get(f):
                    if V.elegible(lat0, lon0, med[vol]["radio"], por_fecha[f]):
                        n_el += 1
                        caliente = False
                        for e in por_fecha[f]:
                            if len(e["calientes"]):
                                x, y = V._km_xy(e["calientes"][:, 0], e["calientes"][:, 1], lat0, lon0)
                                caliente |= bool(((abs(x) <= h) & (abs(y) <= h) & (x ** 2 + y ** 2 <= rk ** 2)).any())
                        n_inf += caliente
                    break
        a_inf = [x for x in vr["unidades_A"] if x["vol"] == vol and x["etiqueta"] != V.SIN_DATO and x["q"]]
        med[vol]["f_inf"] = n_inf / n_el if n_el else 0.0
        med[vol]["s_inf"] = sum(x["etiqueta"] == V.CONFIRMADA for x in a_inf) / len(a_inf) if a_inf else 0.0
        med[vol]["q_inf"] = float(np.mean([x["q"] for x in a_inf])) if a_inf else 0.0
        p("%-17s elegibles %d, con fuente visible %d (%.3f); vía rápida, producción informativa: %d de %d confirmadas "
          "(s %.3f), q medio %.3f" % (vol, n_el, n_inf, med[vol]["f_inf"],
                                      sum(x["etiqueta"] == V.CONFIRMADA for x in a_inf), len(a_inf),
                                      med[vol]["s_inf"], med[vol]["q_inf"]))
    for titulo, conj in (("vota sólo Chillán", ("NevadosDeChillan",)), ("votan Chillán y Villarrica", VOTANTES)):
        dia = sum(tasa[v] * med[v]["e_todas"] * med[v]["f_inf"] for v in conj)
        J_esp = d_lim * dia
        s_ = sum(med[v]["s_inf"] * tasa[v] * med[v]["e_todas"] * med[v]["f_inf"] for v in conj) / dia if dia else 0
        q_ = sum(med[v]["q_inf"] * tasa[v] * med[v]["e_todas"] * med[v]["f_inf"] for v in conj) / dia if dia else 0
        p("%s: %.4f informativas por día; a la fecha límite J_inf esperado %.1f; s %.3f, q %.3f"
          % (titulo, dia, J_esp, s_, q_))
        for J in sorted({8, 10, int(J_esp)}):
            p("   J_inf %2d: %s" % (J, " / ".join("%.2f" % potencia(J, s_, q_, f) for f in (0.4, 0.5, 0.6, 0.8))))
    (AQUI / "poder_s220_salida.txt").write_text(out.getvalue(), encoding="utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
