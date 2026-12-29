# -*- coding: utf-8 -*-
"""S250: las reglas de MIROVA que faltaban en VIIRS 375 y MODIS, cada una con su interruptor y todas apagadas.

POR QUÉ. Un foco de lava llena el canal y su valor se pone a mano (techo); cerca del cráter MIROVA acepta contrastes más
chicos que lejos (caja sensible); de día exige más lejos porque el suelo asoleado es desparejo; en MODIS compara el brillo
en 4 micrones con el de 12 (banda 32); y no anula la pasada por reflejo del Sol fuera de VIIRS 750. Una prueba sellada dice
cuáles se adoptan; mientras tanto nada de lo publicado puede moverse, y un record medido con una regla tiene que decirlo.
La igualdad con los números congelados, sobre recortes reales: experiments/_s250_reglas/ (los recortes no están en git).
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
import pipeline.mirova_v750_codigo as MV  # noqa: E402
import pipeline.profile as PERFIL  # noqa: E402
import pipeline.reglas_mirova as RG  # noqa: E402

V = {v["name"]: v for v in yaml.safe_load((REPO / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]}
APAGADO = {"ENABLE_V375_TECHO_367K": False, "ENABLE_V375_CAJA_CENTRO": False, "ENABLE_V375_CAJA_7KM": False,
           "ENABLE_V375_CAJA_CAULLE": False, "ENABLE_V375_DIA_20_15": False, "ENABLE_V375_PISO_DIA_004": False,
           "ENABLE_V375_SIN_CORTE_REFLEJO": False, "ENABLE_VIIRS_FONDO_DESDE_SUR": False, "MODIS_BANDA32_NOCHE": "apagada", "MODIS_BANDA32_DIA": "apagada",
           "ENABLE_MODIS_CAJA_PROPIA": False, "ENABLE_MODIS_SIN_CORTE_REFLEJO": False}
# S251: las tres de la orilla de la grilla tienen su propia prueba (tests/test_recorte_cuadro_s251.py); aquí van apagadas
DE_S251 = dict.fromkeys(("ENABLE_MODIS_RECORTE_CUADRO", "ENABLE_V375_RECORTE_CUADRO", "ENABLE_V750_RECORTE_CUADRO",
                         "ENABLE_MODIS_SIN_CORTE_MEDIA_ESCENA", "ENABLE_MODIS_FONDO_NULO_POR_VECINAS"), False)
TODO = {k: ("paper" if "BANDA32" in k else True) for k in APAGADO}
NOCHE, DIA, REFLEJO = (120.0, 90.0), (40.0, 90.0), (20.0, 180.0)   # cenit y azimut del Sol; REFLEJO da 0 grados


@pytest.fixture(autouse=True)
def _apagadas(monkeypatch):
    for k, v in {**APAGADO, **DE_S251}.items():
        monkeypatch.setattr(PERFIL, k, v)


def poner(mp, **k):
    for n, v in k.items():
        assert n in APAGADO, n
        mp.setattr(PERFIL, n, v)


def granulo(familia, volcan="Villarrica", sol=NOCHE, focos=((0.0, 0.0, 600.0),), saturados=False, ruido=0.3, sat_zen=20.0):
    """Gránulo sintético: suelo de 270 K con ruido fijo y focos (km al este, km al norte, K) sobre el centro de la grilla.
    La banda 32 trae OTRO ruido que la 31, para que usar una por otra se note."""
    cfg = MV.FAMILIAS[familia]
    g = MV.grilla_del_volcan(volcan, paso_m=cfg["paso_m"], clave_roi=cfg["clave_roi"])
    la0, lo0 = g["centro_lat"], g["centro_lon"]
    n, k = 91, np.cos(np.radians(la0))
    LO, LA = np.meshgrid(lo0 + np.linspace(-.35, .35, n) / k, (la0 + np.linspace(-.35, .35, n))[::-1])
    r = np.random.default_rng(250)
    tm, t31, t32 = (b + r.normal(0, ruido, LA.shape) for b in (270.0, 268.0, 266.0))
    sat = np.zeros(LA.shape, bool)
    for e, nn, t in focos:
        i = np.unravel_index(np.argmin((LA - la0 - nn / 111.2) ** 2 + ((LO - lo0) * k - e / 111.2) ** 2), LA.shape)
        tm[i], sat[i] = t, saturados
    bm, bt = cfg["bandas"]
    rad = {bm: MV.temperatura_a_radiancia(tm, cfg["lam_mir"]), bt: MV.temperatura_a_radiancia(t31, cfg["lam_tir"])}
    if familia == "MODIS":
        rad["TIR32"] = MV.temperatura_a_radiancia(t32, 12.02)
    else:
        rad["saturado_mir"] = sat
    ang = {q: np.full(LA.shape, x) for q, x in (("solar_zenith", sol[0]), ("solar_azimuth", sol[1]), ("sensor_zenith", sat_zen),
                                               ("sensor_azimuth", 0.0))}
    return rad, LA, LO, ang


def correr(familia, volcan="Villarrica", gr=None, **k):
    rad, la, lo, ang = gr or granulo(familia, volcan, **k)
    v = V[volcan]
    return MV.calcular_vrp_granulo(rad, la, lo, ang, volcan, v.get("vent_lat", v["lat"]), v.get("vent_lon", v["lon"]),
                                   v["inner_radius_km"], "X", familia=familia)


def marca(r):
    return r["diag_codigo_mirova"].get("reglas_mirova")


# ------------------------------------------------------------------------------------------------ apagadas y marca
@pytest.mark.parametrize("familia", ["VIIRS750", "VIIRS375", "MODIS"])
@pytest.mark.parametrize("sol", [NOCHE, DIA, REFLEJO], ids=["noche", "dia", "reflejo"])
def test_apagadas_no_dejan_ninguna_marca(familia, sol):
    r = correr(familia, sol=sol)
    assert "reglas_mirova" not in r["diag_codigo_mirova"]
    assert r["diag_codigo_mirova"]["motivo_vacio"] == ("sunglint" if sol == REFLEJO else None)
    assert "caja_" not in r["diag_codigo_mirova"]["roi"]


@pytest.mark.parametrize("sol", [NOCHE, DIA, REFLEJO], ids=["noche", "dia", "reflejo"])
def test_viirs_750_no_cambia_con_todo_encendido_salvo_el_fondo(monkeypatch, sol):
    a = repr(correr("VIIRS750", sol=sol))
    poner(monkeypatch, **{**TODO, "ENABLE_VIIRS_FONDO_DESDE_SUR": False})
    assert repr(correr("VIIRS750", sol=sol)) == a


@pytest.mark.parametrize("familia,volcan,sol,esperada", [
    ("VIIRS750", "Lascar", NOCHE, ["viirs_fondo_desde_sur"]),
    ("VIIRS375", "Lascar", NOCHE, ["v375_caja_2500m", "v375_techo_367k", "viirs_fondo_desde_sur"]),
    ("VIIRS375", "Lascar", DIA, ["v375_caja_2500m", "v375_dia_20_15", "v375_piso_dia_004", "v375_sin_corte_reflejo", "v375_techo_367k", "viirs_fondo_desde_sur"]),
    ("VIIRS375", "PuyehueCordonCaulle", NOCHE, ["v375_caja_2500m_r-4000_-250_5000_8750", "v375_techo_367k", "viirs_fondo_desde_sur"]),
    ("VIIRS375", "Chaiten", NOCHE, ["v375_caja_3500m", "v375_techo_367k", "viirs_fondo_desde_sur"]),
    ("VIIRS375", "Tupungatito", NOCHE, ["v375_techo_367k", "viirs_fondo_desde_sur"]),
    ("MODIS", "Chaiten", NOCHE, ["modis_banda32_paper"]),
    ("MODIS", "Copahue", DIA, ["modis_banda32_paper", "modis_caja_3500m", "modis_sin_corte_reflejo"]),
    ("MODIS", "Villarrica", NOCHE, ["modis_banda32_paper"])])
def test_el_record_dice_con_que_reglas_se_midio(monkeypatch, familia, volcan, sol, esperada):
    poner(monkeypatch, **TODO)
    r = correr(familia, volcan, sol=sol)
    assert marca(r) == esperada
    json.dumps(marca(r))
    assert RG.vigentes(PERFIL, familia, volcan, r["diag_codigo_mirova"]["dayflag"]) == esperada


def test_la_marca_tambien_va_en_la_escena_no_medida(monkeypatch):
    poner(monkeypatch, ENABLE_V375_TECHO_367K=True)
    r = correr("VIIRS375", sol=REFLEJO)
    assert r["diag_codigo_mirova"]["motivo_vacio"] == "sunglint" and marca(r) == ["v375_techo_367k"]


@pytest.mark.parametrize("clave", sorted(APAGADO))
def test_cada_interruptor_enciende_solo_su_regla(clave):
    from types import SimpleNamespace
    una = SimpleNamespace(ENABLE_V375_SATURADAS_AL_TECHO=True, ENABLE_MODIS_FILAS_GRADOS_FONDO=True, **DE_S251, **dict(APAGADO, **{clave: TODO[clave]}))
    vistas = {x for f in ("VIIRS375", "VIIRS750", "MODIS") for d in (0, 1) for v in ("Copahue", "PuyehueCordonCaulle")
              for x in RG.vigentes(una, f, v, d)}
    assert len(vistas) == 1, vistas


# ------------------------------------------------------------------------------------------------ 1. techo
def test_el_techo_es_la_radiancia_de_367_kelvin_con_la_planck_de_mirova():
    assert MV.TECHO_I04_367K_W == pytest.approx(4.54325, abs=5e-6)


def test_la_saturada_entra_con_el_techo_nuevo_y_las_demas_no_cambian(monkeypatch):
    k = dict(focos=((0, 0, 340.0),), saturados=True)
    a = correr("VIIRS375", **k)
    poner(monkeypatch, ENABLE_V375_TECHO_367K=True)
    b = correr("VIIRS375", **k)
    assert a["n_anomalous_pixels"] == b["n_anomalous_pixels"] >= 1
    # la interpolación es lineal: el exceso de cada techo sobre el suelo es proporcional
    fondo = float(MV.temperatura_a_radiancia(270.0, 3.74))
    assert b["vrp_mw"] / a["vrp_mw"] == pytest.approx((MV.TECHO_I04_367K_W - fondo) / (MV.TECHO_I04_W - fondo), rel=0.01)
    assert b["diag_codigo_mirova"]["px_saturados_al_techo"] == 1
    # la cifra con el valor del archivo no depende del techo
    assert a["diag_codigo_mirova"]["vrp_mw_valor_archivo"] == b["diag_codigo_mirova"]["vrp_mw_valor_archivo"] > 0


def test_sin_llevar_saturadas_al_techo_la_regla_no_rige_ni_se_marca(monkeypatch):
    monkeypatch.setattr(PERFIL, "ENABLE_V375_SATURADAS_AL_TECHO", False)
    a = repr(correr("VIIRS375", saturados=True))
    poner(monkeypatch, ENABLE_V375_TECHO_367K=True)
    assert repr(correr("VIIRS375", saturados=True)) == a


# ------------------------------------------------------------------------------------------------ 2 y 5. cajas
def _box(familia, volcan):
    cfg = MV.FAMILIAS[familia]
    g = MV.grilla_del_volcan(volcan, paso_m=cfg["paso_m"], clave_roi=cfg["clave_roi"])
    c = RG.caja(PERFIL, familia, volcan)
    return None if c is None else MV.con_caja(np.zeros((g["n"], g["n"])), g, c)


def _lados(b):
    f, c = np.nonzero(b == 2)
    return f.min(), f.max(), c.min(), c.max(), len(f)


def test_un_solo_semiancho_da_las_tres_cajas_de_siempre():
    """2,5 km alrededor de (X0, Y0): 5 x 5 en MODIS, 7 x 7 en VIIRS 750 (la del .m) y 14 x 14 en VIIRS 375."""
    for familia, clave, lado, ini in (("MODIS", "roi_modis", 5, 23), ("VIIRS750", "roi_v750", 7, 30), ("VIIRS375", "roi_v375", 14, 60)):
        g = MV.grilla_del_volcan("Lascar", paso_m=MV.FAMILIAS[familia]["paso_m"], clave_roi=clave)
        b = MV.con_caja(np.zeros((g["n"], g["n"])), g, {"semiancho_m": 2500})
        assert _lados(b) == (ini, ini + lado - 1, ini, ini + lado - 1, lado ** 2), familia


def test_que_caja_toca_a_cada_volcan(monkeypatch):
    dos = ("PuyehueCordonCaulle", "Tupungatito")
    assert all(_box(f, v) is None for f in ("VIIRS375", "MODIS", "VIIRS750") for v in V)
    poner(monkeypatch, ENABLE_V375_CAJA_CENTRO=True)
    once = [v for v in V if V[v].get("mirova_monitored")]
    assert len(once) == 11
    for v in once:
        assert _box("VIIRS375", v) is None if v in dos else _lados(_box("VIIRS375", v)) == (60, 73, 60, 73, 196), v
    poner(monkeypatch, ENABLE_V375_CAJA_7KM=True, ENABLE_V375_CAJA_CAULLE=True, ENABLE_MODIS_CAJA_PROPIA=True)
    assert {v for v in once if _box("VIIRS375", v) is not None and _lados(_box("VIIRS375", v))[4] == 324} == {"Chaiten", "Copahue"}
    assert _lados(_box("VIIRS375", "Chaiten"))[:4] == (58, 75, 58, 75)
    assert {v: _lados(_box("MODIS", v)) for v in V if _box("MODIS", v) is not None} == {v: (22, 28, 22, 28, 49) for v in ("Copahue",)}
    assert _box("VIIRS375", "Tupungatito") is None and all(_box("VIIRS750", v) is None for v in V)


def test_la_caja_de_caulle_es_la_central_mas_el_crater_de_2011(monkeypatch):
    poner(monkeypatch, ENABLE_V375_CAJA_CAULLE=True)
    b = _box("VIIRS375", "PuyehueCordonCaulle")
    esp = np.zeros((134, 134))
    esp[60:74, 60:74] = 2
    esp[43:54, 56:67] = 2        # centros de y +8750 a +5000 m y de x -4000 a -250 m, los bordes incluidos
    assert np.array_equal(b, esp)


def test_la_caja_nueva_reemplaza_a_la_del_crater_y_guarda_el_resto():
    g = MV.grilla_del_volcan("Lascar", paso_m=375.0, clave_roi="roi_v375")
    v = V["Lascar"]
    hoy = MV.caja_v375(g, v["vent_lat"], v["vent_lon"])
    b = MV.con_caja(hoy, g, {"semiancho_m": 2500})
    assert np.array_equal(b > 0, hoy > 0) and (b == 2).sum() == 196 and (hoy == 2).sum() == 169


@pytest.mark.parametrize("fila,entra", [(60, True), (59, False)])
def test_un_foco_debil_en_el_borde_de_la_caja_de_14_solo_se_ve_dentro(monkeypatch, fila, entra):
    """A 6 celdas del centro el umbral sensible lo ve; una celda más allá manda el de lejos."""
    norte = (66.33 - fila) * 0.375
    gr = granulo("VIIRS375", "Lascar", focos=((0, norte, 279.0),), ruido=0.02)
    poner(monkeypatch, ENABLE_V375_CAJA_CENTRO=True)
    r = correr("VIIRS375", "Lascar", gr=gr)
    zonas = {p["fila"] for p in r["anomaly_pixels"]}
    assert (fila in zonas) is entra, zonas
    assert r["diag_codigo_mirova"]["roi"] == "caja_2500m"


def test_una_caja_propia_se_pone_en_los_datos_sin_tocar_codigo(monkeypatch):
    datos = json.loads(json.dumps(RG.cajas()))
    datos["VIIRS375"]["enable_v375_caja_centro"]["Tupungatito"] = {"semiancho_m": 3000}
    monkeypatch.setattr(RG, "cajas", lambda: datos)
    poner(monkeypatch, ENABLE_V375_CAJA_CENTRO=True)
    r = correr("VIIRS375", "Tupungatito")
    assert marca(r) == ["v375_caja_3000m"] and r["diag_codigo_mirova"]["roi"] == "caja_3000m"


@pytest.mark.parametrize("mala", [2500, {}, {"semiancho_m": 0}, {"semiancho_m": "2500"}, {"semiancho_m": 2500, "lado": 3}, {"semiancho_m": 26000},
                                  {"semiancho_m": 2500, "rectangulo_m": [1, 2, 3]}, {"semiancho_m": 2500, "rectangulo_m": [5, 1, 0, 9]}])
def test_una_caja_mal_escrita_es_error(monkeypatch, mala):
    monkeypatch.setattr(RG, "cajas", lambda: {"VIIRS375": {"enable_v375_caja_centro": {"por_defecto": mala}}})
    poner(monkeypatch, ENABLE_V375_CAJA_CENTRO=True)
    with pytest.raises(ValueError):
        RG.caja(PERFIL, "VIIRS375", "Lascar")


def test_todo_interruptor_de_caja_de_los_datos_existe():
    assert {c for d in RG.cajas().values() for c in d} == {"enable_v375_caja_centro", "enable_v375_caja_7km", "enable_v375_caja_caulle",
                                                           "enable_modis_caja_propia"} <= set(RG.CLAVES.values())


def test_el_marcador_de_saturadas_cubre_la_caja_que_se_uso(monkeypatch):
    """A118: el radio en que se cuentan las saturadas sigue a la caja; si no, una saturada dentro de ella no se contaría."""
    a = correr("VIIRS375", "Lascar", saturados=True)["diag_codigo_mirova"]["px_saturados_radio_km"]
    assert a == 3.447
    poner(monkeypatch, ENABLE_V375_CAJA_CENTRO=True, ENABLE_V375_CAJA_CAULLE=True)
    b = correr("VIIRS375", "Lascar", saturados=True)["diag_codigo_mirova"]["px_saturados_radio_km"]
    g = MV.grilla_del_volcan("Lascar", paso_m=375.0, clave_roi="roi_v375")
    p = MV.posicion_de(g, V["Lascar"]["vent_lat"], V["Lascar"]["vent_lon"])
    lejos = max(np.hypot(f - p[0], c - p[1]) for f in (59.5, 73.5) for c in (59.5, 73.5)) * 0.375
    assert b == pytest.approx(lejos, abs=1e-3) and b > 14 * 0.375 / 2 * 2 ** .5 - 0.01
    # en Caulle el cráter está en el rectángulo y la esquina lejana es la del cuadro central
    c = correr("VIIRS375", "PuyehueCordonCaulle", saturados=True)["diag_codigo_mirova"]["px_saturados_radio_km"]
    g = MV.grilla_del_volcan("PuyehueCordonCaulle", paso_m=375.0, clave_roi="roi_v375")
    p = MV.posicion_de(g, V["PuyehueCordonCaulle"]["vent_lat"], V["PuyehueCordonCaulle"]["vent_lon"])
    esq = [(y, x) for ys, xs in (((59.5, 73.5), (59.5, 73.5)), ((42.5, 53.5), (55.5, 66.5))) for y in ys for x in xs]
    assert c == pytest.approx(max(np.hypot(y - p[0], x - p[1]) for y, x in esq) * 0.375, abs=1e-3)


def test_modis_caja_de_7_ve_el_foco_debil_a_tres_celdas(monkeypatch):
    gr = granulo("MODIS", "Copahue", focos=((3.0, 0.0, 278.0),), ruido=0.02)
    a = correr("MODIS", "Copahue", gr=gr)
    poner(monkeypatch, ENABLE_MODIS_CAJA_PROPIA=True)
    b = correr("MODIS", "Copahue", gr=gr)
    assert a["n_anomalous_pixels"] < b["n_anomalous_pixels"]
    assert marca(b) == ["modis_caja_3500m"]
    assert repr(correr("MODIS", "Villarrica")) == repr(_con(monkeypatch, "MODIS", "Villarrica", ENABLE_MODIS_CAJA_PROPIA=False))


def _con(mp, familia, volcan, **k):
    poner(mp, **k)
    return correr(familia, volcan)


# ------------------------------------------------------------------------------------------------ 3. día
def _s1(r, p="pasada1"):
    return r["diag_codigo_mirova"]["s1"][p]


def test_de_dia_veinte_desviaciones_lejos_y_quince_cerca(monkeypatch):
    # sin focos y con ruido grande, el umbral es mu + s sd y no el piso
    k = dict(sol=DIA, focos=(), ruido=6.0)
    a = _s1(correr("VIIRS375", **k))
    poner(monkeypatch, ENABLE_V375_DIA_20_15=True)
    r = correr("VIIRS375", **k)
    b = _s1(r)
    for q in ("nti", "eti"):
        assert a[f"u_{q}1"] == a[f"u_{q}2"] == b[f"u_{q}2"] == pytest.approx(a[f"mu_{q}"] + 15 * a[f"sd_{q}"], abs=3e-5)
        assert b[f"u_{q}1"] == pytest.approx(b[f"mu_{q}"] + 20 * b[f"sd_{q}"], abs=3e-5)
    # celda_decisiva compara con el umbral de SU zona
    cd = r["diag_codigo_mirova"]["s1"]["celda_decisiva"]
    assert cd["u_nti"] == r["diag_codigo_mirova"]["s1"][f"pasada{cd['pase']}"][f"u_nti{2 if cd['zona'] == 2 else 1}"]


def test_de_dia_el_piso_es_004_cerca_y_lejos(monkeypatch):
    k = dict(sol=DIA, focos=(), ruido=0.02)       # tarde pareja: mandan los pisos y no la desviación
    a = _s1(correr("VIIRS375", **k))
    poner(monkeypatch, ENABLE_V375_PISO_DIA_004=True)
    b = _s1(correr("VIIRS375", **k))
    for u in ("u_nti1", "u_nti2", "u_eti1", "u_eti2"):
        assert (a[u], b[u]) == (0.02, 0.04), u
    # con la escena despareja manda la desviación y el piso no se nota
    k["ruido"] = 6.0
    con = _s1(correr("VIIRS375", **k))
    poner(monkeypatch, ENABLE_V375_PISO_DIA_004=False)
    assert con == _s1(correr("VIIRS375", **k)) and con["u_nti2"] > 0.04


def test_de_noche_y_en_modis_las_reglas_del_dia_no_rigen(monkeypatch):
    a = repr(correr("VIIRS375")), repr(correr("MODIS", sol=DIA))
    poner(monkeypatch, ENABLE_V375_DIA_20_15=True, ENABLE_V375_PISO_DIA_004=True)
    assert (repr(correr("VIIRS375")), repr(correr("MODIS", sol=DIA))) == a


def test_la_segunda_corrida_con_el_valor_del_archivo_usa_las_mismas_reglas(monkeypatch):
    """vrp_mw_valor_archivo es la misma pasada con otro valor de la saturada: caja, día y reflejo no pueden ser otros."""
    poner(monkeypatch, **TODO)
    vistas, real = [], MV.detectar_mirova
    monkeypatch.setattr(MV, "detectar_mirova", lambda a, b, box, *x, **k: vistas.append((box.tobytes(), x, repr(k))) or real(a, b, box, *x, **k))
    r = correr("VIIRS375", "Lascar", sol=REFLEJO, saturados=True, focos=((0, 0, 357.0),))
    assert r["diag_codigo_mirova"]["vrp_mw_valor_archivo"] > 0
    assert len(vistas) == 2 and vistas[0] == vistas[1]


# ------------------------------------------------------------------------------------------------ 4. banda 32
def _detectar_ref(m, t31, t32, box, variante):
    """El NTI y el ETI escritos aparte, desde el paper: (banda del NTI, lambda, banda y lambda de la temperatura aparente)."""
    ap, la = (t31, 11.03) if variante == "hibrida" else (t32, 12.02)
    nti = (m - t32) / (m + t32)
    esp = MV.temperatura_a_radiancia(MV.radiancia_a_temperatura(ap, la), 3.959)
    return nti, (esp - t32) / (esp + t32)


@pytest.mark.parametrize("variante", ["hibrida", "paper"])
def test_el_nti_usa_la_banda_32_y_la_temperatura_aparente_la_que_dice_la_variante(monkeypatch, variante):
    vistos = {}
    real = MV._pasada_contextual

    def espia(nti, bt, tir, *a, **k):
        vistos.setdefault("x", (nti.copy(), bt.copy(), tir.copy()))
        return real(nti, bt, tir, *a, **k)
    monkeypatch.setattr(MV, "_pasada_contextual", espia)
    poner(monkeypatch, MODIS_BANDA32_NOCHE=variante)
    rad, la, lo, ang = granulo("MODIS")
    r = correr("MODIS", gr=(rad, la, lo, ang))
    g = MV.grilla_del_volcan("Villarrica", paso_m=1000.0, clave_roi="roi_modis")
    m, t31 = MV.remuestrear_grilla(la, lo, rad["MIR"], rad["TIR"], g, en_grados=True)
    t32 = MV.remuestrear_grilla(la, lo, rad["TIR32"], rad["TIR32"], g, en_grados=True)[0]
    nti, esp = _detectar_ref(m, t31, t32, None, variante)
    n, bt, tir = vistos["x"]
    d = (slice(1, -1), slice(1, -1))
    np.testing.assert_allclose(n[d], nti[d], rtol=1e-12)
    e = MV.temperatura_a_radiancia(bt, 3.959)
    np.testing.assert_allclose(((e - tir) / (e + tir))[d], esp[d], rtol=1e-12)
    assert marca(r) == [f"modis_banda32_{variante}"] and r["n_anomalous_pixels"] >= 1


@pytest.mark.parametrize("sol,noche,dia,espera", [(NOCHE, "paper", "apagada", ["modis_banda32_paper"]), (DIA, "paper", "apagada", None),
                                                  (NOCHE, "apagada", "hibrida", None), (DIA, "apagada", "hibrida", ["modis_banda32_hibrida"])])
def test_noche_y_dia_se_eligen_por_separado(monkeypatch, sol, noche, dia, espera):
    a = repr(correr("MODIS", sol=sol))
    poner(monkeypatch, MODIS_BANDA32_NOCHE=noche, MODIS_BANDA32_DIA=dia)
    r = correr("MODIS", sol=sol)
    assert marca(r) == espera and (repr(r) == a) is (espera is None)


@pytest.mark.parametrize("variante", ["hibrida", "paper"])
def test_sin_la_banda_32_no_cae_en_silencio_a_la_31(monkeypatch, variante):
    poner(monkeypatch, MODIS_BANDA32_NOCHE=variante)
    rad, *resto = granulo("MODIS")
    with pytest.raises(ValueError, match="banda 32"):          # el que llama se olvidó de pasarla: error de programa
        correr("MODIS", gr=({k: v for k, v in rad.items() if k != "TIR32"}, *resto))
    r = correr("MODIS", gr=(dict(rad, TIR32=np.full_like(rad["TIR"], np.nan)), *resto))   # el gránulo no la trae: no medida
    d = r["diag_codigo_mirova"]
    assert r["vrp_mw"] == 0.0 and d["motivo_vacio"] == "sin_radiancia_valida" and d["px_radiancia_valida"]["tir"] == 0
    assert marca(r) == [f"modis_banda32_{variante}"]


def test_el_hueco_de_la_banda_32_sobre_el_crater_se_cuenta(monkeypatch):
    """A118: dato_faltante_crater mira la banda térmica que de verdad entró."""
    rad, la, lo, ang = granulo("MODIS")
    v = V["Villarrica"]
    q = MV._haversine(la, lo, v["vent_lat"], v["vent_lon"]) < 1.0
    gr = (dict(rad, TIR32=np.where(q, np.nan, rad["TIR32"])), la, lo, ang)
    assert correr("MODIS", gr=gr)["diag_codigo_mirova"]["px_tir_hueco_crater"] == 0
    poner(monkeypatch, MODIS_BANDA32_NOCHE="hibrida")
    assert correr("MODIS", gr=gr)["diag_codigo_mirova"]["px_tir_hueco_crater"] == q.sum() > 0


def test_el_crater_tapado_por_nube_fria_en_la_32_no_tiene_celda_que_comparar(monkeypatch):
    rad, la, lo, ang = granulo("MODIS", focos=())
    v = V["Villarrica"]
    q = MV._haversine(la, lo, v["vent_lat"], v["vent_lon"]) < 9.0
    gr = (dict(rad, TIR32=np.where(q, MV.temperatura_a_radiancia(190.0, 12.02), rad["TIR32"])), la, lo, ang)
    def decisiva():
        return correr("MODIS", gr=gr)["diag_codigo_mirova"]["s1"]["celda_decisiva"]
    assert decisiva() is not None
    for x in ("hibrida", "paper"):
        poner(monkeypatch, MODIS_BANDA32_NOCHE=x)
        assert decisiva() is None


def test_la_miniatura_y_el_geotiff_muestran_la_banda_que_se_uso(monkeypatch, tmp_path):
    import pipeline.grillas_pasada as GP
    from pipeline.miniaturas import Recolector
    monkeypatch.setattr(MV, "GENERAR_MINIATURA", True)
    monkeypatch.setattr(MV, "GUARDAR_GRILLA", True)
    metas = {}
    for x in ("apagada", "hibrida"):
        poner(monkeypatch, MODIS_BANDA32_NOCHE=x)
        r = correr("MODIS")
        mini = r["_miniatura"]
        r.update(datetime_utc="2026-12-28 05:00", granule="g", sensor="MODIS_TERRA")
        rc = Recolector()
        rc.recoger("Villarrica", r)
        z = np.load(GP.exportar("Villarrica", rc, [r], tmp_path / x)[0])
        metas[x] = (json.loads(str(z["meta"])), z["tir"], mini)
    a, h = metas["apagada"], metas["hibrida"]
    assert (a[0]["banda_tir"], a[0]["lambda_tir_um"]) == ("B31", 11.03)
    assert (h[0]["banda_tir"], h[0]["lambda_tir_um"]) == ("B32", 12.02)
    assert not np.array_equal(a[1], h[1], equal_nan=True)
    assert a[2]["escala_nti"] != h[2]["escala_nti"] and "banda_tir" not in a[2]


class _SD:
    """MOD021KM de juguete: cada banda emisiva trae su número de fila, para ver cuál se lee."""
    nombres = "20,21,22,23,24,25,27,28,29,30,31,32,33,34,35,36"

    def __init__(self, *_):
        pass

    def select(self, n):
        yo = self

        class S:
            def get(self):
                if n == "EV_1KM_Emissive":
                    x = np.stack([np.full((20, 20), i, np.uint16) for i in range(16)])
                    x[11, 0, 0] = x[10, 0, 1] = 65533
                    return x
                return np.zeros((4, 4), np.float32) + np.arange(4)

            def attributes(self):
                return {"radiance_scales": [0.5] * 16, "radiance_offsets": [-i for i in range(16)], "band_names": yo.nombres}

            def endaccess(self):
                pass
        return S()

    def end(self):
        pass


@pytest.fixture
def hdf_de_juguete(monkeypatch):
    import pipeline.process_modis as PM
    monkeypatch.setattr(PM, "SD", _SD, raising=False)
    monkeypatch.setattr(PM, "SDC", type("SDC", (), {"READ": 1}), raising=False)
    monkeypatch.setattr(PM, "HDF4_AVAILABLE", True)
    return PM


def test_el_lector_trae_la_banda_32_solo_si_alguna_regla_la_pide(monkeypatch, hdf_de_juguete):
    assert "TIR32" not in MV.leer_radiancia_modis("x.hdf")
    for k in ("MODIS_BANDA32_NOCHE", "MODIS_BANDA32_DIA"):
        poner(monkeypatch, MODIS_BANDA32_NOCHE="apagada", MODIS_BANDA32_DIA="apagada")
        poner(monkeypatch, **{k: "hibrida"})
        r = MV.leer_radiancia_modis("x.hdf")
        assert r["TIR"][5, 5] == 10 and r["TIR32"][5, 5] == 11 and np.isnan(r["TIR32"][0, 0])


def test_el_lector_nuevo_calibra_igual_que_el_de_siempre(hdf_de_juguete):
    a, b = hdf_de_juguete.leer_banda_emisiva("x.hdf", "31"), hdf_de_juguete.read_modis_l1b("x.hdf")["band31"]
    assert a.dtype == b.dtype and np.array_equal(a, b, equal_nan=True) and np.isnan(a[0, 1])


def test_la_banda_32_se_busca_por_su_nombre(monkeypatch, hdf_de_juguete):
    monkeypatch.setattr(_SD, "nombres", _SD.nombres.replace("31,32", "32,31"))
    assert hdf_de_juguete.leer_banda_emisiva("x.hdf", "32")[5, 5] == 10


def test_si_el_archivo_no_nombra_la_banda_32_el_lector_se_detiene(monkeypatch, hdf_de_juguete):
    monkeypatch.setattr(_SD, "nombres", _SD.nombres.replace(",32", ""))
    poner(monkeypatch, MODIS_BANDA32_NOCHE="paper")
    with pytest.raises(ValueError, match="banda 32"):
        MV.leer_radiancia_modis("x.hdf")


# ------------------------------------------------------------------------------------------------ 6. reflejo
@pytest.mark.parametrize("familia,clave", [("MODIS", "ENABLE_MODIS_SIN_CORTE_REFLEJO"), ("VIIRS375", "ENABLE_V375_SIN_CORTE_REFLEJO")])
def test_sin_corte_de_reflejo_el_detector_corre_en_su_sensor(monkeypatch, familia, clave):
    otra = "VIIRS375" if familia == "MODIS" else "MODIS"
    poner(monkeypatch, **{clave: True})
    r = correr(familia, sol=REFLEJO)
    d = r["diag_codigo_mirova"]
    assert d["sunglint"] < 12 and d["motivo_vacio"] is None and r["vrp_mw"] > 0
    assert correr(otra, sol=REFLEJO)["diag_codigo_mirova"]["motivo_vacio"] == "sunglint"


def test_sin_corte_un_angulo_ausente_sigue_sin_medirse(monkeypatch):
    poner(monkeypatch, **TODO)
    rad, la, lo, ang = granulo("MODIS", sol=DIA)
    r = correr("MODIS", gr=(rad, la, lo, dict(ang, sensor_azimuth=np.full(la.shape, np.nan))))
    assert r["vrp_mw"] == 0.0 and r["diag_codigo_mirova"]["motivo_vacio"] == "angulo_ausente"
    assert not MV.detectar_mirova(*[np.ones((9, 9))] * 3, 1, float("nan"), corte_reflejo=None).any()


# ------------------------------------------------------------------------------------------------ perfiles
def _de(nombre, mp):
    mp.setenv("VRP_PROFILE", nombre)
    return RG.de_thresholds(PERFIL._load_profile()["thresholds"])


def test_ningun_perfil_lleva_las_reglas_que_no_cumplieron_su_prueba(monkeypatch):
    """La caja de 7 km de VIIRS 375 quedó sin dato y el reflejo solar lo decide el dueño. Si alguien enciende una, esta prueba cae.
    Qué perfil lleva las que sí cumplieron lo fija tests/test_encender_viirs_s250.py (A117)."""
    con = set()
    for n in PERFIL.VALID_PROFILES:
        f = _de(n, monkeypatch)
        if f.ENABLE_V375_CAJA_7KM or f.ENABLE_V375_SIN_CORTE_REFLEJO or f.ENABLE_MODIS_SIN_CORTE_REFLEJO:
            con.add(n)
    assert con == set()


def test_el_perfil_nuevo_enciende_lo_que_cumplio_su_prueba__sellada(monkeypatch):
    """Fuera quedan el reflejo (lo decide el dueño) y la caja de 7 km de VIIRS 375 (su prueba sellada quedó SIN DATO)."""
    f = _de("_s172_retro_s250", monkeypatch)
    assert {k: getattr(f, k) for k in APAGADO} == dict(TODO, ENABLE_V375_CAJA_7KM=False, MODIS_BANDA32_NOCHE="hibrida", MODIS_BANDA32_DIA="hibrida", ENABLE_V375_SIN_CORTE_REFLEJO=False,
                                                    ENABLE_MODIS_SIN_CORTE_REFLEJO=False)


@pytest.mark.parametrize("perfil", ["mirova_equivalent", "_s172_retro_s248", "_s172_retro_s250", "_s172_retro_s251"])
def test_las_claves_del_yaml_son_las_que_lee_el_codigo(perfil):
    """A89: el valor que resuelve pipeline.profile es el que arma de_thresholds, y las claves están escritas en el YAML.
    S251: las tres nuevas no están en los perfiles de antes (ahí valen apagadas); el que las lleva las escribe."""
    import subprocess
    codigo = ("import json, pipeline.profile as p, pipeline.reglas_mirova as r; f = r.de_thresholds(p._load_profile()['thresholds']); "
              "print('@@' + json.dumps([[k, getattr(p, k), getattr(f, k), c in p._t] for k, c in r.CLAVES.items()]))")
    s = subprocess.run([sys.executable, "-c", codigo], cwd=REPO, env=dict(os.environ, VRP_PROFILE=perfil), capture_output=True, text=True)
    assert s.returncode == 0, s.stderr
    filas = json.loads(s.stdout.split("@@")[1])
    assert set(APAGADO) <= {k for k, *_ in filas}
    sin_escribir = set() if perfil == "_s172_retro_s251" else set(DE_S251)
    assert all(a == b for _, a, b, _ in filas) and {k for k, *_, escrita in filas if not escrita} == sin_escribir, filas


@pytest.mark.parametrize("malo", [True, "si", "banda32", None])
def test_un_valor_desconocido_de_la_banda_32_es_error(malo):
    with pytest.raises(ValueError):
        RG.de_thresholds({"modis_banda32_noche": malo})


# ------------------------------------------------------------------------------------------------ fondo desde el sur (D47)
FOCO_5 = tuple((e, n, 330.0 + 5 * e + 8 * n) for e, n in ((0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1), (2, 2)))


def test_el_fondo_desde_el_sur_es_el_de_la_matriz_volteada():
    r = np.random.default_rng(7)
    a = 0.4 + r.normal(0, .02, (30, 30))
    m = np.zeros(a.shape, bool)
    m[12, 10:13] = m[13, 11:13] = True
    norte, sur, volteada = MV.vrp_mirova(a, m), MV.vrp_mirova(a, m, desde_sur=True), MV.vrp_mirova(a[::-1], m[::-1])
    assert sur["L_bk"] == pytest.approx(volteada["L_bk"], abs=1e-12) and sur["L_hot"] == norte["L_hot"]
    assert abs(sur["L_bk"] - norte["L_bk"]) > 1e-4                       # el caso separa las dos: si no, no prueba nada


def test_el_fondo_desde_el_sur_cambia_la_cifra_y_no_las_celdas(monkeypatch):
    gr = granulo("VIIRS375", focos=tuple((e * .375, n * .375, t) for e, n, t in FOCO_5), ruido=1.5)
    a = correr("VIIRS375", gr=gr)
    poner(monkeypatch, ENABLE_VIIRS_FONDO_DESDE_SUR=True)
    b = correr("VIIRS375", gr=gr)
    assert a["n_anomalous_pixels"] == b["n_anomalous_pixels"] >= 4
    assert a["vrp_mw"] != b["vrp_mw"] and b["vrp_mw"] == pytest.approx(a["vrp_mw"], rel=.05)
    assert b["primary_cluster"]["vrp_mw"] == b["vrp_mw"]


@pytest.mark.parametrize("familia,saturados,llamadas", [("VIIRS750", False, 1), ("VIIRS375", False, 1), ("VIIRS375", True, 2)])
def test_el_fondo_desde_el_sur_llega_a_todas_las_sumas(monkeypatch, familia, saturados, llamadas):
    """Con una saturada la cifra se calcula dos veces (la segunda con el valor del archivo): las dos con el mismo fondo."""
    vistos, orig = [], MV.vrp_mirova
    monkeypatch.setattr(MV, "vrp_mirova", lambda *a, **k: vistos.append(k.get("desde_sur", False)) or orig(*a, **k))
    for v in (False, True):
        vistos.clear()
        poner(monkeypatch, ENABLE_VIIRS_FONDO_DESDE_SUR=v)
        correr(familia, saturados=saturados)
        assert vistos == [v] * llamadas


def test_modis_no_usa_el_fondo_desde_el_sur(monkeypatch):
    a = repr(correr("MODIS", focos=FOCO_5))
    poner(monkeypatch, ENABLE_VIIRS_FONDO_DESDE_SUR=True)
    assert repr(correr("MODIS", focos=FOCO_5)) == a
