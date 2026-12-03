# -*- coding: utf-8 -*-
"""S211, R10FX-108 (acta de la ronda 10 de Codex, decisión 2): la frescura de la referencia se mide por volcán y sensor.

POR QUÉ. MIROVA anota una fila por cada pasada de cada volcán, haya o no anomalía (RUTINA). Si el scraper de Mirova-v1
deja de leer un solo volcán (por ejemplo, porque MIROVA le cambió el nombre en su tabla), las filas de los otros diez
siguen llegando y la fecha más reciente, global o por sensor, sigue fresca: las vigilancias y el semanal salían VERDE con
ese volcán sin referencia contra qué comparar. Codex lo reprodujo quitando todas las filas de Láscar (VERDE en la guardia
MODIS y en el semanal). Medido en la referencia viva el 2026-12-03 (D:\\vrp-trabajo\\temporales\\s211\\
huecos_desde_2025-06.txt): desde que existe el scraper ningún volcán y sensor pasó más de 2 días sin fila, así que la
misma regla de 7 días (`MAX_GT_STALE_DAYS`) aplicada por par no da falsas alarmas.

Cada prueba trae su control: el caso vecino, con todo al día, que no tiene que avisar.
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import scripts.auto_audit_weekly as aa  # noqa: E402
import scripts.vigilancia_guardia_modis as vg  # noqa: E402
import scripts.vigilancia_sombra as vs  # noqa: E402

HOY = "2026-11-20"


def _fila(vol, b, fecha, tipo="RUTINA"):
    return {"volcano": vol, "sensor_bucket": b, "fecha_utc": fecha, "vrp_mw": 0.0, "tipo": tipo, "source": "CONS"}


def _referencia_al_dia(sin=(), viejo=None):
    """Una fila RUTINA de ayer por cada volcán y sensor. `sin` quita pares; `viejo` deja pares con una fila de hace 20
    días (el volcán que el scraper dejó de leer)."""
    filas = []
    for v in aa.VOLS:
        for s in aa.SENSORS:
            if (v, s) in sin:
                continue
            fecha = "2026-10-31 06:00:00" if viejo and (v, s) in viejo else "2026-11-19 06:00:00"
            filas.append(_fila(v, s, fecha))
    return filas


# --- guardias (vigilancia_guardia_modis y, con sensor=, vigilancia_guardia_viirs) ---

def test_guardia_modis_avisa_si_un_volcan_quedo_sin_referencia_fresca():
    filas = _referencia_al_dia(viejo={("Villarrica", "MODIS")})
    av = vg.avisos_referencia_modis(filas, HOY)
    assert av and any("Villarrica" in a for a in av), av
    assert not any("Lascar" in a for a in av), "sólo el volcán detenido"


def test_guardia_modis_avisa_si_un_volcan_no_trae_ninguna_fila():
    filas = _referencia_al_dia(sin={("Lascar", "MODIS")})
    av = vg.avisos_referencia_modis(filas, HOY)
    assert av and any("Lascar" in a for a in av), av


def test_guardia_viirs_mide_su_propio_sensor_por_volcan():
    filas = _referencia_al_dia(sin={("Lascar", "VIIRS375")})
    assert any("Lascar" in a for a in vg.avisos_referencia_modis(filas, HOY, sensor="VIIRS375"))
    # control: el hueco de VIIRS 375 no ciega a la guardia de MODIS ni a la de VIIRS 750
    assert vg.avisos_referencia_modis(filas, HOY) == []
    assert vg.avisos_referencia_modis(filas, HOY, sensor="VIIRS750") == []


def test_guardia_control_todo_al_dia_no_avisa():
    filas = _referencia_al_dia()
    for s in aa.SENSORS:
        assert vg.avisos_referencia_modis(filas, HOY, sensor=s) == [], s


def test_guardia_sensor_entero_detenido_da_un_solo_aviso():
    """Si el sensor entero se detuvo, el aviso de sensor basta; once avisos por volcán sólo taparían el motivo."""
    filas = _referencia_al_dia(viejo={(v, "MODIS") for v in aa.VOLS})
    av = vg.avisos_referencia_modis(filas, HOY)
    assert len(av) == 1 and "MODIS" in av[0], av


# --- vigilancia de la sombra ---

def test_sombra_avisa_por_volcan_y_sensor():
    filas = _referencia_al_dia(viejo={("NevadosDeChillan", "VIIRS750")})
    assert vs.avisos_referencia(filas, HOY) == [], "la fecha global sigue fresca: el hueco que Codex encontró"
    av = vs.avisos_referencia_por_volcan(filas, HOY)
    assert av and any("NevadosDeChillan" in a and "VIIRS750" in a for a in av), av
    assert vs.avisos_referencia_por_volcan(_referencia_al_dia(), HOY) == []


def test_sombra_principal_suma_el_aviso_por_volcan():
    """El aviso tiene que llegar a la lista de la que sale VIGILANCIA_CIEGA, no sólo existir como función."""
    import inspect
    assert "avisos_referencia_por_volcan(filas, hoy)" in inspect.getsource(vs.evaluar)


# --- semanal ---

def _csv(tmp_path, filas):
    p = tmp_path / "cons.csv"
    with open(p, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["Fecha_Satelite_UTC", "Volcan", "Sensor", "VRP_MW", "Distancia_km",
                                           "Tipo_Registro", "Clasificacion Mirova", "Ultima_Actualizacion"])
        w.writeheader()
        for vol, sensor, fecha in filas:
            w.writerow({"Fecha_Satelite_UTC": fecha, "Volcan": vol, "Sensor": sensor, "VRP_MW": "0",
                        "Distancia_km": "0", "Tipo_Registro": "RUTINA", "Clasificacion Mirova": "",
                        "Ultima_Actualizacion": fecha})
    return p


SENSOR_CRUDO = {"MODIS": "MODIS", "VIIRS750": "VIIRS_750", "VIIRS375": "VIIRS"}


def test_semanal_lee_la_ultima_fecha_por_volcan_y_sensor(tmp_path):
    filas = [(v, SENSOR_CRUDO[s], "2026-11-19 06:00:00") for v in aa.VOLS for s in aa.SENSORS
             if (v, s) != ("Lascar", "MODIS")]
    filas.append(("Lascar", "MODIS", "2026-10-30 06:00:00"))
    por_par = aa._csv_ultimas_por_par(_csv(tmp_path, filas))
    assert por_par[("Lascar", "MODIS")] == "2026-10-30"
    assert por_par[("Villarrica", "VIIRS750")] == "2026-11-19"


def test_semanal_avisa_el_par_atrasado_y_no_el_resto():
    por_par = {(v, s): "2026-11-19" for v in aa.VOLS for s in aa.SENSORS}
    por_par[("Lascar", "MODIS")] = "2026-10-30"
    av = aa.avisos_referencia_por_par(por_par, gt_stale_dias=1)
    assert len(av) == 1 and "Lascar" in av[0] and "MODIS" in av[0], av
    # control: todo al día
    assert aa.avisos_referencia_por_par({k: "2026-11-19" for k in por_par}, gt_stale_dias=1) == []


def test_semanal_par_ausente_avisa():
    por_par = {(v, s): "2026-11-19" for v in aa.VOLS for s in aa.SENSORS if (v, s) != ("Copahue", "VIIRS375")}
    av = aa.avisos_referencia_por_par(por_par, gt_stale_dias=0)
    assert len(av) == 1 and "Copahue" in av[0], av


def test_semanal_la_edad_del_par_suma_el_atraso_global():
    """Edad del par = atraso global (hoy menos la fila más nueva) + rezago del par tras esa fila. Con el scraper 4 días
    atrasado (aún sin aviso global) y un par 4 días detrás del resto, el par lleva 8 días: avisa."""
    por_par = {(v, s): "2026-11-19" for v in aa.VOLS for s in aa.SENSORS}
    por_par[("Isluga", "VIIRS375")] = "2026-11-15"
    assert any("Isluga" in a for a in aa.avisos_referencia_por_par(por_par, gt_stale_dias=4))
    assert aa.avisos_referencia_por_par(por_par, gt_stale_dias=3) == [], "7 días justos no avisa (como el global)"


def test_semanal_lectura_fallida_avisa():
    assert aa.avisos_referencia_por_par(None, gt_stale_dias=0)
