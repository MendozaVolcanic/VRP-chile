"""S230: laboratorio NHI (píxeles calientes por intensidad de Sentinel-2 en un área sobre el cráter).

Dos preguntas del instrumento (GUIA_MAESTRA_AUDITORIAS.md §3):
1. Si las reglas del NHI estuvieran rotas (clases cruzadas, umbral cambiado, clase no exclusiva), ¿fallaría? Sí: los
   casos sintéticos caen cada uno en una sola clase elegida a mano desde el código GEE del NHI Tool, y una mutación
   de un umbral los mueve de clase (rojo registrado en el PR).
2. Si el instrumento estuviera muerto (máscara vacía, área sin píxeles), ¿se vería distinto? Sí: el área de 100 m
   tiene que tener entre 75 y 82 píxeles de 20 m y la suma de una clase conocida tiene que salir distinta de cero.
"""
import json
import math

import numpy as np
import pytest

from swir import nhi


def _b(v):
    return np.array([[float(v)]])


# ── Reglas del NHI Tool v1.5 (nhi_tool_source.js, líneas 191-214 para S2 y 149-162 para Landsat) ──

def test_s2_alta():
    m, a, e = nhi.clases_nhi_s2(_b(20), _b(12), _b(40), _b(30))
    assert (m[0, 0], a[0, 0], e[0, 0]) == (False, True, False)


def test_s2_media_baja():
    # 2,2 um > 1,6 um, pero 1,6 um < 0,86 um: sólo NHI_SWIR
    m, a, e = nhi.clases_nhi_s2(_b(20), _b(30), _b(10), _b(12))
    assert (m[0, 0], a[0, 0], e[0, 0]) == (True, False, False)


def test_s2_extrema():
    # ninguna de las dos y b1600 >= 70 con b703 < 70 (saturación en 1,6 um)
    m, a, e = nhi.clases_nhi_s2(_b(60), _b(200), _b(75), _b(5))
    assert (m[0, 0], a[0, 0], e[0, 0]) == (False, False, True)


def test_s2_extrema_borde_70_inclusive():
    m, a, e = nhi.clases_nhi_s2(_b(60), _b(200), _b(70), _b(5))
    assert e[0, 0]


def test_s2_roca_con_sol_no_es_caliente():
    m, a, e = nhi.clases_nhi_s2(_b(60), _b(80), _b(30), _b(10))
    assert not (m | a | e).any()


def test_s2_alta_exige_b703_bajo_70():
    # mismo píxel que test_s2_alta pero con 705 nm brillante (nube o nieve iluminada): ya no es alta
    m, a, e = nhi.clases_nhi_s2(_b(75), _b(12), _b(40), _b(30))
    assert not a[0, 0]


def test_s2_clases_exclusivas():
    rng = np.random.default_rng(0)
    b = [rng.uniform(0, 120, (60, 60)) for _ in range(4)]
    m, a, e = nhi.clases_nhi_s2(*b)
    assert m.any() and a.any() and e.any()
    assert not (m & a).any() and not (m & e).any() and not (a & e).any()


def test_landsat_reglas():
    m, a, e = nhi.clases_nhi_landsat(_b(20), _b(12), _b(40), _b(30))
    assert a[0, 0] and not m[0, 0]
    m, a, e = nhi.clases_nhi_landsat(_b(20), _b(30), _b(10), _b(12))
    assert m[0, 0] and not a[0, 0]
    m, a, e = nhi.clases_nhi_landsat(_b(60), _b(200), _b(74), _b(1))
    assert e[0, 0]
    m, a, e = nhi.clases_nhi_landsat(_b(60), _b(200), _b(73.9), _b(1))
    assert not e[0, 0]


# ── Radiancia TOA (NHI Tool, líneas 172-183: DN armonizado * ESUN * cos(cenit) / (pi * 10000 / U)) ──

def test_radiancia_toa_s2():
    dn = np.array([[0, 1000, 3000]])
    r = nhi.radiancia_toa_s2(dn, offset=-1000, cuantificacion=10000, esun=245.59, u=1.0289, zenit_deg=39.04)
    esperado = 2000 * 245.59 * math.cos(math.radians(39.04)) / (math.pi * 10000 / 1.0289)
    assert np.isnan(r[0, 0])          # DN 0 = sin dato
    assert r[0, 1] == 0.0             # el offset deja 0, no negativo
    assert r[0, 2] == pytest.approx(esperado, rel=1e-12)


# ── Área: círculo o caja sobre la grilla de la escena ──

def _grilla(n=40, paso=20.0):
    # UTM 19S, esquina noroeste en (240000, 5633000); centro del píxel (i, j): x0 + (j + 0.5) paso
    return (n, n), (paso, 0.0, 240000.0, 0.0, -paso, 5633000.0), "EPSG:32719"


def test_circulo_100_m_tiene_unos_80_pixeles():
    forma, t, crs = _grilla()
    lat, lon = nhi.xy_a_latlon(crs, 240000 + 400, 5633000 - 400)
    m = nhi.mascara_circulo(forma, t, crs, lat, lon, 100.0)
    assert 75 <= int(m.sum()) <= 82


def test_caja_semilado_100_m():
    forma, t, crs = _grilla()
    lat, lon = nhi.xy_a_latlon(crs, 240000 + 400, 5633000 - 400)
    m = nhi.mascara_caja(forma, t, crs, lat, lon, 100.0)
    assert int(m.sum()) == 100       # 10 x 10 píxeles de 20 m


def test_resumen_area_cuenta_y_suma_solo_dentro():
    forma, t, crs = _grilla()
    media = np.zeros(forma, bool); alta = np.zeros(forma, bool); extrema = np.zeros(forma, bool)
    alta[20, 20] = True; media[20, 21] = True; extrema[0, 0] = True      # la extrema queda fuera del área
    b1600 = np.full(forma, 5.0); b2200 = np.full(forma, 3.0)
    area = np.zeros(forma, bool); area[18:23, 18:23] = True
    valido = np.ones(forma, bool)
    r = nhi.resumen_area(media, alta, extrema, b1600, b2200, valido, area)
    assert r["n_media_baja"] == 1 and r["n_alta"] == 1 and r["n_extrema"] == 0 and r["n_total"] == 2
    assert r["n_pix_area"] == 25 and r["area_completa"] is True
    assert r["suma_b1600"] == pytest.approx(10.0) and r["suma_b2200"] == pytest.approx(6.0)


def test_resumen_area_incompleta():
    forma, t, crs = _grilla()
    z = np.zeros(forma, bool)
    area = np.zeros(forma, bool); area[0:3, 0:3] = True
    valido = np.ones(forma, bool); valido[0, 0] = False
    r = nhi.resumen_area(z, z, z, np.zeros(forma), np.zeros(forma), valido, area)
    assert r["area_completa"] is False


# ── Catálogo de Earth Search: ítems L1C que apuntan al bucket de L2A (2022-09 a 2023-07) ──

def test_href_l2a_se_corrige_a_l1c():
    h, corregido = nhi.href_l1c("s3://sentinel-s2-l2a/tiles/19/H/BS/2023/7/9/0/B12.jp2")
    assert h == "s3://sentinel-s2-l1c/tiles/19/H/BS/2023/7/9/0/B12.jp2" and corregido
    h, corregido = nhi.href_l1c("s3://sentinel-s2-l1c/tiles/19/H/BS/2024/2/2/0/B12.jp2")
    assert h.startswith("s3://sentinel-s2-l1c/") and not corregido
    with pytest.raises(ValueError):
        nhi.href_l1c("s3://otro-bucket/B12.jp2")


def test_metadato_producto_y_tesela():
    prod = """<x><QUANTIFICATION_VALUE unit="none">10000</QUANTIFICATION_VALUE>
      <RADIO_ADD_OFFSET band_id="4">-1000</RADIO_ADD_OFFSET><RADIO_ADD_OFFSET band_id="12">-1000</RADIO_ADD_OFFSET>
      <U>1.02888822608541</U>
      <SOLAR_IRRADIANCE bandId="4" unit="W/m²/µm">1424.64</SOLAR_IRRADIANCE>
      <SOLAR_IRRADIANCE bandId="12" unit="W/m²/µm">85.25</SOLAR_IRRADIANCE></x>"""
    p = nhi.parsear_producto(prod)
    assert p["U"] == pytest.approx(1.02888822608541) and p["cuantificacion"] == 10000
    assert p["irradiancia"][4] == 1424.64 and p["offset"][12] == -1000
    tes = "<a><Mean_Sun_Angle>\n <ZENITH_ANGLE unit=\"deg\">39.0429170495837</ZENITH_ANGLE></Mean_Sun_Angle></a>"
    assert nhi.parsear_cenit_tesela(tes) == pytest.approx(39.0429170495837)


# ── Serie del laboratorio (swir/laboratorio_nhi.py) ──

def _toma(id_, fecha, plat, tesela, n=0):
    return {"id": id_, "fecha_utc": fecha, "plataforma": plat, "tesela": tesela, "n_total": n}


def test_unir_tomas_una_por_toma_y_gana_la_tesela_del_area():
    from swir import laboratorio_nhi as lab
    previas = [_toma("S2A_18HYB_20240202_0_L1C", "2024-02-02T14:43:00Z", "sentinel-2a", "18HYB", 70)]
    nuevas = [_toma("S2A_19HBS_20240202_0_L1C", "2024-02-02T14:43:10Z", "sentinel-2a", "19HBS", 72),
              _toma("S2B_19HBS_20240204_0_L1C", "2024-02-04T14:33:00Z", "sentinel-2b", "19HBS", 64)]
    u = lab.unir_tomas(previas, nuevas, "19HBS")
    assert [t["id"] for t in u] == ["S2A_19HBS_20240202_0_L1C", "S2B_19HBS_20240204_0_L1C"]
    # idempotente: volver a unir lo mismo no cambia nada
    assert lab.unir_tomas(u, nuevas, "19HBS") == u


def test_png_rgb_es_png_valido_y_conserva_los_pixeles():
    import struct, zlib
    from swir import laboratorio_nhi as lab
    rgb = np.zeros((3, 4, 3), np.uint8); rgb[1, 2] = (232, 55, 27)
    b = lab.png_rgb(rgb)
    assert b[:8] == b"\x89PNG\r\n\x1a\n"
    w, h = struct.unpack(">II", b[16:24])
    assert (w, h) == (4, 3)
    i = b.index(b"IDAT"); n = struct.unpack(">I", b[i - 4:i])[0]
    crudo = zlib.decompress(b[i + 4:i + 4 + n])
    fila1 = crudo[1 * (1 + 12) + 1:(2) * (1 + 12)]
    assert tuple(fila1[6:9]) == (232, 55, 27)


def test_png_rgb_filtro_up_sin_perdida_en_imagen_al_azar():
    """S231: el PNG usa el filtro Up; deshacerlo (como cualquier lector de PNG) devuelve los mismos píxeles."""
    import struct, zlib
    from swir import laboratorio_nhi as lab
    rgb = np.random.default_rng(3).integers(0, 256, (17, 23, 3), dtype=np.uint8)
    b = lab.png_rgb(rgb)
    i = b.index(b"IDAT"); n = struct.unpack(">I", b[i - 4:i])[0]
    crudo = np.frombuffer(zlib.decompress(b[i + 4:i + 4 + n]), np.uint8).reshape(17, 1 + 23 * 3)
    assert set(crudo[:, 0]) == {2}
    out = np.zeros((17, 23 * 3), np.uint8)
    for k in range(17):
        out[k] = crudo[k, 1:] + (out[k - 1] if k else 0)
    assert np.array_equal(out.reshape(17, 23, 3), rgb)


def test_pintar_clases_respeta_colores_del_nhi_tool():
    from swir import laboratorio_nhi as lab
    fondo = np.zeros((2, 2, 3), np.uint8)
    m = np.array([[True, False], [False, False]]); a = np.array([[False, True], [False, False]])
    e = np.array([[False, False], [True, False]])
    out = lab.pintar_clases(fondo, m, a, e)
    assert tuple(out[0, 0]) == (230, 194, 0) and tuple(out[0, 1]) == (232, 55, 27) and tuple(out[1, 0]) == (155, 31, 168)
    assert tuple(out[1, 1]) == (0, 0, 0)


def test_cenit_solar_noche_y_dia_en_villarrica():
    import datetime as dt
    from swir import laboratorio_nhi as lab
    assert lab.cenit_solar(dt.datetime(2024, 2, 2, 6, 12), -39.42, -71.94) > 100     # 03:12 hora local
    assert lab.cenit_solar(dt.datetime(2024, 2, 2, 14, 43), -39.42, -71.94) < 45     # 11:43 hora local, verano


def test_vrp_vrp_chile_solo_noche_y_positivo(tmp_path):
    from swir import laboratorio_nhi as lab
    d = tmp_path / "data" / "mirova_equivalent"; d.mkdir(parents=True)
    recs = [{"datetime_utc": "2025-03-01 05:42", "vrp_mw": 1.5, "solar_zenith_deg": 120, "sensor": "VIIRS_SNPP", "distance_class": "summit"},
            {"datetime_utc": "2025-03-01 18:42", "vrp_mw": 2.5, "solar_zenith_deg": 40, "sensor": "VIIRS_SNPP"},
            {"datetime_utc": "2025-03-02 05:42", "vrp_mw": 0.0, "solar_zenith_deg": 120, "sensor": "VIIRS_SNPP"}]
    (d / "Villarrica.json").write_text(json.dumps({"records": recs}), encoding="utf-8")
    assert lab.vrp_vrp_chile("Villarrica", tmp_path) == [["2025-03-01 05:42", 1.5, "VIIRS_SNPP", "summit"]]


def test_config_areas_completas():
    from swir import laboratorio_nhi as lab
    ids = set()
    for a in lab.cargar_areas():
        for k in ("id", "volcan", "nombre", "lat", "lon", "forma", "recorte_m", "tesela", "desde", "fuente_centro"):
            assert k in a, (a.get("id"), k)
        assert a["forma"] in ("circulo", "caja")
        assert ("radio_m" in a) if a["forma"] == "circulo" else ("semilado_m" in a)
        assert a["id"] not in ids and a["id"] == a["id"].lower() and " " not in a["id"]
        ids.add(a["id"])


# ── Visor y contrato de datos ──
from pathlib import Path
import re as _re

RAIZ = Path(__file__).resolve().parent.parent


def test_visor_enlazado_desde_el_laboratorio_y_lee_su_carpeta():
    html = (RAIZ / "frontend" / "experimental" / "nhi.html").read_text(encoding="utf-8")
    js = (RAIZ / "frontend" / "experimental" / "nhi.js").read_text(encoding="utf-8")
    idx = (RAIZ / "frontend" / "experimental" / "index.html").read_text(encoding="utf-8")
    assert '<script src="nhi.js"></script>' in html
    assert 'href="nhi.html"' in idx
    assert 'const BASE = "../data/laboratorio_nhi/";' in js
    # el aviso de qué no se compara está en la página, no sólo en un documento
    assert "No se comparan valor a valor" in html


def test_campos_que_lee_el_visor_los_escribe_el_guion():
    """Regla de la etiqueta: cada campo t.<x> que el visor muestra de una toma lo produce procesar_toma."""
    js = (RAIZ / "frontend" / "experimental" / "nhi.js").read_text(encoding="utf-8")
    py = (RAIZ / "swir" / "laboratorio_nhi.py").read_text(encoding="utf-8") + (RAIZ / "swir" / "nhi.py").read_text(encoding="utf-8")
    leidos = set(_re.findall(r"\bt\.([a-z_0-9]+)", js)) | set(_re.findall(r'serieTomas\("([a-z_0-9]+)"\)', js))
    assert {"n_total", "n_alta", "n_media_baja", "n_extrema", "suma_b1600", "suma_b2200", "centro_px"} <= leidos
    for campo in leidos:
        assert f'"{campo}"' in py, f"el visor lee t.{campo} pero el guion no lo escribe"


def test_datos_publicados_cumplen_el_esquema():
    """Si hay datos en el árbol (en el repo siempre, desde la carga histórica), cada toma tiene sus dos PNG."""
    base = RAIZ / "data" / "laboratorio_nhi"
    series = sorted(base.glob("*/serie.json"))
    if not series:
        pytest.skip("sin data/laboratorio_nhi en este checkout (sparse)")
    for s in series:
        d = json.loads(s.read_text(encoding="utf-8"))
        # Un área sin tomas todavía (recién agregada, nubes) no debe frenar a las demás (verificador S231, V1).
        assert d["esquema"] == "lab-nhi-v1"
        ids = [t["id"] for t in d["tomas"]]
        assert len(ids) == len(set(ids))
        claves = [(t["fecha_utc"][:10], t["plataforma"]) for t in d["tomas"]]
        assert len(claves) == len(set(claves)), "una toma contada dos veces"
        for t in d["tomas"]:
            assert t["area_completa"] is True
            assert t["n_total"] == t["n_media_baja"] + t["n_alta"] + t["n_extrema"] <= t["n_pix_area"]
            assert (s.parent / "recortes" / f"{t['id']}.png").exists()
            # POR QUÉ: sin píxeles NHI la imagen sin pintar es igual a la pintada y se guarda una sola (png_sin_pintar false).
            assert (s.parent / "recortes" / f"{t['id']}_img.png").exists() == t["png_sin_pintar"]
            assert t["png_sin_pintar"] or t["n_total"] == 0, "toma con píxeles NHI sin su imagen sin pintar"
            assert t.get("sensor", "S2") in ("S2", "L8", "L9") and "frac_area_brillante" in t


# ── S230, verificador del PR #1394 (H4, H5): cada umbral y cada pieza con su propia prueba de borde ──
# Base: un píxel «alto» claro; cada caso cambia UNA condición justo al otro lado del umbral del código GEE.
ALTA = dict(b703=20.0, b800=12.0, b1600=40.0, b2200=30.0)
MEDIA = dict(b703=20.0, b800=30.0, b1600=10.0, b2200=12.0)


def _cls(**b):
    m, a, e = nhi.clases_nhi_s2(_b(b["b703"]), _b(b["b800"]), _b(b["b1600"]), _b(b["b2200"]))
    return bool(m[0, 0]), bool(a[0, 0]), bool(e[0, 0])


@pytest.mark.parametrize("cambio", [
    {"b800": 10.0, "b2200": 12.0},      # alta exige b800 > 10 (igual a 10 no)
    {"b703": 70.0},                     # alta exige b703 < 70
    # b2200 > 2 en alta no se puede aislar: con b800 > 10 y ND(2200, 800) > -0,3, b2200 ya supera 5,3 (mutación
    # equivalente, anotada en el PR).
])
def test_s2_alta_umbrales_de_borde(cambio):
    assert _cls(**ALTA)[1]
    assert not _cls(**{**ALTA, **cambio})[1]


def test_s2_alta_exige_corregistro_mayor_a_menos_0_3():
    # ND(2200, 800) = (b2200 - b800)/(b2200 + b800); con b800 = 25 y b2200 = 13 da -0,316 (falla) y con 14 da -0,282
    assert not _cls(b703=20, b800=25, b1600=40, b2200=13)[1]
    assert _cls(b703=20, b800=25, b1600=40, b2200=14)[1]


@pytest.mark.parametrize("cambio", [
    {"b703": 90.0},                     # media exige b703 < 90
    {"b800": 1.0, "b1600": 1.5, "b2200": 2.0},   # media exige b2200 > 2 (con 2,1 pasa: ver abajo)
    {"b2200": 9.9},                     # media exige NHI_SWIR > 0 (b2200 > b1600)
])
def test_s2_media_umbrales_de_borde(cambio):
    assert _cls(**MEDIA)[0]
    assert not _cls(**{**MEDIA, **cambio})[0]


def test_s2_media_admite_b703_entre_70_y_90():
    assert _cls(**{**MEDIA, "b703": 89.0})[0]


def test_s2_media_b2200_justo_sobre_2():
    assert _cls(**{**MEDIA, "b800": 1.0, "b1600": 1.5, "b2200": 2.1})[0]


def test_s2_media_exige_corregistro_mayor_a_menos_0_6():
    # b800 = 30: con b2200 = 7,5 ND da -0,6 justo (falla, la regla es >); con 7,6 da -0,596 (pasa)
    assert not _cls(b703=20, b800=30, b1600=7.0, b2200=7.4)[0]
    assert _cls(b703=20, b800=30, b1600=7.0, b2200=7.6)[0]


def test_s2_extrema_exige_b703_bajo_70():
    assert _cls(b703=69.9, b800=200, b1600=75, b2200=5)[2]
    assert not _cls(b703=70.0, b800=200, b1600=75, b2200=5)[2]


def test_landsat_umbrales_de_borde():
    def L(b400, b800, b1600, b2200):
        m, a, e = nhi.clases_nhi_landsat(_b(b400), _b(b800), _b(b1600), _b(b2200))
        return bool(m[0, 0]), bool(a[0, 0]), bool(e[0, 0])
    assert not L(20, 1.0, 1.9, 2.0)[1]            # alta exige b2200 > 2
    assert L(20, 1.0, 1.9, 2.1)[1]
    assert not L(70, 200, 80, 1)[2]               # extrema exige b400 < 70
    assert L(69.9, 200, 80, 1)[2]
    m, a, e = L(20, 12, 40, 50)                   # SWIR y SWNIR a la vez: sólo alta
    assert a and not m


def test_radiancia_recorta_negativos_a_cero():
    r = nhi.radiancia_toa_s2(np.array([[500]]), offset=-1000, cuantificacion=10000, esun=100, u=1, zenit_deg=0)
    assert r[0, 0] == 0.0


def test_circulo_cuenta_exacta_con_centros_de_pixel():
    # Centro del área en una esquina de píxel: los centros quedan a ±10, ±30, ±50, ±70, ±90 m. Cuenta independiente.
    forma, t, crs = _grilla()
    lat, lon = nhi.xy_a_latlon(crs, 240000 + 400, 5633000 - 400)
    m = nhi.mascara_circulo(forma, t, crs, lat, lon, 100.0)
    offs = [-90, -70, -50, -30, -10, 10, 30, 50, 70, 90]
    esperado = sum(1 for x in offs for y in offs if x * x + y * y <= 100 * 100)
    assert int(m.sum()) == esperado


def test_resumen_media_y_validez_dentro_del_area():
    forma, t, crs = _grilla()
    z = np.zeros(forma, bool)
    media = z.copy(); media[0, 0] = True; media[20, 20] = True           # una fuera, una dentro
    alta = z.copy(); alta[20, 21] = True
    valido = np.ones(forma, bool); valido[20, 21] = False               # la alta es inválida
    area = z.copy(); area[18:23, 18:23] = True
    r = nhi.resumen_area(media, alta, z, np.ones(forma), np.ones(forma), valido, area)
    assert (r["n_media_baja"], r["n_alta"], r["n_total"]) == (1, 0, 1)


def test_fraccion_705_brillante():
    area = np.ones((2, 2), bool); valido = np.ones((2, 2), bool)
    b703 = np.array([[69.9, 70.0], [10.0, 200.0]])
    assert nhi.fraccion_705_brillante(b703, area, valido) == 0.5


def test_bandas_del_lector():
    from swir import laboratorio_nhi as lab
    # asset de Earth Search e índice de banda del metadato L1C (bandId: B1=0 ... B8A=8, B11=11, B12=12)
    assert lab.BANDAS == {"b703": ("rededge1", 4), "b800": ("nir08", 8), "b1600": ("swir16", 11), "b2200": ("swir22", 12)}


def test_centro_en_pixeles():
    from swir import laboratorio_nhi as lab
    t = (1000.0, 20.0, 0.0, 5000.0, 0.0, -20.0)
    assert lab.centro_en_pixeles(t, 1310.0, 4690.0) == [15.5, 15.5]
    assert lab.centro_en_pixeles(t, 1000.0, 4980.0) == [0.0, 1.0]       # al sur es fila mayor


def test_unir_tomas_dos_plataformas_el_mismo_dia_quedan():
    from swir import laboratorio_nhi as lab
    a = _toma("S2A_19HBS_20240202_0_L1C", "2024-02-02T14:43:00Z", "sentinel-2a", "19HBS")
    c = _toma("S2C_19HBS_20240202_0_L1C", "2024-02-02T14:53:00Z", "sentinel-2c", "19HBS")
    assert len(lab.unir_tomas([], [a, c], "19HBS")) == 2


def test_tabla_de_mirova_solo_de_noche(tmp_path):
    from swir import laboratorio_nhi as lab
    (tmp_path / "latest_consolidado.csv").write_text(
        "Fecha_Satelite_UTC,Volcan,Sensor,VRP_MW\n2026-04-10 05:36:01,Villarrica,VIIRS375,1.2\n"
        "2026-04-10 19:36:01,Villarrica,VIIRS375,75.5\n2026-04-11 05:36:01,Villarrica,VIIRS375,0\n", encoding="utf-8")
    assert lab.vrp_mirova_tabla("Villarrica", -39.42, -71.94, tmp_path) == [["2026-04-10 05:36", 1.2, "VIIRS375"]]


def test_fila_toma_trae_todo_lo_que_lee_el_visor():
    """H5: no una búsqueda de texto: arma una fila real con armar_fila y revisa cada campo t.<x> que usa nhi.js."""
    from swir import laboratorio_nhi as lab
    js = (RAIZ / "frontend" / "experimental" / "nhi.js").read_text(encoding="utf-8")
    leidos = set(_re.findall(r"\bt\.([a-z_0-9]+)", js)) | set(_re.findall(r'serieTomas\("([a-z_0-9]+)"\)', js))
    r = nhi.resumen_area(*(np.zeros((3, 3), bool),) * 3, np.zeros((3, 3)), np.zeros((3, 3)), np.ones((3, 3), bool), np.ones((3, 3), bool))
    r["frac_area_brillante"] = 0.0; r["banda_brillo"] = "B5 705 nm"; r["png_sin_pintar"] = False; r["variantes"] = {}   # de procesar_radiancias
    meta = {"producto": "P", "cenit_solar_deg": 40.0, "href_l2a_corregido": False, "centro_px": [1.5, 1.5], "pixel_m": 20.0}
    fila = lab.armar_fila("S2A_19HBS_20240202_0_L1C", {"datetime": "2024-02-02T14:43:55.1Z", "platform": "sentinel-2a",
                                                       "eo:cloud_cover": 10.0}, meta, r, (3, 3))
    faltan = sorted(c for c in leidos if c not in fila)
    assert not faltan, f"el visor lee campos que la fila no trae: {faltan}"


def test_borrar_recortes_huerfanos(tmp_path):
    from swir import laboratorio_nhi as lab
    d = tmp_path / "recortes"; d.mkdir()
    for n in ("A.png", "A_img.png", "B.png", "B_img.png"):
        (d / n).write_bytes(b"x")
    assert lab.borrar_recortes_huerfanos(tmp_path, {"A"}) == 2
    assert sorted(p.name for p in d.iterdir()) == ["A.png", "A_img.png"]


def test_visor_es_nube_en_node():
    """Lógica del visor (no observable) corrida en node, si está (los runners de GitHub lo traen)."""
    import shutil, subprocess
    if not shutil.which("node"):
        pytest.skip("sin node")
    js = (RAIZ / "frontend" / "experimental" / "nhi.js").read_text(encoding="utf-8")
    ini = js.index("const NUBE_PCT"); fin = js.index("function fecha(")
    prueba = js[ini:fin] + """
const c = [esNube({n_total:0, frac_area_brillante:0.5}), esNube({n_total:0, frac_area_brillante:0.49}),
  esNube({n_total:3, frac_area_brillante:1}), esNube({n_total:0, nubes_escena_pct:60}),
  esNube({n_total:0, nubes_escena_pct:40}), esNube({n_total:0, frac_area_brillante:null, nubes_escena_pct:60})];
console.log(JSON.stringify(c));"""
    out = subprocess.run(["node", "-e", prueba], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    assert json.loads(out.stdout) == [True, False, False, True, False, True]


def test_s2_media_exige_nhi_swir_estrictamente_positivo():
    # b2200 igual a b1600: NHI_SWIR = 0, no es fuente caliente (la regla GEE es gt(0))
    assert not _cls(b703=20, b800=1.0, b1600=10.0, b2200=10.0)[0]


# ── Verificador 2 del PR #1394 (gravedad 3): correr_area y procesar_radiancias con prueba propia ──
AREA_PRUEBA = {"id": "prueba", "volcan": "Villarrica", "nombre": "prueba", "lat": None, "lon": None, "forma": "circulo",
               "radio_m": 100, "recorte_m": 300, "tesela": "19HBS", "desde": "2024-01-01", "fuente_centro": "sintético"}


def _area_y_escena():
    forma, t, crs = (30, 30), (240000.0, 20.0, 0.0, 5633000.0, 0.0, -20.0), "EPSG:32719"
    lat, lon = nhi.xy_a_latlon(crs, 240300.0, 5632700.0)              # centro del recorte
    area = {**AREA_PRUEBA, "lat": lat, "lon": lon}
    rad = {b: np.full(forma, v) for b, v in (("b703", 20.0), ("b800", 30.0), ("b1600", 10.0), ("b2200", 5.0))}
    rad["b800"][14:16, 14:16] = 12.0; rad["b1600"][14:16, 14:16] = 40.0; rad["b2200"][14:16, 14:16] = 30.0   # 4 altas
    return area, rad, t, crs


def test_procesar_radiancias_cuenta_escribe_png_y_fila(tmp_path):
    from swir import laboratorio_nhi as lab
    area, rad, t, crs = _area_y_escena()
    meta = {"producto": "P", "cenit_solar_deg": 40.0, "href_l2a_corregido": False,
            "centro_px": lab.centro_en_pixeles(t, 240300.0, 5632700.0), "pixel_m": 20.0}
    fila = lab.procesar_radiancias("S2A_19HBS_20240202_0_L1C", {"datetime": "2024-02-02T14:43:55Z", "platform": "sentinel-2a",
                                   "eo:cloud_cover": 5.0}, rad, t, crs, meta, area, tmp_path)
    assert (fila["n_alta"], fila["n_media_baja"], fila["n_extrema"], fila["n_total"]) == (4, 0, 0, 4)
    assert fila["suma_b1600"] == pytest.approx(160.0) and fila["frac_area_brillante"] == 0.0
    assert fila["centro_px"] == [15.0, 15.0] and fila["area_completa"] is True
    for n in ("S2A_19HBS_20240202_0_L1C.png", "S2A_19HBS_20240202_0_L1C_img.png"):
        assert (tmp_path / "recortes" / n).read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


class _Item:
    def __init__(self, id_, fecha, plat):
        self.id = id_; self.properties = {"datetime": fecha, "platform": plat, "eo:cloud_cover": 0.0}


def test_correr_area_ids_vistos_huerfanos_y_sin_commit_vacio(tmp_path, monkeypatch):
    from swir import laboratorio_nhi as lab
    area, rad, t, crs = _area_y_escena()
    items = [_Item("S2A_19HBS_20240202_0_L1C", "2024-02-02T14:43:55Z", "sentinel-2a"),
             _Item("S2A_19HBS_20240202_1_L1C", "2024-02-02T14:44:01Z", "sentinel-2a"),     # duplicado de la misma toma
             _Item("S2B_19HBS_20240204_0_L1C", "2024-02-04T14:33:00Z", "sentinel-2b")]
    llamadas = []

    def leer_falso(item, area_, cache):
        llamadas.append(item.id)
        return rad, t, crs, {"producto": "P", "cenit_solar_deg": 40.0, "href_l2a_corregido": False,
                             "centro_px": [15.0, 15.0], "pixel_m": 20.0}
    monkeypatch.setattr(lab, "buscar", lambda a, d, h: list(items))
    monkeypatch.setattr(lab, "leer_toma", leer_falso)
    serie, err, n = lab.correr_area(area, "2024-01-01", "2024-03-01", raiz=tmp_path, hilos=1)
    assert n == 3 and not err
    assert [x["id"] for x in serie["tomas"]] == ["S2A_19HBS_20240202_0_L1C", "S2B_19HBS_20240204_0_L1C"]
    rec = tmp_path / "data" / "laboratorio_nhi" / "prueba" / "recortes"
    assert not list(rec.glob("S2A_19HBS_20240202_1_L1C*")), "PNG huérfano del duplicado"
    ruta = tmp_path / "data" / "laboratorio_nhi" / "prueba" / "serie.json"
    d = json.loads(ruta.read_text(encoding="utf-8")); d["generado_utc"] = "2000-01-01T00:00:00Z"   # hora vieja
    ruta.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    antes = ruta.read_bytes()
    llamadas.clear()
    lab.correr_area(area, "2024-01-01", "2024-03-01", raiz=tmp_path, hilos=1)
    assert llamadas == [], "una toma ya vista (también el duplicado descartado) se volvió a bajar"
    assert ruta.read_bytes() == antes, "sin tomas nuevas la serie cambió (commit vacío)"


def test_workflow_no_toca_lo_operacional():
    """El flujo del laboratorio sólo escribe data/laboratorio_nhi: no agrega nada de data/mirova_equivalent ni usa
    credenciales (Sentinel-2 L1C es público; el token del NRT no debe aparecer)."""
    import yaml
    ruta = RAIZ / ".github" / "workflows" / "laboratorio-nhi.yml"
    texto = ruta.read_text(encoding="utf-8")
    wf = yaml.safe_load(texto)
    assert "on" in wf, "Norway Problem: 'on' tiene que ir entre comillas"
    pasos = wf["jobs"]["serie"]["steps"]
    adds = [l.strip() for p in pasos for l in str(p.get("run", "")).splitlines() if l.strip().startswith("git add")]
    assert adds == ["git add data/laboratorio_nhi"], adds
    for prohibido in ("EARTHDATA", "data/mirova_equivalent/", "pipeline/"):
        assert prohibido not in "".join(str(p.get("run", "")) + str(p.get("env", "")) for p in pasos), prohibido
    assert "EARTHDATA" not in texto and "TOKEN_NRT" not in texto
    assert "secrets" not in str(wf["jobs"]["serie"].get("env", ""))
    # S231: el único secreto es el de USGS (Landsat), y sólo en el paso que corre la serie.
    usados = sorted(set(_re.findall(r"secrets\.([A-Za-z0-9_]+)", texto)))
    assert usados == ["USGS_M2M_TOKEN", "USGS_USERNAME"], usados
    con_secretos = [p.get("name") for p in pasos if "secrets." in str(p.get("env", "")) + str(p.get("run", ""))]
    assert len(con_secretos) == 1 and "swir.laboratorio_nhi" in str(next(p for p in pasos if p.get("name") == con_secretos[0])["run"])


# ── S231: Landsat 8/9 y áreas agrupadas (Cordón Caulle) ──
def test_recortar_toma_la_subventana_del_area_en_la_misma_grilla():
    from swir import laboratorio_nhi as lab
    area, rad, t, crs = _area_y_escena()                  # 30 x 30 píxeles de 20 m, área al centro
    grande = {b: np.pad(v, 10, constant_values=7.0) for b, v in rad.items()}          # ventana de grupo, 50 x 50
    tg = (t[0] - 200.0, 20.0, 0.0, t[3] + 200.0, 0.0, -20.0)
    sub, ts, centro = lab.recortar(grande, tg, crs, area["lat"], area["lon"], 300)
    assert ts == pytest.approx(t) and centro == [15.0, 15.0]
    for b in rad:
        assert np.array_equal(sub[b], rad[b])
    assert lab.recortar(rad, t, crs, area["lat"], area["lon"], 400) is None, "fuera de la ventana leída"


def test_lugar_de_grupo_cubre_todas_las_areas():
    from swir import laboratorio_nhi as lab
    areas = [a for a in lab.cargar_areas() if a["volcan"] == "PuyehueCordonCaulle"]
    assert len(areas) == 5 and len({a["tesela"] for a in areas}) == 1
    g = lab.lugar_de_grupo(areas)
    import math
    for a in areas:
        dy = abs(a["lat"] - g["lat"]) * 111_320.0
        dx = abs(a["lon"] - g["lon"]) * 111_320.0 * math.cos(math.radians(g["lat"]))
        assert max(dx, dy) + a["recorte_m"] + lab.MARGEN_M <= g["recorte_m"] + 1
    # S231: un solo grupo de varias áreas (las 5 de Cordón Caulle); cada otro volcán es un grupo de una.
    tam = sorted(len(x) for x in lab.grupos(lab.cargar_areas()))
    assert tam[-1] == 5 and set(tam[:-1]) == {1}, tam
    # En la grilla UTM 19 S (girada unos 2 grados ahí) cada recorte cae dentro de la ventana del grupo.
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32719", always_xy=True)
    gx, gy = tr.transform(g["lon"], g["lat"])
    for a in areas:
        x, y = tr.transform(a["lon"], a["lat"])
        assert max(abs(x - gx), abs(y - gy)) + a["recorte_m"] + 2 * 30 <= g["recorte_m"], a["id"]


def test_caulle_cinco_areas_con_los_centros_y_radios_del_laboratorio_de_areas():
    """Mismos centros y radios que config/areas_laboratorio.yaml (cráter: vent de volcanoes.yaml y radio_crater_km)."""
    import yaml
    from swir import laboratorio_nhi as lab
    cfg = yaml.safe_load((RAIZ / "config" / "areas_laboratorio.yaml").read_text(encoding="utf-8"))["volcanes"]["PuyehueCordonCaulle"]
    areas = {a["id"]: a for a in lab.cargar_areas() if a["volcan"] == "PuyehueCordonCaulle"}
    campos = {"caulle_azufral": "El Azufral", "caulle_sopas": "Las Sopas", "caulle_venados": "Los Venados", "caulle_trahuilco": "Trahuilco"}
    for aid, nombre in campos.items():
        g = next(x for x in cfg["geotermia"] if x["nombre"] == nombre)
        assert (areas[aid]["lat"], areas[aid]["lon"], areas[aid]["radio_m"]) == (g["lat"], g["lon"], round(g["radio_km"] * 1000))
    assert areas["caulle_crater"]["radio_m"] == round(cfg["radio_crater_km"] * 1000)
    assert (areas["caulle_crater"]["lat"], areas["caulle_crater"]["lon"]) == (-40.525499, -72.146137)
    for a in areas.values():
        assert a["recorte_m"] > a["radio_m"]


class _ClienteFalso:
    def __init__(self): self.pedidos = []
    def urls(self, entity_id, display_id, sufijos):
        self.pedidos.append(sorted(sufijos.values()))
        return {n: f"https://firmada.invalid/{n}?x-firma=SECRETO" for n in sufijos}
    def salir(self): pass
    def entrar(self): pass


MTL = """GROUP = LANDSAT_METADATA_FILE
  GROUP = PRODUCT_CONTENTS
    LANDSAT_PRODUCT_ID = "LC09_L1TP_233087_20240203_20240203_02_T1"
  END_GROUP = PRODUCT_CONTENTS
  GROUP = IMAGE_ATTRIBUTES
    DATE_ACQUIRED = 2024-02-03
    SCENE_CENTER_TIME = "14:35:10.1234Z"
    SUN_ELEVATION = 55.0
  END_GROUP = IMAGE_ATTRIBUTES
  GROUP = LEVEL1_RADIOMETRIC_RESCALING
""" + "".join(f"    RADIANCE_MULT_BAND_{b} = 0.01\n    RADIANCE_ADD_BAND_{b} = -1.0\n" for b in (1, 5, 6, 7)) + """  END_GROUP = LEVEL1_RADIOMETRIC_RESCALING
END_GROUP = LANDSAT_METADATA_FILE
"""


def test_leer_toma_landsat_radiancia_ml_al_y_metadatos(monkeypatch):
    from swir import laboratorio_nhi as lab
    from swir import lector_landsat as ll
    t = (240000.0, 30.0, 0.0, 5633000.0, 0.0, -30.0)
    leidas = []

    def ventana(url, nombre, v, lat=None, lon=None, semilado_km=None):
        leidas.append(nombre)
        assert v is not None or semilado_km == pytest.approx(0.36)
        dn = np.full((20, 20), 1100, dtype=np.uint16); dn[0, 0] = 0                       # un relleno
        return dn, (v or {"transform": t, "_grilla": t}), "EPSG:32719"
    monkeypatch.setattr(ll, "_leer_ventana_url", ventana)
    monkeypatch.setattr(ll, "_bajar_mtl", lambda url, i: MTL)
    item = {"id_escena": "LC09_L1TP_233087_20240203_20240203_02_T1", "entity_id": "E", "nubosidad_escena": 12.0}
    cli = _ClienteFalso()
    rad, tr, crs, meta, props = lab.leer_toma_landsat(item, {"lat": -39.42, "lon": -71.94, "recorte_m": 360}, cli)
    assert leidas == ["B1", "B5", "B6", "B7", "QA_PIXEL"]
    assert cli.pedidos == [sorted(["_B1.TIF", "_B5.TIF", "_B6.TIF", "_B7.TIF", "_QA_PIXEL.TIF", "_MTL.txt"])]
    assert rad["b2200"][1, 1] == pytest.approx(10.0) and np.isnan(rad["b2200"][0, 0])       # 0,01 * 1100 - 1
    assert meta["sensor"] == "L9" and meta["pixel_m"] == 30.0 and meta["tesela"] == "233087" and meta["categoria"] == "T1"
    assert meta["cenit_solar_deg"] == pytest.approx(35.0)
    assert props == {"datetime": "2024-02-03T14:35:10Z", "platform": "landsat-9", "eo:cloud_cover": 12.0}


def test_landsat_reglas_y_fila_con_pixel_de_30_m(tmp_path):
    from swir import laboratorio_nhi as lab
    forma, t, crs = (20, 20), (240000.0, 30.0, 0.0, 5633000.0, 0.0, -30.0), "EPSG:32719"
    lat, lon = nhi.xy_a_latlon(crs, 240300.0, 5632700.0)
    area = {**AREA_PRUEBA, "lat": lat, "lon": lon}
    rad = {b: np.full(forma, v) for b, v in (("b400", 20.0), ("b800", 30.0), ("b1600", 10.0), ("b2200", 1.0))}
    rad["b800"][9:11, 9:11] = 12.0; rad["b1600"][9:11, 9:11] = 40.0; rad["b2200"][9:11, 9:11] = 30.0    # 4 altas
    rad["b400"][0:5, :] = 90.0                       # banda costera brillante fuera del área
    meta = {"producto": "P", "cenit_solar_deg": 35.0, "href_l2a_corregido": False, "pixel_m": 30.0, "sensor": "L9",
            "tesela": "233087", "categoria": "T1", "centro_px": lab.centro_en_pixeles(t, 240300.0, 5632700.0)}
    fila = lab.procesar_radiancias("LC09_L1TP_233087_20240203_20240203_02_T1", {"datetime": "2024-02-03T14:35:10Z",
                                   "platform": "landsat-9", "eo:cloud_cover": 1.0}, rad, t, crs, meta, area, tmp_path)
    assert (fila["n_alta"], fila["n_total"]) == (4, 4) and fila["sensor"] == "L9" and fila["tesela"] == "233087"
    assert fila["banda_brillo"] == "B1 443 nm" and fila["frac_area_brillante"] == 0.0 and fila["png_sin_pintar"] is True
    # un círculo de 100 m tiene unos 35 píxeles de 30 m (pi * 100^2 / 900) contra unos 80 de 20 m
    assert 28 <= fila["n_pix_area"] <= 40


def test_sin_pixeles_nhi_se_guarda_una_sola_imagen(tmp_path):
    from swir import laboratorio_nhi as lab
    area, rad, t, crs = _area_y_escena()
    rad["b2200"][:] = 1.0                                                          # nada caliente
    meta = {"producto": "P", "cenit_solar_deg": 40.0, "href_l2a_corregido": False, "pixel_m": 20.0, "centro_px": [15.0, 15.0]}
    fila = lab.procesar_radiancias("S2A_19HBS_X", {"datetime": "2024-02-02T14:43:55Z", "platform": "sentinel-2a"}, rad, t, crs, meta, area, tmp_path)
    assert fila["n_total"] == 0 and fila["png_sin_pintar"] is False
    assert sorted(p.name for p in (tmp_path / "recortes").iterdir()) == ["S2A_19HBS_X.png"]


def test_unir_tomas_landsat_prefiere_t1_sobre_rt():
    from swir import laboratorio_nhi as lab
    rt = {"id": "LC09_L1TP_233087_20240203_20240203_02_RT", "fecha_utc": "2024-02-03T14:35:10Z", "plataforma": "landsat-9",
          "tesela": "233087", "categoria": "RT"}
    t1 = {**rt, "id": "LC09_L1TP_233087_20240203_20240220_02_T1", "categoria": "T1"}
    s2 = {"id": "S2A_19HBS_20240203_0_L1C", "fecha_utc": "2024-02-03T14:43:55Z", "plataforma": "sentinel-2a", "tesela": "19HBS"}
    assert [x["id"] for x in lab.unir_tomas([rt, s2], [t1], "19HBS")] == [t1["id"], s2["id"]]


def test_correr_grupo_una_lectura_por_toma_para_todas_las_areas(tmp_path, monkeypatch):
    from swir import laboratorio_nhi as lab
    area, rad, t, crs = _area_y_escena()
    a1 = {**area, "id": "uno", "recorte_m": 200, "radio_m": 60}
    a2 = {**area, "id": "dos", "recorte_m": 300}
    items = [_Item("S2A_19HBS_20240202_0_L1C", "2024-02-02T14:43:55Z", "sentinel-2a")]
    llamadas = []

    def leer_falso(item, lugar, cache):
        llamadas.append(lugar)
        return rad, t, crs, {"producto": "P", "cenit_solar_deg": 40.0, "href_l2a_corregido": False, "pixel_m": 20.0, "sensor": "S2"}
    monkeypatch.setattr(lab, "buscar", lambda a, d, h: list(items))
    monkeypatch.setattr(lab, "leer_toma", leer_falso)
    res, n, fallo = lab.correr_grupo([a1, a2], "2024-01-01", "2024-03-01", raiz=tmp_path, hilos=1)
    assert n == 1 and not fallo and len(llamadas) == 1
    assert res["uno"][0]["tomas"][0]["recorte_px"] == [20, 20] and res["dos"][0]["tomas"][0]["recorte_px"] == [30, 30]
    assert res["uno"][0]["tomas"][0]["centro_px"] == [10.0, 10.0]


def test_correr_grupo_landsat_falla_de_busqueda_es_ruidosa_y_no_borra_s2(tmp_path, monkeypatch):
    from swir import laboratorio_nhi as lab
    area, rad, t, crs = _area_y_escena()
    monkeypatch.setattr(lab, "buscar", lambda a, d, h: [])
    def caido(*a, **k): raise RuntimeError("M2M scene-search: HTTP 503")
    monkeypatch.setattr(lab, "buscar_landsat", caido)
    res, n, fallo = lab.correr_grupo([area], "2024-01-01", "2024-03-01", raiz=tmp_path, sensores=("s2", "landsat"), cliente=_ClienteFalso())
    assert fallo is True and res["prueba"][1][0][0] == "busqueda-landsat"


def test_main_rechaza_un_sensor_desconocido(monkeypatch):
    """La credencial ausente ya no corta todo: ver test_v4_sin_credencial_usgs_sentinel2_sigue_y_termina_en_rojo."""
    from swir import laboratorio_nhi as lab
    monkeypatch.setattr(lab, "correr_grupo", lambda *a, **k: pytest.fail("no debió correr"))
    assert lab.main(["--dias", "1", "--sensores", "radar"]) == 2


def test_visor_por_area_y_sensor_en_node():
    """Hectáreas: un píxel de 30 m pesa 2,25 veces uno de 20 m; la imagen sin pintar cae a la pintada si no existe."""
    import shutil, subprocess
    if not shutil.which("node"):
        pytest.skip("sin node")
    js = (RAIZ / "frontend" / "experimental" / "nhi.js").read_text(encoding="utf-8")
    ini = js.index("const NUBE_PCT"); fin = js.index("async function pintarMosaico")
    prueba = js[ini:fin].replace("const BASE", "var _b") + """
const BASE = "B/"; estado.area = "a";
estado.unidad = "ha";
const c = [porArea({pixel_m: 30}, 4), porArea({pixel_m: 20}, 9), radPorArea({pixel_m: 30}, 10), esLandsat({sensor: "L8"}),
  esLandsat({}), urlRecorte({id: "X", png_sin_pintar: false}, true), urlRecorte({id: "X", png_sin_pintar: true}, true),
  urlRecorte({id: "X"}, true)];
estado.unidad = "px"; c.push(porArea({pixel_m: 30}, 4));
console.log(JSON.stringify(c));"""
    out = subprocess.run(["node", "-e", prueba], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    assert json.loads(out.stdout) == [0.36, 0.36, 9.0, True, False, "B/a/recortes/X.png", "B/a/recortes/X_img.png",
                                      "B/a/recortes/X_img.png", 4]


def test_elegir_escenas_una_por_paso_t1_antes_que_rt_y_salta_lo_ya_leido():
    from swir import laboratorio_nhi as lab
    def e(i): return {"id_escena": i, "fecha": i.split("_")[3], "categoria": i.split("_")[6]}
    esc = [e("LC08_L1TP_232088_20240114_20240123_02_T1"), e("LC08_L1TP_232087_20240114_20240123_02_T1"),
           e("LC09_L1TP_232087_20240122_20240122_02_RT"), e("LC09_L1TP_232087_20240122_20240130_02_T1"),
           e("LC09_L1TP_233087_20240113_20240113_02_T1")]
    ya = [{"fecha_utc": "2024-01-13T14:40:00Z", "plataforma": "landsat-9", "categoria": "T1"}]
    elegidas, repetidas = lab.elegir_escenas(esc, ya)
    assert [x["id_escena"] for x in elegidas] == ["LC08_L1TP_232087_20240114_20240123_02_T1", "LC09_L1TP_232087_20240122_20240130_02_T1"]
    assert repetidas == {"LC08_L1TP_232088_20240114_20240123_02_T1", "LC09_L1TP_232087_20240122_20240122_02_RT",
                         "LC09_L1TP_233087_20240113_20240113_02_T1"}


def test_reintento_landsat_no_renueva_la_sesion_compartida_por_un_500(monkeypatch):
    """S231: renovar la sesión M2M en cada reintento cortaba a los otros hilos y terminaba en RATE_LIMIT_USER_AUTH."""
    from swir import laboratorio_nhi as lab

    class Cli(_ClienteFalso):
        def __init__(self): super().__init__(); self.renovaciones = 0
        def entrar(self): self.renovaciones += 1
    cli = Cli(); n = {"k": 0}

    def falla(item, areas, cache, carpetas, cliente):
        n["k"] += 1
        raise RuntimeError("M2M download-request: HTTP 500" if n["k"] < 3 else "M2M scene-search: AUTH_INVALID")
    monkeypatch.setattr(lab, "procesar_toma", falla)
    monkeypatch.setattr(lab.time, "sleep", lambda s: None)
    with pytest.raises(RuntimeError):
        lab.procesar_toma_con_reintentos({"entity_id": "E"}, [], None, {}, cli, intentos=4)
    assert n["k"] == 4 and cli.renovaciones == 1


def test_main_con_usgs_caido_sigue_con_sentinel2_y_termina_en_rojo(monkeypatch):
    from swir import laboratorio_nhi as lab
    from swir import lector_landsat as ll
    monkeypatch.setenv("USGS_USERNAME", "u"); monkeypatch.setenv("USGS_M2M_TOKEN", "t")
    def caido(self): raise RuntimeError("M2M login-token: HTTP 503")
    monkeypatch.setattr(ll.ClienteM2M, "entrar", caido)
    vistos = []
    def grupo(g, d, h, **k):
        vistos.append(k["sensores"]); return {a["id"]: ({"tomas": []}, []) for a in g}, 0, False
    monkeypatch.setattr(lab, "correr_grupo", grupo)
    monkeypatch.setattr(lab, "indice", lambda: None)
    assert lab.main(["--dias", "1"]) == 1
    assert vistos and all(s == ("s2",) for s in vistos)


# ── Verificador del PR de Landsat y Caulle (S231): V2 a V6 y V10, cada una con su prueba ──
def test_v2_landsat_mira_30_dias_en_la_corrida_diaria(monkeypatch):
    import datetime as dt
    from swir import laboratorio_nhi as lab
    from swir import lector_landsat as ll
    monkeypatch.setenv("USGS_USERNAME", "u"); monkeypatch.setenv("USGS_M2M_TOKEN", "t")
    monkeypatch.setattr(ll.ClienteM2M, "entrar", lambda self: None)
    monkeypatch.setattr(ll.ClienteM2M, "salir", lambda self: None)
    pedidos = []
    monkeypatch.setattr(lab, "buscar", lambda a, d, h: pedidos.append(("S2", d)) or [])
    monkeypatch.setattr(lab, "buscar_landsat", lambda lugar, d, h, c: pedidos.append(("L", d)) or [])
    monkeypatch.setattr(lab, "cerrar_serie", lambda *a, **k: None)
    monkeypatch.setattr(lab, "indice", lambda: None)
    hoy = dt.datetime.now(dt.timezone.utc).date()
    assert lab.main(["--dias", "15", "--area", "villarrica_crater"]) == 0
    assert ("S2", (hoy - dt.timedelta(days=15)).isoformat()) in pedidos
    assert ("L", (hoy - dt.timedelta(days=30)).isoformat()) in pedidos


def test_v3_tabla_de_mirova_con_el_nombre_del_csv(tmp_path):
    from swir import laboratorio_nhi as lab
    (tmp_path / "latest_consolidado.csv").write_text(
        "Volcan,Fecha_Satelite_UTC,VRP_MW,Sensor\nPuyehue-Cordon Caulle,2025-03-01 05:42,1.5,VIIRS375\n"
        "Nevados de Chillan,2025-03-01 05:42,2.5,VIIRS375\n", encoding="utf-8")
    assert lab.vrp_mirova_tabla("PuyehueCordonCaulle", -40.5255, -72.1461, tmp_path) == [["2025-03-01 05:42", 1.5, "VIIRS375"]]
    assert lab.vrp_mirova_tabla("NevadosDeChillan", -36.86, -71.38, tmp_path) == [["2025-03-01 05:42", 2.5, "VIIRS375"]]


def test_v4_sin_credencial_usgs_sentinel2_sigue_y_termina_en_rojo(monkeypatch):
    from swir import laboratorio_nhi as lab
    monkeypatch.setenv("USGS_USERNAME", ""); monkeypatch.setenv("USGS_M2M_TOKEN", "")
    vistos = []
    monkeypatch.setattr(lab, "correr_grupo", lambda g, d, h, **k: vistos.append(k["sensores"]) or ({}, 0, False))
    monkeypatch.setattr(lab, "indice", lambda: None)
    assert lab.main(["--dias", "1"]) == 1
    assert vistos and all(s == ("s2",) for s in vistos)


def test_v4_workflow_guarda_lo_calculado_aunque_la_serie_termine_en_rojo():
    import yaml
    wf = yaml.safe_load((RAIZ / ".github" / "workflows" / "laboratorio-nhi.yml").read_text(encoding="utf-8"))
    pasos = {p.get("name", ""): p for p in wf["jobs"]["serie"]["steps"]}
    commit = next(p for n, p in pasos.items() if n.startswith("Commit"))
    pruebas = next(p for n, p in pasos.items() if n.startswith("Pruebas"))
    assert "always()" in str(commit.get("if", "")) and pruebas.get("id") and pruebas["id"] in str(commit["if"])
    # S231: con la matriz por volcán, el aviso es un job aparte (un issue por corrida, no por volcán).
    falla = next(p for j in wf["jobs"].values() for p in j["steps"] if p.get("name", "").startswith("Falla"))
    assert "gh issue list" in falla["run"], "una mantención de USGS no debe abrir un issue por corrida"


def _toma_landsat(monkeypatch, mtl=None, qa=None):
    from swir import laboratorio_nhi as lab
    from swir import lector_landsat as ll
    t = (240000.0, 30.0, 0.0, 5633000.0, 0.0, -30.0)
    def ventana(url, nombre, v, lat=None, lon=None, semilado_km=None):
        dn = np.full((20, 20), 1100, dtype=np.uint16)
        if nombre == "QA_PIXEL":
            dn = np.full((20, 20), 21824, dtype=np.uint16) if qa is None else qa      # 21824: despejado (bit 6)
        return dn, (v or {"transform": t, "_grilla": t}), "EPSG:32719"
    monkeypatch.setattr(ll, "_leer_ventana_url", ventana)
    monkeypatch.setattr(ll, "_bajar_mtl", lambda url, i: mtl or MTL)
    item = {"id_escena": "LC09_L1TP_233087_20240203_20240203_02_T1", "entity_id": "E", "nubosidad_escena": 1.0}
    return lab.leer_toma_landsat(item, {"lat": -39.42, "lon": -71.94, "recorte_m": 360}, _ClienteFalso())


def test_v6_landsat_rechaza_escena_nocturna_y_mtl_de_otra_escena(monkeypatch):
    with pytest.raises(ValueError, match="nocturna"):
        _toma_landsat(monkeypatch, MTL.replace("SUN_ELEVATION = 55.0", "SUN_ELEVATION = -5.0"))
    with pytest.raises(RuntimeError, match="otra escena"):
        _toma_landsat(monkeypatch, MTL.replace("LC09_L1TP_233087_20240203_20240203_02_T1", "LC08_L1TP_233087_20240204_20240204_02_T1"))


def test_v5_landsat_tapado_por_qa_pixel_y_no_por_la_banda_costera(monkeypatch, tmp_path):
    """La fracción tapada de Landsat sale de QA_PIXEL de USGS (nube bit 3, cirro bit 2, nieve bit 5): la banda costera
    pasa 70 con cielo claro sobre la cumbre (Rayleigh y nieve), verificador V5."""
    from swir import laboratorio_nhi as lab
    qa = np.full((20, 20), 21824, dtype=np.uint16)
    qa[:, :10] = 1 << 3                                         # nube en la mitad oeste
    rad, t, crs, meta, props = _toma_landsat(monkeypatch, qa=qa)
    rad["b400"][:] = 90.0                                       # banda costera brillante en todo el recorte
    lat, lon = nhi.xy_a_latlon(crs, t[0] + 300.0, t[3] - 300.0)
    area = {**AREA_PRUEBA, "lat": lat, "lon": lon, "radio_m": 200}
    fila = lab.procesar_radiancias("LC09_L1TP_233087_20240203_20240203_02_T1", props, rad, t, crs,
                                   {**meta, "centro_px": [10.0, 10.0]}, area, tmp_path)
    assert 0.35 < fila["frac_area_brillante"] < 0.65 and fila["banda_brillo"].startswith("QA_PIXEL")


def test_v6_toma_con_area_incompleta_no_entra_y_con_error_se_reintenta(tmp_path, monkeypatch):
    from swir import laboratorio_nhi as lab
    area, rad, t, crs = _area_y_escena()
    rad = {b: v.copy() for b, v in rad.items()}; rad["b2200"][14, 14] = np.nan          # hueco dentro del área
    items = [_Item("S2A_19HBS_20240202_0_L1C", "2024-02-02T14:43:55Z", "sentinel-2a"),
             _Item("S2B_19HBS_20240204_0_L1C", "2024-02-04T14:33:00Z", "sentinel-2b")]
    def leer(item, lugar, cache):
        if item.id.startswith("S2B"):
            raise RuntimeError("lectura cortada")
        return rad, t, crs, {"producto": "P", "cenit_solar_deg": 40.0, "href_l2a_corregido": False, "pixel_m": 20.0, "sensor": "S2"}
    monkeypatch.setattr(lab, "buscar", lambda a, d, h: list(items))
    monkeypatch.setattr(lab, "leer_toma", leer)
    monkeypatch.setattr(lab.time, "sleep", lambda s: None)
    serie, err, n = lab.correr_area(area, "2024-01-01", "2024-03-01", raiz=tmp_path, hilos=1)
    assert serie["tomas"] == [], "una toma con el área incompleta entró a la serie"
    assert "S2A_19HBS_20240202_0_L1C" in serie["ids_vistos"] and "S2B_19HBS_20240204_0_L1C" not in serie["ids_vistos"]
    assert [e[0] for e in err] == ["S2B_19HBS_20240204_0_L1C"]


def test_v6_la_url_firmada_no_queda_en_los_errores(tmp_path, monkeypatch):
    from swir import laboratorio_nhi as lab
    from swir import lector_landsat as ll
    area, rad, t, crs = _area_y_escena()
    def ventana(url, nombre, v, lat=None, lon=None, semilado_km=None):
        raise RuntimeError(f"no se pudo leer {nombre} (ConnectionError)")
    monkeypatch.setattr(ll, "_leer_ventana_url", ventana)
    monkeypatch.setattr(ll, "_bajar_mtl", lambda url, i: MTL)
    monkeypatch.setattr(lab, "buscar", lambda a, d, h: [])
    monkeypatch.setattr(lab, "buscar_landsat", lambda lugar, d, h, c: [{"id_escena": "LC09_L1TP_233087_20240203_20240203_02_T1",
                        "entity_id": "E", "fecha": "20240203", "categoria": "T1", "nubosidad_escena": 1.0}])
    monkeypatch.setattr(lab.time, "sleep", lambda s: None)
    lab.correr_grupo([area], "2024-01-01", "2024-03-01", raiz=tmp_path, sensores=("s2", "landsat"), cliente=_ClienteFalso())
    texto = (tmp_path / "data" / "laboratorio_nhi" / "prueba" / "serie.json").read_text(encoding="utf-8")
    assert "SECRETO" not in texto and "firmada" not in texto and "no se pudo leer B1" in texto


def test_v10_si_falla_la_renovacion_de_sesion_siguen_los_reintentos(monkeypatch):
    from swir import laboratorio_nhi as lab
    class Cli(_ClienteFalso):
        def entrar(self): raise RuntimeError("M2M login-token: HTTP 503")
    n = {"k": 0}
    def falla(item, areas, cache, carpetas, cliente):
        n["k"] += 1
        raise RuntimeError("M2M scene-search: AUTH_INVALID")
    monkeypatch.setattr(lab, "procesar_toma", falla)
    monkeypatch.setattr(lab.time, "sleep", lambda s: None)
    with pytest.raises(RuntimeError, match="AUTH_INVALID"):
        lab.procesar_toma_con_reintentos({"entity_id": "E"}, [], None, {}, Cli(), intentos=3)
    assert n["k"] == 3


class _ClienteConEdad(_ClienteFalso):
    """Cliente falso que recuerda cuándo abrió su sesión, como ClienteM2M."""
    def __init__(self, edad_s):
        super().__init__(); self.renovaciones = 0; self.abierta_en = __import__("time").time() - edad_s

    def entrar(self):
        self.renovaciones += 1; self.abierta_en = __import__("time").time()


def _reintentar_con(monkeypatch, cli, mensaje, intentos=3):
    from swir import laboratorio_nhi as lab

    def falla(item, areas, cache, carpetas, cliente):
        raise RuntimeError(mensaje)
    monkeypatch.setattr(lab, "procesar_toma", falla)
    monkeypatch.setattr(lab.time, "sleep", lambda s: None)
    with pytest.raises(RuntimeError):
        lab.procesar_toma_con_reintentos({"entity_id": "E"}, [], None, {}, cli, intentos=intentos)


def test_403_de_m2m_con_sesion_vieja_la_renueva_una_vez(monkeypatch):
    """S234: tras 2 horas (o una suspensión del computador) USGS responde HTTP 403 en download-options, no 401: la carga
    de Tupungatito perdió así 15 de 90 escenas."""
    cli = _ClienteConEdad(3 * 3600)
    _reintentar_con(monkeypatch, cli, "M2M download-options: HTTP 403")
    assert cli.renovaciones == 1, "el segundo 403 llega con la sesión recién abierta: no es vencimiento"


def test_403_con_sesion_nueva_o_que_no_es_de_m2m_no_renueva(monkeypatch):
    nueva = _ClienteConEdad(60)
    _reintentar_con(monkeypatch, nueva, "M2M download-options: HTTP 403")
    assert nueva.renovaciones == 0, "un 403 con sesión nueva es permiso o límite: renovar en cadena trae RATE_LIMIT"
    vieja = _ClienteConEdad(3 * 3600)
    _reintentar_con(monkeypatch, vieja, "LC08_X: MTL HTTP 403")
    assert vieja.renovaciones == 0, "una URL firmada vencida se arregla pidiendo otra, no con otra sesión"


def test_403_en_varios_hilos_a_la_vez_renueva_una_sola_vez(monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from swir import laboratorio_nhi as lab
    cli = _ClienteConEdad(3 * 3600)
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(lambda _: lab._renovar_sesion(cli, RuntimeError("M2M download-options: HTTP 403")), range(8)))
    assert cli.renovaciones == 1


def test_renovacion_que_falla_no_se_repite_en_cadena(monkeypatch):
    """Si USGS rechaza el ingreso, cada escena volvía a intentarlo: muchos ingresos seguidos terminan en RATE_LIMIT."""
    from swir import laboratorio_nhi as lab

    class Cli(_ClienteConEdad):
        def entrar(self):
            self.renovaciones += 1; raise RuntimeError("M2M login-token: HTTP 503")
    cli = Cli(3 * 3600)
    for m in ("M2M download-options: HTTP 403", "M2M download-options: AUTH_INVALID") * 5:
        assert lab._renovar_sesion(cli, RuntimeError(m)) is False
    assert cli.renovaciones == 1
    cli.renovacion_fallida_en -= lab.ESPERA_TRAS_FALLA_S + 1
    lab._renovar_sesion(cli, RuntimeError("M2M download-options: HTTP 403"))
    assert cli.renovaciones == 2, "pasada la espera se vuelve a intentar"


def test_busqueda_landsat_con_sesion_vencida_renueva_y_reintenta(tmp_path, monkeypatch):
    """En una carga de varios volcanes la sesión puede vencer justo en la búsqueda del siguiente: quedaba sin Landsat."""
    from swir import laboratorio_nhi as lab
    area, _, _, _ = _area_y_escena()
    for edad, busquedas, fallo_esperado in ((3 * 3600, 2, False), (60, 1, True)):
        cli, n = _ClienteConEdad(edad), []

        def buscar(lugar, desde, hasta, cliente):
            n.append(1)
            if not cliente.renovaciones:
                raise RuntimeError("M2M scene-search: HTTP 403")
            return []
        monkeypatch.setattr(lab, "buscar_landsat", buscar)
        _, _, fallo = lab.correr_grupo([area], "2024-01-01", "2024-02-01", raiz=tmp_path, sensores=("landsat",), cliente=cli)
        assert (len(n), fallo) == (busquedas, fallo_esperado), edad


def test_cliente_m2m_anota_cuando_abrio_la_sesion(monkeypatch):
    import time as _t
    from swir import lector_landsat as ll
    monkeypatch.setenv("USGS_USERNAME", "u"); monkeypatch.setenv("USGS_M2M_TOKEN", "t")
    pytest.importorskip("requests")
    c = ll.ClienteM2M()
    assert c.abierta_en == 0.0
    monkeypatch.setattr(c, "_post", lambda e, b: "clave")
    c.entrar()
    assert abs(_t.time() - c.abierta_en) < 5


def test_el_checkout_parcial_del_workflow_trae_todo_lo_que_leen_las_pruebas():
    """S231: el flujo corre estas pruebas antes de procesar, sobre su checkout parcial (modo cone: carpetas listadas
    más los archivos de la raíz). Dos pruebas leían .github/workflows/laboratorio-nhi.yml y la carpeta no estaba: la
    primera corrida falló sin procesar nada (run 50840790068). Cada ruta armada desde RAIZ en este archivo y en el
    guion tiene que caer dentro de lo que el checkout trae."""
    import yaml
    wf = yaml.safe_load((RAIZ / ".github" / "workflows" / "laboratorio-nhi.yml").read_text(encoding="utf-8"))
    co = next(p for p in wf["jobs"]["serie"]["steps"] if "checkout" in str(p.get("uses", "")))
    traidas = co["with"]["sparse-checkout"].split()
    # S231: el flujo corre también las pruebas del plan del tablero y la compuerta de frescura.
    textos = [Path(__file__).read_text(encoding="utf-8"), (RAIZ / "swir" / "laboratorio_nhi.py").read_text(encoding="utf-8"),
              (RAIZ / "tests" / "test_lab_nhi_tablero_s231.py").read_text(encoding="utf-8"),
              (RAIZ / "swir" / "frescura_nhi.py").read_text(encoding="utf-8")]
    rutas = set()
    for t in textos:
        for m in _re.finditer(r'(?:RAIZ|raiz)((?:\s*/\s*"[^"]+")+)', t):
            rutas.add("/".join(_re.findall(r'"([^"]+)"', m.group(1))))
    assert rutas, "no se encontraron rutas"
    for r in sorted(rutas):
        en_raiz = "/" not in r and "." in r                       # archivo de la raíz (modo cone los trae)
        assert en_raiz or any(r == d or r.startswith(d + "/") or d.startswith(r + "/") for d in traidas), \
            f"{r} no viene en el checkout parcial del flujo ({traidas})"


# ── S231: Nevados de Chillán, Láscar y radio por volcán ──
def test_chillan_y_lascar_en_el_visor():
    from swir import laboratorio_nhi as lab
    vol = {a["volcan"] for a in lab.cargar_areas()}
    assert {"NevadosDeChillan", "Lascar"} <= vol


def test_cada_area_dice_que_foco_mira_y_de_donde_sale_su_radio():
    """El radio de cada área es el del foco caliente que mira (el cráter activo, el domo, el campo geotermal); 100 m
    sólo donde el foco es un lago de lava o un respiradero chico. Cada radio con su dato o cita (fuente_radio)."""
    from swir import laboratorio_nhi as lab
    focos = {"lago_de_lava", "respiradero", "crater_activo", "domo", "campo_geotermal"}
    for a in lab.cargar_areas():
        assert a.get("foco") in focos, (a["id"], a.get("foco"))
        assert len(str(a.get("fuente_radio", ""))) > 40, (a["id"], "radio sin dato ni cita")
        if a.get("radio_m") == 100:
            assert a["foco"] in ("lago_de_lava", "respiradero"), a["id"]
        assert a["recorte_m"] >= a.get("radio_m", a.get("semilado_m", 0)) + 100, a["id"]


# Valores medidos (experiments/_s231_nhi_centros/, s01_<volcán>.json) y radios con su fuente. POR QUÉ fijarlos: un
# centro corrido o un radio cambiado sin una medición nueva cambia lo que la serie mide (verificador del PR #1404).
AREAS_MEDIDAS = {
    "villarrica_crater": (-39.42015, -71.93989, 100, "19HBS"),
    "lascar_crater": (-23.362818, -67.731242, 150, "19KFQ"),
    "chillan_crater": (-36.866968, -71.377597, 250, "19HBV"),
}


def test_centros_radios_y_teselas_son_los_medidos():
    from swir import laboratorio_nhi as lab
    import math
    areas = {a["id"]: a for a in lab.cargar_areas()}
    for aid, (lat, lon, radio, tesela) in AREAS_MEDIDAS.items():
        a = areas[aid]
        d = math.hypot((a["lat"] - lat) * 111_320, (a["lon"] - lon) * 111_320 * math.cos(math.radians(lat)))
        assert d < 1.0, (aid, "centro corrido", round(d, 1))
        assert (a["radio_m"], a["tesela"]) == (radio, tesela), aid
        # el recorte deja ver el entorno: al menos 100 m más que el radio y al menos 1,5 veces el radio
        assert a["recorte_m"] >= max(radio + 100, 1.5 * radio), aid


def test_indice_no_lista_areas_sin_serie(tmp_path):
    from swir import laboratorio_nhi as lab
    area, _, _, _ = _area_y_escena()
    otra = {**area, "id": "sin_serie"}
    lab.escribir_serie(tmp_path / "data" / "laboratorio_nhi" / "prueba", {"esquema": lab.ESQUEMA, "tomas": [], "vrp": {}})
    lab.indice(tmp_path, [area, otra])
    ind = json.loads((tmp_path / "data" / "laboratorio_nhi" / "indice.json").read_text(encoding="utf-8"))
    assert [a["id"] for a in ind["areas"]] == ["prueba"]
