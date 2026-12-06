# -*- coding: utf-8 -*-
"""Frente B, S213: los records MODIS con dayflag 1 anteriores al encendido del día (2026-11-21 21:54 -0300) y la
fecha del primer record diurno por volcán, que es el inicio de la ventana diurna según la ficha v1.71 (historial,
l. 139 de docs/FICHA_SDA_VRP_CHILE.md en e956bd923). Pregunta 1: si no hubiera tempranos, la lista sale vacía.
Pregunta 2: imprime el total MODIS por volcán. Denominador: records MODIS de los 11 Tier A en e956bd923."""
import io, json, subprocess, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
REPO = r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile"
TIER_A = ["Lascar", "PuyehueCordonCaulle", "Lastarria", "Isluga", "Tupungatito", "PlanchonPeteroa", "Chaiten",
          "Villarrica", "NevadosDeChillan", "Llaima", "Copahue"]
for v in TIER_A:
    recs = json.loads(subprocess.run(["git", "-C", REPO, "show", f"e956bd923:data/mirova_equivalent/{v}.json"],
                                     capture_output=True).stdout.decode("utf-8"))["records"]
    d = sorted((r for r in recs if str(r.get("sensor", "")).startswith("MODIS")
                and (r.get("diag_codigo_mirova") or {}).get("dayflag") == 1), key=lambda r: r["datetime_utc"])
    primero = d[0]["datetime_utc"] if d else None
    print(f"{v}: diurnos={len(d)} primer diurno={primero}")
    for r in d:
        if str(r["datetime_utc"]) < "2026-10-01":
            dc = r.get("diag_codigo_mirova") or {}
            print("   TEMPRANO", r["datetime_utc"], r.get("sensor"), "sza=", r.get("solar_zenith_deg"), "sunglint=",
                  dc.get("sunglint"), "vrp_mw=", r.get("vrp_mw"), "motivo=", dc.get("motivo_vacio"),
                  "first_processed=", r.get("first_processed_utc"), "product_version=", r.get("product_version"))
