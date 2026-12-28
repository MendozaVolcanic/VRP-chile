# -*- coding: utf-8 -*-
"""S245 (auditoría externa con Codex, ronda 19: B-15, B-08 y V19-B2-701).

POR QUÉ. El satélite mira 25 km alrededor del volcán, y a veces lo más caliente de la pasada está en un salar, un incendio
o una faena a kilómetros del cráter. El tablero principal marca esas pasadas en gris; el gráfico (c) del visor NHI las
dibujaba igual que el calor del cráter (Nevados de Chillán, 2025-02-28 02:05 UTC: 248 MW a 12,7 km). Y el mosaico decía
«Sin tomas» cuando hubo tomas sin píxeles NHI, o una pasada que no se pudo medir.

CÓMO. El guion que arma la serie se corre sobre records mínimos; el visor es el nhi.js real en Node (arnés de S235)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_lab_nhi_visor_no_mezcla_r18_s235 as V

VRP = ('const vrp = () => graficos["g-vrp"].data.datasets.filter((d) => d.label.startsWith("VRP Chile"))'
       '.map((d) => [d.label, d.data.map((p) => p.y), d.pointBackgroundColor || d.backgroundColor, d.borderColor]);')


def _visor(filas, prueba="return vrp();"):
    return V._node(VRP + f'series.b.vrp = {{ vrp_chile: {json.dumps(filas)} }}; await elegir("b"); {prueba}')


def test_la_serie_lleva_la_clase_publicada_y_no_la_calcula(tmp_path):
    from swir import laboratorio_nhi as lab
    d = tmp_path / "data" / "mirova_equivalent"; d.mkdir(parents=True)
    base = {"solar_zenith_deg": 120, "sensor": "MODIS_TERRA"}
    recs = [{**base, "datetime_utc": "2025-02-28 02:05", "vrp_mw": 248.0, "distance_class": "far", "final_hotspot_dist_km": 0.1},
            {**base, "datetime_utc": "2025-03-01 02:05", "vrp_mw": 3.0, "distance_class": "summit", "final_hotspot_dist_km": 12.7},
            {**base, "datetime_utc": "2025-03-02 02:05", "vrp_mw": 2.0},
            # La misma hora y el mismo valor con otra clase: ordenar no puede comparar un texto con un vacío.
            {**base, "datetime_utc": "2025-03-02 02:05", "vrp_mw": 2.0, "distance_class": "far"}]
    (d / "NevadosDeChillan.json").write_text(json.dumps({"records": recs}), encoding="utf-8")
    assert lab.vrp_vrp_chile("NevadosDeChillan", tmp_path) == [
        ["2025-02-28 02:05", 248.0, "MODIS_TERRA", "far"], ["2025-03-01 02:05", 3.0, "MODIS_TERRA", "summit"],
        ["2025-03-02 02:05", 2.0, "MODIS_TERRA", None], ["2025-03-02 02:05", 2.0, "MODIS_TERRA", "far"]]


def test_lo_lejano_va_aparte_en_gris_hueco_y_no_se_pierde_nada():
    r = _visor([["2026-12-05 05:00", 0.4, "VIIRS_SNPP", "summit"], ["2026-12-06 05:00", 248, "MODIS_TERRA", "far"], ["2026-12-07 05:00", 2, "MODIS_TERRA", "summit"]])
    assert r == [["VRP Chile, en el cráter (vía código MIROVA)", [0.4, 2], "#ff7a45", "#ff7a45"],
                 ["VRP Chile, fuera del cráter: no publicada", [248], "transparent", "#8a94a3"]]


def test_el_gris_y_el_rotulo_son_los_del_tablero_principal():
    index = (V.EXP.parent / "index.html").read_text(encoding="utf-8")
    assert 'const EVOL_GRIS = "#8a94a3";' in index and '"Fuera del cráter: no publicada"' in index


def test_una_serie_vieja_sin_la_clase_lo_dice_y_no_pasa_por_crater():
    r = _visor([["2026-12-05 05:00", 0.4, "VIIRS_SNPP"], ["2026-12-06 05:00", 5, "VIIRS_SNPP", None], ["2026-12-07 05:00", 3, "VIIRS_SNPP", "otra"]])
    assert r == [["VRP Chile, sin dato de si fue en el cráter", [0.4, 5, 3], "transparent", "#ff7a45"]]


def test_la_leyenda_muestra_la_forma_del_punto():
    # Lo de fuera del cráter y la tabla de MIROVA van en dos grises parecidos: con cuadrados de color no se distinguen.
    r = V._node('return [graficos["g-vrp"], graficos["g-pix"]].map((g) => g.options.plugins.legend.labels.usePointStyle);')
    assert r == [True, False]


def test_sin_puntos_lejanos_la_leyenda_no_los_nombra():
    r = _visor([["2026-12-05 05:00", 0.4, "VIIRS_SNPP", "summit"]])
    assert [x[0] for x in r] == ["VRP Chile, en el cráter (vía código MIROVA)"]


# ── Mosaico: cada mensaje dice lo que pasó ──
HUECO = 'series.b.tomas_fallidas = { "S2A_19HBA_20261115_0_L1C": { ultima_utc: "2026-11-15T20:00:00Z", error: "banda vacía" } };'
MES = 'els["sel-recortes"].value = "mes";'
SOLO = 'els["chk-solo-nhi"].checked = true;'
MOSAICO = 'await elegir("b"); return [els["mosaico"]._h.replace(/<[^>]*>/g, ""), fichas()];'


def test_uno_por_mes_muestra_el_mes_que_solo_tiene_pasadas_sin_medir():
    r = V._node(MES + HUECO + "series.b.tomas = [];" + MOSAICO)
    assert r[0] == "" and len(r[1]) == 1 and r[1][0].startswith("2026-11-15 · Sentinel-2A sin medición")
    r = V._node(MES + HUECO + MOSAICO)
    assert [f[:10] for f in r[1]] == ["2026-11-15", "2026-12-03"], "de la más antigua a la más nueva, como los demás meses"


def test_uno_por_mes_no_agrega_huecos_a_un_mes_con_toma():
    r = V._node(MES + HUECO.replace("20261115", "20261215") + MOSAICO)
    assert [f[:10] for f in r[1]] == ["2026-12-03"]


def test_solo_con_nhi_dice_que_hubo_tomas_sin_pixeles():
    cero = 'series.b.tomas = [toma("b1", "2026-12-03T14:00:00Z", 0, 0)'
    for modo in ("", MES):
        assert V._node(modo + SOLO + cero + "];" + MOSAICO) == ["La única toma leída en este período no tiene píxeles NHI.", []]
        assert V._node(modo + SOLO + cero + ', toma("b2", "2026-12-08T14:00:00Z", 0, 0)];' + MOSAICO)[0] == "Ninguna de las 2 tomas leídas en este período tiene píxeles NHI."


def test_solo_con_nhi_y_nada_medido_no_dice_sin_tomas():
    for modo in ("", MES):
        assert V._node(modo + SOLO + HUECO + "series.b.tomas = [];" + MOSAICO)[0] == "El satélite pasó, pero ninguna toma de este período se pudo medir."


def test_sin_tomas_se_dice_solo_si_no_hubo_ninguna_en_el_periodo():
    vieja = 'series.b.tomas = [toma("b1", "2025-01-03T14:00:00Z", 0, 0)]; els["sel-periodo"].value = "90";'
    for modo in ("", MES, SOLO):
        assert V._node(modo + vieja + MOSAICO)[0] == "Sin tomas en este período."
