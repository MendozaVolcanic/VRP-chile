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


def _armar_s2(dirn: Path, n: int, desplaz_px=(350, 350), baseline="05.13", con_qi=True, grilla_b12=None):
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
    s1[ci, cj + 3] = 32767             # saturado por valor especial, sólo en B11
    nir[ci + 1, cj] = 0                # NODATA en B8A: invalida el píxel en las tres bandas
    (dirn / "qi").mkdir(parents=True, exist_ok=True)
    _escribir(dirn / "B8A.jp2", nir, t, "EPSG:32719", "uint16")
    _escribir(dirn / "B11.jp2", s1, t, "EPSG:32719", "uint16")
    _escribir(dirn / "B12.jp2", s2, grilla_b12 or t, "EPSG:32719", "uint16")
    for banda in ("B8A", "B11", "B12"):
        q = np.zeros((8, n, n), np.uint8)
        if banda == "B12":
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
    cl[0, f60, c60] = 1                # opaca
    cl[1, f60 + 5, c60] = 1            # cirro
    cl[2, f60 + 8, c60] = 1            # nieve: no es nube
    if con_qi:
        _escribir(dirn / "qi" / "CLASSI_B00.jp2", cl, (float(x0), 60.0, 0.0, float(y0), 0.0, -60.0),
                  "EPSG:32719", "uint8")
    item = {"id_escena": ID_S2, "tesela": "19KFQ", "hrefs": {
        "nir": str(dirn / "B8A.jp2").replace("\\", "/"), "swir1": str(dirn / "B11.jp2").replace("\\", "/"),
        "swir2": str(dirn / "B12.jp2").replace("\\", "/"), "metadato_tesela": "tesela", "info_tesela": "info"}}
    prod = _xml_producto(baseline=baseline, offset=None if baseline < "04.00" else "-1000")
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
