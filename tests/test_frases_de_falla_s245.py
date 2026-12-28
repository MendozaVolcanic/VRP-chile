# -*- coding: utf-8 -*-
"""S245 (Codex, ronda 19: B-10, V19-B2-702, B-14, B-01 y B-05; aprobado por Nicolás el 2026-12-27). Las frases dicen lo que falta.

POR QUÉ. Si el tablero no logra volver a leer los datos de un volcán, lo que muestra es la lectura anterior: decir «Sin
anomalía» es afirmar calma con datos viejos. Una banda con un hueco sobre el cráter tampoco puede decir que no vio calor.
QUÉ FIJA: (1) con la relectura fallida, tarjeta, detalle y mapa dicen «No se pudo actualizar» y vuelven solos; (2) con una
detección el valor se conserva y el mapa agrega el motivo; (3) «Anoche» lo dice junto a la detección; (4) una banda que no
midió el cráter no resta respaldo, en el tablero ni en las marcas; (5) la nube no se cruza entre volcanes.
"""
import importlib.util
import json
import shutil
from pathlib import Path

import pytest

import test_mayor_de_la_noche_s241 as noche
import test_tablero_falla_de_carga_r4fef as arnes
import test_tablero_sin_datos_detalle_mapa_s214 as mapa
import test_tarjeta_bajo_nube_s236 as nube

RAIZ = Path(__file__).resolve().parents[1]
con_node = pytest.mark.skipif(shutil.which("node") is None, reason="el tablero se prueba con node")
NO_PUDO = "No se pudo actualizar"
PASOS = [{"nombre": "falla", "fallas": [{"patron": arnes.LLAIMA_PROPIO, "modo": "cortado"}]}, {"nombre": "sana", "fallas": []}]
VIEJO = "      out['tras_' + paso.nombre] = {"
NUEVO = """      P.ev('currentVolcano = VOLCANOES.find(x => x.name === "Llaima"); renderDetail();'); await flush();
      out['pop_' + paso.nombre] = estado.popups.filter(x => x.startsWith('<b>Llaima</b>')).pop();
      out['det_' + paso.nombre] = P.doc.getElementById('detail').textContent.slice(0, 700); out['anoche_' + paso.nombre] = P.doc.getElementById('anoche').textContent;
""" + VIEJO


@pytest.fixture(scope="module")
def p():
    base = arnes.HARNESS
    assert base.count(VIEJO) == 1, "el arnés cambió"
    arnes.HARNESS = base.replace(VIEJO, NUEVO)
    try:
        return nube._correr({"calma": arnes._index(refresco=PASOS, nubes={"otros": 95}), "calor": arnes._index(refresco=PASOS, llaima=mapa.DETECCION),
                             "mosaico": dict(pagina="mosaico.html", grid="mosaico", mirar=["Llaima", "Villarrica"], fallas=PASOS[0]["fallas"])})
    finally:
        arnes.HARNESS = base


@con_node
def test_con_la_relectura_fallida_no_se_afirma_calma(p):
    c = p["calma"]
    for t in (c["tras_falla"]["porVolcan"]["Llaima"], c["pop_falla"], c["det_falla"]):
        assert NO_PUDO in t and "Sin anomalía" not in t and "Nublado" not in t and "Nube según" not in t, t
    assert "no se pudo releer sus datos (JSON ilegible" in c["pop_falla"]
    assert NO_PUDO not in c["tras_falla"]["porVolcan"]["Villarrica"]
    for t in (c["tras_sana"]["porVolcan"]["Llaima"], c["pop_sana"], c["det_sana"]):
        assert NO_PUDO not in t and "no se pudo releer" not in t and "Nublado" in t, t


@con_node
def test_el_globo_de_la_tarjeta_tampoco_dice_que_no_hubo_deteccion():
    i = noche.IDX.index("badge.title = vrp > 0 ?")
    exp = noche.IDX[i + len("badge.title = "):noche.IDX.index("\n", noche.IDX.index('"Sin detección en las últimas 48 h. " +', i))]
    o = nube._modulo("const v={name:'X'},lastTime=null; const f=(vrp,d,previa)=>{const tituloNube=()=>previa; return " + exp.split(";   //")[0] + """;};
process.stdout.write(JSON.stringify([f(0,{falla:{propio:'HTTP 500'}},'Es lo anterior.'),f(0,{falla:{propio:'HTTP 500'}},''),f(0,{falla:{propio:null}},''),f(0,{falla:null},''),f(2,{falla:{propio:'HTTP 500'}},'')]));""")
    assert o[0] == "Es lo anterior." and o[1] == "Sus datos no se pudieron leer: no se sabe si hubo calor."
    assert all(x.startswith("Sin detección en las últimas 48 h. Sin pasadas") for x in o[2:4]) and o[4].startswith("Nivel de la MAYOR")


@con_node
def test_una_deteccion_se_conserva_y_el_mapa_y_anoche_avisan(p):
    c = p["calor"]
    assert "Muy Bajo" in c["pop_falla"] and "no se pudo releer" in c["pop_falla"] and NO_PUDO not in c["pop_falla"]
    assert "Muy Bajo" in c["tras_falla"]["porVolcan"]["Llaima"]


@con_node
@pytest.mark.parametrize("pagina", ["index", "mosaico"])
def test_el_rotulo_y_su_globo_en_las_dos_paginas(pagina):
    src = noche.IDX if pagina == "index" else noche.MOS
    ini = src.index('const NO_SE_ACTUALIZO = ')
    o = nube._modulo("""const allData={A:{falla:{propio:'HTTP 500',propioConservado:true}},P:{falla:{propio:'HTTP 500',propioConservado:false}},B:{falla:{propio:null,mirova:'HTTP 500'}},C:{falla:null}}; let base='Sin anomalía';
const lastEventTime=()=>null, rotuloNivel=()=>base, pasadasQueMidieron=x=>x;
""" + src[ini:src.index("\n}\n", src.index("function rotuloVolcan(", ini)) + 3] + src[(i := src.index("function tituloNube(")):src.index("\n", i)] + """
const f=()=>['A','B','C','P','Z'].map(n=>[rotuloVolcan({},[],n),tituloNube([],n)!=='']); const calma=f(); base='Bajo'; process.stdout.write(JSON.stringify([calma,f().map(x=>x[0])]));""")
    si, no = [NO_PUDO, True], ["Sin anomalía", False]
    assert o == [[si, no, no, no, no], ["Bajo"] * 5]   # P: falló la primera carga, no hay lectura anterior que citar


def _anoche(falla, aparte):
    return nube._modulo("""
  const A = require(""" + json.dumps(str(arnes.FRONT / "anoche.js")) + """), v = { name: 'X', display: 'X' };
  const r = A.resumir({ volcanes: [v], ahoraMs: Date.UTC(2026, 11, 24, 15), detDe: () => ({ vrp: 2 }), rotuloDe: () => '',
    datosDe: () => ({ records: [{ datetime_utc: '2026-12-24 05:00' }], falla: """ + json.dumps(falla) + """ }) }), mw = x => x + ' MW';
  process.stdout.write(JSON.stringify([A.frase(r, new Map(), mw, '', """ + json.dumps(aparte) + """), A.listas(r, new Map(), mw)]));""")


@con_node
@pytest.mark.parametrize("aparte", [True, False])
def test_anoche_dice_que_la_deteccion_es_de_la_lectura_anterior(aparte):
    f, ls = _anoche({"propio": "HTTP 500"}, aparte)
    assert f.count("sin actualizar") == 1 and "X 2 MW (sin actualizar)" in ls[0]
    for sana in (None, {"mirova": "HTTP 500", "propio": None}):
        f, ls = _anoche(sana, aparte)
        assert "sin actualizar" not in f + ls[0]


@con_node
@pytest.mark.parametrize("pagina", ["index", "mosaico"])
@pytest.mark.parametrize("diag,resta", [({}, True), ({"px_mir_hueco_crater": 2}, False), ({"crater_sin_posicion": True}, False),
                                        ({"px_saturados_crater": 1}, True)])
def test_una_banda_que_no_midio_el_crater_no_resta_respaldo(pagina, diag, resta, v=0):
    t = "2026-12-26 05:12"
    recs = [{"datetime_utc": t, "sensor": "VIIRS_NOAA21_750", "v": 22.7}, {"datetime_utc": t, "sensor": "VIIRS_NOAA21", "v": v, "diag_codigo_mirova": diag}]
    src, fs = (noche.IDX, ("latestDetection", "deteccionTitular")) if pagina == "index" else (noche.MOS, ("latestVRP", "titularVRP"))
    js = "".join("globalThis." + n + "=require(" + json.dumps(str(noche.F / a)) + ");" for n, a in (("MayorNoche", "mayor_noche.js"), ("CraterNoMedido", "crater_no_medido.js")))
    o = nube._modulo(js + "const R=" + json.dumps(recs) + """; Date.now=()=>Date.UTC(2026,11,26,12);
const parseUtcMs=t=>Date.parse(t.replace(' ','T')+'Z'),isSummitDetection=()=>true,isValidDetection=()=>true,isThermalArtifact=()=>false,esAnclaHonesta=()=>false;
const isSensorVisible=()=>true,mirovaEqVrpDisplay=r=>r.v,eqVrpDisplay=r=>r.v,getLevel=x=>({key:x<=0?'nd':x<1?'vlow':x<10?'low':x<100?'mod':'high'});
""" + "".join(noche._funcion(src, f) for f in fs) + "const a=" + ("deteccionTitular(R,false,5)" if pagina == "index" else "titularVRP(R,5)") + ";process.stdout.write(JSON.stringify([!!a.otraBanda]));")
    assert o == [resta]


@con_node
@pytest.mark.parametrize("pagina", ["index", "mosaico"])
def test_si_la_banda_con_hueco_igual_vio_calor_se_dice(pagina):
    test_una_banda_que_no_midio_el_crater_no_resta_respaldo(pagina, {"px_mir_hueco_crater": 2}, True, v=1.5)


def test_las_marcas_tampoco_cuentan_una_mirada_con_hueco():
    spec = importlib.util.spec_from_file_location("marcas_s245", RAIZ / "scripts" / "build_marcas_preliminares.py")
    M = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(M)
    r = {"datetime_utc": "2026-12-26 05:12", "sensor": "VIIRS_NOAA21_750"}
    def otra(d): return {"datetime_utc": "2026-12-26 06:00", "sensor": "VIIRS_NOAA20", "diag_codigo_mirova": d}
    hueco, sin_pos = {"px_mir_hueco_crater": 3}, {"crater_sin_posicion": True}
    assert M.sin_replica(0.0, 0.0, r, [r, otra({})]) is True
    assert M.sin_replica(0.0, 0.0, r, [r, otra(hueco)]) is None and M.sin_replica(0.0, 0.0, r, [r, otra(sin_pos)]) is None
    def banda(d): return M.v750_sin_banda_i(0.0, 0.0, r["datetime_utc"], r["sensor"], {(r["datetime_utc"], "VIIRS_NOAA21"): {"diag_codigo_mirova": d}})
    assert banda({}) is True and banda(hueco) is None and banda(sin_pos) is None


@con_node
def test_la_nube_no_se_cruza_si_la_respuesta_llega_en_otro_orden():
    o = nube._modulo("""
  const x = (id, cc) => Object.assign({ latitude: 0, longitude: 0, hourly: { time: ['2026-12-24T06:00'], cloud_cover: [cc] } }, id ? { location_id: id } : {});
  const con = async lista => { N._reiniciar(); await N.cargar([0, 1, 2].map(i => ({ nombre: 'V' + i, lat: i, lon: i })), { fetch: async () => ({ ok: true, json: async () => lista }), ahora: 1e12 });
    return ['V0', 'V1', 'V2'].map(n => N.cubiertoEn48(n, ['2026-12-24 06:00'], Date.UTC(2026, 11, 24, 7))).map(c => c && c.min); };
  process.stdout.write(JSON.stringify([await con([x(0, 91), x(1, 92), x(2, 93)]), await con([x(2, 93), x(0, 91), x(1, 92)]), await con([x(1, 91), x(1, 92), x(2, 93)]), await con([x(0, 91), x(0, 92), x(0, 93)])]));""")
    bien = [91, 92, 93]
    assert o == [bien, bien, [None] * 3, bien]   # repetida: no se adivina; sin número en ninguna: el orden, como hasta ahora
