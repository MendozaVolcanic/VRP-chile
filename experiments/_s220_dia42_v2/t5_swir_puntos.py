# -*- coding: utf-8 -*-
"""S220 día en los 42: escenas SWIR (Sentinel-2 o Landsat 8/9) centradas en cada alerta, piso A, máscaras guardadas.

POR QUÉ: en S219 la caja SWIR estaba centrada en el volcán (10 km de semilado) y 7 alertas lejanas quedaron fuera de
ella (SIN DATO). El preregistro S220 (secciones 5.2 y 5.4) centra una caja de 4 km de semilado en la posición de cada
alerta, así que el disco de juicio de 3 km cabe entero sea cual sea la distancia al volcán. Usa los lectores y el
detector del repo sin cambios (swir/lector_s2.py, swir/lector_landsat.py, swir/detector_piso_a.py). Como en S219, aquí
sólo se guardan por escena las máscaras de dato válido, nube y píxel caliente; el juicio lo hace t3_juzgar.py.

Corre en Actions en la rama de corrida (Landsat necesita USGS_USERNAME y USGS_M2M_TOKEN, que sólo viven allí) y,
para Sentinel-2, también en local. Sin reintentos en bucle (A71): un error queda anotado y el punto sigue.

Uso: python -I t5_swir_puntos.py <raiz_repo> <puntos.json> <carpeta_salida> --sensor s2|landsat [--shard i --n n]
"""
import argparse
import io
import json
import sys
import time
import traceback
from datetime import date, timedelta
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
p = argparse.ArgumentParser()
p.add_argument("raiz")
p.add_argument("puntos")
p.add_argument("salida")
p.add_argument("--sensor", choices=["s2", "landsat"], required=True)
p.add_argument("--shard", type=int, default=0)
p.add_argument("--n", type=int, default=1)
a = p.parse_args()
RAIZ, SALIDA = Path(a.raiz).resolve(), Path(a.salida)
sys.path.insert(0, str(RAIZ))

import numpy as np  # noqa: E402

from swir import detector_piso_a  # noqa: E402
from swir.correr import _limpio  # noqa: E402

SEMILADO_KM = 4.0   # preregistro 5.2: el disco de 3 km cabe entero

puntos = json.loads(Path(a.puntos).read_text(encoding="utf-8"))["puntos"]
mios = [pt for i, pt in enumerate(puntos) if i % a.n == a.shard]
SALIDA.mkdir(parents=True, exist_ok=True)
indice_path = SALIDA / f"indice_{a.sensor}_{a.shard}.json"
indice = json.loads(indice_path.read_text(encoding="utf-8")) if indice_path.exists() else {}

if a.sensor == "s2":
    from swir import lector_s2 as L
    cliente = None
else:
    from swir import lector_landsat as L
    cliente = L.ClienteM2M()   # SystemExit en voz alta si las credenciales vienen vacías
    cliente.entrar()

print(f"sensor={a.sensor} shard={a.shard}/{a.n} puntos={len(mios)}")
try:
    for pt in mios:
        pid = pt["id"]
        d = date.fromisoformat(pt["fecha"])
        desde, hasta = d.isoformat(), (d + timedelta(days=1)).isoformat()   # preregistro 5.2: día de la alerta o el siguiente
        v = {"nombre": f"{pt['volcan']}_{pid}", "lat": float(pt["lat"]), "lon": float(pt["lon"]), "semilado_km": SEMILADO_KM}
        reg_pt = indice.setdefault(pid, {"escenas": {}})
        try:
            items = L.buscar(v, desde, hasta) if a.sensor == "s2" else L.buscar(v, desde, hasta, cliente=cliente)
            reg_pt["busqueda_ok"] = True
            reg_pt.pop("busqueda_error", None)
        except Exception as exc:
            reg_pt["busqueda_ok"] = False
            reg_pt["busqueda_error"] = _limpio(exc)
            print(f"{pid} {pt['volcan']} {desde}: FALLA BUSQUEDA {reg_pt['busqueda_error'][:120]}")
            indice_path.write_text(json.dumps(indice, indent=1, ensure_ascii=False), encoding="utf-8")
            continue
        print(f"{pid} {pt['volcan']} {desde}..{hasta}: {len(items)} escenas")
        for it in items:
            clave = it["id_escena"]
            if reg_pt["escenas"].get(clave, {}).get("ok"):
                continue
            t0 = time.time()
            fb = str(it.get("fecha_utc") or it.get("fecha") or "")
            if len(fb) == 8 and fb.isdigit():   # Landsat: AAAAMMDD del id de la escena
                fb = f"{fb[:4]}-{fb[4:6]}-{fb[6:]}"
            reg = {"fecha_busqueda": fb, "ok": False}
            try:
                esc = L.leer(it, v) if a.sensor == "s2" else L.leer(it, v, cliente=cliente)
                r = detector_piso_a.ejecutar(esc.nir, esc.swir1, esc.swir2, esc.valido)
                rotulo = esc.nube_rotulo if esc.nube_rotulo is not None else esc.nube
                npz = SALIDA / f"{a.sensor}__{pid}__{clave}.npz"
                np.savez_compressed(npz, valido=np.asarray(esc.valido, bool), caliente=np.asarray(r.caliente, bool),
                                    nube=(np.asarray(rotulo, bool) if rotulo is not None else np.zeros((0, 0), bool)),
                                    transform=np.asarray(esc.transform, float))
                reg.update(ok=True, fecha_utc=esc.fecha_utc, crs=esc.crs, npz=npz.name, con_nube=rotulo is not None,
                           pixel_m=float(abs(esc.transform[1])), n_caliente_caja=int(np.asarray(r.caliente, bool).sum()),
                           pix_validos=int(np.asarray(esc.valido).sum()), pix_total=int(np.asarray(esc.valido).size),
                           segundos=round(time.time() - t0, 1))
            except Exception as exc:
                reg["error"] = _limpio(exc)
                reg["traza"] = traceback.format_exc(limit=2)[-600:]
            reg_pt["escenas"][clave] = reg
            indice_path.write_text(json.dumps(indice, indent=1, ensure_ascii=False), encoding="utf-8")
            print(f"   {clave} {reg.get('fecha_utc', reg['fecha_busqueda'])} ok={reg['ok']} caliente={reg.get('n_caliente_caja')} "
                  f"err={reg.get('error', '')[:120]} {reg.get('segundos')}s")
        indice_path.write_text(json.dumps(indice, indent=1, ensure_ascii=False), encoding="utf-8")
finally:
    if cliente is not None:
        cliente.salir()
indice_path.write_text(json.dumps(indice, indent=1, ensure_ascii=False), encoding="utf-8")
print("FIN")
