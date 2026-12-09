# -*- coding: utf-8 -*-
# FICHA SDA (Resolución CPLT N°372). Nombre: corte de fecha del día en el barrido de huecos.
# Propósito      : que el barrido semanal de huecos (.github/workflows/barrido-huecos.yml, run_pipeline --solo-sin-record)
#                  no rellene pasadas DIURNAS anteriores al día en que su sensor empezó a procesarse de día.
# Lógica         : antes de bajar un gránulo diurno, el barrido pregunta si su sensor procesa de día desde una fecha
#                  registrada aquí y si la pasada es de esa fecha o posterior. Si no, el gránulo diurno se descarta
#                  antes de bajarlo, como si el día estuviera apagado. Las pasadas nocturnas no cambian.
# Datos entrada  : la plataforma (MODIS_TERRA, VIIRS_NOAA20, ...) y la fecha UTC de la pasada.
# Salida         : un sí o no por plataforma y fecha; no escribe nada.
# Responsable    : Nicolás Mendoza (SERNAGEOMIN). Decisión 1 del acta de la auditoría S213 (VB-03), 2026-12-07.
"""Corte de fecha del día para el barrido de huecos (S214, decisión 1 del acta S213, VB-03).

POR QUÉ. El barrido procesa toda pasada de los días 9 a 30 que todavía no tiene record. Antes de encender el día de un
sensor, sus pasadas diurnas no tienen record, así que para el barrido son «huecos»: el 2026-11-30 publicó 350 pasadas
MODIS diurnas del 31-oct al 14-nov, con 11 alertas, sin que ninguna fila de la ficha lo dijera (B-402). Nicolás decidió
conservarlas y poner un corte para que no vuelva a pasar: si un día se enciende el día de VIIRS (D-10, #813), el
barrido rellenaría 22 días de VIIRS diurno sin avisar.

REGLA. Una pasada diurna se barre sólo si el perfil y el sensor tienen fecha de encendido del día registrada en
DIA_DESDE y la pasada es de esa fecha o posterior (fecha UTC). La fecha es por perfil y sensor, no sólo por sensor
(verificador de #1217): si alguien enciende el día MODIS en sombra_34, el barrido de la sombra no rellena desde la fecha
de producción. Un perfil y sensor sin fecha registrada no rellena día en el barrido aunque el perfil lo tenga
encendido: lo seguro por defecto es no publicar historia nueva. Quien encienda el día de un sensor
registra aquí su fecha; tests/test_corte_dia_barrido_s214.py falla mientras un perfil del barrido tenga el día
encendido sin fecha registrada, para que el encendido no pase en silencio.

mirova_equivalent y MODIS: 2026-11-21 (D27, decisión de Nicolás en S193; el NRT procesa MODIS de día desde entonces).
mirova_equivalent y VIIRS (375 y 750): 2026-12-09 (D-10, decisión de Nicolás en S216; el NRT procesa VIIRS de día desde
el merge del PR que lo enciende).

DÓNDE ACTÚA. En el filtro previo a la descarga de pipeline/fetch.py, que pregunta a
pipeline.diurno.aplica_filtro_nocturno si descarta el gránulo diurno. Mientras el barrido procesa una fecha, ese
llamado pasa por `filtro_con_corte`; fuera del barrido (NRT, reprocesos) nada cambia. No toca pipeline/process_*.py,
pipeline/store.py ni los perfiles (A45): sólo decide qué gránulos se bajan en el barrido.
"""
from __future__ import annotations

import contextlib
from datetime import date, datetime

# Fecha UTC desde la que cada perfil procesa de día cada sensor. Sin entrada = el barrido no rellena ese día.
DIA_DESDE = {
    ("mirova_equivalent", "MODIS"): date(2026, 11, 21),   # D27, S193
    # S216 D-10 (#813): día de VIIRS 375 y 750 encendido en producción (decisión de Nicolás del 2026-12-09). POR QUÉ:
    # sin fecha el barrido no rellenaría el día de VIIRS, y con una fecha anterior publicaría historia diurna que nadie
    # revisó (el caso MODIS del 2026-11-30, B-402). Quien mergea pone aquí la fecha UTC del merge si no es esta.
    ("mirova_equivalent", "VIIRS"): date(2026, 12, 9),    # D-10, S216
}


def _perfil_vivo() -> str:
    from pipeline import profile
    return profile.PROFILE_NAME


def sensor_de(plataforma: str) -> str | None:
    """'MODIS' o 'VIIRS' según el nombre de la plataforma; None si no es ninguno."""
    p = str(plataforma).upper()
    if p.startswith("MODIS"):
        return "MODIS"
    if p.startswith("VIIRS"):
        return "VIIRS"
    return None


def dia_permitido(plataforma: str, fecha, perfil: str | None = None) -> bool:
    """True si el barrido puede bajar una pasada diurna de esta plataforma en esta fecha UTC con este perfil (por
    defecto, el perfil cargado)."""
    if isinstance(fecha, datetime):
        fecha = fecha.date()
    desde = DIA_DESDE.get((perfil or _perfil_vivo(), sensor_de(plataforma)))
    return desde is not None and fecha >= desde


def filtro_con_corte(original, fecha, perfil: str | None = None):
    """Envuelve aplica_filtro_nocturno: descarta además el día de un sensor antes de su fecha de encendido."""
    perfil = perfil or _perfil_vivo()

    def aplica(nighttime_only, plataforma):
        return bool(original(nighttime_only, plataforma)) or (
            bool(nighttime_only) and not dia_permitido(plataforma, fecha, perfil))
    aplica.corte_dia_barrido = True
    return aplica


@contextlib.contextmanager
def aplicar(fecha):
    """Mientras dura el bloque, el filtro nocturno del barrido respeta el corte de fecha de `fecha`."""
    from pipeline import diurno
    original = diurno.aplica_filtro_nocturno
    diurno.aplica_filtro_nocturno = filtro_con_corte(original, fecha)
    try:
        yield
    finally:
        diurno.aplica_filtro_nocturno = original


def avisos_sin_fecha(flags: dict, perfil: str | None = None) -> list:
    """Sensores con el día encendido en el perfil y sin fecha registrada para ese perfil: el barrido no rellenará su
    día."""
    perfil = perfil or _perfil_vivo()
    return [s for s, on in sorted(flags.items()) if on and (perfil, s) not in DIA_DESDE]
