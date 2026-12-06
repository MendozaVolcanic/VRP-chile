# -*- coding: utf-8 -*-
"""Frente B, S213: ¿desde cuándo hay pasadas MODIS diurnas (dayflag 1 del .m) publicadas en los 11 Tier A?
Lo declarado: ficha SDA v1.71 (2026-11-22) «MODIS se procesa también de día en los 11 volcanes»; git: el flag
enable_daytime_modis: true entra en mirova_equivalent.yaml con f73ba3dba (2026-11-21 21:54 -0300).
Efectivo: fecha de cada record MODIS con dayflag 1 y su processed_utc / first_processed_utc (cuándo se escribió).
Pregunta 1: si el día se hubiera publicado antes del encendido, se ve en el histograma por fecha. Pregunta 2: total
de records MODIS leídos por volcán (0 = SIN DATO). Denominador: records MODIS en e956bd923, todo el archivo."""
import io, json, subprocess, sys
from collections import Counter
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
REPO = r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile"
TIER_A = ["Lascar", "PuyehueCordonCaulle", "Lastarria", "Isluga", "Tupungatito", "PlanchonPeteroa", "Chaiten",
          "Villarrica", "NevadosDeChillan", "Llaima", "Copahue"]
por_dia, primer_proc, alertas, ej = Counter(), Counter(), Counter(), []
for v in TIER_A:
    recs = json.loads(subprocess.run(["git", "-C", REPO, "show", f"e956bd923:data/mirova_equivalent/{v}.json"],
                                     capture_output=True).stdout.decode("utf-8"))["records"]
    m = [r for r in recs if str(r.get("sensor", "")).startswith("MODIS")]
    d = [r for r in m if (r.get("diag_codigo_mirova") or {}).get("dayflag") == 1]
    print(f"{v}: MODIS={len(m)} diurnos={len(d)}")
    for r in d:
        por_dia[str(r["datetime_utc"])[:10]] += 1
        primer_proc[str(r.get("first_processed_utc") or r.get("processed_utc") or "?")[:10]] += 1
        if (r.get("vrp_mw") or 0) > 0 and r.get("n_anomalous_pixels"):
            alertas[str(r["datetime_utc"])[:10]] += 1
            if len(ej) < 8:
                ej.append((v, r["datetime_utc"], r.get("vrp_mw"), r.get("distance_class"), r.get("solar_zenith_deg"),
                           r.get("first_processed_utc")))
print("\nrecords MODIS diurnos por fecha de pasada:")
for k in sorted(por_dia):
    print(" ", k, por_dia[k], "alertas:", alertas.get(k, 0))
print("\npor fecha de primer proceso:", dict(sorted(primer_proc.items())))
print("\nejemplos de alertas diurnas:", ej)
