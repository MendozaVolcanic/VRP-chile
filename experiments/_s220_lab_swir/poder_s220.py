# -*- coding: utf-8 -*-
"""Análisis de poder del segundo intento (S220), con marginales solamente: nunca cruza el laboratorio con el SWIR.

POR QUÉ. El preregistro tiene que decir, antes de correr, cuántas noches «sólo laboratorio» juzgadas hacen falta para
distinguir un efecto útil y cuántos días tarda la ventana en juntarlas. Se arma con dos marginales que no dependen del
resultado de la prueba:
  (1) la tasa de noches S (sólo laboratorio publica) por volcán, del primer intento (brazo p250 contra producción,
      2026-02-15 a 2026-11-26, sin el MODIS diurno: `experiments/_s196_lab_piso/resultado_nhi_s203_sin_modis_diurno_r6.json`,
      clave clases_por_volcan). Son datos ya vistos; sólo se usa el conteo de noches.
  (2) de la capa SWIR (`data/swir`, 2026-11-10 al último día con escenas): la fracción de noches con una fecha de
      escenas pareable y limpia que contiene un disco de 1 km en el cráter (elegibilidad), y la probabilidad de
      CONFIRMADA de un disco de 1 km sorteado en la región nula (q, el nulo). No se mira ninguna noche del laboratorio.
Con eso: unidades elegibles por día (suma de tasa S por elegibilidad), y para J unidades juzgadas, el menor número de
confirmadas que da p < 0,05 contra q y la potencia de la regla CUMPLE (p < 0,05 y al menos la mitad confirmada) si la
proporción real de extras con calor de alta temperatura fuera 0,4, 0,5, 0,6 u 0,8.

Uso: python experiments/_s220_lab_swir/poder_s220.py   (salida: poder_s220_salida.txt, al lado)
"""
import io
import json
import math
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
ROOT = AQUI.parents[1]
sys.path.insert(0, str(AQUI))
import evaluar_swir as V  # noqa: E402

R_KM = 1.0
N_SORTEOS = 4000


def main():
    out = io.StringIO()

    def p(*a):
        print(*a)
        print(*a, file=out)

    clases = json.loads((ROOT / "experiments/_s196_lab_piso/resultado_nhi_s203_sin_modis_diurno_r6.json")
                        .read_text(encoding="utf-8"))["clases_por_volcan"]
    esc = V.cargar_escenas(ROOT / "data" / "swir", V.VOLCANES_ZONA_A)
    an = V.anclas()
    rng = np.random.default_rng(V.SEMILLA)
    ultimo = max(e["fecha"] for lst in esc.values() for e in lst)
    ini = date(2026, 11, 10)
    noches = [ini + timedelta(days=k) for k in range((ultimo - ini).days)]   # la última noche con D+1 disponible
    p("ventana SWIR: %s a %s (%d noches con fecha siguiente disponible)" % (ini, ultimo, len(noches)))
    p("%-17s %6s %6s %7s %8s %8s %7s %9s" % ("volcán", "S", "obs", "tasaS", "escenas", "elegib", "q_nulo",
                                             "S_eleg/d"))
    tot_dia, tot_dia_prim, qs_w, w = 0.0, 0.0, 0.0, 0.0
    fila = {}
    for vol in V.VOLCANES_ZONA_A:
        c = clases[vol]
        obs = sum(n for k, n in c.items() if k in ("S", "N", "A", "P"))
        tasa = c.get("S", 0) / obs
        lat0, lon0, rk = an[vol]
        por_fecha = defaultdict(list)
        for e in esc[vol]:
            if e["error"] is None:
                por_fecha[e["fecha"]].append(e)
        n_el = 0
        qs = []
        for d in noches:
            for k in V.ORDEN_FECHAS:
                f = d + timedelta(days=k)
                if por_fecha.get(f):
                    lst = por_fecha[f]
                    n_el += V.elegible(lat0, lon0, R_KM, lst)
                    break
        for e in esc[vol]:
            if e["error"] is None and e["limpia"]:
                la, lo = V.sorteo_region_nula(rng, an[vol], N_SORTEOS)
                et = V.juzgar(la, lo, R_KM, [e])
                jz = np.sum(et != V.SIN_DATO)
                if jz:
                    qs.append(float(np.sum(et == V.CONFIRMADA)) / jz)
        el = n_el / len(noches)
        q = float(np.mean(qs)) if qs else float("nan")
        dia = tasa * el
        tot_dia += dia
        if vol in V.VOLCANES_PRIMARIOS:
            tot_dia_prim += dia
            if qs:
                qs_w += q * dia
                w += dia
        fila[vol] = (tasa, el, q, dia)
        p("%-17s %6d %6d %7.3f %8d %8.3f %7.3f %9.4f" % (vol, c.get("S", 0), obs, tasa, len(esc[vol]), el, q, dia))
    fuente, n_fuente = V.volcanes_con_fuente(esc, an, ini.isoformat(), (ultimo - timedelta(days=1)).isoformat())
    p("\nescenas con píxel caliente del piso A en la región nula (ciego al laboratorio): %s" % n_fuente)
    p("volcanes con fuente (>= %d escenas): %s" % (V.MIN_ESCENAS_CON_FUENTE, sorted(fuente)))
    for titulo, conj in (("ESCENARIO ESPERADO: votan los primarios con fuente SWIR", [v for v in V.VOLCANES_PRIMARIOS
                                                                                      if v in fuente]),
                         ("ESCENARIO OPTIMISTA: votan los 9 primarios", list(V.VOLCANES_PRIMARIOS))):
        dia = sum(fila[v][3] for v in conj)
        qb = sum(fila[v][2] * fila[v][3] for v in conj) / dia
        p("\n== %s: %s" % (titulo, conj))
        p("unidades S elegibles por día %.4f; q nulo medio ponderado %.3f" % (dia, qb))
        p("J   C_min(p<0,05)  C_min_CUMPLE  potencia con proporción real 0,4 / 0,5 / 0,6 / 0,8   noches para juntar J")
        for J in (5, 8, 10, 15, 20, 30):
            cmin = next((k for k in range(J + 1) if V.p_poisson_binomial(k, [qb] * J) < V.ALFA), None)
            c_cum = None if cmin is None else max(cmin, math.ceil(V.PROP_MIN_CONFIRMADAS * J))
            pot = [0.0 if c_cum is None else sum(math.comb(J, k) * pi ** k * (1 - pi) ** (J - k)
                                                 for k in range(c_cum, J + 1)) for pi in (0.4, 0.5, 0.6, 0.8)]
            p("%-3d %13s %13s   %s   %6.0f" % (J, cmin, c_cum, " / ".join("%.2f" % x for x in pot), J / dia))
        d_lim = (date.fromisoformat(V.FECHA_LIMITE) - date.fromisoformat(V.VENTANA_INICIO)).days + 1
        p("J_OBJETIVO %d: %.0f noches desde %s, hacia %s; a la fecha límite %s (%d noches) se esperan %.1f unidades"
          % (V.J_OBJETIVO, V.J_OBJETIVO / dia, V.VENTANA_INICIO,
             date.fromisoformat(V.VENTANA_INICIO) + timedelta(days=round(V.J_OBJETIVO / dia)), V.FECHA_LIMITE, d_lim,
             d_lim * dia))
    pp = fila[V.VOLCAN_APARTE]
    p("\nPlanchón-Peteroa: %.4f unidades S elegibles por día; con fuente SWIR: %s" % (
        pp[3], V.VOLCAN_APARTE in fuente))
    (AQUI / "poder_s220_salida.txt").write_text(out.getvalue(), encoding="utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
