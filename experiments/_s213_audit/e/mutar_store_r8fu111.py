# -*- coding: utf-8 -*-
"""Frente E S213: ¿el cierre «R8FU-111 se cierra con las pruebas del arreglo (#1177)» se cumple en la base?

R8FU-111 (Codex ronda 8): dos mutaciones de pipeline/store.py sobreviven a las pruebas de persistencia:
  M1: la clave del record se reduce a datetime_utc (deja de distinguir sensor);
  M4: el reemplazo automático acepta NRT sobre NRT (no sólo NRT -> Standard).
El acta de la ronda 8 (decisión 5) dice que «111 se cierra con las pruebas de la decisión 1» (#1177).

Instrumento: carga pipeline/store.py de la instantánea de main (e956bd923) en memoria, le aplica la mutación como
reemplazo de texto (sin tocar ningún archivo) y corre con pytest las pruebas de persistencia, incluida la del arreglo.
Pregunta 1: si la prueba no matara la mutación, ¿lo veríamos? Sí: pytest devuelve 0 (todo verde) con el mutante.
Pregunta 2: control positivo: la mutación M0 (el reemplazo nunca ocurre) tiene que matar pruebas (código 1), y la
corrida sin mutación tiene que dar 0. Si el reemplazo de texto no calza, el script lo dice y sale con 2.
Uso: python mutar_store_r8fu111.py <M0|M1|M4|NADA>
"""
import os, sys, types

MAIN = r"D:\vrp-trabajo\temporales\s213-audit\main"
TMP = r"D:\vrp-trabajo\temporales\s213-audit\e\pytest_tmp"
MUT = {
    "NADA": [],
    "M0": [('es_nrt_a_standard = (\n            existing.get("product_version") == "nrt"',
            'es_nrt_a_standard = False and (\n            existing.get("product_version") == "nrt"')],
    "M1": [('key = (record.get("datetime_utc"), record.get("sensor"))', 'key = (record.get("datetime_utc"),)'),
           ('(r.get("datetime_utc"), r.get("sensor")): i', '(r.get("datetime_utc"),): i')],
    "M4": [('and record.get("product_version") == "standard"\n        )',
            'and record.get("product_version") in ("standard", "nrt")\n        )')],
}
cual = sys.argv[1]
sys.path.insert(0, MAIN)
os.chdir(MAIN)
import pipeline  # noqa: E402
src = open(os.path.join(MAIN, "pipeline", "store.py"), encoding="utf-8").read()
for a, b in MUT[cual]:
    n = src.count(a)
    if n != 1:
        print(f"MUTACION {cual} NO CALZA: {n} apariciones de {a!r}")
        sys.exit(2)
    src = src.replace(a, b)
mod = types.ModuleType("pipeline.store")
mod.__file__ = os.path.join(MAIN, "pipeline", "store.py")
sys.modules["pipeline.store"] = mod
exec(compile(src, mod.__file__, "exec"), mod.__dict__)
pipeline.store = mod
import pytest  # noqa: E402
os.makedirs(TMP, exist_ok=True)
pruebas = ["tests/test_store_reemplazo_r8fu101_s209.py", "tests/test_store_append_record.py",
           "tests/test_first_processed_utc_s150.py"]
rc = pytest.main(["-q", "-p", "no:cacheprovider", f"--basetemp={TMP}\\{cual}", "-x", "--no-header", *pruebas])
print(f"MUTACION {cual}: pytest codigo {int(rc)} (0 = el mutante SOBREVIVE; 1 = lo matan)")
