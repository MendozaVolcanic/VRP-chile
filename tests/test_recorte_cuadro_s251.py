# -*- coding: utf-8 -*-
"""S251: tres reglas de MIROVA sobre lo que pasa en la orilla de la grilla (D48 y D49). Quién las lleva: test_encender_recorte_s251.py.

EL FENÓMENO. En el marco de la grilla el valor de una celda se saca, en parte, con suelo que está afuera. MIROVA bota ese suelo
antes de interpolar; con eso cambia el fondo de un foco pegado al marco y, un poco, la dispersión de toda la escena. Al botarlo
quedan celdas del marco vacías, y dos reglas nuestras de MODIS tomaban esas celdas por una pasada que no se midió: la de la mitad
de la escena sin dato y la del foco junto a un hueco.

QUÉ VIGILA. (1) Apagadas, el record es el de antes. (2) Qué píxeles entran, al décimo de milésima de grado. (3) Que el recorte
llegue a las tres interpolaciones. (4) Que una pasada sin medir no salga como noche tranquila. (5) La cifra de MIROVA en cuatro
pasadas reales. (6) La marca en el record y quién la exige.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from pyproj import Transformer

REPO = Path(__file__).resolve().parents[1]
for _d in (REPO, REPO / "tests", REPO / "tests" / "datos_s251_recorte", REPO / "experiments" / "_s249_historia"):
    sys.path.insert(0, str(_d))
import aplicar_historia as A  # noqa: E402
import congelar_antes as CA  # noqa: E402
import pipeline.mirova_v750_codigo as MV  # noqa: E402
import pipeline.profile as PERFIL  # noqa: E402
import pipeline.reglas_mirova as RG  # noqa: E402
import scripts.recortes_via as RV  # noqa: E402
import test_mirova_modis_codigo_s164 as T164  # noqa: E402
import test_reglas_mirova_s250 as T  # noqa: E402

RECORTE, MEDIA, VECINAS = "recorte", "ENABLE_MODIS_SIN_CORTE_MEDIA_ESCENA", "ENABLE_MODIS_FONDO_NULO_POR_VECINAS"
TRES = (RECORTE, MEDIA, VECINAS)
POR_SENSOR = {"MODIS": "ENABLE_MODIS_RECORTE_CUADRO", "VIIRS375": "ENABLE_V375_RECORTE_CUADRO", "VIIRS750": "ENABLE_V750_RECORTE_CUADRO"}
CINCO = (*POR_SENSOR.values(), MEDIA, VECINAS)      # RECORTE es «los tres sensores a la vez»; en el perfil va un interruptor por sensor
MARCAS = {RECORTE: "recorte_cuadro_grilla", MEDIA: "modis_sin_corte_media_escena", VECINAS: "modis_fondo_nulo_por_vecinas"}
NUEVO, S250 = "_s172_retro_s251", "_s172_retro_s250"
FAMILIAS = ("VIIRS750", "VIIRS375", "MODIS")
REALES = REPO / "tests" / "datos_s251_recorte"
# (carpeta, inicio del nombre, cifra de hoy, cifra con las tres reglas, cifra de MIROVA)
CASOS = {"isluga_12sep_terra": ("Isluga", "MODIS__MOD021KM.A2026255.1325", 2.477, 2.079, 2.08),
         "isluga_19sep_noaa21_750": ("Isluga", "VIIRS750__VJ202MOD.A2026262.0542", 1.198, 1.356, 1.36),
         "copahue_2022_terra": ("Copahue", "MODIS__MOD021KM.A2022107.0310", 0.0, 59.949, 59.94074),
         "llaima_2024_terra": ("Llaima", "MODIS__MOD021KM.A2024046.0210", 1.524, 1.524, 1.52388)}


@pytest.fixture(autouse=True)
def _apagadas(monkeypatch):
    for k, v in {**T.APAGADO, **dict.fromkeys(CINCO, False)}.items():
        monkeypatch.setattr(PERFIL, k, v)


def poner(mp, *claves):
    for k in CINCO:
        mp.setattr(PERFIL, k, k in claves or (RECORTE in claves and k in POR_SENSOR.values()))


def diag(r):
    return r["diag_codigo_mirova"]


def real(caso):
    volcan, inicio = CASOS[caso][:2]
    ruta, = (REALES / volcan).glob(inicio + "*.npz")
    return RV.medir(ruta, T.V[volcan], "X")


def grilla(familia, volcan="Villarrica"):
    cfg = MV.FAMILIAS[familia]
    return MV.grilla_del_volcan(volcan, paso_m=cfg["paso_m"], clave_roi=cfg["clave_roi"])


# ------------------------------------------------------------------------------------------------ 1. apagadas
def _igual(a, b, donde=""):
    """Igual en claves, orden y valores; los decimales, a 1e-9 (otra versión de scipy en la CI)."""
    assert type(a) is type(b) or {type(a), type(b)} <= {int, float}, donde
    if isinstance(a, dict):
        assert list(a) == list(b), donde
        for k in a:
            _igual(a[k], b[k], f"{donde}/{k}")
    elif isinstance(a, list):
        assert len(a) == len(b), donde
        for i, (x, y) in enumerate(zip(a, b)):
            _igual(x, y, f"{donde}[{i}]")
    elif isinstance(a, float):
        assert a == pytest.approx(b, rel=1e-9, abs=1e-12), donde
    else:
        assert a == b, donde


@pytest.fixture
def con_lo_de_s250(monkeypatch):
    """T apaga las reglas de S250 en cada prueba suya; aquí rigen las que producción tenía al congelar antes.json: las de S250."""
    monkeypatch.setenv("VRP_PROFILE", S250)
    f = RG.de_thresholds(PERFIL._load_profile()["thresholds"])
    for k in RG.CLAVES:
        monkeypatch.setattr(PERFIL, k, getattr(f, k))


ANTES = json.loads((REALES / "antes.json").read_text(encoding="utf-8"))


def test_estan_todos_los_casos_congelados():
    assert [k for k, _ in CA.casos()] == list(ANTES) and len(ANTES) == 13


@pytest.mark.parametrize("nombre", list(ANTES))
def test_apagadas_el_record_es_el_de_antes(con_lo_de_s250, nombre):
    _igual(json.loads(json.dumps(dict(CA.casos())[nombre]())), ANTES[nombre], nombre)


def test_encendidas_si_cambian_los_records(con_lo_de_s250, monkeypatch):
    """Control de la prueba anterior: si los interruptores no hicieran nada, pasaría igual."""
    poner(monkeypatch, *TRES)
    for nombre, f in CA.casos():
        r = f()
        assert MARCAS[RECORTE] in diag(r)["reglas_mirova"], nombre
        if "reflejo" not in nombre and "Llaima" not in nombre:
            assert r["vrp_mw"] != ANTES[nombre]["vrp_mw"], nombre


# ------------------------------------------------------------------------------------------------ 2. el cuadro
@pytest.mark.parametrize("familia", FAMILIAS)
@pytest.mark.parametrize("volcan", ["Isluga", "Villarrica", "PuyehueCordonCaulle"])
def test_el_cuadro_sale_de_los_centros_de_celda_y_no_de_las_esquinas(familia, volcan):
    g = grilla(familia, volcan)
    t = Transformer.from_crs(f"EPSG:{g['epsg']}", "EPSG:4326", always_xy=True)
    # centros: X0 - 25000 más paso por i, y lo mismo en Y (regla GEO), calculados aquí sin usar la esquina de la grilla
    m = -25000 + g["paso"] * np.arange(g["n"])
    X, Y = np.meshgrid(g["x0"] + m, g["y0"] + m)
    lon, lat = t.transform(X, Y)
    assert MV.cuadro_grilla(g) == pytest.approx((lat.min(), lat.max(), lon.min(), lon.max()), abs=1e-9)
    lon_e, lat_e = t.transform(*np.meshgrid(g["x0"] + np.append(m, m[-1] + g["paso"]) - g["paso"] / 2,
                                            g["y0"] + np.append(m, m[-1] + g["paso"]) - g["paso"] / 2))
    media = g["paso"] / 2 / 111200
    assert MV.cuadro_grilla(g)[0] - lat_e.min() > 0.9 * media and lat_e.max() - MV.cuadro_grilla(g)[1] > 0.9 * media


def _nativos(g, n=70):
    """Píxeles nativos sobre toda la grilla y 0,1 grados más allá. Desordenados a propósito: en una malla pareja hay cuadros con dos
    diagonales igual de buenas y botar un píxel lejano podría cambiar cuál se elige."""
    a0, a1, o0, o1 = MV.cuadro_grilla(g)
    LO, LA = np.meshgrid(np.linspace(o0 - .1, o1 + .1, n), np.linspace(a1 + .1, a0 - .1, n))
    r = np.random.default_rng(251)
    LA, LO = LA + r.uniform(-.003, .003, LA.shape), LO + r.uniform(-.003, .003, LA.shape)
    v = 0.4 + r.normal(0, .01, LA.shape)
    return LA.ravel(), LO.ravel(), v.ravel()


BORDES = {"sur": (0, np.argmin, -1), "norte": (0, np.argmax, 1), "oeste": (1, np.argmin, -1), "este": (1, np.argmax, 1)}


@pytest.mark.parametrize("en_grados", [True, False], ids=["grados", "metros"])
@pytest.mark.parametrize("lado", BORDES)
def test_un_pixel_a_una_diezmilesima_de_grado_fuera_no_influye_y_uno_en_el_borde_si(lado, en_grados):
    g = grilla("MODIS")
    la, lo, v = _nativos(g)
    i, extremo, hacia = BORDES[lado]
    centros = np.array([MV.latlon_de(g, f, k) for f in range(51) for k in range(51)])
    celda = centros[extremo(centros[:, i])]          # la que fija ese lado del cuadro: un píxel ahí cambia su valor

    def con(corrido, recorte=True):
        p = celda.copy()
        p[i] += corrido
        x = np.append(v, 5e4)
        return MV.remuestrear_grilla(np.append(la, p[0]), np.append(lo, p[1]), x, x, g, en_grados=en_grados, recorte_cuadro=recorte)[0]
    sin = MV.remuestrear_grilla(la, lo, v, v, g, en_grados=en_grados, recorte_cuadro=True)[0]
    assert np.nanmax(sin) < 0.5
    assert np.array_equal(con(hacia * 1e-4), sin, equal_nan=True)
    for caso in (con(0.0), con(-hacia * 1e-4), con(hacia * 1e-4, recorte=False)):      # el último, control: sin la regla sí entra
        assert np.nanmax(caso) > 1


def test_los_dos_canales_se_recortan_igual_y_el_centro_no_cambia():
    g = grilla("MODIS")
    la, lo, v = _nativos(g)
    a, b = (MV.remuestrear_grilla(la, lo, v, 2 * v, g, en_grados=True, recorte_cuadro=r) for r in (False, True))
    assert np.array_equal(np.isnan(b[0]), np.isnan(b[1])) and np.isnan(b[0]).any() and not np.isnan(a[0]).any()
    d = (slice(4, -4), slice(4, -4))
    for k in (0, 1):
        np.testing.assert_allclose(a[k][d], b[k][d], rtol=1e-9)


# ------------------------------------------------------------------------------------------------ 3. las tres interpolaciones
@pytest.mark.parametrize("familia,k,llamadas", [("VIIRS750", {}, 1), ("VIIRS375", {}, 1), ("VIIRS375", {"saturados": True}, 2), ("MODIS", {}, 2)],
                         ids=["750", "375", "375 saturada", "modis con la 31 aparte"])
def test_el_recorte_llega_a_todas_las_interpolaciones(monkeypatch, familia, k, llamadas):
    monkeypatch.setattr(PERFIL, "MODIS_BANDA32_NOCHE", "hibrida")
    vistos, orig = [], MV.remuestrear_grilla
    monkeypatch.setattr(MV, "remuestrear_grilla", lambda *a, **q: vistos.append(q.get("recorte_cuadro", False)) or orig(*a, **q))
    for v in (False, True):
        vistos.clear()
        poner(monkeypatch, *([RECORTE] if v else []))
        T.correr(familia, **k)
        assert vistos == [v] * llamadas


def test_la_cifra_con_el_valor_del_archivo_tambien_bota_lo_de_afuera(monkeypatch):
    """Un foco saturado fuera del cuadro, a menos de 45 km: con la regla no hay nada que llevar al techo ni que contar."""
    poner(monkeypatch, RECORTE)
    k = dict(saturados=True, focos=((0.0, -27.0, 340.0),))
    r = T.correr("VIIRS375", **k)
    assert r["vrp_mw"] == 0.0 and diag(r)["px_saturados_al_techo"] == 0 and "vrp_mw_valor_archivo" not in diag(r)
    poner(monkeypatch)
    assert diag(T.correr("VIIRS375", **k))["px_saturados_al_techo"] == 1, "control"


# ------------------------------------------------------------------------------------------------ 4. lo que no se midió
def _solo(gr, deja, banda=None):
    """El gránulo con radiancia sólo donde `deja`; la posición queda."""
    rad, la, lo, ang = gr
    return {k: v if v.dtype == bool or (banda and k != banda) else np.where(deja, v, np.nan) for k, v in rad.items()}, la, lo, ang


def _dentro(familia, gr):
    c = MV.cuadro_grilla(grilla(familia))
    return (gr[1] >= c[0]) & (gr[1] <= c[1]) & (gr[2] >= c[2]) & (gr[2] <= c[3])


@pytest.mark.parametrize("familia", FAMILIAS)
def test_con_menos_de_tres_pixeles_dentro_del_cuadro_no_hay_nada_que_interpolar(monkeypatch, familia):
    gr = T.granulo(familia)
    den = _dentro(familia, gr)
    dos = np.zeros_like(den)
    f, c = np.nonzero(den)
    dos[f[[0, -1]], c[[0, -1]]] = True
    gr = _solo(gr, ~den | dos)
    poner(monkeypatch, *TRES)
    r = T.correr(familia, gr=gr)
    assert diag(r)["motivo_vacio"] == "sin_radiancia_valida" and diag(r)["px_radiancia_valida"] == {"mir": 2, "tir": 2} and r["vrp_mw"] == 0.0
    poner(monkeypatch)
    assert diag(T.correr(familia, gr=gr))["motivo_vacio"] != "sin_radiancia_valida", "control: contando lo de afuera sobran"


@pytest.mark.parametrize("familia", FAMILIAS)
def test_pixeles_en_una_sola_linea_no_botan_la_pasada(monkeypatch, familia):
    """Tres o más píxeles alineados no hacen un triángulo: la pasada queda sin medir, no como error."""
    gr = T.granulo(familia)
    fila = np.zeros(gr[1].shape, bool)
    fila[45] = True
    poner(monkeypatch, *TRES)
    r = T.correr(familia, gr=_solo(gr, ~_dentro(familia, gr) | fila))
    assert diag(r)["motivo_vacio"] == "escena_invalida" and r["vrp_mw"] == 0.0 and diag(r)["celdas_sin_dato"] == grilla(familia)["n"] ** 2


@pytest.mark.parametrize("familia", FAMILIAS)
def test_sin_el_recorte_el_error_de_trazado_sigue_saliendo(monkeypatch, familia):
    """POR QUÉ: sin el recorte, píxeles que no forman ni un triángulo son un archivo dañado. Si el error se callara, la pasada quedaría
    como no medida por la orilla y nadie iría a mirar el archivo."""
    from scipy.spatial import QhullError
    gr = T.granulo(familia)
    fila = np.zeros(gr[1].shape, bool)
    fila[45] = True
    poner(monkeypatch)
    with pytest.raises(QhullError):
        T.correr(familia, gr=_solo(gr, fila))


def test_los_que_se_cuentan_son_los_que_entran_al_trazado_tambien_sin_las_filas_repetidas(monkeypatch):
    gr = T.granulo("MODIS")
    den = _dentro("MODIS", gr)
    deja = np.zeros_like(den)
    deja[45, 30:60] = True
    monkeypatch.setattr(MV, "filas_repetidas_modis", lambda la, l0=0: np.arange(la.shape[0])[:, None] * np.ones(la.shape) == 45)
    poner(monkeypatch, RECORTE)
    r = T.correr("MODIS", gr=_solo(gr, deja))
    assert diag(r)["motivo_vacio"] == "sin_radiancia_valida" and diag(r)["px_radiancia_valida"] == {"mir": 0, "tir": 0}


def _media(volcan="Villarrica", foco=True, hasta_km=5.0):
    """Terra con la orilla de la franja al oeste del volcán: sin dato desde `hasta_km` al este."""
    gr = T.granulo("MODIS", volcan, focos=((-8.0, 0.0, 330.0),) if foco else ())
    g = grilla("MODIS", volcan)
    este = (gr[2] - g["centro_lon"]) * 111.2 * np.cos(np.radians(g["centro_lat"]))
    return _solo(gr, este < hasta_km)


def test_modis_mide_con_mas_de_la_mitad_vacia(monkeypatch):
    gr = _media(hasta_km=-3.0)
    a = T.correr("MODIS", gr=gr)
    assert diag(a)["motivo_vacio"] == "escena_invalida" and diag(a)["celdas_sin_dato"] > 51 * 51 / 2
    poner(monkeypatch, MEDIA)
    b = T.correr("MODIS", gr=gr)
    assert diag(b)["motivo_vacio"] is None and b["vrp_mw"] > 0 and diag(b)["reglas_mirova"] == [MARCAS[MEDIA]]


def test_el_crater_en_el_hueco_y_sin_alertas_no_es_una_noche_tranquila(monkeypatch):
    poner(monkeypatch, *TRES)
    r = T.correr("MODIS", gr=_media(foco=False, hasta_km=-6.0))
    assert diag(r)["motivo_vacio"] == "crater_no_evaluado" and r["vrp_mw"] == 0.0
    r = T.correr("MODIS", gr=_media(foco=False, hasta_km=8.0))
    assert diag(r)["motivo_vacio"] is None, "control: con el cráter a la vista sí se midió"


def test_una_escena_sin_ningun_dato_sigue_sin_medirse(monkeypatch):
    poner(monkeypatch, *TRES)
    gr = T.granulo("MODIS")
    r = T.correr("MODIS", gr=_solo(gr, np.zeros(gr[1].shape, bool)))
    assert diag(r)["motivo_vacio"] == "sin_radiancia_valida"
    rad = dict(gr[0], TIR=np.full(gr[1].shape, float(MV.temperatura_a_radiancia(190.0, 11.03))))     # nube a 190 K en toda la grilla
    r = T.correr("MODIS", gr=(rad, *gr[1:]))
    assert diag(r)["motivo_vacio"] == "escena_invalida" and r["vrp_mw"] == 0.0
    nada = np.full((9, 9), np.nan)
    assert MV.detectar_mirova(nada, nada, np.ones((9, 9)), 0, 90.0, devolver_diag=True, corte_media_escena=False)[1]["motivo"] == "escena_invalida"


@pytest.mark.parametrize("familia", ["VIIRS750", "VIIRS375"])
def test_en_viirs_solo_rige_el_recorte(monkeypatch, familia):
    gr = T.granulo(familia)
    g = grilla(familia)
    media = _solo(gr, gr[2] < g["centro_lon"] - 0.05)
    a, b = repr(T.correr(familia)), repr(T.correr(familia, gr=media))
    poner(monkeypatch, MEDIA, VECINAS)
    assert (repr(T.correr(familia)), repr(T.correr(familia, gr=media))) == (a, b) and "escena_invalida" in b


# ------------------------------------------------------------------------------------------------ 5. foco junto a un hueco (S192)
def _junto_al_hueco(ancho=3):
    """Suelo parejo con una alertada en la columna 4 y sin dato en las columnas 0 a 3: el halo del .m la deja sin fondo, pero al
    este tiene vecinas libres. ancho: cuántas columnas con dato quedan al este (0: ninguna vecina)."""
    m = np.full((21, 21), 0.30)
    m[:, :4] = np.nan
    al = np.zeros((21, 21), bool)
    al[10, 4] = True
    if ancho == 0:
        m[9:12, 3:6] = np.nan
    m[al] = 3.0
    return m, al


def test_cuantas_alertadas_no_tienen_una_vecina_libre_en_su_ventana():
    m, al = _junto_al_hueco()
    assert MV.sin_vecina_libre(m, al) == 0 and MV.vrp_mirova(m, al)["n_sin_fondo"] == 1
    m, al = _junto_al_hueco(0)
    assert MV.sin_vecina_libre(m, al) == 1
    assert np.isfinite(MV.fondo_de_vecinas(m, al)[10, 4])          # agrandar la ventana sí halla suelo: por eso no basta con mirar el fondo
    al[2, 10] = True
    m[2, 10] = 3.0
    assert MV.sin_vecina_libre(m, al) == 1                         # la otra sí tiene
    # con más de cuatro alertadas la ventana es de 5 x 5 y alcanza el suelo que la de 3 x 3 no veía
    al[15, 10:14] = True
    m[15, 10:14] = 3.0
    assert al.sum() == 6 and MV.sin_vecina_libre(m, al) == 0
    assert MV.sin_vecina_libre(m, np.zeros_like(al)) == 0


def _record(monkeypatch, m, al, **k):
    monkeypatch.setattr(MV, "detectar_mirova", lambda *a, **q: (al.copy(), {"motivo": None}))
    monkeypatch.setattr(MV, "latlon_de", lambda grilla, f, c: (-40.0 - f * 0.01, -72.0 + c * 0.01))
    g = {"n": 21, "paso": 1000.0, "ul_x": 0.0, "ul_y": 0.0, "roi": "def"}
    return MV.procesar_grilla(m, m, g, None, 0, 90.0, (10.0, 10.0), 5.0, "MODIS_TERRA", familia="MODIS", **k)


def test_un_foco_junto_al_hueco_con_vecinas_se_mide_y_sin_vecinas_no(monkeypatch):
    m, al = _junto_al_hueco()
    hoy, con = _record(monkeypatch, m, al), _record(monkeypatch, m, al, fondo_nulo_por_vecinas=True)
    assert diag(hoy)["motivo_vacio"] == "fondo_no_estimado" and diag(hoy)["alertados_sin_fondo"] == 1
    assert diag(con)["motivo_vacio"] is None and diag(con)["alertados_sin_fondo"] == 0
    assert con["vrp_mw"] == pytest.approx((3.0 - 0.30) * MV.COEF_VRP_MODIS, abs=1e-3)
    m, al = _junto_al_hueco(0)
    r = _record(monkeypatch, m, al, fondo_nulo_por_vecinas=True)
    assert diag(r)["motivo_vacio"] == "fondo_no_estimado" and diag(r)["alertados_sin_fondo"] == 1 and r["vrp_mw"] == 0.0


def test_sin_el_fondo_de_las_vecinas_la_regla_no_rige_ni_se_marca(monkeypatch):
    """El criterio es sobre las vecinas que dan el fondo; con el fondo del .m sería otra cosa."""
    monkeypatch.setattr(PERFIL, "ENABLE_MODIS_FILAS_GRADOS_FONDO", False)
    a = repr(T.correr("MODIS"))
    poner(monkeypatch, VECINAS)
    assert repr(T.correr("MODIS")) == a


def test_el_caso_que_origino_la_regla_de_s192_no_lo_evita_la_opcion_por_vecinas():
    """Cordón Caulle 2026-03-16 03:10 Terra, sobre la grilla guardada, que es del método de S164. MIROVA la listó sin
    alerta. Con S192 vigente queda sin medir; la opción por vecinas la publica, igual que apagar S192. Con los píxeles nativos y el método
    de hoy la alertada no existe: test_caulle_16mar_con_los_pixeles_nativos_no_vuelve, en test_encender_recorte_s251.py."""
    p, mir, tir, g, box, mask, _ = T164._via_sobre_grilla(3933)
    v = T164._yaml_volcan(p["vol"])
    pos = MV.posicion_de(g, v["lat"], v["lon"])
    def r(**k):
        return MV.procesar_grilla(mir, tir, g, box, p["dayflag"], p["sunglint"], pos, p["inner"], "MODIS_TERRA", familia="MODIS", **k)
    assert int(mask.sum()) == 1 and MV.sin_vecina_libre(mir, mask) == 0
    assert diag(r())["motivo_vacio"] == "fondo_no_estimado" and r()["vrp_mw"] == 0.0
    con = r(fondo_nulo_por_vecinas=True)
    assert diag(con)["motivo_vacio"] is None and con["n_anomalous_pixels"] == 1 and con["distance_class"] == "summit"
    assert con["vrp_mw"] == 0.387 and con["vrp_mw"] == round(MV.vrp_mirova(mir, mask, coef=MV.COEF_VRP_MODIS, fondo_vecinas=True)["VRP_MW"], 3)


# ------------------------------------------------------------------------------------------------ 6. pasadas reales
@pytest.mark.parametrize("caso", CASOS)
def test_las_pasadas_reales_dan_la_cifra_de_mirova(con_lo_de_s250, monkeypatch, caso):
    _, _, hoy, nueva, mirova = CASOS[caso]
    assert real(caso)["vrp_mw"] == hoy
    poner(monkeypatch, *TRES)
    r = real(caso)
    assert r["vrp_mw"] == nueva and abs(nueva - mirova) <= 0.01 and diag(r)["motivo_vacio"] is None


def test_ninguna_de_las_tres_sobra(con_lo_de_s250, monkeypatch):
    """El recorte solo apaga Llaima (pasa de la mitad vacía) e Isluga (el marco vacío la deja junto a un hueco)."""
    poner(monkeypatch, RECORTE)
    assert diag(real("llaima_2024_terra"))["motivo_vacio"] == "escena_invalida"
    assert diag(real("isluga_12sep_terra"))["motivo_vacio"] == "fondo_no_estimado"
    poner(monkeypatch, RECORTE, MEDIA)
    assert real("llaima_2024_terra")["vrp_mw"] == 1.524 and diag(real("isluga_12sep_terra"))["motivo_vacio"] == "fondo_no_estimado"
    poner(monkeypatch, RECORTE, VECINAS)
    assert real("isluga_12sep_terra")["vrp_mw"] == 2.079 and real("copahue_2022_terra")["vrp_mw"] == 0.0
    poner(monkeypatch, MEDIA, VECINAS)
    assert real("isluga_19sep_noaa21_750")["vrp_mw"] == 1.198 and real("isluga_12sep_terra")["vrp_mw"] == 2.477


# ------------------------------------------------------------------------------------------------ 7. marca, perfiles y reemplazo
@pytest.mark.parametrize("familia,espera", [("VIIRS750", {RECORTE}), ("VIIRS375", {RECORTE}), ("MODIS", set(TRES))])
@pytest.mark.parametrize("sol", [T.NOCHE, T.DIA, T.REFLEJO], ids=["noche", "dia", "reflejo"])
def test_el_record_dice_cuales_rigieron(monkeypatch, familia, espera, sol):
    assert "reglas_mirova" not in diag(T.correr(familia, sol=sol))
    for una in TRES:
        poner(monkeypatch, una)
        assert diag(T.correr(familia, sol=sol)).get("reglas_mirova", []) == ([MARCAS[una]] if una in espera else [])
    poner(monkeypatch, *TRES)
    assert diag(T.correr(familia, sol=sol))["reglas_mirova"] == sorted(MARCAS[k] for k in espera)


@pytest.mark.parametrize("familia", FAMILIAS)
def test_en_un_volcan_sin_mirova_rigen_igual_si_se_encienden(monkeypatch, familia):
    """Nadie las midió ahí (MIROVA no los publica): por eso sombra_34 no las enciende. Esto sólo dice que la vía no se cae."""
    poner(monkeypatch, *TRES)
    v = T.V["Calbuco"]
    assert not v.get("mirova_monitored")
    r = MV.calcular_vrp_granulo(*T.granulo(familia, "Calbuco"), "Calbuco", v["lat"], v["lon"], v.get("inner_radius_km"), "X", familia=familia)
    assert r["vrp_mw"] > 0 and MARCAS[RECORTE] in diag(r)["reglas_mirova"]


@pytest.mark.parametrize("familia", FAMILIAS)
def test_la_miniatura_dibuja_el_marco_vacio_como_sin_dato(monkeypatch, familia):
    monkeypatch.setattr(MV, "GENERAR_MINIATURA", True)
    poner(monkeypatch, RECORTE)
    r = T.correr(familia)
    vacias = r["_miniatura"]["u8"] == 255
    assert vacias.sum() == diag(r)["celdas_sin_dato"] > 0 and not vacias[4:-4, 4:-4].any()


def test_sin_angulo_no_se_sabe_si_es_de_dia_y_la_marca_va_igual(monkeypatch):
    poner(monkeypatch, *TRES)
    rad, la, lo, ang = T.granulo("MODIS")
    r = T.correr("MODIS", gr=(rad, la, lo, dict(ang, solar_zenith=np.full(la.shape, np.nan))))
    assert diag(r)["motivo_vacio"] == "angulo_ausente" and diag(r)["reglas_mirova"] == sorted(MARCAS.values())


def _umbrales(perfil, mp):
    mp.setenv("VRP_PROFILE", perfil)
    return PERFIL._load_profile()["thresholds"]


def test_ningun_perfil_enciende_el_recorte_en_viirs_750(monkeypatch):
    """Su prueba sellada NO CUMPLE. Qué perfiles llevan las otras cuatro lo fija tests/test_encender_recorte_s251.py."""
    f = {n: RG.de_thresholds(_umbrales(n, monkeypatch)) for n in PERFIL.VALID_PROFILES}
    assert {n for n in f if f[n].ENABLE_V750_RECORTE_CUADRO} == set()
    assert f[NUEVO].ENABLE_V375_RECORTE_CUADRO, "control"


def _constantes(perfil):
    codigo = ("import json, pipeline.profile as p; print('@@' + json.dumps({k: repr(getattr(p, k)) for k in dir(p) if k.isupper() and k != 'VALID_PROFILES'}))")
    s = subprocess.run([sys.executable, "-c", codigo], cwd=REPO, env=dict(os.environ, VRP_PROFILE=perfil), capture_output=True, text=True)
    assert s.returncode == 0, s.stderr
    return json.loads(s.stdout.split("@@")[1])


def test_el_perfil_nuevo_es_el_de_s250_mas_las_tres_sin_el_recorte_en_viirs_750():
    """A89: comparado como lo lee el código, no como está escrito. VIIRS 750 no lleva el recorte: su prueba sellada NO CUMPLE."""
    encendidos = set(CINCO) - {POR_SENSOR["VIIRS750"]}
    a, b = _constantes(S250), _constantes(NUEVO)
    assert {k for k in a.keys() | b.keys() if a.get(k) != b.get(k)} == {"PROFILE_NAME", "DATA_SUBDIR", *encendidos}   # VALID_PROFILES es un set: su texto cambia de orden
    assert all((a[k], b[k]) == ("False", str(k in encendidos)) for k in CINCO) and b["DATA_SUBDIR"] == repr(NUEVO)


def test_el_perfil_nuevo_escribe_cada_interruptor():
    """A117: escrito y no heredado, para que un cambio en producción no lo mueva en silencio."""
    import yaml
    t = {p: yaml.safe_load((REPO / "pipeline" / "profiles" / f"{p}.yaml").read_text(encoding="utf-8"))["thresholds"] for p in (S250, NUEVO)}
    assert set(t[NUEVO]) == set(t[S250]) | {RG.CLAVES[k] for k in CINCO} and set(RG.CLAVES.values()) <= set(t[NUEVO])


SHA = "a" * 40


def _rec(perfil, volcan="Lascar", sensor="MODIS_TERRA", quitar=None, vrp=1.0):
    fam = "MODIS" if sensor.startswith("MODIS") else "VIIRS750" if sensor.endswith("_750") else "VIIRS375"
    reglas = [x for x in RG.vigentes(A.flags_de(perfil), fam, volcan, 0) if x != quitar]
    return {"datetime_utc": "2026-09-10 03:00", "sensor": sensor, "vrp_mw": vrp, "n_anomalous_pixels": 1, "via_codigo_mirova": True,
            "product_version": "standard", "regimen": {"perfil": perfil, "codigo_sha": SHA},
            "diag_codigo_mirova": {"dayflag": 0, "motivo_vacio": None, "triangulos": "grados", "fondo": "vecinas", "reglas_mirova": reglas}}


BIEN = {"desde": "2026-09-01", "hasta": "2026-09-30", "huecos": []}


@pytest.mark.parametrize("sensor,marcas", [("MODIS_TERRA", sorted(MARCAS.values())), ("VIIRS_NOAA21", [MARCAS[RECORTE]])])
def test_el_reemplazo_de_la_historia_exige_cada_regla(sensor, marcas):
    def validar(r):
        A.validar_union({"volcano": "Lascar", "records": [r]}, BIEN, "Lascar", "2026-09-01", "2026-09-30", {SHA}, perfil=NUEVO)
    assert NUEVO in A.PERFILES
    validar(_rec(NUEVO, sensor=sensor))
    for m in marcas:
        assert m in _rec(NUEVO, sensor=sensor)["diag_codigo_mirova"]["reglas_mirova"]
        with pytest.raises(A.Rehusado, match="sin la marca"):
            validar(_rec(NUEVO, sensor=sensor, quitar=m))


@pytest.mark.parametrize("familia", FAMILIAS)
def test_cada_interruptor_del_recorte_rige_solo_en_su_sensor(monkeypatch, familia):
    """POR QUÉ por sensor: la prueba sellada lo aprueba en unos y no en otro; encenderlo en uno no puede tocar a los demás."""
    antes = {f: T.correr(f) for f in FAMILIAS}
    poner(monkeypatch, POR_SENSOR[familia])
    for f in FAMILIAS:
        r = T.correr(f)
        if f == familia:
            assert diag(r)["reglas_mirova"] == [MARCAS[RECORTE]] and diag(r)["celdas_sin_dato"] > diag(antes[f])["celdas_sin_dato"]
        else:
            _igual(r, antes[f], f)


def _con_el_perfil(mp, perfil):
    f = RG.de_thresholds(_umbrales(perfil, mp))
    for k in RG.CLAVES:
        mp.setattr(PERFIL, k, getattr(f, k))


def test_en_viirs_750_el_perfil_nuevo_mide_lo_mismo_que_el_de_s250(monkeypatch):
    """La pasada real que el recorte sí cambiaría (1,198 a 1,356 MW): con el perfil nuevo el record tiene que ser idéntico, y con el
    recorte encendido en VIIRS 750, distinto; sin ese control la igualdad no diría nada."""
    r = {}
    for p in (S250, NUEVO):
        _con_el_perfil(monkeypatch, p)
        r[p] = real("isluga_19sep_noaa21_750")
        assert r[p]["vrp_mw"] == 1.198 and MARCAS[RECORTE] not in diag(r[p])["reglas_mirova"]
        assert RG.vigentes(PERFIL, "VIIRS750", "Isluga", 0) == A.RG.vigentes(A.flags_de(p), "VIIRS750", "Isluga", 0) == ["viirs_fondo_desde_sur"]
    assert repr(r[NUEVO]) == repr(r[S250])
    monkeypatch.setattr(PERFIL, POR_SENSOR["VIIRS750"], True)
    assert real("isluga_19sep_noaa21_750")["vrp_mw"] == 1.356


def test_lo_medido_con_s250_se_reemplaza_y_al_reves_se_rehusa():
    def r(viejo, nuevo, perfil):
        return A.reemplazar({"volcano": "Lascar", "records": [viejo]}, {"volcano": "Lascar", "records": [nuevo]}, [], "2026-09-01", "2026-09-30",
                            perfil=perfil)
    s, inf = r(_rec(S250), _rec(NUEVO, vrp=2.0), NUEVO)
    assert inf["reemplazados"] == 1 and s["records"][0]["vrp_mw"] == 2.0
    _, inf = r(_rec(NUEVO), _rec(NUEVO, vrp=2.0), NUEVO)
    assert inf["ya_con_metodo_nuevo"] == 1 and inf["reemplazados"] == 0
    with pytest.raises(A.Rehusado, match="reglas que _s172_retro_s250 no trae"):
        r(_rec(NUEVO), _rec(S250), S250)
