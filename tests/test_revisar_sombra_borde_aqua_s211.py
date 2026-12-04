# -*- coding: utf-8 -*-
"""S211 (issue #1187): una noche en que Aqua deja al volcán en el borde de la franja no es una corrida rota.

POR QUÉ. Terra dejó de observar el 2026-12-01 y MODIS quedó sólo con Aqua. En el extremo norte (18 a 22° S) las franjas
de Aqua de noches seguidas no se tocan: cada 5 a 8 días el volcán cae en el borde de la imagen, donde la vía descarta la
medición a propósito (171-01) y no deja record. Antes esa noche la cubría Terra. Medido en data/sombra_34 del 2026-11-04
al 2026-12-03 (D:\\vrp-trabajo\\temporales\\s211\\huecos_aqua.txt): 22 volcán-noches sin Aqua en 6 volcanes, TODAS sueltas
(racha máxima 1). La revisión mira 8 días, así que sin este arreglo siempre hay una en la ventana y el trabajo de
Parinacota y Guallatiri queda rojo para siempre.

La excusa es angosta: sólo MODIS, con un gránulo bajado y procesado sin error, y con las noches vecinas medidas. Cada
prueba de «verde» trae al lado el caso parecido que tiene que seguir rojo.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

from test_revisar_sombra_corrida_s169 import (CESE_SNPP, VOLCAN, _sin, cobertura, historial,  # noqa: E402
                                              juzgar as _juzgar, log_noche)


def juzgar(tmp_path, dia, registros, cob, aqua=1, **kw):
    """Como el de S169, con el log de una corrida real: `aqua` gránulos nocturnos de Aqua cada noche."""
    log = log_noche(*[(d, [("MODIS_AQUA", aqua, aqua)]) for d in range(3, dia + 1)])
    return _juzgar(tmp_path, dia, registros, log=log, cob=cob, **kw)


def _cob(dia, *sin_record, terra_viva=False, plataforma="MODIS_AQUA", tipo="sin_record"):
    """Cobertura de la corrida del día `dia` con Terra retirada y, por cada día de `sin_record`, la incidencia que deja
    scripts/run_pipeline.py cuando el procesador no devolvió record."""
    cob = cobertura(dia)
    if not terra_viva:
        cob["plataformas"]["MODIS_TERRA"] = {"con_granulos": 0, "sin_granulos": 0, "retirada": 8,
                                             "cese_desde": CESE_SNPP}
    for d in sin_record:
        cob["incidencias"].append({"tipo": tipo, "cuenta_estricto": False, "volcan": VOLCAN,
                                   "fecha": "2026-11-%02d" % d, "plataforma": plataforma,
                                   "motivo": "MYD021KM.hdf: el procesador no devolvió record"})
    return cob


def test_noche_suelta_en_el_borde_de_aqua_es_nota(tmp_path):
    rc, out = juzgar(tmp_path, 8, _sin(historial(3, 8), 8, "MODIS"), cob=_cob(8, 8))
    assert rc == 0, out
    assert "NOTA MODIS 2026-11-08" in out and "borde" in out, out


def test_noche_suelta_a_mitad_de_la_ventana_es_nota(tmp_path):
    rc, out = juzgar(tmp_path, 8, _sin(historial(3, 8), 5, "MODIS"), cob=_cob(8, 5))
    assert rc == 0, out


def test_control_sin_la_incidencia_sigue_rojo(tmp_path):
    rc, out = juzgar(tmp_path, 8, _sin(historial(3, 8), 8, "MODIS"), cob=_cob(8))
    assert rc != 0 and "MODIS 2026-11-08" in out, out


def test_la_incidencia_de_otro_dia_no_excusa(tmp_path):
    rc, out = juzgar(tmp_path, 8, _sin(historial(3, 8), 8, "MODIS"), cob=_cob(8, 7))
    assert rc != 0 and "MODIS 2026-11-08" in out, out


def test_dos_noches_seguidas_no_son_la_orbita(tmp_path):
    """Si la vía empezara a descartar todo, la segunda noche tiene que salir roja."""
    regs = _sin(_sin(historial(3, 8), 7, "MODIS"), 8, "MODIS")
    rc, out = juzgar(tmp_path, 8, regs, cob=_cob(8, 7, 8))
    assert rc != 0 and "MODIS 2026-11-07" in out and "MODIS 2026-11-08" in out, out


def test_sin_ninguna_noche_vecina_medida_no_excusa(tmp_path):
    rc, out = juzgar(tmp_path, 8, _sin(historial(8, 8), 8, "MODIS"), cob=_cob(8, 8), ini="2026-11-08")
    assert rc != 0 and "MODIS 2026-11-08" in out, out


def test_viirs_no_tiene_esta_excusa(tmp_path):
    """Dos satélites VIIRS con franja de 3.000 km: un volcán chileno no queda en el borde de los dos."""
    cob = _cob(8, 8, plataforma="VIIRS_NOAA20")
    cob["incidencias"].append(dict(cob["incidencias"][-1], plataforma="VIIRS_NOAA21"))
    rc, out = juzgar(tmp_path, 8, _sin(historial(3, 8), 8, "VIIRS375"), cob=cob)
    assert rc != 0 and "VIIRS375 2026-11-08" in out, out


def test_con_terra_viva_y_sin_prueba_sigue_rojo(tmp_path):
    rc, out = juzgar(tmp_path, 8, _sin(historial(3, 8), 8, "MODIS"), cob=_cob(8, 8, terra_viva=True))
    assert rc != 0 and "MODIS 2026-11-08" in out, out


def test_un_error_o_una_geolocalizacion_ausente_el_mismo_dia_no_se_excusa(tmp_path):
    for tipo in ("error_procesamiento", "sin_geolocalizacion"):
        cob = _cob(8, 8)
        cob["incidencias"].append(dict(cob["incidencias"][-1], tipo=tipo))
        rc, out = juzgar(tmp_path, 8, _sin(historial(3, 8), 8, "MODIS"), cob=cob)
        assert rc != 0 and "MODIS 2026-11-08" in out, (tipo, out)


def test_segunda_corrida_del_dia_que_no_escribe_nada_tambien_sale_verde(tmp_path):
    """S178: escribir 0 es normal si todo estaba escrito; la noche de borde tampoco quedaba por escribir."""
    regs = _sin(historial(3, 8), 8, "MODIS")
    rc, out = juzgar(tmp_path, 8, regs, cob=_cob(8, 8), inicio="2026-11-08T19:00:00Z")
    assert rc == 0, out
    rc, out = juzgar(tmp_path, 8, regs, cob=_cob(8), inicio="2026-11-08T19:00:00Z")
    assert rc != 0, out


# --- verificador S211 ---

def test_si_hubo_otra_pasada_esa_noche_no_se_excusa(tmp_path):
    """D1: Aqua pasó dos veces, una quedó en el borde y la buena no dejó record: eso es una pasada perdida (Huequi,
    2026-12-03, «kept 2 of 2» y un solo `sin_record`)."""
    regs = _sin(historial(3, 8), 8, "MODIS")
    rc, out = juzgar(tmp_path, 8, regs, cob=_cob(8, 8), aqua=2)
    assert rc != 0 and "FALLA" in out and "MODIS 2026-11-08: ningún record" in out, out
    rc, out = juzgar(tmp_path, 8, regs, cob=_cob(8, 8, 8), aqua=2)
    assert rc == 0, "control: las dos en el borde " + out


def test_una_descarga_modis_fallida_esa_noche_no_se_excusa(tmp_path):
    cob = _cob(8, 5)
    cob["fallas"].append({"volcan": VOLCAN, "fecha": "2026-11-05", "plataforma": "MODIS_AQUA", "etapa": "descarga",
                          "producto": "MODIS_AQUA_L1B", "motivo": "ReadTimeout"})
    rc, out = juzgar(tmp_path, 8, _sin(historial(3, 8), 5, "MODIS"), cob=cob)
    assert rc != 0 and "MODIS 2026-11-05: ningún record" in out, out


def test_dos_noches_seguidas_a_mitad_de_la_ventana_son_falla(tmp_path):
    """M7: cada una tiene una vecina medida y otra no; las dos vecinas tienen que estar."""
    regs = _sin(_sin(historial(3, 8), 5, "MODIS"), 6, "MODIS")
    rc, out = juzgar(tmp_path, 8, regs, cob=_cob(8, 5, 6))
    assert rc != 0 and "MODIS 2026-11-05: ningún record" in out and "MODIS 2026-11-06: ningún record" in out, out


def test_mas_noches_de_borde_que_la_orbita_son_falla(tmp_path):
    """D2: noche por medio (3 en la ventana) no es la órbita; dos sí caben."""
    regs = historial(3, 10)
    for d in (4, 6):
        regs = _sin(regs, d, "MODIS")
    rc, out = juzgar(tmp_path, 10, regs, cob=_cob(10, 4, 6))
    assert rc == 0, out
    rc, out = juzgar(tmp_path, 10, _sin(regs, 8, "MODIS"), cob=_cob(10, 4, 6, 8))
    assert rc != 0 and "MODIS 2026-11-08: ningún record" in out, out


def test_el_borde_de_modis_no_tapa_un_viirs_perdido_la_misma_noche(tmp_path):
    regs = _sin(_sin(historial(3, 8), 5, "MODIS"), 5, "VIIRS375")
    rc, out = juzgar(tmp_path, 8, regs, cob=_cob(8, 5))
    assert rc != 0 and "VIIRS375 2026-11-05: ningún record" in out, out
    assert "MODIS 2026-11-05: ningún record" not in out, out


def _sin_granulos(cob, dia):
    cob["incidencias"].append({"tipo": "sin_granulos", "cuenta_estricto": False, "volcan": VOLCAN,
                               "fecha": "2026-11-%02d" % dia, "plataforma": "MODIS_AQUA",
                               "motivo": "la búsqueda respondió sin gránulos"})
    return cob


def test_la_noche_vecina_puede_estar_probada_sin_pasada(tmp_path):
    """2026-12-04: a NASA le faltó Aqua de 07:30 a 09:20 UTC; la noche de borde del 3 quedaba roja (run 47367058690)."""
    regs = _sin(_sin(historial(3, 8), 7, "MODIS"), 8, "MODIS")
    rc, out = juzgar(tmp_path, 8, regs, cob=_sin_granulos(_cob(8, 7), 8))
    assert rc == 0 and "NOTA MODIS 2026-11-07" in out, out


def test_si_ninguna_vecina_esta_medida_no_se_excusa(tmp_path):
    """Borde entre dos noches sin pasada: puede ser un catálogo que dejó de listar Aqua."""
    regs = historial(3, 8)
    for d in (5, 6, 7):
        regs = _sin(regs, d, "MODIS")
    cob = _sin_granulos(_sin_granulos(_cob(8, 6), 5), 7)
    rc, out = juzgar(tmp_path, 8, regs, cob=cob)
    assert rc != 0 and "MODIS 2026-11-06: ningún record" in out, out


def test_la_primera_noche_de_la_ventana_usa_la_anterior_del_json(tmp_path):
    """Caería el 2026-12-10: la noche de borde queda primera, la siguiente no tuvo pasada y la anterior ya salió."""
    regs = _sin(_sin(historial(3, 11), 4, "MODIS"), 5, "MODIS")
    cob = _sin_granulos(_cob(11, 4), 5)
    rc, out = juzgar(tmp_path, 11, regs, cob=cob, ini="2026-11-04")
    assert rc == 0 and "NOTA MODIS 2026-11-04" in out, out
    rc, out = juzgar(tmp_path, 11, _sin(regs, 3, "MODIS"), cob=cob, ini="2026-11-04")
    assert rc != 0, "control: sin la anterior medida sigue rojo " + out


def test_una_vecina_sin_pasada_con_busqueda_fallida_no_cuenta(tmp_path):
    regs = _sin(_sin(historial(3, 8), 5, "MODIS"), 6, "MODIS")
    cob = _sin_granulos(_cob(8, 5), 6)
    cob["fallas"].append({"volcan": VOLCAN, "fecha": "2026-11-06", "plataforma": "MODIS_AQUA", "etapa": "busqueda",
                          "producto": "MODIS_AQUA_L1B", "motivo": "SEARCH_CMR_TIMEOUT"})
    rc, out = juzgar(tmp_path, 8, regs, cob=cob)
    assert rc != 0 and "MODIS 2026-11-05: ningún record" in out, out
