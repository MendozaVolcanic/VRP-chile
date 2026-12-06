# -*- coding: utf-8 -*-
"""Frente B, S213: los dos casos de R8FU-103 que el acta de la ronda 11 (decisión 3) declara «publicados».

POR QUÉ: el acta (docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA11_2026-12-06.md, l. 57 y 95 en e956bd923) declara que dos
alertas nacidas con el Standard donde MIROVA dijo RUTINA se dejan publicadas. Lo declarado se contrasta con el JSON
publicado en la base (git show e956bd923:data/mirova_equivalent/<volcán>.json), no con el texto.

Pregunta 1: si los casos no estuvieran publicados, ¿se vería? Sí: vrp_mw 0, sin n_anomalous_pixels o sin record.
Pregunta 2: si el lector estuviera muerto, ¿se vería distinto? Sí: imprime el total de records leídos; 0 records o
un JSON ilegible salen como SIN DATO. Control: el número total de records por archivo.

USO: python 04_casos_r8fu103.py
"""
import io
import json
import subprocess
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
REPO = r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile"
CASOS = [("Lascar", "2026-11-08", "08:0"), ("NevadosDeChillan", "2026-11-28", "21:1")]  # fecha y hora por separado (formato del campo no supuesto)
for volc, dia, hora in CASOS:
    raw = subprocess.run(["git", "-C", REPO, "show", f"e956bd923:data/mirova_equivalent/{volc}.json"],
                         capture_output=True).stdout
    try:
        d = json.loads(raw.decode("utf-8"))
    except Exception as e:
        print(volc, "SIN DATO: JSON ilegible", e)
        continue
    recs = d.get("records", d)
    print(f"{volc}: {len(recs)} records en e956bd923")
    for r in recs:
        dt = str(r.get("datetime_utc", ""))
        if dt.startswith(dia) and hora in dt:
            pc = r.get("primary_cluster") or {}
            print("  ", r.get("datetime_utc"), r.get("sensor"), "product_version=", r.get("product_version"),
                  "vrp_mw=", r.get("vrp_mw"), "pc.vrp_mw=", pc.get("vrp_mw"), "n_anom=", r.get("n_anomalous_pixels"),
                  "distance_class=", r.get("distance_class"), "via=", r.get("via_codigo_mirova"),
                  "standard_alternativo=", r.get("standard_alternativo"))
