# -*- coding: utf-8 -*-
"""S213 (auditoría de Codex, ronda 11, R11FY-102; decisión 1 del acta
docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA11_2026-12-06.md; A45 aprobado por Nicolás, tag `pre-s212-store-r11fy102`).

EL FENÓMENO. MIROVA publica cada pasada desde el producto NRT de NASA y no la recalcula cuando llega el Standard. Desde
#1185 (S210, R8FU-103) store.py mantiene el NRT si el Standard medido da vuelta la alerta, y guarda el Standard en
`standard_alternativo`. Pero esa regla miraba sólo si hay alerta (píxeles y vrp_mw), no dónde está. El tablero, en su
vista por defecto («Solo cráter»), publica la alerta sólo si es de cráter: `mirovaEqVrp` (frontend/index.html) da 0 si
`distance_class` existe y no es "summit", o si el centroide del cúmulo (`primary_cluster.centroid_dist_km`) cae fuera
del radio del cráter del volcán. Si el Standard mueve el foco de dentro a fuera del radio (o al revés), lo publicado
cambia sin que la regla se active. Latente: 0 de 263 pares con alerta en las dos versiones (S211, 12-nov a 3-dic).

EL ARREGLO. La comparación mira también si la alerta se publica en el cráter, con el mismo predicado del tablero: clase
"summit" (o sin clase) y centroide dentro del radio; el radio es `inner_radius_km` del volcán y, en los volcanes de la
sombra que no lo tienen, los 5 km que el tablero les asigna (frontend/index.html, mapa VOLCANOES, y
RADIO_CUMBRE_SOMBRA_KM). Si cambia, se mantiene el NRT y el Standard queda en `standard_alternativo`, ahora con su
`distance_class` y su `final_hotspot_dist_km` (si sólo cambió la posición, el valor guardado sale igual al del NRT).

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) Si lo medido estuviera roto, ¿fallaría? Sí: con el store.py del tag
`pre-s212-store-r11fy102` el Standard reemplaza al NRT en los casos de cruce de radio y las aserciones de versión
caen (rojo guardado en D:\\vrp-trabajo\\temporales\\s213\\r11fy102\\rojo.txt). (2) Si el instrumento estuviera
muerto, ¿se vería distinto? Sí: los controles (corrección de valor dentro del cráter, corrección lejana, cruce de 3 a
3,4 km en la sombra) exigen el reemplazo y fallarían si el arreglo rehusara todo; y la prueba de la constante falla si
el radio de la sombra del store se separa del del tablero.
"""
import copy
import re
from pathlib import Path

import pytest

from pipeline import store

RAIZ = Path(__file__).resolve().parents[1]


def r(ver="nrt", vrp=5.0, dist=0.5, clase="auto", inner=5.0, motivo=None):
    """Record mínimo de la vía. clase="auto": la del procesador (summit si dist <= inner); None: sin clase (sombra)."""
    if clase == "auto":
        clase = ("summit" if dist <= inner else "far") if vrp else None
    return dict(datetime_utc="2026-11-08 08:00", sensor="MODIS_TERRA", product_version=ver,   # S248: Aqua ya no pasa a la definitiva
                granule=ver + ".hdf", via_codigo_mirova=True, n_anomalous_pixels=3 if vrp else 0,
                vrp_mw=vrp, distance_class=clase, hotspot_dist_km=dist, final_hotspot_dist_km=dist,
                final_hotspot_source="codigo_mirova", diag_codigo_mirova=dict(motivo_vacio=motivo),
                primary_cluster=dict(vrp_mw=vrp, centroid_dist_km=dist))


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DATA_DIR", tmp_path)

    def put(rec, **kw):
        store.append_record("caso", copy.deepcopy(rec), **kw)
        return store.get_records("caso")
    return put


# ---- (a) y (b): el Standard cruza el radio del cráter con la misma alerta -------------------------------------------

def test_a_foco_de_crater_que_el_standard_saca_del_radio_se_mantiene(app):
    app(r(dist=0.5), inner_radius_km=5)
    got = app(r("standard", dist=12.0), inner_radius_km=5)
    assert len(got) == 1
    g = got[0]
    assert g["product_version"] == "nrt" and g["distance_class"] == "summit" and g["final_hotspot_dist_km"] == 0.5, g
    alt = g["standard_alternativo"]
    assert alt["product_version"] == "standard" and alt["vrp_mw"] == 5.0
    assert alt.get("distance_class") == "far" and alt.get("final_hotspot_dist_km") == 12.0, alt


def test_b_foco_lejano_que_el_standard_mete_al_crater_se_mantiene(app):
    app(r(dist=12.0), inner_radius_km=5)
    g = app(r("standard", dist=0.5), inner_radius_km=5)[0]
    assert g["product_version"] == "nrt" and g["distance_class"] == "far", g
    alt = g["standard_alternativo"]
    assert alt.get("distance_class") == "summit" and alt.get("final_hotspot_dist_km") == 0.5, alt


def test_b2_la_comparacion_va_despues_del_guard_a46(app):
    """Un Standard rotulado summit con el cúmulo a 12 km lo pasa a far el guard A46 (store.py); el tablero tampoco lo
    publicaría (centroide > radio). Es un cruce y debe mantener el NRT."""
    app(r(dist=0.5), inner_radius_km=5)
    g = app(r("standard", dist=12.0, clase="summit"), inner_radius_km=5)[0]
    assert g["product_version"] == "nrt", g
    assert g["standard_alternativo"].get("distance_class") == "far"


# ---- (e) volcanes de la sombra: sin clase y sin inner_radius_km; el tablero usa 5 km -----------------------------

def test_e_sombra_sin_clase_cruce_del_radio_de_5_km_se_mantiene(app):
    app(r(dist=2.0, clase=None))
    g = app(r("standard", dist=8.0, clase=None))[0]
    assert g["product_version"] == "nrt" and g["final_hotspot_dist_km"] == 2.0, g
    assert g["standard_alternativo"].get("final_hotspot_dist_km") == 8.0


def test_e_control_sombra_sin_cruce_sigue_reemplazando(app):
    app(r(dist=3.0, clase=None))
    g = app(r("standard", vrp=6.0, dist=3.4, clase=None))[0]
    assert g["product_version"] == "standard" and g["vrp_mw"] == 6.0 and "standard_alternativo" not in g, g


def test_e_borde_centroide_justo_en_el_radio_se_publica(app):
    """El tablero apaga sólo si centroid_dist_km > radio (index.html, mirovaEqVrp): a 5,0 km exactos se publica, a 6,0
    no. Es un cruce."""
    app(r(dist=5.0, clase=None))
    g = app(r("standard", dist=6.0, clase=None))[0]
    assert g["product_version"] == "nrt", g


def test_c_control_radio_propio_del_volcan_cordon_caulle(app):
    """Cordón Caulle tiene radio de cráter de 20 km (KML de MIROVA): de 12 a 3 km no cruza nada y el Standard reemplaza.
    Falla si el store usara 5 km para todos."""
    app(r(dist=12.0, inner=20.0), inner_radius_km=20)
    g = app(r("standard", vrp=7.0, dist=3.0, inner=20.0), inner_radius_km=20)[0]
    assert g["product_version"] == "standard" and g["vrp_mw"] == 7.0 and "standard_alternativo" not in g, g


def test_radio_de_la_sombra_igual_al_del_tablero():
    html = (RAIZ / "frontend" / "index.html").read_text(encoding="utf-8")
    vol = (RAIZ / "frontend" / "volcanes.js").read_text(encoding="utf-8")   # S221: la línea de VOLCANOES se movió de index.html
    m = re.search(r'fuente: "sombra_34", inner_radius_km: (\d+(?:\.\d+)?)', vol)
    k = re.search(r"const RADIO_CUMBRE_SOMBRA_KM = (\d+(?:\.\d+)?);", html)
    assert m and k, "no encontré el radio de la sombra en frontend/index.html"
    assert float(m.group(1)) == float(k.group(1)) == getattr(store, "RADIO_CUMBRE_SOMBRA_KM", None)


# ---- (c) controles: lo publicado no cambia, el Standard sigue reemplazando ------------------------------------------

@pytest.mark.parametrize("d_nrt,d_std,v_std", [(0.5, 0.8, 7.0), (0.5, 4.9, 2.0), (12.0, 15.0, 7.0)])
def test_c_control_corregir_sin_cruzar_el_radio_sigue_reemplazando(app, d_nrt, d_std, v_std):
    app(r(dist=d_nrt), inner_radius_km=5)
    g = app(r("standard", vrp=v_std, dist=d_std), inner_radius_km=5)[0]
    assert g["product_version"] == "standard" and g["vrp_mw"] == v_std and "standard_alternativo" not in g, g


def test_c_control_nrt_sin_medir_lo_reemplaza_un_standard_lejano(app):
    app(r(vrp=0, motivo="escena_invalida"), inner_radius_km=5)
    g = app(r("standard", dist=12.0), inner_radius_km=5)[0]
    assert g["product_version"] == "standard" and g["distance_class"] == "far"


def test_c_control_overwrite_manda(app):
    app(r(dist=0.5), inner_radius_km=5)
    g = app(r("standard", dist=12.0), inner_radius_km=5, overwrite=True)[0]
    assert g["product_version"] == "standard" and g["distance_class"] == "far"


# ---- (d) R8FU-103 sigue igual, ahora con la clase y la distancia en el alternativo ---------------------------------

def test_d_alerta_que_nace_lejos_se_mantiene_y_guarda_su_lugar(app):
    """Volteo de alerta (R8FU-103) aunque no se publique en el cráter: la regla de S210 sigue mandando."""
    app(r(vrp=0), inner_radius_km=5)
    g = app(r("standard", dist=12.0), inner_radius_km=5)[0]
    assert g["product_version"] == "nrt" and g["vrp_mw"] == 0
    assert g["standard_alternativo"].get("distance_class") == "far"
    assert g["standard_alternativo"].get("final_hotspot_dist_km") == 12.0


def test_d_cruce_repetido_no_reescribe_el_archivo(app, tmp_path, monkeypatch):
    """Cada corrida NRT vuelve a ofrecer el Standard; el alternativo no puede cambiar entre corridas. El reloj del store
    avanza 2 h por llamada para que una reescritura no se esconda en el mismo segundo (molde: prueba S210)."""
    from datetime import datetime as _dt, timedelta, timezone
    reloj = {"t": _dt(2026, 12, 6, 8, 0, tzinfo=timezone.utc)}

    class Reloj(_dt):
        @classmethod
        def now(cls, tz=None):
            reloj["t"] += timedelta(hours=2)
            return reloj["t"]

    monkeypatch.setattr(store, "datetime", Reloj)
    app(r(dist=0.5), inner_radius_km=5)
    app(r("standard", dist=12.0), inner_radius_km=5)
    archivo = next(tmp_path.glob("*.json"))
    antes = archivo.read_bytes()
    app(r("standard", dist=12.0), inner_radius_km=5)
    assert archivo.read_bytes() == antes
