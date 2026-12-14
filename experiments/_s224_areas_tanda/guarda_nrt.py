# -*- coding: utf-8 -*-
"""Espera mientras el NRT de producción (nrt.yml) esté en cola o corriendo, y en los minutos 09 a 12 de cada hora
(cuando se dispara, a los HH:10). POR QUÉ: el NRT usa el mismo EARTHDATA_TOKEN; una tanda nuestra a la vez con él
arriesga un bloqueo por abuso que apagaría producción. Copia de guarda_nrt.py de S223 (vrp-areas-otros) para Actions:
gh con GH_TOKEN del propio run (permiso actions: read) y caché en /tmp; si gh no responde, en vez de esperar sin fin,
cae a la ventana fija de S223 (ningún pedido empieza entre HH:08 y HH:35)."""
import json, os, subprocess, tempfile, time
from datetime import datetime, timezone

CACHE = os.path.join(tempfile.gettempdir(), "guarda_nrt_cache.json")


def nrt_activo():
    try:
        c = json.load(open(CACHE, encoding="utf-8"))
        if time.time() - c["t"] < 60:
            return c["activo"]
    except Exception:
        pass
    try:
        r = subprocess.run(["gh", "run", "list", "-R", "MendozaVolcanic/VRP-chile", "--workflow", "nrt.yml", "-L", "3",
                            "--json", "status"], capture_output=True, text=True, timeout=60)
        activo = any(x["status"] in ("in_progress", "queued", "waiting", "pending") for x in json.loads(r.stdout))
    except Exception:
        activo = None       # sin respuesta de gh: ventana fija
    try:
        json.dump({"t": time.time(), "activo": activo}, open(CACHE, "w", encoding="utf-8"))
    except Exception:
        pass
    return activo


def esperar():
    if os.environ.get("VRP_SIN_GUARDA") == "1":   # token del laboratorio (EARTHDATA_TOKEN_LAB): no comparte con el NRT
        return
    while True:
        m = datetime.now(timezone.utc).minute
        a = nrt_activo()
        if 9 <= m < 13 or a or (a is None and 8 <= m < 35):
            time.sleep(30)
            continue
        return
