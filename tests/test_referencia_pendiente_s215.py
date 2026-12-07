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
6. la tarjeta y la columna MIROVA de la tabla NRT usan los tres estados; loadVolcano y la historia completa marcan.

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
    src = open(HTML, encoding="utf-8").read()
    assert '"la referencia de MIROVA aún no llega a esta pasada"' in src
    assert '"sin publicación de MIROVA en esta pasada"' in src          # el texto de siempre se queda
    i = src.index('"la referencia de MIROVA aún no llega a esta pasada"')
    assert "det.mirovaPendiente" in src[i - 400:i + 200], "la tarjeta no mira el estado pendiente"
    assert re.search(r"mirovaPendiente:\s*!!r\._mirova_pendiente", src), "latestDetection no pasa el estado a la tarjeta"
    j = src.index("const tdMir = el(\"td\");")
    tramo = src[j:j + 1800]
    assert "const pendRef = !conf && !!det.record._mirova_pendiente;" in tramo, "la columna MIROVA no mira el estado"
    assert 'if (pendRef) tdMir.textContent = "…";' in tramo and "pendRef ? textoReferenciaPendiente(" in tramo


def test_se_marca_al_cargar_y_en_la_historia_completa():
    src = open(HTML, encoding="utf-8").read()
    assert re.search(r"marcarReferenciaPendiente\(allData\[v\.name\]\.records, allData\[v\.name\]\.mirovaRecords, "
                     r"allData\[v\.name\]\.mirovaPasadas, allData\[v\.name\]\.mirovaGenerado\)", src), "loadVolcano"
    assert re.search(r"mirovaGenerado: conservaMirova \? anterior\.mirovaGenerado : \(mirova\?\.generated_at \|\| null\)", src)
    assert re.search(r"marcarReferenciaPendiente\(recs, ", src), "la historia completa (todasPasadasEvol) no marca"


def test_no_corre_las_lineas_citadas_por_g8():
    """index.html:1834 (isValidDetection) lo vigila tests/test_guard_declarado_vs_efectivo_s131.py: lo de arriba no
    cambió de número de línea."""
    assert "isValidDetection" in open(HTML, encoding="utf-8").read().splitlines()[1833]
