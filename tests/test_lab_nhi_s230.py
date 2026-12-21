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
    recs = [{"datetime_utc": "2025-03-01 05:42", "vrp_mw": 1.5, "solar_zenith_deg": 120, "sensor": "VIIRS_SNPP"},
            {"datetime_utc": "2025-03-01 18:42", "vrp_mw": 2.5, "solar_zenith_deg": 40, "sensor": "VIIRS_SNPP"},
            {"datetime_utc": "2025-03-02 05:42", "vrp_mw": 0.0, "solar_zenith_deg": 120, "sensor": "VIIRS_SNPP"}]
    (d / "Villarrica.json").write_text(json.dumps({"records": recs}), encoding="utf-8")
    assert lab.vrp_vrp_chile("Villarrica", tmp_path) == [["2025-03-01 05:42", 1.5, "VIIRS_SNPP"]]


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
        assert d["esquema"] == "lab-nhi-v1" and d["tomas"]
        ids = [t["id"] for t in d["tomas"]]
        assert len(ids) == len(set(ids))
        claves = [(t["fecha_utc"][:10], t["plataforma"]) for t in d["tomas"]]
        assert len(claves) == len(set(claves)), "una toma contada dos veces"
        for t in d["tomas"]:
            assert t["area_completa"] is True
            assert t["n_total"] == t["n_media_baja"] + t["n_alta"] + t["n_extrema"] <= t["n_pix_area"]
            assert (s.parent / "recortes" / f"{t['id']}.png").exists()
            assert (s.parent / "recortes" / f"{t['id']}_img.png").exists()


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
    r["frac_area_705_brillante"] = 0.0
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
const c = [esNube({n_total:0, frac_area_705_brillante:0.5}), esNube({n_total:0, frac_area_705_brillante:0.49}),
  esNube({n_total:3, frac_area_705_brillante:1}), esNube({n_total:0, nubes_escena_pct:60}),
  esNube({n_total:0, nubes_escena_pct:40}), esNube({n_total:0, frac_area_705_brillante:null, nubes_escena_pct:60})];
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
    assert fila["suma_b1600"] == pytest.approx(160.0) and fila["frac_area_705_brillante"] == 0.0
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
    for prohibido in ("EARTHDATA", "secrets.", "data/mirova_equivalent/", "pipeline/"):
        assert prohibido not in "".join(str(p.get("run", "")) + str(p.get("env", "")) for p in pasos), prohibido
    assert "secrets" not in str(wf["jobs"]["serie"].get("env", ""))
