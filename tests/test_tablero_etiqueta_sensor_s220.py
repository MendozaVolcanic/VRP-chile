# -*- coding: utf-8 -*-
"""S220: el tablero nombra cada sensor con instrumento, satélite y resolución, no con la clave cruda del record.

POR QUÉ. El tooltip del gráfico de una pasada decía «VIIRS_NOAA20: 0.024 MW · distancia 1.0 km del cráter · en el
cráter · cenit 5°, azimut -74°» (Guallatiri, 2026-11-19 05:54 UTC, visto en el tablero) y quien lo lee no sabe si es VIIRS
de 375 m (bandas I) o de 750 m (bandas M): son dos detectores con su propio píxel y su propio umbral, y el mismo foco
da cifras distintas en cada uno. La convención del repo (regla A48): VIIRS_SNPP, VIIRS_NOAA20 y VIIRS_NOAA21 son 375 m;
VIIRS_*_750, 750 m; MODIS_TERRA y MODIS_AQUA, 1 km. Sólo display: ni las claves internas, ni los JSON, ni los valores,
ni los colores de serie, ni la detección cambian.

QUÉ FIJA, ejecutando con node el archivo real frontend/etiqueta_sensor.js y funciones reales de index.html:
(1) EtiquetaSensor.nombre da instrumento, satélite y resolución para las 8 claves del pipeline, coincide con
    familiaSensor de cambio_detector.js (A48) en 375 contra 750, traduce las claves de MIROVA y de familia sin inventar
    satélite y devuelve tal cual lo que no reconoce.
(2) El tooltip del gráfico de evolución (armarEvolucion) del caso real dice «VIIRS NOAA-20 375 m: 0.024 MW», y el de la
    misma pasada en 750 m y en MODIS, su nombre.
(3) index.html, diario.html, mosaico.html y las dos páginas de frontend/experimental/ cargan etiqueta_sensor.js y
    definen nombreSensor, que sin el módulo devuelve la clave (la página no se rompe si el archivo no carga). Sin el
    módulo, la miniatura vuelve al texto corto de antes («NOAA20»), no a la clave entera.
(4) Inventario: toda lectura de `.sensor` en frontend/*.html, frontend/*.js y frontend/experimental/*.html está traducida o clasificada como uso
    interno (agrupar, comparar, indexar colores, armar claves, copiar datos) o en la lista explícita, con su motivo. Un
    lugar visible nuevo con la clave cruda cae aquí. `python tests/test_tablero_etiqueta_sensor_s220.py` imprime el
    inventario completo.

DATOS. El caso real es Guallatiri, uno de los volcanes de la sombra de 34: data/sombra_34/Guallatiri.json de
origin/main (042a916c0), 2026-11-19 05:54 VIIRS_NOAA20, 0,024 MW, a 1,031 km, cenit 4,71°, azimut -74,32°. La prueba lee
ese record del archivo; los campos que usa están copiados aquí (REC_GUALLATIRI) para correr sin data/, y otra prueba
exige que la copia sea igual al archivo cuando está.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Contra origin/main el tooltip dice
«VIIRS_NOAA20: 0.024 MW» y la prueba cae; las mutaciones (375 por 750, sin satélite, un lugar sin traducir, sin la
etiqueta script) están contadas en el PR. (2) ¿Y si la carga muriera? `_node` exige returncode 0, cada función se
extrae del texto real y el inventario exige que cada archivo exista y tenga lecturas de `.sensor`.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_tablero_evolucion_como_mirova_s184 as E  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
MODULO = FRONT / "etiqueta_sensor.js"
PAGINAS = ["index.html", "diario.html", "mosaico.html", "experimental/serie-detenida.html", "experimental/beyond-mirova.html"]
GUALLATIRI = RAIZ / "data" / "sombra_34" / "Guallatiri.json"
# Campos del record real que usa el tooltip (data/sombra_34/Guallatiri.json, origin/main 042a916c0).
REC_GUALLATIRI = {
    "datetime_utc": "2026-11-19 05:54", "sensor": "VIIRS_NOAA20", "via_codigo_mirova": True, "n_anomalous_pixels": 1,
    "vrp_mw": 0.024, "t_max_k": 268.61, "t_bg_k": 266.68, "distance_class": None,
    "primary_cluster": {"vrp_mw": 0.024, "n_pixels": 1, "centroid_lat": -18.42904, "centroid_lon": -69.09237,
                        "centroid_dist_km": 1.031, "single_pixel_mode": False},
    "hotspot_lat": -18.42904, "hotspot_lon": -69.09237, "hotspot_dist_km": 1.031,
    "final_hotspot_lat": -18.42904, "final_hotspot_lon": -69.09237, "final_hotspot_dist_km": 1.031,
    "final_hotspot_source": "codigo_mirova", "sensor_zenith_deg": 4.71, "sensor_azimuth_deg": -74.32,
    "product_version": "standard",
}


def _record_guallatiri():
    """El record real si data/ está; si no, la copia (la prueba de abajo vigila que sean iguales)."""
    if GUALLATIRI.exists():
        d = json.loads(GUALLATIRI.read_text(encoding="utf-8"))
        rs = [r for r in (d["records"] if isinstance(d, dict) else d)
              if r.get("datetime_utc") == "2026-11-19 05:54" and r.get("sensor") == "VIIRS_NOAA20"]
        assert len(rs) == 1, len(rs)
        return rs[0]
    return dict(REC_GUALLATIRI)


def test_la_copia_del_record_de_guallatiri_es_la_del_archivo():
    if not GUALLATIRI.exists():
        pytest.skip("sin " + str(GUALLATIRI) + " (worktree sparse); el CI tiene data/")
    real = _record_guallatiri()
    assert {k: real.get(k) for k in REC_GUALLATIRI} == REC_GUALLATIRI

nodo = pytest.mark.skipif(shutil.which("node") is None, reason="las vistas se prueban con node")


def _correr(js, tmp_path):
    f = tmp_path / "t.js"
    f.write_text(js, encoding="utf-8")
    r = subprocess.run(["node", str(f)], capture_output=True, text=True, encoding="utf-8", timeout=300)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout)


# ── (1) El módulo ────────────────────────────────────────────────────────────────────────────────────────────────────

ESPERADO = {
    "VIIRS_SNPP": "VIIRS Suomi NPP 375 m", "VIIRS_NOAA20": "VIIRS NOAA-20 375 m", "VIIRS_NOAA21": "VIIRS NOAA-21 375 m",
    "VIIRS_SNPP_750": "VIIRS Suomi NPP 750 m", "VIIRS_NOAA20_750": "VIIRS NOAA-20 750 m",
    "VIIRS_NOAA21_750": "VIIRS NOAA-21 750 m", "MODIS_TERRA": "MODIS Terra 1 km", "MODIS_AQUA": "MODIS Aqua 1 km",
    # claves de MIROVA (data/mirova) y de familia: sin satélite, que no dicen
    "MODIS": "MODIS 1 km", "VIIRS375": "VIIRS 375 m", "VIIRS750": "VIIRS 750 m", "VIIRS": "VIIRS 750 m",
    # lo que no se reconoce va tal cual
    "VIIRS_NOAA22": "VIIRS_NOAA22", "MSI": "MSI", "": "",
}


@nodo
def test_nombre_de_cada_clave(tmp_path):
    js = ("const ES = require(%s);\n" % json.dumps(str(MODULO)) +
          "const claves = %s;\n" % json.dumps(list(ESPERADO)) +
          "console.log(JSON.stringify({ nombres: claves.map(ES.nombre), nulo: [ES.nombre(null), ES.nombre(undefined)] }));\n")
    o = _correr(js, tmp_path)
    assert dict(zip(ESPERADO, o["nombres"])) == ESPERADO
    assert o["nulo"] == ["", ""]


def _familia_cambio_detector():
    """familiaSensor de cambio_detector.js (A48), extraída del texto real: no se exporta."""
    src = (FRONT / "cambio_detector.js").read_text(encoding="utf-8")
    m = re.search(r"\n(\s*)function familiaSensor\(", src)
    assert m, "no encontré familiaSensor en cambio_detector.js"
    i = src.index("{", m.end())
    prof = 0
    for j in range(i, len(src)):
        prof += {"{": 1, "}": -1}.get(src[j], 0)
        if prof == 0:
            return src[m.start() + 1:j + 1]
    raise AssertionError("llave sin cerrar en familiaSensor")


@nodo
def test_resolucion_coincide_con_familia_a48(tmp_path):
    """375 contra 750 sale de la misma convención que usa cambio_detector.js para separar las familias."""
    js = ("const ES = require(%s);\n" % json.dumps(str(MODULO)) + _familia_cambio_detector() + "\n" +
          "const claves = %s;\n" % json.dumps([c for c in ESPERADO if "_" in c and c != "VIIRS_NOAA22"]) +
          "console.log(JSON.stringify(claves.map(c => [c, familiaSensor(c), ES.partes(c).resolucion])));")
    filas = _correr(js, tmp_path)
    assert len(filas) == 8
    for clave, familia, resol in filas:
        assert {"MODIS": "1 km", "VIIRS375": "375 m", "VIIRS750": "750 m"}[familia] == resol, (clave, familia, resol)


# ── (2) El tooltip del caso real ─────────────────────────────────────────────────────────────────────────────────────

TOOLTIP = """
const out = {};
for (const sensor of ["VIIRS_NOAA20", "VIIRS_NOAA20_750", "MODIS_AQUA"]) {
  const d = { records: [Object.assign(_rec0(), { sensor })], mirovaRecords: [], mirovaDiaOcr: [] };
  const h = mk("div"); armarEvolucion(h, V34, d, 5, {});
  const c = charts["evol-2"];
  const ds = c.data.datasets.find(x => (x.data || []).some(p => p.p && p.p.dt === "2026-11-19 05:54"));
  out[sensor] = c.options.plugins.tooltip.callbacks.label({ raw: ds.data.find(p => p.p && p.p.dt === "2026-11-19 05:54"),
                                                            dataset: ds, parsed: { y: 0.024 } });
}
console.log(JSON.stringify(out));
"""


def _js_tooltip(src):
    """El arnés de la prueba S184 (sus constantes, funciones y DOM sintético), con el módulo y nombreSensor si están.

    Contra origin/main no hay módulo ni nombreSensor: el tooltip se arma igual con lo que la página tiene y la aserción
    muestra el texto que se ve hoy. Que las páginas carguen el módulo y definan nombreSensor lo exige la prueba (3)."""
    cab = ("const CambioDetector = require(%s);\n" % json.dumps(str(E.CAMBIO)) +
           "const Periodo = require(%s);\n" % json.dumps(str(FRONT / "periodo.js")) +   # S242: líneas de tiempo
           "const EtiquetaSensor = (() => { try { return require(%s); } catch (e) { return undefined; } })();\n"
           % json.dumps(str(MODULO)))
    funcs = [f for f in E.FUNCIONES if f != "nombreSensor"]
    if re.search(r"\nfunction nombreSensor\(", src):
        funcs.append("nombreSensor")
    return (cab + "\n".join(E._const(src, c) for c in E.CONSTANTES) + "\n" +
            "\n".join(E._fuente(src, f) for f in funcs))


@nodo
def test_tooltip_del_caso_real_dice_satelite_y_resolucion(tmp_path):
    src = (FRONT / "index.html").read_text(encoding="utf-8")
    rec = _record_guallatiri()
    cuerpo = ("const _rec0 = () => JSON.parse(JSON.stringify(%s));\n" % json.dumps(rec) +
              "\n(async () => {\n" + TOOLTIP + "\n})().catch(e => { console.error(e.stack); process.exit(1); });")
    o = _correr(_js_tooltip(src) + "\n" + E.ARNES.replace('Date.parse("2026-11-14T12:00:00Z")',
                                                           'Date.parse("2026-11-20T12:00:00Z")') + cuerpo, tmp_path)
    assert o["VIIRS_NOAA20"][0] == " VIIRS NOAA-20 375 m: 0,024 MW", o["VIIRS_NOAA20"]
    assert o["VIIRS_NOAA20"][1].startswith("  distancia 1,0 km") and o["VIIRS_NOAA20"][1].endswith("en el cráter"), o
    assert o["VIIRS_NOAA20"][2] == "  cenit 5°, azimut -74°", o["VIIRS_NOAA20"]
    assert o["VIIRS_NOAA20_750"][0] == " VIIRS NOAA-20 750 m: 0,024 MW", o["VIIRS_NOAA20_750"]
    assert o["MODIS_AQUA"][0] == " MODIS Aqua 1 km: 0,024 MW", o["MODIS_AQUA"]


# ── (3) Las páginas cargan el módulo ─────────────────────────────────────────────────────────────────────────────────

def _fuente_pagina(src, nombre):
    m = re.search(r"\nfunction " + re.escape(nombre) + r"\(", src)
    assert m, "no encontré " + nombre
    i = src.index("{", m.end())
    prof = 0
    for j in range(i, len(src)):
        prof += {"{": 1, "}": -1}.get(src[j], 0)
        if prof == 0:
            return src[m.start() + 1:j + 1]
    raise AssertionError("llave sin cerrar en " + nombre)


@pytest.mark.parametrize("pagina", PAGINAS)
def test_pagina_carga_el_modulo_y_define_nombre_sensor(pagina):
    src = (FRONT / pagina).read_text(encoding="utf-8")
    ruta = ("../" if pagina.startswith("experimental/") else "") + "etiqueta_sensor.js"   # experimental/ cuelga un nivel
    assert src.count('<script src="%s"></script>' % ruta) == 1, pagina
    assert _fuente_pagina(src, "nombreSensor")


@nodo
@pytest.mark.parametrize("pagina", PAGINAS)
def test_nombre_sensor_con_y_sin_modulo(pagina, tmp_path):
    f = _fuente_pagina((FRONT / pagina).read_text(encoding="utf-8"), "nombreSensor")
    js = (f + "\nconst sin = [nombreSensor('VIIRS_NOAA20'), nombreSensor(null)];\n"
          "var EtiquetaSensor = require(%s);\n" % json.dumps(str(MODULO)) +
          "console.log(JSON.stringify({ sin, con: [nombreSensor('VIIRS_NOAA20'), nombreSensor('MODIS_AQUA')] }));")
    o = _correr(js, tmp_path)
    assert o["sin"] == ["VIIRS_NOAA20", ""], o
    assert o["con"] == ["VIIRS NOAA-20 375 m", "MODIS Aqua 1 km"], o


# ── (3b) Miniaturas: con el módulo, el nombre; sin él, el texto corto de antes ────────────────────────────────────────

@nodo
def test_miniatura_con_y_sin_modulo():
    import test_miniaturas_rotulo_r4fb as M
    harness = M.HARNESS
    viejo = "  vm.runInContext(fs.readFileSync(IN.cumbre, 'utf8'), sb, { filename: 'cumbre.js' });\n"
    assert harness.count(viejo) == 1
    harness = harness.replace(viejo, viejo + "  if (IN.etiqueta) vm.runInContext(fs.readFileSync(IN.etiqueta, 'utf8'), sb, "
                                             "{ filename: 'etiqueta_sensor.js' });\n")
    viejo = "    clases: t.className }));"
    assert harness.count(viejo) == 1
    harness = harness.replace(viejo, "    clases: t.className, sat: (buscar(t, 'mini-sat')[0] || {}).textContent }));")
    entradas = [M._entrada("2026-11-19 05:54", "VIIRS_NOAA20", product_version="standard"),
                M._entrada("2026-11-19 05:00", "VIIRS_NOAA21_750", product_version="standard"),
                M._entrada("2026-11-19 03:00", "MODIS_AQUA", product_version="standard")]
    casos = {"c": {"familia": "VIIRS375", "entradas": entradas, "records": [M._record(e) for e in entradas]}}
    out = {}
    for con in (True, False):
        datos = {"cnm": str(FRONT / "crater_no_medido.js"), "cumbre": str(FRONT / "cumbre.js"),
                 "mini": str(FRONT / "miniaturas.js"), "opts": M._montar_opts(), "casos": casos,
                 "etiqueta": str(MODULO) if con else None}
        r = subprocess.run(["node", "-e", harness], input=json.dumps(datos), capture_output=True, text=True,
                           encoding="utf-8", timeout=120)
        assert r.returncode == 0, r.stderr
        out[con] = [t["sat"] for t in json.loads(r.stdout)["c"]]
    assert out[True] == ["VIIRS NOAA-20 375 m", "VIIRS NOAA-21 750 m", "MODIS Aqua 1 km"], out
    assert out[False] == ["NOAA20", "NOAA21", "AQUA"], out


# ── (4) Inventario de lecturas de `.sensor` ──────────────────────────────────────────────────────────────────────────

TRADUCEN = {"nombreSensor", "EtiquetaSensor.nombre"}
# Rótulo de familia con resolución y sin satélite («VIIRS 375»), en la línea compacta de la tarjeta del mosaico, como
# ETIQUETA_SENSOR en la de index.html: ya dice la resolución; el title de la misma tarjeta lleva el nombre completo.
ROTULOS_FAMILIA = {"etiquetaSensorMosaico"}
# Funciones que reciben la clave para agrupar, buscar color, tamaño de píxel o satélite: no la muestran tal cual.
INTERNAS = {"sensorGroup", "ourSensorBucket", "mirovaSensorBucket", "mirovaBucket", "sensorBucket", "sensorFootprintKm",
            "familiaSensor", "sensorInfo", "ladoCeldaKm", "satelite", "instrumento", "makeHotspotMarker",
            "grupoSensor"}   # S220 (#1310): azufral.js agrupa la clave para elegir el radio del aviso de El Azufral; no se muestra
# Lecturas que no son ninguna de las clases automáticas, una por una con su motivo. (archivo, fragmento de la línea).
EXPLICITAS = [
    ("mayor_noche.js", 'const s = String(det.rec.sensor || "");',
     "S241: la clave cruda sólo sirve para buscar la otra banda de la misma pasada; el texto dice «VIIRS 375 m» o «VIIRS 750 m»"),
    ("crater_no_medido.js", 'const modis = String((r && r.sensor) || "").indexOf("MODIS") === 0;',
     "S251: la clave sólo dice si la pasada es de MODIS, para explicar con qué regla no se midió; el texto dice «MODIS»"),
    ("tif_pasada.js", 'return m && r.sensor ? volcan + "_" + m[1]',
     "S240: nombre del GeoTIFF en vrp-chile-geotiff, que lleva la clave cruda; no se muestra en el botón"),
    ("miniaturas.js", 'return KmzPixeles.nombreArchivo(label, entrada.sensor, entrada.datetime_utc, "png");',
     "S226: la clave va en el nombre del archivo descargado (sin tildes ni espacios), no en el texto del tablero"),
    ("diario.html", 'const s = String((r && r.sensor) || "").toUpperCase();',
     "se usa para decidir si la pasada es de día (MODIS), no se muestra"),
    ("index.html", 'const s = String((r && r.sensor) || "").toUpperCase();',
     "se usa para decidir si la pasada es de día (MODIS), no se muestra"),
    ("mosaico.html", 'const s = String((r && r.sensor) || "").toUpperCase();',
     "se usa para decidir si la pasada es de día (MODIS), no se muestra"),
    ("tarjeta_grafico.js", "function familiaDe(pasada) { return familia(pasada && pasada.rec && pasada.rec.sensor); }",
     "S229: agrupa la pasada en MODIS, VIIRS 375 o VIIRS 750 para su forma y su leyenda; la clave no se muestra"),
    ("diurno.js", "const sCorto = nombre(o.sensorCorto, r.sensor), sLargo = nombre(o.sensorLargo, r.sensor);",
     "S222: lineaMaximoDiurno pasa la clave a los formatos de la vista (etiquetaSensorMosaico o ETIQUETA_SENSOR y nombreSensor), que la traducen"),
    ("aviso_nuevo.js", 'return String((r && r.sensor) || "") + "|" + String((r && r.datetime_utc) || "");',
     "S222: clave interna de la pasada vista (localStorage), no se muestra"),
    # S226: salieron tres entradas de index.html (toMirovaDiaPoints, mirovaLineasDia y la serie de MIROVA de la evolución):
    # el gráfico del volcán ya no dibuja a MIROVA.
    ("index.html", 'const s = (r && (r.sensor || r.Sensor)) || "";',
     "sensorGroupMirova: agrupa la clave de MIROVA"),
    ("index.html", '"pasada_" + pasadaMedida.sensor',
     "nombre del archivo KMZ: sin espacios, la clave sirve"),
    ("index.html", "}, r.sensor).addTo(overviewHotspotGroup)",
     "último argumento de makeHotspotMarker (la llamada ocupa varias líneas): elige el ícono"),
    ("index.html", 'const _s = String(r.sensor || "").toUpperCase();',
     "decide si se usa el núcleo F5 (VIIRS 375), no se muestra"),
    ("pasada_partida.js", "if (!porSensor.has(r.sensor)) porSensor.set(r.sensor, []);",
     "S251: clave interna para juntar los dos archivos de una pasada, no se muestra"),
    ("pasada_partida.js", "porSensor.get(r.sensor).push({ t, r });",
     "S251: la misma clave interna"),
    ("cobertura.js", 'return a.sensor + ": sin pasadas nocturnas "',
     "a.sensor es el rótulo de familia de SENSORES (MODIS, VIIRS 375, VIIRS 750) y el satélite va después, de SATELITE"),
    ("historia_34.js", 'const clave = r => (r && r.datetime_utc) + "|" + (r && r.sensor);',
     "clave interna para unir la historia"),
    ("kmz_pixeles.js", '["sensor", r.sensor],',
     "dato del KML (ExtendedData), una columna con la clave del pipeline; el título de la pasada ya dice instrumento y satélite"),
    ("swir.js", "celda(`${e.plataforma} ${e.sensor} (${e.pixel_m} m)`)",
     "SWIR (Sentinel-2 MSI, Landsat OLI): otros instrumentos, ya con plataforma y tamaño de píxel"),
    ("swir.js", '.filter((e) => e && e.sensor === "MSI"',
     "filtra por instrumento"),
    ("swir.js", "return filtrarSensor(estado.doc.escenas, estado.sensor);",
     "estado del selector, no se muestra"),
    ("swir.js", 'estado.sensor = $("sel-sensor").value;',
     "estado del selector, no se muestra"),
    ("miniaturas.js", 'String(entrada.sensor || "").replace(/^VIIRS_|^MODIS_/, "")',
     "respaldo de la miniatura sin etiqueta_sensor.js: el texto corto de antes («NOAA20»), no la clave entera"),
    ("miniaturas.js", "let fam = FAMILIAS.some(f => f.key === opts.sensor) ? opts.sensor : familiaElegida;",
     "familia elegida para el panel, no se muestra"),
    ("series.js", "quien: m.nombre(r.sensor)",
     "m.nombre es EtiquetaSensor.nombre (series_vista.js); m.familia sólo elige color y forma"),
    ("series.js", 'landsat = (x.sensor || "S2") !== "S2"',
     "toma de Sentinel-2 o Landsat del laboratorio: se muestra «Landsat 8» o «Sentinel-2»"),
    ("vrp_publicado.js", 'const s = String((r && r.sensor) || "").toUpperCase();',
     "mirovaEqVrpCore, copia de mosaico.html: decide si aplica el núcleo, no se muestra"),
]

_LECTURA = re.compile(r"(?<=[\w$\)\]\?])\.(?:sensor|Sensor)\b(?![\w-])")


def _llamada_que_envuelve(linea, i):
    """Primera llamada con nombre (o corchete de índice) que envuelve la posición i de la línea, o None."""
    prof = 0
    j = i - 1
    while j >= 0:
        c = linea[j]
        if c in ")]":
            prof += 1
        elif c in "([":
            if prof == 0:
                if c == "[":
                    previo = re.search(r"([\w$]+|[\)\]])\s*$", linea[:j])
                    if previo and previo.group(1) not in ("return", "typeof", "in", "of", "case", "else", "yield",
                                                          "await", "new", "void", "delete"):
                        return "["          # índice: mapa[clave]
                    j -= 1
                    continue                # arreglo literal: sus elementos se muestran o no según la llamada de afuera
                m = re.search(r"([\w$]+(?:\.[\w$]+)*)\s*$", linea[:j])
                if m:
                    return m.group(1)
                # paréntesis sin nombre: sigue hacia afuera
            else:
                prof -= 1
        j -= 1
    return None


def clasificar(archivo, linea, ini, fin):
    antes, despues = linea[:ini], linea[fin:]
    if linea.lstrip().startswith("//"):
        return "COMENTARIO", ""
    for frag, archivo_e, motivo in ((f, a, mo) for a, f, mo in EXPLICITAS):
        if archivo_e == archivo and frag in linea:
            return "EXPLICITA", motivo
    envuelve = _llamada_que_envuelve(linea, ini)
    if envuelve in TRADUCEN:
        return "TRADUCIDA", envuelve
    if envuelve in ROTULOS_FAMILIA:
        return "ROTULO_FAMILIA", envuelve
    if envuelve in INTERNAS:
        return "INTERNA", "argumento de " + envuelve
    if envuelve == "[":
        return "INTERNA", "índice de un mapa (color)"
    if re.match(r"\s*(===|!==|==|!=|\??\.(startsWith|endsWith|includes)\()", despues) or re.search(r"(===|!==)\s*[\w$.?()&|\" ]*$", antes):
        return "INTERNA", "comparación"
    if re.search(r"\b(sensor|clave):\s*[\w$.?()&|\" ]*$", antes):
        return "INTERNA", "copia a un objeto de datos"
    if re.search(r'(\+\s*"\|"\s*\+\s*|\|\$\{)\s*[\w$.]*$', antes):
        return "INTERNA", "clave de búsqueda (fecha|sensor)"
    return "SIN_CLASIFICAR", ""


def inventario():
    filas = []
    archivos = sorted(FRONT.glob("*.html")) + sorted(FRONT.glob("*.js")) + sorted(FRONT.glob("experimental/*.html"))
    for f in archivos:
        for n, linea in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            for m in _LECTURA.finditer(linea):
                rel = f.relative_to(FRONT).as_posix()
                clase, motivo = clasificar(rel, linea, m.start(), m.end())
                filas.append((rel, n, clase, motivo, linea.strip()[:160]))
    return filas


def test_inventario_sin_clave_cruda_visible():
    filas = inventario()
    por_archivo = {f for f, *_ in filas}
    for pagina in PAGINAS + ["kmz_pixeles.js", "miniaturas.js"]:
        assert pagina in por_archivo, "el inventario no leyó " + pagina     # la carga no murió
    sin = [f"{a}:{n}: {t}" for a, n, c, _, t in filas if c == "SIN_CLASIFICAR"]
    assert not sin, "lecturas de .sensor sin traducir ni clasificar:\n" + "\n".join(sin)
    usadas = {(a, frag) for a, frag, _ in EXPLICITAS
              if any(fa == a and c == "EXPLICITA" and frag[:60] in t for fa, _, c, _, t in filas)}
    viejas = [e[:2] for e in EXPLICITAS if (e[0], e[1]) not in usadas]
    assert not viejas, "entradas explícitas que ya no aparecen (sacarlas): %s" % viejas
    assert sum(c == "TRADUCIDA" for _, _, c, _, _ in filas) >= 20


def test_control_el_inventario_ve_una_clave_cruda():
    """Control del instrumento: una línea con la clave cruda en un popup sale SIN_CLASIFICAR."""
    linea = "`<b>${r.sensor}</b><br>`"
    m = _LECTURA.search(linea)
    assert clasificar("index.html", linea, m.start(), m.end())[0] == "SIN_CLASIFICAR"
    linea = 'return [" " + p.sensor + ": " + p.y.toFixed(3) + " MW",'   # dentro de un arreglo literal, no un índice
    m = _LECTURA.search(linea)
    assert clasificar("index.html", linea, m.start(), m.end())[0] == "SIN_CLASIFICAR"
    linea = "`<b>${nombreSensor(r.sensor)}</b><br>`"
    m = _LECTURA.search(linea)
    assert clasificar("index.html", linea, m.start(), m.end())[0] == "TRADUCIDA"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    from collections import Counter
    filas = inventario()
    for a, n, c, mo, t in filas:
        print(f"{a}:{n}\t{c}\t{mo}\t{t}")
    print("\nTOTAL", len(filas), dict(Counter(x[2] for x in filas)))
