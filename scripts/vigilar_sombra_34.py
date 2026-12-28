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
entrada de los 42 pasó de 20 h. En los 11 del NRT, medidos hasta el 24-dic-2026 (S236), 9 pasadas de 336 pasaron de 30 h: ocho duraron 73 a 76 h y la de Tupungatito
(Aqua, 11-dic 21:15) seguía sin medir a las 144 h. Las 9 aparecieron unos 7 días después de la pasada, en días ya
cerrados sin fallas.
Cuenta también MODIS: aquí no es un hueco del catálogo sino una pasada que existía y no se pudo bajar.
También es PERDIDA un día sin ningún record de VIIRS 375 o de VIIRS 750 (verificador de #1418): un catálogo vacío o un
gránulo procesado sin record no dejan entrada no medida, y antes sólo los delataba el color de la corrida. POR QUÉ sólo
VIIRS: del 6 al 23-dic-2026 los 42 volcanes tuvieron las dos familias todos los días (0 huecos), mientras MODIS tuvo 137
días-volcán sin pasada por Aqua. El día se juzga 30 h después de cerrada su noche (12 UTC, como
scripts/revisar_sombra.py) y nunca antes del primer record del volcán.
HASTA CUÁNDO (S236, auditoría de Codex ronda 18: A-04, V18-A1-701, V18-A3-701; aprobado por Nicolás el 2026-12-24). La
sombra reintenta sólo 8 días, pero el barrido de los domingos mira hasta 30: mientras algo sin medir esté dentro de esos
30 días sigue siendo una pérdida y el issue no se cierra. Una entrada anotada cuando ya no alcanzará a cumplir 30 h
antes de salir de los 30 días avisa de inmediato. Lo que pasa los 30 días va aparte (`vencidas`): no se llama recuperado.
EL AVISO (--aviso, lo usa el paso «Open issue»). El cuerpo del issue se refresca cada día y separa pérdidas nuevas de las
que siguen pendientes; sólo se comenta cuando hay una nueva o una que ya no se medirá. Lo ya avisado viaja comprimido en
un comentario oculto del cuerpo (el script no guarda estado propio). El cuerpo no pasa de 60.000 caracteres (V18-A3-702).
LÍMITES. Un día sin MODIS por una causa que no sea una descarga o búsqueda fallida no avisa. `desde_utc` es por día y
plataforma: si una pasada se mide y otra del mismo día falla después, hereda la hora y puede avisar antes de las 30 h.
Un día sin record no tiene marca en el tablero: queda sólo en el issue. Si alguien cierra el issue a mano con pérdidas
pendientes, la corrida siguiente abre otro.
Una cobertura ausente o ilegible también es PERDIDA: quien no puede leer su insumo no puede decir OK.

LA PASADA QUE NASA OFRECIÓ Y NO DEJÓ RECORD (S245; ronda 19 de Codex, R19-A-01 y V19-A1-701; aprobado por Nicolás el
2026-12-27). Los preliminares usan desde hoy la misma regla que los 11 (párrafo siguiente): también cuenta la lista
`sin_record`, y no avisa la de borde ni la que midió el gránulo vecino. POR QUÉ: el satélite pasó, NASA publicó la imagen
y aquí no quedó nada; nadie sabe si había calor. Antes sólo se miraba `no_medidas`, y una pasada ya avisada que al volver
a bajarla no dejaba record salía de esa lista y el issue se cerraba diciendo «medida». Dos diferencias con los 11: una
cobertura sin cambios no avisa aquí (la sombra mide una vez al día y que se publique lo vigila vigilancia-cadencia.yml), y
con los records ilegibles lo anotado sigue faltando, sin vecino que lo excuse (el volcán ya sale como ciego). Medido el
2026-12-28, tras el barrido del domingo: 105 pasadas en `sin_record`, 86 de borde, 18 medidas por el vecino y 1 que avisaría
al cumplir 30 h (Michinmahuida, Aqua 2026-12-16 09:10: orilla de la franja y juntura de dos archivos a la vez). Por esa
clase de pasada, en los preliminares scripts/borde_pasada.py mira también el archivo anterior y el siguiente. Prueba:
tests/test_aviso_preliminares_ofrecidas_s245.py.

LOS 11 CON MIROVA (S237, --grupo 11; aprobado por Nicolás el 2026-12-25). El mismo aviso para los volcanes de nrt.yml:
una pasada que lleva más de 30 h sin medirse. Cuenta lo que está en `no_medidas` y también lo que NASA ofreció y no dejó
record (`sin_record` con motivo «otro» o «sin_explicacion»). POR QUÉ no se repite la regla de la sombra tal cual: en los
11, casi todo lo que pasó de 30 h en diciembre no era una pérdida. No avisa por:
  - una pasada de borde (scripts/borde_pasada.py): el satélite pasó de lado y no había volcán que medir;
  - una pasada ya medida con el gránulo vecino: NASA corta la órbita en archivos de 5 o 6 minutos y el volcán puede quedar
    en la juntura. Vale un record de la misma plataforma a 10 minutos o menos. En 750 m se exige además el record de 375 m
    de ese vecino: 750 m no pide un píxel a menos de 5 km del cráter, y su vecino puede haber visto sólo la ladera.
Un vecino que no alcanzó a medir la escena, o que tiene el cráter en su orilla (`crater_sin_posicion`), no cuenta. Las `sin_juicio`, anotadas antes de que existiera el motivo, esperan 8
días: en ese plazo las vuelve a leer el NRT o el barrido del domingo y reciben el suyo; si no, avisan. Insumo malo es aviso, no silencio: cobertura ausente, ilegible, sin la lista `sin_record` o sin cambios en más de
48 h (cada día cierra un día, así que cambia siempre: el mayor hueco de diciembre fue de 22 h), records ilegibles o matriz
vacía. No mira días sin VIIRS ni si el NRT corre: eso lo vigilan otros flujos. Prueba: tests/test_aviso_11_s237.py.

CUÁNDO EMPIEZA: no antes de --horas después de max(2026-11-03, --alta). --alta es la fecha en que el workflow de la
sombra llegó a main (el workflow de vigilancia la pide a la API de GitHub); sin ella, se usa sólo el 2026-11-03.
Antes de eso imprime ESPERA y no hay issue.

Salida: imprime el veredicto (ESPERA, OK, PERDIDA o CIEGA; CIEGA manda), el detalle y los avisos MODIS; con --salida, el mismo veredicto en JSON. Sale 0 en
ESPERA y OK, 1 en CIEGA y PERDIDA. Un insumo ilegible no termina en traceback: cuenta como ciego para ese volcán.

Uso: python scripts/vigilar_sombra_34.py [--dir data/sombra_34] [--workflow .github/workflows/sombra-34.yml]
       [--ahora AAAA-MM-DDTHH:MM:SSZ] [--alta AAAA-MM-DDTHH:MM:SSZ] [--horas 48] [--cobertura data/cobertura]
       [--salida veredicto.json] [--grupo 11]
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import zlib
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
CIERRE_NOCHE_UTC_H = 12   # = scripts/revisar_sombra.py::HORA_NOCHE_CERRADA_UTC
DIAS_VENTANA = 8       # la de scripts/ventana_sombra.py: hoy y 7 días atrás
DIAS_SEGUIMIENTO = 30  # = cobertura_publicada.VENTANA_DIAS y el alcance del barrido de los domingos
MAX_CUERPO = 60000     # caracteres; GitHub rechaza cuerpos más largos que 65536


def dias_sin_viirs(ruta_json, volcan, ahora, horas=HORAS_PERDIDA):
    """Días de los últimos 30 ya juzgables sin record de la vía en alguna familia VIIRS (ver el docstring)."""
    dias = {f: set() for f in FAMILIAS_VIGILADAS}
    try:
        for r in json.loads(Path(ruta_json).read_text(encoding="utf-8"))["records"]:
            f, t = familia(r.get("sensor")), _utc(r.get("datetime_utc"))
            if r.get("via_codigo_mirova") is True and (r.get("regimen") or {}).get("perfil") == PERFIL and t and f in dias:
                dias[f].add(t.date())
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return []          # un JSON ilegible ya lo marca ultimas_pasadas como ciego
    todos = set().union(*dias.values())
    out = []
    for k in range(DIAS_SEGUIMIENTO + 1):
        d = ahora.date() - timedelta(days=k)
        cierre = datetime(d.year, d.month, d.day, CIERRE_NOCHE_UTC_H, tzinfo=timezone.utc)
        if not todos or d < min(todos) or ahora - cierre <= timedelta(hours=horas):
            continue
        out += [{"volcano": volcan, "plataforma": f, "fecha": d.isoformat(), "pasadas": [], "desde_utc": None,
                 "motivo": "día sin ningún record"} for f in FAMILIAS_VIGILADAS if d not in dias[f]]
    return out


def _destino(dia, desde, ahora, horas):
    """A cuál de las tres listas de pasadas_perdidas va algo del día `dia` que falta desde `desde`: 0, 1 o 2."""
    # cobertura_publicada deja de publicarla al empezar el día `fecha` + 31
    sale = datetime(dia.year, dia.month, dia.day, tzinfo=timezone.utc) + timedelta(days=DIAS_SEGUIMIENTO + 1)
    if (ahora.date() - dia).days > DIAS_SEGUIMIENTO:
        return 1
    return 0 if ahora - desde > timedelta(hours=horas) or sale - desde <= timedelta(hours=horas) else 2


def pasadas_perdidas(dir_cobertura, volcan, ahora, horas=HORAS_PERDIDA):
    """(perdidas, vencidas, recientes): entradas no medidas de los últimos 30 días publicadas hace más de `horas`, las que
    ya salieron de esos 30 días y las que todavía no cumplen `horas`. Un insumo que no se puede leer es una pérdida.

    POR QUÉ: la pasada sigue sin medirse aunque la sombra (8 días) ya no la reintente; el barrido semanal mira hasta 30."""
    malo = lambda m: ([{"volcano": volcan, "plataforma": None, "fecha": None, "pasadas": [], "desde_utc": None, "motivo": m}], [], [])
    try:
        entradas = json.loads((Path(dir_cobertura) / f"{volcan}.json").read_text(encoding="utf-8"))["no_medidas"]
        if not isinstance(entradas, list):
            return malo("cobertura sin lista `no_medidas`")
        out, vencidas, recientes = [], [], []
        for e in entradas:
            dia = datetime.strptime(e["fecha"], "%Y-%m-%d").date()
            desde = _utc(e["desde_utc"])
            if desde is None:
                return malo("cobertura con `desde_utc` ilegible")
            destino = (out, vencidas, recientes)[_destino(dia, desde, ahora, horas)]
            destino.append({"volcano": volcan, "plataforma": e["plataforma"], "fecha": e["fecha"], "motivo": e["motivo"],
                            "pasadas": [p["minuto"] for p in e.get("pasadas") or []], "desde_utc": e["desde_utc"]})
        return out, vencidas, recientes
    except FileNotFoundError:
        return malo("sin archivo de cobertura")
    except (OSError, ValueError, KeyError, TypeError) as e:
        return malo(f"cobertura ilegible ({type(e).__name__})")


HORAS_CONGELADA = 48        # sólo para los 11: ver el docstring
MINUTOS_VECINO = 10
MOTIVO_SIN_RECORD = {"otro": "se bajó y no dejó record", "sin_explicacion": "NASA la ofreció y no quedó rastro",
                     "sin_juicio": "no dejó record y sigue sin saber por qué"}
# Con cualquier otro motivo_vacio la escena no se midió (pipeline/mirova_v750_codigo.py); el reflejo solar sí se miró.
VECINO_MEDIDO = (None, "sunglint")


def _minuto(texto):
    return datetime.strptime(str(texto)[:16], "%Y-%m-%d %H:%M")


def _pasadas_medidas(ruta_json):
    """{plataforma: {minutos con record que midió la escena y vio el cráter entero}}. Lanza si el archivo no se puede leer."""
    out = {}
    for r in json.loads(Path(ruta_json).read_text(encoding="utf-8"))["records"]:
        diag = r.get("diag_codigo_mirova") or {}
        if diag.get("motivo_vacio") in VECINO_MEDIDO and not diag.get("crater_sin_posicion"):
            out.setdefault(r["sensor"], set()).add(_minuto(r["datetime_utc"]))
    return out


def medida_por_el_vecino(plataforma, minuto, medidas):
    """¿Hay record del gránulo vecino, de la misma plataforma, que haya visto el cráter? (ver el docstring)"""
    t = _minuto(minuto)
    de_375 = medidas.get(plataforma.removesuffix("_750"), set())
    return any(abs(t - x) <= timedelta(minutes=MINUTOS_VECINO) and x in de_375 for x in medidas.get(plataforma, ()))


def perdidas_del_volcan(dir_datos, dir_cobertura, volcan, ahora, horas=HORAS_PERDIDA, los_11=False):
    """(perdidas, vencidas, recientes) de un volcán, una entrada por día y plataforma: lo que no se pudo bajar o procesar y lo
    que NASA ofreció y no dejó record (ver el docstring). `los_11`: además exige cobertura al día y records legibles."""
    malo = lambda m: ([{"volcano": volcan, "plataforma": None, "fecha": None, "pasadas": [], "desde_utc": None, "motivo": m}], [], [])
    grupos = pasadas_perdidas(dir_cobertura, volcan, ahora, horas)
    if any(p["plataforma"] is None for p in grupos[0]):
        return grupos
    try:
        cob = json.loads((Path(dir_cobertura) / f"{volcan}.json").read_text(encoding="utf-8"))
        if not isinstance(cob.get("sin_record"), list):
            return malo("cobertura sin la lista `sin_record`")
        al_dia = _utc(cob.get("actualizado_utc"))
        if los_11 and (al_dia is None or ahora - al_dia > timedelta(hours=HORAS_CONGELADA)):
            return malo(f"cobertura sin cambios desde {cob.get('actualizado_utc')}")
        # `desde_utc` de no_medidas es del día entero; `primera_hora`, de cada pasada (cobertura_publicada.py).
        propias, grupos = grupos, ([], [], [])
        for n, p in ((n, p) for n, g in enumerate(propias) for p in g):
            horas_p = (cob.get("primera_hora") or {}).get(p["plataforma"]) or {}
            con_hora = [m for m in p["pasadas"] if m in horas_p]
            for m in con_hora:
                desde = _utc(horas_p[m])
                if desde is None:
                    return malo("cobertura con `primera_hora` ilegible")
                grupos[_destino(_minuto(m).date(), desde, ahora, horas)].append({**p, "pasadas": [m], "desde_utc": horas_p[m]})
            if len(con_hora) < len(p["pasadas"]) or not p["pasadas"]:
                grupos[n].append({**p, "pasadas": [m for m in p["pasadas"] if m not in horas_p]})
        for x in cob["sin_record"]:
            t, desde = _minuto(x["minuto"]), _utc(x["desde_utc"])
            if desde is None:
                return malo("cobertura con `desde_utc` ilegible")
            if x["motivo"] == "borde" or (x["motivo"] == "sin_juicio" and ahora - desde <= timedelta(days=DIAS_VENTANA)):
                continue
            grupos[_destino(t.date(), desde, ahora, horas)].append(
                {"volcano": volcan, "plataforma": x["plataforma"], "fecha": t.date().isoformat(), "pasadas": [x["minuto"]],
                 "desde_utc": x["desde_utc"], "motivo": MOTIVO_SIN_RECORD.get(x["motivo"], x["motivo"])})
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        return malo(f"cobertura ilegible ({type(e).__name__})")
    try:
        medidas = _pasadas_medidas(Path(dir_datos) / f"{volcan}.json")
        if not medidas and los_11:
            return malo("archivo de records vacío")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        if los_11:
            return malo(f"records ilegibles ({type(e).__name__})")
        medidas = {}      # el volcán ya sale como ciego; sin records no hay vecino que excuse nada
    out = []
    for grupo in grupos:
        juntas = {}
        for p in grupo:
            quedan = [m for m in p["pasadas"] if not m or not medida_por_el_vecino(p["plataforma"], m, medidas)]
            if p["pasadas"] and not quedan and p["motivo"] != "busqueda_fallida":
                continue
            j = juntas.setdefault((p["fecha"], p["plataforma"]), {**p, "pasadas": [], "motivo": []})
            j["pasadas"] = sorted({*j["pasadas"], *quedan}, key=str)
            j["desde_utc"] = min(j["desde_utc"], p["desde_utc"])
            j["motivo"] += [m for m in [p["motivo"].replace("pasadas_no_medidas", "no se pudo bajar o procesar")
                                        .replace("busqueda_fallida", "la búsqueda en NASA no respondió")]
                            if m not in j["motivo"]]
        out.append([{**j, "motivo": "; ".join(j["motivo"])} for j in juntas.values()])
    return tuple(out)


def vigilar_11(dir_datos, volcanes, ahora, dir_cobertura):
    out = {"grupo": "11", "ahora": ahora.strftime("%Y-%m-%dT%H:%M:%SZ"), "n_volcanes": len(volcanes), "ciegos": [],
           "perdidas": [], "vencidas": [], "recientes": [], "sin_comprobar": []}
    for v in volcanes:
        for clave, xs in zip(("perdidas", "vencidas", "recientes"), perdidas_del_volcan(dir_datos, dir_cobertura, v, ahora, los_11=True)):
            out[clave] += xs
    if not volcanes:
        out["perdidas"].append({"volcano": "los 11", "plataforma": None, "fecha": None, "pasadas": [], "desde_utc": None,
                                "motivo": "la matriz de nrt.yml no trae volcanes: no se vigila ninguno"})
    out["veredicto"] = "PERDIDA" if out["perdidas"] else "OK"
    return out


def vigilar(dir_datos, volcanes, ahora, horas=48, alta=None, dir_cobertura=None):
    inicio = max(FECHA_MINIMA, alta or FECHA_MINIMA) + timedelta(hours=horas)
    out = {"ahora": ahora.strftime("%Y-%m-%dT%H:%M:%SZ"), "horas": horas,
           "vigila_desde": inicio.strftime("%Y-%m-%dT%H:%M:%SZ"), "n_volcanes": len(volcanes), "ciegos": [], "perdidas": [], "vencidas": [],
           "recientes": [], "sin_comprobar": []}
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
        mudas = []      # familias VIIRS sin datos frescos: sus días vacíos ya los dice el issue de vigilancia ciega
        if not ult:
            out["ciegos"].append({"volcano": v, "familia": None, "motivo": motivo, "ultimo": None})
            mudas = [None]
        else:
            for f in FAMILIAS_VIGILADAS + (FAMILIA_AVISO,):
                t = ult.get(f)
                if t is not None and t >= corte:
                    continue
                item = {"volcano": v, "familia": f, "ultimo": t.strftime("%Y-%m-%dT%H:%M:%SZ") if t else None,
                        "motivo": (f"última pasada {f} hace más de {horas:g} h" if t else f"ninguna pasada {f}")}
                out["avisos" if f == FAMILIA_AVISO else "ciegos"].append(item)
                if f != FAMILIA_AVISO:
                    mudas.append(f)
        if dir_cobertura is not None:
            # también para un volcán ciego: lo que ya estaba anotado como no medido sigue sin medir
            perdidas, vencidas, recientes = perdidas_del_volcan(dir_datos, dir_cobertura, v, ahora)
            out["perdidas"] += perdidas
            out["vencidas"] += vencidas
            out["recientes"] += recientes
            if None not in mudas:
                out["perdidas"] += [p for p in dias_sin_viirs(Path(dir_datos) / f"{v}.json", v, ahora)
                                    if p["plataforma"] not in mudas]
            out["sin_comprobar"] += [[v, f] for f in mudas]
    out["veredicto"] = "CIEGA" if out["ciegos"] else "PERDIDA" if out["perdidas"] else "OK"
    return out


_ESTADO = re.compile(r"<!-- estado-vigilancia:([A-Za-z0-9+/=]+) -->")


def _clave(item):
    return f"{item['volcano']}|{item['plataforma'] or '-'}|{item['fecha'] or '-'}"


def _estado_de(cuerpo):
    """{"a": {clave: [minutos]} ya avisadas y pendientes, "x": [claves que ya no se medirán]} del cuerpo anterior."""
    try:
        d = json.loads(zlib.decompress(base64.b64decode(_ESTADO.search(cuerpo or "").group(1))))
        return dict(d["a"]), list(d["x"])
    except (AttributeError, ValueError, KeyError, TypeError, zlib.error):
        return {}, []


def _linea(clave, minutos, hoy, extra=""):
    volcan, plataforma, fecha = clave.split("|")
    if plataforma == "-":
        return f"- {volcan}: {extra or 'cobertura ilegible'}"
    horas = ", ".join(sorted(str(m)[11:16] for m in minutos if m))
    texto = f"- {volcan} {plataforma} {fecha}" + (f" ({horas} UTC)" if horas else "") + (f": {extra}" if extra else "")
    edad = (hoy - datetime.strptime(fecha, "%Y-%m-%d").date()).days
    return texto + (" [sólo la puede medir el barrido del domingo]" if DIAS_VENTANA <= edad <= DIAS_SEGUIMIENTO else "")


def _armar_texto(cabeza, secciones, pie, run):
    """Junta las secciones sin pasar de MAX_CUERPO; los conteos van siempre completos y lo recortado enlaza la corrida."""
    queda = MAX_CUERPO - len(cabeza) - len(pie) - sum(len(t) + 200 for t, _ in secciones)
    partes = [cabeza]
    for titulo, lineas in secciones:
        partes.append(f"\n**{titulo}: {len(lineas)}**")
        for n, ln in enumerate(lineas):
            if len(ln) + 1 > queda:
                partes.append(f"- y {len(lineas) - n} más: la lista completa está en el log de {run}")
                queda = 0
                break
            partes.append(ln)
            queda -= len(ln) + 1
    return "\n".join(partes + [pie])


def componer_aviso(d, previo, abierto, run):
    """Qué hacer con el issue de pasadas perdidas: {"accion": crear|refrescar|cerrar|nada, "cuerpo", "comentario"}.

    POR QUÉ: una pérdida de hace tres semanas y una de anoche piden cosas distintas a quien lo mira, y un comentario
    diario que repite lo mismo se deja de leer. El cuerpo dice el estado de hoy; el comentario, sólo lo que cambió."""
    hoy = _utc(d["ahora"]).date()
    los_11 = d.get("grupo") == "11"
    antes, siempre = _estado_de(previo) if abierto else ({}, [])
    info = {_clave(p): p for p in d["recientes"] + d["perdidas"]}
    pend = {_clave(p): p["pasadas"] for p in d["perdidas"]}
    rec = {_clave(p): p["pasadas"] for p in d["recientes"]}
    mudas = {(v, f) for v, f in d["sin_comprobar"]}
    # POR QUÉ: sin su cobertura legible, o con la matriz de volcanes ilegible, no se puede decir que una pasada se midió.
    mudas |= {(p["volcano"], None) for p in d["perdidas"] if p["plataforma"] is None}
    if not d.get("n_volcanes", 1):
        mudas |= {(k.split("|")[0], None) for k in antes}
    dudosas, vencidas, medidas = {}, [], []
    for k, minutos in antes.items():
        if k in pend or k in rec:
            continue
        volcan, plataforma, fecha = k.split("|")
        if (volcan, None) in mudas or (volcan, plataforma) in mudas:
            dudosas[k] = minutos          # sin poder leerlo no se puede decir que se midió
        elif fecha != "-" and (hoy - datetime.strptime(fecha, "%Y-%m-%d").date()).days > DIAS_SEGUIMIENTO:
            vencidas.append(k)
        else:
            medidas.append(k)
    nuevas = sorted(k for k in pend if k not in antes or set(pend[k]) - set(antes[k]))
    siguen = sorted(k for k in pend if k not in nuevas)
    siempre = sorted(set(siempre) | set(vencidas))
    if not abierto:
        accion = "crear" if pend else "nada"
    else:
        accion = "refrescar" if pend or rec or dudosas else "cerrar"

    info_rec = {_clave(p): p for p in d["recientes"]}   # S237: un mismo día puede tener una pérdida y otra reciente
    lin = lambda claves, fuente, info=info: [_linea(k, fuente.get(k, []), hoy, (info.get(k) or {}).get("motivo", "")
                                         .replace("pasadas_no_medidas", "")) for k in claves]
    estado = base64.b64encode(zlib.compress(json.dumps(
        {"a": {**dudosas, **pend}, "x": siempre}, separators=(",", ":")).encode(), 9)).decode()
    cuerpo = _armar_texto(
        ("A los 11 volcanes con MIROVA les faltan medidas: pasadas que NASA ofreció, que cubrían el volcán o no se pudo "
         f"probar que no, y que llevan más de {HORAS_PERDIDA} h sin medirse" if los_11 else
         "A la sombra de los 34 le faltan medidas: una pasada que NASA ofreció, que cubría el volcán o no se pudo probar que "
         f"no, y que lleva más de {HORAS_PERDIDA} h sin medirse, o un día sin VIIRS") + ". Este texto se reescribe en cada vigilancia; el issue se cierra al "
        f"medirse todo o al cumplir {DIAS_SEGUIMIENTO} días. Última: {d['ahora']}. Run: {run}",
        [("Pérdidas nuevas", lin(nuevas, pend)),
         ("Quedaron sin medir para siempre", lin(siempre, {})),
         ("Siguen pendientes", lin(siguen, pend)),
         ("Sin poder comprobar (vigilancia ciega)", lin(sorted(dudosas), dudosas)),
         (f"Con menos de {HORAS_PERDIDA} h, todavía sin alarma", lin(sorted(rec), rec, info_rec))],
        f"\nEl tablero muestra como «no medido» sólo las que no se pudieron bajar o procesar.\n<!-- estado-vigilancia:{estado} -->", run)
    comentario = None
    if accion == "cerrar":
        comentario = _armar_texto(
            f"Se cierra: no queda nada sin medir dentro de los {DIAS_SEGUIMIENTO} días. Run: {run}",
            [("Medidas, o de borde, desde el aviso anterior", lin(sorted(medidas), antes)),
             ("Salieron de los 30 días y quedan sin medir para siempre", lin(siempre, antes))], "", run)
    elif accion == "refrescar" and (nuevas or vencidas):
        comentario = _armar_texto(
            f"Cambios del {d['ahora'][:10]}. Run: {run}",
            [(t, x) for t, x in (("Pérdidas nuevas", lin(nuevas, pend)),
                                 ("Ya no se medirán (más de 30 días)", lin(vencidas, antes))) if x], "", run)
    return {"accion": accion, "cuerpo": cuerpo, "comentario": comentario}


def _main_aviso(a):
    d = json.loads(Path(a.aviso).read_text(encoding="utf-8"))
    previo = Path(a.previo).read_text(encoding="utf-8") if a.previo else None
    r = componer_aviso(d, previo, a.previo is not None, a.run)
    carpeta = Path(a.salida_aviso)
    (carpeta / "cuerpo.md").write_text(r["cuerpo"], encoding="utf-8", newline="\n")
    (carpeta / "comentario.md").unlink(missing_ok=True)
    if r["comentario"]:
        (carpeta / "comentario.md").write_text(r["comentario"], encoding="utf-8", newline="\n")
    sys.stdout.write(r["accion"])      # sin salto de línea: el paso lo compara tal cual
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--grupo", choices=("34", "11"), default="34", help="11: los volcanes de nrt.yml (S237)")
    ap.add_argument("--dir", default="data/sombra_34")
    ap.add_argument("--workflow", default=".github/workflows/sombra-34.yml")
    # VIGILAR_SOMBRA_34_AHORA: sólo para que la prueba ejecute el paso real del workflow con un reloj fijo (VS34-02)
    ap.add_argument("--ahora", default=os.environ.get("VIGILAR_SOMBRA_34_AHORA") or None)
    ap.add_argument("--alta", default=None)
    ap.add_argument("--horas", type=float, default=48)
    ap.add_argument("--cobertura", default=None, help="carpeta de data/cobertura; sin ella no se miran pasadas perdidas")
    ap.add_argument("--salida", default=None)
    ap.add_argument("--aviso", default=None, help="veredicto.json: compone el aviso de pasadas perdidas y termina")
    ap.add_argument("--previo", default=None, help="cuerpo del issue abierto; sin él no hay issue abierto")
    ap.add_argument("--run", default="", help="enlace a la corrida")
    ap.add_argument("--salida-aviso", default=".", help="carpeta para cuerpo.md y comentario.md")
    a = ap.parse_args(argv)
    if a.aviso:
        return _main_aviso(a)
    ahora = _utc(a.ahora) if a.ahora else datetime.now(timezone.utc)
    if ahora is None:
        print("ERROR: --ahora ilegible", file=sys.stderr)
        return 2
    try:
        volcanes = volcanes_de_la_matriz(a.workflow)
    except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError) as e:
        print(f"CIEGA: no se pudo leer la matriz de {a.workflow} ({type(e).__name__})")
        volcanes = []
    if a.grupo == "11":
        if not a.cobertura:
            ap.error("--grupo 11 exige --cobertura")
        d = vigilar_11(a.dir, volcanes, ahora, a.cobertura)
        print(f"{d['veredicto']}: {len(volcanes)} volcanes con MIROVA, pasadas sin medir hace más de {HORAS_PERDIDA} h")
    else:
        d = vigilar(a.dir, volcanes, ahora, a.horas, _utc(a.alta), a.cobertura)
        print(f"{d['veredicto']}: {len(volcanes)} volcanes, vigila desde {d['vigila_desde']}, ventana {a.horas:g} h")
    for c in d["ciegos"]:
        print(f"  - {c['volcano']}: {c['motivo']}" + (f" (último {c['ultimo']})" if c.get("ultimo") else ""))
    for clave, rotulo in (("perdidas", f"PASADAS PERDIDAS (no medidas hace más de {HORAS_PERDIDA} h)"),
                          ("vencidas", f"SALIERON DE LOS {DIAS_SEGUIMIENTO} DÍAS SIN MEDIRSE")):
        if d[clave]:
            print(f"{rotulo}: {len(d[clave])}")
        for c in d[clave]:
            print(f"  - {c['volcano']}: {c['plataforma'] or ''} {', '.join(m for m in c['pasadas'] if m) or c['fecha'] or ''} {c['motivo']}"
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
