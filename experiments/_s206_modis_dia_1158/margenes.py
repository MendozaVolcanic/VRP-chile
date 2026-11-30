"""S206 #1158: pasadas MODIS diurnas por margen de la celda decisiva (contraste / umbral del máximo), según MIROVA."""
import json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
f = [x for x in json.load(open("regla_or_dia.json", encoding="utf-8")) if x["mirova_alerta"] is not None and x["margen_max"] is not None]
for lo, hi in ((0.8, 0.85), (0.85, 0.9), (0.9, 0.95), (0.95, 1.0), (1.0, 1.1), (1.1, 1.3), (1.3, 9)):
    g = [x for x in f if lo <= x["margen_max"] < hi]
    print(f"margen [{lo}, {hi}): {len(g):3d} pasadas; MIROVA alerta {sum(x['mirova_alerta'] for x in g)}; "
          f"vía publica {sum(x['publica_via'] for x in g)}")
