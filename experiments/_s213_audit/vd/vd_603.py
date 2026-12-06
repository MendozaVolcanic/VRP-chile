# -*- coding: utf-8 -*-
"""VD 603: el lado (cumbre/lejos) segun el origen. Para cada pasada con record nuestro con posicion (d_mc y dc), etiqueta de MIROVA
pos (dentro del radio de MIROVA) o far_ref (fuera), compara:
  lado_vent  = dc (nuestra clasificacion: radio inner desde el ancla del vent)
  lado_centro= 'summit' si d_mc <= inner (nuestro punto medido desde el centro de MIROVA) si no 'far'
  lado_mirova= 'summit' si lab==pos, 'far' si lab==far_ref
Cuenta: (a) pasadas que cambian de lado al cambiar de origen; (b) de esas, cuantas coinciden con MIROVA con el centro y no con el vent
(y al reves); (c) con distancia de la TABLA (CONS) vs solo OCR. Tambien: 'publica' cambia?
P1 (si estuviera roto lo veria): control = todo record con dc y d_mc: lado_vent debe coincidir con lado_centro en la mayoria (cumbres cerca del centro).
Uso: vd_603.py RECORDS_CSV"""
import sys, csv, collections
from pathlib import Path
BASE = Path(r"D:/vrp-trabajo/temporales/s213-audit/vd/base")
sys.path.insert(0, str(BASE)); sys.path.insert(0, str(BASE / "scripts"))
import banco_paridad as bp
inner = bp.inner_desde_html()
rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))
print("inner_radius_km (index.html):", inner)
tot = collections.Counter(); cam = []
for r in rows:
    if not r["dc"] or r["d_mc"] == "":
        continue
    d = float(r["d_mc"]); lado_c = "summit" if d <= inner[r["vol"]] else "far"
    tot["con_dc_y_dmc"] += 1
    tot["lado_vent=" + r["dc"] + "|centro=" + lado_c] += 1
    if lado_c != r["dc"]:
        cam.append((r, d, lado_c))
print("pasadas con dc y d_mc:", tot["con_dc_y_dmc"], "| cambian de lado al medir desde el centro de MIROVA:", len(cam))
por_vol = collections.Counter(r["vol"] for r, _, _ in cam)
print("por volcan:", dict(por_vol))
print("por etiqueta MIROVA:", dict(collections.Counter(r["lab"] for r, _, _ in cam)))
print("por perfil:", dict(collections.Counter(r["perfil"] for r, _, _ in cam)))
for r, d, lc in sorted(cam, key=lambda x: x[0]["dt"]):
    lm = {"pos": "summit", "far_ref": "far"}.get(r["lab"], "-")
    print(f'{r["dt"]} {r["vol"]:20s} {r["sensor"]:17s} lab={r["lab"]:13s} dc(vent)={r["dc"]:6s} centro={lc:6s} d_mc={d:6.2f} inner={inner[r["vol"]]:4.1f} tabla={r["dist_ref_tabla"] or "-":>6s} mirova={lm:6s} pub={r["pub"]} pc_vrp={r["pc_vrp"]}')
con = [(r, lc) for r, d, lc in cam if r["lab"] in ("pos", "far_ref")]
ok_c = sum(1 for r, lc in con if lc == {"pos": "summit", "far_ref": "far"}[r["lab"]])
ok_v = sum(1 for r, lc in con if r["dc"] == {"pos": "summit", "far_ref": "far"}[r["lab"]])
print(f"entre los {len(con)} que cambian y MIROVA tiene lado: coincide con MIROVA el centro en {ok_c}, el vent en {ok_v}")
con_t = [(r, lc) for r, lc in con if r["dist_ref_tabla"]]
print(f"  con distancia de la tabla (CONS): {len(con_t)}; el centro coincide en {sum(1 for r, lc in con_t if lc == {'pos':'summit','far_ref':'far'}[r['lab']])}")
