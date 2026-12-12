# -*- coding: utf-8 -*-
"""S216 (auditoría Codex ronda 8, R8FV-110 = R8C-105): una pasada sin la MIR sobre el cráter no se lee como calma.

POR QUÉ. Si el píxel del foco pierde la MIR (en MODIS, las bandas 22 y 21 a la vez; en VIIRS, Missing_EV o Cal_Fail),
la vía «código MIROVA» lo deja fuera antes de remuestrear (pipeline/mirova_v750_codigo.py, remuestrear_grilla: sólo
entran los valores finitos) y la interpolación rellena la celda con los vecinos, más fríos. El detector no alerta y la
pasada sale 0 MW sin motivo_vacio (calcular_vrp_desde_grilla). MIROVA, con el mismo dato, también lo pierde: no es
paridad, es transparencia. El record ya lo dice (diag_codigo_mirova.px_mir_hueco_crater, desde #1077) y el tablero lo
avisa desde S194, pero en tres lugares la pasada seguía leyéndose como medida:
  - la fila de «Últimas pasadas» de index decía «sin anomalía» (la marca iba al lado, en otra columna);
  - el aviso de la tarjeta de index y el de mosaico miraban sólo pasadas nocturnas, y el caso de Codex es MODIS de día
    (el frente V de la ronda 8): la tarjeta mostraba «última pasada de día» sin aviso;
  - el conteo del diario contaba sólo pasadas nocturnas.
Nicolás decidió el 2026-12-09: rótulo en el tablero, sin cambiar la potencia ni la detección.

QUÉ FIJA, con node sobre funciones reales de las tres vistas y frontend/crater_no_medido.js:
(1) index, rotuloPasadaSinPublicar: «cráter no medido» (de noche y de día) en la pasada sin MIR sobre el cráter;
    controles: sin marca, bow-tie y sólo saturación siguen «sin anomalía»; la escena no medida sigue con su rótulo.
(2) index, avisoCraterTarjeta: avisa la pasada de día y lo dice («Pasada de día del»); el sensor oculto sigue callado.
(3) mosaico, avisoCraterMosaico: lo mismo en la tarjeta del mosaico; la detección más nueva de otra pasada lo calla.
(4) diario, computeStats: el conteo incluye la pasada de día y dice cuántas son de día; la escena no medida no cuenta.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código de antes? En origin/main (9e4db3369) la fila dice «sin
anomalía», las dos tarjetas callan la de día y el diario cuenta 1 en vez de 2 (salida en
D:/vrp-trabajo/temporales/s216/sinmir/rojo_antes.txt). (2) ¿Y si la carga muriera? `_correr` exige returncode 0 y cada
función se extrae del texto real: si no está, la prueba cae. Cada caso tiene su control que no debe marcar.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
MODULO = FRONT / "crater_no_medido.js"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="las vistas se prueban con node")


def _fuente(src, nombre):
    m = re.search(r"(?<![A-Za-z0-9_])function\s+" + re.escape(nombre) + r"\s*\(", src)
    if not m:
        raise AssertionError("no encontré " + nombre)
    i = src.index(") {", m.end()) + 2
    prof = 0
    for j in range(i, len(src)):
        prof += {"{": 1, "}": -1}.get(src[j], 0)
        if prof == 0:
            return src[m.start():j + 1]
    raise AssertionError("llave sin cerrar en " + nombre)


def _correr(tmp_path, pagina, nombres, cuerpo, datos, previo=""):
    src = (FRONT / pagina).read_text(encoding="utf-8")
    js = ("'use strict';\nconst CraterNoMedido = require(" + json.dumps(str(MODULO)) + ");\n"
          "const EtiquetaSensor = require(" + json.dumps(str(FRONT / "etiqueta_sensor.js")) + ");\n"   # S220
          "const DATOS = " + json.dumps(datos) + ";\n"
          "function parseUtcMs(s) { return Date.parse(s.replace(' ', 'T') + ':00Z'); }\n"
          "const hace = (h) => new Date(Date.now() - h * 3600000).toISOString().slice(0, 16).replace('T', ' ');\n"
          + previo + "\n" + "\n".join(_fuente(src, n) for n in nombres + ["nombreSensor"]) + "\n" + cuerpo)   # S220
    f = tmp_path / "t.js"
    f.write_text(js, encoding="utf-8")
    r = subprocess.run(["node", str(f)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


D0 = {"motivo_vacio": None, "crater_sin_posicion": False, "px_mir_invalido_crater": 0, "px_saturados_crater": None,
      "px_bowtie_crater": None, "px_mir_hueco_crater": 0, "px_tir_hueco_crater": 0}


def _rec(dia=False, **diag):
    """Pasada MODIS de la vía con 0 MW y sin alertados: la forma del caso de Codex (B22 y B21 perdidas en el foco)."""
    r = {"sensor": "MODIS_AQUA", "datetime_utc": "2026-12-08 18:20", "via_codigo_mirova": True, "vrp_mw": 0.0,
         "n_anomalous_pixels": 0, "anomaly_pixels": [], "diag_codigo_mirova": dict(D0, **diag)}
    if dia:
        r["_diurna"] = True
    return r


SIN_MIR = {"px_mir_invalido_crater": 1, "px_mir_hueco_crater": 1}


# ── (1) index: la fila de la tabla ─────────────────────────────────────────────────────────────────────────────────

def test_fila_de_index_no_dice_sin_anomalia(tmp_path):
    datos = [_rec(**SIN_MIR), _rec(dia=True, **SIN_MIR), _rec(),
             _rec(px_mir_invalido_crater=3, px_bowtie_crater=3), _rec(px_saturados_crater=1),
             _rec(motivo_vacio="escena_invalida", **SIN_MIR), _rec(crater_sin_posicion=True)]
    o = _correr(tmp_path, "index.html", ["escenaSinDato", "rotuloPasadaSinPublicar"],
                "process.stdout.write(JSON.stringify(DATOS.map(r => rotuloPasadaSinPublicar(r))));", datos,
                previo="function isValidDetection(r) { return false; }")
    noche, dia, limpio, bowtie, sat, invalida, sin_pos = o
    for x in (noche, dia):
        assert x["texto"] == "cráter no medido" and x["sinDato"] is False, x
        assert "no es lo mismo que un cráter frío" in x["title"] and "MIR sin dato" not in x["texto"], x
    assert sin_pos["texto"] == "cráter no medido"                                # barrido sin posición: tampoco lo vio
    assert limpio["texto"] == bowtie["texto"] == sat["texto"] == "sin anomalía"  # controles
    assert invalida["texto"] == "escena sin datos" and invalida["sinDato"] is True


# ── (2) index: la tarjeta ──────────────────────────────────────────────────────────────────────────────────────────

def _previo_index():
    src = (FRONT / "index.html").read_text(encoding="utf-8")
    return ("function el(tag, cls) { return {tag, className: cls || '', textContent: '', title: ''}; }\n"
            "function isSensorVisible(r) { return !r.oculto; }\n" + _fuente(src, "fmtLocalCL") + "\n")


def test_tarjeta_de_index_avisa_la_pasada_de_dia(tmp_path):
    cuerpo = """
const dia = Object.assign({}, DATOS.dia, {datetime_utc: hace(3)});
const noche = Object.assign({}, DATOS.noche, {datetime_utc: hace(10)});
const oculto = Object.assign({}, DATOS.dia, {datetime_utc: hace(1), oculto: true});
const limpio = Object.assign({}, DATOS.limpio, {datetime_utc: hace(2), _diurna: true});
const txt = (x) => x ? x.textContent : null;
process.stdout.write(JSON.stringify([txt(avisoCraterTarjeta('vc', [dia, noche, oculto, limpio], null)),
  txt(avisoCraterTarjeta('vc', [noche, limpio], null)), txt(avisoCraterTarjeta('vc', [oculto, limpio], null)),
  avisoCraterTarjeta('vc', [dia], null) ? avisoCraterTarjeta('vc', [dia], null).title : null]));"""
    o = _correr(tmp_path, "index.html", ["avisoCraterTarjeta"], cuerpo,
                {"dia": _rec(dia=True, **SIN_MIR), "noche": _rec(**SIN_MIR), "limpio": _rec()}, previo=_previo_index())
    assert re.fullmatch(r"⊘ Pasada de día del \d\d-\w+\.? \d\d:\d\d \(Chile\), MODIS Aqua 1 km: cráter no medido: "
                        r"MIR sin dato en 1 píxel", o[0] or ""), o[0]
    assert re.fullmatch(r"⊘ Pasada del \d\d-\w+\.? \d\d:\d\d \(Chile\), MODIS Aqua 1 km: cráter no medido: MIR sin dato en "
                        r"1 píxel", o[1] or ""), o[1]                            # la nocturna, como antes
    assert o[2] is None                                                          # sensor oculto: calla
    assert o[3].startswith("Pasada de día del ") and " UTC. " in o[3], o[3]


# ── (3) mosaico: la tarjeta ────────────────────────────────────────────────────────────────────────────────────────

def test_tarjeta_de_mosaico_avisa_la_pasada_de_dia(tmp_path):
    cuerpo = """
const dia = Object.assign({}, DATOS.dia, {datetime_utc: hace(3)});
const noche = Object.assign({}, DATOS.noche, {datetime_utc: hace(10)});
const limpio = Object.assign({}, DATOS.limpio, {datetime_utc: hace(2)});
const det = Object.assign({}, DATOS.limpio, {datetime_utc: hace(1), vrp_mw: 3});
const a = avisoCraterMosaico([dia, noche, limpio], null, null);
process.stdout.write(JSON.stringify([a && a.texto, a && a.title.length > 0,
  (avisoCraterMosaico([noche, limpio], null, null) || {}).texto || null,
  avisoCraterMosaico([limpio], null, null), avisoCraterMosaico([dia, det], det, det.datetime_utc)]));"""
    o = _correr(tmp_path, "mosaico.html", ["fmtLocalCL", "avisoCraterMosaico"], cuerpo,
                {"dia": _rec(dia=True, **SIN_MIR), "noche": _rec(**SIN_MIR), "limpio": _rec()})
    # S217: la tarjeta del mosaico da la hora como la de index.html (hora de Chile; la UTC, en el title).
    assert re.fullmatch(r"⊘ Pasada de día del \d\d-\w+\.? \d\d:\d\d \(Chile\), MODIS Aqua 1 km: cráter no medido: MIR sin "
                        r"dato en 1 píxel", o[0] or ""), o[0]
    assert o[1] is True
    assert re.fullmatch(r"⊘ Pasada del \d\d-\w+\.? \d\d:\d\d \(Chile\), MODIS Aqua 1 km: cráter no medido: MIR sin dato en "
                        r"1 píxel", o[2] or ""), o[2]
    assert o[3] is None                                                          # control
    assert o[4] is None                                                          # detección más nueva de otra pasada


def test_mosaico_la_tarjeta_usa_la_funcion():
    src = (FRONT / "mosaico.html").read_text(encoding="utf-8")
    # La llamada en la tarjeta (no la definición) y que el resultado se pinte.
    assert "const anm = avisoCraterMosaico(records, latestRec, latestTs);" in src
    assert 'if (anm) card.appendChild(el("div", { className: "mc-crater-no-medido", title: anm.title, textContent: anm.texto }));' in src


# ── (4) diario: el conteo ──────────────────────────────────────────────────────────────────────────────────────────

def test_conteo_del_diario_cuenta_la_de_dia(tmp_path):
    previo = """
const applyS38Filter = x => x;
const enPeriodo = () => true;
const eqVrpDisplay = r => r.vrp_mw || 0;
"""
    cuerpo = """
const s = computeStats({ records: DATOS }, [], "X");
process.stdout.write(JSON.stringify([s.crater_no_medido, s.crater_no_medido_dia, computeStats(null, [], "X").crater_no_medido_dia]));"""
    datos = [_rec(**SIN_MIR), dict(_rec(**SIN_MIR), datetime_utc="2026-12-08 05:10"),
             dict(_rec(dia=True, **SIN_MIR), datetime_utc="2026-12-08 14:30"), _rec(),
             dict(_rec(dia=True, motivo_vacio="sunglint", **SIN_MIR), datetime_utc="2026-12-08 15:10")]
    o = _correr(tmp_path, "diario.html", ["computeStats"], cuerpo, datos, previo=previo)
    assert o == [3, 1, None], o                    # 2 de noche + 1 de día; la de día con motivo_vacio no cuenta


def test_diario_el_texto_dice_cuantas_son_de_dia():
    src = (FRONT / "diario.html").read_text(encoding="utf-8")
    assert "stats.crater_no_medido_dia" in src and "de día" in src[src.index("if (stats.crater_no_medido)"):][:1500]


# ── (5) verificador limpio de #1250: D1 y D2 ───────────────────────────────────────────────────────────────────────
# D1: una pasada con hueco de MIR y píxeles anómalos no publicados dice «cráter no medido» (misma precedencia que el
# gráfico de evolución, todasPasadasEvol) y el title cuenta que además hubo anómalos; antes nadie fijaba el orden.
# D2: la insignia de nivel (tarjeta y encabezado del detalle de index, tarjeta de mosaico), la barra «Estado actual» y
# el popup del mapa decían «Sin anomalía» cuando la única pasada nocturna de 48 h no midió el cráter. «Sin anomalía»
# exige ahora una pasada de 48 h que sí lo midió (lastEventTime(records, true)); si no la hay, «Cráter no medido».
# diario.html no tiene insignia de nivel: su recuadro dice «Sin detecciones nuestras ni alertas MIROVA», que es cierto.

def test_fila_hueco_con_anomalos_no_publicados(tmp_path):
    datos = [dict(_rec(**SIN_MIR), n_anomalous_pixels=2), dict(_rec(), n_anomalous_pixels=2)]
    o = _correr(tmp_path, "index.html", ["escenaSinDato", "rotuloPasadaSinPublicar"],
                "process.stdout.write(JSON.stringify(DATOS.map(r => rotuloPasadaSinPublicar(r))));", datos,
                previo="function isValidDetection(r) { return false; }")
    assert o[0]["texto"] == "cráter no medido", o[0]
    assert "Además hubo píxeles anómalos que no se publican" in o[0]["title"], o[0]["title"]
    assert o[1]["texto"] == "anomalía no publicada"                              # control: sin hueco


ND = {"key": "nd", "label": "Sin datos"}
BAJO = {"key": "low", "label": "Bajo"}


@pytest.mark.parametrize("pagina", ["index.html", "mosaico.html"])
def test_rotulo_nivel_dice_crater_no_medido(tmp_path, pagina):
    cuerpo = ("const ND = " + json.dumps(ND) + ", BAJO = " + json.dumps(BAJO) + ", T = '2026-11-19 05:00', V = '2026-11-15 05:00';\n"
              "process.stdout.write(JSON.stringify([rotuloNivel(ND, T, null), rotuloNivel(ND, T, V), rotuloNivel(ND, T, T),"
              " rotuloNivel(ND, null, null), rotuloNivel(BAJO, T, null), rotuloNivel(ND, T)]));")
    o = _correr(tmp_path, pagina, ["rotuloNivel"], cuerpo, None,
                previo="Date.now = () => Date.parse('2026-11-20T05:00:00Z');")
    assert o == ["Cráter no medido", "Cráter no medido", "Sin anomalía", "Sin datos", "Bajo", "Sin anomalía"], o


@pytest.mark.parametrize("pagina,extra", [("index.html", ["escenaSinDato"]), ("mosaico.html", [])])
def test_ultima_pasada_con_crater_medido(tmp_path, pagina, extra):
    datos = [dict(_rec(**SIN_MIR), datetime_utc="2026-11-19 05:00"), dict(_rec(), datetime_utc="2026-11-17 05:00"),
             dict(_rec(px_saturados_crater=1), datetime_utc="2026-11-16 05:00")]
    cuerpo = ("process.stdout.write(JSON.stringify([lastEventTime(DATOS), lastEventTime(DATOS, true),"
              " lastEventTime([DATOS[0]], true), lastEventTime([DATOS[2]], true)]));")
    o = _correr(tmp_path, pagina, extra + ["lastEventTime"], cuerpo, datos)
    assert o == ["2026-11-19 05:00", "2026-11-17 05:00", None, "2026-11-16 05:00"], o   # la saturada sí midió


def test_barra_estado_actual_cuenta_crater_no_medido(tmp_path):
    datos = {"sinmir": [dict(_rec(**SIN_MIR), datetime_utc="2026-11-19 05:00")],
             "limpio": [dict(_rec(), datetime_utc="2026-11-19 05:00")]}
    previo = ("const getLevel = v => (v > 0 ? { key: 'low' } : { key: 'nd' });\n"
              "const latestVRP = () => 0;\nDate.now = () => Date.parse('2026-11-20T05:00:00Z');\n")
    cuerpo = ("const N = {Lascar: nivelEstado(DATOS.sinmir, false, 5), Llaima: nivelEstado(DATOS.limpio, false, 5),"
              " Antuco: nivelEstado(DATOS.sinmir, false, 5)};\n"
              "const V = [{name: 'Lascar'}, {name: 'Llaima'}, {name: 'Antuco', fuente: 'sombra_34'}];\n"
              "process.stdout.write(JSON.stringify([N.Lascar, N.Llaima, contarEstadoTablero(V, v => N[v.name])]));")
    o = _correr(tmp_path, "index.html", ["escenaSinDato", "lastEventTime", "rotuloNivel", "nivelEstado", "esPreliminar",
                                         "contarEstadoTablero"], cuerpo, datos, previo=previo)
    assert o[0] == "cnm" and o[1] == "na", o
    assert o[2]["principales"]["cnm"] == 1 and o[2]["principales"]["na"] == 1 and o[2]["principales"]["nd"] == 0, o
    assert o[2]["preliminares"] == {"con_anomalia": 0, "total": 1}, o          # cráter no medido no es «con anomalía»


def test_cada_lugar_del_nivel_pasa_la_pasada_con_crater():
    idx = (FRONT / "index.html").read_text(encoding="utf-8")
    assert "badge.textContent = rotuloNivel(level, lastTime, lastEventTime(d.records, true));" in _fuente(idx, "buildCards")
    assert "rotuloNivel(level, lastEventTime(filtered), lastEventTime(filtered, true))" in idx       # encabezado del detalle
    assert "rotuloNivel(lv, lastEventTime(d.records), lastEventTime(d.records, true))" in idx       # popup del mapa
    assert "rotuloNivel({ key: \"nd\" }, lastEventTime(records), lastEventTime(records, true))" in _fuente(idx, "nivelEstado")
    barra = _fuente(idx, "buildAlertSummary")
    assert "counts.cnm" in barra and '"Cráter no medido"' in barra
    assert idx.count("rotuloNivel(") == 5                                        # definición y cuatro usos, todos arriba
    mos = (FRONT / "mosaico.html").read_text(encoding="utf-8")
    assert "rotuloNivel(level, lastEventTime(records), lastEventTime(records, true))" in mos
    assert mos.count("rotuloNivel(") == 2
