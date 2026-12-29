# -*- coding: utf-8 -*-
"""S237 (auditoría de Codex, ronda 18, R18-A-01 y R18-A-03; aprobado por Nicolás el 2026-12-24): el motivo de una pasada
sin record, «borde» u «otro».

POR QUÉ. Rotular «borde» una pérdida real la esconde para siempre, porque «borde» no avisa. La regla es una copia de la
que usa la vía para descartar un gránulo (A102); aquí se compara con la función real, en los dos sentidos, a cada lado de
los dos cortes (100 píxeles, 5 km). Todo lo que no se pueda comprobar tiene que salir «otro».
"""
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline import mirova_v750_codigo as via  # noqa: E402
from pipeline import profile  # noqa: E402
from scripts import borde_pasada as bp  # noqa: E402
from scripts import cobertura_publicada as cp  # noqa: E402

_spec = importlib.util.spec_from_file_location("run_pipeline_borde_s237", ROOT / "scripts" / "run_pipeline.py")
rp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rp)
fetch = rp.fetch

VOLCAN = next(v for v in yaml.safe_load((ROOT / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]
              if v["name"] == "Villarrica")
PLATAFORMA = {"MODIS": "MODIS_AQUA", "VIIRS375": "VIIRS_NOAA21", "VIIRS750": "VIIRS_NOAA21_750"}
KM_GRADO = 6371.0 * np.pi / 180


@pytest.fixture(autouse=True)
def _sin_reglas_s250(monkeypatch):
    """S250: producción lleva reglas nuevas; lo que se prueba es la geometría."""
    from test_v375_saturadas_al_techo_s217 import sin_reglas_s250
    sin_reglas_s250(monkeypatch)


@pytest.fixture(autouse=True)
def _via_encendida(monkeypatch):
    for f in ("ENABLE_MODIS_CODIGO_MIROVA", "ENABLE_V375_CODIGO_MIROVA", "ENABLE_V750_CODIGO_MIROVA"):
        monkeypatch.setattr(profile, f, True)
    fetch.limpiar_fallas()
    yield
    fetch.limpiar_fallas()


def _grilla(fam):
    c = via.FAMILIAS[fam]
    return via.grilla_del_volcan("Villarrica", paso_m=c["paso_m"], clave_roi=c["clave_roi"])


def _franja(fam, dist_km):
    """Una franja cuya orilla oeste queda a dist_km al este del centro de la grilla (negativo: lo cubre)."""
    g, paso = _grilla(fam), via.FAMILIAS[fam]["paso_m"] / 1000
    x, y = np.arange(dist_km, dist_km + 60, paso), np.arange(-130, 130.01, paso)   # y pasa por 0: la fila del centro
    y = (y - y[np.abs(y).argmin()])[:len(y) // bp.LINEAS_BARRIDO[fam] * bp.LINEAS_BARRIDO[fam]]
    lon = g["centro_lon"] + x / (KM_GRADO * np.cos(np.radians(g["centro_lat"])))
    return tuple(np.meshgrid(lon, g["centro_lat"] + y / KM_GRADO))[::-1]


def _contados(fam, n, km=20):
    """Un píxel sobre el centro, n - 1 a unos `km` y el resto lejos: sólo cambia cuántos hay a menos de 45 km."""
    g = _grilla(fam)
    lat, lon = np.full((20, 20), g["centro_lat"] + 1.5), np.full((20, 20), g["centro_lon"])
    ang = np.linspace(0, 2 * np.pi, n - 1, endpoint=False)
    lat.flat[0] = g["centro_lat"]
    lat.flat[1:n] = g["centro_lat"] + km / KM_GRADO * np.sin(ang)
    lon.flat[1:n] = g["centro_lon"] + km / (KM_GRADO * np.cos(np.radians(g["centro_lat"]))) * np.cos(ang)
    return lat, lon


def _la_via_descarta(fam, lat, lon):
    """La función real, con radiancia válida en todos los píxeles."""
    r = np.random.default_rng(1)
    rad = {b: r.normal(v, v * 0.01, lat.shape) for b, v in zip(via.FAMILIAS[fam]["bandas"], (0.3, 8.0))}
    ang = {k: np.full(lat.shape, v) for k, v in (("sensor_zenith", 30.0), ("sensor_azimuth", 10.0),
                                               ("solar_zenith", 130.0), ("solar_azimuth", 200.0))}
    return via.calcular_vrp_granulo(rad, lat, lon, ang, "Villarrica", VOLCAN["vent_lat"], VOLCAN["vent_lon"], 5.0,
                                    PLATAFORMA[fam], familia=fam) is None


def _motivo(monkeypatch, fam, lat, lon, **k):
    monkeypatch.setattr(bp, "_posiciones", lambda f, ruta: (lat, lon))
    monkeypatch.setattr(bp, "_misma_forma_modis", lambda l1b, la: k.get("calza", True))
    return bp.motivo(k.get("volcan", VOLCAN), PLATAFORMA[fam], Path("x.nc"), Path("g.nc"))


CASOS = [(f, "franja", d, b) for f, d, b in (
    ("MODIS", -10, False), ("MODIS", 4.9, False), ("MODIS", 5.1, True), ("MODIS", 60, True),
    ("VIIRS375", -10, False), ("VIIRS375", 4.9, False), ("VIIRS375", 5.1, True), ("VIIRS375", 60, True),
    ("VIIRS750", -10, False), ("VIIRS750", 5.1, False), ("VIIRS750", 30, False), ("VIIRS750", 60, True))] + [
    (f, "contados", n, n < 100) for f in PLATAFORMA for n in (99, 100)] + [(f, "a 44,9 km", 100, False) for f in PLATAFORMA]


@pytest.mark.parametrize("fam,forma,x,borde", CASOS)
def test_dice_borde_donde_la_via_devuelve_nada_y_solo_ahi(monkeypatch, fam, forma, x, borde):
    lat, lon = _franja(fam, x) if forma == "franja" else _contados(fam, x, 44.9 if "44" in forma else 20)
    assert _la_via_descarta(fam, lat, lon) is borde, "la prueba no reproduce el caso"
    assert bp.no_cubre(lat, lon, _grilla(fam), fam) is borde
    if forma == "franja":                                 # las otras formas no son una franja: sólo cuentan píxeles
        assert _motivo(monkeypatch, fam, lat, lon) == ("borde" if borde else "otro")


def _corrida(fam, costado_km, largo_km, giro=0.0, volteada=False):
    """Una franja con su orilla a costado_km y su última línea a largo_km antes del volcán, girada como la órbita."""
    g, paso = _grilla(fam), via.FAMILIAS[fam]["paso_m"] / 1000
    x, y = np.meshgrid(np.arange(costado_km, costado_km + 35, paso), largo_km + paso * np.arange(20 * bp.LINEAS_BARRIDO[fam]))
    c, s = np.cos(np.radians(giro)), np.sin(np.radians(giro))
    lat = g["centro_lat"] + (s * x + c * y) / KM_GRADO
    lon = g["centro_lon"] + (c * x - s * y) / (KM_GRADO * np.cos(np.radians(g["centro_lat"])))
    return (lat[::-1, ::-1], lon[::-1, ::-1]) if volteada else (lat, lon)


@pytest.mark.parametrize("volteada", [False, True])
@pytest.mark.parametrize("giro", [0.0, 13.0, -13.0])
@pytest.mark.parametrize("fam", list(PLATAFORMA))
@pytest.mark.parametrize("costado,largo,esperado", [
    (50, -130, "borde"),          # de lado
    (50, 20, "otro"),            # más allá de la esquina: no están los barridos que pasan a su altura
    (-30, 50, "otro"),           # justo delante: el archivo pudo llegar cortado y la siguiente línea lo cubriría
    (2, 50, "otro")])            # en la orilla, pero dentro de lo que la vía mide
def test_un_archivo_cortado_antes_del_volcan_no_es_borde(monkeypatch, fam, giro, volteada, costado, largo, esperado):
    """Verificador de #1441: un gránulo trunco no trae huecos; le faltan líneas. «Borde» es sólo pasar de lado."""
    lat, lon = _corrida(fam, costado, largo, giro, volteada)
    assert _la_via_descarta(fam, lat, lon) is True
    assert _motivo(monkeypatch, fam, lat, lon) == esperado


# ── la misma pregunta con una órbita simulada: inclinación, giro de la Tierra, solape de barridos ──────────────────

def _orbita(lat0, sube, k0, relieve_km=0.0):
    """Franja MODIS de 5 minutos (203 barridos) cuyo barrido k0 pasa por la latitud lat0. Órbita circular a 705 km,
    inclinación 98,2 grados, barrido de 55 grados. Con relieve, un terreno ondulado de 0 a relieve_km corre cada píxel hacia
    el nadir, como en la geolocalización de NASA. Devuelve lat, lon y una función con el punto a `km` fuera de la orilla."""
    R, h, inc, per, ts, giro = 6371.0, 705.0, np.radians(98.2), 5933.0, 1.477, 7.2921e-5
    u = np.arcsin(np.sin(np.radians(lat0)) / np.sin(inc))
    u0 = (u if sube else np.pi - u) - 2 * np.pi * k0 * ts / per
    th = np.radians(np.linspace(-55, 55, 1354))[np.r_[0:100, 677, 1254:1354]]     # las dos orillas y el centro: basta y es rápido
    al = np.arcsin((R + h) / R * np.sin(th)) - th
    alcance = np.sqrt(R ** 2 + (R + h) ** 2 - 2 * R * (R + h) * np.cos(al))

    def suelo(k, al, off):
        t = np.asarray(k, float) * ts
        a = (u0 + 2 * np.pi * t / per)[..., None]
        r = np.concatenate([np.cos(a), np.sin(a) * np.cos(inc), np.sin(a) * np.sin(inc)], -1)
        v = np.concatenate([-np.sin(a), np.cos(a) * np.cos(inc), np.cos(a) * np.sin(inc)], -1)
        p = r * np.cos(al)[..., None] + np.cross(r, v) * np.sin(al)[..., None]
        p = p * np.cos(off)[..., None] + v * np.sin(off)[..., None]
        lon = np.degrees(np.arctan2(p[..., 1], p[..., 0]) - giro * t)
        return np.degrees(np.arcsin(p[..., 2])), (lon + 180) % 360 - 180
    k, d, c = np.meshgrid(np.arange(203), np.arange(10), np.arange(201), indexing="ij")
    lat, lon = suelo(k, al[c], (d - 4.5) * (alcance / h)[c] / R)
    for _ in range(3 if relieve_km else 0):
        alto = relieve_km / 2 * (1 + np.sin(2 * np.pi * lat * 111 / 200 + 3.2))
        lat, lon = suelo(k, al[c] - np.tan(th + al)[c] * alto / R, (d - 4.5) * (alcance / h)[c] / R)
    return lat.reshape(2030, 201), lon.reshape(2030, 201), lambda lado, km: tuple(
        float(z) for z in suelo(np.float64(k0), np.float64(lado * (al[-1] + km / R)), np.float64(0.0)))


@pytest.mark.parametrize("relieve", [0.0, 5.0])
@pytest.mark.parametrize("lat0,sube", [(-18, True), (-23, False), (-39, True), (-39, False), (-52, True), (-52, False)])
def test_en_una_orbita_simulada_ningun_archivo_cortado_sale_borde(lat0, sube, relieve):
    """Verificador de #1441: el volcán a 3 km de la orilla, dentro, y el archivo que empieza 120 km después daba «borde»; con
    relieve, la orilla se corre varios km y trazarla tampoco servía."""
    lat, lon, punto = _orbita(lat0, sube, 100, relieve)
    n_cortes = 0
    for lado in (-1, 1):
        for km in (-22, -16, -12, -9, -6, -3, -1, 1, 3, 4.5, 7, 15, 35):
            g = dict(zip(("centro_lat", "centro_lon"), punto(lado, km)))
            if bp.no_cubre(lat, lon, g, "MODIS"):
                assert (km > 4 or relieve) and bp.paso_de_lado(lat, lon, g, "MODIS"), (lado, km)
                continue
            assert km < 7
            for falta in (6, 12):
                fin, ini = (100 - falta) * 10, (100 + falta) * 10
                for q in (slice(0, fin), slice(ini, None), np.r_[0:fin, ini:2030], slice(ini + 5, 2025)):   # al final, al principio, en medio
                    if bp.no_cubre(lat[q], lon[q], g, "MODIS"):
                        n_cortes += 1
                        assert not bp.paso_de_lado(lat[q], lon[q], g, "MODIS"), (lado, km, falta)
    assert n_cortes > 50


@pytest.mark.parametrize("fam,margen", [("MODIS", 2), ("VIIRS375", 2), ("VIIRS750", 5)])
def test_hacen_falta_los_barridos_vecinos_al_volcan(fam, margen):
    lat, lon = _corrida(fam, 60, -130)
    s, g = bp.LINEAS_BARRIDO[fam], _grilla(fam)
    k = next(k for k in range(len(lat) // s) if lat[k * s + s // 2, 0] > g["centro_lat"])     # el primero que lo pasó
    entero = lambda a, b: bp.paso_de_lado(lat[a * s:b * s], lon[a * s:b * s], g, fam)
    assert entero(k - 1 - margen, k + 1 + margen) is True
    assert entero(k - margen, k + 1 + margen) is False and entero(k - 1 - margen, k + margen) is False
    assert bp.paso_de_lado(lat[1:], lon[1:], g, fam) is False                     # cortado en medio de un barrido


@pytest.mark.parametrize("filas,esperado", [(2030, True), (2020, False)])
def test_la_forma_del_modis_se_compara_con_su_l1b(monkeypatch, filas, esperado):
    import types
    class SD:
        def __init__(self, *a): pass
        def select(self, n): return types.SimpleNamespace(info=lambda: (n, 3, [16, 2030, 1354], 0, 0))
        def end(self): pass
    monkeypatch.setitem(sys.modules, "pyhdf", types.ModuleType("pyhdf"))
    monkeypatch.setitem(sys.modules, "pyhdf.SD", types.SimpleNamespace(SD=SD, SDC=types.SimpleNamespace(READ=1)))
    assert bp._misma_forma_modis(Path("x.hdf"), np.empty((filas, 1354))) is esperado


# ── ante la duda, «otro»: el control es siempre una franja que sin la duda daría «borde» ────────────────────────────

@pytest.mark.parametrize("fam", list(PLATAFORMA))
def test_un_solo_pixel_sin_posicion_impide_decir_borde(monkeypatch, fam):
    lat, lon = _franja(fam, 60)
    assert _motivo(monkeypatch, fam, lat, lon) == "borde"
    lat = lat.copy(); lat[3, 3] = np.nan
    assert _la_via_descarta(fam, lat, lon) is True
    assert _motivo(monkeypatch, fam, lat, lon) == "otro"


def test_el_hueco_sobre_el_volcan_no_es_borde(monkeypatch):
    """La vía también devuelve «nada» si los barridos que cruzan el volcán llegan sin posición. Eso es una pérdida."""
    lat, lon = _franja("VIIRS375", -10)
    lat = lat.copy(); g = _grilla("VIIRS375")
    lat[via._haversine(lat, lon, g["centro_lat"], g["centro_lon"]) < 6] = np.nan
    assert _la_via_descarta("VIIRS375", lat, lon) is True
    assert _motivo(monkeypatch, "VIIRS375", lat, lon) == "otro"


def test_dudas_que_salen_otro(monkeypatch):
    lejos = _franja("MODIS", 60)
    assert _motivo(monkeypatch, "MODIS", *lejos) == "borde"
    assert _motivo(monkeypatch, "MODIS", *lejos, calza=False) == "otro"                       # siguió K
    assert _motivo(monkeypatch, "MODIS", *lejos, volcan={"lat": 0.0, "lon": 0.0}) == "otro"   # sin grilla
    assert _motivo(monkeypatch, "MODIS", np.empty((0, 0)), np.empty((0, 0))) == "otro"
    monkeypatch.undo()
    monkeypatch.setattr(profile, "ENABLE_MODIS_CODIGO_MIROVA", True)
    monkeypatch.setattr(via, "leer_geo_mxd03", lambda r: (*lejos, {}))
    monkeypatch.setattr(bp, "_misma_forma_modis", lambda l1b, la: True)
    assert bp.motivo(VOLCAN, "MODIS_AQUA", Path("x.hdf"), Path("g.hdf")) == "borde"
    monkeypatch.setattr(via, "leer_geo_mxd03", lambda r: (_ for _ in ()).throw(OSError("truncado")))
    assert bp.motivo(VOLCAN, "MODIS_AQUA", Path("x.hdf"), Path("g.hdf")) == "otro"


@pytest.mark.parametrize("fam,flag", [("MODIS", "ENABLE_MODIS_CODIGO_MIROVA"), ("VIIRS375", "ENABLE_V375_CODIGO_MIROVA"),
                                      ("VIIRS750", "ENABLE_V750_CODIGO_MIROVA")])
def test_con_la_via_apagada_es_otro(monkeypatch, fam, flag):
    monkeypatch.setattr(profile, flag, False)
    assert _motivo(monkeypatch, fam, *_franja(fam, 60)) == "otro"


@pytest.mark.parametrize("dist,esperado", [(60, "borde"), (-10, "otro")])
def test_lee_un_archivo_de_geolocalizacion_real(tmp_path, dist, esperado):
    h5py = pytest.importorskip("h5py")
    lat, lon = _franja("VIIRS375", dist)
    with h5py.File(tmp_path / "g.nc", "w") as f:
        f["geolocation_data/latitude"], f["geolocation_data/longitude"] = lat.astype("f4"), lon.astype("f4")
    assert bp.motivo(VOLCAN, "VIIRS_NOAA21", Path("x.nc"), tmp_path / "g.nc") == esperado
    with h5py.File(tmp_path / "g.nc", "a") as f:                 # con relleno: igual que la vía, y ya no se sabe
        f["geolocation_data/latitude"][2, 2] = f["geolocation_data/longitude"][2, 2] = -999.9
    aqui, en_la_via = bp._posiciones("VIIRS375", tmp_path / "g.nc"), via.leer_geo_l1b(tmp_path / "g.nc")[:2]
    assert all(np.isnan(a[2, 2]) and np.array_equal(a.astype("f8"), b, equal_nan=True) for a, b in zip(aqui, en_la_via))
    assert bp.motivo(VOLCAN, "VIIRS_NOAA21", Path("x.nc"), tmp_path / "g.nc") == "otro"
    (tmp_path / "roto.nc").write_bytes(b"no es hdf5")
    assert bp.motivo(VOLCAN, "VIIRS_NOAA21", Path("x.nc"), tmp_path / "roto.nc") == "otro"


# ── la corrida lo anota, en los tres sensores ───────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("plat,l1b,geo,proc", [
    ("MODIS_AQUA", "MYD021KM.A2026352.0800.061.hdf", "MYD03.A2026352.0800.061.hdf", "process_modis"),
    ("VIIRS_NOAA21", "VJ202IMG.A2026352.0800.021.nc", "VJ203IMG.A2026352.0800.021.nc", "process_viirs"),
    ("VIIRS_NOAA21_750", "VJ202MOD.A2026352.0800.021.nc", "VJ203MOD.A2026352.0800.021.nc", "process_viirs_mod")])
def test_la_corrida_anota_el_motivo_con_su_geolocalizacion(monkeypatch, tmp_path, plat, l1b, geo, proc):
    rutas = [tmp_path / l1b, tmp_path / geo]
    for r in rutas:
        r.write_bytes(b"x")
    monkeypatch.setattr(fetch, "fetch_for_volcano", lambda *a, **k: {plat: list(rutas)})
    monkeypatch.setattr(getattr(rp, proc), "calculate_vrp", lambda *a, **k: None)
    monkeypatch.setattr(rp, "TMP_DIR", tmp_path / "tmp")
    vistos = []
    monkeypatch.setattr(bp, "motivo", lambda v, p, a, g, vecinos=None: vistos.append((v["name"], p, a.name, g.name)) or "borde")
    rp.process_date(VOLCAN, datetime(2026, 12, 18))
    i, = [x for x in fetch.incidencias_de_cobertura() if x["tipo"] == "sin_record"]
    assert vistos == [("Villarrica", plat, l1b, geo)]
    assert (i["geometria"], i["pasada"]) == ("borde", "2026-12-18 08:00")


# ── lo que se publica ───────────────────────────────────────────────────────────────────────────────────────────────

AHORA = datetime(2026, 12, 25, 15, 0, tzinfo=timezone.utc)
D, P, M = "2026-12-18", "VIIRS_NOAA21", "2026-12-18 08:00"


def _cob(utc, geometria=None, falla=False, etapa="descarga"):
    inc = [{"tipo": "sin_record", "volcan": "V", "fecha": D, "plataforma": P, "pasada": M,
            **({"geometria": geometria} if geometria != "sin_dato" else {})}] if geometria else []
    return {"busquedas": [{"volcan": "V", "fecha": D, "plataforma": P, "ok": True, "utc": utc, "ofrecidas": [M]}],
            "fallas": [{"volcan": "V", "fecha": D, "plataforma": P, "etapa": etapa, "pasada": M}] if falla else [],
            "incidencias": inc}


def _act(e, c):
    return cp.actualizar(e, c, "V", AHORA, records=[])


def _motivos(e):
    return [(x["minuto"], x["motivo"], x["desde_utc"]) for x in e["sin_record"]]


T1, T2, T3 = "2026-12-19T04:00:00Z", "2026-12-20T04:00:00Z", "2026-12-25T14:00:00Z"


@pytest.mark.parametrize("g,m", [("borde", "borde"), ("otro", "otro"), ("sin_dato", "otro")])
def test_el_motivo_se_publica_y_sin_geometria_es_otro(g, m):
    assert _motivos(_act(None, _cob(T1, g))) == [(M, m, T1)]


def test_una_pasada_de_borde_que_despues_no_se_puede_bajar_no_vuelve_a_no_medidas():
    """Las nueve de diciembre de 2026: descartadas el primer día, falló la descarga una semana después."""
    e = _act(None, _cob(T1, "borde"))
    f = _act(e, _cob(T3, falla=True))
    assert f["no_medidas"] == [] and _motivos(f) == [(M, "borde", T1)] and f["dias_cerrados"] == {D: [P]}
    g = _act(_act(None, _cob(T1, "otro")), _cob(T3, falla=True))       # control: si no era de borde, sí
    assert [p["minuto"] for p in g["no_medidas"][0]["pasadas"]] == [M] and g["no_medidas"][0]["desde_utc"] == T1


@pytest.mark.parametrize("orden", [("borde", "otro"), ("otro", "borde")])
def test_si_dos_archivos_de_la_misma_pasada_no_coinciden_manda_la_duda(orden):
    """NASA entrega la misma pasada en dos archivos (el rápido y el definitivo): 10 de las 34 del NRT del 2026-12-25."""
    c = _cob(T1, orden[0])
    c["incidencias"] += _cob(T1, orden[1])["incidencias"]
    assert _motivos(_act(None, c)) == [(M, "otro", T1)]
    c["incidencias"] = _cob(T1, "borde")["incidencias"] * 2
    assert _motivos(_act(None, c)) == [(M, "borde", T1)]


def test_una_sin_juicio_recibe_su_motivo_al_volver_a_leerse():
    e = {"sin_record": [{"minuto": M, "plataforma": P, "motivo": "sin_juicio", "desde_utc": T1}]}
    assert _motivos(_act(e, _cob(T2, "borde"))) == [(M, "borde", T1)]
    assert _motivos(_act(e, _cob(T2, "otro"))) == [(M, "otro", T1)]


def test_la_pendiente_que_resulta_de_borde_sale_de_no_medidas():
    e = _act(_act(None, _cob(T1, falla=True)), _cob(T2, "borde"))
    assert e["no_medidas"] == [] and _motivos(e) == [(M, "borde", T1)]


def test_la_geometria_nueva_manda_y_lo_no_explicado_no_borra_el_borde():
    e = _act(None, _cob(T1, "borde"))
    assert _motivos(_act(e, _cob(T2, "otro"))) == [(M, "otro", T1)]
    assert _motivos(_act(e, _cob(T2))) == [(M, "borde", T1)]
    assert _motivos(_act(_act(None, _cob(T1)), _cob(T2, "borde"))) == [(M, "borde", T1)]


def test_un_corte_cuya_unica_falla_es_de_borde_no_da_el_dia_por_medido():
    """Una corrida cortada publica `ofrecidas` vacía (run_pipeline._cobertura_de_un_corte, cobertura_sombra_34.solo_deudas):
    no midió el día. Al dejar fuera la falla de borde no puede quedar como un día limpio."""
    e = {"no_medidas": [], "dias_cerrados": {},
         "sin_record": [{"minuto": M, "plataforma": P, "motivo": "borde", "desde_utc": T1}]}
    corte = _cob(T3, falla=True)
    corte["busquedas"][0]["ofrecidas"] = []
    f = _act(e, corte)
    assert f["dias_cerrados"] == {} and f["no_medidas"] == [] and _motivos(f) == [(M, "borde", T1)]
