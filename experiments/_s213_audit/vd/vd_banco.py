# -*- coding: utf-8 -*-
"""VD: re-corre el banco de paridad sobre la base e956bd923 extraida a BASE (git -c core.autocrlf=false archive),
con funciones propias del banco (cargar_nuestros, etiquetar) y vuelca TODAS las pasadas etiquetadas a CSV.

P1 (si lo medido estuviera roto, lo veria): controles todo_publica/nada_publica y oraculo del propio banco; ademas
   cuento cuantas filas por etiqueta salen (si el pareo estuviera muerto todo seria sin_info).
P2 (instrumento muerto): imprime el sha del predicado (index.html), el sha de las referencias y la identidad del
   predicado; un banco sin referencias daria n_filas_ref=0.
Uso: python vd_banco.py INICIO FIN SALIDA_CSV
"""
import sys, os, csv, json, collections, hashlib
from pathlib import Path
BASE = Path(r"D:/vrp-trabajo/temporales/s213-audit/vd/base")
sys.path.insert(0, str(BASE)); sys.path.insert(0, str(BASE / "scripts"))
import banco_paridad as bp

ini, fin, out = sys.argv[1], sys.argv[2], sys.argv[3]
coords = bp._coords_por_volcan()
inner = bp.inner_desde_html()
ident = bp.control_identidad_predicado()
print("ROOT", bp.ROOT, "| identidad predicado", ident, "OK" if ident == ([0,1,1,1,0],[1,0]) else "FALLA")
print("sha index.html (hash-object no aplica fuera de git):", hashlib.sha256((BASE/"frontend/index.html").read_bytes()).hexdigest()[:16])
for p in (bp.SNAP_CONS, bp.SNAP_OCR):
    print("ref", p.name, hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16])
filas = bp.cargar_referencia_unificada(bp.SNAP_CONS, bp.SNAP_OCR)
por_vb, ns, nv, n_ref = bp.indexar_referencia(filas, coords, (ini, fin), regla_minimas=bp.MODO_MINIMAS)
print("MODO_MINIMAS", bp.MODO_MINIMAS, "| filas ref nocturnas en ventana", n_ref, "| filas ref totales", len(filas))
recs = bp.cargar_nuestros(coords, inner, (ini, fin))
bp.etiquetar(recs, por_vb, ns, nv)
print("records nocturnos", len(recs), dict(collections.Counter(r["lab"] for r in recs)))
# control P1
for nombre, val in (("todo_publica",1),("nada_publica",0)):
    falsos=[dict(r,pub=val) for r in recs]
    p=bp.metricas(falsos, {}, lambda r:True)[0]
    print("control", nombre, "recall", p["recall_pos"], "pub_neg", p["tasa_pub_neg"])
cols = ["vol","b","sensor","dt","lab","pub","disp","dc","pc_vrp","pc_dist","d_mc","dist_ref_tabla","dist_ref","sha","perfil","neg_estricto","rutina_pasada"]
with open(out,"w",newline="",encoding="utf-8") as fh:
    w=csv.writer(fh); w.writerow(cols)
    for r in sorted(recs,key=lambda r:(r["vol"],r["dt"])):
        w.writerow([r["dt"].strftime("%Y-%m-%d %H:%M") if c=="dt" else r.get(c) for c in cols])
sin_record = bp.alertas_sin_record(por_vb, recs)
print("alertas_sin_record", dict(sin_record))
# volcado de referencia pareada: todas las filas de MIROVA de la ventana
with open(out.replace(".csv","_refmirova.csv"),"w",newline="",encoding="utf-8") as fh:
    w=csv.writer(fh); w.writerow(["vol","bucket","fecha_utc","tipo","source","vrp_mw","dist_km"])
    for (vol,b),lista in sorted(por_vb.items()):
        for dt,f in lista:
            w.writerow([vol,b,f["fecha_utc"],f["tipo"],f.get("source"),f.get("vrp_mw"),f.get("dist_km")])
