# -*- coding: utf-8 -*-
"""S251. Una pasada partida en dos archivos de NASA se ve una vez, y «MIROVA no lista esta pasada» cuando no se sabe si la miró.

EL FENÓMENO. NASA corta el barrido del satélite en archivos de 5 o 6 minutos; si el corte cae sobre el volcán, la misma pasada
llega dos veces, cada una con media escena. El 2026-12-28 Nevados de Chillán salía a las 04:30 (6,39 MW) y a las 04:36 (14,99).

LAS DOS PREGUNTAS. (1) Sin el módulo, los dos registros se ven y los casos de ocultar fallan. (2) Nulo: dos órbitas distintas, dos
satélites, un archivo sin dato de celdas y una alerta que sólo está en el pedazo menos completo se quedan.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FE = ROOT / "frontend"
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="se prueba con node")


def _r(minuto, vrp=0.0, vacias=0, motivo=None, sensor="VIIRS_NOAA21"):
    d = {"motivo_vacio": motivo}
    if vacias is not None:
        d["celdas_sin_dato"] = vacias
    return {"datetime_utc": "2026-12-28 " + minuto, "sensor": sensor, "vrp_mw": vrp, "diag_codigo_mirova": d}


def _quedan(casos):
    js = ("const P=require(process.argv[1]);const c=JSON.parse(require('fs').readFileSync(0,'utf8'));"
          "console.log(JSON.stringify(c.map(l=>{const n=P.marcar(l.map(r=>({...r}))).map(r=>r._pasada_parcial===true);"
          "return {quedan:P.ocultar(l).map(r=>r.datetime_utc.slice(11)),marcas:n}})))")
    o = subprocess.run(["node", "-e", js, str(FE / "pasada_partida.js")], input=json.dumps(casos), capture_output=True,
                       text=True, encoding="utf-8", timeout=60)
    assert o.returncode == 0, o.stderr
    return json.loads(o.stdout)


CASOS = {
    "chillan_28_dic": ([_r("04:30", 6.39, 8941), _r("04:36", 14.988, 6618)], ["04:36"]),
    "uno_sin_medir": ([_r("06:24", 22.95, 300), _r("06:30", 0, 9000, "escena_invalida")], ["06:24"]),
    "modis_5_minutos": ([_r("08:50", 12.1, 100, sensor="MODIS_AQUA"), _r("08:55", 0, 1500, sensor="MODIS_AQUA")], ["08:50"]),
    "los_dos_sin_medir": ([_r("06:24", 0, 9000, "escena_invalida"), _r("06:30", 0, 9100, "escena_invalida")], ["06:30"]),
    "serie_omite_el_cero": ([_r("06:24", 1.0, None), _r("06:30", 2.0, 700)], ["06:24"]),
    # Nada se oculta
    "alerta_solo_en_el_menos_completo": ([_r("04:48", 0.555, 8586), _r("04:54", 0, 7816)], ["04:48", "04:54"]),
    "otra_orbita": ([_r("04:36", 1.0, 500), _r("06:18", 1.0, 0)], ["04:36", "06:18"]),
    "ocho_minutos": ([_r("04:30", 1.0, 500), _r("04:38", 1.0, 0)], ["04:30", "04:38"]),
    "otro_satelite": ([_r("04:30", 1.0, 500), _r("04:36", 1.0, 0, sensor="VIIRS_NOAA20")], ["04:30", "04:36"]),
    "otra_banda": ([_r("04:30", 1.0, 500), _r("04:36", 1.0, 0, sensor="VIIRS_NOAA21_750")], ["04:30", "04:36"]),
    "sin_dato_de_celdas": ([_r("04:30", 1.0, None), _r("04:36", 2.0, None)], ["04:30", "04:36"]),
}


@pytest.mark.parametrize("caso", CASOS)
def test_se_ve_el_archivo_mas_completo(caso):
    entrada, quedan = CASOS[caso]
    for orden in (entrada, entrada[::-1]):
        r = _quedan([orden])[0]
        assert sorted(r["quedan"]) == quedan
        assert [x["datetime_utc"][11:] in quedan for x in orden] == [not m for m in r["marcas"]]   # la descarga marca lo oculto


@pytest.mark.parametrize("pagina,veces", [("index.html", 3), ("diario.html", 1), ("mosaico.html", 2), ("series_vista.js", 1)])
def test_cada_vista_oculta_en_cada_carga(pagina, veces):
    s = (FE / pagina).read_text(encoding="utf-8")
    assert len(re.findall(r"PasadaPartida\.ocultar\(", s)) == veces
    html = (FE / pagina.replace("_vista.js", ".html")).read_text(encoding="utf-8")
    assert html.index('src="pasada_partida.js"') < (html.index('src="series_vista.js"') if pagina == "series_vista.js" else html.index("</head>"))


def test_la_serie_liviana_conserva_las_celdas_vacias():
    from build_serie_json import liviano
    assert liviano(_r("04:30", 0, 8941)).get("diag_codigo_mirova") == {"celdas_sin_dato": 8941}
    assert liviano(_r("04:30", 6.39, 8941))["diag_codigo_mirova"]["celdas_sin_dato"] == 8941
    assert "diag_codigo_mirova" not in liviano(_r("04:30", 0, 0))


def test_la_descarga_dice_cual_es_parcial_y_no_la_cuenta_dos_veces():
    s = (FE / "index.html").read_text(encoding="utf-8")
    assert '"pasada_parcial"' in s and 'pasada_parcial: r._pasada_parcial === true ? "si" : "no"' in s
    assert "PasadaPartida.marcar(records)" in s and 'r._pasada_parcial ? { estado: "parcial" }' in s


def _sin_fila(casos):
    from test_referencia_pendiente_s215 import _JS, HTML
    js = _JS.replace("pend: r._mirova_pendiente,", "pend: r._mirova_pendiente, sin: r._mirova_sin_fila,")
    o = subprocess.run(["node", "-e", js, HTML], input=json.dumps(casos), capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert o.returncode == 0, o.stderr
    return [x["sin"] for x in json.loads(o.stdout)]


def test_no_se_sabe_si_mirova_la_miro():
    rec = {"datetime_utc": "2026-12-28 05:18", "sensor": "VIIRS_NOAA21"}
    alerta = {"datetime_utc": "2026-12-28 05:18", "sensor": "VIIRS375", "VRP_MW": 0.04, "clasificacion": "Muy Bajo"}
    t = lambda *h: {"rutina": {"VIIRS375": ["2026-12-28 " + x for x in h]}}  # noqa: E731
    assert _sin_fila([
        {"rec": rec, "tabla": t("04:36", "06:18")},              # la tabla pasó de largo: no se sabe
        {"rec": rec, "tabla": t("05:18", "06:18")},              # la trae en 0: «sin publicación» es cierto
        {"rec": rec, "tabla": t("05:20", "06:18")},              # a 2 minutos es la misma
        {"rec": rec, "tabla": t("04:36", "06:18"), "mir": [alerta]},   # la trae con 0,04 MW
        {"rec": rec, "tabla": t("04:36")},                       # la copia no llega: pendiente, no «sin fila»
        {"rec": rec, "gen": "2026-12-28T12:00:00Z"},             # JSON sin la lista: no se afirma nada nuevo
    ]) == [True, False, False, False, False, False]
