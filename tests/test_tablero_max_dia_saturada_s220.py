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
    nocturna; el sol del día saturado dice la saturación y el del día limpio no; la tarjeta dice el máximo de día con su
    número y, si saturó, el aviso del techo; el control sin saturación no lo dice.
(3) diario: marcasCnmDiario marca el día con sólo la pasada de día saturada (la de día sin medir sigue sin marca, test
    de r3f5); el texto del máximo de día lleva su número y el aviso, y su control no.
(4) Las dos vistas enganchan el texto a la tarjeta.

DATOS: los diagnósticos son los de data/mirova_equivalent/NevadosDeChillan.json de origin/main del 2026-12-11
(38e93ce50), copiados para no depender del NRT: 2026-12-03 19:42 VIIRS_NOAA21 (vrp_mw y primary_cluster.vrp_mw
116.736; px_saturados_crater 2, px_saturados_al_techo 2), 2026-12-03 05:00 VIIRS_NOAA20 (38.257, 1 y 1), 2026-12-09
19:30 VIIRS_NOAA21 (32.303, 2 y 2), 2026-12-09 05:30 VIIRS_NOAA21 (12.26, 0 y sin valor) y 2026-12-10 18:30
VIIRS_NOAA20 (4.972, 0 y 0). La cifra con el valor del archivo
(43,66 MW en la del 12-03) no está en el record: ninguna vista puede mostrarla hasta que la vía la guarde (SIN DATO).

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Cada caso tiene su control sin saturación y las
mutaciones están contadas en D:\\vrp-trabajo\\temporales\\s220\\saturadas_dia\\mutaciones_salida.txt. (2) ¿Y si la carga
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

TECHO = "potencia estimada con el techo del sensor (el máximo de su escala), puede ser mayor o menor"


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
          "const DATOS = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n"
          "function parseUtcMs(s) { return Date.parse(s.replace(' ', 'T') + ':00Z'); }\n"
          "const N = DiurnoTablero.marcar(DATOS.recs || [], " + json.dumps(chillan["lat"]) + ", "
          + json.dumps(chillan["lon"]) + ");\n" + previo + cuerpo)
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


def test_las_pasadas_reales_son_de_dia_y_de_noche():
    o = _node("process.stdout.write(JSON.stringify(DATOS.recs.map(r => r._diurna)));",
              {"recs": [DIA_1203, NOCHE_1203, DIA_1209, DIA_1210, NOCHE_1209]})
    assert o == [True, False, True, True, False]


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
            + "\n".join(_fuente(src, f) for f in ("fmtVRP", "fmtLocalCL", "etiquetaSensorMosaico", "buildSparklineData",
                                                  "etiquetaDiaSparkline", "etiquetaSolSparkline", "marcasSparkline",
                                                  "textoMaxDiaMosaico")) + "\n")


def test_minigrafico_y_tarjeta_del_mosaico():
    o = _node("""
const s = buildSparklineData(DATOS.recs, 5);
const i = (d) => s.labels.findIndex(x => x.toISOString().slice(0, 10) === d);
const sol = (d) => etiquetaSolSparkline(s.dia[i(d)], s.diaM[i(d)]);
const noche = (d) => etiquetaDiaSparkline(s.values[i(d)], s.observado[i(d)], s.noMedido[i(d)], s.sat[i(d)]);
const ctrl = buildSparklineData(DATOS.recs.filter(r => r.datetime_utc !== '2026-12-03 19:42' && r.datetime_utc !== '2026-12-09 19:30'), 5);
process.stdout.write(JSON.stringify({
  marcas: marcasSparkline(s).map(m => [m.x.toISOString().slice(0, 10), m.noMedido, m.sat]),
  sol: [sol('2026-12-03'), sol('2026-12-09'), sol('2026-12-10')],
  noche: [noche('2026-12-03'), noche('2026-12-09')],
  tarjeta: textoMaxDiaMosaico(s.maxDia), control: textoMaxDiaMosaico(ctrl.maxDia),
  nada: textoMaxDiaMosaico(buildSparklineData([DATOS.recs[1]], 5).maxDia)}));""",
              {"t0": "2026-12-01T00:00:00Z", "t1": "2026-12-11T12:00:00Z",
               "recs": [DIA_1203, NOCHE_1203, DIA_1209, NOCHE_1209, DIA_1210]}, previo=_previo_mosaico())
    # raya hueca también el 12-09, cuya única pasada saturada es de día (F3-301); el 12-10 limpio no lleva
    assert o["marcas"] == [["2026-12-03", False, True], ["2026-12-09", False, True]]
    assert o["sol"][0] == "☀ de día: 117 MW (pasada diurna: puede incluir reflejo solar) · ⊘ MIR saturada en 2 píxeles " \
                          "del cráter: " + TECHO
    assert o["sol"][1].startswith("☀ de día: 32.3 MW") and o["sol"][1].endswith(TECHO)
    assert o["sol"][2] == "☀ de día: 5.0 MW (pasada diurna: puede incluir reflejo solar)"   # control sin aviso
    # la barra nocturna habla de su pasada: el 12-03 saturó también de noche (1 píxel); la noche del 12-09 no saturó,
    # aunque la pasada de día de ese día sí (control: la saturación de día no se le atribuye a la barra nocturna)
    assert o["noche"][0] == "VRP: 38.3 MW · ⊘ MIR saturada en el cráter: " + TECHO
    assert o["noche"][1] == "VRP: 12.3 MW"
    t = o["tarjeta"]
    assert t["texto"].startswith("☀ máx. de día del período: 117 MW · ")
    assert "VIIRS 375" in t["texto"] and "(Chile)" in t["texto"]
    assert t["texto"].endswith(" · ⊘ MIR saturada en 2 píxeles del cráter: " + TECHO)
    assert "2026-12-03 19:42 UTC" in t["title"] and "VIIRS_NOAA21" in t["title"] and "techo del sensor" in t["title"]
    c = o["control"]
    assert c["texto"].startswith("☀ máx. de día del período: 5.0 MW · ") and "saturada" not in c["texto"]
    assert "saturad" not in c["title"]
    assert o["nada"] is None                              # sólo la noche: sin línea de día


def test_marcas_y_maximo_de_dia_del_diario():
    src = (FRONT / "diario.html").read_text(encoding="utf-8")
    previo = ("function enPeriodo() { return true; }\n" + _fuente(src, "marcasCnmDiario") + "\n"
              + _fuente(src, "textoMaxDiaDiario") + "\n")
    o = _node("""
const v = r => r._y;
process.stdout.write(JSON.stringify({
  marcas: marcasCnmDiario({records: DATOS.recs}),
  max: textoMaxDiaDiario(DiurnoTablero.maximoDiurno(DATOS.recs, v)),
  ctrl: textoMaxDiaDiario(DiurnoTablero.maximoDiurno(DATOS.recs.filter(r => r.datetime_utc >= '2026-12-10'), v)),
  nada: textoMaxDiaDiario(null)}));""",
              {"recs": [DIA_1203, NOCHE_1203, DIA_1209, DIA_1210,
                        _rec("2026-12-10 19:12", "VIIRS_NOAA21", 0.0, px_mir_hueco_crater=2)]}, previo=previo)
    # el 12-09 (sólo la de día saturada) gana su raya hueca; la de día sin medir (12-10 19:12) sigue sin marca
    assert o["marcas"] == [{"x": "2026-12-03", "noMedido": False, "sat": True},
                           {"x": "2026-12-09", "noMedido": False, "sat": True}]
    assert o["max"]["texto"] == "☀ máx. de día: 116.74 MW · ⊘ MIR saturada en 2 píxeles del cráter: " + TECHO
    assert "2026-12-03 19:42 UTC" in o["max"]["title"] and "VIIRS_NOAA21" in o["max"]["title"]
    assert o["ctrl"]["texto"] == "☀ máx. de día: 4.97 MW" and "saturad" not in o["ctrl"]["title"]
    assert o["nada"] is None


def test_las_vistas_enganchan_el_maximo_de_dia():
    mos = (FRONT / "mosaico.html").read_text(encoding="utf-8")
    assert "textoMaxDiaMosaico(sparkData.maxDia)" in mos
    assert "craterNoMedido: { marcas: marcasSparkline(sparkData) }" in mos
    assert "etiquetaSolSparkline(ctx.parsed.y, sparkData.diaM && sparkData.diaM[ctx.dataIndex])" in mos
    dia = (FRONT / "diario.html").read_text(encoding="utf-8")
    assert "max_dia: jsonData && typeof DiurnoTablero !== \"undefined\"" in dia
    assert "textoMaxDiaDiario(stats.max_dia)" in dia
