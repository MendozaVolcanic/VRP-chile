# -*- coding: utf-8 -*-
"""Frente B, S213: números auxiliares del informe, para no transcribirlos a mano (regla S91).
(a) pasadas MODIS diurnas con alerta (vrp_mw > 0 y n_anomalous_pixels > 0) anteriores al encendido del día
    (2026-11-22 00:00 UTC) en los 11 Tier A, desde la copia de e956bd923 en el temporal; y cuántas se escribieron
    por primera vez el 2026-11-30 (barrido semanal de huecos).
(b) ficha SDA de e956bd923: largo de la línea de versión, cuántas «Versión anterior», cuántas «ver el historial; ver
    el historial».
Pregunta 2: (a) imprime records MODIS leídos; (b) imprime el número de líneas de la ficha."""
import io, json, os, subprocess, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
DATOS = r"D:\vrp-trabajo\temporales\s213-audit\b\data_base"
n_modis = n_ant = n_alert_ant = n_3011 = n_alert_3011 = 0
for f in sorted(os.listdir(DATOS)):
    for r in json.load(open(os.path.join(DATOS, f), encoding="utf-8"))["records"]:
        if not str(r.get("sensor", "")).startswith("MODIS"):
            continue
        n_modis += 1
        if (r.get("diag_codigo_mirova") or {}).get("dayflag") != 1 or r["datetime_utc"] >= "2026-11-22":
            continue
        n_ant += 1
        al = (r.get("vrp_mw") or 0) > 0 and bool(r.get("n_anomalous_pixels"))
        n_alert_ant += al
        if str(r.get("first_processed_utc") or "").startswith("2026-11-30"):
            n_3011 += 1
            n_alert_3011 += al
print(f"(a) records MODIS leídos={n_modis}; diurnos anteriores al 2026-11-22={n_ant} (con alerta={n_alert_ant}); "
      f"de ellos escritos por primera vez el 2026-11-30={n_3011} (con alerta={n_alert_3011})")
REPO = r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile"
fic = subprocess.run(["git", "-C", REPO, "show", "e956bd923:docs/FICHA_SDA_VRP_CHILE.md"], capture_output=True
                     ).stdout.decode("utf-8").splitlines()
l7 = next(l for l in fic if l.startswith("**Identificador interno:**"))
print(f"(b) ficha: {len(fic)} líneas; línea de versión: {len(l7)} caracteres, «Versión anterior»={l7.count('Versión anterior')}, "
      f"«ver el historial; ver el historial»={l7.count('ver el historial; ver el historial')}")
