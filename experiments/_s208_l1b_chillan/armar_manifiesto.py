# FICHA (SDA, CPLT 372): instrumento de solo lectura del issue #1166 (S208). Arma el manifiesto de pasadas MODIS diurnas
# de Nevados de Chillán que bajará el probe L1B. No es detección de producción.
# POR QUÉ estas pasadas: son todas las diurnas de Chillán desde el 2026-10-31 cuya celda decisiva quedó a 0,6 o más del
# umbral (la franja donde se decide el lado) y que tienen fila en la tabla de MIROVA. Ahí están las 3 pérdidas de #1166,
# las 3 que publica sólo la vía y las concordantes de control (ambos alertan, o ninguno). Sin controles, cualquier
# perturbación que «recupere» las pérdidas parecería explicación (S190).
# Uso: python armar_manifiesto.py <regla_or_dia.json> <NevadosDeChillan.json> > manifiesto_s208.json
import io, json, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
filas = json.load(open(sys.argv[1], encoding="utf-8"))
recs = json.load(open(sys.argv[2], encoding="utf-8"))["records"]
por_dt = {(r["datetime_utc"][:16], r["sensor"]): r for r in recs if "MODIS" in r["sensor"]}
pas = []
for f in filas:
    if f["volcan"] != "NevadosDeChillan" or f["margen_max"] is None or f["margen_max"] < 0.6:
        continue
    r = por_dt[(f["pasada"], f["sensor"])]
    cd = r["diag_codigo_mirova"]["s1"]["celda_decisiva"]
    ma, pv = f["mirova_alerta"], f["publica_via"]
    cat = ("sin_tabla" if ma is None else "solo_mirova" if ma and not pv else "solo_via" if pv and not ma
           else "ambos" if ma else "ninguno")
    pas.append({"volcan": "NevadosDeChillan", "dt": f["pasada"], "sensor": f["sensor"], "l1b": r["granule"],
                "version_publicada": r["product_version"], "cat": cat,
                "ref": {"mirova_alerta": ma, "mirova_vrp_mw": f["vrp_mirova"], "publicado_n_pix": r["n_anomalous_pixels"],
                        "publicado_vrp_mw": r["vrp_mw"], "publicado_celda_decisiva": cd}})
pas.sort(key=lambda p: p["dt"])
print(json.dumps({"descripcion": "S208 #1166: MODIS diurnas de Chillán, margen >= 0,6, desde 2026-10-31",
                  "fuente": "data/mirova_equivalent/NevadosDeChillan.json de main al 2026-12-01 ~20 UTC y tabla de Mirova-v1",
                  "pasadas": pas}, ensure_ascii=False, indent=1))
