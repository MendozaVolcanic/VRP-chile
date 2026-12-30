"""S253 (aprobado por Nicolás el 2026-12-30): el mosaico y su mapa muestran las pasadas de día y de noche, como MIROVA.

POR QUÉ. Nevados de Chillán, 2026-12-03 19:42 UTC (de día): 113,55 MW en MIROVA y en lo publicado, y la tarjeta del mosaico
decía un máximo menor porque sólo dibujaba la noche. La pasada de día se rotula, porque puede incluir reflejo solar.
"""
import shutil

import pytest

from test_tablero_diurno_s193 import FRONT, _node

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node no disponible")

PREVIO = """
const isSummitDetection = r => true;
const isValidDetection = r => true;
const eqVrpDisplay = r => r.vrp_mw || 0;
const iso = h => new Date(Date.now() - h * 3600000).toISOString().slice(0, 16).replace("T", " ");
const R = [{ datetime_utc: iso(10), vrp_mw: 2, sensor: "VIIRS_NOAA21", _diurna: false },
           { datetime_utc: iso(3), vrp_mw: 113.5, sensor: "VIIRS_NOAA21", _diurna: true }];
"""


def test_la_cifra_y_la_ultima_pasada_incluyen_el_dia(tmp_path):
    cuerpo = """process.stdout.write(JSON.stringify({ max: latestVRP(R, 5).max, soloDia: latestVRP(R, 5, true).max,
  ult: lastEventTime(R) === R[1].datetime_utc, fresca: monitoringFreshness([{ datetime_utc: iso(50) }, R[1]]).cls }));"""
    out = _node(tmp_path, "mosaico.html", ["parseUtcMs", "latestVRP", "lastEventTime", "monitoringFreshness"], cuerpo, PREVIO)
    assert out == {"max": 113.5, "soloDia": 113.5, "ult": True, "fresca": "mon-fresh"}, out


def test_el_grafico_y_el_mapa_reciben_la_pasada_de_dia(tmp_path):
    """El minigráfico y el mapa salen de la misma lista de pasadas (buildSparklineData)."""
    previo = PREVIO + "const Periodo = {intervalo: () => [Date.now() - 5 * 86400000, Date.now()]}; const PERIODO = null;\n"
    cuerpo = "process.stdout.write(JSON.stringify(buildSparklineData(R, 5).pasadas.map(p => p.v)));"
    assert _node(tmp_path, "mosaico.html", ["parseUtcMs", "buildSparklineData"], cuerpo, previo) == [2, 113.5]


def test_los_textos_a_la_vista_no_dicen_solo_noche():
    src = (FRONT / "mosaico.html").read_text(encoding="utf-8")
    visibles = [l for l in src.splitlines() if not l.lstrip().startswith("//")]
    assert not [l for l in visibles if "pasada nocturna con calor" in l or "pasadas nocturnas" in l]
