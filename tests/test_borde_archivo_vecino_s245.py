# -*- coding: utf-8 -*-
"""S245 (decisión 1 de la ronda 19 de Codex; aprobado por Nicolás el 2026-12-27): el borde se prueba también en la juntura.

EL FENÓMENO. NASA corta la órbita en archivos de 5 o 6 minutos. Si el volcán queda a la altura del corte y además el satélite
pasó de lado, ningún archivo por sí solo prueba que no lo cubría (Michinmahuida, Aqua 2026-12-16 09:10). Con el archivo de
antes y el de después pegados sí se puede. LO QUE NO PUEDE PASAR: que por mirar al vecino se llame borde a una pasada que sí
cubría el volcán, o a una de la que no se sabe. Las franjas salen de la órbita simulada de tests/test_borde_pasada_s237.py.
"""
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_borde_pasada_s237 as B  # noqa: E402
from test_borde_pasada_s237 import _via_encendida  # noqa: E402,F401
from scripts import geo_vecina as gv  # noqa: E402

bp, fetch, rp = B.bp, B.fetch, B.rp
S = 10                       # líneas por barrido de MODIS
ORBITAS = [(-18, True), (-23, False), (-42.8, False), (-42.8, True), (-52, False)]


def _tres(lat, lon, corte):
    """La franja cortada en tres archivos: el del medio es el que no dejó record."""
    a, b = (corte - 60, corte) if corte > 100 else (corte, corte + 60)
    return [(lat[q].copy(), lon[q].copy()) for q in (slice(0, a * S), slice(a * S, b * S), slice(b * S, None))]


def _motivo(monkeypatch, punto, tres, vecinos="los dos"):
    g = dict(zip(("centro_lat", "centro_lon"), punto))
    pos = {"ant": tres[0], "x": tres[1], "sig": tres[2]}
    monkeypatch.setattr(B.via, "grilla_del_volcan", lambda *a, **k: g)
    monkeypatch.setattr(bp, "_posiciones", lambda f, ruta: pos[Path(ruta).stem])
    monkeypatch.setattr(bp, "_misma_forma_modis", lambda *a: True)
    v = {"los dos": lambda: [Path("ant.hdf"), Path("sig.hdf")], None: None}.get(vecinos, vecinos)
    return bp.motivo(B.VOLCAN, "MODIS_AQUA", Path("x.hdf"), Path("x.hdf"), v)


@pytest.mark.parametrize("corte", [100, 101])       # el volcán a la altura del primer barrido del archivo, o del último
@pytest.mark.parametrize("lat0,sube", ORBITAS)
def test_de_lado_y_en_la_juntura_es_borde_solo_con_los_vecinos(monkeypatch, lat0, sube, corte):
    lat, lon, punto = B._orbita(lat0, sube, 100)
    for lado in (-1, 1):
        tres = _tres(lat, lon, corte)
        assert _motivo(monkeypatch, punto(lado, 9), tres, None) == "otro", "control: solo no se puede probar"
        assert _motivo(monkeypatch, punto(lado, 9), tres) == "borde"


@pytest.mark.parametrize("lat0,sube", ORBITAS)
def test_nunca_calla_una_pasada_que_cubria_el_volcan_o_que_no_se_sabe(monkeypatch, lat0, sube):
    """El volcán dentro de la franja, a distintas distancias de la orilla, y archivos a los que les faltan barridos junto al corte:
    el vecino que lo cubría llegó cortado, o el propio, o a alguno le falta la posición."""
    lat, lon, punto = B._orbita(lat0, sube, 100)
    vistos = 0
    for lado in (-1, 1):
        for km in (-40, -12, -6, -3, 1, 3):
            p = punto(lado, km)
            g = dict(zip(("centro_lat", "centro_lon"), p))
            for corte in (92, 96, 100, 101, 105, 109):
                for quita_ant, quita_yo, quita_sig in ((0, 0, 0), (3, 0, 0), (12, 0, 0), (0, 3, 0), (0, 12, 0), (0, 0, 3), (0, 0, 12), (12, 12, 0), (0, 12, 12)):
                    a, x, s = _tres(lat, lon, corte)
                    a = tuple(z[:len(z) - quita_ant * S] for z in a)
                    s = tuple(z[quita_sig * S:] for z in s)
                    x = tuple(z[quita_yo * S:] if corte <= 100 else z[:len(z) - quita_yo * S] for z in x)
                    if not bp.no_cubre(*x, g, "MODIS"):
                        continue                      # lo midió su propio archivo: no hay nada que explicar
                    vistos += 1
                    assert _motivo(monkeypatch, p, (a, x, s)) == "otro", (lado, km, corte, quita_ant, quita_yo, quita_sig)
    assert vistos > 60


@pytest.mark.parametrize("dano", ["falta uno", "sin red", "uno solo", "sin posición", "otra forma", "cortado", "al revés", "otro ancho"])
def test_sin_la_geometria_completa_de_los_dos_no_se_sabe(monkeypatch, dano):
    """El control es una pasada que con los dos vecinos sanos sale borde."""
    lat, lon, punto = B._orbita(-42.8, False, 100)
    p, tres = punto(1, 9), _tres(lat, lon, 100)
    assert _motivo(monkeypatch, p, tres) == "borde"
    def error():
        raise LookupError("no está")
    vecinos = {"falta uno": lambda: [Path("ant.hdf"), None], "sin red": error, "uno solo": lambda: [Path("ant.hdf")],
               "al revés": lambda: [Path("sig.hdf"), Path("ant.hdf")]}.get(dano, "los dos")
    if dano == "sin posición":
        tres[0][0][-5, 7] = np.nan
    if dano == "otra forma":
        tres[0] = tuple(z[:-3] for z in tres[0])
    if dano == "cortado":
        tres[0] = tuple(z[:-2 * S] for z in tres[0])
    if dano == "otro ancho":
        tres[0] = tuple(z[:, :-1] for z in tres[0])
    assert _motivo(monkeypatch, p, tres, vecinos) == "otro"


def test_no_se_baja_nada_si_no_hace_falta(monkeypatch):
    lat, lon, punto = B._orbita(-42.8, False, 100)
    pedidos = []
    v = lambda: pedidos.append(1) or [Path("ant.hdf"), Path("sig.hdf")]
    assert _motivo(monkeypatch, punto(1, 9), _tres(lat, lon, 130), v) == "borde" and not pedidos   # ya se prueba solo
    assert _motivo(monkeypatch, punto(1, -20), _tres(lat, lon, 130), v) == "otro" and not pedidos   # lo cubría
    assert _motivo(monkeypatch, punto(1, 9), _tres(lat, lon, 100), v) == "borde" and pedidos == [1]


# ── qué archivos se piden ───────────────────────────────────────────────────────────────────────────────────────────

class _Nasa:
    def __init__(self, hay):
        self.hay, self.pedidos, self.bajados, self.in_region = hay, [], [], True

    def search_data(self, short_name, version, temporal, count):
        self.pedidos.append((short_name, version))
        return [{"umm": {"GranuleUR": n}} for n in self.hay if n.startswith(short_name + ".") and (version.endswith("NRT") == ("NRT" in n))]

    def download(self, granulos, local_path):
        assert self.in_region is False, "en AWS us-west-2 la vía S3 revienta (S182)"
        out = []
        for g in granulos:
            p = Path(local_path) / g["umm"]["GranuleUR"]
            p.write_bytes(b"x"); out.append(str(p)); self.bajados.append(p.name)
        return out


def _nasa(monkeypatch, hay):
    n = _Nasa(hay)
    monkeypatch.setattr(gv.fetch.earthaccess, "search_data", n.search_data)
    monkeypatch.setattr(gv.fetch.earthaccess, "download", n.download)
    monkeypatch.setattr(gv.fetch.earthaccess, "__store__", n, raising=False)
    return n


@pytest.mark.parametrize("plat,minuto,hay", [
    ("MODIS_AQUA", "2026-12-16 09:10", ["MYD03.A2026350.0905.061.x.hdf", "MYD03.A2026350.0915.061.x.hdf"]),
    ("MODIS_AQUA", "2026-12-16 00:00", ["MYD03.A2026349.2355.061.x.hdf", "MYD03.A2026350.0005.061.x.hdf"]),
    ("VIIRS_NOAA21", "2026-12-16 06:36", ["VJ203IMG.A2026350.0630.021.x.nc", "VJ203IMG.A2026350.0642.021.x.nc"]),
    ("VIIRS_NOAA20_750", "2026-12-16 06:36", ["VJ103MOD.A2026350.0630.021.x.nc", "VJ103MOD.A2026350.0642.021.x.nc"])])
def test_baja_el_anterior_y_el_siguiente_del_mismo_satelite(monkeypatch, tmp_path, plat, minuto, hay):
    otros = [h.replace(".0905.", ".0900.").replace(".0630.", ".0624.") for h in hay[:1]]
    _nasa(monkeypatch, otros + hay)
    fetch.limpiar_fallas()
    assert [p.name for p in gv.bajar(plat, minuto, tmp_path / "v")] == hay
    n = _nasa(monkeypatch, hay[:1])
    with pytest.raises(LookupError):
        gv.bajar(plat, minuto, tmp_path / "w")
    assert n.bajados == [], "si falta uno no sirve bajar el otro"
    assert fetch.fallas_de_cobertura() == [] and fetch.incidencias_de_cobertura() == [], "el vecino no es una pasada pendiente"


def test_toda_plataforma_tiene_su_geolocalizacion():
    fuente = (B.ROOT / "pipeline/fetch.py").read_text(encoding="utf-8")
    for p in ("MODIS_TERRA", "MODIS_AQUA", *(f"VIIRS_{s}{x}" for s in ("SNPP", "NOAA20", "NOAA21") for x in ("", "_750"))):
        clave = gv.producto_geo(p)
        assert clave in fetch.PRODUCTS and clave in next(ln for ln in fuente.splitlines() if f'("{p}",' in ln)


# ── la corrida: sólo los preliminares ───────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("replica", [True, False])
def test_solo_los_preliminares_miran_al_vecino(monkeypatch, tmp_path, replica):
    rutas = [tmp_path / n for n in ("MYD021KM.A2026350.0910.061.hdf", "MYD03.A2026350.0910.061.hdf")]
    for r in rutas:
        r.write_bytes(b"x")
    monkeypatch.setattr(fetch, "fetch_for_volcano", lambda *a, **k: {"MODIS_AQUA": list(rutas)})
    monkeypatch.setattr(rp.process_modis, "calculate_vrp", lambda *a, **k: None)
    monkeypatch.setattr(rp, "TMP_DIR", tmp_path / "tmp")
    recibido, bajados = [], []
    monkeypatch.setattr(bp, "motivo", lambda v, p, a, g, vecinos=None: recibido.append(vecinos) or "otro")
    monkeypatch.setattr(gv, "bajar", lambda *a: bajados.append(a))
    rp.process_date({**B.VOLCAN, "mirova_monitored": replica}, datetime(2026, 12, 16))
    if replica:
        assert recibido == [None]
    else:
        recibido[0]()
        assert bajados == [("MODIS_AQUA", "2026-12-16 09:10", rutas[1].parent / "vecinos")]
