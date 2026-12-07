# S214: temperatura de brillo MIR (B22, con B21 donde satura) de la celda decisiva y el máximo del recorte nativo, en las
# 3 pérdidas, para descartar saturación (B22 satura cerca de 331 K, MODIS L1B UserGuide; con B21 de respaldo la vía no
# pierde el dato). Pregunta (1): daría T cerca o sobre 331 K si el foco saturara. (2) Lee la misma grilla de la vía.
# Uso: python bt_celda.py <artefacto s214>
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from pipeline import mirova_v750_codigo as MV
art = Path(sys.argv[1]); lam = MV.FAMILIAS["MODIS"]["lam_mir"]
for p in json.load(open(art / "s214_grillas.json", encoding="utf-8"))["pasadas"]:
    if p["cat"] != "solo_mirova":
        continue
    for v in p["versiones"]:
        if v.get("estado") != "ok":
            continue
        z = np.load(art / "grillas" / v["npz"]); cd = v["A"]["celda_decisiva"]
        t_celda = float(MV.radiancia_a_temperatura(np.array([z["m13g"][cd["fila"], cd["col"]]]), lam)[0])
        t_nat = float(np.nanmax(MV.radiancia_a_temperatura(z["nat_mir"], lam)))
        print(f"{p['dt']} {v['version']}: BT MIR celda decisiva {t_celda:.1f} K; máximo nativo en 30 km {t_nat:.1f} K; "
              f"sol cenit {json.loads(str(z['geom']))['solar_zenith']:.1f}, vista {json.loads(str(z['geom']))['sensor_zenith']:.1f}")
