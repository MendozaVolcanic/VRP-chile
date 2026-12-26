# -*- coding: utf-8 -*-
"""S214 (auditoría integral S213, hallazgos A-303 y VA-01, CONFIRMADOS por el verificador VA): el encabezado del detalle
y el popup del mapa general dicen «Sin anomalía», no «Sin datos», a un volcán vigilado y tranquilo.

QUÉ PASABA. Desde S180 la tarjeta dice «Sin anomalía» cuando el volcán tiene una pasada medida en las últimas 48 h y
ninguna anomalía publicada; «Sin datos» queda para cuando no hay pasada medida (S192, F5-101; S207, R7FT-110). El
criterio vive en `rotuloNivel`, pero el encabezado del detalle (`level.label + " · máx "`) y el popup del mapa general
(`lv.label`) seguían usando el rótulo crudo del nivel cero. En el sitio vivo del 2026-12-06, 47 de los 53 volcanes del
mapa decían «Sin datos» en el popup teniendo una pasada medida en 48 h, 5 de ellos de los 11 Tier A
(experiments/_s213_audit/va/VEREDICTO.md, s_navegador_salidas.txt). La misma pantalla se contradecía: la tarjeta
«Sin anomalía», el detalle y el popup «Sin datos».

POR QUÉ IMPORTA. «Sin datos» se lee como «el sistema no mira ese volcán». Para el turno es otra cosa que «se midió y no
hubo nada»: lo primero pide revisar la cadena, lo segundo no.

QUÉ FIJA, con la página entera de index.html en node (arnés de tests/test_tablero_falla_de_carga_r4fef.py; el `L` de
Leaflet se cambia por uno que guarda el HTML de cada popup):
(1) Llaima (Tier A) con una pasada nocturna de hace 6 h y 0 MW: el encabezado del detalle dice «Sin anomalía · máx» y
    el popup del mapa «Sin anomalía»; ninguno dice «Sin datos».
(2) Antuco (preliminar) con la sombra detenida hace 6 días: el detalle y el popup siguen en «Sin datos» (sin pasada en
    48 h el sistema no sabe si hay anomalía, R7FT-110). Es el control de que el arreglo no pinta «Sin anomalía» siempre.
(3) La tarjeta, el detalle y el popup de un mismo volcán dicen lo mismo (el caso que vio el verificador en Copahue).
(4) Verificador limpio del PR #1203 (mutantes M7 y M9 sobrevivían): Llaima con una detección de 0,5 MW conserva «Muy
    Bajo» y su potencia en el popup y el detalle; con su única pasada reciente como escena sin datos sigue en «Sin
    datos» (la pasada que cuenta es la de `lastEventTime`, no la última fila cruda).
Sólo cambia el rótulo: nivel, color, tamaño del marcador y valores quedan igual.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Contra origin/main previo (420146b57) (1) y (3)
caen: detalle y popup decían «Sin datos». Las mutaciones van en la descripción del PR. (2) ¿Y si la carga muriera?
`_correr` exige returncode 0, cada caso exige 53 tarjetas sin errores de script y al menos 53 popups de volcán; si el
arnés cambia y el reemplazo del `L` no encuentra su línea, la prueba cae con mensaje.
"""
import json
import shutil
import subprocess

import pytest

import test_tablero_falla_de_carga_r4fef as arnes  # noqa: E402

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="el tablero se prueba con node")

L_ORIGINAL = "const L = new Proxy(function () {}, { get: (t, k) => (k === 'then' ? undefined : L), apply: () => L, construct: () => L });"
# Mismo talón, pero `bindPopup(html)` guarda el HTML en estado.popups (lo que el turno lee al tocar el marcador).
L_CON_POPUPS = ("estado.popups = [];\n  const L = new Proxy(function () {}, { get: (t, k) => (k === 'then' ? undefined : "
                "k === 'bindPopup' ? (h => { estado.popups.push(String(h)); return L; }) : L), apply: () => L, construct: () => L });")
ANTES_DE_LEER = "  leer();\n  if (caso.detalle) {"
CON_POPUPS = "  leer();\n  if (caso.focos) P.ev('showHotspots = true; updateHotspotLayer()');\n  out.popups = estado.popups;\n  if (caso.detalle) {"
# El caso puede cambiarle campos al record de Llaima (`llaima`): una detección con potencia o una escena sin datos.
REC_ORIGINAL = "records: [record('VIIRS_NOAA20', /sombra_34\\//.test(u) ? estado.edadSombraH : null)] });"
REC_LLAIMA = ("records: [Object.assign(record('VIIRS_NOAA20', /sombra_34\\//.test(u) ? estado.edadSombraH : null), "
              "(/mirova_equivalent\\/Llaima/.test(u) && estado.llaima) || (/sombra_34\\/Antuco/.test(u) && estado.antuco) || {})] });")
ESTADO_ORIGINAL = "search: caso.search };"
ESTADO_LLAIMA = "search: caso.search, llaima: caso.llaima, antuco: caso.antuco };"


def _correr(casos):
    h = arnes.HARNESS
    for viejo, que in ((L_ORIGINAL, "su talón de Leaflet"), (ANTES_DE_LEER, "su lectura"),
                       (REC_ORIGINAL, "su record sintético"), (ESTADO_ORIGINAL, "su estado")):
        assert h.count(viejo) == 1, "el arnés de test_tablero_falla_de_carga_r4fef cambió " + que
    h = (h.replace(L_ORIGINAL, L_CON_POPUPS).replace(ANTES_DE_LEER, CON_POPUPS).replace(REC_ORIGINAL, REC_LLAIMA)
         .replace(ESTADO_ORIGINAL, ESTADO_LLAIMA))
    datos = {"front": str(arnes.FRONT), "ahora": "2026-11-25T07:00:00Z", "casos": casos}
    r = subprocess.run(["node", "-e", h], input=json.dumps(datos), capture_output=True, text=True,
                       encoding="utf-8", timeout=600)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _popup(caso, display):
    """El popup del marcador del volcán en el mapa general (empieza con su nombre en negrita)."""
    p = [x for x in caso["popups"] if x.startswith("<b>" + display + "</b><br>")]
    assert len(p) >= 1, "no encontré el popup de " + display
    return p[-1]   # el último dibujo del mapa (buildOverviewMap se llama más de una vez)


def _encabezado(detalle):
    """Nombre, región y rótulo del nivel: el detalle hasta el enlace a MIROVA o la primera pestaña de sensor. S239: sin nivel
    el rótulo ya no lleva «· máx», así que esa marca no sirve para cortar."""
    i = detalle.find("MODIS(")
    assert i > 0, detalle[:300]
    return detalle[:i]


# Llaima con una detección de 0,5 MW en el cráter (nivel «Muy Bajo»): el rótulo del nivel no se toca.
DETECCION = {"vrp_mw": 0.5, "n_anomalous_pixels": 2, "distance_class": "summit", "t_max_k": 330.0,
             "primary_cluster": {"vrp_mw": 0.5, "centroid_dist_km": 1.0, "n_pixels": 2,
                                 "centroid_lat": -38.69, "centroid_lon": -71.73}}
FOCO = {"hotspot_lat": -38.69, "hotspot_lon": -71.73}   # con posición, la detección también tiene globo en el mapa general
# Llaima con su única pasada reciente como escena sin datos (S183): no es pasada medida.
ESCENA_SIN_DATOS = {"diag_codigo_mirova": {"motivo_vacio": "escena_invalida"}}


@pytest.fixture(scope="module")
def pagina():
    return _correr({
        "llaima": arnes._index(detalle="Llaima"),
        "antuco_detenida": arnes._index(detalle="Antuco", edadSombraH=6 * 24),
        "llaima_deteccion": arnes._index(detalle="Llaima", llaima=DETECCION),
        "ambos_detectan": arnes._index(detalle="Antuco", llaima=dict(DETECCION, **FOCO), antuco=dict(DETECCION, **FOCO), focos=True),   # R5FB-106
        "llaima_escena_sin_datos": arnes._index(detalle="Llaima", llaima=ESCENA_SIN_DATOS),
    })


def test_control_la_pagina_monta(pagina):
    for k, c in pagina.items():
        assert c["rechazo"] is None and not c["errores"], (k, c["rechazo"], c["errores"])
        assert c["tarjetas"] == 53, (k, c["tarjetas"])
        volcanes = [x for x in c["popups"] if x.startswith("<b>") and "<small>" in x]
        assert len(volcanes) >= 53, (k, len(volcanes))


def test_detalle_de_un_volcan_tranquilo_dice_sin_anomalia(pagina):
    enc = _encabezado(pagina["llaima"]["detalle"])
    assert "Sin anomalía" in enc and "máx" not in enc, enc
    assert "Sin datos" not in enc, enc


def test_popup_de_un_volcan_tranquilo_dice_sin_anomalia(pagina):
    p = _popup(pagina["llaima"], "Llaima")
    assert "Sin anomalía" in p and "Sin datos" not in p, p


def test_sin_pasada_en_48h_sigue_sin_datos(pagina):
    c = pagina["antuco_detenida"]
    enc = _encabezado(c["detalle"])
    assert "Sin datos" in enc and "máx" not in enc, enc
    p = _popup(c, "Antuco")
    assert "Sin datos" in p and "Sin anomalía" not in p, p
    # Los 11 siguen al día en el mismo caso: su popup no cambia por la sombra.
    p = _popup(c, "Llaima")
    assert "Sin anomalía" in p, p


def test_tarjeta_detalle_y_popup_dicen_lo_mismo(pagina):
    c = pagina["llaima"]
    tarjeta = c["porVolcan"]["Llaima"]
    assert "Sin anomalía" in tarjeta, tarjeta
    assert "Sin anomalía" in _encabezado(c["detalle"])
    assert "Sin anomalía" in _popup(c, "Llaima")


def test_con_deteccion_popup_y_detalle_conservan_el_nivel(pagina):
    """Verificador limpio de #1203, M7: ningún caso tenía nivel mayor que cero. Un popup que dijera «Sin anomalía» a un
    volcán con 0,5 MW esconde una anomalía publicada; tiene que seguir diciendo el nivel y la potencia."""
    c = pagina["llaima_deteccion"]
    assert "Muy Bajo" in c["porVolcan"]["Llaima"], c["porVolcan"]["Llaima"]   # control: la tarjeta ve la detección
    p = _popup(c, "Llaima")
    assert "Muy Bajo" in p and "0.50 MW" in p and "Sin anomalía" not in p, p
    enc = _encabezado(c["detalle"])
    assert "Muy Bajo · máx" in enc and "Sin anomalía" not in enc, enc


def test_escena_sin_datos_no_cuenta_como_pasada(pagina):
    """Verificador limpio de #1203, M9: la pasada que cuenta es la de `lastEventTime` (sin escenas sin datos ni pasadas
    de día), no la última fila cruda. Con su única pasada reciente sin datos, Llaima sigue en «Sin datos»."""
    c = pagina["llaima_escena_sin_datos"]
    assert "Sin datos" in c["porVolcan"]["Llaima"], c["porVolcan"]["Llaima"]   # control: la tarjeta tampoco la cuenta
    p = _popup(c, "Llaima")
    assert "Sin datos" in p and "Sin anomalía" not in p, p
    enc = _encabezado(c["detalle"])
    assert "Sin datos" in enc and "máx" not in enc, enc


def test_los_globos_del_mapa_general_dicen_preliminar(pagina):
    """R5FB-106 (auditoría Codex, ronda 5). POR QUÉ: un preliminar usa el mismo símbolo y los mismos colores que los 11,
    así que sin el rótulo su potencia se lee con la misma confianza. Van los dos globos del mapa general: el del volcán y
    el de cada detección. Control: los de Llaima, uno de los 11, no lo dicen."""
    c = pagina["ambos_detectan"]
    for display, espera in (("Antuco", True), ("Llaima", False)):
        globos = [x for x in c["popups"] if x.startswith("<b>" + display + "</b>")]
        volcan = [x for x in globos if "<small>" in x and "VRP (tablero)" not in x]
        deteccion = [x for x in globos if "VRP (tablero)" in x]
        assert volcan and deteccion, (display, globos)
        for x in volcan + deteccion:
            assert ("Preliminar, sin referencia de MIROVA" in x) is espera, x
            assert "0.50" in x, x   # la potencia no cambia
