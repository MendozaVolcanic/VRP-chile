# -*- coding: utf-8 -*-
"""S216, decisión 6 (re-verificación de #1251): en el tablero, cada número que se compara con el radio de la cumbre
mide desde el mismo origen que la clase y dice cuál es; cada distancia rotulada «del cráter» mide desde el cráter.

POR QUÉ. Con enable_via_clase_desde_centro_grilla la vía decide cumbre o lejana midiendo desde (X0, Y0), el centro de la
grilla de MIROVA (decisión de Nicolás del 2026-12-09), y guarda la distancia al cráter aparte. La historia publicada se
clasificó desde el cráter y no se reprocesa, así que el tablero tiene records de los dos orígenes. Si una frase junta
un número de un origen con el juicio del otro («foco a 3,7 km del cráter, fuera del radio del cráter (7 km)»), el
operador lee una contradicción o, peor, una mentira. El verificador encontró cuatro lugares
(D:/vrp-trabajo/temporales/s216/reverif_1251/VEREDICTO.md): la marca corta y el título de cumbre.js (R1), el título de la
miniatura (R2), el círculo del mapa y la línea del gráfico de distancia (R3) y la columna del CSV (R4).

Se ejecutan con node los archivos reales: frontend/cumbre.js, frontend/crater_no_medido.js, frontend/miniaturas.js y las
funciones de frontend/index.html extraídas de su texto (no copias).

Escenario (Tupungatito, radio 7 km): el cúmulo más radiante a 3,7 km del cráter y 8,5 km del centro de MIROVA (la clase lo
pone lejos), más un píxel débil a 9,0 km del cráter y 6,5 km del centro (dentro del radio medido desde el centro).
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
INNER = 7.0

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="el tablero se prueba con node")

NUEVO = {"sensor": "VIIRS_NOAA20", "datetime_utc": "2026-12-09 06:00", "via_codigo_mirova": True, "vrp_mw": 0.5,
         "n_anomalous_pixels": 2, "distance_class": "far", "origen_dist_clase": "centro_grilla_x0y0",
         "origen_clase_lat": -33.42557, "origen_clase_lon": -69.79768, "final_hotspot_dist_km": 3.7,
         "final_hotspot_source": "codigo_mirova",
         "primary_cluster": {"vrp_mw": 0.5, "n_pixels": 1, "centroid_dist_km": 8.5, "centroid_dist_vent_km": 3.7},
         "anomaly_pixels": [{"lat": 0, "lon": 0, "dist_km": 3.7, "dist_clase_km": 8.5, "bt_k": 330.0},
                            {"lat": 0, "lon": 0, "dist_km": 9.0, "dist_clase_km": 6.5, "bt_k": 300.0}],
         "diag_codigo_mirova": {"motivo_vacio": None}}
# El mismo record como lo escribía la vía antes (clase desde el cráter): la historia publicada.
VIEJO = {k: v for k, v in NUEVO.items() if k not in ("origen_dist_clase", "origen_clase_lat", "origen_clase_lon")}
VIEJO = json.loads(json.dumps(VIEJO))
VIEJO["primary_cluster"] = {"vrp_mw": 0.5, "n_pixels": 1, "centroid_dist_km": 12.0}
VIEJO["final_hotspot_dist_km"] = 12.0
VIEJO["anomaly_pixels"] = [{"lat": 0, "lon": 0, "dist_km": 12.0, "bt_k": 330.0},
                           {"lat": 0, "lon": 0, "dist_km": 4.0, "bt_k": 300.0}]


def _node(js, datos):
    r = subprocess.run(["node", "-e", js], input=json.dumps(datos), capture_output=True, text=True, encoding="utf-8",
                       timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


# ----------------------------------------------------------------------------------------------- R1: cumbre.js
def test_r1_marca_corta_y_titulo_de_cumbre_no_mezclan_origenes():
    js = ("const C = require(" + json.dumps(str(FRONT / "cumbre.js")) + ");\n"
          "const D = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n"
          "const out = D.map(r => { const m = C.calorEnCumbre(r, %s); return {texto: C.textoCumbre(m), "
          "titulo: C.tituloCumbre(m, r, %s)}; });\nprocess.stdout.write(JSON.stringify(out));" % (INNER, INNER))
    nuevo, viejo = _node(js, [NUEVO, VIEJO])
    # la marca corta: la distancia que la pone «en la cumbre» es la del centro, y lo dice
    assert nuevo["texto"] == "también hay calor en la cumbre (1 píxel a 6,5 km del centro de MIROVA)", nuevo["texto"]
    t = nuevo["titulo"]
    # «por eso lejos» va con la distancia del centro; la del cráter, entre paréntesis y rotulada
    assert "a 8,5 km del centro de la grilla de MIROVA (3,7 km del cráter) y por eso el tablero la ubica lejos" in t, t
    assert "a 3,7 km del cráter y por eso" not in t
    assert "a 6,5 km de ese centro (9,0 km del cráter)" in t, t
    # control: la historia (sin origen nuevo) dice lo de siempre
    assert viejo["texto"] == "también hay calor en la cumbre (1 píxel a 4,0 km)", viejo["texto"]
    assert "a 12 km del cráter y por eso el tablero la ubica lejos" in viejo["titulo"]


# ----------------------------------------------------------------------------------------------- R2: miniaturas.js
HARNESS_MINI = r"""
const fs = require('fs'), vm = require('vm');
const IN = JSON.parse(fs.readFileSync(0, 'utf8'));
const sb = { console, Math, Number, String, JSON, Object, Array, Date, setTimeout, Promise,
             document: { createElement: () => ({}), head: { appendChild() {} }, getElementById: () => null } };
vm.createContext(sb);
for (const f of [IN.cnm, IN.cumbre]) vm.runInContext(fs.readFileSync(f, 'utf8'), sb, { filename: f });
vm.runInContext(fs.readFileSync(IN.mini, 'utf8') + '\n;globalThis.Miniaturas = Miniaturas;', sb, { filename: 'mini' });
const out = IN.recs.map(r => sb.Miniaturas._estado({ n_anomalous_pixels: 2, alertadas: [] },
  { recordDe: () => r, vrpDe: () => 0, radioKm: IN.inner }));
process.stdout.write(JSON.stringify(out.map(e => ({ tipo: e.tipo, texto: e.texto, title: e.title }))));
"""


def test_r2_miniatura_lejana_dice_el_origen_del_radio():
    nuevo, viejo = _node(HARNESS_MINI, {"cnm": str(FRONT / "crater_no_medido.js"), "cumbre": str(FRONT / "cumbre.js"),
                                        "mini": str(FRONT / "miniaturas.js"), "recs": [NUEVO, VIEJO], "inner": INNER})
    assert nuevo["tipo"] == viejo["tipo"] == "lejana"
    assert nuevo["texto"] == "Anomalía lejana, 8,5 km del centro de MIROVA", nuevo["texto"]
    t = nuevo["title"]
    assert "con el foco más radiante a 8,5 km del centro de la grilla de MIROVA (3,7 km del cráter), fuera del radio " \
           "de la cumbre (7,0 km medidos desde ese centro)" in t, t
    assert "fuera del radio del cráter" not in t
    # control: la historia dice lo de siempre
    assert viejo["texto"] == "Anomalía lejana, 12 km"
    assert "con el foco más radiante a 12 km del cráter, fuera del radio del cráter (7,0 km)" in viejo["title"]


# ----------------------------------------------------------------------------------------------- R3 y R4: index.html
def _funcion(src, nombre):
    m = re.search(r"\nfunction " + re.escape(nombre) + r"\(", src)
    assert m, nombre
    i = src.index("{", m.end())
    prof = 0
    for j in range(i, len(src)):
        prof += {"{": 1, "}": -1}.get(src[j], 0)
        if prof == 0:
            return src[m.start() + 1:j + 1]
    raise AssertionError(nombre)


def _const(src, nombre):
    m = re.search(r"\nconst " + re.escape(nombre) + r" = [^\n]*;", src)
    assert m, nombre
    return m.group(0).strip()


def _index_js(*nombres):
    src = (FRONT / "index.html").read_text(encoding="utf-8")
    return "\n".join([_const(src, "ORIGEN_CENTRO_MIROVA"), "function esAnclaHonesta(f) { return f === 'codigo_mirova'; }",
                      _funcion(src, "distanciaDePasada")] + [_funcion(src, n) for n in nombres])


def test_r3_distancia_que_se_compara_con_el_radio_es_la_de_la_clase():
    js = _index_js("origenClaseDePasada", "distanciaClaseDePasada", "rotuloDistOrigen") + r"""
const D = JSON.parse(require('fs').readFileSync(0, 'utf8'));
process.stdout.write(JSON.stringify(D.map(r => [distanciaDePasada(r), distanciaClaseDePasada(r), origenClaseDePasada(r),
  rotuloDistOrigen(distanciaClaseDePasada(r), origenClaseDePasada(r))])));"""
    nuevo, viejo = _node(js, [NUEVO, VIEJO])
    assert nuevo == [3.7, 8.5, "centro", "8,5 km del centro de MIROVA"], nuevo
    assert viejo == [12.0, 12.0, "crater", "12,0 km del cráter"], viejo


def test_r3_circulo_del_mapa_en_el_origen_de_la_clase():
    js = _index_js("circulosCumbre") + r"""
const D = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const v = { name: "Tupungatito", lat: -33.4, lon: -69.8, vent_lat: -33.389044, vent_lon: -69.826374, inner_radius_km: 7 };
process.stdout.write(JSON.stringify([circulosCumbre(v, D[0]), circulosCumbre(v, D[1])]));"""
    con, sin = _node(js, [[VIEJO, NUEVO], [VIEJO]])
    # con pasadas nuevas: el círculo de la clase en el centro de MIROVA, y el del cráter aparte, rotulado
    assert [(c["lat"], c["lon"], c["origen"]) for c in con] == [(-33.42557, -69.79768, "centro"),
                                                               (-33.389044, -69.826374, "crater")], con
    assert "centro de MIROVA" in con[0]["rotulo"] and "cráter" in con[1]["rotulo"]
    # sólo historia: el de siempre, en el cráter
    assert [(c["lat"], c["lon"], c["origen"]) for c in sin] == [(-33.389044, -69.826374, "crater")], sin


def test_r3_evolucion_tarjeta_y_csv_usan_las_funciones_del_origen():
    """Los consumidores que comparan con el radio o lo rotulan usan las funciones de arriba (texto real de index.html)."""
    src = (FRONT / "index.html").read_text(encoding="utf-8")
    evol = _funcion(src, "todasPasadasEvol")
    assert "dist: distanciaClaseDePasada(r), origenDist: origenClaseDePasada(r)" in evol
    assert "rotuloDistOrigen(p.dist, p.origenDist)" in src          # tooltip de la evolución
    assert 'ctx.fillText("radio de la cumbre " + o.radioKm + " km", a.left + 4, py - 2);' in src
    assert "if (!includeFarDistance && distanciaClaseDePasada(r) > innerKm) continue;" in src   # scatter de distancia
    assert "for (const c of circulosCumbre(v, d.records))" in src   # mapa
    assert '"primary_cluster_dist_km","primary_cluster_dist_origen"' in src                      # R4: CSV
    assert "primary_cluster_dist_origen: origenClaseDePasada(r)," in src
    assert "textoDistTarjeta(det)" in src                           # tarjeta de la última detección


def test_r3_tarjeta_de_la_ultima_deteccion():
    js = _index_js("origenClaseDePasada", "distanciaClaseDePasada", "rotuloDistOrigen", "textoDistTarjeta") + r"""
const D = JSON.parse(require('fs').readFileSync(0, 'utf8'));
process.stdout.write(JSON.stringify(D.map(r => textoDistTarjeta({ dist: r.final_hotspot_dist_km, rec: r }))));"""
    nuevo, viejo = _node(js, [NUEVO, VIEJO])
    assert nuevo == "8,5 km del centro de MIROVA (3,7 km del cráter)", nuevo
    assert viejo == "12,0 km del cráter", viejo


def test_a3_columna_de_distancia_de_ultimas_pasadas_dice_que_mide_desde_el_crater():
    """La tabla «Últimas pasadas» muestra en esa columna distanciaDePasada (siempre desde el cráter): el encabezado lo
    dice (A3), para no leerlo contra el radio de la cumbre, que en las pasadas nuevas se mide desde el centro de MIROVA."""
    src = (FRONT / "index.html").read_text(encoding="utf-8")
    assert ' : "Dist. cráter (km)", title: ' in src   # S246: en Nevados de Chillán, «Dist. cráter Nicanor (km)»
    for f in list(FRONT.glob("*.html")) + list(FRONT.glob("*.js")):
        assert '"Dist (km)"' not in f.read_text(encoding="utf-8"), f.name
