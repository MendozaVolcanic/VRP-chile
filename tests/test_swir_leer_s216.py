# -*- coding: utf-8 -*-
"""S216 SWIR-1: `leer()` de los lectores de Sentinel-2 L1C y Landsat 8/9, de punta a punta con archivos sintéticos.

POR QUÉ. Las pruebas de tests/test_swir_lectores_s216.py fijan cada fórmula por separado, pero el verificador limpio
del PR #1263 mostró que 32 de 38 mutantes del cableado de `leer()` pasaban: la capa de QUALIT que marca saturación,
la capa de MSK_CLASSI que es nube, el asset de B8A, los coeficientes del MTL de cada banda, el bit de nube que usa
`leer`, K1 y K2, qué invalida un píxel, el borde de la escena. Un error ahí cambia lo que ven los detectores sin que
ninguna fórmula suelta falle. Aquí se arman escenas GeoTIFF locales con un valor distinto y conocido en cada banda y
cada capa, se corre `leer()` completo (sin red: los metadatos y las URL se reemplazan por archivos locales) y se
compara cada píxel marcado con lo calculado a mano.

Además fija cuatro conductas que el verificador pidió: (1) un fallo de red al leer una máscara de un producto que sí
la trae hace fallar la lectura (se reintenta otro día) en vez de publicar la escena sin máscara; (2) el error al bajar
el MTL de Landsat no lleva la URL (trae firma); (3) Landsat descarta la escena cuya huella no contiene al volcán;
(4) `pixel_a_latlon` da el centro del píxel con tolerancia menor que medio píxel.

CI. Las pruebas que escriben GeoTIFF usan rasterio, que el CI (Python 3.11 con requirements.txt) no instala: allí se
saltan con `pytest.importorskip("rasterio")` y sólo corren en el computador de Nicolás y en el workflow de la capa
SWIR (Python 3.12 con swir/requirements-swir.txt). Las demás son puras y corren en el CI.
"""
import math
import sys
import types
from pathlib import Path

import numpy as np
import pytest

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

sys.path.insert(0, str(RAIZ / "tests"))
from test_swir_lectores_s216 import LASCAR, TRANSFORM_S2, _xml_producto  # noqa: E402

VOLCAN = {"nombre": "Lascar", "lat": LASCAR[0], "lon": LASCAR[1], "semilado_km": 5}
ID_S2 = "S2C_MSIL1C_20261208T143741_N0513_R096_T19KFQ_20261208T161637"
ID_L = "LC09_L1TP_233076_20261204_20261204_02_T1"


def _utm(crs):
    from pyproj import Transformer
    return Transformer.from_crs("EPSG:4326", crs, always_xy=True).transform(LASCAR[1], LASCAR[0])


def _escribir(ruta, arr, transform, crs, dtype):
    import rasterio
    from rasterio.transform import Affine
    arr = arr if arr.ndim == 3 else arr[None]
    with rasterio.open(ruta, "w", driver="GTiff", height=arr.shape[1], width=arr.shape[2], count=arr.shape[0],
                       dtype=dtype, crs=crs, transform=Affine.from_gdal(*transform)) as d:
        d.write(arr.astype(dtype))


# --------------------------------------------------------------------------------------------------------------------
# Puras (corren en el CI)
# --------------------------------------------------------------------------------------------------------------------

def test_pixel_a_latlon_es_el_centro_del_pixel_no_la_esquina():
    from pyproj import Transformer
    from swir.escena import EscenaRecortada
    t = (600010.0, 20.0, 0.0, 7500030.0, 0.0, -20.0)
    z = np.zeros((3, 3), np.float32)
    b = np.zeros((3, 3), bool)
    esc = EscenaRecortada("x", "Sentinel-2C", "MSI", "earth-search", "L1C", None, "2026-12-08T14:49:13Z", "Lascar",
                          "EPSG:32719", t, 20.0, z, z, z, None, None, None, None, None, b, b, b, None, ~b, {})
    a_latlon = Transformer.from_crs("EPSG:32719", "EPSG:4326", always_xy=True)
    lon_c, lat_c = a_latlon.transform(600010.0 + 2.5 * 20, 7500030.0 - 1.5 * 20)  # centro de (fila 1, col 2)
    lat, lon = esc.pixel_a_latlon(1, 2)
    # 1e-6 grados son unos 0,1 m; la esquina queda a 10 m en cada eje (unos 9e-5 grados)
    assert abs(lat - lat_c) < 1e-6 and abs(lon - lon_c) < 1e-6
    lats, lons = esc.pixel_a_latlon(np.array([1, 0]), np.array([2, 0]))
    assert abs(lats[0] - lat_c) < 1e-6 and abs(lons[0] - lon_c) < 1e-6


def test_limites_latlon_contienen_la_caja_entera():
    from pyproj import Transformer
    from swir.recorte import limites_latlon, ventana_caja
    v = ventana_caja(TRANSFORM_S2, "EPSG:32719", *LASCAR, semilado_km=5)
    x0, dx, _, y0, _, dy = v["transform"]
    a = Transformer.from_crs("EPSG:32719", "EPSG:4326", always_xy=True)
    lon0, lat0, lon1, lat1 = limites_latlon(*LASCAR, semilado_km=5)
    for xx, yy in ((x0, y0), (x0 + v["ancho"] * dx, y0), (x0, y0 + v["alto"] * dy),
                   (x0 + v["ancho"] * dx, y0 + v["alto"] * dy)):
        lon, lat = a.transform(xx, yy)
        assert lon0 < lon < lon1 and lat0 < lat < lat1


def test_zenit_fuera_de_la_grilla_toma_el_borde():
    from swir.lector_s2 import zenit_en
    g = np.array([[10.0, 20.0], [30.0, 40.0]])
    t = {"grilla_zenit": g, "paso_col": 5000.0, "paso_fila": 5000.0, "ulx": 0.0, "uly": 0.0, "zenit_medio": 99.0}
    assert zenit_en(t, -50000.0, 50000.0) == pytest.approx(10.0)    # arriba a la izquierda, fuera
    assert zenit_en(t, 50000.0, -50000.0) == pytest.approx(40.0)    # abajo a la derecha, fuera


def test_contiene_y_caja_completa():
    from swir.recorte import caja_completa, contiene
    lat, lon = LASCAR
    poli = {"type": "Polygon", "coordinates": [[[lon - 1, lat - 1], [lon + 1, lat - 1], [lon + 1, lat + 1],
                                                [lon - 1, lat + 1], [lon - 1, lat - 1]]]}
    borde = {"type": "Polygon", "coordinates": [[[lon - 0.01, lat - 1], [lon + 1, lat - 1], [lon + 1, lat + 1],
                                                 [lon - 0.01, lat + 1], [lon - 0.01, lat - 1]]]}
    assert contiene(poli, lon, lat) and contiene(borde, lon, lat)
    assert not contiene(poli, lon + 2, lat)
    assert caja_completa(poli, lat, lon, 5) and not caja_completa(borde, lat, lon, 5)


class _ClienteFalso:
    def __init__(self, escenas=(), rutas=None):
        self.escenas = list(escenas)
        self.rutas = rutas or {}
        self.pedidos = []

    def buscar_escenas(self, *a):
        return self.escenas

    def urls(self, entity_id, display_id, sufijos, esperas=6):
        self.pedidos.append(dict(sufijos))
        return {k: self.rutas[s] for k, s in sufijos.items() if s in self.rutas}


def _escena_m2m(did, huella, noche=False):
    return {"displayId": did, "entityId": "E" + did[-20:], "cloudCover": 3, "spatialCoverage": huella,
            "metadata": [{"fieldName": "Day/Night Indicator", "value": "NIGHT" if noche else "DAY"}]}


def test_buscar_landsat_descarta_noche_y_huella_sin_volcan():
    from swir import lector_landsat as L
    lat, lon = LASCAR
    entera = {"type": "Polygon", "coordinates": [[[lon - 1, lat - 1], [lon + 1, lat - 1], [lon + 1, lat + 1],
                                                  [lon - 1, lat + 1], [lon - 1, lat - 1]]]}
    roza = {"type": "Polygon", "coordinates": [[[lon + 0.03, lat - 1], [lon + 2, lat - 1], [lon + 2, lat + 1],
                                                [lon + 0.03, lat + 1], [lon + 0.03, lat - 1]]]}
    borde = {"type": "Polygon", "coordinates": [[[lon - 0.01, lat - 1], [lon + 2, lat - 1], [lon + 2, lat + 1],
                                                 [lon - 0.01, lat + 1], [lon - 0.01, lat - 1]]]}
    cli = _ClienteFalso([_escena_m2m("LC09_L1TP_233076_20261204_20261204_02_T1", entera),
                         _escena_m2m("LC08_L1TP_233076_20261126_20261207_02_T1", entera, noche=True),
                         _escena_m2m("LC08_L1TP_232076_20261119_20261120_02_T1", roza),
                         _escena_m2m("LC09_L1GT_232076_20261127_20261127_02_RT", borde),
                         _escena_m2m("LE07_L1TP_233076_20201201_20201210_02_T1", entera)])
    res = L.buscar(VOLCAN, "2026-11-01", "2026-12-09", cliente=cli)
    assert sorted(r["id_escena"] for r in res) == ["LC09_L1GT_232076_20261127_20261127_02_RT",
                                                   "LC09_L1TP_233076_20261204_20261204_02_T1"]
    por_id = {r["id_escena"]: r for r in res}
    assert por_id["LC09_L1TP_233076_20261204_20261204_02_T1"]["caja_completa"] is True
    assert por_id["LC09_L1GT_232076_20261127_20261127_02_RT"]["caja_completa"] is False


def test_mtl_landsat_error_de_red_sin_url(monkeypatch):
    import requests
    from swir import lector_landsat as L

    def falla(url, timeout=0):
        raise requests.ConnectionError(f"HTTPSConnectionPool: Max retries exceeded with url: {url}")
    monkeypatch.setattr(requests, "get", falla)
    with pytest.raises(RuntimeError) as e:
        L._bajar_mtl("https://dds.cr.usgs.gov/x/LC09_MTL.txt?token=SECRETO123&sig=ABC", ID_L)
    assert "SECRETO123" not in str(e.value) and "sig=" not in str(e.value) and "https" not in str(e.value)
    assert e.value.__cause__ is None and e.value.__suppress_context__


def test_buscar_s2_usa_los_assets_de_b8a_b11_b12(monkeypatch):
    from swir import lector_s2 as S
    lat, lon = LASCAR
    geom = {"type": "Polygon", "coordinates": [[[lon - 1, lat - 1], [lon + 1, lat - 1], [lon + 1, lat + 1],
                                                [lon - 1, lat + 1], [lon - 1, lat - 1]]]}
    base = "s3://sentinel-s2-l1c/tiles/19/K/FQ/2026/12/8/0/"
    assets = {k: types.SimpleNamespace(href=base + f) for k, f in {
        "nir": "B08.jp2", "nir08": "B8A.jp2", "swir16": "B11.jp2", "swir22": "B12.jp2",
        "granule_metadata": "metadata.xml", "tileinfo_metadata": "tileInfo.json"}.items()}
    item = types.SimpleNamespace(id="S2C_19KFQ_20261208_0_L1C", geometry=geom, assets=assets, properties={
        "s2:product_uri": ID_S2 + ".SAFE", "platform": "sentinel-2c", "datetime": "2026-12-08T14:49:13.027000Z",
        "s2:datatake_id": "GS2C_20261208T143741_011792_N05.13", "s2:generation_time": "2026-12-08T16:16:37Z",
        "s2:processing_baseline": "05.13", "eo:cloud_cover": 0.2, "grid:code": "MGRS-19KFQ"})

    class _Busq:
        def items(self):
            return [item]

    class _Cliente:
        @staticmethod
        def open(url):
            return types.SimpleNamespace(search=lambda **kw: _Busq())
    monkeypatch.setitem(sys.modules, "pystac_client", types.SimpleNamespace(Client=_Cliente))
    res = S.buscar(VOLCAN, "2026-12-01", "2026-12-09")
    assert len(res) == 1
    h = res[0]["hrefs"]
    https = "https://sentinel-s2-l1c.s3.eu-central-1.amazonaws.com/tiles/19/K/FQ/2026/12/8/0/"
    assert h["nir"] == https + "B8A.jp2" and h["swir1"] == https + "B11.jp2" and h["swir2"] == https + "B12.jp2"
    assert res[0]["plataforma"] == "Sentinel-2C" and res[0]["id_escena"] == ID_S2


# --------------------------------------------------------------------------------------------------------------------
# Sentinel-2: leer() con archivos locales (rasterio)
# --------------------------------------------------------------------------------------------------------------------

ZENIT_S2 = 40.0


def _xml_tile_local(ulx, uly):
    filas = "".join("<VALUES>" + " ".join([str(ZENIT_S2)] * 30) + "</VALUES>" for _ in range(30))
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<n1:Level-1C_Tile_ID xmlns:n1="x"><n1:General_Info><SENSING_TIME>2026-12-08T14:49:13.027837Z</SENSING_TIME>
</n1:General_Info><n1:Geometric_Info><Tile_Geocoding><HORIZONTAL_CS_CODE>EPSG:32719</HORIZONTAL_CS_CODE>
<Geoposition resolution="20"><ULX>{ulx}</ULX><ULY>{uly}</ULY></Geoposition></Tile_Geocoding><Tile_Angles>
<Sun_Angles_Grid><Zenith><COL_STEP unit="m">5000</COL_STEP><ROW_STEP unit="m">5000</ROW_STEP>
<Values_List>{filas}</Values_List></Zenith></Sun_Angles_Grid><Mean_Sun_Angle><ZENITH_ANGLE>41.0</ZENITH_ANGLE>
<AZIMUTH_ANGLE>90.0</AZIMUTH_ANGLE></Mean_Sun_Angle></Tile_Angles></n1:Geometric_Info></n1:Level-1C_Tile_ID>"""


def _armar_s2(dirn: Path, n: int, desplaz_px=(350, 350), baseline="05.13", con_qi=True, grilla_b12=None,
              sin_offset=False):
    """Escena sintética de n x n a 20 m con el volcán en el píxel desplaz_px (fila, col). Devuelve (item, info)."""
    x, y = _utm("EPSG:32719")
    fi, cj = desplaz_px
    x0 = math.floor(x / 20) * 20 - cj * 20
    y0 = math.ceil(y / 20) * 20 + fi * 20
    t = (float(x0), 20.0, 0.0, float(y0), 0.0, -20.0)
    ci = int((y0 - y) // 20)
    cj = int((x - x0) // 20)
    cc = np.arange(n)[None, :].repeat(n, 0)
    rr = np.arange(n)[:, None].repeat(n, 1)
    nir = 3000 + cc                    # B8A cambia con la columna
    s1 = 4000 + rr                     # B11 con la fila
    s2 = 6000 + 0 * rr                 # B12 constante
    marcar = 0 <= ci and ci + 7 < n and 0 <= cj and cj + 3 < n  # píxeles especiales sólo si caben en la escena
    if marcar:
        s1[ci, cj + 3] = 32767         # saturado por valor especial, sólo en B11
        nir[ci + 1, cj] = 0            # NODATA en B8A: invalida el píxel en las tres bandas
    (dirn / "qi").mkdir(parents=True, exist_ok=True)
    _escribir(dirn / "B8A.jp2", nir, t, "EPSG:32719", "uint16")
    _escribir(dirn / "B11.jp2", s1, t, "EPSG:32719", "uint16")
    _escribir(dirn / "B12.jp2", s2, grilla_b12 or t, "EPSG:32719", "uint16")
    for banda in ("B8A", "B11", "B12"):
        q = np.zeros((8, n, n), np.uint8)
        if banda == "B12" and marcar:
            q[7, ci + 2, cj] = 1       # capa 8 QT_SATURATED_PIXELS_L1A
            q[2, ci + 3, cj] = 1       # capa 3 MSI_LOST: invalida
            q[5, ci + 4, cj] = 1       # capa 6 QT_NODATA_PIXELS: invalida
            q[0, ci + 5, cj] = 1       # capa 1 ANC_LOST: no invalida
            q[4, ci + 6, cj] = 1       # capa 5 QT_DEFECTIVE_PIXELS: no invalida
            q[6, ci + 7, cj] = 1       # capa 7 parcialmente corregido: no invalida
        if con_qi:
            _escribir(dirn / "qi" / f"QUALIT_{banda}.jp2", q, t, "EPSG:32719", "uint8")
    n60 = n // 3
    cl = np.zeros((3, n60, n60), np.uint8)
    f60, c60 = ci // 3 - 10, cj // 3 + 10
    if marcar and 0 <= f60 and f60 + 8 < n60 and c60 < n60:
        cl[0, f60, c60] = 1            # opaca
        cl[1, f60 + 5, c60] = 1        # cirro
        cl[2, f60 + 8, c60] = 1        # nieve: no es nube
    if con_qi:
        _escribir(dirn / "qi" / "CLASSI_B00.jp2", cl, (float(x0), 60.0, 0.0, float(y0), 0.0, -60.0),
                  "EPSG:32719", "uint8")
    item = {"id_escena": ID_S2, "tesela": "19KFQ", "hrefs": {
        "nir": str(dirn / "B8A.jp2").replace("\\", "/"), "swir1": str(dirn / "B11.jp2").replace("\\", "/"),
        "swir2": str(dirn / "B12.jp2").replace("\\", "/"), "metadato_tesela": "tesela", "info_tesela": "info"}}
    prod = _xml_producto(baseline=baseline, offset=None if sin_offset or baseline < "04.00" else "-1000")
    docs = {"tesela": _xml_tile_local(x0, y0).encode(), "info": b'{"productPath": "products/x"}',
            "https://sentinel-s2-l1c.s3.eu-central-1.amazonaws.com/products/x/metadata.xml": prod.encode("utf-8")}
    return item, docs, {"ci": ci, "cj": cj, "f60": f60, "c60": c60, "x0": x0, "y0": y0}


@pytest.fixture
def s2_local(tmp_path, monkeypatch):
    pytest.importorskip("rasterio")
    from swir import lector_s2 as S

    def armar(n=700, **kw):
        item, docs, info = _armar_s2(tmp_path / f"s2_{n}_{len(kw)}", n, **kw)
        monkeypatch.setattr(S, "_get", lambda url, timeout=120: docs[url])
        return item, info
    return armar


def test_leer_s2_valores_mascaras_y_capas(s2_local):
    from swir import lector_s2 as S
    item, info = s2_local()
    esc = S.leer(item, VOLCAN)
    ci, cj = info["ci"], info["cj"]
    assert esc.nir.shape == (501, 501) and esc.pixel_m == 20.0 and esc.crs == "EPSG:32719"
    assert esc.meta["ventana"] == {"col_off": cj - 250, "fila_off": ci - 250, "ancho": 501, "alto": 501}
    assert esc.fecha_utc == "2026-12-08T14:49:13Z" and esc.plataforma == "Sentinel-2C" and esc.meta["avisos"] == []
    c = (250, 250)
    # reflectancia con el offset -1000 del metadato, cada banda de su archivo
    assert esc.nir[c] == pytest.approx((3000 + cj - 1000) / 10000)
    assert esc.swir1[c] == pytest.approx((4000 + ci - 1000) / 10000)
    assert esc.swir2[c] == pytest.approx((6000 - 1000) / 10000)
    # radiancia con el zenit de la grilla (40°), ESUN de cada banda y U
    k = 1.02972046835492 * math.cos(math.radians(ZENIT_S2)) / math.pi
    assert esc.meta["zenit_sol_deg"] == pytest.approx(ZENIT_S2)
    assert esc.rad_nir[c] == pytest.approx((3000 + cj - 1000) / 10000 * 957.92 * k, rel=1e-5)
    assert esc.rad_swir1[c] == pytest.approx((4000 + ci - 1000) / 10000 * 246.31 * k, rel=1e-5)
    assert esc.rad_swir2[c] == pytest.approx(0.5 * 86.94 * k, rel=1e-5)
    # NODATA en B8A invalida el píxel y lo deja NaN en las tres bandas y sus radiancias
    assert not esc.valido[251, 250]
    for a in (esc.nir, esc.swir1, esc.swir2, esc.rad_nir, esc.rad_swir1, esc.rad_swir2):
        assert np.isnan(a[251, 250])
    # saturación: valor especial sólo en B11; capa 8 de QUALIT sólo en B12
    assert esc.saturado_swir1[250, 253] and not esc.saturado_nir[250, 253] and not esc.saturado_swir2[250, 253]
    assert esc.saturado_swir2[252, 250] and not esc.saturado_swir1[252, 250]
    assert esc.saturado_swir1.sum() == 1 and esc.saturado_swir2.sum() == 1 and esc.saturado_nir.sum() == 0
    assert esc.valido[250, 253]  # un saturado sigue siendo dato: el detector decide con saturado_*
    # capas 3 y 6 invalidan; 1, 5 y 7 no
    assert not esc.valido[253, 250] and not esc.valido[254, 250]
    assert esc.valido[255, 250] and esc.valido[256, 250] and esc.valido[257, 250]
    assert esc.valido.sum() == 501 * 501 - 3
    # nube = opaca o cirro (3 x 3 píxeles finos por celda de 60 m); la nieve no es nube
    f0 = info["f60"] * 3 - (ci - 250)
    c0 = info["c60"] * 3 - (cj - 250)
    assert esc.nube[f0:f0 + 3, c0:c0 + 3].all() and esc.nube[f0 + 15:f0 + 18, c0:c0 + 3].all()
    assert esc.nube.sum() == 18 and not esc.nube[f0 + 24, c0]
    assert esc.meta["frac_nieve_caja"] == pytest.approx(9 / esc.valido.sum())


def test_leer_s2_caja_que_sale_de_la_escena(s2_local):
    from swir import lector_s2 as S
    item, info = s2_local(n=300, desplaz_px=(100, 100))
    esc = S.leer(item, VOLCAN)
    assert esc.nir.shape == (501, 501)
    # la escena empieza 100 píxeles antes del volcán: las 150 primeras filas y columnas de la caja quedan fuera
    assert not esc.valido[:150, :].any() and not esc.valido[:, :150].any()
    assert np.isnan(esc.nir[:150, :]).all()
    assert esc.valido[150:, 150:].sum() == 300 * 300 - 1 - 2  # menos el NODATA y las capas 3 y 6


def test_leer_s2_rechaza_bandas_en_otra_grilla(s2_local):
    from swir import lector_s2 as S
    x, y = _utm("EPSG:32719")
    otra = (float(math.floor(x / 20) * 20 - 350 * 20 + 10), 20.0, 0.0, float(math.ceil(y / 20) * 20 + 350 * 20),
            0.0, -20.0)
    item, _ = s2_local(grilla_b12=otra)
    with pytest.raises(ValueError, match="grilla"):
        S.leer(item, VOLCAN)


def test_leer_s2_falla_si_falta_la_mascara_de_un_producto_que_la_trae(s2_local):
    """Baseline 05.13 trae QUALIT y CLASSI en JP2: si no se pueden leer (red), la lectura falla y se reintenta."""
    from swir import lector_s2 as S
    item, _ = s2_local(con_qi=False)
    with pytest.raises(Exception):
        S.leer(item, VOLCAN)


def test_leer_s2_baseline_viejo_sin_mascaras_jp2_avisa(s2_local):
    """Antes del baseline 04.00 las máscaras venían en GML: no se intentan, se avisa y nube queda None."""
    from swir import lector_s2 as S
    item, info = s2_local(con_qi=False, baseline="02.09")
    esc = S.leer(item, VOLCAN)
    assert esc.nube is None and esc.meta["metodo_nube"] is None
    assert any("02.09" in a for a in esc.meta["avisos"])
    assert esc.nir[250, 250] == pytest.approx((3000 + info["cj"]) / 10000)  # sin offset
    assert esc.saturado_swir1[250, 253]  # saturación por valor especial sigue funcionando


def test_leer_s2_baseline_moderno_sin_offset_falla(s2_local):
    """R15FAC-111: un 05.13 cuyo metadato no trae RADIO_ADD_OFFSET no se calibra como antiguo; la lectura cae."""
    from swir import lector_s2 as S
    item, _ = s2_local(sin_offset=True)
    with pytest.raises(ValueError, match="RADIO_ADD_OFFSET"):
        S.leer(item, VOLCAN)


def test_leer_s2_volcan_fuera_de_la_huella(s2_local):
    from swir import lector_s2 as S
    item, _ = s2_local(n=200, desplaz_px=(-120, 100))  # la escena termina 120 píxeles antes del volcán
    with pytest.raises(ValueError, match="huella"):
        S.leer(item, VOLCAN)


# --------------------------------------------------------------------------------------------------------------------
# Landsat: leer() con archivos locales (rasterio)
# --------------------------------------------------------------------------------------------------------------------

def _mtl(pid=ID_L, elev=64.24782357):
    return f'''GROUP = LANDSAT_METADATA_FILE
  GROUP = PRODUCT_CONTENTS
    LANDSAT_PRODUCT_ID = "{pid}"
  END_GROUP = PRODUCT_CONTENTS
  GROUP = IMAGE_ATTRIBUTES
    DATE_ACQUIRED = 2026-12-04
    SCENE_CENTER_TIME = "14:31:04.1234560Z"
    SUN_AZIMUTH = 93.68412966
    SUN_ELEVATION = {elev}
    EARTH_SUN_DISTANCE = 0.9856483
  END_GROUP = IMAGE_ATTRIBUTES
  GROUP = LEVEL1_RADIOMETRIC_RESCALING
    RADIANCE_MULT_BAND_5 = 6.3029E-03
    RADIANCE_MULT_BAND_6 = 1.5667E-03
    RADIANCE_MULT_BAND_7 = 5.2793E-04
    RADIANCE_MULT_BAND_10 = 3.8000E-04
    RADIANCE_ADD_BAND_5 = -31.51427
    RADIANCE_ADD_BAND_6 = -7.83343
    RADIANCE_ADD_BAND_7 = -2.63966
    RADIANCE_ADD_BAND_10 = 0.10000
    REFLECTANCE_MULT_BAND_5 = 2.0000E-05
    REFLECTANCE_MULT_BAND_6 = 2.1000E-05
    REFLECTANCE_MULT_BAND_7 = 2.2000E-05
    REFLECTANCE_ADD_BAND_5 = -0.100000
    REFLECTANCE_ADD_BAND_6 = -0.110000
    REFLECTANCE_ADD_BAND_7 = -0.120000
  END_GROUP = LEVEL1_RADIOMETRIC_RESCALING
  GROUP = LEVEL1_THERMAL_CONSTANTS
    K1_CONSTANT_BAND_10 = 799.0284
    K2_CONSTANT_BAND_10 = 1329.2405
  END_GROUP = LEVEL1_THERMAL_CONSTANTS
END_GROUP = LANDSAT_METADATA_FILE
END
'''


def _armar_landsat(dirn: Path, n=500, desplaz_px=(250, 250), mtl=None, grilla_b7=None):
    x, y = _utm("EPSG:32619")
    fi, cj = desplaz_px
    x0 = math.floor(x / 30) * 30 - cj * 30 + 15
    y0 = math.ceil(y / 30) * 30 + fi * 30 + 10
    t = (float(x0), 30.0, 0.0, float(y0), 0.0, -30.0)
    ci = int((y0 - y) // 30)
    cj = int((x - x0) // 30)
    cc = np.arange(n)[None, :].repeat(n, 0)
    rr = np.arange(n)[:, None].repeat(n, 1)
    b5 = 10000 + cc
    b6 = 20000 + rr
    b7 = 15000 + 0 * rr
    tir = 30000 + 0 * rr
    qa = np.zeros((n, n), np.uint16)
    rs = np.zeros((n, n), np.uint16)
    if 0 <= ci < n and 0 <= cj + 9 < n:
        qa[ci, cj + 1] |= 1 << 3       # nube
        qa[ci, cj + 2] |= 1 << 1       # nube dilatada: no cuenta
        qa[ci, cj + 3] |= 1 << 2       # cirro: no cuenta
        rs[ci + 1, cj] |= 1 << 4       # saturación B5
        rs[ci + 2, cj] |= 1 << 5       # saturación B6
        rs[ci + 3, cj] |= 1 << 6       # saturación B7
        rs[ci + 4, cj] |= 1 << 11      # oclusión por el relieve: invalida
        rs[ci + 5, cj] |= 1 << 8       # saturación B9: no cuenta
        rs[ci + 6, cj] |= 1 << 10      # bit 10: no invalida
        b6[ci + 7, cj] = 0             # DN 0 en B6: invalida
        qa[ci + 8, cj] |= 1            # relleno: invalida, también el térmico
        tir[ci + 8, cj] = 30000
    rutas = {}
    for suf, a, tt in (("_B5.TIF", b5, t), ("_B6.TIF", b6, t), ("_B7.TIF", b7, grilla_b7 or t), ("_B10.TIF", tir, t),
                       ("_QA_PIXEL.TIF", qa, t), ("_QA_RADSAT.TIF", rs, t)):
        ruta = dirn / (ID_L + suf)
        _escribir(ruta, a, tt, "EPSG:32619", "uint16")
        rutas[suf] = str(ruta)
    rutas["_MTL.txt"] = "MTL"
    return rutas, mtl or _mtl(), {"ci": ci, "cj": cj}


@pytest.fixture
def landsat_local(tmp_path, monkeypatch):
    pytest.importorskip("rasterio")
    import requests

    def armar(nombre="l", **kw):
        (tmp_path / nombre).mkdir()
        rutas, mtl, info = _armar_landsat(tmp_path / nombre, **kw)
        monkeypatch.setattr(requests, "get", lambda url, timeout=0: types.SimpleNamespace(status_code=200, text=mtl))
        return _ClienteFalso(rutas=rutas), info
    return armar


def test_leer_landsat_valores_mascaras_y_bits(landsat_local):
    from swir import lector_landsat as L
    cli, info = landsat_local()
    esc = L.leer({"entity_id": "E", "id_escena": ID_L}, VOLCAN, cliente=cli)
    ci, cj = info["ci"], info["cj"]
    assert cli.pedidos[0]["nir"] == "_B5.TIF" and cli.pedidos[0]["tir"] == "_B10.TIF"
    assert esc.nir.shape == (335, 335) and esc.pixel_m == 30.0 and esc.crs == "EPSG:32619"
    assert esc.meta["ventana"] == {"col_off": cj - 167, "fila_off": ci - 167, "ancho": 335, "alto": 335}
    assert (esc.plataforma, esc.nivel, esc.categoria, esc.fecha_utc) == ("Landsat-9", "L1TP", "T1",
                                                                         "2026-12-04T14:31:04Z")
    c = (167, 167)
    sen = math.sin(math.radians(64.24782357))
    # cada banda con sus propios Mrho y Arho (distintos por banda en el MTL) y su archivo
    assert esc.nir[c] == pytest.approx((2.0e-5 * (10000 + cj) - 0.10) / sen, rel=1e-6)
    assert esc.swir1[c] == pytest.approx((2.1e-5 * (20000 + ci) - 0.11) / sen, rel=1e-6)
    assert esc.swir2[c] == pytest.approx((2.2e-5 * 15000 - 0.12) / sen, rel=1e-6)
    assert esc.rad_nir[c] == pytest.approx(6.3029e-3 * (10000 + cj) - 31.51427, rel=1e-5)
    assert esc.rad_swir1[c] == pytest.approx(1.5667e-3 * (20000 + ci) - 7.83343, rel=1e-5)
    assert esc.rad_swir2[c] == pytest.approx(5.2793e-4 * 15000 - 2.63966, rel=1e-5)
    l10 = 3.8e-4 * 30000 + 0.1
    assert esc.tir_rad[c] == pytest.approx(l10, rel=1e-6)
    assert esc.tir_tb_k[c] == pytest.approx(1329.2405 / math.log(799.0284 / l10 + 1), rel=1e-6)
    # nube sólo bit 3
    assert esc.nube[167, 168] and not esc.nube[167, 169] and not esc.nube[167, 170] and esc.nube.sum() == 1
    # saturación por banda: bits 4, 5, 6; el 8 (B9) no cuenta
    assert esc.saturado_nir[168, 167] and esc.saturado_swir1[169, 167] and esc.saturado_swir2[170, 167]
    assert esc.saturado_nir.sum() == esc.saturado_swir1.sum() == esc.saturado_swir2.sum() == 1
    # oclusión (bit 11), DN 0 de una banda y relleno invalidan; bit 10 y B9 no
    assert not esc.valido[171, 167] and not esc.valido[174, 167] and not esc.valido[175, 167]
    assert esc.valido[172, 167] and esc.valido[173, 167]
    assert esc.valido.sum() == 335 * 335 - 3
    for a in (esc.nir, esc.swir1, esc.rad_swir2):
        assert np.isnan(a[171, 167]) and np.isnan(a[174, 167])
    # el térmico se anula donde hay relleno u oclusión, aunque su DN sea válido
    assert np.isnan(esc.tir_tb_k[175, 167]) and np.isnan(esc.tir_tb_k[171, 167])
    assert esc.meta["K1"] == pytest.approx(799.0284) and esc.meta["K2"] == pytest.approx(1329.2405)


def test_leer_landsat_rotulo_cuenta_cirro_y_el_piso_b_no(landsat_local):
    # S217, R14FAB-105 (decisión 4 del acta de la ronda 14; Nicolás, 2026-12-10: «sí, el cirro cuenta como nube»).
    # USGS, «Landsat Collection 2 Quality Assessment Bands», QA_PIXEL de Landsat 8-9: bit 2 «high confidence
    # cirrus», bit 3 «high confidence cloud», bit 1 «cloud dilation». El rótulo de la caja usa bit 3 o bit 2; el piso B
    # sigue con sólo el bit 3 (`esc.nube`, fijada arriba). La nube dilatada (bit 1) no entra en ninguna.
    from swir import lector_landsat as L
    cli, _ = landsat_local()
    esc = L.leer({"entity_id": "E", "id_escena": ID_L}, VOLCAN, cliente=cli)
    assert L.BIT_CIRRO == 2
    assert esc.nube_rotulo[167, 168] and esc.nube_rotulo[167, 170]  # nube y cirro
    assert not esc.nube_rotulo[167, 169]  # nube dilatada: no
    assert esc.nube_rotulo.sum() == 2
    assert not esc.nube[167, 170] and esc.nube.sum() == 1  # el piso B no cambia
    assert "bit 2" in esc.meta["metodo_nube"] and "bit 3" in esc.meta["metodo_nube"]


def test_leer_landsat_caja_que_sale_de_la_escena(landsat_local):
    from swir import lector_landsat as L
    cli, info = landsat_local(n=200, desplaz_px=(100, 100))
    esc = L.leer({"entity_id": "E", "id_escena": ID_L}, VOLCAN, cliente=cli)
    assert esc.nir.shape == (335, 335)
    assert not esc.valido[:67, :].any() and not esc.valido[:, :67].any()
    assert np.isnan(esc.nir[:67, :]).all() and np.isnan(esc.tir_tb_k[:67, :]).all()
    assert esc.valido[67:, 67:].sum() == 200 * 200 - 3


def test_leer_landsat_caja_que_sale_por_abajo_y_a_la_derecha(landsat_local):
    from swir import lector_landsat as L
    cli, info = landsat_local(nombre="abajo", n=300, desplaz_px=(250, 250))
    esc = L.leer({"entity_id": "E", "id_escena": ID_L}, VOLCAN, cliente=cli)
    assert esc.nir.shape == (335, 335)
    # caja de filas y columnas 83 a 417 de la escena de 300 (empieza dentro, termina fuera): válidas las 0..216
    assert esc.valido[:217, :217].sum() == 217 * 217 - 3
    assert not esc.valido[217:, :].any() and not esc.valido[:, 217:].any()
    assert np.isnan(esc.tir_tb_k[217:, :]).all()


def test_leer_s2_caja_que_sale_por_abajo_y_a_la_derecha(s2_local):
    from swir import lector_s2 as S
    item, info = s2_local(n=400, desplaz_px=(300, 300))
    esc = S.leer(item, VOLCAN)
    assert esc.nir.shape == (501, 501)
    # caja de filas y columnas 50 a 550 de la escena de 400: válidas sólo las 0..349 de la caja
    assert not esc.valido[350:, :].any() and not esc.valido[:, 350:].any()
    assert esc.valido[:350, :350].sum() == 350 * 350 - 3


def test_leer_landsat_volcan_fuera_de_la_huella(landsat_local):
    from swir import lector_landsat as L
    cli, _ = landsat_local(n=150, desplaz_px=(-100, 50))
    with pytest.raises(ValueError, match="huella"):
        L.leer({"entity_id": "E", "id_escena": ID_L}, VOLCAN, cliente=cli)


def test_leer_landsat_rechaza_grilla_distinta(landsat_local):
    from swir import lector_landsat as L
    x, y = _utm("EPSG:32619")
    otra = (float(math.floor(x / 30) * 30 - 250 * 30), 30.0, 0.0, float(math.ceil(y / 30) * 30 + 250 * 30 + 10),
            0.0, -30.0)
    cli, _ = landsat_local(grilla_b7=otra)
    with pytest.raises(ValueError, match="grilla"):
        L.leer({"entity_id": "E", "id_escena": ID_L}, VOLCAN, cliente=cli)


def test_leer_landsat_mtl_de_otra_escena_o_de_noche(landsat_local):
    from swir import lector_landsat as L
    cli, _ = landsat_local(nombre="otra", mtl=_mtl(pid="LC08_L1TP_001001_20261204_20261204_02_T1"))
    with pytest.raises(RuntimeError, match="otra escena"):
        L.leer({"entity_id": "E", "id_escena": ID_L}, VOLCAN, cliente=cli)
    cli, _ = landsat_local(nombre="noche", mtl=_mtl(elev=-12.5))
    with pytest.raises(ValueError, match="nocturna"):
        L.leer({"entity_id": "E", "id_escena": ID_L}, VOLCAN, cliente=cli)


# --------------------------------------------------------------------------------------------------------------------
# Ronda de la re-verificación (PR #1263): máscaras de S2 una por una, umbral del baseline 04.00, bordes de la huella,
# banda Landsat que no se puede leer y URL con firma fuera de los registros cuando GDAL reintenta
# --------------------------------------------------------------------------------------------------------------------

def test_s2_falta_solo_qualit_de_una_banda(s2_local):
    """Si sólo falla la máscara de calidad de una banda (B12), la lectura falla igual: no sale sin saturación L1A."""
    from swir import lector_s2 as S
    item, _ = s2_local()
    (Path(item["hrefs"]["nir"]).parent / "qi" / "QUALIT_B12.jp2").unlink()
    with pytest.raises(Exception):
        S.leer(item, VOLCAN)


def test_s2_falta_solo_classi(s2_local):
    """Si sólo falla la máscara de nube, la lectura falla: no se publica una escena nublada como despejada."""
    from swir import lector_s2 as S
    item, _ = s2_local()
    (Path(item["hrefs"]["nir"]).parent / "qi" / "CLASSI_B00.jp2").unlink()
    with pytest.raises(Exception):
        S.leer(item, VOLCAN)


def test_s2_umbral_del_baseline_04_00():
    from swir.lector_s2 import trae_mascaras_jp2
    assert trae_mascaras_jp2("04.00") and trae_mascaras_jp2("05.13") and trae_mascaras_jp2("10.00")
    assert not trae_mascaras_jp2("03.99") and not trae_mascaras_jp2("02.09")


def test_s2_baseline_04_00_exacto_lee_las_mascaras(s2_local):
    from swir import lector_s2 as S
    item, _ = s2_local(baseline="04.00")
    esc = S.leer(item, VOLCAN)
    assert esc.nube is not None and esc.nube.sum() == 18 and esc.meta["avisos"] == []


@pytest.mark.parametrize("suf", ["_B6.TIF", "_B7.TIF", "_B10.TIF", "_QA_PIXEL.TIF", "_QA_RADSAT.TIF"])
def test_landsat_banda_que_no_se_puede_leer_falla_sin_url(landsat_local, suf):
    from swir import lector_landsat as L
    cli, _ = landsat_local()
    cli.rutas[suf] = cli.rutas[suf] + "_no_existe.TIF?token=SECRETO123"
    with pytest.raises(RuntimeError) as e:
        L.leer({"entity_id": "E", "id_escena": ID_L}, VOLCAN, cliente=cli)
    assert "SECRETO123" not in str(e.value) and "no_existe" not in str(e.value)
    assert e.value.__cause__ is None


_BORDES = [((0, 0), True), ((-1, 0), False), ((0, -1), False), ((-1, -1), False),
           ((59, 59), True), ((60, 59), False), ((59, 60), False), ((60, 60), False)]


@pytest.mark.parametrize("pos,ok", _BORDES)
def test_s2_borde_de_la_huella(s2_local, pos, ok):
    """Volcán en el primer o el último píxel de una escena de 60 x 60 (se lee) o un píxel afuera (falla)."""
    from swir import lector_s2 as S
    item, _ = s2_local(n=60, desplaz_px=pos)
    if ok:
        assert S.leer(item, VOLCAN).valido[250, 250]
    else:
        with pytest.raises(ValueError, match="huella"):
            S.leer(item, VOLCAN)


@pytest.mark.parametrize("pos,ok", _BORDES)
def test_landsat_borde_de_la_huella(landsat_local, pos, ok):
    from swir import lector_landsat as L
    cli, _ = landsat_local(nombre=f"b{pos[0]}_{pos[1]}", n=60, desplaz_px=pos)
    if ok:
        assert L.leer({"entity_id": "E", "id_escena": ID_L}, VOLCAN, cliente=cli).valido[167, 167]
    else:
        with pytest.raises(ValueError, match="huella"):
            L.leer({"entity_id": "E", "id_escena": ID_L}, VOLCAN, cliente=cli)


@pytest.fixture
def servidor_que_falla(request):
    """Servidor HTTP local que responde siempre con el código pedido (503 o 429), sin cuerpo."""
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer
    codigo = request.param

    class _H(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(codigo)
            self.send_header("Content-Length", "0")
            self.end_headers()
        do_HEAD = do_GET

        def log_message(self, *a):
            pass
    srv = HTTPServer(("127.0.0.1", 0), _H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()
    srv.server_close()


@pytest.mark.parametrize("servidor_que_falla", [503, 429], indirect=True)
def test_reintento_http_no_deja_la_url_en_registros_ni_stderr(servidor_que_falla, monkeypatch, caplog, capfd):
    """Con reintentos, GDAL avisa «HTTP error code: 503 - <URL>. Retrying...» y rasterio lo pasa a logging como
    WARNING. El repo y los registros de Actions son públicos y la URL de M2M puede llevar firma: ni el aviso ni
    ningún otro registro (rasterio, GDAL, urllib3), ni stderr, pueden llevar la URL con su query."""
    import logging
    pytest.importorskip("rasterio")
    from swir import lector_landsat as L
    from swir import lector_s2 as S
    from swir import recorte as R
    monkeypatch.setitem(R.OPCIONES_GDAL, "GDAL_HTTP_MAX_RETRY", "1")
    monkeypatch.setitem(R.OPCIONES_GDAL, "GDAL_HTTP_RETRY_DELAY", "0.1")
    caplog.set_level(logging.DEBUG)
    caplog.set_level(logging.DEBUG, logger="rasterio")
    caplog.set_level(logging.DEBUG, logger="urllib3")
    base = servidor_que_falla
    with pytest.raises(RuntimeError):
        L._leer_ventana_url(base + "/LC09_B5.TIF?token=SECRETO123&sig=ABC", "B5", None, *LASCAR, 5)
    with pytest.raises(Exception):
        S._leer_ventana(base + "/B11.jp2?token=SECRETO123&sig=ABC",
                        {"col_off": 0, "fila_off": 0, "ancho": 5, "alto": 5})
    with pytest.raises(RuntimeError):
        L._bajar_mtl(base + "/LC09_MTL.txt?token=SECRETO123&sig=ABC", ID_L)
    salida = capfd.readouterr()
    textos = [caplog.text, salida.out, salida.err] + [r.getMessage() for r in caplog.records]
    assert not any("SECRETO123" in t or "sig=ABC" in t for t in textos), [t for t in textos if "SECRETO123" in t]
    # los niveles de los registros quedan como estaban: el silencio dura sólo la lectura
    assert logging.getLogger("rasterio").level == logging.DEBUG
    assert logging.getLogger("urllib3").level == logging.DEBUG


def test_silenciador_de_registros_sin_rasterio(caplog):
    """Pura (corre en el CI): dentro de sin_urls_en_registros, un aviso de rasterio no sale, un error sale sin URL, y
    al terminar los niveles vuelven a ser los de antes."""
    import logging
    from swir.recorte import sin_url, sin_urls_en_registros
    caplog.set_level(logging.DEBUG)
    caplog.set_level(logging.INFO, logger="rasterio")
    with sin_urls_en_registros():
        logging.getLogger("rasterio._env").warning("HTTP error code: 503 - https://m2m/x_B5.TIF?token=SECRETO1. Retry")
        logging.getLogger("rasterio._env").error("fallo /vsicurl/https://m2m/x_B5.TIF?sig=SECRETO2 not recognized")
        logging.getLogger("urllib3.connectionpool").debug('http://h:1 "GET /x_MTL.txt?token=SECRETO3 HTTP/1.1" 503 0')
        logging.getLogger("urllib3.connectionpool").error('"GET /x_MTL.txt?token=SECRETO4 HTTP/1.1" 503 0')
    assert "SECRETO" not in caplog.text
    assert [r.levelname for r in caplog.records] == ["ERROR", "ERROR"]
    assert "<url>" in caplog.records[0].getMessage() and "<url>" in caplog.records[1].getMessage()
    assert logging.getLogger("rasterio").level == logging.INFO
    assert logging.getLogger("rasterio._env").level == logging.NOTSET
    assert not logging.getLogger("rasterio._env").filters
    assert sin_url("sin enlace: 3,5 MW a 0,4 km") == "sin enlace: 3,5 MW a 0,4 km"


def test_buscar_landsat_sin_huella_falla_en_voz_alta():
    from swir import lector_landsat as L
    e = _escena_m2m("LC09_L1TP_233076_20261204_20261204_02_T1", None)
    del e["spatialCoverage"]
    with pytest.raises(RuntimeError, match="spatialCoverage"):
        L.buscar(VOLCAN, "2026-12-01", "2026-12-09", cliente=_ClienteFalso([e]))


def test_landsat_volcan_en_pixel_de_relleno_qa_con_dn_valido(landsat_local, tmp_path):
    """La huella se decide también por el bit de relleno de QA_PIXEL, no sólo por el DN 0 de B5."""
    import rasterio
    from swir import lector_landsat as L
    cli, info = landsat_local(nombre="rellenoqa")
    ruta = cli.rutas["_QA_PIXEL.TIF"]
    with rasterio.open(ruta, "r+") as d:
        qa = d.read(1)
        qa[info["ci"], info["cj"]] |= 1
        d.write(qa, 1)
    with pytest.raises(ValueError, match="huella"):
        L.leer({"entity_id": "E", "id_escena": ID_L}, VOLCAN, cliente=cli)


def test_opciones_gdal_con_tope_de_tiempo_y_sin_listar_carpetas():
    """Una conexión colgada tiene que hacer fallar la lectura, no agotar el tiempo del workflow."""
    from swir.recorte import OPCIONES_GDAL
    assert OPCIONES_GDAL["GDAL_HTTP_TIMEOUT"] == "60" and OPCIONES_GDAL["GDAL_HTTP_MAX_RETRY"] == "3"
    assert OPCIONES_GDAL["GDAL_DISABLE_READDIR_ON_OPEN"] == "EMPTY_DIR"


@pytest.mark.parametrize("etapa,archivo", [("abrir", "CLASSI_B00.jp2"), ("leer", "CLASSI_B00.jp2"),
                                           ("leer", "QUALIT_B11.jp2")])
def test_s2_falla_de_red_en_una_mascara_hace_fallar_la_lectura(s2_local, monkeypatch, etapa, archivo):
    """Un corte de red al abrir o al leer una máscara (con el archivo presente) no puede terminar en una escena sin
    máscara ni con la grilla inventada: la lectura falla y se reintenta otro día."""
    from swir import lector_s2 as S
    item, _ = s2_local()
    funcion = "_transform_de" if etapa == "abrir" else "_leer_ventana"
    original = getattr(S, funcion)

    def con_corte(ruta, *a, **kw):
        if str(ruta).endswith(archivo):
            raise OSError("corte de red simulado")
        return original(ruta, *a, **kw)
    monkeypatch.setattr(S, funcion, con_corte)
    with pytest.raises(OSError, match="corte de red simulado"):
        S.leer(item, VOLCAN)


_LECTOR_HIJO = r"""
import sys
url = sys.argv[1]
if sys.argv[2] == "swir":
    from swir import lector_s2 as S, recorte as R
    R.OPCIONES_GDAL.update(GDAL_HTTP_RETRY_DELAY="0.1")
    x = S._leer_ventana(url, {"col_off": 0, "fila_off": 0, "ancho": 1024, "alto": 1024})
else:  # control: rasterio pelado, mismas opciones de red, sin el paquete swir
    import rasterio
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="3", GDAL_HTTP_RETRY_DELAY="0.1"):
        with rasterio.open(url) as src:
            x = src.read(1)
print("leido", x.shape, flush=True)
"""


@pytest.fixture
def jp2_con_503(tmp_path):
    """JP2 de 16 teselas servido por HTTP/1.1 con rangos; una de cada tres peticiones GET responde 503."""
    pytest.importorskip("rasterio")
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    import rasterio
    from rasterio.transform import Affine
    ruta = tmp_path / "B11.jp2"
    a = (np.arange(1024 * 1024, dtype=np.uint32) % 5000 + 1000).astype(np.uint16).reshape(1024, 1024)
    with rasterio.open(ruta, "w", driver="JP2OpenJPEG", height=1024, width=1024, count=1, dtype="uint16",
                       crs="EPSG:32719", transform=Affine(20, 0, 600000, 0, -20, 7500040),
                       blockxsize=256, blockysize=256) as d:
        d.write(a, 1)
    datos = ruta.read_bytes()
    cuenta = {"get": 0, "503": 0}

    class _H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_HEAD(self):
            self.send_response(200)
            self.send_header("Content-Length", str(len(datos)))
            self.send_header("Accept-Ranges", "bytes")
            self.end_headers()

        def do_GET(self):
            cuenta["get"] += 1
            if cuenta["get"] > 2 and cuenta["get"] % 3 == 0:
                cuenta["503"] += 1
                self.send_response(503)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            rango = self.headers.get("Range")
            i, f = 0, len(datos) - 1
            if rango:
                ini, fin = rango.split("=")[1].split("-")
                i, f = int(ini), (int(fin) if fin else len(datos) - 1)
            cuerpo = datos[i:f + 1]
            self.send_response(206 if rango else 200)
            self.send_header("Content-Range", f"bytes {i}-{f}/{len(datos)}")
            self.send_header("Content-Length", str(len(cuerpo)))
            self.send_header("Accept-Ranges", "bytes")
            self.end_headers()
            self.wfile.write(cuerpo)

        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}/B11.jp2?token=SECRETO123&sig=ABC", cuenta
    srv.shutdown()
    srv.server_close()


def _correr_hijo(url, modo):
    """Proceso aparte (GDAL fija el destino de su salida nativa una sola vez por proceso) con stderr y stdout
    heredados: lo que GDAL escriba en el descriptor 2 llega a capfd."""
    import os
    import subprocess
    env = {**os.environ, "PYTHONPATH": str(RAIZ)}
    env.pop("CPL_LOG", None)
    return subprocess.run([sys.executable, "-c", _LECTOR_HIJO, url, modo], env=env, timeout=300).returncode


def test_aviso_nativo_de_gdal_sin_url_en_stderr(jp2_con_503, capfd):
    """Los reintentos HTTP que nacen en los hilos de GDAL (JP2 en paralelo) se escriben por el manejador en C, no por
    logging: con el paquete swir no puede llegar nada con la URL al descriptor 2. Control: rasterio pelado con las
    mismas opciones sí la deja ver, así que el instrumento ve la fuga cuando existe."""
    url, cuenta = jp2_con_503
    assert _correr_hijo(url, "swir") == 0
    con_swir = capfd.readouterr()
    assert "leido (1024, 1024)" in con_swir.out
    assert cuenta["503"] > 0  # hubo reintentos de verdad
    assert "SECRETO123" not in con_swir.err and "SECRETO123" not in con_swir.out, con_swir.err[:300]
    assert _correr_hijo(url, "control") == 0
    control = capfd.readouterr()
    assert "SECRETO123" in control.err  # sin el arreglo, GDAL escribe la URL completa en stderr


def test_salida_nativa_de_gdal_al_dispositivo_nulo_en_las_dos_capas():
    """Pura (corre en el CI): importar swir fija CPL_LOG al dispositivo nulo, y las opciones de cada lectura lo
    repiten (por si otro código cambió la variable antes de la primera lectura)."""
    import os
    import subprocess
    codigo = "import os, swir; print(os.environ.get('CPL_LOG'))"
    env = {**os.environ, "PYTHONPATH": str(RAIZ), "CPL_LOG": "otro.log"}
    r = subprocess.run([sys.executable, "-c", codigo], env=env, capture_output=True, text=True, timeout=60)
    assert r.stdout.strip() == os.devnull, r.stderr
    from swir.recorte import OPCIONES_GDAL
    assert OPCIONES_GDAL["CPL_LOG"] == os.devnull
