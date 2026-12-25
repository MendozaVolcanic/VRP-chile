# -*- coding: utf-8 -*-
"""S238: une dos versiones de data/cobertura/<volcán>.json por contenido, no como texto.

POR QUÉ, COMO GEÓLOGO. Este archivo dice qué pasadas del satélite no se pudieron medir: es lo que separa «el volcán está
tranquilo» de «esa noche nadie pudo mirar». El NRT, los barridos y la sombra lo escriben. Si dos lo hacen a la vez, mezclarlo
como texto dejaba sólo la versión del último, y una noche sin medir se leía como calma.

CÓMO. Se comparan tres versiones: la de partida, la propia y la publicada por el otro. La unidad es cada marca (una búsqueda
caída, una pasada, un día cerrado), no la línea. Si uno solo cambió una marca, vale su cambio: así lo que uno resolvió no
revive y lo que uno agregó no se pierde. Si la cambiaron los dos, ante la duda la marca se queda. Después se aplican las mismas
reglas de scripts/cobertura_publicada.py, para que el resultado sea el de haber corrido uno después del otro:
  - un día ya medido entero no lo reabre una búsqueda caída (S199), pero sí una pasada con minuto que no se pudo bajar (S210);
  - una pasada que se probó de borde no vuelve a «no medida»; si no es de borde, manda «no medida» (S237);
  - queda siempre la primera hora en que faltó.
`sin_record` y `primera_hora` (S237) pueden no existir: un archivo sin esas listas no dice «no falta nada», dice que lo
escribió una versión anterior del código, y se conserva lo que traiga el otro.
No juzga detecciones ni lee records. Una marca cuyo record ya llegó la quita la corrida siguiente, como siempre.
La usa scripts/validar_tras_rebase.py. Prueba: tests/test_escrituras_cobertura_s238.py.
"""
from __future__ import annotations

# Listas que esta unión sabe juntar. La prueba exige que esté todo lo que escribe cobertura_publicada.py.
CONOCIDAS = ("no_medidas", "dias_cerrados", "sin_pasada_nocturna", "primera_hora", "sin_record")
SIN_MOTIVO = (None, "sin_explicacion", "sin_juicio")


def _tres(base, propio, otro, ambos=lambda p, r: p):
    """Una marca en las tres versiones (None = no está). `ambos` decide sólo si los dos la dejaron con valores distintos."""
    if propio == base:
        return otro
    if otro == base or propio == otro:
        return propio
    if propio is None or otro is None:             # uno la quitó y el otro la cambió: ante la duda, se queda
        return propio if otro is None else otro
    return ambos(propio, otro)


def _unir_marcas(b: dict, p: dict, r: dict, ambos=lambda p, r: p) -> dict:
    d = {k: _tres(b.get(k), p.get(k), r.get(k), ambos) for k in {**r, **p}}
    return {k: v for k, v in d.items() if v is not None}


def _busquedas(e: dict) -> dict:
    return {(i["fecha"], i["plataforma"]): i["motivo"] for i in e["no_medidas"] if i["motivo"] != "pasadas_no_medidas"}


def _pasadas(e: dict) -> dict:
    """{(fecha, plataforma, minuto, etapa si no hay minuto): sus filas}. Sin minuto, la etapa es lo único que la distingue."""
    out: dict = {}
    for i in e["no_medidas"]:
        for p in i.get("pasadas") or []:
            m = p.get("minuto")
            out.setdefault((i["fecha"], i["plataforma"], m or "", "" if m else str(p.get("etapa") or "")), []).append(p)
    return out


def _dias(e: dict, lista: str) -> dict:
    return {(f, p): True for f, ps in e[lista].items() for p in ps}


def _por_dia(marcas) -> dict:
    out: dict = {}
    for f, p in sorted(marcas):
        out.setdefault(f, []).append(p)
    return out


def _horas(e: dict) -> dict:
    return {(p, m): h for p, ms in e["primera_hora"].items() for m, h in ms.items()}


def _sin_record_ambos(p: dict, r: dict) -> dict:
    motivo = r.get("motivo") if p.get("motivo") in SIN_MOTIVO else p.get("motivo")
    if p.get("motivo") in SIN_MOTIVO and r.get("motivo") in SIN_MOTIVO:
        motivo = min(str(p.get("motivo")), str(r.get("motivo")))      # ninguno explica: da lo mismo quién sube último
    return {**r, **p, "motivo": motivo, "desde_utc": _antes(p.get("desde_utc"), r.get("desde_utc"))}


def _antes(*horas):
    return min((h for h in horas if h), default=None)


def unir(base: dict, propio: dict, otro: dict) -> dict:
    """La cobertura de los dos procesos. `base` es la versión de la que partió el commit propio."""
    vacias = {"no_medidas": [], "sin_record": []}
    hay = {k for k in CONOCIDAS if any(k in e for e in (base, propio, otro))}
    b = {k: base.get(k) or vacias.get(k, {}) for k in CONOCIDAS}
    p, r = ({k: b[k] if e.get(k) is None else e[k] for k in CONOCIDAS} for e in (propio, otro))
    tres = (b, p, r)

    cerrados = _unir_marcas(*(_dias(e, "dias_cerrados") for e in tres))
    noche = _unir_marcas(*(_dias(e, "sin_pasada_nocturna") for e in tres))
    sin_record = _unir_marcas(*({(x["plataforma"], x["minuto"]): x for x in e["sin_record"]} for e in tres), _sin_record_ambos)
    busquedas = {k: v for k, v in _unir_marcas(*map(_busquedas, tres)).items() if k not in cerrados}
    pasadas = {k: v for k, v in _unir_marcas(*map(_pasadas, tres)).items()
               if (k[2] or k[:2] not in cerrados) and (sin_record.get((k[1], k[2])) or {}).get("motivo") != "borde"}
    horas = _unir_marcas(*map(_horas, tres), _antes)
    items = [{(i["fecha"], i["plataforma"]): i for i in e["no_medidas"]} for e in tres]
    desde = _unir_marcas(*({k: i.get("desde_utc") for k, i in d.items()} for d in items), _antes)

    # Uno dejó la marca del día y el otro la quitó, pero el día sigue por otra pasada: vale la hora que haya.
    alguna = lambda k: _antes(*(d.get(k, {}).get("desde_utc") for d in items[1:]))

    no_medidas, primera = [], {}
    for k in sorted(set(busquedas) | {q[:2] for q in pasadas}, reverse=True):
        filas = [x for q, v in pasadas.items() if q[:2] == k for x in v]
        filas.sort(key=lambda x: (str(x.get("minuto") or ""), str(x.get("etapa") or "")))
        no_medidas.append({**items[2].get(k, {}), **items[1].get(k, {}), "fecha": k[0], "plataforma": k[1],
                           "motivo": busquedas.get(k, "pasadas_no_medidas"), "pasadas": filas,
                           "desde_utc": desde.get(k) or alguna(k)})
    for f, plat, m, _ in sorted(pasadas, key=lambda q: (q[1], q[2])):
        if m:
            previa = sin_record.pop((plat, m), {})
            primera.setdefault(plat, {})[m] = _antes(horas.get((plat, m)), previa.get("desde_utc")) or desde.get((f, plat)) or alguna((f, plat))

    listas = {"no_medidas": no_medidas, "dias_cerrados": _por_dia(cerrados),
              "sin_pasada_nocturna": _por_dia(set(noche) & set(cerrados)), "primera_hora": primera,
              "sin_record": sorted(sin_record.values(), key=lambda x: (x["minuto"], x["plataforma"]), reverse=True)}
    total = {}
    for k in {**propio, **otro}:
        if k in CONOCIDAS:
            total[k] = listas[k]
        elif k == "actualizado_utc":
            total[k] = max(str(propio.get(k) or ""), str(otro.get(k) or ""))
        else:
            v = _tres(base.get(k), propio.get(k), otro.get(k))
            if v is not None:
                total[k] = v
    return {**total, **{k: listas[k] for k in CONOCIDAS if k in hay and k not in total}}
