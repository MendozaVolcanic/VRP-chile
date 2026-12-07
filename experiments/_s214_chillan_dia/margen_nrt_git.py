# S214: margen de la celda decisiva de la versión NRT (la que lee MIROVA desde LANCE) de las pérdidas MODIS diurnas de
# Chillán, leído del record tal como quedó en el commit del NRT (commits de experiments/_s213_audit/vd/salidas/
# vd_nrt_605b.txt). La del 2026-11-13 12:55 nunca tuvo NRT en el store: entró ya Standard con el barrido del 30-nov.
# Pregunta (1) del instrumento: puede dar cualquier margen, también > 1 (alerta). (2) Lee el campo que escribe la vía
# (diag_codigo_mirova.s1.celda_decisiva) del commit exacto; controla product_version.
# Uso: python margen_nrt_git.py  (desde la raíz de un checkout del repo)
import json
import subprocess

CASOS = [("2026-11-29 21:50", "MODIS_AQUA", "5cefcbde2"), ("2026-11-30 20:50", "MODIS_AQUA", "8ceaa20b3"),
         ("2026-11-13 12:55", "MODIS_TERRA", "c087c31d4")]
for dt, sensor, commit in CASOS:
    txt = subprocess.run(["git", "show", f"{commit}:data/mirova_equivalent/NevadosDeChillan.json"],
                         capture_output=True, check=True).stdout.decode("utf-8")
    for r in json.loads(txt)["records"]:
        if r["datetime_utc"][:16] == dt and r["sensor"] == sensor:
            cd = ((r.get("diag_codigo_mirova") or {}).get("s1") or {}).get("celda_decisiva")
            print(dt, sensor, commit, r.get("product_version"), r["granule"], "npix", r["n_anomalous_pixels"],
                  "celda_decisiva", cd)
