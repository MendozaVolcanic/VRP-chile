# -*- coding: utf-8 -*-
"""S222: el mosaico avisa la llegada de una pasada con anomalía y dibuja un punto por pasada (aprobado por Nicolás el
2026-12-13). Sólo display: no cambia qué se calcula (la cadena vrpTablero, mirovaEqVrpDisplay, mirovaEqVrp sigue igual).

POR QUÉ.
  * Color estable. El borde de la tarjeta salía del nivel de la última detección de 48 h, así que cambiaba solo cuando
    la ventana vencía: en los 14 días al 2026-12-13 cambió 60 veces (37 en 8 de los 11 con MIROVA y 23 en 9
    preliminares), casi siempre de verde a gris sin que llegara nada. El borde queda fijo y se reserva para el recuadro
    rojo de dato nuevo. La frescura (mon-*) no se pierde: pasa al texto del pie con «⚠» y a un resumen en la cabecera,
    sin pintar la tarjeta (en esos 14 días no cambió nunca: cuando cambia, es una falla que hay que leer).
  * Recuadro de dato nuevo. Cada volcán tiene 8 pasadas por día en promedio (10 a 18 los del NRT) y 0 a 4 con anomalía;
    un recuadro por pasada encendería casi todas las tarjetas tras cada corrida del NRT. Se marca la pasada con anomalía
    nueva (la que agrega un punto al gráfico), comparando contra el conjunto de pasadas ya vistas (sensor y hora)
    guardado en localStorage: así una pasada vieja de otro sensor que llega tarde también cuenta, y recargar no repite.
  * Sonido sólo para la anomalía nocturna nueva de un volcán con MIROVA, detectada mientras la página está abierta (no
    en la carga), con el sonido apagado hasta que alguien lo active, porque el tablero es público.
  * Puntos: un punto por pasada, rojo bajo 5 km y gris claro desde 5 km (el negro de MIROVA no se ve en fondo oscuro).

QUÉ FIJA, ejecutando con node el módulo frontend/aviso_nuevo.js y funciones extraídas de frontend/mosaico.html:
(1) línea base sin novedades en la primera visita; novedad, persistencia al recargar, plazo y acuse; pasada tardía;
    ventana de 48 h; una lectura fallida no borra lo visto; almacenamiento ilegible.
(2) cuándo suena; estados del sonido y que sonar() no finge.
(3) la tarjeta no toma la clase del nivel y el CSS de frescura no pinta; textos del pie y de la cabecera.
(4) buildSparklineData arma una pasada por punto con la distancia del tablero; renderSparkline ya no es de barras y
    colorea cada punto por distancia; el globo de la pasada dice la saturación (#1321; S223: el rótulo del tope de
    escala y el mínimo con el valor del archivo).
(5) cableado: la carga fija la línea base y el refresco es el que puede sonar.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
MOSAICO = FRONT / "mosaico.html"
MODULO = FRONT / "aviso_nuevo.js"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="se prueba con node")

H = 3600000
AHORA = 1765600000000   # 2025-12-13 04:26:40 UTC, fijo para que la prueba no dependa del reloj


def _src():
    return MOSAICO.read_text(encoding="utf-8")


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


def _con_modulo(js):
    return ("const A = require(" + json.dumps(str(MODULO)) + ");\n"
            "function almacen() { const m = {}; return { getItem: k => (k in m ? m[k] : null), "
            "setItem: (k, v) => { m[k] = String(v); }, _m: m }; }\n" + js)


def _p(clave, horas_atras, nocturna=True):
    return {"clave": clave, "t": AHORA - horas_atras * H, "nocturna": nocturna}


# ── (1) qué es nuevo ───────────────────────────────────────────────────────────────────────────────────────────────

def test_primera_visita_es_linea_base_sin_novedad():
    o = _node(_con_modulo("""
const e = A.leer(almacen());
const r = A.revisar(e, 'Lascar', DATOS.p, %d);
process.stdout.write(JSON.stringify({r, pend: A.pendiente(e, 'Lascar', %d)}));""" % (AHORA, AHORA)),
              {"p": [_p("VIIRS_NOAA20|2025-12-13 05:00", 3), _p("MODIS_AQUA|2025-12-12 06:00", 22)]})
    assert o["r"]["lineaBase"] is True and o["r"]["nuevas"] == [], o
    assert o["pend"] is False


def test_pasada_nueva_enciende_y_recargar_no_repite_pero_conserva_el_recuadro():
    o = _node(_con_modulo("""
const s = almacen();
let e = A.leer(s);
A.revisar(e, 'Lascar', DATOS.base, %(a)d);
A.guardar(s, e);
e = A.leer(s);
const r1 = A.revisar(e, 'Lascar', DATOS.base.concat(DATOS.nueva), %(a)d + 1000);
A.guardar(s, e);
const e2 = A.leer(s);   // recarga
const r2 = A.revisar(e2, 'Lascar', DATOS.base.concat(DATOS.nueva), %(a)d + 2000);
process.stdout.write(JSON.stringify({r1, r2, pend: A.pendiente(e2, 'Lascar', %(a)d + 3000),
  pend11: A.pendiente(e2, 'Lascar', %(a)d + 11 * %(h)d), pend13: A.pendiente(e2, 'Lascar', %(a)d + 13 * %(h)d),
  dur: A.DURACION_MS}));""" % {"a": AHORA, "h": H}),
              {"base": [_p("VIIRS_NOAA20|2025-12-13 00:00", 4)], "nueva": [_p("VIIRS_NOAA21|2025-12-13 03:00", 1)]})
    assert [p["clave"] for p in o["r1"]["nuevas"]] == ["VIIRS_NOAA21|2025-12-13 03:00"], o
    assert o["r1"]["lineaBase"] is False
    assert o["r2"]["nuevas"] == [], "recargar no vuelve a dar por nueva la misma pasada"
    assert o["pend"] is True, "el recuadro sobrevive a la recarga hasta el acuse o el plazo"
    assert o["dur"] == 12 * H
    assert o["pend11"] is True and o["pend13"] is False, "se apaga a las 12 h"


def test_acuse_apaga_y_persiste():
    o = _node(_con_modulo("""
const s = almacen(); let e = A.leer(s);
A.revisar(e, 'Villarrica', [], %(a)d);
A.revisar(e, 'Villarrica', DATOS.n, %(a)d);
const antes = A.pendiente(e, 'Villarrica', %(a)d);
const lista = A.pendientes(e, ['Lascar', 'Villarrica'], %(a)d);
A.reconocer(e, 'Villarrica'); A.guardar(s, e);
process.stdout.write(JSON.stringify({antes, lista, despues: A.pendiente(A.leer(s), 'Villarrica', %(a)d)}));""" % {"a": AHORA}),
              {"n": [_p("VIIRS_NOAA20|2025-12-13 02:00", 2)]})
    assert o == {"antes": True, "lista": ["Villarrica"], "despues": False}, o


def test_pasada_tardia_de_otro_sensor_cuenta_y_la_vieja_no():
    """Mirova-v1 compara con la fecha máxima: una pasada más vieja que llega después no se veía. Aquí sí, dentro de la
    ventana de 48 h; fuera de ella no es nueva (la tarjeta tampoco la muestra)."""
    o = _node(_con_modulo("""
const e = A.leer(almacen());
A.revisar(e, 'Lascar', DATOS.base, %(a)d);
const r = A.revisar(e, 'Lascar', DATOS.base.concat(DATOS.tarde, DATOS.vieja), %(a)d);
process.stdout.write(JSON.stringify(r.nuevas.map(p => p.clave)));""" % {"a": AHORA}),
              {"base": [_p("VIIRS_NOAA20|2025-12-13 03:00", 1)], "tarde": [_p("MODIS_AQUA|2025-12-13 01:00", 3)],
               "vieja": [_p("MODIS_TERRA|2025-12-10 03:00", 73)]})
    assert o == ["MODIS_AQUA|2025-12-13 01:00"], o


def test_lectura_fallida_no_borra_lo_visto_y_almacen_ilegible():
    o = _node(_con_modulo("""
const s = almacen(); let e = A.leer(s);
A.revisar(e, 'Lascar', DATOS.p, %(a)d);
A.revisar(e, 'Lascar', [], %(a)d);            // archivo sin leer: ninguna pasada
const r = A.revisar(e, 'Lascar', DATOS.p, %(a)d);
s.setItem(A.CLAVE_VISTOS, '{roto');
const e2 = A.leer(s);
const malo = { getItem() { throw new Error('bloqueado'); }, setItem() { throw new Error('lleno'); } };
const e3 = A.leer(malo); A.guardar(malo, e3);
process.stdout.write(JSON.stringify({n: r.nuevas.length, e2: e2, e3: e3}));""" % {"a": AHORA}),
              {"p": [_p("VIIRS_NOAA20|2025-12-13 03:00", 1)]})
    assert o["n"] == 0
    assert o["e2"] == {"v": {}} and o["e3"] == {"v": {}}


# ── (2) sonido ─────────────────────────────────────────────────────────────────────────────────────────────────────

def test_cuando_suena():
    o = _node(_con_modulo("""
const n = DATOS.n, d = DATOS.d;
process.stdout.write(JSON.stringify([
  A.debeSonar(n, {cargaInicial: false, preliminar: false}),
  A.debeSonar(n, {cargaInicial: true, preliminar: false}),
  A.debeSonar(n, {cargaInicial: false, preliminar: true}),
  A.debeSonar(d, {cargaInicial: false, preliminar: false}),
  A.debeSonar([], {cargaInicial: false, preliminar: false})]));"""),
              {"n": [_p("x|1", 1, True)], "d": [_p("x|2", 1, False)]})
    assert o == [True, False, False, False, False], o


AUDIO_FALSO = """
let osc = 0;
class Ctx {
  constructor() { this.state = DATOS.estadoInicial; this.currentTime = 0; this.destination = {}; }
  resume() { this.state = 'running'; return Promise.resolve(); }
  createOscillator() { osc++; return { type: '', frequency: { value: 0 }, connect(g) { return g; }, start() {}, stop() {} }; }
  createGain() { return { gain: { setValueAtTime() {}, exponentialRampToValueAtTime() {} }, connect(d) { return d; } }; }
}
"""


def test_sonido_apagado_por_defecto_activar_bloqueado_y_silenciar():
    o = _node(_con_modulo(AUDIO_FALSO + """
(async () => {
  const s = almacen();
  const a = A.crearSonido(s, Ctx);
  const r = { e0: a.estado(), s0: a.sonar(), osc0: osc };
  await a.alternar();                         // el botón: es el gesto que deja sonar
  r.e1 = a.estado(); r.pref1 = s.getItem(A.CLAVE_SONIDO); r.s1 = a.sonar(); r.osc1 = osc > 0;
  const b = A.crearSonido(s, Ctx);            // recarga: preferencia encendida, el navegador todavía no deja
  r.e2 = b.estado(); const o2 = osc; r.s2 = b.sonar(); r.osc2 = osc - o2;
  await b.desbloquear(); r.e3 = b.estado();   // primer gesto en la página
  await b.alternar(); r.e4 = b.estado(); r.pref4 = s.getItem(A.CLAVE_SONIDO);
  const c = A.crearSonido(s, null);           // navegador sin Web Audio
  r.e5 = c.estado(); r.s5 = c.sonar();
  process.stdout.write(JSON.stringify(r));
})();"""), {"estadoInicial": "suspended"})
    assert o["e0"] == "apagado" and o["s0"] is False and o["osc0"] == 0, o
    assert o["e1"] == "activo" and o["pref1"] == "on" and o["s1"] is True and o["osc1"] is True, o
    assert o["e2"] == "bloqueado" and o["s2"] is False and o["osc2"] == 0, "bloqueado no finge que sonó"
    assert o["e3"] == "activo"
    assert o["e4"] == "apagado" and o["pref4"] == "off"
    assert o["e5"] == "sin_audio" and o["s5"] is False


# ── (3) color estable y frescura en el texto ────────────────────────────────────────────────────────────────────────

def test_la_tarjeta_no_toma_el_color_del_nivel_y_hay_recuadro_de_dato_nuevo():
    src = _src()
    rm = _fuente(src, "renderMosaico")
    assert "level.cardCls" not in rm, "el borde de la tarjeta ya no cambia con el nivel de 48 h"
    assert not re.search(r"\.mini-card\.alert-\w+\s*\{", src), "sin reglas de color de borde por nivel"
    assert re.search(r"\.mini-card\.dato-nuevo\s*\{[^}]*animation", src)
    assert "@keyframes" in src and "AvisoNuevo.pendiente(" in rm
    assert '<script src="aviso_nuevo.js">' in src


def test_la_frescura_no_pinta_y_queda_en_el_texto():
    src = _src()
    for m in re.finditer(r"([^{}]*mon-(?:fresh|lagging|stale|none)[^{}]*)\{([^}]*)\}", src):
        if "status-dot" in m.group(1):
            continue
        assert not re.search(r"(?<![-\w])color\s*:", m.group(2)), "la frescura no colorea: " + m.group(0)
    o = _node(_fuente(src, "textoFrescuraPie") + "\n" + _fuente(src, "resumenFrescura") + """
process.stdout.write(JSON.stringify({
  f: textoFrescuraPie({cls: 'mon-fresh', txt: 'monitoreado · última pasada hace 3 h'}),
  l: textoFrescuraPie({cls: 'mon-lagging', txt: 'datos atrasados · última pasada hace 40 h'}),
  s: textoFrescuraPie({cls: 'mon-stale', txt: 'sin pasadas hace 4 d'}),
  r0: resumenFrescura([{nombre: 'Láscar', cls: 'mon-fresh'}]),
  r2: resumenFrescura([{nombre: 'Láscar', cls: 'mon-lagging'}, {nombre: 'Isluga', cls: 'mon-fresh'},
                       {nombre: 'Llaima', cls: 'mon-stale'}])}));""")
    assert o["f"] == "monitoreado · última pasada hace 3 h"
    assert o["l"] == "⚠ datos atrasados · última pasada hace 40 h"
    assert o["s"] == "⚠ sin pasadas hace 4 d"
    assert o["r0"] == ""
    assert o["r2"] == "⚠ 2 volcanes sin pasada reciente: Láscar, Llaima"


# ── (4) un punto por pasada ────────────────────────────────────────────────────────────────────────────────────────

def _previo_sparkline(src):
    return ("const Periodo = {intervalo: () => [Date.parse(DATOS.t0), Date.parse(DATOS.t1)]};\nconst PERIODO = null;\n"
            "function eqVrpDisplay(r) { return r._y || 0; }\nfunction esValorCensurado() { return false; }\n"
            "function parseUtcMs(s) { return Date.parse(String(s).replace(' ', 'T') + 'Z'); }\n"
            + "\n".join(_fuente(src, f) for f in ("fmtVRP", "buildSparklineData", "etiquetaDiaSparkline",
                                                  "colorPuntoSensor", "etiquetaPasadaSparkline", "nombreSensor")) + "\n")


def _r(dt, y, dist, **extra):
    return dict({"datetime_utc": dt, "sensor": "VIIRS_NOAA20", "_y": y, "final_hotspot_dist_km": dist}, **extra)


PER = {"t0": "2025-12-01T00:00:00Z", "t1": "2025-12-13T04:00:00Z"}


def test_una_pasada_por_punto_con_la_distancia_del_tablero():
    src = _src()
    recs = [_r("2025-12-10 03:00", 2.5, 0.8), _r("2025-12-10 06:00", 1.2, 6.3), _r("2025-12-11 04:00", 0, 0.5),
            _r("2025-12-11 19:00", 9.0, 0.4, _diurna=True), _r("2025-12-12 05:00", 0.7, None)]
    o = _node(_previo_sparkline(src) + """
Date.now = () => Date.parse(DATOS.t1);
const s = buildSparklineData(DATOS.recs, 5);
const i = s.labels.findIndex(x => x.toISOString().slice(0, 10) === '2025-12-10');
process.stdout.write(JSON.stringify({p: s.pasadas.map(p => [p.t, p.v, p.dist]), dia10: s.values[i],
  sinModulo: colorPuntoSensor(s.pasadas[0])}));""", dict(PER, recs=recs))
    ms = lambda t: int(__import__("datetime").datetime.strptime(t, "%Y-%m-%d %H:%M").replace(
        tzinfo=__import__("datetime").timezone.utc).timestamp() * 1000)
    assert o["p"] == [[ms("2025-12-10 03:00"), 2.5, 0.8], [ms("2025-12-10 06:00"), 1.2, 6.3], [ms("2025-12-11 19:00"), 9.0, 0.4],   # S253: entra la de día
                      [ms("2025-12-12 05:00"), 0.7, None]], "las de día y de noche con potencia, con su hora y distancia"
    assert o["dia10"] == 2.5, "el máximo diario sigue igual (globo del día)"
    assert o["sinModulo"] == "#7a8fa6", "sin tarjeta_grafico.js el punto sigue ahí, en gris"


def test_el_minigrafico_ya_no_es_de_barras_y_colorea_cada_punto():
    src = _src()
    recs = [_r("2025-12-10 03:00", 2.5, 0.8), _r("2025-12-10 06:00", 1.2, 6.3)]
    o = _node(_previo_sparkline(src) + "\n".join(_fuente(src, f) for f in (
        "renderSparkline", "marcasSparkline", "lineasGloboSparkline", "etiquetaSolSparkline")) + """
Date.now = () => Date.parse(DATOS.t1);
let cfg = null;
class Chart { constructor(c, k) { cfg = k; } }
const s = buildSparklineData(DATOS.recs, 5);
renderSparkline({}, s, {key: 'low'});
const ds = cfg.data.datasets;
const pas = ds.find(d => d.pasada === true);
const colores = pas.data.map((p, i) => pas.pointBackgroundColor({dataIndex: i, raw: p}));
const etq = cfg.options.plugins.tooltip.callbacks.label({dataset: pas, dataIndex: 0, raw: pas.data[0], parsed: {y: pas.data[0].y}});
process.stdout.write(JSON.stringify({tipo: cfg.type, tipos: ds.map(d => d.type || cfg.type), xy: pas.data.map(p => [p.x, p.y]),
  colores, etq}));""", dict(PER, recs=recs))
    assert o["tipo"] != "bar" and "bar" not in o["tipos"], o
    assert [p[1] for p in o["xy"]] == [2.5, 1.2]
    assert o["colores"] == ["#7a8fa6"] * 2, o   # S243: el color es el del sensor (test_tarjeta_grafico_s229.py); aquí el módulo no carga
    assert "rojo" not in " ".join(o["etq"]) and "gris" not in " ".join(o["etq"]), o["etq"]
    etq = " ".join(o["etq"]) if isinstance(o["etq"], list) else o["etq"]
    assert "2025-12-10 03:00 UTC" in etq and "VRP: 2,5 MW" in etq and "0,8 km" in etq, etq


def test_el_globo_de_la_pasada_dice_la_saturacion_y_el_minimo():
    """La pasada saturada al techo con la cifra del valor del archivo (#1315, #1321) lo dice en su punto. S223 (parte 7 de
    #1337): con el rótulo del tope de escala y la cifra del archivo como el mínimo seguro."""
    src = _src()
    d0 = {"motivo_vacio": None, "roi": "c13_crater", "crater_sin_posicion": False, "px_mir_invalido_crater": 0,
          "px_saturados_crater": 1, "px_bowtie_crater": 0, "px_mir_hueco_crater": 0, "px_tir_hueco_crater": 0,
          "px_saturados_al_techo": 1, "px_saturados_radio_km": 3.447, "vrp_mw_valor_archivo": 20.0}
    rec = {"sensor": "VIIRS_NOAA20", "datetime_utc": "2025-12-10 05:00", "via_codigo_mirova": True, "vrp_mw": 38.257,
           "_y": 38.257, "distance_class": "summit", "primary_cluster": {"vrp_mw": 38.257},
           "final_hotspot_dist_km": 1.1, "diag_codigo_mirova": d0}
    o = _node("const CraterNoMedido = require(" + json.dumps(str(FRONT / "crater_no_medido.js")) + ");\n"
              + _previo_sparkline(src) + """
Date.now = () => Date.parse(DATOS.t1);
const s = buildSparklineData(DATOS.recs, 5);
process.stdout.write(JSON.stringify(etiquetaPasadaSparkline(s.pasadas[0])));""", dict(PER, recs=[rec]))
    assert "sensor saturado: la cifra no es una medición" in o and "al menos 20,00 MW" in o, o


# ── (5) cableado ───────────────────────────────────────────────────────────────────────────────────────────────────

def test_cableado_carga_linea_base_y_refresco_puede_sonar():
    src = _src()
    ini = _fuente(src, "iniciarMosaico")
    assert "revisarNuevos(true)" in ini, "la carga fija la línea base (no suena)"
    assert "revisarNuevos(false)" in ini.split("setInterval", 1)[1], "el refresco de 15 min es el que puede sonar"
    rn = _fuente(src, "revisarNuevos")
    assert "AvisoNuevo.revisar(" in rn and "AvisoNuevo.debeSonar(" in rn and "guardarAvisos(" in rn
    assert "AvisoNuevo.cargar(almacenAvisos(), _estadoAvisos)" in rn, "con la memoria como respaldo (verificador de #1329)"
    assert "AvisoNuevo.guardar(" in _fuente(src, "guardarAvisos")
    assert 'id="btn-sonido"' in src and 'id="aviso-nuevos"' in src
    rm = _fuente(src, "renderMosaico")
    assert "AvisoNuevo.reconocer(" in rm and "if (nuevo) marcarVisto();" in rm, "abrir el volcán es haberlo visto"
    assert '"✓"' not in rm and "visto todo" in _fuente(src, "pintarAvisoNuevos"), "S246: sin botón en la tarjeta; queda el de la barra"


# ── (6) verificador de #1329: localStorage bloqueado o lleno ───────────────────────────────────────────────────────
# POR QUÉ. Sin localStorage (modo privado, política del navegador) cada refresco releía un almacén vacío y tomaba línea
# base: nunca había recuadro ni sonido, una alerta perdida en silencio. Con la cuota llena setItem fallaba, lo visto no se
# guardaba y la misma pasada volvía a ser nueva en cada refresco: sonaba cada 15 min. El estado en memoria de la página
# es el respaldo: guardar() dice si guardó y cargar() usa la memoria cuando la última escritura falló.

def test_modulo_guardar_dice_si_guardo_y_cargar_usa_la_memoria():
    o = _node(_con_modulo("""
const lleno = { m: JSON.stringify({ v: {} }), getItem() { return this.m; },   // lo que quedó antes de llenarse
                setItem() { const e = new Error('cuota'); e.name = 'QuotaExceededError'; throw e; } };
const bloqueado = { getItem() { throw new Error('bloqueado'); }, setItem() { throw new Error('bloqueado'); } };
const res = {};
for (const [nombre, s] of [['lleno', lleno], ['bloqueado', bloqueado]]) {
  let mem = null; const nuevas = [];
  for (const [i, pas] of [DATOS.base, DATOS.mas, DATOS.mas, DATOS.mas].entries()) {
    const e = A.cargar(s, mem);
    const r = A.revisar(e, 'Lascar', pas, %(a)d + i * 1000);
    const ok = A.guardar(s, e);
    e._almacenFallo = !ok; mem = e;
    nuevas.push(r.nuevas.length);
  }
  res[nombre] = { nuevas, pend: A.pendiente(mem, 'Lascar', %(a)d + 5000), ok: A.guardar(s, mem) };
}
const bien = almacen(); const e0 = A.cargar(bien, null); res.okBien = A.guardar(bien, e0);
process.stdout.write(JSON.stringify(res));""" % {"a": AHORA}),
              {"base": [_p("VIIRS_NOAA20|2025-12-13 00:00", 4)],
               "mas": [_p("VIIRS_NOAA20|2025-12-13 00:00", 4), _p("VIIRS_NOAA21|2025-12-13 03:00", 1)]})
    for k in ("lleno", "bloqueado"):
        assert o[k]["nuevas"] == [0, 1, 0, 0], (k, o[k])   # una sola vez nueva, no en cada refresco
        assert o[k]["pend"] is True and o[k]["ok"] is False, (k, o[k])
    assert o["okBien"] is True


def _revisar_nuevos_js(src, almacen_js):
    """revisarNuevos de la página, con su almacén y su helper de guardado, sobre un volcán con MIROVA."""
    m = re.search(r"const _almacenVacio = [^\n]*\n", src)
    assert m, "no encontré _almacenVacio"
    return ("const A = require(" + json.dumps(str(MODULO)) + ");\nglobal.AvisoNuevo = A;\n"
            + "global.window = { get localStorage() { " + almacen_js + " } };\n"
            + "let _estadoAvisos = { v: {} };\nlet sonidos = 0;\n"
            + "const _sonido = { sonar() { sonidos++; return true; }, estado() { return 'activo'; } };\n"
            + "function pintarBotonSonido() {}\n"
            + "const V = { name: 'Lascar', display: 'Láscar', inner_radius_km: 5 };\n"
            + "function volcanesVisibles() { return [V]; }\nfunction esPreliminar() { return false; }\n"
            + "const allData = { Lascar: { records: [], falla: null } };\n"
            + "function pasadasParaAviso(v, recs) { return recs; }\n"
            + m.group(0) + "\n".join(_fuente(src, f) for f in ("almacenAvisos", "guardarAvisos", "revisarNuevos")) + "\n")


@pytest.mark.parametrize("almacen_js", [
    "throw new Error('bloqueado');",   # acceder a localStorage lanza (modo privado, política)
    "return { getItem() { return null; }, setItem() { const e = new Error('cuota'); e.name = 'QuotaExceededError'; throw e; } };",
])
def test_pagina_sin_localstorage_util_avisa_una_vez(almacen_js):
    src = _src()
    o = _node(_revisar_nuevos_js(src, almacen_js) + """
const base = [DATOS.p0], mas = [DATOS.p0, DATOS.p1];
const real = Date.now; Date.now = () => %(a)d;
allData.Lascar.records = base; revisarNuevos(true);
allData.Lascar.records = mas;
revisarNuevos(false); const s1 = sonidos; revisarNuevos(false); revisarNuevos(false);
process.stdout.write(JSON.stringify({ s1, total: sonidos, pend: A.pendiente(_estadoAvisos, 'Lascar', %(a)d) }));""" % {"a": AHORA},
              {"p0": _p("VIIRS_NOAA20|2025-12-13 00:00", 4), "p1": _p("VIIRS_NOAA21|2025-12-13 03:00", 1)})
    assert o == {"s1": 1, "total": 1, "pend": True}, o
