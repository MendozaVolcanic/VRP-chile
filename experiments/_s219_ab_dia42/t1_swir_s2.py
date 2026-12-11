# -*- coding: utf-8 -*-
"""S219 A/B del día en los 42: escenas Sentinel-2 L1C de la semana, piso A de la capa SWIR, máscaras guardadas.

POR QUÉ: la vara del preregistro (sección 4 y 5) juzga cada alerta diurna en un disco de 3 km en torno a su posición,
con el piso A (swir/detector_piso_a.py, Massimetti et al. 2020) sin cambios. Como las alertas no se conocen al correr
esto, se guardan por escena las máscaras de dato válido, nube y píxel caliente de una caja de 10 km de semilado, y el
juicio se hace después (t3_juzgar.py). Usa el lector y el detector del repo tal cual (rama s219-ab-dia42 = origin/main).

Uso: python -I t1_swir_s2.py <raiz_del_worktree> <carpeta_salida>
"""
import io
import json
import sys
import time
import traceback
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
RAIZ, SALIDA = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(RAIZ))

import numpy as np  # noqa: E402
import yaml  # noqa: E402

from swir import detector_piso_a, lector_s2  # noqa: E402
from swir.correr import _limpio  # noqa: E402

VOLCANES = ["Guallatiri", "Irruputuncu", "Ollague", "SanPedro", "SanJose", "LagunaDelMaule", "NevadoDeLongavi",
            "Callaqui", "CarranLosVenados", "MacaCay", "Osorno", "Hudson", "NevadosDeChillan"]
DESDE, HASTA = "2026-11-26", "2026-12-03"   # semana más el día siguiente al último (preregistro §4)
SEMILADO_KM = 10.0                            # preregistro §4

cat = {v["name"]: v for v in yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]}
SALIDA.mkdir(parents=True, exist_ok=True)
indice_path = SALIDA / "indice.json"
indice = json.loads(indice_path.read_text(encoding="utf-8")) if indice_path.exists() else {}

for nombre in VOLCANES:
    v = {"nombre": nombre, "lat": float(cat[nombre]["lat"]), "lon": float(cat[nombre]["lon"]), "semilado_km": SEMILADO_KM}
    try:
        items = lector_s2.buscar(v, DESDE, HASTA)
    except Exception as exc:
        print(f"{nombre}: FALLA BUSQUEDA {_limpio(exc)}")
        indice.setdefault(nombre, {})["_falla_busqueda"] = _limpio(exc)
        continue
    print(f"{nombre}: {len(items)} escenas")
    for it in items:
        clave = it["id_escena"]
        if clave in indice.get(nombre, {}) and indice[nombre][clave].get("ok"):
            continue
        t0 = time.time()
        reg = {"fecha_utc": it["fecha_utc"], "baseline": it.get("baseline"), "nubosidad_tesela": it.get("nubosidad_tesela"),
               "tesela": it.get("tesela"), "ok": False}
        try:
            esc = lector_s2.leer(it, v)
            r = detector_piso_a.ejecutar(esc.nir, esc.swir1, esc.swir2, esc.valido)
            rotulo = esc.nube_rotulo if esc.nube_rotulo is not None else esc.nube
            npz = SALIDA / f"{nombre}__{clave}.npz"
            np.savez_compressed(npz, valido=np.asarray(esc.valido, bool), caliente=np.asarray(r.caliente, bool),
                                nube=(np.asarray(rotulo, bool) if rotulo is not None else np.zeros((0, 0), bool)),
                                transform=np.asarray(esc.transform, float))
            reg.update(ok=True, fecha_utc=esc.fecha_utc, crs=esc.crs, npz=npz.name, con_nube=rotulo is not None,
                       n_caliente_caja=int(np.asarray(r.caliente, bool).sum()), pix_validos=int(np.asarray(esc.valido).sum()),
                       pix_total=int(np.asarray(esc.valido).size), avisos=esc.meta.get("avisos"),
                       segundos=round(time.time() - t0, 1))
        except Exception as exc:
            reg["error"] = _limpio(exc)
            reg["traza"] = traceback.format_exc(limit=2)[-600:]
        indice.setdefault(nombre, {})[clave] = reg
        indice_path.write_text(json.dumps(indice, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"  {clave} {reg['fecha_utc']} ok={reg['ok']} caliente={reg.get('n_caliente_caja')} "
              f"err={reg.get('error', '')[:120]} {reg.get('segundos')}s")
indice_path.write_text(json.dumps(indice, indent=1, ensure_ascii=False), encoding="utf-8")
print("FIN")
