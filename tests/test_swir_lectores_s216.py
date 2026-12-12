# -*- coding: utf-8 -*-
"""S216 SWIR-1: lectores de Sentinel-2 L1C y Landsat 8/9 Collection 2 nivel 1 (paquete `swir/`).

POR QUÉ. Tarea del 2026-12-09: la capa diurna SWIR de 20 a 30 m que MIROVA publica como OLI/MSI (Massimetti et
al. 2020) y, al lado y rotulado experimental, el método de Layana et al. 2020. Los dos detectores comen lo que estos
lectores entregan: reflectancia de techo de atmósfera (TOA, no de superficie: los umbrales de Massimetti son sobre
TOA y un índice tipo NHI sobre reflectancia de superficie ya dio falsos positivos masivos en Chillán), radiancia
espectral y temperatura de brillo de la banda 10. Un error de escala aquí (el offset de -1000 del baseline 04.00 de
Sentinel-2 olvidado, el seno de la elevación solar de Landsat cambiado por el coseno, un bit de QA corrido) mueve
todos los umbrales de los detectores sin que nada lo avise. Estas pruebas fijan cada conversión contra su fórmula
oficial con números calculados a mano, sin red y sin rasterio (el CI sólo instala requirements.txt).

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría si la conversión estuviera mal? Cada prueba usa valores donde la
fórmula equivocada da otro número (offset leído del metadato contra fijo, seno contra coseno, bit 3 contra bit 1).
(2) ¿Y si el lector no leyera nada? Las pruebas de la caja exigen 501 × 501 píxeles en S2 y el volcán en el píxel
central, y la de volcanes exige los 11 nombres exactos.
"""
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))


# --------------------------------------------------------------------------------------------------------------------
# Volcanes y caja
# --------------------------------------------------------------------------------------------------------------------

TIER_A = {"Lascar", "Lastarria", "Isluga", "Tupungatito", "PlanchonPeteroa", "NevadosDeChillan", "Copahue",
          "Llaima", "Villarrica", "PuyehueCordonCaulle", "Chaiten"}


def test_tier_a_son_los_11_con_su_centro_y_semilado_5():
    import yaml
    from swir.volcanes import tier_a
    vols = tier_a()
    assert {v["nombre"] for v in vols} == TIER_A
    assert len(vols) == 11
    cat = {v["name"]: v for v in yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]}
    for v in vols:
        # S220: Cordón Caulle centra la caja en el vent (cráter 2011; swir/volcanes_swir.yaml, centro: vent).
        clat, clon = ("vent_lat", "vent_lon") if v["nombre"] == "PuyehueCordonCaulle" else ("lat", "lon")
        assert v["lat"] == cat[v["nombre"]][clat] and v["lon"] == cat[v["nombre"]][clon]
        assert v["semilado_km"] == 5


def test_volcanes_swir_rechaza_nombre_desconocido(tmp_path):
    from swir.volcanes import tier_a
    malo = tmp_path / "volcanes_swir.yaml"
    malo.write_text("defecto:\n  semilado_km: 5\nvolcanes:\n  Lascarr:\n    semilado_km: 8\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Lascarr"):
        tier_a(archivo_swir=malo)


def test_volcanes_swir_aplica_semilado_por_volcan(tmp_path):
    from swir.volcanes import tier_a
    otro = tmp_path / "volcanes_swir.yaml"
    otro.write_text("defecto:\n  semilado_km: 5\nvolcanes:\n  PuyehueCordonCaulle:\n    semilado_km: 10\n",
                    encoding="utf-8")
    vols = {v["nombre"]: v for v in tier_a(archivo_swir=otro)}
    assert vols["PuyehueCordonCaulle"]["semilado_km"] == 10
    assert vols["Lascar"]["semilado_km"] == 5


# Grilla de la tesela 19KFQ de Sentinel-2 a 20 m (tileInfo.json real del 2026-12-08): origen (600000, 7500040).
TRANSFORM_S2 = (600000.0, 20.0, 0.0, 7500040.0, 0.0, -20.0)
LASCAR = (-23.369, -67.732)


def test_caja_s2_es_501_por_501_con_el_volcan_en_el_pixel_central():
    from pyproj import Transformer
    from swir.recorte import ventana_caja
    v = ventana_caja(TRANSFORM_S2, "EPSG:32719", *LASCAR, semilado_km=5)
    assert (v["alto"], v["ancho"]) == (501, 501)
    x, y = Transformer.from_crs("EPSG:4326", "EPSG:32719", always_xy=True).transform(LASCAR[1], LASCAR[0])
    x0, dx, _, y0, _, dy = v["transform"]
    # el píxel central (250, 250) contiene al volcán
    assert x0 + 250 * dx <= x < x0 + 251 * dx
    assert y0 + 250 * dy >= y > y0 + 251 * dy
    # la caja está sobre la grilla de la escena (no se remuestrea)
    assert (x0 - TRANSFORM_S2[0]) % 20 == 0 and (y0 - TRANSFORM_S2[3]) % 20 == 0
    assert v["col_off"] == round((x0 - TRANSFORM_S2[0]) / 20)
    assert v["fila_off"] == round((y0 - TRANSFORM_S2[3]) / -20)


def test_caja_landsat_30m_cubre_10km():
    from swir.recorte import ventana_caja
    # Landsat C2 nivel 1 usa UTM norte (EPSG:326xx) también en el hemisferio sur, con northing negativo.
    t = (553485.0, 30.0, 0.0, -2471685.0, 0.0, -30.0)
    v = ventana_caja(t, "EPSG:32619", *LASCAR, semilado_km=5)
    assert v["alto"] == v["ancho"] == 2 * round(5000 / 30) + 1 == 335


def test_pixel_a_latlon_del_centro_vuelve_al_volcan():
    from swir.escena import EscenaRecortada
    from swir.recorte import ventana_caja
    v = ventana_caja(TRANSFORM_S2, "EPSG:32719", *LASCAR, semilado_km=5)
    z = np.zeros((v["alto"], v["ancho"]), dtype=np.float32)
    b = np.zeros_like(z, dtype=bool)
    esc = EscenaRecortada(id_escena="x", plataforma="Sentinel-2C", sensor="MSI", fuente="earth-search", nivel="L1C",
                          categoria=None, fecha_utc="2026-12-08T14:49:13Z", volcan="Lascar", crs="EPSG:32719",
                          transform=v["transform"], pixel_m=20.0, nir=z, swir1=z, swir2=z, rad_nir=None,
                          rad_swir1=None, rad_swir2=None, tir_rad=None, tir_tb_k=None, saturado_nir=b,
                          saturado_swir1=b, saturado_swir2=b, nube=None, valido=~b, meta={})
    lat, lon = esc.pixel_a_latlon(250, 250)
    # a menos de medio píxel (20 m) del volcán: 1e-3 grados son unos 100 m
    assert abs(lat - LASCAR[0]) < 2e-4 and abs(lon - LASCAR[1]) < 2e-4
    lat2, _ = esc.pixel_a_latlon(0, 250)
    assert lat2 > lat  # la fila 0 está al norte


# --------------------------------------------------------------------------------------------------------------------
# Sentinel-2 L1C
# --------------------------------------------------------------------------------------------------------------------

def _xml_producto(offset="-1000", saturado="32767", baseline="05.13", u="1.02972046835492"):
    ofs = "" if offset is None else "".join(
        f'<RADIO_ADD_OFFSET band_id="{i}">{offset}</RADIO_ADD_OFFSET>' for i in range(13))
    esun = "".join(f'<SOLAR_IRRADIANCE bandId="{i}" unit="W/m²/µm">{v}</SOLAR_IRRADIANCE>' for i, v in
                   enumerate([1914.61, 1972.03, 1822.48, 1506.74, 1410.66, 1287.62, 1154.97, 1037.17, 957.92, 807.65,
                              367.88, 246.31, 86.94]))
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<n1:Level-1C_User_Product xmlns:n1="https://psd-14.sentinel2.eo.esa.int/PSD/User_Product_Level-1C.xsd">
<n1:General_Info><Product_Info>
<PRODUCT_START_TIME>2026-12-08T14:37:41.025Z</PRODUCT_START_TIME>
<PRODUCT_URI>S2C_MSIL1C_20261208T143741_N0513_R096_T19KFQ_20261208T161637.SAFE</PRODUCT_URI>
<PROCESSING_BASELINE>{baseline}</PROCESSING_BASELINE>
<Datatake datatakeIdentifier="GS2C_20261208T143741_011792_N05.13"><SPACECRAFT_NAME>Sentinel-2C</SPACECRAFT_NAME>
</Datatake></Product_Info>
<Product_Image_Characteristics>
<Special_Values><SPECIAL_VALUE_TEXT>NODATA</SPECIAL_VALUE_TEXT><SPECIAL_VALUE_INDEX>0</SPECIAL_VALUE_INDEX></Special_Values>
<Special_Values><SPECIAL_VALUE_TEXT>SATURATED</SPECIAL_VALUE_TEXT><SPECIAL_VALUE_INDEX>{saturado}</SPECIAL_VALUE_INDEX></Special_Values>
<QUANTIFICATION_VALUE unit="none">10000</QUANTIFICATION_VALUE>
<Radiometric_Offset_List>{ofs}</Radiometric_Offset_List>
<Reflectance_Conversion><U>{u}</U><Solar_Irradiance_List>{esun}</Solar_Irradiance_List></Reflectance_Conversion>
</Product_Image_Characteristics></n1:General_Info></n1:Level-1C_User_Product>"""


def test_metadato_s2_lee_offset_cuantificacion_esun_u_y_saturado():
    from swir.lector_s2 import BANDAS_S2, parsear_metadato_producto
    m = parsear_metadato_producto(_xml_producto())
    assert m["baseline"] == "05.13" and m["plataforma"] == "Sentinel-2C"
    assert m["id_escena"] == "S2C_MSIL1C_20261208T143741_N0513_R096_T19KFQ_20261208T161637"
    assert m["cuantificacion"] == 10000.0
    assert m["nodata"] == 0 and m["saturado"] == 32767
    assert m["u"] == pytest.approx(1.02972046835492)
    # B8A es el bandId 8, B11 el 11 y B12 el 12 (orden del producto: B1..B8, B8A, B9..B12)
    assert BANDAS_S2 == {"nir": ("B8A", 8), "swir1": ("B11", 11), "swir2": ("B12", 12)}
    assert m["esun"][8] == pytest.approx(957.92) and m["esun"][11] == pytest.approx(246.31)
    assert m["esun"][12] == pytest.approx(86.94)
    assert m["offset"][11] == -1000


def test_metadato_s2_baseline_viejo_sin_offset_da_cero():
    from swir.lector_s2 import parsear_metadato_producto
    m = parsear_metadato_producto(_xml_producto(offset=None, saturado="65535", baseline="02.09"))
    assert m["offset"][11] == 0 and m["saturado"] == 65535


# R15FAC-111 (ronda 15 de Codex, decisión 4 del acta): desde el baseline 04.00 la reflectancia L1C es
# (DN + RADIO_ADD_OFFSET) / QUANTIFICATION_VALUE. Un metadato moderno al que le falte el offset (archivo truncado,
# cambio de formato) se calibraba antes como antiguo, con offset 0 y sin aviso: un DN de 1500 daba 0,15 en vez de 0,05.
# Ahora la lectura cae con un error que nombra el campo; `swir/correr.py` lo deja como escena «sin dato».

@pytest.mark.parametrize("baseline", ["04.00", "05.13", "10.00"])
def test_metadato_s2_moderno_sin_offset_falla_en_voz_alta(baseline):
    from swir.lector_s2 import parsear_metadato_producto
    with pytest.raises(ValueError, match="RADIO_ADD_OFFSET"):
        parsear_metadato_producto(_xml_producto(offset=None, baseline=baseline))


@pytest.mark.parametrize("banda,bid", [("B8A", 8), ("B11", 11), ("B12", 12)])
def test_metadato_s2_moderno_sin_offset_de_una_banda_usada_falla(banda, bid):
    """Truncado a medias: trae el offset de las otras bandas pero no el de una de las tres que se usan.

    Cada banda por separado (verificador de #1289): exigir el offset sólo en B11 no debe pasar.
    """
    from swir.lector_s2 import parsear_metadato_producto
    xml = _xml_producto().replace(f'<RADIO_ADD_OFFSET band_id="{bid}">-1000</RADIO_ADD_OFFSET>', "")
    assert f'band_id="{bid}"' not in xml and xml.count("<RADIO_ADD_OFFSET ") == 12
    with pytest.raises(ValueError, match=rf"RADIO_ADD_OFFSET de las bandas \[{bid}\]"):
        parsear_metadato_producto(xml)


def test_metadato_s2_reflectancia_de_dn_1500_moderno_y_antiguo():
    """Control de que el arreglo no cambia lo que ya estaba bien: 05.13 con -1000 da 0,05; 02.09 sin offset da 0,15."""
    from swir.lector_s2 import dn_a_reflectancia_s2, parsear_metadato_producto
    dn = np.array([[1500]], dtype=np.uint16)
    moderno = parsear_metadato_producto(_xml_producto())
    antiguo = parsear_metadato_producto(_xml_producto(offset=None, saturado="65535", baseline="02.09"))
    for bid in (8, 11, 12):
        assert moderno["offset"][bid] == -1000 and antiguo["offset"][bid] == 0
    assert dn_a_reflectancia_s2(dn, moderno["offset"][11], moderno["cuantificacion"])[0, 0] == pytest.approx(0.05)
    assert dn_a_reflectancia_s2(dn, antiguo["offset"][11], antiguo["cuantificacion"])[0, 0] == pytest.approx(0.15)


def test_dn_a_reflectancia_s2_usa_el_offset_del_metadato():
    from swir.lector_s2 import dn_a_reflectancia_s2
    dn = np.array([[0, 1000, 3500, 11000]], dtype=np.uint16)
    rho = dn_a_reflectancia_s2(dn, offset=-1000, cuantificacion=10000.0, nodata=0)
    assert rho.dtype == np.float32
    assert np.isnan(rho[0, 0])  # DN 0 es NODATA
    assert rho[0, 1:].tolist() == pytest.approx([0.0, 0.25, 1.0])
    # otro offset en el metadato da otro número: no está fijo en el código
    rho2 = dn_a_reflectancia_s2(dn, offset=0, cuantificacion=10000.0, nodata=0)
    assert rho2[0, 2] == pytest.approx(0.35)


def test_reflectancia_a_radiancia_s2():
    from swir.lector_s2 import reflectancia_a_radiancia_s2
    # L = rho * ESUN * U * cos(zenit) / pi, con U = 1 / d^2 (d en UA)
    rad = reflectancia_a_radiancia_s2(np.array([0.5], dtype=np.float32), esun=246.31, u=1.03, zenit_deg=60.0)
    assert rad[0] == pytest.approx(0.5 * 246.31 * 1.03 * 0.5 / math.pi, rel=1e-6)


def test_saturacion_s2_por_valor_del_metadato_y_por_mascara_l1a():
    from swir.lector_s2 import mascara_saturacion_s2
    dn = np.array([[32767, 5000, 65535]], dtype=np.uint16)
    assert mascara_saturacion_s2(dn, 32767).tolist() == [[True, False, False]]
    qa = np.array([[0, 1, 0]], dtype=np.uint8)
    assert mascara_saturacion_s2(dn, 32767, qa).tolist() == [[True, True, False]]
    assert mascara_saturacion_s2(dn, None).tolist() == [[False, False, False]]


def _xml_tile():
    filas = "".join("<VALUES>" + " ".join(str(20.0 + i + 0.1 * j) for j in range(3)) + "</VALUES>" for i in range(3))
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<n1:Level-1C_Tile_ID xmlns:n1="https://psd-15.sentinel2.eo.esa.int/PSD/S2_PDI_Level-1C_Tile_Metadata.xsd">
<n1:General_Info><SENSING_TIME metadataLevel="Standard">2026-12-08T14:49:13.027837Z</SENSING_TIME></n1:General_Info>
<n1:Geometric_Info><Tile_Geocoding metadataLevel="Brief"><HORIZONTAL_CS_CODE>EPSG:32719</HORIZONTAL_CS_CODE>
<Geoposition resolution="20"><ULX>600000</ULX><ULY>7500040</ULY><XDIM>20</XDIM><YDIM>-20</YDIM></Geoposition>
</Tile_Geocoding><Tile_Angles metadataLevel="Standard"><Sun_Angles_Grid><Zenith>
<COL_STEP unit="m">5000</COL_STEP><ROW_STEP unit="m">5000</ROW_STEP><Values_List>{filas}</Values_List></Zenith>
</Sun_Angles_Grid><Mean_Sun_Angle><ZENITH_ANGLE unit="deg">21.3116572570512</ZENITH_ANGLE>
<AZIMUTH_ANGLE unit="deg">93.6613112403356</AZIMUTH_ANGLE></Mean_Sun_Angle></Tile_Angles></n1:Geometric_Info>
</n1:Level-1C_Tile_ID>"""


def test_metadato_tile_s2_fecha_crs_y_zenit_interpolado():
    from swir.lector_s2 import parsear_metadato_tile, zenit_en
    t = parsear_metadato_tile(_xml_tile())
    assert t["fecha_utc"] == "2026-12-08T14:49:13Z"
    assert t["crs"] == "EPSG:32719"
    assert t["zenit_medio"] == pytest.approx(21.3116572570512)
    assert t["azimut_medio"] == pytest.approx(93.6613112403356)
    # nodo (fila 1, col 2) = 21.2, en x = ULX + 2*5000, y = ULY - 1*5000
    assert zenit_en(t, 610000.0, 7495040.0) == pytest.approx(21.2)
    # a medio camino entre (fila 0, col 0) = 20.0 y (fila 1, col 1) = 21.1
    assert zenit_en(t, 602500.0, 7497540.0) == pytest.approx((20.0 + 20.1 + 21.0 + 21.1) / 4)


def _poligono(lon0, lat0, lon1, lat1):
    return {"type": "Polygon", "coordinates": [[[lon0, lat0], [lon1, lat0], [lon1, lat1], [lon0, lat1], [lon0, lat0]]]}


def test_elegir_items_s2_una_tesela_por_toma_y_la_que_cubre_la_caja():
    from swir.lector_s2 import elegir_items
    lat, lon = LASCAR
    cands = [
        # misma toma, dos teselas: la del borde deja la caja a medias; gana la entera aunque la del borde sea más
        # nueva y su nombre ordene después
        {"id_escena": "A_zborde", "toma": "T1", "generacion": "2026-12-08T16:00:09Z",
         "geometria": _poligono(lon - 0.01, lat - 1, lon + 1, lat + 1)},
        {"id_escena": "A_entera", "toma": "T1", "generacion": "2026-12-08T16:00:00Z",
         "geometria": _poligono(lon - 1, lat - 1, lon + 1, lat + 1)},
        # otra toma reprocesada: queda la generación más nueva
        {"id_escena": "B_vieja", "toma": "T2", "generacion": "2026-12-03T10:00:00Z",
         "geometria": _poligono(lon - 1, lat - 1, lon + 1, lat + 1)},
        {"id_escena": "B_nueva", "toma": "T2", "generacion": "2026-12-04T10:00:00Z",
         "geometria": _poligono(lon - 1, lat - 1, lon + 1, lat + 1)},
        # una tesela que no contiene al volcán no entra
        {"id_escena": "C_fuera", "toma": "T3", "generacion": "2026-12-05T10:00:00Z",
         "geometria": _poligono(lon + 0.5, lat - 1, lon + 1, lat + 1)},
    ]
    elegidos = elegir_items(cands, lat, lon, semilado_km=5)
    assert sorted(e["id_escena"] for e in elegidos) == ["A_entera", "B_nueva"]
    solo_borde = elegir_items(cands[:1], lat, lon, semilado_km=5)
    assert [e["id_escena"] for e in solo_borde] == ["A_zborde"] and solo_borde[0]["caja_completa"] is False


def test_vecino_de_grilla_gruesa_60m_a_20m():
    from swir.lector_s2 import vecino_grilla_gruesa
    grueso = np.arange(16, dtype=np.uint8).reshape(4, 4)
    t60 = (600000.0, 60.0, 0.0, 7500040.0, 0.0, -60.0)
    # caja de 20 m que empieza en el píxel fino (1, 2): centro x = 600050, y = 7500010
    t20 = (600040.0, 20.0, 0.0, 7500020.0, 0.0, -20.0)
    fino = vecino_grilla_gruesa(grueso, t60, t20, (3, 6))
    assert fino.shape == (3, 6)
    # columnas finas: centros 600050, 600070, ..., 600150 -> (x - 600000) / 60 = 0,83 1,17 1,5 1,83 2,17 2,5
    assert fino[0].tolist() == [0, 1, 1, 1, 2, 2]
    # filas finas: centros 7500010, 7499990, 7499970 -> filas gruesas 0, 0, 1
    assert fino[:, 0].tolist() == [0, 0, 4]


# --------------------------------------------------------------------------------------------------------------------
# Landsat 8/9 Collection 2 nivel 1
# --------------------------------------------------------------------------------------------------------------------

MTL = """GROUP = LANDSAT_METADATA_FILE
  GROUP = PRODUCT_CONTENTS
    LANDSAT_PRODUCT_ID = "LC08_L1TP_233076_20261201_20261210_02_T1"
    PROCESSING_LEVEL = "L1TP"
    COLLECTION_CATEGORY = "T1"
  END_GROUP = PRODUCT_CONTENTS
  GROUP = IMAGE_ATTRIBUTES
    SPACECRAFT_ID = "LANDSAT_8"
    DATE_ACQUIRED = 2026-12-01
    SCENE_CENTER_TIME = "14:30:12.1234560Z"
    SUN_AZIMUTH = 80.12345678
    SUN_ELEVATION = 30.00000000
  END_GROUP = IMAGE_ATTRIBUTES
  GROUP = LEVEL1_RADIOMETRIC_RESCALING
    RADIANCE_MULT_BAND_6 = 1.5000E-03
    RADIANCE_ADD_BAND_6 = -7.50000
    RADIANCE_MULT_BAND_10 = 3.3420E-04
    RADIANCE_ADD_BAND_10 = 0.10000
    REFLECTANCE_MULT_BAND_6 = 2.0000E-05
    REFLECTANCE_ADD_BAND_6 = -0.100000
  END_GROUP = LEVEL1_RADIOMETRIC_RESCALING
  GROUP = LEVEL1_THERMAL_CONSTANTS
    K1_CONSTANT_BAND_10 = 774.8853
    K2_CONSTANT_BAND_10 = 1321.0789
  END_GROUP = LEVEL1_THERMAL_CONSTANTS
  GROUP = LEVEL1_PROCESSING_RECORD
    PROCESSING_LEVEL = "L1TP"
  END_GROUP = LEVEL1_PROCESSING_RECORD
END_GROUP = LANDSAT_METADATA_FILE
END
"""


def test_parsear_mtl_numeros_textos_y_grupos():
    from swir.lector_landsat import parsear_mtl, valor_mtl
    m = parsear_mtl(MTL)
    assert valor_mtl(m, "LANDSAT_PRODUCT_ID") == "LC08_L1TP_233076_20261201_20261210_02_T1"
    assert valor_mtl(m, "SUN_ELEVATION") == 30.0
    assert valor_mtl(m, "RADIANCE_MULT_BAND_10") == pytest.approx(3.342e-4)
    assert valor_mtl(m, "DATE_ACQUIRED") == "2026-12-01"
    assert m["LEVEL1_THERMAL_CONSTANTS"]["K2_CONSTANT_BAND_10"] == pytest.approx(1321.0789)
    # repetida con el mismo valor en dos grupos: se acepta
    assert valor_mtl(m, "PROCESSING_LEVEL") == "L1TP"
    with pytest.raises(KeyError):
        valor_mtl(m, "NO_EXISTE")


def test_parsear_mtl_rechaza_clave_repetida_con_valores_distintos():
    from swir.lector_landsat import parsear_mtl, valor_mtl
    m = parsear_mtl(MTL.replace('PROCESSING_LEVEL = "L1TP"\n  END_GROUP = LEVEL1_PROCESSING_RECORD',
                                'PROCESSING_LEVEL = "L1GT"\n  END_GROUP = LEVEL1_PROCESSING_RECORD'))
    with pytest.raises(ValueError):
        valor_mtl(m, "PROCESSING_LEVEL")
    assert valor_mtl(m, "PROCESSING_LEVEL", grupo="PRODUCT_CONTENTS") == "L1TP"


def test_fecha_landsat_del_mtl():
    from swir.lector_landsat import fecha_utc_mtl, parsear_mtl
    assert fecha_utc_mtl(parsear_mtl(MTL)) == "2026-12-01T14:30:12Z"


def test_dn_a_reflectancia_landsat_divide_por_seno_de_la_elevacion():
    from swir.lector_landsat import dn_a_reflectancia_landsat
    dn = np.array([[0, 10000, 30000]], dtype=np.uint16)
    rho = dn_a_reflectancia_landsat(dn, m=2e-5, a=-0.1, elev_sol_deg=30.0)
    assert np.isnan(rho[0, 0])  # DN 0 es relleno
    # (2e-5 * 10000 - 0.1) / sin(30°) = 0.1 / 0.5 = 0.2 ; con coseno daría 0.1155
    assert rho[0, 1] == pytest.approx(0.2, rel=1e-6)
    assert rho[0, 2] == pytest.approx(1.0, rel=1e-6)


def test_dn_a_radiancia_landsat_y_temperatura_de_brillo():
    from swir.lector_landsat import dn_a_radiancia_landsat, temperatura_brillo
    dn = np.array([[0, 20000]], dtype=np.uint16)
    rad = dn_a_radiancia_landsat(dn, ml=1.5e-3, al=-7.5)
    assert np.isnan(rad[0, 0]) and rad[0, 1] == pytest.approx(22.5)
    # temperatura de brillo: se invierte Planck a mano. Para T = 300 K, L = K1 / (exp(K2/T) - 1)
    k1, k2 = 774.8853, 1321.0789
    l300 = k1 / (math.exp(k2 / 300.0) - 1)
    tb = temperatura_brillo(np.array([l300, 0.0, -1.0, np.nan]), k1, k2)
    assert tb[0] == pytest.approx(300.0, abs=1e-6)
    assert np.isnan(tb[1:]).all()  # radiancia nula, negativa o sin dato no tiene temperatura


def test_bits_qa_landsat():
    from swir.lector_landsat import BIT_NUBE, BIT_RELLENO, BITS_RADSAT, bit
    assert BIT_NUBE == 3 and BIT_RELLENO == 0
    assert BITS_RADSAT == {"nir": 4, "swir1": 5, "swir2": 6}
    qa = np.array([[0b1000, 0b0010, 0b1001]], dtype=np.uint16)
    assert bit(qa, BIT_NUBE).tolist() == [[True, False, True]]
    radsat = np.array([[1 << 4, 1 << 5, 1 << 6, (1 << 11)]], dtype=np.uint16)
    assert bit(radsat, BITS_RADSAT["swir1"]).tolist() == [[False, True, False, False]]
    assert bit(radsat, BITS_RADSAT["swir2"]).tolist() == [[False, False, True, False]]


def test_describir_id_landsat():
    from swir.lector_landsat import describir_id
    assert describir_id("LC08_L1TP_233076_20261201_20261210_02_T1") == {
        "plataforma": "Landsat-8", "sensor": "OLI", "nivel": "L1TP", "categoria": "T1"}
    assert describir_id("LC09_L1GT_001076_20261203_20261203_02_RT") == {
        "plataforma": "Landsat-9", "sensor": "OLI", "nivel": "L1GT", "categoria": "RT"}
    with pytest.raises(ValueError):
        describir_id("LE07_L1TP_233076_20201201_20201210_02_T1")


@pytest.mark.parametrize("usuario,token", [("", "abc"), ("persona", ""), (None, None), ("  ", "abc"), ("persona", " 	")])
def test_credenciales_landsat_vacias_cortan_con_systemexit(monkeypatch, usuario, token):
    from swir.lector_landsat import credenciales
    for nombre, valor in (("USGS_USERNAME", usuario), ("USGS_M2M_TOKEN", token)):
        if valor is None:
            monkeypatch.delenv(nombre, raising=False)
        else:
            monkeypatch.setenv(nombre, valor)
    with pytest.raises(SystemExit) as e:
        credenciales()
    texto = str(e.value)
    assert "USGS_USERNAME" in texto and "USGS_M2M_TOKEN" in texto
    assert "abc" not in texto and "persona" not in texto  # nunca repite un valor


def test_credenciales_landsat_presentes(monkeypatch):
    from swir.lector_landsat import credenciales
    monkeypatch.setenv("USGS_USERNAME", "u")
    monkeypatch.setenv("USGS_M2M_TOKEN", "t")
    assert credenciales() == ("u", "t")


# --------------------------------------------------------------------------------------------------------------------
# Lo que corre en el CI: los lectores se importan sin rasterio ni pystac_client
# --------------------------------------------------------------------------------------------------------------------

def test_lectores_se_importan_sin_rasterio_ni_pystac():
    codigo = ("import sys; sys.modules['rasterio'] = None; sys.modules['pystac_client'] = None; "
              "import swir.lector_s2, swir.lector_landsat, swir.escena, swir.volcanes, swir.recorte; print('ok')")
    r = subprocess.run([sys.executable, "-c", codigo], cwd=RAIZ, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "ok"


def test_requirements_swir_con_versiones_fijas():
    lineas = [l.strip() for l in (RAIZ / "swir" / "requirements-swir.txt").read_text(encoding="utf-8").splitlines()
              if l.strip() and not l.strip().startswith("#")]
    nombres = {l.split("==")[0].lower() for l in lineas}
    assert {"rasterio", "pystac-client", "requests", "numpy", "pyproj", "pyyaml"} <= nombres
    assert all("==" in l for l in lineas), lineas
