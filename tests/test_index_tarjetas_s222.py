# -*- coding: utf-8 -*-
"""S222: las tarjetas de volcanes de index.html con color estable, recuadro rojo de dato nuevo y textos sin repetir
(aprobado por Nicolás el 2026-12-13). Sólo display: no cambia qué se calcula (la cadena vrpTablero, mirovaEqVrpDisplay,
mirovaEqVrp, ni lo que publica cada tarjeta).

POR QUÉ.
  * Color estable. El borde (y con él el minigráfico) tomaba el color del nivel de la última detección de 48 h, así que
    el verde se apagaba solo cuando la ventana vencía, sin que llegara nada. Es el mismo síntoma que el mosaico corrigió
    en #1329: el borde queda fijo, el nivel sigue en el número y en el rótulo, y cada barra del minigráfico toma el color
    del nivel de su propio máximo diario (no el de la última detección de 48 h, que vence).
  * Recuadro de dato nuevo. La misma definición del mosaico (frontend/aviso_nuevo.js): una pasada con anomalía que este
    navegador no había visto, de las últimas 48 h, con línea base en la primera visita. index.html guarda lo visto con
    su PROPIA clave de localStorage: index sondea cada 5 min y el mosaico cada 15; con la clave compartida, index
    guardaría casi siempre primero la pasada como vista y el mosaico de la pantalla de pared no la vería como nueva ni
    sonaría (aviso_nuevo.js: sólo suenan las dos pestañas si las dos ven la llegada antes de que cualquiera guarde).
    index no suena: no es el tablero de pared.
  * Textos. La última pasada salía dos veces (absoluta en una línea y relativa en el pie), «sin detección en 48 h»
    repetía el rótulo «Sin anomalía», «sin pasadas nocturnas hasta la noche» no decía nada y «sin detecciones · 30 d»
    repetía el rótulo bajo un gráfico vacío. Cada dato va una vez.
  * Rótulo cortado: con nombres largos el rótulo de nivel se salía de la tarjeta («SIN ANOMALÍ»); ahora baja a su propia
    línea cuando no cabe al lado del nombre.

QUÉ FIJA, con node sobre frontend/aviso_nuevo.js y funciones extraídas de frontend/index.html:
(1) el módulo acepta una clave propia y no toca la del mosaico; index usa la suya.
(2) qué pasada cuenta (el predicado del mosaico) y la revisión: línea base, novedad, archivo sin leer, memoria de respaldo.
(3) la tarjeta no toma la clase del nivel; recuadro, «visto», clic y aviso de la fila; no hay sonido.
(4) textos de cada estado.
(5) rótulo con ajuste de línea (desde la parte 5 de S222, en la línea del número en las tarjetas completas); minigráfico de barras coloreado por el nivel de cada barra.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
INDEX = FRONT / "index.html"
MODULO = FRONT / "aviso_nuevo.js"
CSS = FRONT / "vista_volcan.css"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="se prueba con node")

H = 3600000
AHORA = 1765600000000   # 2025-12-13 04:26:40 UTC, fijo


def _src():
    return INDEX.read_text(encoding="utf-8")


def _fuente(src, nombre):
    m = re.search(r"(?<![A-Za-z0-9_.])function\s+" + re.escape(nombre) + r"\s*\(", src)
    if not m:
        raise AssertionError("no encontré la función " + nombre)
    i = src.index("{", m.end())
    prof = 0
    for j in range(i, len(src)):
        prof += {"{": 1, "}": -1}.get(src[j], 0)
        if prof == 0:
            return src[m.start():j + 1]
    raise AssertionError("llave sin cerrar en " + nombre)


def _node(js, datos=None):
    r = subprocess.run(["node", "-e", "'use strict';\nconst DATOS = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n" + js],
                       input=json.dumps(datos), capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout)


ALMACEN = ("function almacen() { const m = {}; return { getItem: k => (k in m ? m[k] : null), "
           "setItem: (k, v) => { m[k] = String(v); }, _m: m }; }\n")


# ── (1) clave propia ────────────────────────────────────────────────────────────────────────────────────────────────

def test_modulo_acepta_clave_propia_sin_tocar_la_del_mosaico():
    o = _node("const A = require(" + json.dumps(str(MODULO)) + ");\n" + ALMACEN + """
const s = almacen();
const e = A.cargar(s, null, A.CLAVE_VISTOS_INDEX);
A.revisar(e, 'Lascar', [{clave: 'VIIRS_NOAA20|2025-12-13 03:00', t: %(a)d - 3600000, nocturna: true}], %(a)d);
const ok = A.guardar(s, e, A.CLAVE_VISTOS_INDEX);
const otro = A.leer(s);                                  // la del mosaico, por defecto
const propio = A.leer(s, A.CLAVE_VISTOS_INDEX);
process.stdout.write(JSON.stringify({ok, claves: Object.keys(s._m).sort(), otro: Object.keys(otro.v),
  propio: Object.keys(propio.v), ki: A.CLAVE_VISTOS_INDEX, km: A.CLAVE_VISTOS}));""" % {"a": AHORA})
    assert o["ok"] is True
    assert o["ki"] == "vrp_index_vistos_v1" and o["km"] == "vrp_mosaico_vistos_v1"
    assert o["claves"] == ["vrp_index_vistos_v1"], "index no escribe en la clave del mosaico"
    assert o["otro"] == [] and o["propio"] == ["Lascar"]


def test_index_carga_el_modulo_y_usa_su_clave_y_no_suena():
    src = _src()
    lineas = src.splitlines()
    # G8: en la línea de los scripts, para no correr las citas archivo:línea (isValidDetection en la 1706 desde S226; 1807 desde S223, parte 7)
    assert [i for i, l in enumerate(lineas, 1) if '<script src="aviso_nuevo.js">' in l] == \
           [i for i, l in enumerate(lineas, 1) if 'src="provisorio_nrt.js"' in l]
    assert lineas[1705].startswith("function isValidDetection("), "isValidDetection sigue en la línea 1706 (G8)"
    assert "AvisoNuevo.CLAVE_VISTOS_INDEX" in src
    for f in ("revisarNuevos", "guardarAvisos", "pintarAvisoNuevos", "marcarVistoTarjeta"):
        cuerpo = _fuente(src, f)
        for llamada in ("AvisoNuevo.cargar(", "AvisoNuevo.guardar(", "AvisoNuevo.leer("):
            for m in re.finditer(re.escape(llamada) + r"([^;]*)", cuerpo):
                assert "CLAVE_AVISOS" in m.group(1), f + ": " + m.group(0)
    assert "crearSonido" not in src and ".sonar(" not in src and "debeSonar" not in src, "index no suena"


# ── (2) qué pasada cuenta y la revisión ──────────────────────────────────────────────────────────────────────────────

def _previo_revision(src):
    # `window` antes del require: el módulo pregunta typeof window y una const aún sin iniciar lo haría fallar
    return (ALMACEN + "let ALM = almacen();\nconst window = { get localStorage() { return ALM; } };\n"
            "const A = require(" + json.dumps(str(MODULO)) + ");\nglobalThis.AvisoNuevo = A;\n"
            "function parseUtcMs(s) { return Date.parse(String(s).replace(' ', 'T') + 'Z'); }\n"
            "function isSummitDetection(r) { return r.distance_class !== 'far'; }\n"
            "function isValidDetection(r) { return (r.vrp_mw || 0) > 0; }\n"
            "function isThermalArtifact(r) { return r._artefacto === true; }\n"
            "function mirovaEqVrpDisplay(r, innerKm, includeFar) { if (includeFar !== false) throw new Error('includeFar'); return r.vrp_mw || 0; }\n"
            "let VOLCANOES = [{name: 'Lascar', display: 'Láscar', inner_radius_km: 5}, {name: 'Isluga', display: 'Isluga', inner_radius_km: 5}];\n"
            "let allData = {};\nlet AHORA_MS = %d;\nDate.now = () => AHORA_MS;\n" % AHORA
            + "\n".join(_fuente(src, f) for f in ("pasadasParaAviso", "almacenAvisos", "guardarAvisos", "revisarNuevos"))
            + "\n" + re.search(r"^const CLAVE_AVISOS = [^\n]*$", src, re.M).group(0)
            + "\n" + re.search(r"^let _estadoAvisos = [^\n]*$", src, re.M).group(0)
            + "\n" + re.search(r"^const _almacenVacio = [^\n]*$", src, re.M).group(0) + "\n")


def _rec(dt, vrp, **extra):
    return dict({"datetime_utc": dt, "sensor": "VIIRS_NOAA20", "vrp_mw": vrp, "distance_class": "summit"}, **extra)


def test_pasadas_para_aviso_usa_el_predicado_del_mosaico():
    src = _src()
    recs = [_rec("2025-12-13 03:00", 1.2), _rec("2025-12-13 02:00", 0), _rec("2025-12-13 01:00", 3, distance_class="far"),
            _rec("2025-12-12 23:00", 2, _artefacto=True),
            _rec("2025-12-12 22:00", 2, diag_codigo_mirova={"motivo_vacio": "escena_invalida"}),
            _rec("2025-12-12 18:00", 0.4, sensor="MODIS_AQUA", _diurna=True)]
    o = _node(_previo_revision(src) + "process.stdout.write(JSON.stringify(pasadasParaAviso(VOLCANOES[0], DATOS)));", recs)
    assert [(p["clave"], p["nocturna"]) for p in o] == [("VIIRS_NOAA20|2025-12-13 03:00", True),
                                                        ("MODIS_AQUA|2025-12-12 18:00", False)], o


def test_revision_linea_base_novedad_y_archivo_sin_leer():
    src = _src()
    o = _node(_previo_revision(src) + """
allData = { Lascar: { records: [DATOS.base] }, Isluga: { records: [DATOS.base] } };
revisarNuevos();                                    // primera visita: línea base
const p0 = AvisoNuevo.pendientes(_estadoAvisos, ['Lascar', 'Isluga'], AHORA_MS);
allData = { Lascar: { records: [DATOS.base, DATOS.nueva] },
            Isluga: { records: [], falla: { propio: 'HTTP 404', propioConservado: false } } };
AHORA_MS += 600000;
revisarNuevos();
const p1 = AvisoNuevo.pendientes(_estadoAvisos, ['Lascar', 'Isluga'], AHORA_MS);
allData.Isluga = { records: [DATOS.base] };          // vuelve a leerse: lo visto no se borró
revisarNuevos();
const p2 = AvisoNuevo.pendientes(_estadoAvisos, ['Lascar', 'Isluga'], AHORA_MS);
process.stdout.write(JSON.stringify({p0, p1, p2, claves: Object.keys(ALM._m)}));""",
              {"base": _rec("2025-12-13 01:00", 0.5), "nueva": _rec("2025-12-13 03:30", 0.7, sensor="VIIRS_NOAA21")})
    assert o["p0"] == [], "la primera visita es línea base"
    assert o["p1"] == ["Lascar"], o
    assert o["p2"] == ["Lascar"], "Isluga no se volvió nueva tras el archivo sin leer"
    assert o["claves"] == ["vrp_index_vistos_v1"]


def test_revision_con_almacen_bloqueado_usa_la_memoria():
    src = _src()
    o = _node(_previo_revision(src) + """
ALM = { getItem() { throw new Error('bloqueado'); }, setItem() { throw new Error('bloqueado'); } };
allData = { Lascar: { records: [DATOS.base] }, Isluga: { records: [] } };
revisarNuevos();
allData.Lascar.records.push(DATOS.nueva); AHORA_MS += 600000;
revisarNuevos();
const p1 = AvisoNuevo.pendientes(_estadoAvisos, ['Lascar'], AHORA_MS);
AHORA_MS += 600000; revisarNuevos();
process.stdout.write(JSON.stringify({p1, fallo: _estadoAvisos._almacenFallo === true,
  sigue: AvisoNuevo.pendientes(_estadoAvisos, ['Lascar'], AHORA_MS)}));""",
              {"base": _rec("2025-12-13 01:00", 0.5), "nueva": _rec("2025-12-13 03:30", 0.7, sensor="VIIRS_NOAA21")})
    assert o == {"p1": ["Lascar"], "fallo": True, "sigue": ["Lascar"]}, o


# ── (3) tarjeta: borde fijo, recuadro, acuse ─────────────────────────────────────────────────────────────────────────

def test_la_tarjeta_no_toma_el_color_del_nivel_y_hay_recuadro():
    src = _src()
    css = CSS.read_text(encoding="utf-8")
    bc = _fuente(src, "buildCards")
    assert "level.cardCls" not in bc, "el borde de la tarjeta ya no cambia con el nivel de 48 h"
    assert not re.search(r"\.volcano-card\.alert-\w+\s*\{", src + css), "sin reglas de color de borde por nivel"
    assert re.search(r"\.volcano-card\.dato-nuevo\s*\{[^}]*animation", css)
    # verificador de #1332: el recuadro no cambia el ancho del borde (con 2 px la tarjeta saltaba 1 px al encender o apagar)
    reglas = re.findall(r"\.volcano-card\.dato-nuevo\s*\{([^}]*)\}", css) + \
             re.findall(r"@keyframes pulso-dato-nuevo\s*\{(.*?)\n\}", css, re.S)
    assert reglas and not any(re.search(r"border(-width)?\s*:|border-\w+-width", r) for r in reglas), reglas
    assert re.search(r"@media \(prefers-reduced-motion: reduce\)\s*\{[^}]*\.volcano-card\.dato-nuevo", css)
    assert "AvisoNuevo.pendiente(_estadoAvisos, v.name" in bc and '" dato-nuevo"' in bc
    assert '"● dato nuevo"' not in bc and '"✓"' in bc and 'setAttribute("aria-label", "Dato nuevo en "' in bc and "stopPropagation" in bc
    assert 'card.id = "tarjeta-" + v.name' in bc
    assert "marcarVistoTarjeta(v.name)" in bc, "abrir el volcán es haberlo visto"
    assert 'id="aviso-nuevos"' in src
    assert 'window.addEventListener("storage"' in src and "ev.key !== CLAVE_AVISOS" in src


def test_cableado_carga_y_sondeo():
    src = _src()
    ini = _fuente(src, "iniciarTablero")
    antes, sondeo = ini.split("setInterval(async", 1)
    carga = antes[antes.index("await Promise.all(VOLCANOES.map(v => loadVolcano(v, { full: _fullHistoryLoaded })));"):]
    assert carga.index("revisarNuevos();") < carga.index("buildCards();"), "la carga revisa antes de pintar"
    cambio = sondeo[sondeo.index("if (changed.length === 0)"):]
    assert cambio.index("revisarNuevos();") < cambio.index("buildCards();"), "el sondeo revisa antes de repintar"


def test_aviso_de_la_fila_nombra_y_lleva_a_cada_tarjeta():
    src = _src()
    pa = _fuente(src, "pintarAvisoNuevos")
    assert '"● Dato nuevo:"' in pa and '"visto todo"' in pa
    assert "scrollIntoView" in pa and "grilla-34" in pa, "abre el bloque de los preliminares si la tarjeta está adentro"


# ── (4) textos ──────────────────────────────────────────────────────────────────────────────────────────────────────

def test_textos_sin_repeticion():
    src = _src()
    bc = _fuente(src, "buildCards")
    assert '"sin detección en 48 h"' not in src, "lo dice el rótulo «Sin anomalía» (48 h en su globo)"
    assert '"última pasada " + fmtLocalCL(lastTime)' not in bc, "la última pasada va una vez, en el pie"
    assert 'hasta la noche"' not in src, "«sin pasadas nocturnas hasta la noche» no decía nada"
    assert 'vrpEl.textContent = vrp > 0 ? vrp.toFixed(2) : "·"' not in bc, "sin el «·» suelto bajo el rótulo"
    o = _node("const DiurnoTablero = {SIMBOLO: '☀'};\n" + "\n".join(_fuente(src, f) for f in (
        "fmtLocalCL", "textoMonitorTarjeta", "tituloMonitorTarjeta", "textoProximaPasada", "rotuloMiniGrafico")) + """
const fresh = {cls: 'mon-fresh', txt: 'última pasada hace 5 h'};   // S225: sin el prefijo de antes
process.stdout.write(JSON.stringify({
  sinDet: textoMonitorTarjeta(fresh, '2025-12-13 08:50', false),
  conDet: textoMonitorTarjeta(fresh, '2025-12-13 08:50', true),
  titulo: tituloMonitorTarjeta('2025-12-13 08:50'), atraso: textoMonitorTarjeta({cls: 'mon-lagging', txt: 'datos atrasados · última pasada hace 2 d'}),
  sinDatos: textoMonitorTarjeta({cls: 'mon-none', txt: 'sin datos en este tablero'}, null, false),
  hueco: textoProximaPasada({estado: 'hueco_diurno'}, true), huecoSinDia: textoProximaPasada({estado: 'hueco_diurno'}, false),
  vencida: textoProximaPasada({estado: 'vencida', transcurridoH: 30, toleranciaH: 20}, false),
  conBarras: rotuloMiniGrafico(3, '30 d'), sinBarras: rotuloMiniGrafico(0, '30 d')}));""")
    # S239: al día, sólo el tiempo; qué es se dice una vez arriba y la hora va en el globo. El atraso, completo.
    assert o["sinDet"] == o["conDet"] == "hace 5 h", o
    assert o["titulo"] == "Última pasada: 13-dic 05:50 (Chile). " and o["atraso"] == "datos atrasados · última pasada hace 2 d", o
    assert o["sinDatos"] == "sin datos en este tablero"
    assert o["hueco"] == o["huecoSinDia"] == " · próxima pasada: de noche"
    assert o["vencida"] == " · pasada vencida hace 10 h"
    assert o["conBarras"] == "" and o["sinBarras"] == "ninguna detección en 30 d"


def test_la_pasada_de_dia_no_se_repite_en_el_pie():
    # S225 (2026-12-14, tarjeta simple): la línea ☀ y la pasada de día del pie salieron las dos de la tarjeta (están en
    # la página del volcán y en la revisión por fecha), así que ya no hay repetición posible; queda que no vuelvan.
    bc = _fuente(_src(), "buildCards")
    assert "vc-mon-dia" not in bc and "vc-diurna" not in bc and "detDia" not in bc


def test_lo_que_no_se_toca_sigue():
    bc = _fuente(_src(), "buildCards")
    assert "avisoCraterTarjeta(" in bc and "marcaFondoNoEstimado(" in bc and "vc-falla-carga" in bc   # #1321 y demás
    assert "badge.textContent = rotuloVolcan(level, d.records, v.name);" in bc
    assert "ordenarVolcanes(VOLCANOES, ordenTarjetas, vrpAhora)" in bc
    assert "renderDetail();" in bc and "irAlDetalle();" in bc


# ── (5) rótulo y minigráfico ────────────────────────────────────────────────────────────────────────────────────────

def test_el_rotulo_baja_de_linea_si_no_cabe():
    src = _src()
    regla = re.search(r"\.vc-header\s*\{([^}]*)\}", src).group(1)
    assert "flex-wrap: wrap" in regla, regla
    assert re.search(r"\.alert-badge\s*\{[^}]*max-width:\s*100%", src)
    css = CSS.read_text(encoding="utf-8")
    # S222 parte 5 (aprobado por Nicolás el 2026-12-13): en las 11 completas el rótulo va en la línea del número, a la
    # derecha (sin detección, solo en esa línea); en las compactas, al lado del nombre. La línea del valor se parte si
    # no cabe, así que el rótulo no se corta.
    fila = re.search(r"\.vc-fila-valor\s*\{([^}]*)\}", css).group(1)
    assert "flex-wrap: wrap" in fila, fila
    assert re.search(r"\.vc-fila-valor \.alert-badge \{ margin-left: auto;", css)
    assert ".vc-fila-valor .alert-badge:only-child { margin-left: 0; }" in css
    bc = _fuente(src, "buildCards")
    assert "if (compacta) hdr.appendChild(badge);" in bc
    assert "val.append(vrpEl, vrpSub); filaValor.appendChild(val);" in bc and "filaValor.appendChild(badge);" in bc
    assert "hdr.append(nameDiv, badge)" not in bc


def test_minigrafico_de_barras_coloreado_por_su_nivel():
    src = _src()
    dm = _fuente(src, "dibujarMiniGrafico")
    assert 'type: "bar"' in dm, "el máximo diario se queda en barras: una por día"
    assert "colorBarraNivel(" in dm and "level.key" not in dm, "el color no depende de la última detección de 48 h"
    assert "dibujarMiniGrafico(canvas, puntos, eje.maxMW)" in _fuente(src, "buildCards")   # S225: con el tope rotulado
    o = _node("""const LEVELS = [{ key: "nd", max: 0 }, { key: "vlow", max: 1 }, { key: "low", max: 10 }, { key: "mod", max: 100 },
  { key: "high", max: 1000 }, { key: "vhigh", max: Infinity }];\n""" + _fuente(src, "getLevel") + "\n" + re.search(r"^const COLOR_NIVEL = .*$", src, re.M).group(0) + "\n" + _fuente(src, "colorBarraNivel") + """
process.stdout.write(JSON.stringify([0.3, 5, 50, 500, 5000].map(colorBarraNivel)));""")
    assert o == ["#dbe4eed9", "#2ecc40d9", "#ffdc00d9", "#ff851bd9", "#ff4136d9"], o   # S243: los de MIROVA
