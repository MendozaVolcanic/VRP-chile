# -*- coding: utf-8 -*-
"""S220 día en los 42: cuánto aportó Landsat a la vara (etiquetas con y sin Landsat).

POR QUÉ: Landsat se agregó a la vara porque en S219 8 de 15 SIN DATO no tenían escena Sentinel-2. Este script compara
el juicio completo (juicio.json, Sentinel-2 y Landsat) con el juicio sólo con Sentinel-2 (juicio.json de una carpeta
donde t3_juzgar.py corrió con los índices de Sentinel-2 solos) y cuenta cuántas etiquetas cambia Landsat.
Uso: python -I t6_aporte_landsat.py <juicio_completo.json> <juicio_solo_s2.json>
"""
import io
import json
import sys
from collections import Counter

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
comp, solo = (json.load(open(p, encoding="utf-8")) for p in sys.argv[1:3])
for grupo in ("alertas", "chillan", "s219"):
    a = {x["id"]: x["etiqueta"] for x in comp.get(grupo, [])}
    b = {x["id"]: x["etiqueta"] for x in solo.get(grupo, [])}
    cambios = Counter((b[k], a[k]) for k in a if a[k] != b.get(k))
    print(f"{grupo}: {len(a)} alertas; con Landsat {dict(Counter(a.values()))}; sólo Sentinel-2 {dict(Counter(b.values()))}; "
          f"cambios (sólo S2 -> con Landsat) {dict(cambios)}")
