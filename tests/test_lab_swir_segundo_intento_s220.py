# -*- coding: utf-8 -*-
"""Pruebas del evaluador del segundo intento de la zona A del laboratorio contra la capa SWIR (S220).

POR QUÉ. El evaluador se escribe antes de correr el laboratorio en la ventana del segundo intento. Para creerle hay que
mostrar con datos sintéticos de verdad conocida que:
  * el cargador ya no tiene el defecto del primer intento (R6FN-102 / R6FN-V201): con producción abriendo el día de
    MODIS y de VIIRS, las pasadas diurnas de producción NO quedan sin par frente a un laboratorio sólo de noche, y una
    pasada NOCTURNA sin par sí sigue rompiendo la cobertura (el chequeo no se apagó);
  * la vara pone CONFIRMADA, FALSA y SIN DATO donde dice el preregistro;
  * el veredicto puede dar CUMPLE, NO CUMPLE, SIN PODER, INVALIDO y VARA INSENSIBLE (A116), y su control nulo cae a
    nulo sobre datos sin nada que detectar (A110);
  * el archivo es el sellado (sha256 en el preregistro).
`EVALUAR_SWIR_PATH` apunta a la copia que se prueba (mutaciones); por defecto, la del repo.
"""
import hashlib
import importlib.util
import json
import os
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
CARPETA = ROOT / "experiments" / "_s220_lab_swir"
RUTA = Path(os.environ.get("EVALUAR_SWIR_PATH", str(CARPETA / "evaluar_swir.py")))


def _cargar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


V = _cargar(RUTA, "evaluar_swir_s220")
sys.path.insert(0, str(ROOT / "scripts"))
import auto_audit_weekly as AW  # noqa: E402
import banco_paridad as BP  # noqa: E402

VILLA = (-39.42, -71.93)


# ------------------------------------------------------------------------------------------------ sello
def test_sello_sha256_del_evaluador():
    pre = (CARPETA / "PREREGISTRO.md").read_text(encoding="utf-8")
    m = re.search(r"sha256 de `evaluar_swir.py`[^`]*`([0-9a-f]{64})`", pre)
    assert m, "el preregistro no declara el sha256 del evaluador"
    texto = RUTA.read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(texto).hexdigest() == m.group(1)


# ------------------------------------------------------------------------------------------------ 1. cargador
def _rec(sensor, t, vrp=0.0, lat=-39.4205, lon=-71.9398):
    return {"sensor": sensor, "datetime_utc": t, "vrp_mw": vrp, "final_hotspot_lat": lat, "final_hotspot_lon": lon,
            "sensor_zenith_deg": 10.0, "diag_codigo_mirova": {"motivo_vacio": None}}


def _escribir(dirp, vol, recs):
    dirp.mkdir(parents=True, exist_ok=True)
    (dirp / ("%s.json" % vol)).write_text(json.dumps({"records": recs}), encoding="utf-8")


def _nada_publica(casos):
    return [[None, None, None, None, False] for _ in casos]


@pytest.fixture
def produccion_con_dia_abierto(monkeypatch):
    """El estado de producción hoy: día de MODIS abierto desde el 2026-11-15 y de VIIRS desde el 2026-12-09. Con este
    estado el filtro del perfil activo (el del cargador sellado S194) deja pasar las pasadas diurnas de producción."""
    from pipeline import profile as P
    monkeypatch.setattr(P, "ENABLE_DAYTIME_MODIS", True, raising=False)
    monkeypatch.setattr(AW, "inicio_dia_modis", lambda directorio=None: datetime(2026, 11, 15, tzinfo=timezone.utc))
    monkeypatch.setattr(AW, "flag_viirs_diurno", lambda: True)
    monkeypatch.setattr(AW, "inicio_dia_viirs", lambda directorio=None: datetime(2026, 12, 9, tzinfo=timezone.utc))


DIA_MODIS = "2026-12-12 14:40"     # Aqua de día sobre Villarrica (elevación solar > 0)
DIA_VIIRS = "2026-12-12 18:10"     # VIIRS de día
NOCHE = "2026-12-12 05:48"         # VIIRS de noche


def test_el_defecto_del_cargador_sellado_existe(produccion_con_dia_abierto):
    """Caracteriza el defecto (R6FN-102): con el día de producción abierto, el filtro del cargador sellado NO descarta
    la pasada diurna de MODIS ni la de VIIRS, así que el laboratorio (sólo de noche) no puede tener su par."""
    for b, t in (("MODIS", DIA_MODIS), ("VIIRS375", DIA_VIIRS)):
        dt = datetime.strptime(t, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
        assert not BP.es_pasada_diurna_descartada(b, VILLA[0], VILLA[1], dt)


def test_es_nocturna_es_la_regla_del_almacen():
    from pipeline.store import _solar_elevation
    for t in (NOCHE, DIA_MODIS, DIA_VIIRS, "2026-12-12 23:50", "2026-12-12 09:30", "2026-12-12 10:30"):
        dt = datetime.strptime(t, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
        assert V.es_nocturna(VILLA[0], VILLA[1], dt) == (_solar_elevation(VILLA[0], VILLA[1], dt.replace(tzinfo=None))
                                                         <= 0)
    assert V.es_nocturna(VILLA[0], VILLA[1], datetime(2026, 12, 12, 5, 48, tzinfo=timezone.utc))
    assert not V.es_nocturna(VILLA[0], VILLA[1], datetime(2026, 12, 12, 14, 40, tzinfo=timezone.utc))


def _noches_de(tmp_path, recs_lab, recs_prod):
    coords = {"Villarrica": VILLA}
    rl, cl = V.leer_pasadas(tmp_path / "lab", "2026-12-01", "2026-12-31", ("Villarrica",), coords)
    rp, cp = V.leer_pasadas(tmp_path / "prod", "2026-12-01", "2026-12-31", ("Villarrica",), coords)
    return V.E.clasificar_noches(V.publicar(rl, cl, _nada_publica), V.publicar(rp, cp, _nada_publica)), rl, rp


def test_pasadas_diurnas_de_produccion_no_rompen_la_cobertura(tmp_path, produccion_con_dia_abierto):
    """EL ARREGLO. Producción trae la noche y dos pasadas de día; el laboratorio sólo la noche. La noche queda con
    cobertura igual y las diurnas no entran a ninguna de las dos series."""
    _escribir(tmp_path / "lab", "Villarrica", [_rec("VIIRS_NOAA20", NOCHE)])
    _escribir(tmp_path / "prod", "Villarrica", [_rec("VIIRS_NOAA20", NOCHE), _rec("MODIS_Aqua", DIA_MODIS),
                                                _rec("VIIRS_NOAA21", DIA_VIIRS)])
    noches, rl, rp = _noches_de(tmp_path, None, None)
    assert [r["sensor"] for r in rp] == ["VIIRS_NOAA20"]
    assert all(info["cobertura_igual"] for info in noches.values())
    assert noches[("Villarrica", "2026-12-12")]["clase"] == "N"


def test_una_pasada_nocturna_sin_par_sigue_rompiendo_la_cobertura(tmp_path, produccion_con_dia_abierto):
    _escribir(tmp_path / "lab", "Villarrica", [_rec("VIIRS_NOAA20", NOCHE)])
    _escribir(tmp_path / "prod", "Villarrica", [_rec("VIIRS_NOAA20", NOCHE), _rec("MODIS_Terra", "2026-12-12 03:10")])
    noches, _, _ = _noches_de(tmp_path, None, None)
    assert not noches[("Villarrica", "2026-12-12")]["cobertura_igual"]


def test_el_laboratorio_tambien_pasa_por_la_regla(tmp_path):
    """Simetría: una pasada diurna en el laboratorio (no debería existir) tampoco entra."""
    _escribir(tmp_path / "lab", "Villarrica", [_rec("VIIRS_NOAA20", NOCHE), _rec("MODIS_Aqua", DIA_MODIS)])
    _escribir(tmp_path / "prod", "Villarrica", [_rec("VIIRS_NOAA20", NOCHE)])
    noches, rl, _ = _noches_de(tmp_path, None, None)
    assert [r["sensor"] for r in rl] == ["VIIRS_NOAA20"]
    assert all(info["cobertura_igual"] for info in noches.values())


# ------------------------------------------------------------------------------------------------ vara
def _escena(fecha, calientes=(), limpia=True, centro=VILLA, semilado=5.0, error=None):
    return {"fecha": date.fromisoformat(fecha), "id": "E" + fecha + str(len(calientes)), "error": error,
            "limpia": limpia, "centro": centro, "semilado_km": semilado,
            "calientes": np.array(list(calientes), dtype=float).reshape(-1, 2)}


def test_juzgar_confirmada_falsa_sin_dato():
    r = 1.0
    cerca = (VILLA[0] + 0.5 / 111.32, VILLA[1])         # a 0,5 km
    lejos = (VILLA[0] + 2.5 / 111.32, VILLA[1])         # a 2,5 km
    assert V.juzgar(*VILLA, r, [_escena("2026-12-12", [cerca])])[0] == V.CONFIRMADA
    assert V.juzgar(*VILLA, r, [_escena("2026-12-12", [lejos])])[0] == V.FALSA
    # S220 g1: una escena sucia con calor, sola, no juzga (la unidad no es elegible); con una limpia de la misma fecha
    # que contiene el disco, el calor de la sucia sí confirma.
    assert V.juzgar(*VILLA, r, [_escena("2026-12-12", [cerca], limpia=False)])[0] == V.SIN_DATO
    assert V.juzgar(*VILLA, r, [_escena("2026-12-12", [cerca], limpia=False), _escena("2026-12-12", [])])[0] \
        == V.CONFIRMADA
    assert V.juzgar(*VILLA, r, [_escena("2026-12-12", [], limpia=False)])[0] == V.SIN_DATO
    borde = (VILLA[0] + 4.6 / 111.32, VILLA[1])          # el disco se sale de la caja de 5 km
    assert V.juzgar(*borde, r, [_escena("2026-12-12", [])])[0] == V.SIN_DATO
    assert V.juzgar(*VILLA, r, [_escena("2026-12-12", [cerca], error="x")])[0] == V.SIN_DATO
    assert not V.elegible(*borde, r, [_escena("2026-12-12", [])])
    assert V.elegible(*VILLA, r, [_escena("2026-12-12", [])])
    # K1: lo que cuenta la parada es lo mismo que juzga: una escena sucia no hace elegible
    assert not V.elegible(*VILLA, r, [_escena("2026-12-12", [cerca], limpia=False)])


def test_g1_q_nulo_de_una_unidad_juzgada_no_es_uno():
    """La unidad sobre escena sucia ya no entra a J (antes entraba con q = 1 e inflaba J y la proporción)."""
    rng = np.random.default_rng(0)
    sucia = [_escena("2026-12-12", [FUENTE], limpia=False)]
    assert V.juzgar(*FUENTE, 0.77, sucia)[0] == V.SIN_DATO
    u = {"vol": "Villarrica", "noche": "2026-12-12", "lat": FUENTE[0], "lon": FUENTE[1], "b": "VIIRS375", "zen": 0}
    assert V.q_nulo(u, 0.77, sucia, (VILLA[0], VILLA[1], 5.0), rng) is None
    limpia = [_escena("2026-12-12", [FUENTE])]
    assert V.q_nulo(u, 0.77, limpia, (VILLA[0], VILLA[1], 5.0), rng) < 0.2


def test_radio_crece_con_el_cenit_y_el_pixel():
    assert V.radio_juicio_km("VIIRS375", 0) < V.radio_juicio_km("VIIRS750", 0) < V.radio_juicio_km("MODIS", 0)
    assert V.radio_juicio_km("MODIS", 0) < V.radio_juicio_km("MODIS", 50)
    assert V.radio_juicio_km("VIIRS375", None) == V.radio_juicio_km("VIIRS375", 0)
    assert V.radio_juicio_km("VIIRS375", 0) == pytest.approx(0.5 + 0.375 * 2 ** 0.5 / 2)   # valores sellados, literales


def test_parear_escenas_orden_y_una_vez():
    esc = {"Villarrica": [_escena("2026-12-12"), _escena("2026-12-14")]}
    unis = [{"vol": "Villarrica", "noche": n} for n in ("2026-12-12", "2026-12-13", "2026-12-15", "2026-12-18")]
    p = V.parear_escenas(unis, esc)
    assert p[0][0]["fecha"] == date(2026, 12, 12)      # la misma fecha
    assert p[1][0]["fecha"] == date(2026, 12, 14)      # la anterior (12) ya usada: la siguiente
    assert 2 not in p                                   # 14 ya usada, 15 y 16 sin escena
    assert 3 not in p


def test_poisson_binomial():
    from math import comb
    q, n = 0.2, 10
    for k in range(n + 1):
        exacto = sum(comb(n, i) * q ** i * (1 - q) ** (n - i) for i in range(k, n + 1))
        assert V.p_poisson_binomial(k, [q] * n) == pytest.approx(exacto)
    assert V.p_poisson_binomial(1, [0.0] * 5) == 0.0
    assert V.p_poisson_binomial(0, [0.3, 0.7]) == pytest.approx(1.0)


# ------------------------------------------------------------------------------------------------ veredicto
INICIO = date(2026, 11, 27)
FUENTE = (VILLA[0] + 0.3 / 111.32, VILLA[1])           # una fuente de alta temperatura a 0,3 km del cráter
LEJOS = (VILLA[0] + 1.8 / 111.32, VILLA[1] + 1.2 / 85.0)


def _pas(pub, lat, lon, vrp=1.0, b="VIIRS375"):
    return {"pub": pub, "lat": lat, "lon": lon, "vrp": vrp, "b": b, "zen": 5.0, "dt": None, "invalida": False}


def armar(n_noches, clase_de, pos_s, pos_a=FUENTE, con_fuente=("NevadosDeChillan", "Villarrica"), cobertura=True,
          fuente_visible=True, clase_vol=None, pos_s_de=None, pos_a_de=None, visible_de=None):
    """Todos los volcanes con el mismo cráter sintético y una escena limpia por día. En los volcanes `con_fuente` el
    SWIR ve la fuente (si fuente_visible) en cada escena. clase_de(i) da la clase de la noche i (o clase_vol[v](i));
    pos_s_de(i) y pos_a_de(i), si se dan, la posición de la S y de la A de la noche i."""
    anc = {v: (VILLA[0], VILLA[1], 5.0) for v in V.VOLCANES_ZONA_A}
    noches, esc = {}, {}
    for v in V.VOLCANES_ZONA_A:
        esc[v] = []
        for i in range(n_noches):
            d = (INICIO + timedelta(days=i)).isoformat()
            vis = fuente_visible if visible_de is None else visible_de(i)
            cal = [FUENTE] if (v in con_fuente and vis) else []
            esc[v].append(_escena(d, cal))
            c = (clase_vol or {}).get(v, clase_de)(i)
            ps = pos_s_de(i) if pos_s_de else pos_s
            pa = pos_a_de(i) if pos_a_de else pos_a
            lab = _pas(c in ("S", "A"), *(ps if c == "S" else pa))
            prod = _pas(c == "A", *pa)
            noches[(v, d)] = {"clase": c, "cobertura_igual": cobertura or i % 5, "pares": [(lab, prod)]}
    return noches, esc, anc


def _clase_alterna(i):
    return ("S", "A", "N", "N")[i % 4]


def test_cumple_si_las_extras_caen_en_la_fuente():
    noches, esc, anc = armar(60, _clase_alterna, FUENTE)
    r = V.veredicto(noches, esc, anc, (INICIO + timedelta(days=59)).isoformat(), replicas_nulo=20)
    assert r["votan"] == ["NevadosDeChillan", "Villarrica"]
    assert r["veredicto"] == V.CUMPLE, r["motivos"]
    assert r["controles"]["C1_nulo"]["pasa"]


def test_no_cumple_si_las_extras_caen_lejos_de_la_fuente():
    noches, esc, anc = armar(60, _clase_alterna, LEJOS)
    r = V.veredicto(noches, esc, anc, (INICIO + timedelta(days=59)).isoformat(), replicas_nulo=20)
    assert r["veredicto"] == V.NO_CUMPLE, r["motivos"]
    assert r["conjunto"]["C"] == 0


def test_sin_poder_con_pocas_noches():
    noches, esc, anc = armar(12, _clase_alterna, FUENTE)
    r = V.veredicto(noches, esc, anc, (INICIO + timedelta(days=11)).isoformat(), replicas_nulo=20)
    assert r["veredicto"] == V.SIN_PODER, r["motivos"]


def test_vara_insensible_si_el_swir_no_ve_nada():
    noches, esc, anc = armar(60, _clase_alterna, FUENTE, fuente_visible=False)
    r = V.veredicto(noches, esc, anc, (INICIO + timedelta(days=59)).isoformat(), replicas_nulo=20)
    assert r["veredicto"] == V.VARA_INSENSIBLE
    assert r["votan"] == []


def test_vara_insensible_si_no_confirma_lo_que_publica_produccion():
    """El SWIR ve una fuente, pero lo que publica producción cae lejos de ella: la vara no ve lo que ve MIROVA."""
    noches, esc, anc = armar(60, _clase_alterna, FUENTE, pos_a=LEJOS)
    r = V.veredicto(noches, esc, anc, (INICIO + timedelta(days=59)).isoformat(), replicas_nulo=20)
    assert r["veredicto"] == V.VARA_INSENSIBLE


def test_invalido_si_la_cobertura_es_desigual():
    noches, esc, anc = armar(60, _clase_alterna, FUENTE, cobertura=False)
    r = V.veredicto(noches, esc, anc, (INICIO + timedelta(days=59)).isoformat(), replicas_nulo=20)
    assert r["veredicto"] == V.INVALIDO


def test_planchon_sin_fuente_queda_sin_dato():
    noches, esc, anc = armar(60, _clase_alterna, FUENTE)
    r = V.veredicto(noches, esc, anc, (INICIO + timedelta(days=59)).isoformat(), replicas_nulo=20)
    assert r["planchon_peteroa"]["voto"].startswith("SIN DATO")
    assert V.VOLCAN_APARTE not in r["votan"]


def test_planchon_con_fuente_vota_aparte_y_no_entra_al_conjunto():
    noches, esc, anc = armar(60, _clase_alterna, FUENTE, con_fuente=("NevadosDeChillan", "Villarrica",
                                                                       "PlanchonPeteroa"))
    r = V.veredicto(noches, esc, anc, (INICIO + timedelta(days=59)).isoformat(), replicas_nulo=20)
    assert r["planchon_peteroa"]["voto"] == "confirma"
    assert V.VOLCAN_APARTE not in r["votan"]


def test_nulo_cae_a_nulo_sin_nada_que_detectar():
    """A110: sólo noches N, la fuente visible en el SWIR; las unidades falsas sorteadas en la región nula no se separan
    de su propio nulo."""
    noches, esc, anc = armar(80, lambda i: "N", FUENTE)
    c1 = V.control_nulo(noches, esc, anc, ["NevadosDeChillan", "Villarrica"], replicas=60)
    assert c1["pasa"], c1
    assert c1["J_mediana"] > 50


def test_volcanes_con_fuente_es_ciego_al_laboratorio():
    _, esc, anc = armar(10, _clase_alterna, FUENTE)
    fuente, n = V.volcanes_con_fuente(esc, anc, INICIO.isoformat(), (INICIO + timedelta(days=9)).isoformat())
    assert sorted(fuente) == ["NevadosDeChillan", "Villarrica"]
    assert n["Lascar"] == 0 and n["Villarrica"] == 10


# ------------------------------------------------------------------------------------------------ unión de tandas
U = _cargar(CARPETA / "unir_s220.py", "unir_s220")


def _fuente(runs):
    """runs: {run: {(brazo, vol): [records]}}; lo que no está, falta."""
    return lambda run, br, v: runs.get(run, {}).get((br, v), [] if run in runs else None)


def test_union_limpia_y_sus_problemas():
    r1 = [{"sensor": "VIIRS_NOAA20", "datetime_utc": "2026-11-28 05:48", "vrp_mw": 0.0, "processed_utc": "a"}]
    r2 = [{"sensor": "VIIRS_NOAA20", "datetime_utc": "2026-12-09 05:30", "vrp_mw": 0.0}]
    base = {"1": {(br, "Villarrica"): r1 for br in U.BRAZOS}, "2": {(br, "Villarrica"): r2 for br in U.BRAZOS}}
    man = [{"run": "1", "ini": "2026-11-27", "fin": "2026-12-07"}, {"run": "2", "ini": "2026-12-08", "fin": "2026-12-21"}]
    sal, prob = U.unir(man, _fuente(base), lambda run: True)
    assert prob == []
    assert [r["datetime_utc"] for r in sal["_s196_lab_p250"]["Villarrica"]] == ["2026-11-28 05:48", "2026-12-09 05:30"]
    # hueco entre tandas
    _, prob = U.unir([man[0], {"run": "2", "ini": "2026-12-09", "fin": "2026-12-21"}], _fuente(base), lambda r: True)
    assert any("hueco o solape" in p for p in prob)
    # trabajos caídos o sin dato
    _, prob = U.unir(man, _fuente(base), lambda r: None if r == "2" else True)
    assert any("sin dato" in p for p in prob)
    # un brazo con una pasada de más
    malo = {k: dict(v) for k, v in base.items()}
    malo["1"] = dict(base["1"])
    malo["1"][("_s196_lab_p250", "Villarrica")] = r1 + [{"sensor": "MODIS_Aqua", "datetime_utc": "2026-11-29 06:00"}]
    _, prob = U.unir(man, _fuente(malo), lambda r: True)
    assert any("mismas pasadas" in p for p in prob)
    # record fuera de la ventana de su corrida
    fuera = {k: dict(v) for k, v in base.items()}
    fuera["2"] = {(br, "Villarrica"): r1 for br in U.BRAZOS}
    _, prob = U.unir(man, _fuente(fuera), lambda r: True)
    assert any("fuera de la ventana" in p for p in prob)


# ------------------------------------------------------------------------------------------------ S220 g2: reglas
FIN60 = (INICIO + timedelta(days=59)).isoformat()


def test_regla_2_sin_volcan_con_fuente_es_insensible():
    noches, esc, anc = armar(60, _clase_alterna, FUENTE, con_fuente=())
    r = V.veredicto(noches, esc, anc, FIN60, replicas_nulo=10)
    assert r["veredicto"] == V.VARA_INSENSIBLE and "ningún volcán primario con fuente" in r["motivos"][0]


def test_regla_3_caso_mixto_es_sin_poder():
    """Chillán con 3 unidades A (sin poder para la sensibilidad), Villarrica con muchas A lejos de la fuente
    (insensible): ninguno vota, pero uno todavía podría pasar: SIN PODER."""
    pocas_a = lambda i: "A" if i in (1, 5, 9) else ("S" if i % 4 == 0 else "N")   # noqa: E731
    noches, esc, anc = armar(60, _clase_alterna, FUENTE, clase_vol={"NevadosDeChillan": pocas_a})
    for (v, n), info in noches.items():           # en Villarrica lo que publica producción cae lejos de la fuente
        if v == "Villarrica" and info["clase"] == "A":
            info["pares"] = [(_pas(True, *LEJOS), _pas(True, *LEJOS))]
    r = V.veredicto(noches, esc, anc, FIN60, replicas_nulo=10)
    assert r["controles"]["C2_sensibilidad"]["NevadosDeChillan"]["estado"] == "sin poder"
    assert r["controles"]["C2_sensibilidad"]["Villarrica"]["estado"] == "insensible"
    assert r["veredicto"] == V.SIN_PODER


def test_regla_4_sensibilidad_bajo_la_mitad_es_insensible_aunque_se_separe_del_nulo():
    """Producción confirmada en 1 de cada 3 noches A: se separa del nulo, pero no llega a la mitad."""
    noches, esc, anc = armar(90, _clase_alterna, FUENTE, pos_a_de=lambda i: FUENTE if i % 12 == 1 else LEJOS)
    r = V.veredicto(noches, esc, anc, (INICIO + timedelta(days=89)).isoformat(), replicas_nulo=10)
    c2 = r["controles"]["C2_sensibilidad"]["Villarrica"]
    assert c2["prop"] < 0.5 and c2["p"] < V.ALFA
    assert r["veredicto"] == V.VARA_INSENSIBLE


def test_senal_parcial_si_se_confirma_menos_de_la_mitad():
    noches, esc, anc = armar(80, _clase_alterna, FUENTE, pos_s_de=lambda i: FUENTE if i % 12 == 0 else LEJOS)
    r = V.veredicto(noches, esc, anc, (INICIO + timedelta(days=79)).isoformat(), replicas_nulo=10)
    assert r["conjunto"]["prop"] < 0.5 and r["conjunto"]["p"] < V.ALFA
    assert r["veredicto"] == V.SENAL_PARCIAL


def test_sin_poder_con_siete_s_juzgadas_aunque_todas_confirmen():
    """J = 7 < J_MIN = 8 con todas confirmadas y la vara sensible: SIN PODER."""
    def clase(i):
        return "S" if i in (0, 4, 8) else ("A" if i % 4 == 1 else "N")
    noches, esc, anc = armar(60, clase, FUENTE, clase_vol={"Villarrica": lambda i: "S" if i in (0, 4, 8, 12) else
                                                             ("A" if i % 4 == 1 else "N")})
    r = V.veredicto(noches, esc, anc, FIN60, replicas_nulo=10)
    assert r["conjunto"]["J"] == 7 and r["conjunto"]["C"] == 7
    assert r["veredicto"] == V.SIN_PODER


def test_c3_falla_si_el_brazo_sin_zona_no_es_lo_publicado():
    t = datetime(2026, 12, 12, 5, 48, tzinfo=timezone.utc)
    pub = [{"vol": "Villarrica", "sensor": "VIIRS_NOAA20", "dt": t + timedelta(hours=k), "invalida": False, "pub": k < 5}
           for k in range(20)]
    igual = [dict(x) for x in pub]
    assert V.control_publicado(igual, pub)["pasa"]
    distinto = [dict(x, pub=not x["pub"]) if k < 3 else dict(x) for k, x in enumerate(pub)]
    assert not V.control_publicado(distinto, pub)["pasa"]          # 17 de 20 con el mismo estado: 0,85
    faltan = igual[:18]
    assert not V.control_publicado(faltan, pub)["pasa"]            # 18 de 20 con par: 0,90
    noches, esc, anc = armar(60, _clase_alterna, FUENTE)
    r = V.veredicto(noches, esc, anc, FIN60, prod=distinto, publicado=pub, replicas_nulo=10)
    assert r["veredicto"] == V.INVALIDO


def test_c1_atrapa_un_q_roto(monkeypatch):
    """Si el q estuviera mal calculado (aquí, siempre 0), el nulo en noches N lo delata y el veredicto es INVALIDO."""
    noches, esc, anc = armar(60, _clase_alterna, FUENTE)
    monkeypatch.setattr(V, "q_nulo", lambda *a, **k: 0.0)
    c1 = V.control_nulo(noches, esc, anc, ["NevadosDeChillan", "Villarrica"], replicas=20)
    assert not c1["pasa"]
    r = V.veredicto(noches, esc, anc, FIN60, replicas_nulo=20)
    assert r["veredicto"] == V.INVALIDO


def test_escena_limpia_por_validos_y_nube(tmp_path):
    def esc(val, nube):
        return {"fecha_utc": "2026-12-12T14:40:00Z", "id_escena": "x", "error": None,
                "calidad": {"pix_total": 100, "pix_validos": val, "frac_nube_caja": nube},
                "caja": {"centro_lat": VILLA[0], "centro_lon": VILLA[1], "semilado_km": 5},
                "piso_a": {"pixeles": []}}
    for v in V.VOLCANES_ZONA_A:
        (tmp_path / v).mkdir()
        (tmp_path / v / "escenas.json").write_text(json.dumps({"escenas": [esc(100, 0.05), esc(100, 0.5),
                                                                              esc(90, 0.0), esc(95, 0.10)]}),
                                                   encoding="utf-8")
    e = V.cargar_escenas(tmp_path, V.VOLCANES_ZONA_A)["Villarrica"]
    assert [x["limpia"] for x in e] == [True, False, False, True]


def test_fecha_limite_y_regla_de_parada():
    with pytest.raises(SystemExit):
        V.main(["evaluar", "--lab", "x", "--prod", "y", "--swir-commit", "z", "--fin", "2027-05-01", "--out", "o",
                "--publicado", "p"])
    assert not V.puede_analizar(9, "2027-04-29")
    assert V.puede_analizar(10, "2027-01-01")
    assert V.puede_analizar(0, "2027-04-30")


def test_evaluar_se_niega_antes_de_la_regla_de_parada(monkeypatch, tmp_path):
    """S220 g4: con 0 elegibles y fin antes de la fecha límite, `evaluar` sale sin juzgar nada."""
    anc = {v: (VILLA[0], VILLA[1], 5.0) for v in V.VOLCANES_ZONA_A}
    monkeypatch.setattr(V, "coords_volcanes", lambda: {v: VILLA for v in V.VOLCANES_ZONA_A})
    monkeypatch.setattr(V, "_cargar_noches", lambda *a, **k: ({}, []))
    monkeypatch.setattr(V, "cargar_escenas_commit", lambda sha, vols: {v: [] for v in vols})
    monkeypatch.setattr(V, "anclas", lambda: anc)
    llamado = []
    monkeypatch.setattr(V, "veredicto", lambda *a, **k: llamado.append(1) or {"veredicto": "x"})
    with pytest.raises(SystemExit) as e:
        V.main(["evaluar", "--lab", "x", "--prod", "y", "--swir-commit", "z", "--fin", "2026-12-20",
                "--out", str(tmp_path / "o.json"), "--publicado", "p"])
    assert "regla de parada" in str(e.value) and not llamado


# ------------------------------------------------------------------------------------------------ anexo A, vía rápida
R = _cargar(CARPETA / "via_rapida.py", "via_rapida_s220")


@pytest.mark.parametrize("caso", ["cumple", "lejos", "insensible", "pocas"])
def test_via_rapida_decide_igual_que_el_veredicto_sellado(caso):
    """El anexo reusa las piezas del evaluador sellado: con la ventana y los volcanes del veredicto, decide lo mismo."""
    n, pos, vis = {"cumple": (60, FUENTE, True), "lejos": (60, LEJOS, True), "insensible": (60, FUENTE, False),
                   "pocas": (12, FUENTE, True)}[caso]
    noches, esc, anc = armar(n, _clase_alterna, pos, fuente_visible=vis)
    fin = (INICIO + timedelta(days=n - 1)).isoformat()
    a = V.veredicto(noches, esc, anc, fin, replicas_nulo=10)["veredicto"]
    b = R.evaluar_ventana(noches, esc, anc, V.VENTANA_INICIO, fin, V.VOLCANES_PRIMARIOS, replicas_nulo=10)["veredicto"]
    assert a == b



# ------------------------------------------------------------------------------------------------ segunda verificación
def _s_visibles_cada(k):
    """La fuente se ve todos los días salvo en las noches S, donde se ve sólo cada k noches (i % k == 0)."""
    return lambda i: (i % 4 != 0) or (i % k == 0)


def test_j_min_cuenta_solo_unidades_informativas():
    """PRUEBA ROJA del cambio previo a la prospectiva: 20 S por volcán, sólo 3 en días con la fuente visible (q > 0),
    todas en la fuente. Antes: J 40, C 6, p chica, proporción 0,15: SEÑAL PARCIAL. Ahora: 6 informativas < 8: SIN PODER."""
    noches, esc, anc = armar(80, _clase_alterna, FUENTE, visible_de=_s_visibles_cada(32))
    r = V.veredicto(noches, esc, anc, (INICIO + timedelta(days=79)).isoformat(), replicas_nulo=10)
    assert r["conjunto"]["J"] == 40 and r["conjunto"]["J_inf"] == 6 and r["conjunto"]["C_inf"] == 6
    assert r["veredicto"] == V.SIN_PODER


def test_la_mitad_confirmada_se_cuenta_sobre_informativas():
    """5 de 20 S por volcán con la fuente visible, todas confirmadas: antes SEÑAL PARCIAL (5 de 20), ahora CUMPLE."""
    noches, esc, anc = armar(80, _clase_alterna, FUENTE, visible_de=_s_visibles_cada(16))
    r = V.veredicto(noches, esc, anc, (INICIO + timedelta(days=79)).isoformat(), replicas_nulo=10)
    assert r["conjunto"]["J_inf"] == 10 and r["conjunto"]["prop_inf"] == 1.0 and r["conjunto"]["prop"] == 0.25
    assert r["veredicto"] == V.CUMPLE


def test_nulo_temporal_ve_la_fuente_fija_y_no_la_ausente():
    noches, esc, anc = armar(60, _clase_alterna, FUENTE)
    nt = V.nulo_temporal(noches, esc, anc, ["Villarrica"])
    assert nt["J"] > 20 and nt["C"] == nt["J"]
    noches, esc, anc = armar(60, _clase_alterna, FUENTE, visible_de=lambda i: i % 4 < 2)   # invisible en las N (i % 4 = 2 y 3)
    nt = V.nulo_temporal(noches, esc, anc, ["Villarrica"])
    assert nt["J"] > 0 and nt["C"] == 0


def test_cargar_escenas_commit_lee_el_commit_pedido(tmp_path):
    import subprocess
    def git(*a):
        return subprocess.run(["git", *a], cwd=tmp_path, capture_output=True, text=True, check=True).stdout.strip()
    git("init", "-q")
    git("config", "user.email", "t@t")
    git("config", "user.name", "t")
    ruta = tmp_path / "data" / "swir" / "Villarrica"
    ruta.mkdir(parents=True)
    e = {"fecha_utc": "2026-12-12T14:40:00Z", "id_escena": "S2B_x", "error": None,
         "calidad": {"pix_total": 10, "pix_validos": 10, "frac_nube_caja": 0.0},
         "caja": {"centro_lat": VILLA[0], "centro_lon": VILLA[1], "semilado_km": 5}, "piso_a": {"pixeles": []}}
    shas = []
    for n in (1, 2):
        (ruta / "escenas.json").write_text(json.dumps({"escenas": [e] * n}), encoding="utf-8")
        git("add", "data/swir/Villarrica/escenas.json")
        git("commit", "-q", "-m", "c%d" % n)
        shas.append(git("rev-parse", "HEAD"))
    assert len(V.cargar_escenas_commit(shas[0], ("Villarrica",), repo=tmp_path)["Villarrica"]) == 1
    assert len(V.cargar_escenas_commit(shas[1], ("Villarrica",), repo=tmp_path)["Villarrica"]) == 2


# ------------------------------------------------------------------------------------------------ ramas de evaluar_ventana
DOS = ("NevadosDeChillan", "Villarrica")


def test_via_rapida_ventana_y_lectura_fijadas():
    assert (R.INICIO, R.FIN, R.VOLCANES) == ("2026-02-15", "2026-11-26", DOS)
    assert R.LECTURA[V.NO_CUMPLE].startswith("EVIDENCIA SECUNDARIA EN CONTRA")
    assert R.LECTURA[V.CUMPLE].startswith("EVIDENCIA SECUNDARIA A FAVOR")


def test_via_rapida_camino_real_uno_vota_otro_insensible():
    """El camino de la corrida: Chillán con producción lejos de la fuente (insensible), Villarrica sensible: vota sólo
    Villarrica."""
    noches, esc, anc = armar(60, _clase_alterna, FUENTE)
    for (v, n), info in noches.items():
        if v == "NevadosDeChillan" and info["clase"] == "A":
            info["pares"] = [(_pas(True, *LEJOS), _pas(True, *LEJOS))]
    r = R.evaluar_ventana(noches, esc, anc, V.VENTANA_INICIO, FIN60, DOS, replicas_nulo=10)
    assert r["controles"]["C2_sensibilidad"]["NevadosDeChillan"]["estado"] == "insensible"
    assert r["votan"] == ["Villarrica"] and r["veredicto"] == V.CUMPLE


def test_via_rapida_sensibilidad_sin_poder_con_pocas_a():
    pocas_a = lambda i: "A" if i in (1, 5, 9) else ("S" if i % 4 == 0 else "N")   # noqa: E731
    noches, esc, anc = armar(60, pocas_a, FUENTE)
    r = R.evaluar_ventana(noches, esc, anc, V.VENTANA_INICIO, FIN60, DOS, replicas_nulo=10)
    assert {v: c["estado"] for v, c in r["controles"]["C2_sensibilidad"].items()} == {v: "sin poder" for v in DOS}
    assert r["veredicto"] == V.SIN_PODER


def test_via_rapida_sin_fuente_en_la_ventana():
    """La fuente sólo se ve antes del inicio de la ventana: ningún candidato, vara insensible."""
    noches, esc, anc = armar(60, _clase_alterna, FUENTE)
    inicio = (INICIO + timedelta(days=61)).isoformat()
    r = R.evaluar_ventana(noches, esc, anc, inicio, (INICIO + timedelta(days=70)).isoformat(), DOS, replicas_nulo=10)
    assert r["escenas_con_fuente"] == {v: 0 for v in DOS} and r["veredicto"] == V.VARA_INSENSIBLE
