# -*- coding: utf-8 -*-
"""S238 (auditoría de Codex, ronda 17: B-04, B-08 y V17-B1-702; decisión 4 del acta, aprobado por Nicolás el 2026-12-25).

EL FENÓMENO. MIROVA y nosotros miramos la misma escena cuando pasa un satélite. Dos pasadas VIIRS de la misma noche
están a decenas de minutos: son dos fotos distintas, y ver calor en una no dice que se haya visto en la otra. El panel
«Métricas vs MIROVA» del tablero (computeMetrics, frontend/index.html) aceptaba como acierto un record a 60 minutos,
daba el mismo record por acierto de dos alertas, y contaba como pérdida una pasada que no tenemos: eso es «no
miramos», no «miramos y no vimos». Además, un record sin calor más cercano tapaba una publicación.

LA REGLA. La misma pasada (±120 s, MIROVA_PASADA_MS), cada record una sola vez, y «sin record» aparte del recall. Es la
vara de paridad_por_pasada (scripts/auto_audit_weekly.py), que además no prefiere la publicada entre dos records de la pasada. computeMetrics vive sólo en index.html: diario.html y
mosaico.html no tienen copia, y lo fija la última prueba.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) Contra origin/main sin el arreglo caen los casos marcados con (rojo antes). (2) Los
controles, que cambian una sola cosa, pasan antes y después.
"""
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_tablero_hoja_respuestas_f7 import _EXTRAER, _node  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]

_JS = _EXTRAER + r"""
function isThermalArtifact() { return false; }
function mirovaEqVrpDisplay(r) { return r.vrp_mw || 0; }
eval(consts.replace(/^const /gm, 'var ') + '\n' + ['parseUtcMs', 'sensorGroup', 'ourSensorBucket',
  'mirovaSensorBucket', 'computeMetrics'].map(extraer).join('\n'));
const casos = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
console.log(JSON.stringify(casos.map(([ours, mir, pasadas]) => {
  const m = computeMetrics(ours, mir, 5, false, pasadas), b = m.byBucket.VIIRS375;
  return { global: m, fuera_radio: b.fuera_radio, tp: b.tp, fn: b.fn, fp: b.fp, sin_record: b.sin_record, sin_ref: b.sin_ref, recall: b.recall,
           pares: b.pairs, razon: b.ratio_med, global_sin_record: m.sin_record };
})));
"""
SIN_FILAS = {"rutina": {}, "fuera_radio": {}}


def nuestro(hora, mw):
    return {"datetime_utc": f"2026-12-01 {hora}", "sensor": "VIIRS_NOAA20", "vrp_mw": mw}


def alerta(hora, mw=2.0):
    return {"datetime_utc": f"2026-12-01 {hora}", "sensor": "VIIRS375", "VRP_MW": mw, "clasificacion": "Bajo"}


def medir(ours, mir, pasadas=SIN_FILAS):
    return _node(_JS, [[ours, mir, pasadas]])[0]


def test_control_la_misma_pasada_es_acierto():
    m = medir([nuestro("05:01", 1.0)], [alerta("05:00")])
    assert (m["tp"], m["fn"], m["fp"], m["recall"], m["razon"]) == (1, 0, 0, 1, 0.5)


def test_otra_pasada_no_es_acierto_y_va_a_sin_record():
    """(rojo antes) 59 minutos: otra pasada. No tenemos record de la de MIROVA, así que tampoco es pérdida."""
    m = medir([nuestro("05:59", 1.0)], [alerta("05:00")])
    assert (m["tp"], m["fn"], m["sin_record"], m["global_sin_record"]) == (0, 0, 1, 1)
    assert m["recall"] is None and m["pares"] == 0


@pytest.mark.parametrize("hora,esperado", [("04:57", 0), ("04:58", 1), ("05:02", 1), ("05:03", 0)])
def test_el_borde_son_120_segundos(hora, esperado):
    assert medir([nuestro(hora, 1.0)], [alerta("05:00")])["tp"] == esperado


def test_un_record_no_acierta_dos_pasadas():
    """(rojo antes) Un record a 2 minutos de dos alertas separadas por 4: acierta una y la otra queda sin record."""
    m = medir([nuestro("05:02", 1.0)], [alerta("05:00"), alerta("05:04")])
    assert (m["tp"], m["fn"], m["sin_record"], m["pares"]) == (1, 0, 1, 1)


def test_el_pareo_no_pierde_pares_por_tomar_primero_el_mas_cercano():
    """Alertas 05:00 y 05:03, records 05:02 y 05:05: caben dos pares. El más cercano primero (05:02 con 05:03) deja uno."""
    m = medir([nuestro("05:02", 1.0), nuestro("05:05", 3.0)], [alerta("05:00", 1.0), alerta("05:03", 1.0)])
    assert (m["tp"], m["sin_record"], m["razon"]) == (2, 0, 2.0)


def test_un_negativo_mas_cercano_no_tapa_la_publicacion_de_la_misma_pasada():
    """(rojo antes, B-08) Dos records de la pasada: el de 05:00 sin calor, el de 05:01 publica."""
    m = medir([nuestro("05:00", 0.0), nuestro("05:01", 1.0)], [alerta("05:00")])
    assert (m["tp"], m["fn"], m["fp"]) == (1, 0, 0)


def test_control_mirar_y_no_publicar_sigue_siendo_perdida():
    m = medir([nuestro("05:00", 0.0)], [alerta("05:00")])
    assert (m["tp"], m["fn"], m.get("sin_record", 0), m["recall"]) == (0, 1, 0, 0)


def test_publicacion_con_alerta_de_otra_pasada_es_falso_positivo():
    """(rojo antes, V17-B1-702) MIROVA miró nuestra pasada de las 05:50 y no vio calor; su alerta es de las 05:00."""
    m = medir([nuestro("05:00", 1.0), nuestro("05:50", 1.0)], [alerta("05:00")],
              {"rutina": {"VIIRS375": ["2026-12-01 05:50"]}, "fuera_radio": {}})
    assert (m["tp"], m["fp"], m["sin_ref"]) == (1, 1, 0)


def test_publicacion_sin_fila_de_mirova_va_a_sin_dato():
    m = medir([nuestro("05:00", 1.0), nuestro("05:50", 1.0)], [alerta("05:00")])
    assert (m["tp"], m["fp"], m["sin_ref"]) == (1, 0, 1)


def test_segundo_record_de_una_pasada_con_alerta_no_es_falso_positivo():
    """MIROVA sí vio calor en esa pasada: el record que sobra no es FP ni «MIROVA no tiene fila»."""
    m = medir([nuestro("05:00", 1.0), nuestro("05:01", 1.0)], [alerta("05:00")])
    assert (m["tp"], m["fp"], m["sin_ref"]) == (1, 0, 0)


def test_dos_filas_de_mirova_de_la_misma_pasada_cuentan_una():
    """La tabla y el OCR de una pasada pueden caer a un minuto: con consumo uno a uno, sin agruparlas la segunda sería
    una pasada inventada. El VRP es el mayor de las dos, como en la auditoría semanal."""
    m = medir([nuestro("05:00", 2.0)], [alerta("05:00", 2.0), alerta("05:01", 4.0)])
    assert (m["tp"], m["fn"], m["sin_record"], m["razon"]) == (1, 0, 0, 0.5)


# ── Casos que pidió el verificador limpio de #1446 (mutaciones que sobrevivían) ──

def test_record_sin_calor_y_sin_par_no_cuenta_en_nada():
    pas = {"rutina": {"VIIRS375": ["2026-12-01 05:50"]}, "fuera_radio": {}}
    m = medir([nuestro("05:50", 0.0), nuestro("07:00", 0.0)], [], pas)
    assert (m["tp"], m["fn"], m["fp"], m["sin_ref"], m["sin_record"]) == (0, 0, 0, 0, 0)


def test_entre_dos_publicadas_gana_la_mas_cercana():
    assert medir([nuestro("04:58", 9.0), nuestro("05:01", 1.0)], [alerta("05:00")])["razon"] == 0.5
    assert medir([nuestro("05:01", 1.0), nuestro("05:02", 9.0)], [alerta("05:00")])["razon"] == 0.5


def test_preferir_la_publicada_no_pierde_pares():
    """Preferir la publicada no deja sin par al record sin calor de la otra pasada: esa pasada sí se miró, y es pérdida."""
    m = medir([nuestro("05:01", 0.0), nuestro("05:03", 1.0)], [alerta("05:00", 1.0), alerta("05:03", 1.0)])
    assert (m["tp"], m["fn"], m["sin_record"]) == (1, 1, 0)


def test_la_pasada_se_agrupa_desde_su_primera_fila_no_en_cadena():
    """Filas a 0, 1 y 3 minutos: la tercera está a 2 de la segunda pero a 3 de la primera, así que es otra pasada."""
    m = medir([], [alerta("05:00"), alerta("05:01"), alerta("05:03")])
    assert m["sin_record"] == 2
    assert medir([], [alerta("05:00"), alerta("05:02")])["sin_record"] == 1   # 120 s exactos: la misma


def test_fuera_de_radio_manda_sobre_rutina_y_llega_al_global():
    pas = {"rutina": {"VIIRS375": ["2026-12-01 05:50"]}, "fuera_radio": {"VIIRS375": ["2026-12-01 05:50"]}}
    m = medir([nuestro("05:50", 1.0)], [], pas)
    assert (m["fuera_radio"], m["fp"], m["global"]["fuera_radio"]) == (1, 0, 1)


def test_escena_que_no_se_pudo_medir_no_es_perdida():
    """La vía guarda con 0 MW la escena sin dato útil (motivo_vacio): no miramos. Igual que la auditoría semanal (S185)."""
    r = dict(nuestro("05:00", 0.0), diag_codigo_mirova={"motivo_vacio": "sin_dato"})
    m = medir([r], [alerta("05:00")])
    assert (m["fn"], m["sin_record"]) == (0, 1)


def test_el_panel_muestra_sin_record_y_dice_120_segundos():
    src = (RAIZ / "frontend" / "index.html").read_text(encoding="utf-8")
    assert 'm.sin_record ? m.sin_record + " más sin pasada nuestra medida"' in src   # S239: en palabras, y sólo si hay
    assert "tolerancia temporal ±60 min" not in src and "misma pasada (±2 min)" in src


def test_compute_metrics_vive_en_un_solo_archivo():
    con = [p.relative_to(RAIZ).as_posix() for p in (RAIZ / "frontend").rglob("*")
           if p.suffix in (".html", ".js") and "function computeMetrics" in p.read_text(encoding="utf-8")]
    assert con == ["frontend/index.html"], os.linesep.join(con)
