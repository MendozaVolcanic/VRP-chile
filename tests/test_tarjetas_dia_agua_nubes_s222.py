# -*- coding: utf-8 -*-
"""S222: tres avisos de display en las tarjetas (aprobado por Nicolás el 2026-12-13). Sólo display: no cambia qué se
calcula (la cadena vrpTablero, mirovaEqVrpDisplay, mirovaEqVrp), ningún valor publicado ni ningún umbral.

POR QUÉ.
  1. Máximo de día en la tarjeta de index. El minigráfico de la tarjeta es el máximo diario NOCTURNO; el mayor VRP de
     30 días de Nevados de Chillán es una pasada de DÍA (2026-12-03 19:42 UTC, VIIRS NOAA-21 375 m, 116,736 MW con
     muestras al techo del sensor; 43,663 MW con el valor del archivo) y la tarjeta no lo decía en ninguna parte. El
     mosaico (#1301) y el diario ya lo dicen. La lógica del mosaico (qué pasada, la saturación al techo con las dos
     cifras, no repetir lo que la tarjeta ya dice) pasa a frontend/diurno.js para que index la use sin copiarla.
  2. Aviso fijo de agua en Laguna del Maule y Carrán-Los Venados. El estudio de #1333
     (experiments/_s222_preliminares/INFORME.md) mostró que lo que publicamos ahí es calor de una fuente fija sobre un
     lago: real, no volcánico. La marca por pasada «píxel más caliente sobre agua» sólo sale con una detección de 48 h; el aviso fijo
     dice lo que ya se sabe del volcán. La lista vive en frontend/agua.js, que cargan las tres vistas.
  3. Nubosidad. El infrarrojo no atraviesa las nubes: «sin anomalía» con cielo cubierto no descarta calor. Las tarjetas
     de index y mosaico muestran la nubosidad del modelo (Open-Meteo) en la última pasada nocturna y ahora. Si la API
     no responde, el símbolo no aparece y nada más cambia.

QUÉ FIJA, con node sobre los módulos reales y funciones extraídas de las páginas:
(1) DiurnoTablero.lineaMaximoDiurno: texto del mosaico sin cambio, versión breve de index (S223: con el rótulo del tope
    de escala; la cifra del archivo, en el globo), sin
    repetir la cifra ni el aviso de la tarjeta; index la engancha en buildCards (también sin barras).
(2) AguaTablero.avisoFijo: sólo esos dos volcanes, con capa de agua y nombre de volcanes.js; las tres vistas lo usan.
(3) NubesTablero: umbrales, consulta, lectura de una y varias coordenadas, hora más cercana, caché, falla silenciosa,
    texto y atribución; index y mosaico lo cargan y lo pintan; no lo usa ningún umbral ni el pipeline.
(4) La palabra de cuatro letras que en Chile es vulgar (pi-co, pi-cos) no aparece en ningún texto del frontend.

DATOS: los diagnósticos de Chillán son los de data/mirova_equivalent/NevadosDeChillan.json de origin/main del
2026-12-13 (c4e386a37), copiados para no depender del NRT. Los demás records son sintéticos y se dicen como tales.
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
MOSAICO = FRONT / "mosaico.html"
DIARIO = FRONT / "diario.html"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="se prueba con node")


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


def _req(nombre, var):
    return "const " + var + " = require(" + json.dumps(str(FRONT / nombre)) + ");\n"


def _node(js, datos=None):
    r = subprocess.run(["node", "-e", "'use strict';\nconst DATOS = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n" + js],
                       input=json.dumps(datos), capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout)


# ── (1) máximo de día ───────────────────────────────────────────────────────────────────────────────────────────────

def _diag(sat=None, techo=None, archivo=None):
    return {"px_saturados_crater": sat, "px_saturados_al_techo": techo, "vrp_mw_valor_archivo": archivo,
            "motivo_vacio": None}


# Chillán, origin/main c4e386a37 (valores y diagnósticos copiados del record).
DIA_SAT = {"datetime_utc": "2026-12-03 19:42", "sensor": "VIIRS_NOAA21", "vrp_mw": 116.736, "distance_class": "summit",
           "_diurna": True, "diag_codigo_mirova": _diag(2, 2, 43.663)}
NOCHE_MAX = {"datetime_utc": "2026-11-14 08:30", "sensor": "MODIS_AQUA", "vrp_mw": 89.317, "distance_class": "summit",
             "_diurna": False, "diag_codigo_mirova": _diag()}
# Sintéticos: una pasada de día limpia más débil y otra nocturna.
DIA_LIMPIA = {"datetime_utc": "2026-12-10 18:30", "sensor": "VIIRS_NOAA20", "vrp_mw": 4.972, "distance_class": "summit",
              "_diurna": True, "diag_codigo_mirova": _diag(0, 0)}
NOCHE_OTRA = {"datetime_utc": "2026-12-09 05:30", "sensor": "VIIRS_NOAA21", "vrp_mw": 12.26, "distance_class": "summit",
              "_diurna": False, "diag_codigo_mirova": _diag(0)}


def _previo_index():
    src = INDEX.read_text(encoding="utf-8")
    return (_req("diurno.js", "DiurnoTablero") + _req("crater_no_medido.js", "CraterNoMedido")
            + _req("etiqueta_sensor.js", "EtiquetaSensor")
            + "const Periodo = { filtrar: r => r, rotuloCorto: () => '30 d' };\n"
            + "const currentPeriodo = { dias: 30 };\nconst includeFarDistance = false;\n"
            + "const ETIQUETA_SENSOR = { MODIS: 'MODIS', VIIRS375: 'VIIRS 375', VIIRS750: 'VIIRS 750' };\n"
            + "function isThermalArtifact() { return false; }\nfunction isSensorVisible() { return true; }\n"
            + "function mirovaEqVrpDisplay(r) { return r.vrp_mw; }\n"
            + "function fmtLocalCL(s) { return String(s).slice(0, 16) + ' (Chile)'; }\n"
            + "\n".join(_fuente(src, f) for f in ("sensorGroup", "nombreSensor", "lineaMaxDiaTarjeta")) + "\n")


def test_modulo_comparte_la_linea_del_maximo_de_dia():
    o = _node(_req("diurno.js", "D") + "process.stdout.write(JSON.stringify(typeof D.lineaMaximoDiurno));")
    assert o == "function"


def test_index_dice_el_maximo_de_dia_breve_con_el_rotulo_del_tope():
    o = _node(_previo_index() + """
const recs = DATOS;
const t = lineaMaxDiaTarjeta(recs, 5, null, null);
process.stdout.write(JSON.stringify({ t,
  limpio: lineaMaxDiaTarjeta(recs.filter(r => r.datetime_utc !== '2026-12-03 19:42'), 5, null, null),
  sinDia: lineaMaxDiaTarjeta(recs.filter(r => !r._diurna), 5, null, null),
  mismaLimpia: lineaMaxDiaTarjeta([recs[2], recs[1]], 5, recs[2], null),
  mismaSat: lineaMaxDiaTarjeta(recs, 5, recs[0], null),
  avisoYa: lineaMaxDiaTarjeta(recs, 5, null, recs[0]),
  ambas: lineaMaxDiaTarjeta(recs, 5, recs[0], recs[0]) }));""", [DIA_SAT, NOCHE_MAX, DIA_LIMPIA, NOCHE_OTRA])
    t = o["t"]
    # S223 (parte 7 de #1337, opción 3 aprobada por Nicolás el 2026-12-13): a la vista, la cifra publicada con el rótulo
    # del tope de escala; la cifra del archivo (el mínimo seguro) pasa al globo
    rotulo = ("sensor saturado: cifra con el tope de escala, como MIROVA; no es una medición y puede quedar sobre o bajo "
              "el calor real")
    assert t["texto"] == "☀ máx. de día · 30 d: 116.74 MW el 2026-12-03 · ⊘ " + rotulo
    assert "43.66" not in t["texto"] and "valor del archivo" not in t["texto"]
    assert "tope de la escala" in t["title"] and "al menos 43.66 MW" in t["title"] and "reflejo solar" in t["title"]
    assert "2026-12-03 19:42 UTC, VIIRS NOAA-21 375 m" in t["title"]
    # el control limpio no lleva aviso; sin pasadas de día, nada
    assert o["limpio"]["texto"] == "☀ máx. de día · 30 d: 4.97 MW el 2026-12-10"
    assert o["sinDia"] is None
    # sin repetir: la pasada limpia ya está en la línea ☀ de 48 h -> nada; saturada y ya arriba -> sólo el aviso
    assert o["mismaLimpia"] is None
    assert "116.74" not in o["mismaSat"]["texto"].split("·")[0] and o["mismaSat"]["texto"].endswith(rotulo)
    # el aviso de saturación ya lo da la tarjeta -> la cifra sí, el aviso no; las dos ya están -> nada
    assert "116.74 MW" in o["avisoYa"]["texto"] and "43.66" not in o["avisoYa"]["texto"]
    assert o["ambas"] is None


def test_mosaico_delega_en_el_modulo_y_index_lo_engancha():
    mos = MOSAICO.read_text(encoding="utf-8")
    assert "DiurnoTablero.lineaMaximoDiurno(" in _fuente(mos, "textoMaxDiaMosaico")
    src = INDEX.read_text(encoding="utf-8")
    assert "DiurnoTablero.lineaMaximoDiurno(" in _fuente(src, "lineaMaxDiaTarjeta")
    bc = _fuente(src, "buildCards")
    # S225 (2026-12-14, tarjeta simple): el máximo de día salió de las tarjetas de index y del mosaico (está en la
    # revisión por fecha); lineaMaxDiaTarjeta y textoMaxDiaMosaico quedan, probadas arriba, para volver a usarlas.
    assert "lineaMaxDiaTarjeta(" not in bc and "mdEl" not in bc
    assert "textoMaxDiaMosaico(" not in _fuente(mos, "renderMosaico")
    assert "host._rec = lc.rec;" in _fuente(src, "avisoCraterTarjeta")


# ── (2) aviso fijo de agua ──────────────────────────────────────────────────────────────────────────────────────────

def test_aviso_fijo_de_agua_solo_en_los_dos_lagos():
    o = _node(_req("agua.js", "A") + _req("volcanes.js", "V") + """
const nombres = new Set(V.VOLCANOES.map(v => v.name));
process.stdout.write(JSON.stringify({ lista: Object.keys(A.FUENTE_FIJA_AGUA).sort(),
  enTablero: Object.keys(A.FUENTE_FIJA_AGUA).every(n => nombres.has(n)),
  maule: A.avisoFijo('LagunaDelMaule'), carran: A.avisoFijo('CarranLosVenados'),
  otros: V.VOLCANOES.filter(v => !(v.name in A.FUENTE_FIJA_AGUA)).map(v => A.avisoFijo(v.name)).filter(x => x !== null).length,
  nada: A.avisoFijo(undefined) }));""")
    assert o["lista"] == ["CarranLosVenados", "LagunaDelMaule"]
    assert o["enTablero"] is True and o["otros"] == 0 and o["nada"] is None
    for k in ("maule", "carran"):
        a = o[k]
        assert a["texto"] == "💧 calor de lago: la fuente fija de este volcán está sobre agua (no volcánica)"
        # el observador no abre rutas del repo: el globo da el enlace al estudio (verificador de #1337)
        assert "https://github.com/MendozaVolcanic/VRP-chile/blob/main/experiments/_s222_preliminares/INFORME.md" in a["title"]
        assert "(experiments/" not in a["title"] and ", experiments/" not in a["title"]
        assert "no cambia" in a["title"] and "píxel más caliente sobre agua" in a["title"]
        assert "—" not in a["title"] and "–" not in a["title"]
    assert "38 de las 39" in o["maule"]["title"] and "34 de las 50" in o["carran"]["title"]
    for n in o["lista"]:
        assert (FRONT / "agua" / (n + ".geojson")).exists()


def test_las_tres_vistas_usan_el_aviso_fijo():
    assert "AguaTablero.avisoFijo(" in _fuente(INDEX.read_text(encoding="utf-8"), "buildCards")
    assert "AguaTablero.avisoFijo(" in _fuente(MOSAICO.read_text(encoding="utf-8"), "renderMosaico")
    assert "AguaTablero.avisoFijo(" in DIARIO.read_text(encoding="utf-8")


# ── (3) nubosidad ───────────────────────────────────────────────────────────────────────────────────────────────────

NUBES = _req("nubes.js", "N")
ALMACEN = ("function almacen(ini) { const m = Object.assign({}, ini || {}); return { getItem: k => (k in m ? m[k] : null), "
           "setItem: (k, v) => { m[k] = String(v); }, _m: m }; }\n")


def _respuesta(n, t0="2026-12-10T00:00", horas=96, valor=lambda i, j: (i * 7 + j) % 101):
    out = []
    import datetime as dt
    ini = dt.datetime.strptime(t0, "%Y-%m-%dT%H:%M")
    tiempos = [(ini + dt.timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M") for h in range(horas)]
    for j in range(n):
        out.append({"latitude": -36.87 - j, "longitude": -71.41, "hourly_units": {"cloud_cover": "%"},
                    "hourly": {"time": tiempos, "cloud_cover": [valor(i, j) for i in range(horas)]}})
    return out


def test_umbrales_de_nubosidad():
    o = _node(NUBES + "process.stdout.write(JSON.stringify([null, 0, 19, 19.9, 20, 50, 79, 80, 100, 'x'].map(p => { const c = N.clase(p); return c ? c.clave : null; })));")
    assert o == [None, "despejado", "despejado", "despejado", "parcial", "parcial", "parcial", "cubierto", "cubierto", None]
    o = _node(NUBES + "process.stdout.write(JSON.stringify([N.clase(5).simbolo, N.clase(50).simbolo, N.clase(90).simbolo, N.UMBRAL_DESPEJADO, N.UMBRAL_CUBIERTO]));")
    # ☀ ya es «pasada de día» en las tres vistas (diurno.js): el despejado usa el círculo vacío de la convención
    # sinóptica (0 octas), para no confundir.
    assert o == ["○", "⛅", "☁", 20, 80]


def test_consulta_y_lectura():
    o = _node(NUBES + """
const url = N.urlConsulta([{ nombre: 'A', lat: -36.8631, lon: -71.3771 }, { nombre: 'B', lat: -40.35, lon: -72.07 }]);
const varias = N.parsear(DATOS, ['A', 'B']);
const una = N.parsear(DATOS[0], ['A']);
const mal = [N.parsear(null, ['A']), N.parsear({ error: true, reason: 'x' }, ['A']), N.parsear(DATOS, ['A'])];
const s = varias.get('A');
process.stdout.write(JSON.stringify({ url, nV: varias.size, nU: una.size, mal: mal.map(m => m === null ? null : m.size),
  celda: [s.lat, s.lon],
  en: [N.nubeEn(s, Date.UTC(2026, 11, 10, 5, 29)), N.nubeEn(s, Date.UTC(2026, 11, 10, 5, 30)),
       N.nubeEn(s, Date.UTC(2026, 11, 13, 23, 40)), N.nubeEn(s, Date.UTC(2026, 11, 9, 23, 0)), N.nubeEn(s, NaN)],
  hora: N.horaDe(s, Date.UTC(2026, 11, 10, 5, 30)) }));""", _respuesta(2))
    u = o["url"]
    assert u.startswith("https://api.open-meteo.com/v1/forecast?")
    for parte in ("latitude=-36.863,-40.350", "longitude=-71.377,-72.070", "hourly=cloud_cover", "past_days=3",
                  "forecast_days=1", "timezone=GMT"):
        assert parte in u, u
    assert o["nV"] == 2 and o["nU"] == 1
    assert o["mal"] == [None, None, None]   # sin respuesta, error de la API o cantidad distinta de coordenadas
    assert o["celda"] == [-36.87, -71.41]
    # hora más cercana, la media hora hacia arriba (como experiments/_s221_series/series.py); fuera de rango, null
    assert o["en"] == [(5 * 7) % 101, (6 * 7) % 101, None, None, None]
    assert o["hora"] == "2026-12-10 06:00"


def test_cache_y_falla_silenciosa():
    o = _node(NUBES + ALMACEN + """
(async () => {
  const puntos = [{ nombre: 'A', lat: -36.863, lon: -71.377 }];
  const ahora = Date.UTC(2026, 11, 13, 15, 0);
  let llamadas = 0;
  const bien = async () => { llamadas++; return { ok: true, json: async () => DATOS[0] }; };
  const caida = async () => { llamadas++; throw new Error('sin red'); };
  const http500 = async () => { llamadas++; return { ok: false, json: async () => ({}) }; };
  const a1 = almacen();
  N._reiniciar();
  const r1 = await N.cargar(puntos, { fetch: bien, almacen: a1, ahora });
  N._reiniciar();   // otra página: sólo queda localStorage
  const r2 = await N.cargar(puntos, { fetch: bien, almacen: a1, ahora: ahora + 10 * 60000 });
  const llamadasCache = llamadas;
  N._reiniciar();
  const r3 = await N.cargar(puntos, { fetch: bien, almacen: a1, ahora: ahora + 61 * 60000 });   // vencido: consulta
  N._reiniciar();
  const r4 = await N.cargar(puntos, { fetch: caida, almacen: almacen(), ahora });
  N._reiniciar();
  const r5 = await N.cargar(puntos, { fetch: http500, almacen: almacen(), ahora });
  N._reiniciar();
  const r6 = await N.cargar(puntos, { fetch: bien, almacen: almacen({ vrp_nubes_v1: '{no es json' }), ahora });
  N._reiniciar();
  const bloqueado = { getItem: () => { throw new Error('bloqueado'); }, setItem: () => { throw new Error('bloqueado'); } };
  const r7 = await N.cargar(puntos, { fetch: bien, almacen: bloqueado, ahora });
  N._reiniciar();
  const otra = await N.cargar([{ nombre: 'B', lat: -40.35, lon: -72.07 }], { fetch: bien, almacen: a1, ahora: ahora + 10 * 60000 });
  process.stdout.write(JSON.stringify({ r1: !!r1, r2: !!r2, llamadasCache, r3: !!r3, r4, r5, r6: !!r6, r7: !!r7,
    otra: !!otra, llamadas }));
})().catch(e => { console.error(e); process.exit(1); });""", _respuesta(1))
    assert o["r1"] and o["r2"] and o["r3"] and o["r6"] and o["r7"] and o["otra"]
    assert o["llamadasCache"] == 1   # 10 min después, desde localStorage, sin consultar
    assert o["r4"] is None and o["r5"] is None   # sin red o error HTTP: null, sin excepción
    # r1, r3 (vencido), r4, r5, r6 (caché ilegible), r7 (almacén bloqueado) y otra lista de coordenadas; r2 no
    assert o["llamadas"] == 7


def test_texto_del_simbolo():
    o = _node(NUBES + """
const s = N.parsear(DATOS, ['A']).get('A');
const ahora = Date.UTC(2026, 11, 10, 14, 10);
const fmt = t => t + ' (Chile)';
process.stdout.write(JSON.stringify({
  ambos: N.linea(s, '2026-12-10 05:50', ahora, fmt),
  breve: N.linea(s, '2026-12-10 05:50', ahora, fmt, true),
  breveSinNoche: N.linea(s, null, ahora, fmt, true),
  soloAhora: N.linea(s, '2026-12-01 05:50', ahora, fmt),
  sinNoche: N.linea(s, null, ahora, fmt),
  nada: N.linea(null, '2026-12-10 05:50', ahora, fmt),
  fuera: N.linea(s, '2026-12-01 05:50', Date.UTC(2026, 11, 20, 0, 0), fmt) }));""",
              _respuesta(1, valor=lambda i, j: {6: 92, 14: 45}.get(i, 10)))
    a = o["ambos"]
    assert a["texto"] == "nubes: noche ☁ 92 % · ahora ⛅ 45 %"
    for parte in ("2026-12-10 06:00 UTC", "2026-12-10 05:50 UTC", "Open-Meteo", "CC BY 4.0", "no una observación",
                  "no atraviesa las nubes", "20 %", "80 %", "No cambia ninguna detección"):
        assert parte in a["title"], parte
    assert o["soloAhora"]["texto"] == "nubes: ahora ⛅ 45 %"
    # tarjeta compacta: una sola cifra en el texto (la de la noche si la hay); el globo dice las dos
    assert o["breve"]["texto"] == "nubes: noche ☁ 92 %" and "45 %" in o["breve"]["title"]
    assert o["breveSinNoche"]["texto"] == "nubes: ahora ⛅ 45 %"
    assert o["sinNoche"]["texto"] == "nubes: ahora ⛅ 45 %"
    assert o["nada"] is None and o["fuera"] is None
    assert "—" not in a["title"] and "–" not in a["title"]


def test_index_y_mosaico_cargan_y_pintan_con_atribucion():
    # S225 (2026-12-14, tarjeta simple): las nubes salieron de las tarjetas de index y del mosaico. El módulo sigue
    # cargado y con su atribución, para llevar el dato a la página del volcán; la tarjeta ya no lo pinta.
    for pag, func in ((INDEX, "buildCards"), (MOSAICO, "renderMosaico")):
        src = pag.read_text(encoding="utf-8")
        assert '<script src="nubes.js"></script>' in src
        assert "NubesTablero.pintar(" not in _fuente(src, func)
        pie = src[src.index("<footer"):]
        assert "open-meteo.com" in pie and "CC BY 4.0" in pie
    # sólo display: nada del pipeline ni de los perfiles lo lee
    for p in list((RAIZ / "pipeline").rglob("*.py")) + list((RAIZ / "pipeline").rglob("*.yaml")):
        t = p.read_text(encoding="utf-8", errors="ignore")
        assert "nubes.js" not in t and "NubesTablero" not in t and "open-meteo" not in t.lower(), p


# ── (4) vocabulario ─────────────────────────────────────────────────────────────────────────────────────────────────

def test_ningun_texto_del_frontend_usa_la_palabra_vulgar():
    """En español de Chile la palabra es vulgar; aprobado por Nicolás el 2026-12-13 quitarla de todo el frontend
    (visible, globos y comentarios). Frontera de palabra ASCII, como `grep -w`: también caza el adjetivo que significa
    «habitual» con tilde en la i, que grep -w parte en dos (la «í» no es letra para él); el frontend dice «habitual»."""
    patron = re.compile(r"\b" + "pi" + r"cos?\b", re.IGNORECASE | re.ASCII)
    hallados = []
    for f in FRONT.rglob("*"):
        if f.is_file() and f.suffix in (".html", ".js", ".css", ".json", ".geojson", ".md", ".txt"):
            for i, linea in enumerate(f.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
                if patron.search(linea):
                    hallados.append(f"{f.relative_to(RAIZ)}:{i}")
    assert hallados == [], hallados
