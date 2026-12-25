# -*- coding: utf-8 -*-
"""S215 (acta de la auditoría integral S213, decisión 4: A-302). «La referencia de MIROVA aún no llega a esta pasada».

EL FENÓMENO. MIROVA publica cada pasada con unas 3 h de atraso (mediana de `Fecha_Proceso_UTC` menos
`Fecha_Satelite_UTC`: 3,00 h en VIIRS y 1,94 h en MODIS, experiments/_s213_audit/va/s302_latencia_referencia_salida.txt
en loop/activo), y nuestra copia de su tabla (data/mirova/<volcán>.json, que escribe `sync-mirova-csv.yml` con
scripts/rebuild_mirova_from_consolidado.py) se refresca cuando corre ese workflow. Una pasada nuestra posterior a lo que
esa copia alcanza a cubrir salía en la tarjeta como «sin publicación de MIROVA en esta pasada», que se lee «MIROVA la
miró y no publicó nada». El 2026-12-06 a las 12:32 UTC lo decían 3 de 5 tarjetas Tier A sobre pasadas que MIROVA ya
había publicado (Chillán 2,04 MW): la copia del sitio era de las 07:27.

DE DÓNDE SALE LA HORA. data/mirova/<volcán>.json trae `generated_at` (la hora de la copia) y, desde F7-301,
`pasadas_tabla` (las pasadas que la tabla de MIROVA lista SIN alerta, por sensor del CSV y al minuto) además de las
alertas en `records`. El horizonte de la copia, por volcán y sensor, es la pasada más reciente que lista (con o sin
alerta): una pasada nuestra más de 2 min (la vara del banco, MIROVA_PASADA_MS) posterior a ese horizonte todavía no la
revisó MIROVA en nuestra copia. `generated_at` solo no basta: la copia de las 07:27 aún no traía las pasadas de las
05:42 y 06:24, que MIROVA procesó entre las 08:50 y las 09:16. Sin `pasadas_tabla` (JSON viejo) se usa `generated_at`.

QUÉ VIGILA (función real extraída de frontend/index.html y corrida en node, A97, como
tests/test_mirova_confirmo_misma_pasada_s175.py):
1. pasada posterior al horizonte del mismo sensor: pendiente; dentro de ±2 min o antes: no (texto de siempre);
2. el horizonte es por sensor: una fila VIIRS 750 posterior no cubre una pasada VIIRS 375;
3. una RUTINA de `pasadas_tabla` cuenta como cubierta (MIROVA la miró: «sin publicación» es cierto);
4. una pasada confirmada nunca es pendiente;
5. sin `pasadas_tabla`: corte en `generated_at`; sin nada: texto de siempre;
6. la tarjeta y la columna MIROVA de la tabla NRT usan los tres estados (filaMirovaTarjeta y celdaMirovaTabla, corridas
   en node); loadVolcano y la historia completa marcan;
7. el sondeo de 5 min redibuja cuando sólo cambió la copia de MIROVA (mirovaGenerado en la firma).

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) Contra origin/main la función no existe y la tarjeta sólo tiene dos estados:
todas caen (salida roja en D:/vrp-trabajo/temporales/s215/s215-tablero/). (2) Nulo: con la referencia cubriendo cada
pasada, ninguna queda pendiente (caso 3 y la pasada vieja del caso 1).
"""
import json
import os
import re
import shutil
import subprocess

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
HTML = os.path.join(ROOT, "frontend", "index.html")

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="la función se prueba con node")

_JS = r"""
const fs = require('fs');
const src = fs.readFileSync(process.argv[1], 'utf8');
function extraer(nombre) {
  const i = src.indexOf('function ' + nombre + '(');
  if (i < 0) throw new Error('no encontre function ' + nombre);
  let j = src.indexOf('{', i), d = 0;
  for (let k = j; k < src.length; k++) {
    if (src[k] === '{') d++;
    else if (src[k] === '}') { d--; if (d === 0) return src.slice(i, k + 1); }
  }
  throw new Error('no cerro ' + nombre);
}
const consts = (src.match(/^const MIROVA_\w+\s*=[^;]+;/gm) || []).join('\n');
eval(consts.replace(/^const /gm, 'var ') + '\n' + ['parseUtcMs', 'sensorGroup', 'ourSensorBucket', 'mirovaSensorBucket',
  'enrichWithMirovaConfirmation', 'marcarReferenciaPendiente'].map(extraer).join('\n'));
const casos = JSON.parse(fs.readFileSync(0, 'utf8'));
console.log(JSON.stringify(casos.map(c => {
  const r = Object.assign({}, c.rec);
  enrichWithMirovaConfirmation([r], c.mir || []);
  marcarReferenciaPendiente([r], c.mir || [], c.tabla === undefined ? null : c.tabla, c.gen || null);
  return { conf: r._mirova_confirmed, pend: r._mirova_pendiente, h: r._mirova_horizonte_ms };
})));
"""


def _correr(casos):
    r = subprocess.run(["node", "-e", _JS, HTML], input=json.dumps(casos), capture_output=True, text=True,
                       encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _alerta(minuto, vrp=2.04, sensor="VIIRS375"):
    return {"datetime_utc": minuto, "sensor": sensor, "VRP_MW": vrp, "distancia_km": 1.0, "clasificacion": "Bajo",
            "source": "consolidado"}


CHILLAN_0624 = {"datetime_utc": "2026-12-06 06:24", "sensor": "VIIRS_NOAA21"}
# Como data/mirova/NevadosDeChillan.json de la copia de las 07:27 (8aa9e3355): la última pasada VIIRS 375 listada era
# la de las 04:48 (rutina) y la de 06:24 todavía no estaba.
TABLA_0727 = {"rutina": {"VIIRS375": ["2026-12-05 19:06", "2026-12-06 04:48"], "VIIRS": ["2026-12-06 04:48"],
                         "MODIS": ["2026-12-05 20:40"]}, "fuera_radio": {}}


def _ms(iso):
    from datetime import datetime, timezone
    return int(datetime.strptime(iso, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc).timestamp() * 1000)


def test_caso_de_la_auditoria_la_pasada_posterior_a_la_copia_queda_pendiente():
    """Chillán 06:24 con la copia de las 07:27: la última VIIRS 375 listada es la de 04:48. Con la copia de las 12:43,
    que ya trae la alerta de 2,04 MW, se confirma (y nunca es pendiente)."""
    r = _correr([{"rec": CHILLAN_0624, "mir": [], "tabla": TABLA_0727, "gen": "2026-12-06T07:27:56Z"},
                 {"rec": CHILLAN_0624, "mir": [_alerta("2026-12-06 06:24")], "tabla": TABLA_0727,
                  "gen": "2026-12-06T12:43:00Z"}])
    assert r[0]["conf"] is False and r[0]["pend"] is True and r[0]["h"] == _ms("2026-12-06 04:48"), r[0]
    assert r[1]["conf"] is True and r[1]["pend"] is False, r[1]


def test_generated_at_solo_no_basta_la_pasada_anterior_a_la_copia_tambien_puede_estar_pendiente():
    """06:24 es anterior a la copia de las 07:27, pero MIROVA aún no la había procesado: manda lo que la copia lista."""
    r = _correr([{"rec": CHILLAN_0624, "mir": [], "tabla": TABLA_0727, "gen": "2026-12-06T07:27:56Z"}])[0]
    assert r["pend"] is True


@pytest.mark.parametrize("minuto,pend", [("2026-12-06 04:48", False), ("2026-12-06 04:50", False),
                                         ("2026-12-06 04:51", True), ("2026-12-06 03:10", False)])
def test_borde_de_dos_minutos_y_pasada_vieja(minuto, pend):
    """Dentro de ±2 min de la última listada es la misma pasada (MIROVA la miró): «sin publicación» es cierto."""
    rec = {"datetime_utc": minuto, "sensor": "VIIRS_NOAA20"}
    assert _correr([{"rec": rec, "mir": [], "tabla": TABLA_0727}])[0]["pend"] is pend


def test_el_horizonte_es_por_sensor():
    """Una fila VIIRS 750 posterior no cubre una pasada VIIRS 375, ni una MODIS a una VIIRS."""
    tabla = {"rutina": {"VIIRS": ["2026-12-06 07:00"], "MODIS": ["2026-12-06 08:00"], "VIIRS375": ["2026-12-06 04:48"]}}
    r = _correr([{"rec": CHILLAN_0624, "mir": [], "tabla": tabla},
                 {"rec": {"datetime_utc": "2026-12-06 06:24", "sensor": "VIIRS_NOAA21_750"}, "mir": [], "tabla": tabla}])
    assert r[0]["pend"] is True and r[1]["pend"] is False, r


def test_una_alerta_o_un_fuera_de_radio_posterior_tambien_es_horizonte():
    """La copia ya llegó más allá: la pasada sin alerta propia sí es «sin publicación» (nulo, A110)."""
    otra_alerta = [_alerta("2026-12-06 07:10", 0.5)]
    vieja = {"VIIRS375": ["2026-12-06 04:48"]}
    fuera = {"rutina": vieja, "fuera_radio": {"VIIRS375": ["2026-12-06 07:10"]}}
    r = _correr([{"rec": CHILLAN_0624, "mir": otra_alerta, "tabla": {"rutina": vieja}},
                 {"rec": CHILLAN_0624, "mir": [], "tabla": fuera},
                 {"rec": CHILLAN_0624, "mir": [], "tabla": {"rutina": vieja}}])      # control: sin ellas, pendiente
    assert [x["pend"] for x in r] == [False, False, True], r
    assert [x["conf"] for x in r] == [False, False, False]


def test_una_confirmada_nunca_es_pendiente():
    """Aunque el corte diga otra cosa (JSON sin `pasadas_tabla` cuyo `generated_at` quedó antes de una alerta del OCR):
    si MIROVA publicó en la pasada, se dice eso."""
    r = _correr([{"rec": CHILLAN_0624, "mir": [_alerta("2026-12-06 06:24")], "gen": "2026-12-06T06:00:00Z"}])[0]
    assert r["conf"] is True and r["pend"] is False, r


def test_sin_pasadas_tabla_corta_en_generated_at_y_sin_nada_no_marca():
    r = _correr([{"rec": CHILLAN_0624, "mir": [], "gen": "2026-12-06T06:00:00Z"},
                 {"rec": CHILLAN_0624, "mir": [], "gen": "2026-12-06T07:27:56Z"},
                 {"rec": CHILLAN_0624, "mir": []},
                 {"rec": CHILLAN_0624, "mir": [], "tabla": {"rutina": {"MODIS": ["2026-12-06 08:00"]}}}])
    assert [x["pend"] for x in r] == [True, False, False, False], r


def test_la_tarjeta_y_la_tabla_tienen_tres_estados():
    """Los textos existen y latestDetection pasa el estado; la conducta de los tres estados la vigila
    test_tres_estados_en_la_tarjeta_y_en_la_tabla_conducta (más abajo), que corre las funciones."""
    src = open(HTML, encoding="utf-8").read()
    assert '"la referencia de MIROVA aún no llega a esta pasada"' in src
    assert '"sin publicación de MIROVA en esta pasada"' in src          # el texto de siempre se queda
    assert re.search(r"mirovaPendiente:\s*!!r\._mirova_pendiente", src), "latestDetection no pasa el estado a la tarjeta"


def test_se_marca_al_cargar_y_en_la_historia_completa():
    src = open(HTML, encoding="utf-8").read()
    assert re.search(r"marcarReferenciaPendiente\(allData\[v\.name\]\.records, allData\[v\.name\]\.mirovaRecords, "
                     r"allData\[v\.name\]\.mirovaPasadas, allData\[v\.name\]\.mirovaGenerado\)", src), "loadVolcano"
    assert re.search(r"mirovaGenerado: conservaMirova \? anterior\.mirovaGenerado : \(mirova\?\.generated_at \|\| null\)", src)
    assert re.search(r"marcarReferenciaPendiente\(recs, ", src), "la historia completa (todasPasadasEvol) no marca"


def test_no_corre_las_lineas_citadas_por_g8():
    """index.html:1706 (isValidDetection; era 1834 antes de S221, 1771 antes de S223 y 1807 antes de S226) lo vigila tests/test_guard_declarado_vs_efectivo_s131.py: lo de arriba no
    cambió de número de línea."""
    assert "isValidDetection" in open(HTML, encoding="utf-8").read().splitlines()[1705]


# ── S215, cambios del verificador (s215-tablero2) ───────────────────────────────────────────────────────────────────
# POR QUÉ. El verificador limpio del PR #1224 mostró que `test_la_tarjeta_y_la_tabla_tienen_tres_estados` buscaba
# subcadenas: invertir la condición en la tarjeta (`!det.mirovaPendiente ? ...`, mutante R8) o en la tabla (`!pendRef ?
# ...`, R9) dejaba todo verde, y el texto de la hora del horizonte no tenía prueba (R13). La fila de la tarjeta y la celda
# de la tabla viven ahora en dos funciones (filaMirovaTarjeta, celdaMirovaTabla) que estas pruebas corren con un `el` de
# mentira y miran el texto y el title de los tres estados. Además, el sondeo de 5 min redibuja cuando sólo cambió la
# copia de MIROVA (mirovaGenerado en la firma): antes, «aún no llega» quedaba hasta el próximo NRT o hasta recargar.

def _funcion(src, cabecera):
    """El texto de la función (o flecha) que empieza en `cabecera` hasta su llave de cierre; salta cadenas y
    comentarios de línea."""
    i = src.index(cabecera)
    k, n, prof = src.index("{", i), len(src), 0
    while k < n:
        c = src[k]
        if c in "\"'`":
            k += 1
            while k < n and src[k] != c:
                k += 2 if src[k] == "\\" else 1
        elif src.startswith("//", k):
            k = src.index("\n", k)
            continue
        elif c == "{":
            prof += 1
        elif c == "}":
            prof -= 1
            if prof == 0:
                return src[i:k + 1]
        k += 1
    raise AssertionError("no cierra: " + cabecera)


_EL = r"""
function el(tag, cls) { return { tag, className: cls || '', textContent: '', title: '', style: {} }; }
"""


def _estados(casos):
    src = open(HTML, encoding="utf-8").read()
    fns = "\n".join(_funcion(src, "function " + f + "(") for f in
                    ("textoReferenciaPendiente", "filaMirovaTarjeta", "celdaMirovaTabla"))
    js = ("'use strict';\n" + _EL + "function textoDistanciaMirova(r, d) { return 'a 1,0 km'; }\n" + fns + "\n"
          "const casos = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n"
          "console.log(JSON.stringify(casos.map(c => { const f = filaMirovaTarjeta(c.det), t = celdaMirovaTabla(c.rec);"
          " return { tarjeta: f.textContent, tarjetaTitle: f.title, clase: f.className, celda: t.textContent, celdaTitle: t.title }; })));")
    r = subprocess.run(["node", "-e", js], input=json.dumps(casos), capture_output=True, text=True, encoding="utf-8",
                       timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


H0524 = _ms("2026-12-07 05:24")


def test_tres_estados_en_la_tarjeta_y_en_la_tabla_conducta():
    conf, pend, sin = _estados([
        {"det": {"mirova": True, "mirovaPendiente": False}, "rec": {"_mirova_confirmed": True, "_mirova_dist_km": 1.0}},
        {"det": {"mirova": False, "mirovaPendiente": True, "mirovaHorizonteMs": H0524},
         "rec": {"_mirova_confirmed": False, "_mirova_pendiente": True, "_mirova_horizonte_ms": H0524}},
        {"det": {"mirova": False, "mirovaPendiente": False}, "rec": {"_mirova_confirmed": False, "_mirova_pendiente": False}},
    ])
    assert conf["tarjeta"] == "▲ MIROVA publicó en esta pasada" and conf["celda"] == "▲", conf
    assert "MIROVA publicó" in conf["tarjetaTitle"] and "MIROVA publicó alerta" in conf["celdaTitle"], conf
    assert pend["tarjeta"] == "la referencia de MIROVA aún no llega a esta pasada" and pend["celda"] == "…", pend
    assert pend["tarjetaTitle"].startswith("La referencia de MIROVA aún no llega") and pend["celdaTitle"] == pend["tarjetaTitle"]
    assert sin["tarjeta"] == "sin publicación de MIROVA en esta pasada" and sin["celda"] == "·", sin   # S215 (A-314): la celda vacía es «·», no la raya
    assert sin["tarjetaTitle"].startswith("Sin alerta de MIROVA") and sin["celdaTitle"].startswith("Sin alerta de MIROVA")
    assert [x["clase"] for x in (conf, pend, sin)] == ["vc-mirova is-conf", "vc-mirova is-solo", "vc-mirova is-solo"]


def test_una_confirmada_con_marca_pendiente_vieja_dice_publico():
    """Si un record trae las dos marcas (no debería: marcarReferenciaPendiente salta las confirmadas), manda la
    confirmación en las dos vistas."""
    r = _estados([{"det": {"mirova": True, "mirovaPendiente": True, "mirovaHorizonteMs": H0524},
                   "rec": {"_mirova_confirmed": True, "_mirova_pendiente": True, "_mirova_horizonte_ms": H0524}}])[0]
    assert r["tarjeta"] == "▲ MIROVA publicó en esta pasada" and r["celda"] == "▲", r


def test_texto_del_horizonte_da_la_hora_y_no_promete_3_h():
    """R13: el title dice hasta qué pasada llega la copia, al minuto UTC. Y la latencia: el 7-dic a las 09:15 la copia
    no traía la pasada Aqua del 6-dic 21:20 de Puyehue (12 h); la mediana medida es 1,94 h MODIS y 3,00 h VIIRS, con
    máximos de 12 y 13 h (experiments/_s213_audit/va/s302_latencia_referencia_salida.txt). El texto no puede
    insinuar que a las 3 h ya debería estar."""
    src = open(HTML, encoding="utf-8").read()
    js = ("'use strict';\n" + _funcion(src, "function textoReferenciaPendiente(") +
          "\nconsole.log(JSON.stringify([textoReferenciaPendiente(" + str(H0524) + "), textoReferenciaPendiente(null)]));")
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    con, sin = json.loads(r.stdout)
    assert "lista pasadas de este sensor hasta el 2026-12-07 05:24 UTC" in con, con
    assert "es anterior a esta pasada" in sin and "UTC" not in sin.split(".")[0], sin
    for t in (con, sin):
        assert "no se sabe si MIROVA" in t, t
        assert "13 h" in t, "debe decir que a veces tarda mucho más que la mediana"
        assert "unas 3 h de atraso" not in t, t


def test_la_tarjeta_y_la_tabla_usan_esas_funciones():
    src = open(HTML, encoding="utf-8").read()
    assert "if (det) box.appendChild(filaMirovaTarjeta(det));" in _funcion(src, "function filasUltimaLectura(")
    assert re.search(r"row\.append\(tdDate, tdVolc, tdVrp, celdaMirovaTabla\(det\.record\), tdSensor\)",
                     _funcion(src, "function buildNRTTable(")), "la tabla NRT no usa celdaMirovaTabla"


# El sondeo de 5 min (setInterval de init en index.html), corrido de verdad: entre dos lecturas sólo cambia la copia de
# MIROVA (generated_at); debe redibujar las tarjetas y la tabla. Control: si no cambia nada, no redibuja (repinta la
# cobertura, como antes).
def _sondeo(cambia_copia):
    src = open(HTML, encoding="utf-8").read()
    i = src.index("const firma = v =>")
    j = src.rindex("setInterval(async () => {", 0, i)
    k = src.index("async () => {", j)
    cuerpo = _funcion(src[k:], "async () => {")
    js = ("'use strict';\n"
          "const VOLCANOES = [{ name: 'Chillan' }, { name: 'Lascar' }];\n"
          "const allData = { Chillan: { updated: 'u1', mirovaGenerado: '2026-12-07T07:27:56Z', falla: null },"
          " Lascar: { updated: 'u1', mirovaGenerado: '2026-12-07T07:27:56Z', falla: null } };\n"
          "const CAMBIA = " + ("true" if cambia_copia else "false") + ";\n"
          "async function loadVolcano(v) { if (CAMBIA && v.name === 'Chillan') allData[v.name] = Object.assign({}, allData[v.name], { mirovaGenerado: '2026-12-07T12:43:00Z' }); }\n"
          "let _fullHistoryLoaded = false; const llamadas = [];\n"
          "function textoFallaCarga() { return ''; } function _updateRefreshTimestamp() {}\n"
          "for (const f of ['buildAlertSummary', 'buildCards', 'buildOverviewMap', 'buildNRTTable', 'renderDetail', 'pintarAnoche']) global[f] = () => llamadas.push(f);\n"
          "global.revisarNuevos = () => {};\n"   # S222: el sondeo revisa las pasadas nuevas antes de buildCards (tests/test_index_tarjetas_s222.py)
          "global.CoberturaTablero = { repintar: () => llamadas.push('repintar') };\n"
          "global.document = { getElementById: () => null };\n"
          "const tic = " + cuerpo + ";\n"
          "tic().then(() => console.log(JSON.stringify(llamadas)));")
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_el_sondeo_redibuja_cuando_solo_cambio_la_copia_de_mirova():
    assert "buildCards" in _sondeo(True) and "buildNRTTable" in _sondeo(True)
    assert _sondeo(False) == ["repintar", "pintarAnoche"]   # S237: la línea «Anoche» cambia de noche a las 11 UTC sin datos nuevos
