"""Frente C, medición C06: qué hace la vigilancia por plataforma (scripts/vigilar_plataformas.py::evaluar, base
e956bd923, la llama nrt-healthcheck.yml) el día después de que un satélite deja de entregar.

Se simula la ausencia quitando records de los JSON de producción de la base (data/mirova_equivalent de e956bd923,
copiados con git show a D:\\vrp-trabajo\\temporales\\s213-audit\\c\\me_base); no se toca el repositorio.
Pregunta 1: si la vigilancia no viera la muerte de Aqua, el escenario «Aqua muere» daría ok: se vería.
Pregunta 2: si el instrumento estuviera muerto (sin records), el escenario base daría caida_general; el control
positivo exige que el escenario base sobre los datos reales dé «ok» con Terra y Suomi NPP como ceses confirmados,
y que «NOAA-21 muere» dé alarma; si no, sale con código 2.
Ventana: records de los 11 Tier A hasta la base; «ahora» simulado indicado en cada escenario.
"""
import importlib.util
import io
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
RAIZ = r"D:\vrp-trabajo\temporales\s213-audit\main"
sys.path.insert(0, RAIZ)
spec = importlib.util.spec_from_file_location("vp", RAIZ + r"\scripts\vigilar_plataformas.py")
vp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vp)

regs = vp.cargar_registros(Path(r"D:\vrp-trabajo\temporales\s213-audit\c\me_base"))
ceses = vp.cargar_ceses(Path(RAIZ) / "scripts" / "ceses_esperados.json")
ultimo = max(t for _, t in regs)
print(f"records leídos: {len(regs)}; último datetime_utc: {ultimo}; ventana {vp.VENTANA_H} h")
print("records por sensor en los últimos 7 días:",
      dict(Counter(s for s, t in regs if t > ultimo - timedelta(days=7))))
print("último record por sensor:", {s: str(max(t for x, t in regs if x == s))[:16] for s in sorted(set(s for s, _ in regs))})

U = lambda *a: datetime(*a, tzinfo=timezone.utc)  # noqa: E731
AHORA = U(2026, 12, 6, 9, 0)


def resumen(nombre, registros, ahora):
    v = vp.evaluar(registros, ahora, ceses)
    print(f"\n[{nombre}] ahora={ahora:%Y-%m-%d %H:%M} -> estado={v['estado']} alarmas={v['alarmas']} "
          f"ceses_confirmados={[c['plataforma'] for c in v['ceses_confirmados']]} "
          f"pendientes={[c['plataforma'] for c in v['ceses_pendientes']]}")
    print("   conteo en ventana:", v["conteo"])
    return v


base = resumen("base real", regs, AHORA)
muerte = U(2026, 12, 5, 0, 0)
sin_aqua = [(s, t) for s, t in regs if not (s == "MODIS_AQUA" and t >= muerte)]
dias = {}
for h in (24, 48, 71, 73):
    dias[h] = resumen(f"Aqua muere el 2026-12-05 00:00, +{h} h", sin_aqua, muerte + timedelta(hours=h))
# Aqua pierde sólo las pasadas nocturnas (00 a 12 UTC) desde el 2026-12-03: pérdida parcial
parcial = [(s, t) for s, t in regs if not (s == "MODIS_AQUA" and t >= U(2026, 12, 3) and t.hour < 12)]
resumen("Aqua pierde sólo las pasadas nocturnas desde el 2026-12-03", parcial, AHORA)
# Aqua deja de entregar sólo en 10 de los 11 volcanes no se puede ver con un conteo global: se simula quitando
# todo Aqua salvo un volcán no es posible sin el volcán en la tupla; se deja como SIN DATO en el informe.
sin_n21 = [(s, t) for s, t in regs if not (s.startswith("VIIRS_NOAA21") and t >= muerte)]
n21 = resumen("NOAA-21 muere el 2026-12-05 00:00, +73 h", sin_n21, muerte + timedelta(hours=73))
# Cambio de versión de colección: un sensor nuevo con otro nombre (p. ej. si el código renombrara el sensor)
renom = [("MODIS_AQUA_C7" if s == "MODIS_AQUA" and t >= muerte else s, t) for s, t in regs]
resumen("Aqua sigue pero con un nombre de sensor desconocido (+73 h)", renom, muerte + timedelta(hours=73))
# Caída general: ninguna plataforma
resumen("todo calla desde el 2026-12-05 (token vencido o NASA caída), +73 h",
        [(s, t) for s, t in regs if t < muerte], muerte + timedelta(hours=73))
# MODIS entero muerto (Terra ya cesó y Aqua muere): ¿alarma?
resumen("MODIS entero sin records (Aqua muere), +73 h", sin_aqua, muerte + timedelta(hours=73))

ok_ctrl = (base["estado"] == "ok" and {"Terra", "Suomi NPP"} <= {c["plataforma"] for c in base["ceses_confirmados"]}
           and n21["estado"] == "alarma")
print("\nCONTROL POSITIVO:", "OK" if ok_ctrl else "FALLIDO")
if not ok_ctrl:
    sys.exit(2)
