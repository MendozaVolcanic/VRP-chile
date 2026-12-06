# -*- coding: utf-8 -*-
"""Frente D, S213. Corre la vara del repo (scripts/banco_paridad.py de la base e956bd923) sobre los ultimos 30 dias.

POR QUE. El encargo pide medir con el predicado del tablero ejecutado con node (correr_node) y con la etiqueta de
banco_paridad.etiquetar (D-9 de clase_mirova), sin reconstruir nada a mano. El codigo se importa SIN TOCAR desde la
instantanea de main (D:\\vrp-trabajo\\temporales\\s213-audit\\main\\); lo unico que cambia es de donde lee los datos:
los JSON de los 11 volcanes y la referencia se extrajeron con `git show e956bd923:<ruta>` a mi temporal, porque la
instantanea no trae data/.

Referencia (preambulo): latest_consolidado.csv de la base (sha256 a7e85fe4...) como tabla CONS, y
data/mirova_reference/mirova_v1_snapshot/registro_vrp_ocr.csv (sha256 eed99368...) como OCR. Ademas la union historica
y el respaldo 20260408 de la base, como hace main() del banco.

LAS DOS PREGUNTAS.
 P1 (si lo medido estuviera roto, ¿lo veria?): los controles del propio banco (todo_publica / nada_publica / identidad
    del predicado / barajado) se recalculan y se guardan; ademas un control positivo propio: una protegida inventada a
    la hora de una pasada nuestra que no publica debe salir como perdida.
 P2 (instrumento muerto): se cuentan filas de referencia y records por sensor y volcan; un cero por falta de filas de
    referencia queda como SIN DATO (sin_info), no como acierto.

Uso: python d01_banco_30d.py [inicio] [fin]
Salida: d01_salida/ (resumen JSON, records etiquetados CSV, alertas sin record, log).
"""
from __future__ import annotations

import csv
import collections
import json
import sys
from datetime import timedelta
from pathlib import Path

MAIN = Path(r"D:\vrp-trabajo\temporales\s213-audit\main")
BASE = Path(r"D:\vrp-trabajo\temporales\s213-audit\d\base")
OUT = Path(__file__).resolve().parent / "d01_salida"
OUT.mkdir(exist_ok=True)
sys.path.insert(0, str(MAIN))
sys.path.insert(0, str(MAIN / "scripts"))

import banco_paridad as bp  # noqa: E402
from referencia_mirova_unificada import cargar_referencia_unificada  # noqa: E402
from clase_mirova import MODO_MINIMAS  # noqa: E402

INICIO = sys.argv[1] if len(sys.argv) > 1 else "2026-11-06"
FIN = sys.argv[2] if len(sys.argv) > 2 else "2026-12-05"
ventana = (INICIO, FIN)

bp.DATA = BASE / "data" / "mirova_equivalent"
CONS = BASE / "ref" / "latest_consolidado.csv"
OCR = BASE / "ref" / "mirova_v1_snapshot" / "registro_vrp_ocr.csv"
RESP = BASE / "ref" / "mirova_v1_snapshot" / "registro_vrp_consolidado_respaldo_20260408.csv"
HIST = BASE / "ref" / "union_historica" / "consolidado_filas_perdidas.csv"

coords = bp._coords_por_volcan()
inner = bp.inner_desde_html()
identidad = bp.control_identidad_predicado()
filas = cargar_referencia_unificada(CONS, OCR, RESP, HIST)
por_vb, noche_sensor, noche_volcan, n_ref = bp.indexar_referencia(filas, coords, ventana, regla_minimas=MODO_MINIMAS)
recs = bp.cargar_nuestros(coords, inner, ventana, excluir_escenas_invalidas=True)
recs_todos = bp.cargar_nuestros(coords, inner, ventana, excluir_escenas_invalidas=False)
bp.etiquetar(recs, por_vb, noche_sensor, noche_volcan)
bp.etiquetar(recs_todos, por_vb, noche_sensor, noche_volcan)
sin_record = bp.alertas_sin_record(por_vb, recs)
por_sensor, por_volcan = bp.resumen(recs, sin_record)
ctrl = bp.controles(recs, sin_record, identidad)

# Datos crudos por record: la fila de MIROVA pareada (VRP max de alertas, tipos, fuentes, distancia de la tabla)
def info_ref(r):
    fs = bp.parear(por_vb.get((r["vol"], r["b"]), []), r["dt"])
    al = [f for f in fs if bp.es_alerta(f["tipo"])]
    return {"ref_tipos": "|".join(sorted({f["tipo"] for f in fs})),
            "ref_fuentes": "|".join(sorted({f["source"] for f in fs})),
            "ref_vrp_alerta_max": max([f["vrp_mw"] or 0 for f in al], default=None),
            "ref_dist_alerta": next((f["dist_km"] for f in al if f.get("dist_km") is not None), None),
            "ref_hora": "|".join(sorted({f["fecha_utc"][:19] for f in fs}))}

# Producto (NRT o Standard) y campos de posicion del record crudo, por (volcan, sensor, datetime)
crudo = {}
for vol in bp.VOLS:
    d = json.load(open(bp.DATA / f"{vol}.json", encoding="utf-8"))
    for r in d["records"]:
        crudo[(vol, r.get("sensor"), r.get("datetime_utc"))] = r

campos = ["vol", "b", "sensor", "dt", "noche", "lab", "pub", "disp", "dc", "pc_vrp", "pc_dist", "d_mc", "z",
          "dist_ref_tabla", "rutina_pasada", "noche_con_alerta_sensor", "producto", "vrp_mw", "final_lat", "final_lon",
          "final_dist", "n_px", "motivo_vacio", "granule", "ref_tipos", "ref_fuentes", "ref_vrp_alerta_max",
          "ref_dist_alerta", "ref_hora", "escena_invalida"]
def fila(r, invalida):
    c = crudo.get((r["vol"], r["sensor"], r["dt"].strftime("%Y-%m-%d %H:%M")), {})
    x = {k: r.get(k) for k in campos if k in r}
    x["dt"] = r["dt"].strftime("%Y-%m-%d %H:%M")
    x.update(info_ref(r))
    x.update({"producto": c.get("product_version"), "vrp_mw": c.get("vrp_mw"),
              "final_lat": c.get("final_hotspot_lat"), "final_lon": c.get("final_hotspot_lon"),
              "final_dist": c.get("final_hotspot_dist_km"), "n_px": c.get("n_anomalous_pixels"),
              "motivo_vacio": (c.get("diag_codigo_mirova") or {}).get("motivo_vacio"), "granule": c.get("granule"),
              "escena_invalida": invalida})
    return x

claves_validas = {(r["vol"], r["b"], r["dt"]) for r in recs}
with open(OUT / f"records_{INICIO}_{FIN}.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=campos)
    w.writeheader()
    for r in recs_todos:
        w.writerow(fila(r, (r["vol"], r["b"], r["dt"]) not in claves_validas))

# Alertas de MIROVA sin record nuestro (detalle por pasada, misma regla que alertas_sin_record)
nuestros = collections.defaultdict(list)
for r in recs_todos:
    nuestros[(r["vol"], r["b"])].append((r["dt"], r))
det = []
for (vol, b), lista in por_vb.items():
    for dt, f in lista:
        if not bp.es_alerta(f["tipo"]):
            continue
        cerca = [x for t, x in nuestros.get((vol, b), []) if abs((t - dt).total_seconds()) <= bp.TOL_S]
        validos = [x for x in cerca if (x["vol"], x["b"], x["dt"]) in claves_validas]
        if not validos:
            det.append({"vol": vol, "b": b, "fecha_ref": f["fecha_utc"][:19], "tipo": f["tipo"], "source": f["source"],
                        "vrp_mw": f["vrp_mw"], "dist_km": f.get("dist_km"),
                        "record_escena_invalida": "|".join(x["dt"].strftime("%H:%M") for x in cerca) or None})
with open(OUT / f"alertas_sin_record_{INICIO}_{FIN}.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=["vol", "b", "fecha_ref", "tipo", "source", "vrp_mw", "dist_km",
                                       "record_escena_invalida"])
    w.writeheader()
    w.writerows(det)

# Control positivo propio (P1): marcar como pos una pasada que no publica debe bajar el recall
no_pub = next((r for r in recs if r["pub"] == 0), None)
cp = None
if no_pub is not None:
    sel = [r for r in recs if r["lab"] == "pos" and r["b"] == no_pub["b"]]
    antes = (sum(r["pub"] for r in sel), len(sel))
    guard = no_pub["lab"]
    no_pub["lab"] = "pos"
    m = bp.metricas(recs, sin_record, lambda r: r["b"] == no_pub["b"])
    no_pub["lab"] = guard
    cp = {"pasada": f'{no_pub["vol"]} {no_pub["b"]} {no_pub["dt"]}', "pos_pub_antes": antes,
          "recall_con_pos_inventada": m[0]["recall_pos"]}

res = {"ventana": ventana, "base": "e956bd92364a2f460b7097304c1cad1003b9fc8d", "sha_index_html": bp.sha_git(bp.HTML),
       "regla_minimas": MODO_MINIMAS, "tol_s": bp.TOL_S, "n_filas_ref_nocturnas": n_ref,
       "n_records_validos": len(recs), "n_records_todos": len(recs_todos),
       "etiquetas": dict(collections.Counter(r["lab"] for r in recs)),
       "por_sensor": por_sensor, "por_volcan": por_volcan,
       "alertas_sin_record": {f"{v}|{b}": n for (v, b), n in sorted(sin_record.items())},
       "controles": {k: v for k, v in ctrl.items()}, "control_positivo_propio": cp}
(OUT / f"resumen_{INICIO}_{FIN}.json").write_text(json.dumps(res, indent=1, ensure_ascii=False, default=str),
                                                 encoding="utf-8")
print(json.dumps({k: res[k] for k in ("ventana", "n_filas_ref_nocturnas", "n_records_validos", "n_records_todos",
                                       "etiquetas", "alertas_sin_record", "control_positivo_propio")},
                 ensure_ascii=False, default=str))
for b in bp.BUCKETS + ["CUALQUIERA"]:
    p, n = por_sensor[b]["pasada"], por_sensor[b]["noche_volcan"]
    print(b, "pasada", p, "| noche", n)
print("controles", json.dumps(ctrl, ensure_ascii=False, default=str)[:2000])
