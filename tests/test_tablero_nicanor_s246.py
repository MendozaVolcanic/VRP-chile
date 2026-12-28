# -*- coding: utf-8 -*-
"""S246: en Nevados de Chillán, «km del cráter» se mide desde el cráter Nicanor (aprobado por Nicolás el 2026-12-28).

POR QUÉ. El calor de la erupción sale del entorno del Nicanor y el tablero medía desde el punto del catálogo, que queda
480 m al norte: decía «a 0,5 km del cráter» de un foco puesto sobre el cráter. Se corrige sólo lo que se muestra: el
círculo que decide cumbre o lejana sigue en el centro de la grilla de MIROVA.

QUÉ FIJA, ejecutando con node frontend/volcanes.js y las funciones reales de las páginas:
(1) la distancia nueva contra un caso calculado a mano; clase, potencia, centroide y dist_clase_km no cambian;
(2) aplicarla dos veces da lo mismo, y los demás volcanes quedan intactos;
(3) la marca «también hay calor en la cumbre» sigue comparando con la distancia de la clase, también si el píxel no la traía;
(4) la serie liviana, sin final_hotspot_lat, da la misma distancia; sin posición no se inventa ni se rotula;
(5) todos los puntos de carga llaman a la función; rótulos, mapa, KMZ y CSV dicen desde dónde miden;
(6) con el archivo real completo (se salta si no está en el PC): 0 clases, potencias publicadas o marcas distintas.
"""
import importlib.util
import json
import math
import os
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
_m = importlib.util.spec_from_file_location("mosaico_s221_para_s246", RAIZ / "tests" / "test_mosaico_53_s221.py")
M = importlib.util.module_from_spec(_m)
_m.loader.exec_module(M)
VOLC = (FRONT / "volcanes.js").read_text(encoding="utf-8")
REAL = Path(os.environ.get("VRP_CHILLAN_JSON", "C:/vrp-trabajo/temporales/s246/cmp/data/mirova_equivalent/NevadosDeChillan.json"))
CAB = "".join("const %s = require(%s);\n" % (n, json.dumps(str(FRONT / f))) for n, f in (
    ("VO", "volcanes.js"), ("CU", "cumbre.js"), ("MM", "mapa_mosaico.js"), ("TG", "tarjeta_grafico.js"),
    ("KM", "kmz_pixeles.js"), ("VP", "vrp_publicado.js"))) + """
const V = VO.VOLCANOES.find(v => v.name === 'NevadosDeChillan'), LASCAR = VO.VOLCANOES.find(v => v.name === 'Lascar');
const medir = VO.medirDesdeCraterActivo, copia = x => JSON.parse(JSON.stringify(x));
"""
# Foco sobre el punto del catálogo: al Nicanor hay 0,0043° de latitud (0,477 km) y 0,0006° de longitud (0,054 km).
REC = {"sensor": "VIIRS_NOAA20", "datetime_utc": "2026-12-20 05:30", "via_codigo_mirova": True, "vrp_mw": 1.5,
       "distance_class": "far", "origen_dist_clase": "centro_grilla_x0y0", "origen_clase_lat": -36.86301,
       "origen_clase_lon": -71.377, "final_hotspot_source": "codigo_mirova", "n_anomalous_pixels": 2,
       "final_hotspot_lat": -36.863, "final_hotspot_lon": -71.377, "final_hotspot_dist_km": 0.0,
       "hotspot_lat": -36.8673, "hotspot_lon": -71.3776, "hotspot_dist_km": 0.48,
       "primary_cluster": {"vrp_mw": 1.5, "n_pixels": 2, "centroid_dist_km": 0.001, "centroid_lat": -36.863, "centroid_lon": -71.377},
       "anomaly_pixels": [{"lat": -36.8673, "lon": -71.3776, "dist_km": 0.48, "dist_clase_km": 0.48, "bt_k": 300.0},
                          {"lat": -36.9123, "lon": -71.3776, "dist_km": 5.47, "bt_k": 310.0}]}


def _n(expr, previo=""):
    return M._node(CAB + "const REC = " + json.dumps(REC) + ";\n" + previo + "\nprocess.stdout.write(JSON.stringify(" + expr + "));")


def test_caso_a_mano_y_lo_que_decide_no_cambia():
    r = _n("(() => { const r = copia(REC); medir([r], V); return r; })()")
    esperado = math.hypot(0.0043 * 110.97, 0.0006 * 89.16)   # km por grado en el elipsoide a 36,87° S
    assert abs(esperado - 0.480) < 0.001
    assert abs(r["final_hotspot_dist_km"] - esperado) < 0.002 and r["hotspot_dist_km"] == 0
    assert [round(p["dist_km"], 2) for p in r["anomaly_pixels"]] == [0, 4.99]
    assert [p["dist_clase_km"] for p in r["anomaly_pixels"]] == [0.48, 5.47], "sin dist_clase_km se guarda la de antes"
    for k in ("distance_class", "primary_cluster", "vrp_mw", "final_hotspot_lat", "origen_clase_lat"):
        assert r[k] == REC[k], k


def test_dos_veces_es_lo_mismo_y_los_demas_intactos():
    uno, dos = _n("(() => { const r = copia(REC); medir([r], V); const a = copia(r); medir([r], V); return [a, r]; })()")
    assert uno == dos
    o = _n("VO.VOLCANOES_ALL.filter(v => v.name !== V.name).map(v => { const r = copia(REC); medir([r], v); return JSON.stringify(r) === JSON.stringify(REC) && !v.crater_activo; })")
    assert len(o) == 54 and all(o)
    assert _n("[medir(null, V), medir([null], V)].length") == 2


def test_la_marca_de_cumbre_usa_la_distancia_de_la_clase():
    # El píxel a 5,47 km del catálogo queda a 4,99 km del Nicanor: si la marca leyera la distancia mostrada, contaría 2.
    a, b, t = _n("(() => { const r = copia(REC), a = CU.calorEnCumbre(r, 5); medir([r], V); const b = CU.calorEnCumbre(r, 5); return [a, b, CU.tituloCumbre(b, r, 5)]; })()")
    assert a["n"] == b["n"] == 1 and a["dMinClaseKm"] == b["dMinClaseKm"]
    assert "(0,5 km del cráter Nicanor)" in t and "(0,0 km del cráter Nicanor)" in t


def test_serie_liviana_y_sin_posicion():
    a, b, c = _n("""(() => { const l = copia(REC); for (const k of ['final_hotspot_lat', 'final_hotspot_lon', 'hotspot_dist_km', 'anomaly_pixels']) delete l[k];
      const e = copia(REC), s = copia(l); s.primary_cluster = {}; medir([e, l, s], V); return [e.final_hotspot_dist_km, l.final_hotspot_dist_km, [s.final_hotspot_dist_km, s._crater === undefined]]; })()""")
    assert a == b and c == [0.0, True]


def test_todos_los_puntos_de_carga_la_llaman():
    # Cada lugar que marca el día (DiurnoTablero.marcar) es un punto de carga de los records de un volcán.
    for src, n in ((M.IDX, 4), (M.MOS, 2)):
        lineas = src.split("\n")
        # Historia34 sólo baja preliminares, que no llevan cráter activo.
        cargas = [i for i, x in enumerate(lineas) if "DiurnoTablero.marcar(" in x and "preparar: recs => { derivarClaseSombra" not in x]
        assert len(cargas) == n
        for i in cargas:
            assert "if (v.crater_activo) medirDesdeCraterActivo(" in lineas[i], lineas[i][:120]


def test_el_despliegue_sigue_leyendo_la_lista():
    # podar_sitio_pages.py y vigilar_pages_servido.py leen volcanes.js como texto: con llaves anidadas no reconocen la lista.
    ini = VOLC.index("const VOLCANOES_ALL = [")
    entrada = next(x for x in VOLC[ini:].split("\n") if 'name: "NevadosDeChillan"' in x)
    assert entrada.count("{") == 1 and "crater_lat: -36.8673" in entrada and VOLC.count("-36.8673") == 1


def _idx(*nombres):
    return ("\n".join(M._fuente(M.IDX, n) for n in nombres) + "\n" + M._linea(M.IDX, "const ORIGEN_CENTRO_MIROVA") +
            "\nconst esAnclaHonesta = s => s === 'codigo_mirova';\n")


def test_tarjeta_clase_y_circulos_de_la_pagina_del_volcan():
    f = _idx("distanciaDePasada", "origenClaseDePasada", "distanciaClaseDePasada", "rotuloDistOrigen", "textoDistTarjeta", "circulosCumbre")
    o = _n("""(() => { const r = copia(REC), viejo = copia(REC), l = copia(REC); delete viejo.origen_dist_clase; medir([r, viejo], V);
      return [textoDistTarjeta({rec: r, dist: distanciaDePasada(r)}), textoDistTarjeta({rec: l, dist: 0.5}), distanciaClaseDePasada(r), distanciaClaseDePasada(viejo),
              circulosCumbre(V, [r]).map(c => [c.lat, c.lon, c.origen]), circulosCumbre(V, []).map(c => c.lat), circulosCumbre(LASCAR, [r])[1].lat]; })()""", f)
    assert o[0] == "0,0 km del centro de MIROVA (0,5 km del cráter Nicanor)"
    assert o[1] == "0,0 km del centro de MIROVA (0,5 km del cráter)"
    assert o[2] == 0.001 and o[3] == 0, "lo que se compara con el radio no se mide desde el Nicanor"
    assert o[4] == [[-36.86301, -71.377, "centro"], [-36.8673, -71.3776, "crater"]]
    assert o[5] == [-36.863], "sin pasadas, el único círculo es el que decide"
    assert o[6] == -23.36293


def test_mapa_del_mosaico_y_su_globo():
    c, g, d = _n("""(() => { const r = copia(REC); medir([r], V); const c = MM.centro(V);
      const p = {t: 1, v: 1.5, rec: r, dist: r.final_hotspot_dist_km, desde: 'del cráter Nicanor'}, A = MM.armar([p], V, 400, 290, TG);
      return [c, MM.textoPunto(A, 0, {fmt: String, hora: () => 'h', desde: 'del cráter Nicanor'}), [A.puntos[0].km, r.final_hotspot_dist_km]]; })()""")
    assert c == [-36.8673, -71.3776] and "0,5 km del cráter Nicanor" in g
    assert abs(d[0] - d[1]) < 0.002, "lo dibujado y lo escrito"
    f = M._fuente(M.MOS, "armarGrafico")
    assert '"del " + v.crater_activo.nombre' in f


def test_csv_guarda_el_valor_del_archivo_y_agrega_el_del_crater():
    ini = M.IDX.index("const COLUMNAS_CSV = ")
    previo = M.IDX[ini:M.IDX.index("})();", ini) + 5] + "\n" + _idx("distanciaDePasada", "origenClaseDePasada", "valoresCsv")
    ch, ch0, la = _n("""(() => { const r = copia(REC); medir([r], V); const o = x => Object.fromEntries(COLUMNAS_CSV.map((c, i) => [c, valoresCsv(x)[i]])); return [o(r), o(REC), COLUMNAS_CSV.length]; })()""", previo)
    assert ch == ch0, "las columnas con nombre de campo valen lo mismo que el JSON guardado"
    assert ch["hotspot_dist_km"] == 0.48 and ch["final_hotspot_dist_km"] == 0
    assert "dist_crater_nicanor_km" in M._fuente(M.IDX, "exportCSV") and "dist_crater_nicanor_km" in M._linea(M.IDX, "const COLUMNAS_TODO = ")
    assert "dist_crater_nicanor_km" in (FRONT / "descarga_todo.js").read_text(encoding="utf-8")
    assert 'label: v.crater_activo ? "Dist. " + v.crater_activo.nombre + " (km)" : "Dist. cráter (km)"' in M.IDX, "«CSV de lo que se ve» copia el encabezado de la tabla"
    a, b = _n("""(() => { const r = copia(REC); medir([r], V); const p = {t: 0, v: 1, rec: r, dist: r.final_hotspot_dist_km};
      return [TG.filasCsv([p], 'x', 's', String), TG.filasCsv([Object.assign({}, p, {rec: REC})], 'x', 's', String)]; })()""")
    assert a[0][-1] == "dist_crater_nicanor_km" and b[0][-1] == "distancia_km"


def test_kmz_marca_el_punto_desde_el_que_mide():
    a, b = _n("""(() => { const r = copia(REC); medir([r], V); const p = x => [{record: x, vrpMw: 1, via: true, ladoKm: 0.375}];
      return [KM.kml(p(r), {volcan: V}), KM.kml(p(REC), {volcan: LASCAR})]; })()""")
    assert "<name>Nevados de Chillán, cráter Nicanor</name>" in a.replace("NevadosDeChillan", "Nevados de Chillán")
    assert "-71.3776,-36.8673,0" in a and " del cráter Nicanor." in a and "de referencia" not in a
    assert "cráter Nicanor" not in b and "cráter de referencia" in b
    assert M.IDX.count("crater_activo: v.crater_activo") == 2, "los dos KMZ (mapa y últimas pasadas)"


@pytest.mark.skipif(not REAL.is_file(), reason="sin la copia local de la serie completa")
def test_archivo_real_ninguna_clase_potencia_ni_marca_cambia():
    o = _n("""(() => { const R = JSON.parse(require('fs').readFileSync(%s, 'utf8')).records, N = copia(R); medir(N, V);
      const K = {n: 0, dist: 0, clase: 0, pub: 0, npub: 0, marca: 0, nmarca: 0, centro: 0, px: 0, peor: 0};
      N.forEach((r, i) => { const a = R[i]; K.clase += r.distance_class !== a.distance_class;
        const p = VP.eqVrpDisplay(r, 5); K.pub += p !== VP.eqVrpDisplay(a, 5); K.npub += p > 0;
        const m = CU.calorEnCumbre(r, 5), q = CU.calorEnCumbre(a, 5); K.nmarca += !!m; K.marca += (m && [m.n, m.dMinClaseKm].join()) !== (q && [q.n, q.dMinClaseKm].join());
        K.centro += JSON.stringify(r.primary_cluster) !== JSON.stringify(a.primary_cluster);
        (r.anomaly_pixels || []).forEach((x, j) => { K.px += x.dist_clase_km !== a.anomaly_pixels[j].dist_clase_km; });
        if (!(a.vrp_mw > 0)) return;
        K.n++; const d = Math.abs(r.final_hotspot_dist_km - a.final_hotspot_dist_km); K.peor = Math.max(K.peor, d);
        K.dist += r.final_hotspot_dist_km.toFixed(2) !== a.final_hotspot_dist_km.toFixed(2); });
      return K; })()""" % json.dumps(str(REAL)))
    print(o)
    assert o["clase"] == o["pub"] == o["marca"] == o["centro"] == o["px"] == 0
    assert o["npub"] > 700 and o["nmarca"] > 0, "la comparación tiene qué comparar"
    assert o["dist"] / o["n"] > 0.95 and o["peor"] < 0.50, "nunca cambia más que los 0,48 km entre los dos puntos"
