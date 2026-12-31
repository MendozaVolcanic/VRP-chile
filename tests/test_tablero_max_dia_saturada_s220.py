# -*- coding: utf-8 -*-
"""S220 (auditoría S219, F3-301): el máximo de día se ve con su número y la pasada de día saturada lleva su aviso en el
mosaico y en el diario.

POR QUÉ. De día el canal de 3,74 µm de VIIRS (I04) satura sobre un foco muy caliente, y de día es cuando el techo del
sensor más mueve la cifra. Producción publica esas pasadas con el techo (S217, #1279). En el mosaico el máximo de día
del período era sólo un sol sobre el minigráfico, sin número salvo al pasar el mouse, y el minigráfico saltaba la
pasada de día antes de mirar la saturación: Nevados de Chillán 2026-12-03 19:42 UTC (VIIRS NOAA-21, 116,736 MW, 2
píxeles al techo) se veía como un sol sin aviso, y el 2026-12-09 (sólo la pasada de día saturada) no llevaba raya. El
diario tampoco marcaba los días con sólo la pasada de día saturada y no decía el máximo de día. Sólo display: ni la
potencia publicada, ni el nivel, ni la detección cambian.

QUÉ FIJA, ejecutando con node frontend/diurno.js, frontend/crater_no_medido.js y funciones reales de las vistas:
(1) DiurnoTablero.maximoDiurno elige la pasada de día de mayor potencia, ignora la noche y respeta el filtro.
(2) mosaico: el día con sólo la pasada de día saturada lleva raya hueca; la saturación de día no se atribuye a la barra
    nocturna; el sol del día saturado dice la saturación y el del día limpio no; con varias pasadas de día, si la
    saturada no es la máxima, el sol lo dice con la cifra de la saturada (Chillán 2026-11-26); la tarjeta dice el máximo
    de día del período con su número y, si saturó al techo, el aviso; no cuenta una pasada fuera del período ni una que
    la vista pone en 0 (artefacto), que tampoco lleva raya; no repite la cifra ni el aviso que ya da la tarjeta.
(3) diario: computeStats calcula el máximo de día con el período y la potencia de la vista (no la del record);
    marcasCnmDiario marca el día con sólo la pasada de día saturada con potencia (la de día sin medir y la saturada en 0
    no marcan); el texto del máximo de día lleva su número y el aviso, y sus controles no.
(4) El aviso nuevo es sólo por saturación al techo: una pasada de día máxima con el cráter sin medir no lo lleva.
(5) Las dos vistas enganchan el texto a la tarjeta.

DATOS: los diagnósticos son los de data/mirova_equivalent/NevadosDeChillan.json de origin/main del 2026-12-11
(38e93ce50), copiados para no depender del NRT: 2026-12-03 19:42 VIIRS_NOAA21 (vrp_mw y primary_cluster.vrp_mw
116.736; px_saturados_crater 2, px_saturados_al_techo 2), 2026-12-03 05:00 VIIRS_NOAA20 (38.257, 1 y 1), 2026-12-09
19:30 VIIRS_NOAA21 (32.303, 2 y 2), 2026-12-09 05:30 VIIRS_NOAA21 (12.26, 0 y sin valor) y 2026-12-10 18:30
VIIRS_NOAA20 (4.972, 0 y 0); y del 2026-11-26, 18:36 VIIRS_NOAA21_750 (39.571, sin saturar) y 19:30 VIIRS_NOAA20
(21.54, 1 y 1). La cifra con el valor del archivo (43,66 MW en la del 12-03) no está en el record: ninguna vista puede
mostrarla hasta que la vía la guarde (SIN DATO). Los records sintéticos (ARTEFACTO, FUERA, HUECO) se dicen como tales.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Cada caso tiene su control sin saturación y las
mutaciones están contadas en el PR #1301. (2) ¿Y si la carga
muriera? `_node` exige returncode 0 y cada función se extrae del texto real: si no está, la prueba cae.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="las vistas se prueban con node")

# S223 (parte 7 de #1337, aprobada por Nicolás el 2026-12-13): el aviso visible de la saturada al tope es el rótulo solo;
# el número de píxeles y la cifra del archivo van al globo (tests/test_tablero_saturada_tope_s223.py).
TECHO = ("sensor saturado: la cifra no es una medición")


def _volcan(nombre):
    for v in yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]:
        if v["name"] == nombre:
            return v
    raise AssertionError("no encontré " + nombre)


def _fuente(src, nombre):
    m = re.search(r"\nfunction " + re.escape(nombre) + r"\(", src)
    if not m:
        raise AssertionError("no encontré " + nombre)
    i = src.index("{", m.end())
    prof = 0
    for j in range(i, len(src)):
        prof += {"{": 1, "}": -1}.get(src[j], 0)
        if prof == 0:
            return src[m.start() + 1:j + 1]
    raise AssertionError("llave sin cerrar en " + nombre)


def _node(cuerpo, datos=None, previo=""):
    chillan = _volcan("NevadosDeChillan")
    js = ("'use strict';\nconst CraterNoMedido = require(" + json.dumps(str(FRONT / "crater_no_medido.js")) + ");\n"
          "const DiurnoTablero = require(" + json.dumps(str(FRONT / "diurno.js")) + ");\n"
          "const EtiquetaSensor = require(" + json.dumps(str(FRONT / "etiqueta_sensor.js")) + ");\n"   # S220
          "const DATOS = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n"
          "function parseUtcMs(s) { return Date.parse(s.replace(' ', 'T') + ':00Z'); }\n"
          "for (const k of ['recs', 'hueco']) DiurnoTablero.marcar((DATOS && DATOS[k]) || [], "
          + json.dumps(chillan["lat"]) + ", " + json.dumps(chillan["lon"]) + ");\n" + previo + cuerpo)
    r = subprocess.run(["node", "-e", js], input=json.dumps(datos), capture_output=True, text=True, encoding="utf-8",
                       timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


D0 = {"motivo_vacio": None, "roi": "c13_crater", "crater_sin_posicion": False, "px_mir_invalido_crater": 0,
      "px_saturados_crater": 0, "px_bowtie_crater": 0, "px_mir_hueco_crater": 0, "px_tir_hueco_crater": 0,
      "px_saturados_al_techo": 0, "px_saturados_radio_km": 3.447}


def _rec(dt, sensor, y, **diag):
    return {"sensor": sensor, "datetime_utc": dt, "via_codigo_mirova": True, "vrp_mw": y, "_y": y,
            "distance_class": "summit", "primary_cluster": {"vrp_mw": y}, "diag_codigo_mirova": dict(D0, **diag)}


# Reales (ver el docstring).
DIA_1203 = _rec("2026-12-03 19:42", "VIIRS_NOAA21", 116.736, px_mir_invalido_crater=1, px_bowtie_crater=1,
                px_saturados_crater=2, px_saturados_al_techo=2)
NOCHE_1203 = _rec("2026-12-03 05:00", "VIIRS_NOAA20", 38.257, px_saturados_crater=1, px_saturados_al_techo=1)
DIA_1209 = _rec("2026-12-09 19:30", "VIIRS_NOAA21", 32.303, px_saturados_crater=2, px_saturados_al_techo=2)
DIA_1210 = _rec("2026-12-10 18:30", "VIIRS_NOAA20", 4.972)            # control: de día, sin saturación
NOCHE_1209 = _rec("2026-12-09 05:30", "VIIRS_NOAA21", 12.26, px_saturados_al_techo=None)   # control: noche sin saturar
DIA_1126_MAX = _rec("2026-11-26 18:36", "VIIRS_NOAA21_750", 39.571, px_saturados_al_techo=None)
DIA_1126_SAT = _rec("2026-11-26 19:30", "VIIRS_NOAA20", 21.54, px_saturados_crater=1, px_saturados_al_techo=1)
# Sintéticos: de día, saturada al techo, con potencia en el record pero 0 para la vista (artefacto: eqVrpDisplay da 0);
# de día y mayor, pero fuera del período; y de día, la mayor, con el cráter sin medir y sin saturación.
ARTEFACTO = dict(_rec("2026-12-05 19:30", "VIIRS_NOAA21", 500.0, px_saturados_crater=1, px_saturados_al_techo=1), _y=0.0)
FUERA = _rec("2026-11-20 19:30", "VIIRS_NOAA21", 900.0, px_saturados_crater=3, px_saturados_al_techo=3)
HUECO = _rec("2026-12-06 19:30", "VIIRS_NOAA21", 300.0, px_mir_invalido_crater=2, px_mir_hueco_crater=2)
TODOS = [FUERA, DIA_1126_MAX, DIA_1126_SAT, DIA_1203, NOCHE_1203, ARTEFACTO, DIA_1209, NOCHE_1209, DIA_1210]
PERIODO = {"t0": "2026-11-25T00:00:00Z", "t1": "2026-12-11T12:00:00Z"}


def test_las_pasadas_reales_son_de_dia_y_de_noche():
    o = _node("process.stdout.write(JSON.stringify(DATOS.recs.map(r => r._diurna)));",
              {"recs": [DIA_1203, NOCHE_1203, DIA_1209, DIA_1210, NOCHE_1209, DIA_1126_MAX, DIA_1126_SAT]})
    assert o == [True, False, True, True, False, True, True]


def test_maximo_diurno():
    o = _node("""
const v = r => r._y;
const m = DiurnoTablero.maximoDiurno(DATOS.recs, v);
const f = DiurnoTablero.maximoDiurno(DATOS.recs, v, r => r.datetime_utc >= '2026-12-05');
const n = DiurnoTablero.maximoDiurno(DATOS.recs.filter(r => !r._diurna), v);
process.stdout.write(JSON.stringify({m: [m.v, m.rec.datetime_utc], f: [f.v, f.rec.datetime_utc], n}));""",
              {"recs": [NOCHE_1203, DIA_1210, DIA_1203, DIA_1209]})
    assert o["m"] == [116.736, "2026-12-03 19:42"]       # la de día mayor, no la última ni la de noche
    assert o["f"] == [32.303, "2026-12-09 19:30"]        # el filtro del período manda
    assert o["n"] is None                                # sin pasadas de día no hay máximo de día


def _previo_mosaico():
    src = (FRONT / "mosaico.html").read_text(encoding="utf-8")
    return ("const Periodo = {intervalo: () => [Date.parse(DATOS.t0), Date.parse(DATOS.t1)]};\nconst PERIODO = null;\n"
            "function eqVrpDisplay(r) { return r._y || 0; }\nfunction esValorCensurado() { return false; }\n"
            + "\n".join(_fuente(src, f) for f in ("fmtVRP", "fmtLocalCL", "horaTarjeta", "etiquetaSensorMosaico", "buildSparklineData",
                                                  "etiquetaDiaSparkline", "etiquetaSolSparkline", "marcasSparkline",
                                                  "textoMaxDiaMosaico", "nombreSensor")) + "\n")


def test_minigrafico_y_tarjeta_del_mosaico():
    o = _node("""
const s = buildSparklineData(DATOS.recs, 5);
const i = (d) => s.labels.findIndex(x => x.toISOString().slice(0, 10) === d);
const sol = (d) => etiquetaSolSparkline(s.dia[i(d)], s.diaM[i(d)], s.diaSatOtra[i(d)]);
const noche = (d) => etiquetaDiaSparkline(s.values[i(d)], s.observado[i(d)], s.noMedido[i(d)], s.sat[i(d)]);
const sinSat = DATOS.recs.filter(r => !['2026-12-03 19:42', '2026-12-09 19:30', '2026-11-26 19:30'].includes(r.datetime_utc));
process.stdout.write(JSON.stringify({
  marcas: marcasSparkline(s).map(m => [m.x.toISOString().slice(0, 10), m.noMedido, m.sat]),
  sol: [sol('2026-12-03'), sol('2026-12-09'), sol('2026-12-10'), sol('2026-11-26')],
  noche: [noche('2026-12-03'), noche('2026-12-09')],
  tarjeta: textoMaxDiaMosaico(s.maxDia), control: textoMaxDiaMosaico(buildSparklineData(sinSat, 5).maxDia),
  nada: textoMaxDiaMosaico(buildSparklineData([DATOS.recs[4]], 5).maxDia)}));""",
              dict(PERIODO, recs=TODOS), previo=_previo_mosaico())
    # S225 (tarjeta simple): el minigráfico de la tarjeta del mosaico ya no lleva los soles de día, así que la raya hueca
    # es sólo de la noche: el 12-03 (saturó también de noche). Ya no el 11-26 ni el 12-09, cuya saturación es de día
    # (F3-301; la marca de día sigue en el diario, marcasCnmDiario); no el 12-05 (saturada en 0 para la vista), ni el
    # 11-20 (fuera del período), ni el 12-10 limpio
    # S253: el mosaico cuenta día y noche, así que también marca la saturación de las pasadas de día (11-26 y 12-09).
    assert o["marcas"] == [["2026-11-26", False, True], ["2026-12-03", False, True], ["2026-12-09", False, True]]
    assert o["sol"][0] == "☀ de día: 117 MW (pasada diurna: puede incluir reflejo solar) · ⊘ " + TECHO
    assert o["sol"][1].startswith("☀ de día: 32,3 MW") and o["sol"][1].endswith(TECHO)
    assert o["sol"][2] == "☀ de día: 5,0 MW (pasada diurna: puede incluir reflejo solar)"   # control sin aviso
    assert o["sol"][3] == "☀ de día: 39,6 MW (pasada diurna: puede incluir reflejo solar) · ⊘ otra pasada de día " \
                          "(21,5 MW): " + TECHO
    # la barra nocturna habla de su pasada: el 12-03 saturó también de noche (1 píxel); la noche del 12-09 no saturó,
    # aunque la pasada de día de ese día sí (control: la saturación de día no se le atribuye a la barra nocturna)
    assert o["noche"][0] == "VRP: 117 MW · ⊘ " + TECHO   # S253: el máximo del día es el de la pasada de día
    assert o["noche"][1] == "VRP: 32,3 MW · ⊘ " + TECHO
    # el máximo de día del período es 116,736: no el de 900 (fuera del período) ni el de 500 (0 para la vista)
    t = o["tarjeta"]
    assert t["texto"].startswith("☀ máx. de día del período: 117 MW · ")
    assert "VIIRS 375" in t["texto"] and "(Chile)" in t["texto"]
    assert t["texto"].endswith(" · ⊘ " + TECHO)
    assert "2026-12-03 19:42 UTC" in t["title"] and "VIIRS NOAA-21 375 m" in t["title"] and "tope de la escala" in t["title"]
    c = o["control"]
    assert c["texto"].startswith("☀ máx. de día del período: 39,6 MW · ") and "saturada" not in c["texto"]
    assert "saturad" not in c["title"]
    assert o["nada"] is None                              # sólo la noche: sin línea de día


def test_tarjeta_del_mosaico_sin_repetir_y_solo_al_techo():
    o = _node("""
const s = buildSparklineData(DATOS.recs, 5), r = s.maxDia.rec;
const otro = {datetime_utc: '2026-12-10 18:30'};
const h = buildSparklineData(DATOS.hueco, 5);
process.stdout.write(JSON.stringify({
  ambas: textoMaxDiaMosaico(s.maxDia, r, r),          // la línea de 48 h y el aviso ya son de esta pasada
  cifra: textoMaxDiaMosaico(s.maxDia, r, otro),       // la cifra ya está arriba; el aviso, no
  aviso: textoMaxDiaMosaico(s.maxDia, otro, r),       // el aviso ya está; la cifra, no
  hueco: [h.maxDia.v, textoMaxDiaMosaico(h.maxDia)]}));""",
              dict(PERIODO, recs=[DIA_1203, DIA_1210], hueco=[HUECO, DIA_1210]), previo=_previo_mosaico())
    assert o["ambas"] is None
    assert o["cifra"]["texto"] == "☀ máx. de día del período: la pasada de día de arriba · ⊘ " + TECHO
    assert o["aviso"]["texto"].startswith("☀ máx. de día del período: 117 MW · ") and "saturada" not in o["aviso"]["texto"]
    assert "saturad" not in o["aviso"]["title"]
    # la máxima de día con el cráter sin medir (sin saturación) lleva su número y ningún aviso nuevo
    assert o["hueco"][0] == 300.0
    assert o["hueco"][1]["texto"].startswith("☀ máx. de día del período: 300 MW · ")
    assert "cráter" not in o["hueco"][1]["texto"] and "⊘" not in o["hueco"][1]["texto"]
    assert "cráter" not in o["hueco"][1]["title"]


def test_dos_saturadas_en_un_dia_y_saturada_sin_techo():
    # Sintéticos. 12-07: la máxima de día limpia (50) y dos saturadas al techo (30 y 10): el sol dice la mayor de las
    # saturadas. 12-08: la única de día está saturada pero sin la clave del techo (record anterior a #1279): el aviso
    # nuevo es sólo por saturación al techo, así que ni raya de día, ni aviso en el sol, ni en la tarjeta ni en el diario.
    limpia = _rec("2026-12-07 18:30", "VIIRS_NOAA20_750", 50.0)
    s30 = _rec("2026-12-07 19:12", "VIIRS_NOAA21", 30.0, px_saturados_crater=1, px_saturados_al_techo=1)
    s10 = _rec("2026-12-07 19:54", "VIIRS_NOAA20", 10.0, px_saturados_crater=1, px_saturados_al_techo=1)
    sin_techo = _rec("2026-12-08 19:30", "VIIRS_NOAA21", 70.0, px_saturados_crater=1, px_saturados_al_techo=None)
    src = (FRONT / "diario.html").read_text(encoding="utf-8")
    o = _node("""
const s = buildSparklineData(DATOS.recs, 5);
const i = (d) => s.labels.findIndex(x => x.toISOString().slice(0, 10) === d);
const st = computeStats({records: DATOS.recs}, [], 'NevadosDeChillan');
process.stdout.write(JSON.stringify({
  sol: [etiquetaSolSparkline(s.dia[i('2026-12-07')], s.diaM[i('2026-12-07')], s.diaSatOtra[i('2026-12-07')]),
        etiquetaSolSparkline(s.dia[i('2026-12-08')], s.diaM[i('2026-12-08')], s.diaSatOtra[i('2026-12-08')])],
  marcas: marcasSparkline(s).map(m => m.x.toISOString().slice(0, 10)),
  marcasDiario: marcasCnmDiario({records: DATOS.recs}, 'NevadosDeChillan').map(m => m.x),
  tarjeta: textoMaxDiaMosaico(s.maxDia).texto, diario: textoMaxDiaDiario(st.max_dia).texto}));""",
              dict(PERIODO, recs=[limpia, s30, s10, sin_techo]),
              previo=_previo_mosaico() + "\n".join(_fuente(src, f) for f in ("applyS38Filter", "computeStats",
                                                                                 "marcasCnmDiario", "mwDiario", "textoMaxDiaDiario"))
              + "\nfunction enPeriodo() { return true; }\n")
    assert o["sol"][0] == "☀ de día: 50,0 MW (pasada diurna: puede incluir reflejo solar) · ⊘ otra pasada de día " \
                          "(30,0 MW): " + TECHO
    assert o["sol"][1] == "☀ de día: 70,0 MW (pasada diurna: puede incluir reflejo solar)"
    assert o["marcas"] == ["2026-12-07", "2026-12-08"] and o["marcasDiario"] == ["2026-12-07"]   # S253: el mosaico marca también el día
    assert o["tarjeta"].startswith("☀ máx. de día del período: 70,0 MW · ") and "⊘" not in o["tarjeta"]
    assert o["diario"] == "☀ máx. de día: 70,00 MW"


def _previo_diario():
    src = (FRONT / "diario.html").read_text(encoding="utf-8")
    return ("const T0 = Date.parse(DATOS.t0), T1 = Date.parse(DATOS.t1);\n"
            "function enPeriodo(t) { return Number.isFinite(t) && t >= T0 && t <= T1; }\n"
            "function eqVrpDisplay(r) { return r._y || 0; }\n"
            + "\n".join(_fuente(src, f) for f in ("applyS38Filter", "computeStats", "marcasCnmDiario", "mwDiario", "textoMaxDiaDiario",
                                                  "nombreSensor"))
            + "\n")


def test_marcas_y_maximo_de_dia_del_diario():
    o = _node("""
const st = computeStats({records: DATOS.recs}, [], 'NevadosDeChillan');
const sinSat = DATOS.recs.filter(r => !['2026-12-03 19:42', '2026-12-09 19:30', '2026-11-26 19:30'].includes(r.datetime_utc));
const h = computeStats({records: DATOS.hueco}, [], 'NevadosDeChillan');
process.stdout.write(JSON.stringify({
  maxDia: [st.max_dia.v, st.max_dia.rec.datetime_utc], maxNoche: st.max_us,
  marcas: marcasCnmDiario({records: DATOS.recs}, 'NevadosDeChillan'),
  max: textoMaxDiaDiario(st.max_dia),
  ctrl: textoMaxDiaDiario(computeStats({records: sinSat}, [], 'NevadosDeChillan').max_dia),
  hueco: textoMaxDiaDiario(h.max_dia),
  sinDia: computeStats({records: [DATOS.recs[4]]}, [], 'NevadosDeChillan').max_dia,
  nada: textoMaxDiaDiario(null)}));""",
              dict(PERIODO, recs=TODOS + [_rec("2026-12-10 19:12", "VIIRS_NOAA21", 0.0, px_mir_hueco_crater=2)],
                   hueco=[HUECO, DIA_1210]), previo=_previo_diario())
    # el máximo de día es del período y con la potencia de la vista: ni el de 900 (fuera) ni el de 500 (artefacto)
    assert o["maxDia"] == [116.736, "2026-12-03 19:42"]
    assert o["maxNoche"] == 38.257                         # «Max VRP» sigue siendo de la noche
    # rayas huecas: 11-26 y 12-09 (sólo la de día saturada) y 12-03; no la de día sin medir (12-10 19:12), ni la
    # saturada en 0 para la vista (12-05), ni la de fuera del período (11-20)
    assert o["marcas"] == [{"x": "2026-11-26", "noMedido": False, "sat": True},
                           {"x": "2026-12-03", "noMedido": False, "sat": True},
                           {"x": "2026-12-09", "noMedido": False, "sat": True}]
    assert o["max"]["texto"] == "☀ máx. de día: 116,74 MW · ⊘ " + TECHO
    assert "2026-12-03 19:42 UTC" in o["max"]["title"] and "VIIRS NOAA-21 375 m" in o["max"]["title"]
    assert o["ctrl"]["texto"] == "☀ máx. de día: 39,57 MW" and "saturad" not in o["ctrl"]["title"]
    # la máxima de día con el cráter sin medir (sin saturación): su número, sin aviso nuevo
    assert o["hueco"]["texto"] == "☀ máx. de día: 300,00 MW" and "cráter" not in o["hueco"]["title"]
    assert o["sinDia"] is None and o["nada"] is None


def test_las_vistas_enganchan_el_maximo_de_dia():
    mos = (FRONT / "mosaico.html").read_text(encoding="utf-8")
    # S225 (tarjeta simple): el máximo de día salió de la tarjeta del mosaico; textoMaxDiaMosaico queda, probada arriba
    assert "textoMaxDiaMosaico(" not in _fuente(mos, "renderMosaico")
    assert "return { rec: lnm.rec, title:" in mos
    assert "craterNoMedido: { marcas: marcasSparkline(sparkData) }" in mos
    assert "etiquetaSolSparkline(ctx.parsed.y, sparkData.diaM && sparkData.diaM[ctx.dataIndex]," in mos
    assert "sparkData.diaSatOtra && sparkData.diaSatOtra[ctx.dataIndex])" in mos
    dia = (FRONT / "diario.html").read_text(encoding="utf-8")
    assert "max_dia: jsonData && typeof DiurnoTablero !== \"undefined\"" in dia
    assert "textoMaxDiaDiario(stats.max_dia)" in dia
    assert "marcasCnm: marcasCnmDiario(jsonData, volcanoName)" in dia
