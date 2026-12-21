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
