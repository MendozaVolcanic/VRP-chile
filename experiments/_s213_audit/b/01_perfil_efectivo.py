# -*- coding: utf-8 -*-
"""Frente B, S213: valores EFECTIVOS de pipeline.profile por perfil (lo que el código lee, no lo que el YAML dice).

POR QUÉ: la técnica T2/T9 del protocolo (docs/PROTOCOLO_AUDITORIA_PROFUNDA.md l. 46-55 y 168-217) pide
resolver cada flag con `VRP_PROFILE=<p> python -c "import pipeline.profile as p; print(p.<FLAG>)"`,
porque una clave escrita en otra sección del YAML no da error: queda en su valor por defecto.

Instrumento: importa pipeline.profile desde la instantánea de main de la base (e956bd923) en un
subproceso por perfil, con cwd = la instantánea, y vuelca todo atributo en MAYÚSCULAS con tipo simple.

Las dos preguntas del instrumento:
1. Si un flag estuviera roto (mal escrito en el YAML), ¿se ve? Sí: el valor efectivo sale distinto del
   escrito; el inventario (02) compara contra ambos.
2. Si el instrumento estuviera muerto (import falla), ¿se ve distinto? Sí: el perfil sale con "ERROR" y
   0 atributos; el control positivo es que mirova_equivalent y guardia_k_modis difieran en
   ENABLE_V750_CODIGO_MIROVA / ENABLE_MODIS_CODIGO_MIROVA (producción la enciende, la guardia no).

USO: python 01_perfil_efectivo.py <ruta_instantanea_main> <salida.json>
"""
import json
import os
import subprocess
import sys

PERFILES = ["mirova_equivalent", "guardia_k_modis", "guardia_k_viirs", "experimental", "sombra_34",
            "sombra_codigo_mirova", "laboratorio"]

HIJO = r'''
import json, sys
import pipeline.profile as p
out = {}
for k in dir(p):
    if k.isupper():
        v = getattr(p, k)
        if isinstance(v, (bool, int, float, str)) or v is None:
            out[k] = v
        elif isinstance(v, (list, tuple)) and all(isinstance(x, (bool, int, float, str)) for x in v):
            out[k] = list(v)
        elif isinstance(v, dict):
            try:
                json.dumps(v); out[k] = v
            except Exception:
                out[k] = repr(v)[:200]
print(json.dumps(out))
'''


def main():
    raiz, salida = sys.argv[1], sys.argv[2]
    res = {}
    for perf in PERFILES:
        env = dict(os.environ, VRP_PROFILE=perf, PYTHONIOENCODING="utf-8")
        r = subprocess.run([sys.executable, "-c", HIJO], cwd=raiz, env=env, capture_output=True, text=True,
                           encoding="utf-8")
        if r.returncode != 0:
            res[perf] = {"ERROR": r.stderr[-800:]}
        else:
            res[perf] = json.loads(r.stdout.strip().splitlines()[-1])
        print(perf, "atributos:", len(res[perf]), "ERROR" if "ERROR" in res[perf] else "")
    # control positivo
    a, b = res.get("mirova_equivalent", {}), res.get("guardia_k_modis", {})
    for k in ("ENABLE_V750_CODIGO_MIROVA", "ENABLE_MODIS_CODIGO_MIROVA", "ENABLE_V375_CODIGO_MIROVA"):
        print("control", k, "produccion=", a.get(k), "guardia_k_modis=", b.get(k))
    with open(salida, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
