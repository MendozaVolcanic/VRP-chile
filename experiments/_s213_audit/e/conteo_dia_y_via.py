# -*- coding: utf-8 -*-
"""Frente E S213: dos cierres de la bitácora contra los datos de la base (main e956bd923).

Cierre 1 (tasks/LOOP_OBJETIVOS.md l. 963 en fcca5106e, escrito en S189, 2026-11-16): «No hay records VIIRS de día en
ningún conjunto (el día está cerrado, #813)». Se cuenta en producción (data/mirova_equivalent, 11 Tier A y los demás
JSON de esa carpeta) y en la sombra de los 34 (data/sombra_34) cuántos records VIIRS tienen dayflag 1 o ángulo cenital
solar < 90°, y desde qué fecha. Y lo mismo en MODIS como control positivo: el día de MODIS se abrió el 2026-11-21
(S193), así que MODIS TIENE que dar records de día; si da 0, el instrumento no ve el día y el cero de VIIRS no vale.

Cierre 2 (LOOP_OBJETIVOS l. 1389, S182): «era FALSO que los 34 de la vista preliminar siguieran con K:
data/sombra_34/ son ... todos de la vía». Se cuenta via_codigo_mirova True/False/ausente en data/sombra_34.

Pregunta 1: si hubiera records VIIRS de día, ¿los veríamos? Sí, por dayflag y por solar_zenith_deg (dos lecturas
independientes). Pregunta 2: control positivo MODIS (arriba). Denominador: todos los records de cada carpeta en e956bd923.
"""
import io, json, os, subprocess, sys
from collections import Counter, defaultdict
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
REPO = r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile"
MAIN = "e956bd92364a2f460b7097304c1cad1003b9fc8d"
ENV = {**os.environ, "MSYS_NO_PATHCONV": "1"}


def git(*a):
    return subprocess.run(["git", "-C", REPO, *a], capture_output=True, text=True, encoding="utf-8", env=ENV).stdout


def familia(s):
    s = s or ""
    return "MODIS" if s.startswith("MODIS") else ("VIIRS750" if s.endswith("_750") else ("VIIRS375" if s.startswith("VIIRS") else s))


for carpeta in ("data/mirova_equivalent", "data/sombra_34"):
    archivos = [p for p in git("ls-tree", "-r", "--name-only", MAIN, carpeta).split("\n") if p.endswith(".json")]
    tot = Counter(); dia_flag = Counter(); dia_sza = Counter(); primera = {}; via = Counter(); alert_dia = Counter()
    ejemplos = defaultdict(list)
    for p in archivos:
        try:
            d = json.loads(git("show", f"{MAIN}:{p}"))
        except Exception as e:  # noqa: BLE001
            print(f"  no se pudo leer {p}: {e}"); continue
        recs = d.get("records", []) if isinstance(d, dict) else []
        for r in recs:
            f = familia(r.get("sensor"))
            tot[f] += 1
            via[(f, r.get("via_codigo_mirova"))] += 1
            dg = r.get("diag_codigo_mirova") or {}
            es_flag = dg.get("dayflag") == 1
            sza = r.get("solar_zenith_deg")
            es_sza = sza is not None and sza < 90
            if es_flag:
                dia_flag[f] += 1
            if es_sza:
                dia_sza[f] += 1
                t = r.get("datetime_utc", "")
                if f not in primera or t < primera[f]:
                    primera[f] = t
                if (r.get("vrp_mw") or 0) > 0:
                    alert_dia[f] += 1
                    if len(ejemplos[f]) < 3:
                        ejemplos[f].append((os.path.basename(p), t, r.get("sensor"), r.get("vrp_mw"), sza))
    print(f"== {carpeta} ({len(archivos)} JSON) en {MAIN[:9]}")
    for f in sorted(tot):
        print(f"  {f}: records {tot[f]}; de día por dayflag {dia_flag[f]}; por cenital solar < 90° {dia_sza[f]}; "
              f"con vrp_mw > 0 de día {alert_dia[f]}; el más antiguo de día {primera.get(f, '-')}")
        for e in ejemplos[f]:
            print(f"     ejemplo: {e}")
    print("  via_codigo_mirova por familia:", dict(sorted(((f'{a}:{b}'), n) for (a, b), n in via.items())))
