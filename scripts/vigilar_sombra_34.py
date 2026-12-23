"""S172: aviso de vigilancia ciega de la sombra de los 34 (.github/workflows/sombra-34.yml).

POR QUÉ. Un vigilante ciego no da error, da VERDE (S156). Si la sombra de los 34 deja de correr (el cron no dispara,
alguien desactiva el workflow, el token vence, un volcán sale de la matriz) o corre sin escribir nada, nadie lo nota:
la revisión por job (scripts/revisar_sombra.py) sólo actúa cuando el job corre. Este script lo corre otro workflow
(.github/workflows/vigilancia-sombra-34.yml) con su propio cron y, si algún volcán no tiene datos frescos, el
workflow abre un issue.

QUÉ ES «FRESCO» (S214, auditoría S213 F-801): el JSON data/sombra_34/<Volcán>.json tiene, para cada familia de sensor
VIIRS (VIIRS 375 y VIIRS 750, por separado), al menos un record de la vía (`via_codigo_mirova` es True) del perfil
sombra_34 (`regimen.perfil`) cuya PASADA (`datetime_utc`) cae dentro de las últimas --horas (48 por defecto: una
corrida diaria que llega con horas de atraso no dispara; dos días sin pasadas sí). La lista de volcanes sale de la
matriz del workflow de la sombra, no de una copia. Un volcán que sale de la matriz deja de vigilarse; por eso
tests/test_sombra_34_s172.py amarra la matriz a volcanoes.yaml menos nrt.yml.
POR QUÉ la pasada y no `processed_utc`: pipeline/store.py reescribe `processed_utc` cuando el Standard reemplaza al
NRT, días después de la pasada (en la base de la auditoría, mediana 3,2 días). Medir la escritura daba «fresco» a un
volcán que no veía nada nuevo.
POR QUÉ por familia: con una sola cuenta, un sensor callado no se ve si otro habla. El 4 y 5-dic-2026 hubo 0 pasadas
MODIS en los 42 y la vigilancia dijo OK. VIIRS 375 y VIIRS 750 son productos distintos de NASA (pueden faltar por
separado) y cada uno abre issue. MODIS se mide igual pero sólo AVISA (línea «AVISO MODIS» y lista `avisos` del JSON),
sin cambiar el veredicto: hoy MODIS es sólo Aqua, con huecos de NASA conocidos (#1196), y si su falta abre issue es
decisión de Nicolás (VEREDICTO F-801). En los 42 JSON de la base el mayor hueco entre pasadas VIIRS de un mismo
volcán fue 23,7 h, la mitad del umbral (D:/vrp-trabajo/temporales/s214-vigilancia/f801/huecos_por_familia_salida.txt).

PASADAS PERDIDAS (S235, #1396). Un volcán puede estar fresco y haber perdido una pasada: NASA cortó una descarga y las
corridas siguientes tampoco la bajaron. data/cobertura/<Volcán>.json (scripts/cobertura_publicada.py) guarda cada
pasada no medida con la hora en que se publicó por primera vez (`desde_utc`) y la borra cuando una corrida posterior la
mide. Con --cobertura, una entrada que lleva más de 30 h así ya resistió al menos un reintento (la sombra corre una o
dos veces al día) y el veredicto es PERDIDA, que abre su propio issue. POR QUÉ 30 h: del 6 al 23-dic-2026 ninguna
entrada de los 42 pasó de 20 h, y en los 11 del NRT, con caídas reales de NASA, dos pasaron de 26 h y ninguna de 30.
Sólo se miran los días de la ventana de la sombra (8 días): lo más viejo ya no lo reintenta ella sino el barrido semanal.
Cuenta también MODIS: aquí no es un hueco del catálogo sino una pasada que existía y no se pudo bajar.
Una cobertura ausente o ilegible también es PERDIDA: quien no puede leer su insumo no puede decir OK.

CUÁNDO EMPIEZA: no antes de --horas después de max(2026-11-03, --alta). --alta es la fecha en que el workflow de la
sombra llegó a main (el workflow de vigilancia la pide a la API de GitHub); sin ella, se usa sólo el 2026-11-03.
Antes de eso imprime ESPERA y no hay issue.

Salida: imprime el veredicto (ESPERA, OK, PERDIDA o CIEGA; CIEGA manda), el detalle y los avisos MODIS; con --salida, el mismo veredicto en JSON. Sale 0 en
ESPERA y OK, 1 en CIEGA y PERDIDA. Un insumo ilegible no termina en traceback: cuenta como ciego para ese volcán.

Uso: python scripts/vigilar_sombra_34.py [--dir data/sombra_34] [--workflow .github/workflows/sombra-34.yml]
       [--ahora AAAA-MM-DDTHH:MM:SSZ] [--alta AAAA-MM-DDTHH:MM:SSZ] [--horas 48] [--cobertura data/cobertura]
       [--salida veredicto.json]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml

FECHA_MINIMA = datetime(2026, 11, 3, tzinfo=timezone.utc)   # la de scripts/ventana_sombra.py
PERFIL = "sombra_34"


def _utc(texto):
    if not texto:
        return None
    try:
        t = datetime.fromisoformat(str(texto).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def volcanes_de_la_matriz(ruta_workflow):
    y = yaml.safe_load(Path(ruta_workflow).read_text(encoding="utf-8"))
    return list(y["jobs"]["process"]["strategy"]["matrix"]["volcano"])


# Familias que abren issue si callan más de --horas, y la que sólo avisa (ver el docstring, F-801).
FAMILIAS_VIGILADAS = ("VIIRS375", "VIIRS750")
FAMILIA_AVISO = "MODIS"


def familia(nombre):
    """Copia de scripts/revisar_sombra.py::familia (A48): la prueba de pasos reales del workflow copia sólo este
    script, así que no puede importarla; tests/test_vigilancia_por_pasada_s214.py exige que clasifiquen igual."""
    s = str(nombre or "")
    if s.startswith("MODIS"):
        return "MODIS"
    if s.startswith("VIIRS"):
        return "VIIRS750" if s.endswith("_750") else "VIIRS375"
    return None


def ultimas_pasadas(ruta_json):
    """({familia: datetime_utc de la pasada más reciente de un record de la vía del perfil}, motivo si no hay)."""
    p = Path(ruta_json)
    if not p.exists():
        return {}, "sin archivo"
    try:
        datos = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return {}, f"archivo ilegible ({type(e).__name__})"
    regs = datos.get("records") if isinstance(datos, dict) else None
    if not isinstance(regs, list):
        return {}, "sin lista `records`"
    mejor = {}
    for r in regs:
        if not isinstance(r, dict) or r.get("via_codigo_mirova") is not True:
            continue
        reg = r.get("regimen")
        if not isinstance(reg, dict) or reg.get("perfil") != PERFIL:
            continue
        f = familia(r.get("sensor"))
        t = _utc(r.get("datetime_utc"))
        if f is not None and t is not None and (f not in mejor or t > mejor[f]):
            mejor[f] = t
    return mejor, (None if mejor else "ningún record de la vía del perfil sombra_34")


HORAS_PERDIDA = 30     # ver el docstring, PASADAS PERDIDAS
DIAS_VENTANA = 8       # la de scripts/ventana_sombra.py: hoy y 7 días atrás


def pasadas_perdidas(dir_cobertura, volcan, ahora, horas=HORAS_PERDIDA):
    """Entradas no medidas de la ventana publicadas hace más de `horas`. Un insumo que no se puede leer es una entrada."""
    malo = lambda m: [{"volcano": volcan, "plataforma": None, "fecha": None, "pasadas": [], "desde_utc": None, "motivo": m}]
    try:
        entradas = json.loads((Path(dir_cobertura) / f"{volcan}.json").read_text(encoding="utf-8"))["no_medidas"]
        if not isinstance(entradas, list):
            return malo("cobertura sin lista `no_medidas`")
        out = []
        for e in entradas:
            dia = datetime.strptime(e["fecha"], "%Y-%m-%d").date()
            desde = _utc(e["desde_utc"])
            if desde is None:
                return malo("cobertura con `desde_utc` ilegible")
            if (ahora.date() - dia).days >= DIAS_VENTANA or ahora - desde <= timedelta(hours=horas):
                continue
            out.append({"volcano": volcan, "plataforma": e["plataforma"], "fecha": e["fecha"], "motivo": e["motivo"],
                        "pasadas": [p["minuto"] for p in e.get("pasadas") or []], "desde_utc": e["desde_utc"]})
        return out
    except FileNotFoundError:
        return malo("sin archivo de cobertura")
    except (OSError, ValueError, KeyError, TypeError) as e:
        return malo(f"cobertura ilegible ({type(e).__name__})")


def vigilar(dir_datos, volcanes, ahora, horas=48, alta=None, dir_cobertura=None):
    inicio = max(FECHA_MINIMA, alta or FECHA_MINIMA) + timedelta(hours=horas)
    out = {"ahora": ahora.strftime("%Y-%m-%dT%H:%M:%SZ"), "horas": horas,
           "vigila_desde": inicio.strftime("%Y-%m-%dT%H:%M:%SZ"), "n_volcanes": len(volcanes), "ciegos": [], "perdidas": []}
    if not volcanes:
        out["veredicto"] = "CIEGA"
        out["ciegos"].append({"volcano": None, "motivo": "la matriz del workflow de la sombra no trae volcanes"})
        return out
    if ahora < inicio:
        out["veredicto"] = "ESPERA"
        return out
    corte = ahora - timedelta(hours=horas)
    out["avisos"] = []
    for v in volcanes:
        ult, motivo = ultimas_pasadas(Path(dir_datos) / f"{v}.json")
        if not ult:
            out["ciegos"].append({"volcano": v, "familia": None, "motivo": motivo, "ultimo": None})
            continue
        for f in FAMILIAS_VIGILADAS + (FAMILIA_AVISO,):
            t = ult.get(f)
            if t is not None and t >= corte:
                continue
            item = {"volcano": v, "familia": f, "ultimo": t.strftime("%Y-%m-%dT%H:%M:%SZ") if t else None,
                    "motivo": (f"última pasada {f} hace más de {horas:g} h" if t else f"ninguna pasada {f}")}
            out["avisos" if f == FAMILIA_AVISO else "ciegos"].append(item)
        if dir_cobertura is not None:
            out["perdidas"] += pasadas_perdidas(dir_cobertura, v, ahora)
    out["veredicto"] = "CIEGA" if out["ciegos"] else "PERDIDA" if out["perdidas"] else "OK"
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="data/sombra_34")
    ap.add_argument("--workflow", default=".github/workflows/sombra-34.yml")
    # VIGILAR_SOMBRA_34_AHORA: sólo para que la prueba ejecute el paso real del workflow con un reloj fijo (VS34-02)
    ap.add_argument("--ahora", default=os.environ.get("VIGILAR_SOMBRA_34_AHORA") or None)
    ap.add_argument("--alta", default=None)
    ap.add_argument("--horas", type=float, default=48)
    ap.add_argument("--cobertura", default=None, help="carpeta de data/cobertura; sin ella no se miran pasadas perdidas")
    ap.add_argument("--salida", default=None)
    a = ap.parse_args(argv)
    ahora = _utc(a.ahora) if a.ahora else datetime.now(timezone.utc)
    if ahora is None:
        print("ERROR: --ahora ilegible", file=sys.stderr)
        return 2
    try:
        volcanes = volcanes_de_la_matriz(a.workflow)
    except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError) as e:
        print(f"CIEGA: no se pudo leer la matriz de {a.workflow} ({type(e).__name__})")
        volcanes = []
    d = vigilar(a.dir, volcanes, ahora, a.horas, _utc(a.alta), a.cobertura)
    print(f"{d['veredicto']}: {len(volcanes)} volcanes, vigila desde {d['vigila_desde']}, ventana {a.horas:g} h")
    for c in d["ciegos"]:
        print(f"  - {c['volcano']}: {c['motivo']}" + (f" (último {c['ultimo']})" if c.get("ultimo") else ""))
    if d["perdidas"]:
        print(f"PASADAS PERDIDAS: {len(d['perdidas'])} (no medidas hace más de {HORAS_PERDIDA} h)")
        for c in d["perdidas"]:
            print(f"  - {c['volcano']}: {c['plataforma'] or ''} {', '.join(c['pasadas']) or c['fecha'] or ''} {c['motivo']}"
                  + (f" (desde {c['desde_utc']})" if c["desde_utc"] else ""))
    if d.get("avisos"):
        print(f"AVISO {FAMILIA_AVISO}: {len(d['avisos'])} de {len(volcanes)} volcanes sin pasada {FAMILIA_AVISO} en "
              f"{a.horas:g} h (no abre issue: el umbral {FAMILIA_AVISO} lo decide Nicolás)")
        for c in d["avisos"]:
            print(f"  - {c['volcano']}: {c['motivo']}" + (f" (último {c['ultimo']})" if c.get("ultimo") else ""))
    if a.salida:
        Path(a.salida).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    return 1 if d["veredicto"] in ("CIEGA", "PERDIDA") else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")   # el detalle lleva tildes; en Windows la consola no es UTF-8
    sys.exit(main())
