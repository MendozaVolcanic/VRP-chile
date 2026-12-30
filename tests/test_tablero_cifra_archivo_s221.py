# -*- coding: utf-8 -*-
"""S221: el tablero muestra, junto al aviso de saturación, la potencia con el valor del archivo
(diag_codigo_mirova.vrp_mw_valor_archivo, #1315).

POR QUÉ. Cuando el canal de 3,74 µm de VIIRS 375 (I04) satura sobre un foco caliente, producción publica la potencia con
el techo del sensor: reproduce la cifra de MIROVA, pero no es una medición ni una cota (#1282). Desde #1315 el record
guarda además la potencia del mismo detector con la radiancia que trae el archivo, lo que el sensor alcanzó a contar
antes de saturar, que también puede quedarse corta. Hasta aquí el tablero decía «potencia estimada con el techo del sensor»
sin dar la otra cifra, y el operador no tenía cómo ver cuánto pesa el techo en la pasada. Sólo display: no cambia
ninguna potencia publicada, ni el nivel, ni el gráfico.

QUÉ FIJA, ejecutando con node frontend/crater_no_medido.js y funciones reales de mosaico.html y diario.html:
(1) El texto y la explicación del aviso llevan las dos cifras cuando el campo existe y difiere de la publicada; 0,0 se
    dice «sin alerta con el valor del archivo»; null, «no se pudo calcular».
(2) Sin el campo, o con el campo igual a la publicada, el aviso es exactamente el de antes (sin ruido).
(3) Sin saturación al techo el campo no se muestra (la cifra va al lado del aviso, no sola).
(4) Mosaico (sol y barra nocturna del minigráfico, línea del máximo de día y aviso ⊘ de 48 h) y diario (máximo de día)
    la muestran; index y las miniaturas la reciben por el mismo craterNoMedido(r).
(5) Ningún texto nuevo lleva guion largo ni voseo.
(6) Verificador del PR: sin cifra en la pasada lejana, con la publicada en 0, en la escena no medida, si las dos se leen
    iguales al redondeo que se muestra o si el campo no es número ni null; los globos del minigráfico y de la evolución de
    index parten el texto en líneas (CraterNoMedido.lineasGlobo) para que la cifra no se corte en el borde.

DATOS. Nevados de Chillán 2026-12-03 19:42 UTC VIIRS NOAA-21: vrp_mw 116,736 MW con el techo (px_saturados_crater 2,
px_saturados_al_techo 2; data/mirova_equivalent/NevadosDeChillan.json de origin/main) y 43,663 MW con el valor del archivo
(ficha v1.272, PR #1315; el record publicado todavía no trae el campo: lo recibe con el reproceso de los 32 records, así
que aquí se le agrega con ese valor). Los casos 0,0, null e igual son sintéticos sobre el mismo record.

S223 (parte 7 de #1337, opción 3 aprobada por Nicolás el 2026-12-13): la cifra del valor del archivo deja de estar a
la vista. El aviso visible es el rótulo del tope de escala (ROTULO) y la cifra va al globo como el mínimo seguro («al
menos 43.66 MW»); en el minigráfico del mosaico, al globo de la barra. Lo demás que fija esta prueba (cuándo hay cifra,
null, 0,0, lejana, publicada en 0, escena no medida, redondeo, partidor de globos) sigue igual. El detalle nuevo lo fija
tests/test_tablero_saturada_tope_s223.py.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Contra origin/main (sin la cifra) fallan los casos
con cifra; los controles (sin campo, igual, sin techo) fallan si la cifra se muestra siempre. (2) ¿Y si la carga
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

# S223: a la vista, el mismo rótulo con o sin la cifra del archivo; la cifra va al globo.
ROTULO = ("sensor saturado: la cifra no es una medición")
CON_CIFRA = CON_CERO = CON_NULL = SIN_CIFRA = ROTULO
MINIMO_20 = "sólo se sabe que el calor fue al menos 20,00 MW (con el valor del archivo, lo que el sensor alcanzó a contar)"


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
          "const EtiquetaSensor = require(" + json.dumps(str(FRONT / "etiqueta_sensor.js")) + ");\n"
          "const DATOS = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n"
          "function parseUtcMs(s) { return Date.parse(s.replace(' ', 'T') + ':00Z'); }\n"
          "for (const k of Object.keys(DATOS || {})) if (Array.isArray(DATOS[k])) DiurnoTablero.marcar(DATOS[k], "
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


def _chillan(**extra):
    """La pasada real del 2026-12-03 19:42 (ver el docstring), con lo que se le agregue."""
    return _rec("2026-12-03 19:42", "VIIRS_NOAA21", 116.736, px_mir_invalido_crater=1, px_bowtie_crater=1,
                px_saturados_crater=2, px_saturados_al_techo=2, **extra)


REAL = _chillan(vrp_mw_valor_archivo=43.663)
SIN_CAMPO = _chillan()
IGUAL = _chillan(vrp_mw_valor_archivo=116.736)
CERO = _chillan(vrp_mw_valor_archivo=0.0)
NULO = _chillan(vrp_mw_valor_archivo=None)
# sintético: el campo sin saturación al techo en el cráter (no debería pasar; la cifra no va sola)
SIN_TECHO = _rec("2026-12-03 19:42", "VIIRS_NOAA21", 116.736, px_saturados_crater=2, px_saturados_al_techo=0,
                 vrp_mw_valor_archivo=43.663)
# sintéticos sobre la misma pasada (verificador del PR): lejana, publicada en 0, escena no medida, iguales al redondeo que
# se muestra, sin vrp_mw, y el campo con algo que la vía no escribe
LEJANA = dict(_chillan(vrp_mw_valor_archivo=43.663), distance_class="far")
PUB_CERO = dict(_chillan(vrp_mw_valor_archivo=43.663), vrp_mw=0.0)
VACIA = _chillan(vrp_mw_valor_archivo=43.663, motivo_vacio="sin_datos")
REDONDEO = dict(_chillan(vrp_mw_valor_archivo=24.301), vrp_mw=24.304)
SIN_VRP = {k: v for k, v in _chillan(vrp_mw_valor_archivo=43.663).items() if k != "vrp_mw"}
TEXTO = _chillan(vrp_mw_valor_archivo="43.663")
NOCHE = _rec("2026-12-03 05:00", "VIIRS_NOAA20", 38.257, px_saturados_crater=1, px_saturados_al_techo=1)
NOCHE_ARCH = _rec("2026-12-03 05:00", "VIIRS_NOAA20", 38.257, px_saturados_crater=1, px_saturados_al_techo=1,
                  vrp_mw_valor_archivo=20.0)
PERIODO = {"t0": "2026-11-25T00:00:00Z", "t1": "2026-12-11T12:00:00Z"}

MODULO = """
const out = {};
for (const k of Object.keys(DATOS)) {
  const m = CraterNoMedido.craterNoMedido(DATOS[k][0]);
  out[k] = {texto: CraterNoMedido.textoCrater(m), title: CraterNoMedido.tituloCrater(m),
            alTecho: CraterNoMedido.textoCrater(CraterNoMedido.saturadaAlTecho(m)), conCifra: !!m.archivo};
}
process.stdout.write(JSON.stringify(out));"""


def _modulo():
    return _node(MODULO, {"real": [REAL], "sinCampo": [SIN_CAMPO], "igual": [IGUAL], "cero": [CERO], "nulo": [NULO],
                          "sinTecho": [SIN_TECHO], "lejana": [LEJANA], "pubCero": [PUB_CERO], "vacia": [VACIA],
                          "redondeo": [REDONDEO], "sinVrp": [SIN_VRP], "texto": [TEXTO]})


def test_el_aviso_lleva_las_dos_cifras():
    o = _modulo()
    assert o["real"]["texto"] == CON_CIFRA
    assert o["real"]["alTecho"] == CON_CIFRA                    # saturadaAlTecho conserva la cifra
    t = o["real"]["title"]
    assert "116,74 MW" in t and "al menos 43,66 MW" in t
    assert "cercana a la de MIROVA" in t and "no es una medición" in t
    assert "alcanzó a contar" in t and "mínimo seguro" in t
    assert "43.66" not in o["real"]["texto"]                     # S223: la cifra del archivo ya no va a la vista


def test_cero_y_null_se_dicen_con_palabras():
    o = _modulo()
    assert o["cero"]["texto"] == CON_CERO
    assert "sin alerta" in o["cero"]["title"]
    assert o["nulo"]["texto"] == CON_NULL
    assert "no se pudo calcular" in o["nulo"]["title"]


def test_sin_campo_igual_o_sin_techo_el_aviso_es_el_de_antes():
    o = _modulo()
    for k in ("sinCampo", "igual"):
        assert o[k]["texto"] == SIN_CIFRA, k
        assert "al menos" not in o[k]["title"] and "43.66" not in o[k]["title"], k
    assert "valor del archivo" not in o["sinTecho"]["texto"]
    assert not o["sinTecho"]["conCifra"] and not o["sinCampo"]["conCifra"] and not o["igual"]["conCifra"]
    assert o["real"]["conCifra"] and o["cero"]["conCifra"] and o["nulo"]["conCifra"]
    assert "43.66" not in o["sinTecho"]["title"]


def test_sin_cifra_donde_publicada_no_seria_la_que_se_ve():
    o = _modulo()
    for k in ("lejana", "pubCero", "vacia", "redondeo", "texto"):
        assert not o[k]["conCifra"], k
        assert "valor del archivo" not in o[k]["texto"] and "al menos" not in o[k]["title"], k
    # sin vrp_mw: el rótulo y, en el globo, la cifra del archivo, sin inventar la publicada
    assert o["sinVrp"]["texto"] == ROTULO
    assert "al menos 43,66 MW" in o["sinVrp"]["title"] and "La cifra mostrada usa" in o["sinVrp"]["title"]


def _previo_mosaico():
    src = (FRONT / "mosaico.html").read_text(encoding="utf-8")
    return ("const Periodo = {intervalo: () => [Date.parse(DATOS.t0), Date.parse(DATOS.t1)]};\nconst PERIODO = null;\n"
            "function eqVrpDisplay(r) { return r._y || 0; }\nfunction esValorCensurado() { return false; }\n"
            + "\n".join(_fuente(src, f) for f in ("fmtVRP", "fmtLocalCL", "horaTarjeta", "etiquetaSensorMosaico", "buildSparklineData",
                                                  "etiquetaSolSparkline", "textoMaxDiaMosaico", "nombreSensor",
                                                  "avisoCraterMosaico")) + "\n")


def test_mosaico_sol_tarjeta_y_aviso_de_48_h():
    o = _node("""
Date.now = () => Date.parse('2026-12-04T00:00:00Z');
const s = buildSparklineData(DATOS.recs, 5);
const i = s.labels.findIndex(x => x.toISOString().slice(0, 10) === '2026-12-03');
const c = buildSparklineData(DATOS.ctrl, 5);
const ic = c.labels.findIndex(x => x.toISOString().slice(0, 10) === '2026-12-03');
process.stdout.write(JSON.stringify({
  sol: etiquetaSolSparkline(s.dia[i], s.diaM[i], s.diaSatOtra[i]),
  solCtrl: etiquetaSolSparkline(c.dia[ic], c.diaM[ic], c.diaSatOtra[ic]),
  tarjeta: textoMaxDiaMosaico(s.maxDia), aviso: avisoCraterMosaico(DATOS.recs, null, null)}));""",
              dict(PERIODO, recs=[NOCHE, REAL], ctrl=[NOCHE, SIN_CAMPO]), previo=_previo_mosaico())
    assert o["sol"].endswith(" · ⊘ " + CON_CIFRA)
    assert o["solCtrl"].endswith(" · ⊘ " + SIN_CIFRA)            # control: sin el campo, el de antes
    assert o["tarjeta"]["texto"].endswith(" · ⊘ " + CON_CIFRA)
    assert "43,66 MW" in o["tarjeta"]["title"]
    # S253: la tarjeta dice corto «dato saturado»; el texto completo pasó al globo.
    assert o["aviso"]["texto"].startswith("⊘ dato saturado · ") and CON_CIFRA in o["aviso"]["title"]
    assert "43,66 MW" in o["aviso"]["title"]


def _previo_diario():
    src = (FRONT / "diario.html").read_text(encoding="utf-8")
    return ("const T0 = Date.parse(DATOS.t0), T1 = Date.parse(DATOS.t1);\n"
            "function enPeriodo(t) { return Number.isFinite(t) && t >= T0 && t <= T1; }\n"
            "function eqVrpDisplay(r) { return r._y || 0; }\n"
            + "\n".join(_fuente(src, f) for f in ("applyS38Filter", "computeStats", "mwDiario", "textoMaxDiaDiario", "nombreSensor"))
            + "\n")


def test_diario_maximo_de_dia():
    o = _node("""
const t = (k) => textoMaxDiaDiario(computeStats({records: DATOS[k]}, [], 'NevadosDeChillan').max_dia);
process.stdout.write(JSON.stringify({real: t('recs'), cero: t('cero'), ctrl: t('ctrl')}));""",
              dict(PERIODO, recs=[NOCHE, REAL], cero=[NOCHE, CERO], ctrl=[NOCHE, IGUAL]), previo=_previo_diario())
    assert o["real"]["texto"] == "☀ máx. de día: 116,74 MW · ⊘ " + CON_CIFRA
    assert "43,66 MW" in o["real"]["title"]
    assert o["cero"]["texto"] == "☀ máx. de día: 116,74 MW · ⊘ " + CON_CERO
    assert o["ctrl"]["texto"] == "☀ máx. de día: 116,74 MW · ⊘ " + SIN_CIFRA


def test_textos_nuevos_sin_guion_largo_ni_voseo():
    o = _modulo()
    textos = [v for k in ("real", "cero", "nulo") for v in (o[k]["texto"], o[k]["title"])]
    src = (FRONT / "crater_no_medido.js").read_text(encoding="utf-8")
    for t in textos + [src]:
        assert "\u2014" not in t and "\u2013" not in t
        assert not re.search(r"\b(vos|tenés|podés|querés|sabés|mirá|fijate|probá)\b", t, re.I)


def test_el_globo_del_minigrafico_parte_el_texto_sin_perder_la_cifra():
    src = (FRONT / "mosaico.html").read_text(encoding="utf-8")
    o = _node("""
const s = buildSparklineData(DATOS.recs, 5);
const i = s.labels.findIndex(x => x.toISOString().slice(0, 10) === '2026-12-03');
const t = etiquetaSolSparkline(s.dia[i], s.diaM[i], s.diaSatOtra[i]);
const n = etiquetaDiaSparkline(s.values[i], s.observado[i], s.noMedido[i], s.sat[i], s.sinFondo[i], s.satArchivo[i]);
const n0 = etiquetaDiaSparkline(s.values[i], s.observado[i], s.noMedido[i], s.sat[i], s.sinFondo[i], null);
process.stdout.write(JSON.stringify({t, l: lineasGloboSparkline(t), corto: lineasGloboSparkline('VRP: 2,3 MW'), n, n0}));""",
              dict(PERIODO, recs=[NOCHE_ARCH, REAL]),
              previo=_previo_mosaico() + _fuente(src, "lineasGloboSparkline") + _fuente(src, "etiquetaDiaSparkline") + "\n")
    assert len(o["l"]) > 2 and all(len(x) <= 48 for x in o["l"])
    assert " ".join(o["l"]) == o["t"]                            # el mismo texto, sólo partido entre palabras
    assert o["t"].endswith(" · ⊘ " + ROTULO)                    # S223: el sol, el rótulo (la cifra va al globo entero)
    assert o["corto"] == ["VRP: 2,3 MW"]
    # la barra nocturna dice el rótulo y, en su globo, el mínimo de su pasada saturada (sintético: la de noche del 12-03
    # con 20,0 MW); el globo de la barra es la única explicación que tiene, así que lleva el mínimo
    # S253: el día entra en el máximo del día, así que manda la pasada de día (116,736 MW, al menos 43,66).
    assert o["n"] == "VRP: 117 MW · ⊘ " + ROTULO + "; " + MINIMO_20.replace("20,00", "43,66")
    assert o["n0"] == "VRP: 117 MW · ⊘ " + ROTULO                 # sin la cifra, sólo el rótulo
    # el globo usa el partidor para el sol y para la barra nocturna
    assert "return lineasGloboSparkline(etiquetaSolSparkline(ctx.parsed.y," in src
    assert "return lineasGloboSparkline(etiquetaDiaSparkline(sparkData.values[ctx.dataIndex]," in src
    assert "sparkData.satArchivo && sparkData.satArchivo[ctx.dataIndex]))" in src
    # index: el globo de la evolución parte el aviso con el mismo partidor
    idx = (FRONT / "index.html").read_text(encoding="utf-8")
    assert "CraterNoMedido.lineasGlobo(CraterNoMedido.SIMBOLO + \" \" + CraterNoMedido.textoCrater(p.cnm), 90)" in idx


def test_partidor_del_modulo():
    o = _node("""const L = CraterNoMedido.lineasGlobo;
process.stdout.write(JSON.stringify({a: L('uno dos tres cuatro', 9), b: L('x'.repeat(60) + ' y', 48), c: L('', 48)}));""")
    assert o["a"] == ["uno dos", "tres", "cuatro"]
    assert o["b"] == ["x" * 60, "y"]                              # una palabra larga queda sola, entera
    assert o["c"] == []
