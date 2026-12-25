# ════════════════════════════════════════════════════════════════════
# FICHA SDA · cobertura_publicada.py  ·  SDA: VRP Chile (clon MIROVA) · ID: VRP-CL
# Objetivo      : Que una pasada que el NRT no pudo medir (busqueda en NASA caida, descarga o lectura fallida)
#                 quede escrita en data/ y el tablero la muestre como «no medida», distinta de «sin anomalia».
# Lógica        : Lee la cobertura de la corrida (run_pipeline.py --cobertura-json: busquedas por dia y
#                 plataforma, fallas e incidencias) y actualiza data/cobertura/<volcan>.json: agrega lo que no se
#                 pudo medir, quita lo que una corrida posterior si midio y marca como cerrado el dia-plataforma
#                 buscado con exito despues de terminado el dia mas la latencia de LANCE.
# Modelo/método : Reglas deterministicas (registro de cobertura). Sin aprendizaje automatico.
# Datos entrada : JSON de cobertura de run_pipeline.py; data/cobertura/<volcan>.json previo; records del volcan
#                 (data/mirova_equivalent/<volcan>.json, solo sensor y fecha). SIN datos personales.
# Variables     : fecha, plataforma, busqueda ok o fallida, pasadas no medidas (minuto y etapa), ventana de 30 dias;
#                 S214: dia-plataforma cerrado sin pasada nocturna (cenit solar del record > 90 grados).
#                 S237: pasadas ofrecidas por el catalogo que no dejaron record (minuto, motivo y primera hora).
# Limitaciones  : No cambia ninguna deteccion ni ningun valor publicado: solo dice que no se midio. Una busqueda
#                 fallida no dice si habia pasada (el catalogo no respondio). Si la corrida muere antes de escribir
#                 su cobertura, no deja nada (el healthcheck y la corrida roja lo avisan por su lado).
# Refs/datos    : Auditoria externa (Codex, ronda 2), hallazgo F6-112; #1114 (F6-104 y F6-114). Ronda 11, R11FY-103
#                 y V201: una pasada pendiente solo se da por medida si la busqueda respondio y el catalogo la ofrecio.
#                 Auditoria integral S213, VC-03: el dia cerrado sin pasada nocturna queda marcado como dato.
#                 Entrenamiento: No aplica (sin ML). Ficha: docs/FICHA_SDA_VRP_CHILE.md
# ════════════════════════════════════════════════════════════════════
"""S199 (auditoría externa con Codex, ronda 2, F6-112): pasadas no medidas, escritas en data/ para el tablero.

POR QUÉ. Una pasada que el sistema no pudo medir no dejaba ninguna fila en los datos publicados: en data/ una pasada no
medida y una noche sin pasada se veían igual (ausencia), y el tablero las mostraba como «sin anomalía». Para el geólogo
de turno, una caída de NASA se leía como un volcán tranquilo. #1114 ya hacía que el NRT reintentara (nrt-retry.yml) y
que un barrido semanal rellenara los huecos (barrido-huecos.yml), pero nada de eso llegaba a data/ ni al tablero.

QUÉ ES «NO MEDIDA». Por día UTC y plataforma (MODIS_TERRA, VIIRS_NOAA20_750...):
  - busqueda_fallida: la búsqueda en el catálogo de NASA (CMR) no respondió. No se sabe si hubo pasada.
  - pasadas_no_medidas: la búsqueda respondió, pero alguna pasada no se pudo bajar (etapa «descarga»), se bajó y el
    procesador falló («procesamiento»), o llegó sin su archivo de geolocalización («geolocalizacion»).
NO cuentan: la búsqueda que respondió vacía (sin_granulos: puede ser que el satélite no pasó), el día en curso
(dia_parcial), el gránulo procesado sin record (casi siempre el descarte de borde legítimo, 171-01; desde S237 va en su
propia lista, ver abajo) y la
plataforma retirada por cese anunciado (el tablero ya lo dice con frontend/cese_plataformas.js).

CÓMO SE RESUELVE. Cada corrida deja, por día y plataforma que intentó, una observación. Una observación sin fallas
borra lo pendiente de ese día y plataforma (lo midió). Si además se hizo después de terminado el día más la latencia
mínima de LANCE (3 h), el día-plataforma queda CERRADO: una falla posterior ya no lo reabre, porque lo que había se midió
entero (si no, cada caída de CMR volvería a marcar los 8 días de la ventana del NRT, ya medidos). S210 (R9FW-103): el
cierre no tapa una pasada que una corrida posterior intentó bajar y no pudo; esa sí se publica. Una pasada pendiente
también se borra si su record aparece en los datos (un reproceso la rellenó). Se guardan 30 días, los mismos que mira el
barrido semanal de huecos (días 9 a 30).

DÍA CERRADO SIN PASADA NOCTURNA (S214, auditoría integral S213, VC-03). POR QUÉ: cerrar un día dice que se buscó
entero, no que hubo pasada. El 4 y 5-dic-2026 CMR no ofreció la pasada nocturna de Aqua (que pasa sobre Chile todas las
noches, entre las ~07:25 y las 09:05 UTC) en ninguno de los 11 Tier A; la búsqueda respondió «ok», el día quedó cerrado
y `no_medidas` vacío, igual que una noche tranquila. Ahora `sin_pasada_nocturna` ({fecha: [plataformas]}) dice qué
día-plataforma cerrado no tiene ningún record de esa plataforma con el sol bajo el horizonte (`solar_zenith_deg` > 90,
el mismo corte que la reproducción v501 de la auditoría). Se recalcula en cada corrida desde los records: un reproceso
que trae la pasada lo apaga solo. Sólo se juzga una plataforma cuyos records traen cenit solar numérico; si no (records
ilegibles, vacíos o sin ese campo) queda lo que había, y un día con un record sin cenit tampoco se marca. Es un DATO: no entra en
`no_medidas`. Desde S215 (decisión 3 del acta de la auditoría S213, aprobada por Nicolás el 2026-12-07) el tablero lo
muestra como aviso por sensor bajo el encabezado (frontend/cobertura.js, sinNoche; tests/test_aviso_sin_noche_s215.py). Puede marcar también noches legítimas sin pasada (un
volcán en el borde de la franja de Aqua, S211): el dato dice que no hubo noche medida, no por qué.
Prueba: tests/test_cobertura_sin_noche_s214.py.

PASADA OFRECIDA SIN RECORD (S237, auditoría de Codex, ronda 18, R18-A-01 y R18-A-03; aprobado por Nicolás el
2026-12-24). POR QUÉ: el satélite barre una franja y a veces el volcán queda en la orilla; hay imagen, pero no hay
píxeles encima, y no queda record. No es una noche tranquila ni una falla: nadie pudo mirar. Esa pasada desaparecía sin
minuto, y una pasada buena perdida por un defecto nuestro se habría visto igual. Ahora `sin_record` guarda cada pasada que
el catálogo ofreció y que no tiene record, con su minuto, plataforma, motivo y la primera hora en que faltó:
  - borde: el procesador la leyó y la geometría prueba que no cubre el volcán (scripts/borde_pasada.py). No es una
    pérdida: si después falla su descarga, no vuelve a `no_medidas` ni reabre el día;
  - otro: el procesador la leyó, no devolvió record y no se pudo probar que sea de borde;
  - sin_explicacion: se ofreció y nadie dice por qué no está. Es lo que delataría una pérdida nuestra.
  - sin_juicio: anotada antes de que existiera el motivo por geometría; se va sola a los 30 días.
No entran las que el perfil no procesa a propósito (`no_procesa`: de día en la sombra) ni las que ya van en `no_medidas`.
Es una lista APARTE porque `no_medidas` es lo que el tablero pinta como «sin medir»: medido en la historia hasta el
2026-12-25, dejar ahí las pendientes hasta que hubiera record habría mostrado de más 201 pasadas en los 11. Una pendiente
que se vuelve a bajar y no deja record sale de `no_medidas`, como siempre, y pasa a esta lista con su primera hora; si
falla de nuevo, vuelve a `no_medidas` con esa misma hora. `primera_hora` ({plataforma: {minuto: hora}}) guarda la de cada
pasada de `no_medidas`, porque su `desde_utc` es del día entero. Pruebas: tests/test_pasadas_sin_record_s237.py y
tests/test_borde_pasada_s237.py.

Sólo biblioteca estándar. Uso (nrt.yml y barrido-huecos.yml):

    python scripts/cobertura_publicada.py --entrada cobertura_nrt/X.json --volcan X \
        --archivo data/cobertura/X.json --records data/mirova_equivalent/X.json

Escribe el archivo sólo si cambió lo que dice (no la hora), para no sumar un commit por corrida.
Prueba: tests/test_cobertura_publicada_s199.py.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ESQUEMA = 1
VENTANA_DIAS = 30
# La misma latencia mínima de LANCE NRT que pipeline/fetch.py (LATENCIA_MINIMA_NRT_H); la prueba exige que coincidan.
# No se importa para que este script corra sin las dependencias del pipeline.
LATENCIA_MINIMA_NRT_H = 3
# Incidencias de run_pipeline.py que son una pasada que existió y no se midió, con la etapa que se publica.
ETAPA_DE_INCIDENCIA = {"error_procesamiento": "procesamiento", "sin_geolocalizacion": "geolocalizacion"}


def _utc(s) -> datetime | None:
    try:
        return datetime.strptime(str(s)[:19].replace(" ", "T"), "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def cierre_del_dia(fecha: str) -> datetime:
    """Desde cuándo una búsqueda del día UTC `fecha` ve el día entero: su fin más la latencia mínima de LANCE."""
    d = datetime.strptime(fecha, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    return d + timedelta(days=1, hours=LATENCIA_MINIMA_NRT_H)


def observaciones(cobertura: dict, volcan: str) -> dict:
    """{(fecha, plataforma): {"busqueda_ok", "utc", "pasadas"}} de una corrida, sólo del volcán pedido.

    Una entrada por cada búsqueda que la corrida hizo (cobertura["busquedas"], S199). Una falla o incidencia sin su
    búsqueda (cobertura de antes de S199) abre su propia observación con la hora de la corrida."""
    generado = cobertura.get("generado_utc")
    obs: dict = {}

    def nueva(fecha, plataforma, utc):
        # "ofrecidas": set de minutos que el catálogo devolvió, o None si alguna búsqueda no lo dice (S212).
        return obs.setdefault((fecha, plataforma), {"busqueda_ok": True, "utc": utc or generado, "pasadas": [],
                                                    "ofrecidas": None, "_con_busqueda": False})

    for b in cobertura.get("busquedas") or []:
        if b.get("volcan") != volcan or not b.get("fecha") or not b.get("plataforma"):
            continue
        o = nueva(b["fecha"], b["plataforma"], b.get("utc"))
        o["busqueda_ok"] = o["busqueda_ok"] and bool(b.get("ok"))
        # S212 (R11FY-103, V201): lo ofrecido es la unión de las búsquedas del día; si una no lo dice (cobertura de
        # antes de S212), no se sabe y vale como antes.
        if not o["_con_busqueda"]:
            o["_con_busqueda"] = True
            o["ofrecidas"] = set(b["ofrecidas"]) if isinstance(b.get("ofrecidas"), list) else None
        elif o["ofrecidas"] is not None:
            o["ofrecidas"] = o["ofrecidas"] | set(b["ofrecidas"]) if isinstance(b.get("ofrecidas"), list) else None
    for f in cobertura.get("fallas") or []:
        if f.get("volcan") != volcan or not f.get("fecha") or not f.get("plataforma"):
            continue
        o = nueva(f["fecha"], f["plataforma"], None)
        if f.get("etapa") == "busqueda":
            o["busqueda_ok"] = False
        else:
            o["pasadas"].append({"minuto": f.get("pasada"), "etapa": str(f.get("etapa") or "descarga")})
    for i in cobertura.get("incidencias") or []:
        etapa = ETAPA_DE_INCIDENCIA.get(i.get("tipo"))
        if not etapa or i.get("volcan") != volcan or not i.get("fecha") or not i.get("plataforma"):
            continue
        nueva(i["fecha"], i["plataforma"], None)["pasadas"].append({"minuto": i.get("pasada"), "etapa": etapa})
    return obs


def _clave_pasada(p: dict):
    return (str(p.get("minuto") or ""), str(p.get("etapa") or ""))


def _siguen_sin_medir(previo: dict, o: dict) -> list:
    """S212 (auditoría de Codex, ronda 11, R11FY-103 y R11FY-V201; acta de la ronda 11, decisión 2). Las pasadas
    pendientes de antes (con minuto) que esta corrida NO midió.

    POR QUÉ. Una corrida sólo mide lo que ve. Antes, cualquier corrida con la búsqueda bien reemplazaba la lista de
    pendientes por la suya, y una con la búsqueda caída en parte también: una pasada que la corrida ni siquiera vio
    (CMR con huecos, o el complemento NRT caído) desaparecía del aviso y, si la corrida era limpia, el día se cerraba
    como medido entero. Ahora una pasada pendiente sólo se da por medida si la búsqueda respondió bien y la ofreció (y
    no volvió a fallar: en ese caso viene en las pasadas de la corrida). Sin `ofrecidas` (cobertura de antes de S212),
    una búsqueda que respondió bien vale como antes. Las pasadas pendientes sin minuto siguen la regla de siempre.
    Prueba: tests/test_r11fy103_pendiente_no_medida_s212.py."""
    nuevas = {p.get("minuto") for p in o["pasadas"]}
    # Verificador limpio de S212 (D1): una falla sin minuto (la incidencia agregada `sin_geolocalizacion` de
    # pipeline/fetch.py, «N de M L1B») no dice qué pasada falló; puede ser la pendiente. Ninguna se da por medida.
    alguna_sin_minuto = any(not p.get("minuto") for p in o["pasadas"])
    quedan = []
    for p in previo.get("pasadas") or []:
        m = p.get("minuto")
        if not m or m in nuevas:
            continue
        vista = (o["busqueda_ok"] and not alguna_sin_minuto
                 and (o.get("ofrecidas") is None or m in o["ofrecidas"]))
        if not vista:
            quedan.append({"minuto": m, "etapa": p.get("etapa")})
    return quedan


def _pasadas_de(no_medidas, horas: dict | None = None) -> dict:
    """{(plataforma, minuto): primera hora} de las pasadas con minuto de una lista `no_medidas`. `horas` es el
    `primera_hora` publicado; sin él (archivo anterior a S237) vale la hora del día entero."""
    return {(it["plataforma"], p["minuto"]): ((horas or {}).get(it["plataforma"]) or {}).get(p["minuto"]) or it.get("desde_utc")
            for it in no_medidas for p in it.get("pasadas") or [] if p.get("minuto")}


def pasadas_sin_record(anteriores: dict, antes: dict, no_medidas: list, cobertura: dict, volcan: str,
                       obs: dict, records: list | None, desde: str) -> list:
    """La lista `sin_record` (ver el docstring del módulo). `anteriores`: la lista previa por (plataforma, minuto);
    `antes`: las pasadas que estaban en `no_medidas` antes de esta corrida, con su primera hora."""
    con_record = {(r.get("sensor"), str(r.get("datetime_utc") or "")[:16]) for r in (records or [])}
    ahora_fallan = _pasadas_de(no_medidas)
    # POR QUÉ: una falla sin minuto («2 de 5 sin geolocalización») puede ser cualquiera de las pasadas del día; ya está
    # publicada en `no_medidas` y no se le inventa una segunda causa a ninguna.
    dudosas = {(it["fecha"], it["plataforma"]) for it in no_medidas
               if any(not p.get("minuto") for p in it.get("pasadas") or [])}
    # NASA entrega a veces la misma pasada en dos archivos; si no coinciden, manda la duda.
    motivos: dict = {}
    for i in cobertura.get("incidencias") or []:
        if i.get("tipo") == "sin_record" and i.get("volcan") == volcan and i.get("pasada"):
            k = (i.get("plataforma"), i["pasada"])
            motivos[k] = "borde" if i.get("geometria") == "borde" and motivos.get(k) != "otro" else "otro"
    fuera = {(b.get("plataforma"), m) for b in cobertura.get("busquedas") or [] if b.get("volcan") == volcan
             for m in b.get("no_procesa") or []}

    faltan = {k: dict(v) for k, v in anteriores.items()}
    hora = {}
    # Lo que salió de `no_medidas` en esta corrida sin que se le conozca record.
    for k, primera in antes.items():
        if k not in ahora_fallan:
            hora[k] = primera
    for (fecha, plat), o in obs.items():
        # Sin poder leer los records no se compara: marcaría como faltante todo el catálogo.
        if not o["busqueda_ok"] or records is None:
            continue
        for m in o["ofrecidas"] or ():
            if (fecha, plat) not in dudosas or (plat, m) in motivos:
                hora.setdefault((plat, m), o["utc"])
    for k, h in hora.items():
        if k in fuera and k not in motivos:
            continue
        previo = faltan.get(k) or {}
        faltan[k] = {"minuto": k[1], "plataforma": k[0],
                     # una corrida que no explica no borra lo que otra sí explicó
                     "motivo": motivos.get(k) or previo.get("motivo") or "sin_explicacion",
                     "desde_utc": previo.get("desde_utc") or h}
    return sorted((v for k, v in faltan.items() if k not in con_record and k not in ahora_fallan and k[1][:10] >= desde),
                  key=lambda v: (v["minuto"], v["plataforma"]), reverse=True)


def actualizar(estado: dict | None, cobertura: dict, volcan: str, ahora: datetime,
               records: list | None = None) -> dict:
    """El estado nuevo de data/cobertura/<volcan>.json después de una corrida (sin la hora de actualización)."""
    estado = estado or {}
    pendientes = {(it["fecha"], it["plataforma"]): dict(it) for it in estado.get("no_medidas") or []
                  if it.get("fecha") and it.get("plataforma")}
    cerrados = {f: set(ps) for f, ps in (estado.get("dias_cerrados") or {}).items()}

    obs = observaciones(cobertura, volcan)
    antes = _pasadas_de(pendientes.values(), estado.get("primera_hora"))
    anteriores = {(x["plataforma"], x["minuto"]): x for x in estado.get("sin_record") or []}   # S237
    # S237 POR QUÉ: que el satélite pase de lado no cambia al volver a bajar el archivo. Las nueve pasadas que en diciembre
    # de 2026 quedaron más de 30 h «no medidas» se habían descartado una semana antes, y falló la segunda descarga.
    # Si sólo falló eso y el catálogo no la ofreció, la corrida se cortó: no midió el día y tampoco lo puede cerrar.
    for (fecha, plat), o in list(obs.items()):
        de_borde = {p["minuto"] for p in o["pasadas"] if (anteriores.get((plat, p.get("minuto"))) or {}).get("motivo") == "borde"}
        o["pasadas"] = [p for p in o["pasadas"] if p.get("minuto") not in de_borde]
        if o["busqueda_ok"] and not o["pasadas"] and not de_borde <= (o["ofrecidas"] or set()):
            del obs[(fecha, plat)]
    for (fecha, plat), o in sorted(obs.items()):
        # S210 (auditoría de Codex, ronda 9, R9FW-103; acta de la ronda 9, decisión 4). POR QUÉ un día cerrado deja
        # pasar las pasadas: el cierre existe para que una caída de CMR no vuelva a marcar los días ya medidos, no para
        # tapar una pasada que una corrida posterior (el barrido de las pasadas sin record, o una pasada que NASA publicó
        # tarde) intentó bajar y no pudo. Esa pasada se publica; una corrida limpia o su record la borran. Prueba:
        # tests/test_r9fw103_dia_cerrado_s210.py.
        # Sólo pasadas con minuto (verificador limpio de S210, V103-1): una sin minuto (la incidencia agregada
        # `sin_geolocalizacion` de pipeline/fetch.py, «N de M L1B») no dice cuál pasada es ni la puede borrar su record,
        # y sobre un día ya medido entero era una falsa alarma real (MODIS Terra del 25-nov en los 11, 2-dic 19:30 UTC).
        cerrado = plat in cerrados.get(fecha, set())
        limpia = o["busqueda_ok"] and not o["pasadas"]
        if cerrado:
            o = {**o, "pasadas": [p for p in o["pasadas"] if p.get("minuto")]}
        previo = pendientes.get((fecha, plat)) or {}
        quedan = _siguen_sin_medir(previo, o)          # S212 (R11FY-103, V201): lo que la corrida no vio sigue
        if cerrado and not o["pasadas"]:
            if limpia:                                 # (una corrida con una pasada sin minuto no cuenta como limpia)
                if quedan:
                    pendientes[(fecha, plat)] = {**previo, "pasadas": quedan}
                else:
                    pendientes.pop((fecha, plat), None)    # una corrida limpia midió la pasada pendiente
            continue                                   # medido entero antes: una caída de CMR no lo reabre
        if o["busqueda_ok"] and not o["pasadas"]:
            if quedan:                                 # no las vio: siguen pendientes y el día no se cierra
                pendientes[(fecha, plat)] = {**previo, "motivo": "pasadas_no_medidas", "pasadas": quedan}
                continue
            pendientes.pop((fecha, plat), None)        # esta corrida lo midió
            t = _utc(o["utc"])
            if t is not None and t >= cierre_del_dia(fecha):
                cerrados.setdefault(fecha, set()).add(plat)
            continue
        pasadas = sorted({_clave_pasada(p): p for p in quedan + o["pasadas"]}.values(), key=_clave_pasada)
        pendientes[(fecha, plat)] = {
            "fecha": fecha, "plataforma": plat,
            # En un día cerrado lo que falta es la pasada, no la búsqueda: el día ya se había buscado entero.
            "motivo": "busqueda_fallida" if not o["busqueda_ok"] and not cerrado else "pasadas_no_medidas",
            "pasadas": [{"minuto": p.get("minuto"), "etapa": p.get("etapa")} for p in pasadas],
            # S237: una pasada que salió sin dejar record y vuelve a fallar conserva su primera hora.
            "desde_utc": previo.get("desde_utc") or min(
                (anteriores[(plat, p["minuto"])]["desde_utc"] for p in pasadas
                 if (anteriores.get((plat, p.get("minuto"))) or {}).get("desde_utc")),
                default=o["utc"]),
        }

    # Una pasada pendiente cuyo record ya está en los datos (un reproceso o el barrido la rellenó) se midió.
    con_record = {(r.get("sensor"), str(r.get("datetime_utc") or "")[:16]) for r in (records or [])}
    for clave, it in list(pendientes.items()):
        if it["motivo"] != "pasadas_no_medidas":
            continue
        quedan = [p for p in it["pasadas"] if not p.get("minuto") or (it["plataforma"], p["minuto"]) not in con_record]
        if not quedan:
            pendientes.pop(clave)
        else:
            it["pasadas"] = quedan

    desde = (ahora.astimezone(timezone.utc) - timedelta(days=VENTANA_DIAS)).strftime("%Y-%m-%d")
    no_medidas = sorted((it for it in pendientes.values() if it["fecha"] >= desde),
                        key=lambda it: (it["fecha"], it["plataforma"]), reverse=True)
    # S237 POR QUÉ: `desde_utc` de no_medidas es del día y plataforma. Si una pasada falta desde el 19 y otra del mismo día
    # falla recién el 24, la segunda heredaba el 19. `primera_hora` guarda la de cada una, sin cambiar `no_medidas`.
    primera_hora: dict = {}
    for (plat, m) in sorted(_pasadas_de(no_medidas)):
        primera_hora.setdefault(plat, {})[m] = (antes.get((plat, m)) or (anteriores.get((plat, m)) or {}).get("desde_utc")
                                                or (obs.get((m[:10], plat)) or {}).get("utc") or _iso(ahora))
    dias_cerrados = {f: sorted(ps) for f, ps in sorted(cerrados.items()) if f >= desde and ps}
    # S214 (VC-03): se juzga sólo lo que los records permiten; lo demás conserva su marca anterior dentro de la ventana
    # y de los días cerrados (ver sin_pasada_nocturna).
    sin_noche = sin_pasada_nocturna(dias_cerrados, records, estado.get("sin_pasada_nocturna"))
    return {"volcan": volcan, "esquema": ESQUEMA, "ventana_dias": VENTANA_DIAS,
            "no_medidas": no_medidas,
            "dias_cerrados": dias_cerrados,
            "sin_pasada_nocturna": dict(sorted(sin_noche.items())),
            "primera_hora": primera_hora,
            "sin_record": pasadas_sin_record(anteriores, antes, no_medidas, cobertura, volcan, obs, records, desde)}


def _sza(r):
    try:
        v = float(r.get("solar_zenith_deg"))
    except (TypeError, ValueError):
        return None
    return v if v == v else None                       # NaN no es un ángulo


def sin_pasada_nocturna(cerrados: dict, records: list | None, previo: dict | None = None) -> dict:
    """{fecha: [plataformas]} de los días-plataforma cerrados sin ningún record nocturno de esa plataforma (VC-03).

    Verificador limpio de #1206: sólo se juzga lo que los records permiten juzgar.
      - Una plataforma se juzga si sus records traen cenit solar: al menos uno con `solar_zenith_deg` numérico en la
        ventana. Si no (records vacíos, sin ese campo, o `records` None porque el archivo no se pudo leer), no se sabe
        nada de sus noches: quedan sus marcas anteriores, sin inventar ni borrar. Sin esto, `records=[]` marcaba los 176
        días-plataforma cerrados de Láscar.
      - En una plataforma juzgable, un día con algún record sin cenit numérico y ninguno nocturno no se marca: ese
        record pudo ser la pasada nocturna.
      - Un día cerrado de una plataforma juzgable sin ningún record de ella sí se marca: el día se buscó entero y no
        quedó ninguna pasada medida, que es justamente lo que la marca dice (el catálogo no ofreció nada)."""
    previo = previo or {}
    juzgables, con_noche, dudosos = set(), set(), set()
    for r in records or []:
        clave = (str(r.get("datetime_utc") or "")[:10], r.get("sensor"))
        v = _sza(r)
        if v is None:
            dudosos.add(clave)
            continue
        juzgables.add(r.get("sensor"))
        if v > 90.0:
            con_noche.add(clave)
    out = {}
    for fecha, plats in cerrados.items():
        faltan = sorted(p for p in plats if (p in juzgables and (fecha, p) not in con_noche and (fecha, p) not in dudosos)
                        or (p not in juzgables and p in (previo.get(fecha) or [])))
        if faltan:
            out[fecha] = faltan
    return out


def _sin_hora(estado: dict | None) -> dict:
    return {k: v for k, v in (estado or {}).items() if k != "actualizado_utc"}


def _leer_json(ruta: Path):
    try:
        return json.loads(Path(ruta).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _escribir_atomico(ruta: Path, datos: dict) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(ruta.parent), suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(datos, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    os.replace(tmp, ruta)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--entrada", required=True, help="JSON de run_pipeline.py --cobertura-json")
    ap.add_argument("--volcan", required=True)
    ap.add_argument("--archivo", required=True, help="data/cobertura/<volcan>.json (se lee y se reescribe)")
    ap.add_argument("--records", default=None, help="JSON del volcán con sus records (para quitar pasadas ya medidas)")
    ap.add_argument("--ahora", default=None, help="AAAA-MM-DDTHH:MM:SSZ (pruebas)")
    a = ap.parse_args(argv)

    cob = _leer_json(Path(a.entrada))
    if not isinstance(cob, dict):
        print(f"Sin cobertura en {a.entrada}: data/cobertura no cambia (la corrida no la escribió).")
        return 0
    ahora = _utc(a.ahora) if a.ahora else datetime.now(timezone.utc)
    ruta = Path(a.archivo)
    previo = _leer_json(ruta)
    previo = previo if isinstance(previo, dict) else None
    datos = _leer_json(Path(a.records)) if a.records else None
    records = datos.get("records") if isinstance(datos, dict) else None
    nuevo = actualizar(previo, cob, a.volcan, ahora, records=records)
    n = len(nuevo["no_medidas"])
    if previo is not None and _sin_hora(previo) == nuevo:
        print(f"Cobertura publicada de {a.volcan}: sin cambios ({n} día-plataforma no medidos).")
        return 0
    nuevo = {"volcan": nuevo["volcan"], "esquema": nuevo["esquema"], "actualizado_utc": _iso(ahora),
             **{k: v for k, v in nuevo.items() if k not in ("volcan", "esquema")}}
    _escribir_atomico(ruta, nuevo)
    print(f"Cobertura publicada de {a.volcan}: {n} día-plataforma no medidos en {VENTANA_DIAS} días -> {ruta}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
